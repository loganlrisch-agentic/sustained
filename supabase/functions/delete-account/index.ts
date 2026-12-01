// Sustained: delete the signed-in user's account. If they used Sign in with Apple, revoke the app's access with
// Apple first (Apple technote TN3194). Deleting the user removes their progress and results too (on delete cascade).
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
    try {
      const rows = await (await admin(`/rest/v1/apple_tokens?select=refresh_token&user_id=eq.${user.id}`)).json();
      const token = Array.isArray(rows) && rows[0] ? rows[0].refresh_token : null;
      if (token && Deno.env.get("APPLE_KEY_ID")) {
        await fetch("https://appleid.apple.com/auth/revoke", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({
            client_id: Deno.env.get("APPLE_CLIENT_ID")!,
            client_secret: await appleClientSecret(),
            token,
            token_type_hint: "refresh_token",
          }),
        });
      }
    } catch (_) {
      // Revocation is best effort. The account is still deleted below, as Apple requires.
    }
    const d = await admin(`/auth/v1/admin/users/${user.id}`, { method: "DELETE" });
    if (!d.ok) return json({ error: "delete failed" }, 500);
    return json({ ok: true });
  } catch (_) {
    return json({ error: "server error" }, 500);
  }
});
