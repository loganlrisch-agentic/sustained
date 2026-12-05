// Copies the web app from ../site into www/ for the native build.
// Everything ships inside the app bundle, so the app works offline from first launch.
import { cpSync, mkdirSync, readFileSync, writeFileSync, rmSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const site = join(here, "..", "..", "site");
const www = join(here, "..", "www");
if (existsSync(www)) rmSync(www, { recursive: true });
mkdirSync(www, { recursive: true });
// The app loads bank.json, then every file it lists, so copy exactly those (a stale hard-coded list broke the build once).
const bank = JSON.parse(readFileSync(join(site, "bank.json"), "utf8"));
for (const f of ["index.html", "bank.json", ...(bank.files || [])]) {
  if (!existsSync(join(site, f))) throw new Error(`site/${f} is missing: run python3 tools/build.py first`);
  cpSync(join(site, f), join(www, f));
}
cpSync(join(site, "fonts"), join(www, "fonts"), { recursive: true }); // bundled fonts, so nothing loads from Google

// App configuration for the native build. The Supabase anon key is a public client key: row-level security
// in supabase/schema.sql decides what each signed-in user can read and write. Never put a service-role key here.
// Without SUPABASE_URL the app runs with no accounts and keeps progress on the phone only.
// With it, sign-in is offered at first launch (skippable), in Settings, and on the Daily Climb results.
const config = {
  native: true,
  // Accept the URL however it was copied from Supabase: drop a trailing /rest/v1/ or /auth/v1/ and any slashes.
  supabaseUrl: (process.env.SUPABASE_URL || "").trim().replace(/\/(rest|auth|functions)\/v1\/?$/, "").replace(/\/+$/, ""),
  supabaseKey: process.env.SUPABASE_ANON_KEY || "",
  siteUrl: process.env.SITE_URL || "",
  requireAccount: process.env.REQUIRE_ACCOUNT === "true", // sign-in is optional unless this is set to "true"
};
const html = readFileSync(join(www, "index.html"), "utf8")
  .replace("<head>", `<head>\n<script>window.APP_CONFIG=${JSON.stringify(config)};</script>`);
writeFileSync(join(www, "index.html"), html);
console.log("www/ built from ../site", { ...config, supabaseKey: config.supabaseKey ? "(set)" : "" });
