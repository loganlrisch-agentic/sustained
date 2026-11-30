# LSAT Reps

Gamified LSAT Logical Reasoning practice for phones. Every question is original, written in the official format and checked before it ships.

## Layout

- `content/` holds the hand-written questions, the frames (arguments, paradoxes, dialogues, structure, method, MSS), lessons, drills, and the domains used by the generators.
- `tools/` holds the generators and checks:
  - `gen_formal.py` builds the formal-logic questions, each verified by exhaustive model checking.
  - `gen_frames.py` builds questions from the reviewed frames.
  - `build.py` validates everything and writes `site/bank.json`.
- `site/` is the web app: a single `index.html` plus the JSON question files. It also runs as a Claude artifact.
- `app/` is the iOS app shell (Capacitor 9, Swift Package Manager). `npm run sync` copies `site/` into the iOS project.
- `server/` holds the serverless tutor endpoint for the app's Ask Claude feature (Vercel).
- `LAUNCH.md` is the App Store launch plan and checklist.

## Accuracy process

- Formal questions are model-checked: exactly one choice follows, and every wrong choice provably fails.
- Frame-based and hand-written questions go through blind review. An independent reviewer answers each question without the key, then audits the key, every explanation, and every trap tag.

LSAT® is a registered trademark of the Law School Admission Council, Inc., which is not affiliated with, and does not endorse, this product.
