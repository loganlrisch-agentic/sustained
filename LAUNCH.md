# App Store launch plan

Working name: LSAT Reps (the final name is still open; see step 2).

## Steps only Logan can do

1. **Join the Apple Developer Program as an individual.** $99 a year, using an Apple ID with two-factor authentication. Individual accounts are usually approved within a day, and the App Store lists your legal name as the seller. Switching to an organization later needs an LLC and a D-U-N-S number.
2. **Pick the app's name.** LSAC's trademark guidelines say not to use LSAT in a product's main title, so lead with a brand of your own. BulletPrep is listed as "BulletPrep: LSAT®". Have a lawyer check the name and the marketing copy before launch.
3. **Create an empty private GitHub repo** under `loganlrisch-agentic` (for example `lsat-reps`). Keep it private: the question bank is the product. Then tell Claude the name so it can push this project.
4. **In App Store Connect, accept the Paid Apps agreement and add tax and banking details.** Apple won't let you sell subscriptions until these are done.
5. **Create an App Store Connect API key** (Users and Access → Integrations → App Store Connect API, with App Manager access). Keep the `.p8` file, the Key ID, and the Issuer ID. They let a cloud Mac build, sign, and upload the app, so you never need a Mac yourself.

## What gets built next (Claude)

- **Cloud builds:** a GitHub Actions workflow on a macOS runner that builds the app and uploads it to TestFlight. You install test builds on your iPhone through the TestFlight app.
- **Subscriptions:** monthly and yearly products in App Store Connect, a paywall screen, a free tier, and a Restore Purchases button.
- **Tutor server:** deploy `server/api/ask.js` to Vercel with your Anthropic API key. Add a subscription check and per-user rate limits so no one can run up your bill.
- **Legal pages:** a privacy policy and terms of use, hosted at public URLs.
- **Store assets:** app icon, launch screen, screenshots, description, and keywords.
- **App polish:** onboarding, a test-date picker in place of the built-in April 2027 dates, and a "not official LSAT questions" note on the paywall.

## Rules this app has to meet

| Guideline | What it means here | Status |
|---|---|---|
| 4.2 Minimum functionality | It can't be "just a website." The app bundles all content offline and adds native features. | Haptics and daily reminders are done. In-app purchase is next. |
| 3.1.1 and 3.1.2 Subscriptions | Digital content is sold through Apple's in-app purchase, with clear price and terms before purchase, Restore Purchases, and links to terms and privacy. | To do |
| 5.1.2(i) Third-party AI | You must get explicit permission before sending data to Anthropic. | Done: a consent screen appears before the first Ask Claude. |
| 5.1.1 Privacy | You need a privacy policy URL and accurate App Privacy answers. Leaving accounts out of version 1 keeps this simple. | Policy to do |
| 2.3 Accurate metadata | Screenshots must show the real app, and nothing can suggest the questions are official. | To do at submission |
| 4.3 Spam and low quality | You have to show what's different from other LSAT apps: sub-type drills, verified explanations, and the game loop. | Covered by the description |
| Trademark | The LSAC disclaimer appears in the app and on the listing. | Done in the app |

## Review timing

Apple's goal is to review half of submissions within 24 hours and 90 percent within 48 hours, though some developers reported longer waits in 2026. Plan for at least one round of rejection and resubmission. First-time apps, especially web-based ones, often get one.

## Commands

```
python3 tools/gen_formal.py && python3 tools/gen_frames.py && python3 tools/build.py   # regenerate and validate the bank
cd app && npm install && npm run sync                                                 # copy the web app into the iOS project (Capacitor 9 needs Node 24+)
```
