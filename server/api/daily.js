// Vercel serverless function for Daily Climb results.
//
//   GET  /api/daily?d=YYYY-MM-DD        -> { d, counts: [n0, n1, ... n10] }
//        counts[k] is how many players ended that day's climb on step k (10 = summit).
//   POST /api/daily  { d, steps, id }   -> { ok, counted }
//        Records one result per install per day. `id` is a random install ID the app makes for itself.
//
// No accounts, names, or emails. The install ID only stops one phone from being counted twice.
// Storage is Upstash Redis over its REST API. In the Vercel project, set UPSTASH_REDIS_REST_URL and
// UPSTASH_REDIS_REST_TOKEN (the KV_REST_API_URL / KV_REST_API_TOKEN names from Vercel's Upstash integration also work).

const REDIS_URL = process.env.UPSTASH_REDIS_REST_URL || process.env.KV_REST_API_URL;
const REDIS_TOKEN = process.env.UPSTASH_REDIS_REST_TOKEN || process.env.KV_REST_API_TOKEN;
const STEPS = 10;
const KEEP_SECONDS = 60 * 60 * 24 * 40; // results are kept for 40 days
const MAX_POSTS_PER_IP_PER_DAY = 25;     // a school or office network can share one IP
const DAY_RE = /^\d{4}-\d{2}-\d{2}$/;
const ID_RE = /^[a-z0-9]{8,40}$/;

async function redis(commands) {
  const r = await fetch(`${REDIS_URL}/pipeline`, {
    method: "POST",
    headers: { Authorization: `Bearer ${REDIS_TOKEN}`, "Content-Type": "application/json" },
    body: JSON.stringify(commands),
  });
  if (!r.ok) throw new Error(`redis ${r.status}`);
  return (await r.json()).map(x => x.result);
}

// Players use their own local date, so accept dates within two days of now (UTC) and nothing else.
function validDay(d) {
  if (!DAY_RE.test(d)) return false;
  const t = Date.parse(`${d}T12:00:00Z`);
  return Number.isFinite(t) && Math.abs(t - Date.now()) <= 2.5 * 864e5;
}

function clientIp(req) {
  const fwd = String(req.headers["x-forwarded-for"] || "").split(",")[0].trim();
  return fwd || String(req.headers["x-real-ip"] || "unknown");
}

export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
  res.setHeader("Access-Control-Allow-Headers", "Content-Type");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (!REDIS_URL || !REDIS_TOKEN) return res.status(503).json({ error: "results storage is not configured" });

  try {
    if (req.method === "GET") {
      const d = String((req.query && req.query.d) || "");
      if (!validDay(d)) return res.status(400).json({ error: "bad day" });
      const [flat] = await redis([["HGETALL", `climb:${d}`]]);
      const counts = Array(STEPS + 1).fill(0);
      for (let i = 0; i + 1 < (flat || []).length; i += 2) {
        const step = Number(flat[i]);
        if (Number.isInteger(step) && step >= 0 && step <= STEPS) counts[step] = Number(flat[i + 1]) || 0;
      }
      res.setHeader("Cache-Control", "public, s-maxage=20, stale-while-revalidate=40");
      return res.status(200).json({ d, counts });
    }

    if (req.method === "POST") {
      let body = req.body || {};
      if (typeof body === "string") { try { body = JSON.parse(body || "{}"); } catch { body = {}; } }
      const d = String(body.d || ""), steps = Number(body.steps), id = String(body.id || "");
      if (!validDay(d) || !Number.isInteger(steps) || steps < 0 || steps > STEPS || !ID_RE.test(id))
        return res.status(400).json({ error: "bad request" });

      const ipKey = `climb:${d}:ip:${clientIp(req)}`;
      const [ipCount] = await redis([["INCR", ipKey], ["EXPIRE", ipKey, String(KEEP_SECONDS)]]);
      if (Number(ipCount) > MAX_POSTS_PER_IP_PER_DAY) return res.status(200).json({ ok: true, counted: false });

      // SET ... NX succeeds only the first time this install reports this day.
      const [first] = await redis([["SET", `climb:${d}:dev:${id}`, String(steps), "NX", "EX", String(KEEP_SECONDS)]]);
      if (first === "OK") await redis([["HINCRBY", `climb:${d}`, String(steps), "1"], ["EXPIRE", `climb:${d}`, String(KEEP_SECONDS)]]);
      return res.status(200).json({ ok: true, counted: first === "OK" });
    }

    return res.status(405).json({ error: "GET or POST only" });
  } catch (e) {
    return res.status(500).json({ error: "server error" });
  }
}
