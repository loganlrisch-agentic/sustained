# Sustained

LSAT® Logical Reasoning prep built to keep your attention. Every question is original, written in the official format, and checked before it ships. Every answer choice comes with an explanation that names the trap in standard LSAT terms.

## Layout

- `content/` holds the hand-written questions, the frames (arguments, paradoxes, dialogues, structure, method, MSS), lessons, drills, and the domains used by the generators.
- `tools/` holds the generators and checks:
  - `gen_formal.py` builds the formal-logic questions, each verified by exhaustive model checking.
  - `gen_frames.py` builds questions from the reviewed frames.
  - `build.py` validates everything and writes `site/bank.json`.
- `site/` is the app itself: a single `index.html` plus the JSON question files. It also runs as a Claude artifact.
- `app/` is the iOS shell (Capacitor 9, Swift Package Manager). `npm run sync` copies `site/` into the iOS project.
- `server/api/daily.js` is the Daily Climb results endpoint (Vercel + Upstash Redis). It powers the "how everyone did today" chart.
- `LAUNCH.md` is the App Store launch plan and checklist.

## Daily Climb

Ten questions a day, the same ten for every player. The bank is sorted by difficulty and cut into ten bands, and a date-seeded pick comes from each band, easiest first. One miss ends the climb, and ten in a row reaches the summit. Leaving mid-climb pauses it, and closing the app after a miss ends it. Results post to `server/api/daily.js`. Without that server, the chart shows the player's own last 30 days and says so.

## Accuracy process

- Formal questions are model-checked: exactly one choice follows, and every wrong choice provably fails.
- Frame-based and hand-written questions go through blind review. An independent reviewer answers each question without the key, then audits the key, every explanation, and every trap tag.

LSAT® is a registered trademark of the Law School Admission Council, Inc., which is not affiliated with, and does not endorse, this product.
