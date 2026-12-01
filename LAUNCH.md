# App Store launch plan

App Store name: **SustainedPrep: For the LSAT®** (28 of 30 characters). The label under the icon stays "Sustained" so it doesn't get cut off. Bundle ID: `com.loganrisch.sustained`.

Keep "LSAT® Prep" out of every title: LSAT Prep® is its own LSAC registered trademark. LSAC's guidelines want the mark kept separate from the brand, the ® on it, the non-affiliation disclaimer in the store description, and LSAT® set smaller and in a different color than the brand in screenshots and ads.

## Steps only Logan can do

1. **Join the Apple Developer Program as an individual** ($99 a year). Enroll in the Apple Developer app on your iPhone. If the ID check won't take your vertical license, don't keep retrying: use your passport or a horizontal license, or ask Apple Developer Support for manual verification.
2. **Have a trademark lawyer check the name and the marketing copy.** LSAC says any use of its marks with a non-LSAC product needs its permission, so following its guidelines lowers the risk but doesn't remove it.
3. **In App Store Connect, accept the Paid Apps Agreement** (Business) and add the W-9 tax form and your bank account. Subscriptions can't be sold until this is done.
4. **Register the bundle ID** at developer.apple.com/account, under Identifiers. Choose App IDs, then App, and enter `com.loganrisch.sustained`. Under Capabilities, check **Sign in with Apple**.
5. **Create the app** in App Store Connect: Apps, +, New App, with the name above, bundle ID `com.loganrisch.sustained`, and SKU `sustainedprep`.
6. **Create the subscriptions.** In the app's page, go to Subscriptions, make a group named "Sustained Pro", and add two auto-renewable subscriptions:
   - `sustained.pro.monthly`, 1 month, $14.99
   - `sustained.pro.yearly`, 1 year, $39.99

   The paywall reads prices from the App Store, so changing a price later needs no app update. The yearly plan automatically shows its real saving against monthly ("Save 78%"). To show a crossed-out launch price as well, set the yearly regular price higher (for example $79.99) and add a $39.99 pay-up-front introductory offer for the first year. The paywall then shows ~~$79.99~~ $39.99 on its own. A crossed-out price has to be one people actually pay after the offer, or Apple can reject the app and it may break consumer-protection rules.
7. **Create an App Store Connect API key** (Users and Access, then Integrations, then App Store Connect API) with **Admin** access, so the cloud Mac can create signing certificates. Download the `.p8` file (you only get one chance) and note the Key ID, the Issuer ID, and your Team ID (shown under Membership at developer.apple.com/account).
8. **Add the key to GitHub.** In the `sustained` repo, open Settings, then Secrets and variables, then Actions. Add the secrets `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8` (paste the whole file's text), and `APPLE_TEAM_ID`. Never paste the key into a chat.
9. **Set up accounts (Supabase, free to start).**
   1. Create a project at supabase.com.
   2. In the SQL editor, paste and run `supabase/schema.sql`.
   3. In Authentication, open Providers. Turn on **Apple** and add `com.loganrisch.sustained` under Client IDs. For email sign-in, edit the Magic Link email template so it includes the code, `{{ .Token }}`.
   4. Before launch, add your own email sender under SMTP settings. Supabase's built-in sender only allows a few emails an hour.
   5. Copy the Project URL and the anon public key into GitHub repository **variables**: `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
10. **Host the legal pages (Vercel, free).** Import the repo as a new project with Root Directory set to `web` and deploy. Add the address it gives you as the GitHub variable `SITE_URL`. Use `SITE_URL/privacy.html` as the Privacy Policy URL and `SITE_URL` as the Support URL in App Store Connect. First, send Claude your support email to put in those pages.
11. **Build.** In GitHub, open Actions, then iOS build, then Run workflow. About 15 minutes later the build appears in TestFlight. Install it from the TestFlight app on your iPhone.

## Already built

- Daily Climb with a mountain that changes every day, hard questions on the top four steps, and live "how everyone did today" results tied to accounts.
- Accounts: Sign in with Apple and email codes, progress synced to the account, sign out, and account deletion in Settings (required by guideline 5.1.1(v)).
- Subscriptions: StoreKit 2, with a paywall (prices, terms, renewal wording, Restore purchases, links to the terms and privacy policy) and a free tier of the Daily Climb plus 15 practice questions a day. Pro adds unlimited questions, sub-type drills, the Hard set, and Blitz.
- App icon, splash screen, haptics, daily reminders, and the export-compliance flag.
- Cloud build that compile-checks native changes and, when run by hand, signs and uploads to TestFlight.
- Privacy policy, terms, and support pages in `web/`.

## Rules this app has to meet

| Guideline | What it means here | Status |
|---|---|---|
| 4.2 Minimum functionality | It can't be "just a website." | Native purchases, Sign in with Apple, haptics, reminders, offline content. Done. |
| 3.1.1 and 3.1.2 Subscriptions | In-app purchase only, with clear price, period, and renewal terms before purchase, Restore Purchases, and terms and privacy links. | Done in the paywall |
| 4.8 Login services | An app that offers third-party sign-in must also offer Sign in with Apple. | Done |
| 5.1.1(v) Account sign-in | Account deletion must be available in the app. Apps without significant account-based features must let people use the app without signing in. | Deletion done. **Risk:** sign-in is required right now. Progress sync and the leaderboard make the case for it, but if review objects, setting the variable `REQUIRE_ACCOUNT=false` makes sign-in optional with no other change. |
| 5.1.1 Privacy | A privacy policy URL and accurate App Privacy answers. | Policy written (needs your support email). App Privacy answers: Contact Info (email), Identifiers (user ID), User Content (practice progress), Usage Data (product interaction), all linked to the user, used only for app functionality, and not used for tracking. |
| 2.3 Accurate metadata | Screenshots must show the real app, and nothing can suggest the questions are official. | To do at submission |
| 4.3 Spam | Show what's different from other LSAT apps. | The Daily Climb, sub-type drills, an explanation for every choice, and the projected score |
| Trademark | The LSAC disclaimer in the app and on the listing. | Done in the app and on the web pages |

## Review timing

Apple's goal is to review half of submissions within 24 hours and 90 percent within 48 hours, though some developers reported longer waits in 2026. Plan for at least one round of rejection and resubmission. First-time apps, especially web-based ones, often get one.

## Commands

```
python3 tools/gen_formal.py && python3 tools/gen_frames.py && python3 tools/gen_hard.py && python3 tools/build.py   # regenerate and validate the bank
cd app && npm install && npm run sync                                                                                 # copy the web app into the iOS project (Capacitor 9 needs Node 24+)
```
