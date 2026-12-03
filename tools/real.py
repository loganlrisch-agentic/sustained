"""Parse the hand-written questions in content/real/*.txt and write site/q-real.json.

Every question here is original and follows a real LSAT pattern: official stem wording,
the argument structures the test uses, and wrong answers built on the test's standard traps.
The hand-written hard questions in content/hard.json are merged in as well.

Block format (blank lines between blocks are optional):

    === r-mbt-01 | mbt-cond | medium | conditional
    S: Stimulus. Continuation lines are joined with a space; a line that starts with a
       speaker label ("Ana: ...") starts a new line, for dialogues.
    Q: Stem.
    A: Choice text || trap-tag || Why this choice is wrong.
    B*: Choice text || Correct. Why it is right.
    C: ...
    T: Takeaway.

A star after the letter marks the key. Lines starting with # are comments.
Straight quotes are converted to typographic ones.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "content" / "real"
SPEAKER = re.compile(r"^[A-Z][A-Za-z.’' -]{0,40}:\s")


def smart(s):
    s = re.sub(r"(\w)'(\w)", r"\1’\2", s)          # don't, Mara's
    s = re.sub(r"(\w)'", r"\1’", s)                 # players'
    s = re.sub(r"(^|[\s(\[—-])'", r"\1‘", s)        # opening single
    s = s.replace("'", "’")
    s = re.sub(r'(^|[\s(\[—-])"', r"\1“", s)
    s = s.replace('"', "”")
    return s.replace(" -- ", "—")


def parse_file(path, subs):
    qs, cur, field = [], None, None
    lines = path.read_text().splitlines()
    for n, raw in enumerate(lines, 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        where = f"{path.name}:{n}"
        if line.startswith("==="):
            parts = [p.strip() for p in line[3:].split("|")]
            if len(parts) != 4:
                raise SystemExit(f"{where}: header needs id | sub | diff | concepts")
            qid, sub, diff, concepts = parts
            if sub not in subs:
                raise SystemExit(f"{where}: unknown sub-type {sub}")
            cur = {"id": qid, "type": subs[sub][0], "sub": sub, "diff": diff,
                   "concepts": [c.strip() for c in concepts.split(",") if c.strip()],
                   "stim": "", "stem": "", "ch": [None] * 5, "trap": [None] * 5, "why": [None] * 5,
                   "ans": None, "take": "", "src": "hand", "_where": where}
            qs.append(cur)
            field = None
            continue
        if cur is None:
            raise SystemExit(f"{where}: text before the first === header")
        m = re.match(r"^([SQT]|[A-E]\*?):\s?(.*)$", line)
        if m:
            tag, text = m.group(1), m.group(2).strip()
            if tag == "S":
                cur["stim"], field = text, "S"
            elif tag == "Q":
                cur["stem"], field = text, "Q"
            elif tag == "T":
                cur["take"], field = text, "T"
            else:
                k = "ABCDE".index(tag[0])
                bits = [b.strip() for b in text.split("||")]
                if tag.endswith("*"):
                    if len(bits) != 2:
                        raise SystemExit(f"{where}: keyed choice needs 'text || explanation'")
                    cur["ch"][k], cur["why"][k] = bits
                    if cur["ans"] is not None:
                        raise SystemExit(f"{where}: two keys in {cur['id']}")
                    cur["ans"] = k
                else:
                    if len(bits) != 3:
                        raise SystemExit(f"{where}: choice needs 'text || trap || explanation'")
                    cur["ch"][k], cur["trap"][k], cur["why"][k] = bits
                field = ("C", k)
            continue
        # continuation line
        text = line.strip()
        if field == "S":
            cur["stim"] += ("\n" if SPEAKER.match(text) else " ") + text
        elif field == "Q":
            cur["stem"] += " " + text
        elif field == "T":
            cur["take"] += " " + text
        elif isinstance(field, tuple):
            k = field[1]
            cur["why"][k] += " " + text
        else:
            raise SystemExit(f"{where}: stray line")
    for q in qs:
        w = q.pop("_where")
        if q["ans"] is None or any(c is None for c in q["ch"]):
            raise SystemExit(f"{w}: {q['id']} is missing choices or a key")
        q["stim"] = "\n".join(smart(x) for x in q["stim"].split("\n"))
        q["stem"], q["take"] = smart(q["stem"]), smart(q["take"])
        q["ch"] = [smart(c) for c in q["ch"]]
        q["why"] = [smart(c) for c in q["why"]]
        if "EXCEPT" in q["stem"]:
            q["except"] = True
    return qs


def build(subs):
    out = []
    for path in sorted(SRC.glob("*.txt")):
        out += parse_file(path, subs)
    hard = json.loads((ROOT / "content" / "hard.json").read_text())
    for h in hard:
        q = dict(h)
        q["diff"], q["src"] = "medium", "hand"
        out.append(q)
    dest = ROOT / "site" / "q-real.json"
    dest.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
    return out


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "tools"))
    print("run tools/build.py, which calls this module")
