# Sustained (App Store: SustainedPrep: LR Practice)

**[Download SustainedPrep on the App Store](https://apps.apple.com/us/app/sustainedprep-lr-practice/id6843133713)**

LSAT® Logical Reasoning prep built to keep your attention. Every question is original, written in the official format, and checked before it ships. Every answer choice comes with an explanation that names the trap in standard LSAT terms.

## Layout

- `content/` holds the hand-written questions, the frames (arguments, paradoxes, dialogues, structure, method, MSS), lessons, drills, and the domains used by the generators.
- `tools/` holds the generators and checks:
  - `gen_formal.py` builds the formal-logic questions, each verified by exhaustive model checking.
  - `gen_frames.py` builds questions from the reviewed frames.
  - `gen_hard.py` builds the hard-tier questions (model-checked quantifier and conditional patterns) and merges the hand-written hard questions from `content/hard.json`.
  - `build.py` validates everything and writes `site/bank.json`.
- `site/` is the app itself: a single `index.html` plus the JSON question files. It also runs as a Claude artifact.
- `app/` is the iOS shell (Capacitor 9, Swift Package Manager). `npm run sync` copies `site/` into the iOS project. `app/ios/App/App/SustainedPlugin.swift` handles subscriptions (StoreKit 2) and Sign in with Apple.
- `supabase/schema.sql` sets up accounts, synced progress, and Daily Climb results with row-level security. `supabase/functions/` holds the two server functions that store and revoke Sign in with Apple tokens and delete accounts.
- `web/` holds the privacy policy, terms, and support pages (static, for Vercel).
- `.github/workflows/ios.yml` compile-checks native changes and, when run by hand, signs and uploads a build to TestFlight.
- `LAUNCH.md` is the App Store launch plan and checklist.

## Daily Climb

Five questions a day, the same five for every player: one super easy, one easy, one medium, one hard, then one super hard, each picked by a date seed. One of fifteen mountain scenes each day. One miss ends the climb, and five in a row reaches the summit. Leaving mid-climb pauses it, and closing the app after a miss ends it. Signed-in players post one result per day, and the chart shows how everyone did. Without accounts, the chart shows the player's own last 30 days and says so.

## Accuracy process

- Formal questions are model-checked: exactly one choice follows, and every wrong choice provably fails.
- Frame-based and hand-written questions go through blind review. An independent reviewer answers each question without the key, then audits the key, every explanation, and every trap tag.

LSAT® is a registered trademark of the Law School Admission Council, Inc., which is not affiliated with, and does not endorse, this product.
