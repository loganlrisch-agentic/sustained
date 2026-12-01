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
for (const f of ["index.html", "bank.json", "q-formal.json", "q-frames.json"]) cpSync(join(site, f), join(www, f));

// App configuration for the native build. dailyUrl is the deployed Daily Climb results endpoint
// (server/api/daily.js). Without it, the climb still works and charts the player's own results.
const config = { native: true, dailyUrl: process.env.DAILY_URL || "" };
const html = readFileSync(join(www, "index.html"), "utf8")
  .replace("<head>", `<head>\n<script>window.APP_CONFIG=${JSON.stringify(config)};</script>`);
writeFileSync(join(www, "index.html"), html);
console.log("www/ built from ../site", config);
