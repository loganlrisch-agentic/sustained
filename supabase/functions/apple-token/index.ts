// Sustained: after Sign in with Apple, trade Apple's one-time authorization code for a refresh token and keep it,
// so the account can be revoked with Apple if the user deletes it (Apple technote TN3194).
// Secrets to set in Supabase (Edge Functions > Secrets): APPLE_TEAM_ID, APPLE_KEY_ID, APPLE_PRIVATE_KEY, APPLE_CLIENT_ID.
const SUPABASE_URL = Deno.env.get("SUPABASE_URL")!;
const ANON_KEY = Deno.env.get("SUPABASE_ANON_KEY")!;
const SERVICE_KEY = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { ...cors, "Content-Type": "application/json" } });

// The signed-in user making the request, checked with Supabase Auth.
async function userFromRequest(req: Request): Promise<{ id: string } | null> {
  const auth = req.headers.get("Authorization");
  if (!auth) return null;
  const r = await fetch(`${SUPABASE_URL}/auth/v1/user`, { headers: { Authorization: auth, apikey: ANON_KEY } });
  return r.ok ? await r.json() : null;
}

// Server-side database and admin calls. The service-role key never leaves Supabase.
function admin(path: string, init: RequestInit = {}) {
  return fetch(`${SUPABASE_URL}${path}`, {
    ...init,
    headers: { apikey: SERVICE_KEY, Authorization: `Bearer ${SERVICE_KEY}`, "Content-Type": "application/json", ...(init.headers || {}) },
  });
}

// Apple client secret: a short-lived ES256 JWT signed with the Sign in with Apple key (.p8).
const b64url = (bytes: Uint8Array) =>
  btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const encodePart = (obj: unknown) => b64url(new TextEncoder().encode(JSON.stringify(obj)));
async function appleClientSecret(): Promise<string> {
  const pem = Deno.env.get("APPLE_PRIVATE_KEY")!.replace(/\\n/g, "\n");
  const der = Uint8Array.from(atob(pem.replace(/-----[^-]+-----/g, "").replace(/\s+/g, "")), (c) => c.charCodeAt(0));
  const key = await crypto.subtle.importKey("pkcs8", der, { name: "ECDSA", namedCurve: "P-256" }, false, ["sign"]);
  const now = Math.floor(Date.now() / 1000);
  const head = encodePart({ alg: "ES256", kid: Deno.env.get("APPLE_KEY_ID") });
  const body = encodePart({ iss: Deno.env.get("APPLE_TEAM_ID"), iat: now, exp: now + 300, aud: "https://appleid.apple.com", sub: Deno.env.get("APPLE_CLIENT_ID") });
  const sig = await crypto.subtle.sign({ name: "ECDSA", hash: "SHA-256" }, key, new TextEncoder().encode(`${head}.${body}`));
  return `${head}.${body}.${b64url(new Uint8Array(sig))}`;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: cors });
  try {
    const user = await userFromRequest(req);
    if (!user) return json({ error: "not signed in" }, 401);
    const { code } = await req.json();
    if (!code) return json({ error: "missing code" }, 400);
    const form = new URLSearchParams({
      client_id: Deno.env.get("APPLE_CLIENT_ID")!,
      client_secret: await appleClientSecret(),
      code,
      grant_type: "authorization_code",
    });
    const r = await fetch("https://appleid.apple.com/auth/token", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form,
    });
    const tokens = await r.json();
    if (!r.ok || !tokens.refresh_token) return json({ error: "Apple token exchange failed" }, 502);
    await admin("/rest/v1/apple_tokens?on_conflict=user_id", {
      method: "POST",
      headers: { Prefer: "resolution=merge-duplicates,return=minimal" },
      body: JSON.stringify({ user_id: user.id, refresh_token: tokens.refresh_token }),
    });
    return json({ ok: true });
  } catch (_) {
    return json({ error: "server error" }, 500);
  }
});
