# App Store launch plan

App Store name: **SustainedPrep: LR Practice** (26 of 30 characters). Subtitle: **Daily practice for the LSAT®** (28 of 30), which keeps the app in "LSAT" searches without the trademark in the name. The label under the icon stays "Sustained" so it doesn't get cut off. Bundle ID: `com.loganrisch.sustained`.

Keep "LSAT® Prep" out of every title: LSAT Prep® is its own LSAC registered trademark. LSAC's guidelines want the mark kept separate from the brand, the ® on it, the non-affiliation disclaimer in the store description, and LSAT® set smaller and in a different color than the brand in screenshots and ads.

## Steps only Logan can do

1. **Join the Apple Developer Program as an individual** ($99 a year). Enroll in the Apple Developer app on your iPhone. If the ID check won't take your vertical license, don't keep retrying: use your passport or a horizontal license, or ask Apple Developer Support for manual verification.
2. **Have a trademark lawyer check the name and the marketing copy.** LSAC says any use of its marks with a non-LSAC product needs its permission, so following its guidelines lowers the risk but doesn't remove it.
3. **In App Store Connect, accept the Paid Apps Agreement** (Business) and add the W-9 tax form and your bank account. Subscriptions can't be sold, or tested in TestFlight, until the agreement shows **Active**, which can take a day or two, so do this first.
   - On the same Business page, answer the **Digital Services Act** trader question. Selling subscriptions makes you a trader, and Apple then shows your address, phone and email on EU storefronts. If you'd rather not publish those yet, untick the EU countries under Pricing and Availability and add them later.
4. **Register the bundle ID** at developer.apple.com/account, under Identifiers. Choose App IDs, then App, and enter `com.loganrisch.sustained`. Under Capabilities, check **Sign in with Apple**.
5. **Create the app** in App Store Connect: Apps, +, New App, with the name above (done: SustainedPrep: LR Practice), bundle ID `com.loganrisch.sustained`, and SKU `sustainedprep`.
6. **Create the subscriptions.** In the app's page, go to Subscriptions, make a group named "Sustained Pro", and add two auto-renewable subscriptions:
   - `sustained.pro.monthly`, 1 month, $19.99, with a **1-week free trial**
   - `sustained.pro.yearly`, 1 year, $119.99

   To add the trial, open the monthly subscription, go to Subscription Prices, and add an **Introductory Offer**: Free Trial, 1 week, all countries, starting today with no end date. When the week ends, the subscriber moves onto the monthly plan automatically unless they cancel. Apple gives each person one introductory offer per subscription group, and the paywall only shows the trial to people who are still eligible. For them it opens with the monthly plan selected, the button reads "Start free trial", and a line under it says when they'll be charged and how to avoid it.

   Give each a display name ("Sustained Pro Monthly", "Sustained Pro Yearly"), a description, and a review screenshot of the paywall. The paywall reads prices from the App Store, so changing a price later needs no app update. The yearly plan shows its real saving against monthly ("Save 50%") in smaller type than the price. Apple rejects paywalls where a discount, trial, or per-month figure is more prominent than the amount actually billed, so the billed price is always the largest number. If you add an introductory offer later, the paywall shows it as "Launch offer: $X for your first year, then $Y a year" under the regular price.
7. **Create an App Store Connect API key** (Users and Access, then Integrations, then App Store Connect API) with **Admin** access, so the cloud Mac can create signing certificates. Download the `.p8` file (you only get one chance) and note the Key ID, the Issuer ID, and your Team ID (shown under Membership at developer.apple.com/account).
8. **Add the key to GitHub.** In the `sustained` repo, open Settings, then Secrets and variables, then Actions. Add the secrets `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8` (paste the whole file's text), and `APPLE_TEAM_ID`. Never paste the key into a chat.
9. **Set up accounts (Supabase, free to start).**
   1. Create a project at supabase.com.
   2. In the SQL editor, paste and run `supabase/schema.sql`.
   3. In Authentication, open Providers. Turn on **Apple** and add `com.loganrisch.sustained` under Client IDs. For email sign-in, edit the Magic Link email template so it includes the code, `{{ .Token }}`.
   4. Before launch, add your own email sender under SMTP settings. Supabase's built-in sender only allows a few emails an hour, and a reviewer whose code never arrives will reject the app.
   5. Copy the Project URL and the anon public key into GitHub repository **variables**: `SUPABASE_URL` and `SUPABASE_ANON_KEY`.
   6. **Revoking Sign in with Apple on account deletion** (Apple technote TN3194). At developer.apple.com, open Keys, add a key with **Sign in with Apple** enabled, link it to the app's ID, and download the `.p8`. In Supabase, open Edge Functions and deploy `supabase/functions/apple-token` and `supabase/functions/delete-account` by pasting each `index.ts` into the dashboard editor. Then add the secrets `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_PRIVATE_KEY` (the `.p8` text), and `APPLE_CLIENT_ID` = `com.loganrisch.sustained`.
   7. Keep the project awake. Supabase has paused free projects after about a week without activity, so check its current policy, and keep the project active or on a paid plan while Apple reviews the app.
10. **Host the legal pages (Vercel, free).** Import the repo as a new project with Root Directory set to `web` and deploy. Add the address it gives you as the GitHub variable `SITE_URL`. Use `SITE_URL/privacy.html` as the Privacy Policy URL and `SITE_URL` as the Support URL in App Store Connect.
11. **Build.** In GitHub, open Actions, then iOS build, then Run workflow. About 15 minutes later the build appears in TestFlight. Install it from the TestFlight app on your iPhone. No Mac or registered iPhone is needed: each run makes a temporary App Store signing certificate with the API key and revokes it afterward (`tools/ci_signing.py`). The first upload went through on Dec 4 (build 7).

## Before you submit: the common rejection reasons, checked

No one can promise approval, since a person reviews every app and Apple's own checklist says following it doesn't guarantee a pass. These are the reasons apps get rejected most often, and where Sustained stands on each.

| Common rejection | Where Sustained stands | Your part |
|---|---|---|
| Crashes and bugs (2.1) | Automated tests cover the climb, practice, paywall, purchase, restore, sign-in, sign-out, and account deletion. The iOS code compiles on a cloud Mac. | Test the TestFlight build on your iPhone: a full climb, practice, both plans in sandbox, Restore, Sign in with Apple, an email code, Delete account, and airplane mode. |
| Placeholder content or broken links (2.1, 2.3) | No placeholders in the app. The upload refuses to run while the web pages still say "[support email]" or `SITE_URL` is missing. | Deploy `web/`. |
| Reviewer can't reach features (2.1) | Sign-in is optional, so no demo account is needed. Paid features unlock with a sandbox purchase. | Paste the review notes below. |
| In-app purchases not reviewable (2.1(b)) | The paywall opens from Settings, the Drill tab, and after the 5 free questions. | Attach both subscriptions to the first version, each "Ready to Submit" with a paywall screenshot. |
| Subscription disclosures (3.1.2) | The paywall shows each plan's name, length, and price, with the billed price largest and the renewal terms. It also has Restore purchases and Terms and Privacy links. | End the App Store description with the Terms and Privacy links below. |
| Misleading pricing (3.1.2, 5.6) | The "Save 50%" figure is computed from live prices and set smaller than the price. | Don't add crossed-out "was" prices that no one pays. |
| Privacy policy (5.1.1(i)) | Linked in the paywall and in Settings. The policy covers what's collected, who processes it, how long it's kept, and how to delete it. | Put `SITE_URL/privacy.html` in the Privacy Policy field. |
| App Privacy answers and privacy manifest | The app ships a privacy manifest declaring email, user ID, product interaction, and practice data, all linked to the user, used only for app functionality, and not used for tracking. | Give the same answers in App Store Connect's App Privacy section. |
| Account sign-in and deletion (5.1.1(v)) | Sign-in is optional. Delete account is in Settings, and Sign in with Apple access is revoked with Apple on deletion. | Do Supabase step 6 above. |
| Sign in with Apple (4.8) | Offered first, styled the way Apple requires, and limited to name and email. | Turn on the capability (step 4). |
| Minimum functionality, "just a website" (4.2) | All content works offline. Native purchases, Sign in with Apple, haptics, and reminders. Pinch-zoom and text-selection callouts are off, so it doesn't feel like a web page. | Nothing |
| Screenshots (2.3.3) | | Show the app in use: the climb, a question with its explanations, the projected score, and the Drill tab. Don't show only the sign-in screen. The app runs on iPhone and iPad, in portrait and landscape, so upload both iPhone 6.9" screenshots (1320 × 2868) and 13" iPad screenshots (2064 × 2752). `python3 tools/store_shots.py` makes both sets from the real app. |
| Name and keywords (2.3.7) | "SustainedPrep: LR Practice" is 26 characters, with LSAT® only in the subtitle. | Keep prices, "free," and other apps' names out of the name, subtitle, and keywords. |
| Accuracy of claims (2.3.1) | The app says the questions are original and not official LSAT questions, and that the projected score is an estimate. | Don't claim "official" questions or guaranteed score gains in the listing. |
| Trademark (5.2) | LSAT® is used only to say what the app prepares for, with LSAC's disclaimer in the app and on the web pages. | Put the disclaimer in the description. LSAT® is already kept out of the name. |
| Backend down during review (2.1) | | Keep Supabase and the Vercel site live until approval. |
| Export compliance | The app declares standard encryption only (HTTPS), so builds skip the export questions. | Nothing |
| Age rating | No objectionable content. | Answer "None" throughout for a 4+ rating. |

### Review notes (paste into App Review Information)

> Sustained is LSAT® Logical Reasoning practice with original questions. No account is required: tap "Not now" on the first screen. Optional sign-in (Sign in with Apple or an email code) syncs progress and adds the user's Daily Climb to that day's results. Accounts can be deleted in Settings > Delete account.
>
> Free users get 5 questions a day. Daily Climb questions count toward those 5, but a free user can always finish the day's climb even if it takes them past 5. They also get the Island tab, a village they build with shells earned by answering questions elsewhere in the app (no questions are answered on the Island). Sustained Pro (monthly with a 1-week free trial, or yearly; both auto-renew) unlocks unlimited questions (free users can still drill any question type or sub-type within their 5), the Hard set, timed sections, and the games: Football, Tower Defense, and the daily Grand Prix, plus Chapters Two to Ten of Vael, a story mode whose first chapter is free. To reach the paywall, answer 5 practice questions, or open Settings > Sustained Pro, or tap "Go unlimited" in the Drill tab. Restore purchases is on the paywall and in Settings.
>
> LSAT® is a registered trademark of the Law School Admission Council, which is not affiliated with and does not endorse this app. "LSAT" is used only to identify the exam the app prepares for, and all practice questions are original.

### End of the App Store description

> LSAT® is a registered trademark of the Law School Admission Council, Inc., which is not affiliated with, and does not endorse, this product. All questions are original practice questions, not official LSAT questions.
>
> Terms of Use: https://www.apple.com/legal/internet-services/itunes/dev/stdeula/
> Privacy Policy: (your SITE_URL)/privacy.html

## Already built

- Daily Climb with a mountain that changes every day, hard questions on the top four steps, and live "how everyone did today" results tied to accounts.
- Optional accounts: Sign in with Apple and email codes, progress synced to the account, sign out, and account deletion in Settings (required by guideline 5.1.1(v)), with Sign in with Apple revoked on deletion. Without an account, progress stays on the phone and the climb chart shows your own results.
- Subscriptions: StoreKit 2, with a paywall (prices, terms, renewal wording, Restore purchases, links to the terms and privacy policy) and a free tier of 5 questions a day (Daily Climb answers count toward them, and the climb can always be finished). Pro adds unlimited questions, the Hard set, timed sections, and the games.
- App icon, splash screen, haptics, daily reminders, the export-compliance flag, a privacy manifest, iPhone and iPad layouts, and fifteen daily mountain scenes.
- The Island tab (free), Vael (a 3D story mode in ten chapters with Kitewing, a match game played inside the story; Chapter One free, Chapters Two to Ten and Kitewing Pro) and three Pro games: Football, Tower Defense and the daily Grand Prix.
- Cloud build that compile-checks native changes and, when run by hand, signs and uploads to TestFlight.
- Privacy policy, terms, and support pages in `web/`.

## Rules this app has to meet

| Guideline | What it means here | Status |
|---|---|---|
| 4.2 Minimum functionality | It can't be "just a website." | Native purchases, Sign in with Apple, haptics, reminders, offline content. Done. |
| 3.1.1 and 3.1.2 Subscriptions | In-app purchase only, with clear price, period, and renewal terms before purchase, Restore Purchases, and terms and privacy links. | Done in the paywall |
| 4.8 Login services | An app that offers third-party sign-in must also offer Sign in with Apple. | Done |
| 5.1.1(v) Account sign-in | Account deletion must be available in the app. Apps without significant account-based features must let people use the app without signing in. | Done. Sign-in is optional: it's offered once at first launch with "Not now," and again in Settings and on the Daily Climb results. Setting the variable `REQUIRE_ACCOUNT=true` would make it required. |
| 5.1.1 Privacy | A privacy policy URL and accurate App Privacy answers. | Policy written. App Privacy answers: Contact Info (email), Identifiers (user ID), User Content (practice progress), Usage Data (product interaction), all linked to the user, used only for app functionality, and not used for tracking. |
| 2.3 Accurate metadata | Screenshots must show the real app, and nothing can suggest the questions are official. | To do at submission |
| 4.3 Spam | Show what's different from other LSAT apps. | The Daily Climb, sub-type drills, an explanation for every choice, and the projected score |
| Trademark | The LSAC disclaimer in the app and on the listing. | Done in the app and on the web pages |

## Review timing

Apple's goal is to review half of submissions within 24 hours and 90 percent within 48 hours, though some developers reported longer waits in 2026. Plan for at least one round of rejection and resubmission. First-time apps, especially web-based ones, often get one. In recent years Apple has kept reviewing through the holidays but warned that reviews take longer in the days before Christmas, so for a late-December launch, submit by about December 15.

## Commands

```
python3 tools/gen_formal.py && python3 tools/gen_frames.py && python3 tools/gen_hard.py && python3 tools/build.py   # regenerate and validate the bank
cd app && npm install && npm run sync                                                                                 # copy the web app into the iOS project (Capacitor 9 needs Node 24+)
```
