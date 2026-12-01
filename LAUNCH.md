# App Store launch plan

App Store name: **SustainedPrep: For the LSAT®** (28 of 30 characters). The label under the icon stays "Sustained" so it doesn't get cut off. Bundle ID: `com.loganrisch.sustained`.

Keep "LSAT® Prep" out of every title: LSAT Prep® is its own LSAC registered trademark. LSAC's guidelines want the mark kept separate from the brand, the ® on it, the non-affiliation disclaimer in the store description, and LSAT® set smaller and in a different color than the brand in screenshots and ads.

## Steps only Logan can do

1. **Join the Apple Developer Program as an individual.** It costs $99 a year and needs an Apple ID with two-factor authentication. Individual accounts are usually approved within a day, and the App Store lists your legal name as the seller. Switching to an organization later needs an LLC and a D-U-N-S number.
2. **Have a trademark lawyer check the name and the marketing copy.** LSAC says any use of its marks with a non-LSAC product needs its permission, so following its guidelines lowers the risk but doesn't remove it.
3. **In App Store Connect, accept the Paid Apps agreement and add tax and banking details.** Apple won't let you sell subscriptions until these are done.
4. **Create an App Store Connect API key** (Users and Access → Integrations → App Store Connect API, with App Manager access). Keep the `.p8` file, the Key ID, and the Issuer ID. They let a cloud Mac build, sign, and upload the app, so you never need a Mac yourself.
5. **Turn on "how everyone did today" for the Daily Climb.**
   1. Create a Redis database at upstash.com (the free plan is enough to start) and copy its REST URL and REST token.
   2. In Vercel, import the `sustained` GitHub repo as a new project and set its Root Directory to `server`.
   3. Add two environment variables, `UPSTASH_REDIS_REST_URL` and `UPSTASH_REDIS_REST_TOKEN`, then deploy.
   4. Send Claude the deployed address, which looks like `https://<project>.vercel.app/api/daily`. It goes into the app build as `DAILY_URL`.

## What gets built next (Claude)

- **Cloud builds:** a GitHub Actions workflow on a macOS runner that builds the app and uploads it to TestFlight. You install test builds on your iPhone through the TestFlight app.
- **Subscriptions:** monthly and yearly products in App Store Connect, a paywall screen, a free tier, and a Restore Purchases button.
- **Legal pages:** a privacy policy and terms of use, hosted at public URLs.
- **Store assets:** app icon, launch screen, screenshots, description, and keywords.
- **App polish:** onboarding, a test-date picker in place of the built-in April 2027 dates, and a "not official LSAT questions" note on the paywall.

## Rules this app has to meet

| Guideline | What it means here | Status |
|---|---|---|
| 4.2 Minimum functionality | It can't be "just a website." The app bundles all content offline and adds native features. | Haptics, daily reminders, and the live Daily Climb are done. In-app purchase is next. |
| 3.1.1 and 3.1.2 Subscriptions | Digital content is sold through Apple's in-app purchase, with clear price and terms before purchase, Restore Purchases, and links to terms and privacy. | To do |
| 5.1.1 Privacy | You need a privacy policy URL and accurate App Privacy answers. The only data that leaves the phone is the day's climb result with a random install ID: no account, name, or email. Declare it as Usage Data (Product Interaction) and Identifiers (Device ID), not linked to the user and not used for tracking. | Policy to do |
| 2.3 Accurate metadata | Screenshots must show the real app, and nothing can suggest the questions are official. | To do at submission |
| 4.3 Spam and low quality | You have to show what's different from other LSAT apps: the Daily Climb, sub-type drills, an explanation for every answer choice, and the projected LR score. | Covered by the description |
| Trademark | The LSAC disclaimer appears in the app and on the listing. | Done in the app |

## Review timing

Apple's goal is to review half of submissions within 24 hours and 90 percent within 48 hours, though some developers reported longer waits in 2026. Plan for at least one round of rejection and resubmission. First-time apps, especially web-based ones, often get one.

## Commands

```
python3 tools/gen_formal.py && python3 tools/gen_frames.py && python3 tools/build.py   # regenerate and validate the bank
cd app && npm install && DAILY_URL=https://<project>.vercel.app/api/daily npm run sync   # copy the web app into the iOS project (Capacitor 9 needs Node 24+)
```
