// Vercel serverless function for the app's "Ask Claude" tutor.
// The app sends { messages: [{role, content}] }; the first message already carries the question,
// key, and explanations (built by tutorContext() in site/index.html). Returns { text }.
// Set ANTHROPIC_API_KEY in the Vercel project settings. Never put the key in the app itself.
const MODEL = process.env.TUTOR_MODEL || "claude-sonnet-5-5";
const MAX_CHARS = 24000;

export default async function handler(req, res) {
  if (req.method !== "POST") return res.status(405).json({ error: "POST only" });
  const msgs = Array.isArray(req.body && req.body.messages) ? req.body.messages : null;
  if (!msgs || !msgs.length || msgs.length > 20) return res.status(400).json({ error: "bad request" });
  const clean = msgs.map(m => ({
    role: m.role === "assistant" ? "assistant" : "user",
    content: String(m.content || "").slice(0, MAX_CHARS),
  }));
  if (clean[0].role !== "user") return res.status(400).json({ error: "bad request" });
  // TODO before launch: require a valid subscription receipt or app token and rate-limit per user.
  const r = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "x-api-key": process.env.ANTHROPIC_API_KEY,
      "anthropic-version": "2023-06-01",
    },
    body: JSON.stringify({ model: MODEL, max_tokens: 700, messages: clean }),
  });
  if (r.status === 429) return res.status(429).json({ error: "rate limited" });
  if (!r.ok) return res.status(502).json({ error: "upstream error" });
  const data = await r.json();
  const text = (data.content || []).filter(b => b.type === "text").map(b => b.text).join("");
  return res.status(200).json({ text });
}
