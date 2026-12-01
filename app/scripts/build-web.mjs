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
for (const f of ["index.html", "bank.json", "q-formal.json", "q-frames.json", "q-hard.json"]) cpSync(join(site, f), join(www, f));

// App configuration for the native build. The Supabase anon key is a public client key: row-level security
// in supabase/schema.sql decides what each signed-in user can read and write. Never put a service-role key here.
// Without SUPABASE_URL the app runs with no accounts and keeps progress on the phone only.
// With it, sign-in is offered at first launch (skippable), in Settings, and on the Daily Climb results.
const config = {
  native: true,
  supabaseUrl: process.env.SUPABASE_URL || "",
  supabaseKey: process.env.SUPABASE_ANON_KEY || "",
  siteUrl: process.env.SITE_URL || "",
  requireAccount: process.env.REQUIRE_ACCOUNT === "true", // sign-in is optional unless this is set to "true"
};
const html = readFileSync(join(www, "index.html"), "utf8")
  .replace("<head>", `<head>\n<script>window.APP_CONFIG=${JSON.stringify(config)};</script>`);
writeFileSync(join(www, "index.html"), html);
console.log("www/ built from ../site", { ...config, supabaseKey: config.supabaseKey ? "(set)" : "" });
