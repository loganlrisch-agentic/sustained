"""Build LR questions from hand-written frames and write site/q-frames.json.

Each frame is a stimulus with answer choices that were written and checked one by one:
  frames_arg.json     arguments  -> Weaken, Strengthen, Necessary Assumption, Flaw, Evaluate
  frames_struct.json  arguments  -> Main Conclusion, Role of a Statement
  frames_par.json     paradoxes  -> Explain a Discrepancy (standard and EXCEPT)
  frames_dis.json     dialogues  -> Point of Disagreement, Point of Agreement

The generator only combines choices whose status is fixed in the frame: a weakener is never
offered as a wrong answer to a Weaken question, a resolver is never a wrong answer to a
standard Explain question, and so on. Choice order is shuffled with a fixed seed.
"""
import json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "content"
rng = random.Random(20270408)
OUT, IDS = [], set()


def load(name):
    return json.loads((C / name).read_text())


def poss(sp):
    return sp[0].lower() + sp[1:] + "’s"


def emit(qid, typ, sub, diff, concepts, stim, stem, choices, take, extra=None):
    """choices: list of 5 (text, trap or None, explanation)."""
    assert len(choices) == 5, qid
    assert sum(c[1] is None for c in choices) == 1, qid
    assert len({c[0] for c in choices}) == 5, qid
    assert qid not in IDS, qid
    IDS.add(qid)
    ch = choices[:]
    rng.shuffle(ch)
    ans = next(k for k, c in enumerate(ch) if c[1] is None)
    q = {"id": qid, "type": typ, "sub": sub, "diff": diff, "concepts": concepts, "src": "frame",
         "stim": stim, "stem": stem, "ch": [c[0] for c in ch], "ans": ans,
         "trap": [c[1] for c in ch], "why": [c[2] for c in ch], "take": take}
    if extra:
        q.update(extra)
    OUT.append(q)


def pick(seq, k):
    return rng.sample(list(seq), k)


def rot(stems, i, **kw):
    return stems[i % len(stems)].format(**kw)


# ------------------------------------------------------------------ arguments
W_STEMS = ["Which one of the following, if true, most seriously weakens the argument?",
           "Which one of the following, if true, most undermines the {sp} argument?",
           "Which one of the following, if true, casts the most doubt on the {sp} conclusion?",
           "Which one of the following, if true, most weakens the {sp} reasoning?"]
S_STEMS = ["Which one of the following, if true, most strengthens the argument?",
           "Which one of the following, if true, provides the most support for the {sp} conclusion?",
           "Which one of the following, if true, most strongly supports the {sp} argument?"]
NA_STEMS = ["Which one of the following is an assumption required by the argument?",
            "The {sp} argument depends on assuming which one of the following?",
            "Which one of the following is an assumption on which the {sp} argument relies?"]
FL_STEMS = ["The reasoning in the {sp} argument is flawed because the argument",
            "The {sp} argument is most vulnerable to criticism on the grounds that it",
            "The reasoning in the {sp} argument is most vulnerable to criticism on the grounds that the argument"]
EV_STEMS = ["Which one of the following would it be most useful to know in order to evaluate the argument?",
            "In order to evaluate the {sp} argument, it would be most helpful to know"]

WK_SUB = {"alt": "wkn-alt", "rev": "wkn-rev", "bias": "wkn-sample", "plan": "wkn-plan", "rate": "wkn-rate", "measure": "wkn-measure"}
ST_SUB = {"causal": "str-causal", "sample": "str-sample", "plan": "str-plan", "numbers": "str-evidence"}
NA_SUB = {"causal": "na-defend", "sample": "na-defend", "numbers": "na-defend", "plan": "na-bridge"}
FL_SUB = {"causal": "flaw-causal", "sample": "flaw-sample", "numbers": "flaw-pct"}
EV_SUB = {"causal": "eval-causal", "sample": "eval-sample", "plan": "eval-plan", "numbers": "eval-numbers"}
KIND_CONCEPT = {"causal": ["causal"], "sample": ["sampling"], "numbers": ["numbers"], "plan": []}

TAKE = {
    "wkn-alt": "When an argument infers a cause from a correlation or a sequence of events, the strongest weakener is usually another factor that could have produced the effect.",
    "wkn-rev": "A correlation can run the other way. If the supposed effect could be producing the supposed cause, the causal conclusion is weakened.",
    "wkn-sample": "A survey tells you about the people it reached. Weaken it by showing those people would answer differently from the group the conclusion is about.",
    "wkn-plan": "To weaken a prediction that a plan will work, show that people won’t respond the way the plan needs, or that a side effect cancels the gain.",
    "wkn-rate": "A smaller count doesn’t show a lower rate if there was less activity. Compare rates, not raw numbers.",
    "wkn-measure": "Before trusting a change in a number, check whether what was counted changed: who was included, what qualified, or what was missed. The change may come from the counting, not from the world.",
    "str-causal": "Strengthen a causal claim by ruling out other causes, ruling out reverse causation, or showing the effect tracks the cause: cause absent, effect absent.",
    "str-sample": "Strengthen a survey argument by showing the sample represents the group in the conclusion.",
    "str-plan": "Strengthen a plan by showing that the people it depends on will respond the way it needs.",
    "str-evidence": "Shore up a numbers argument by showing the comparison is fair: the same amount of activity and the same way of counting.",
    "na-defend": "A defender assumption rules out a possibility that would wreck the argument. Negate it: if the argument falls apart, the assumption is required.",
    "na-bridge": "A bridge assumption links the evidence to the conclusion. Negate it, and the evidence no longer bears on the conclusion.",
    "flaw-causal": "Correlation or timing alone doesn’t prove cause. The usual flaw is overlooking another explanation or the possibility that the causation runs the other way.",
    "flaw-sample": "A conclusion about a whole group needs a sample that represents the group. Self-selected or specially chosen samples rarely do.",
    "flaw-pct": "A drop in a count can hide an unchanged or rising rate. Ask how much activity produced the count.",
    "eval-causal": "For a causal claim, ask which came first, whether something else could explain both, and what happened in a comparison group. The useful question is one where one answer helps the argument and the other hurts it.",
    "eval-sample": "For a survey, ask whether the people sampled differ from the group the conclusion is about.",
    "eval-plan": "For a plan, ask whether it reaches the people and the behavior it needs to change.",
    "eval-numbers": "For counts, ask whether the amount of activity or the way of counting changed between the periods compared.",
}

for f in load("frames_arg.json") + load("frames_arg2.json"):
    fid, kind, sp, stim = f["id"], f["kind"], poss(f["sp"]), f["stim"]
    con, tk = KIND_CONCEPT[kind], f.get("tk", {})
    for i, w in enumerate(f["wk"]):
        st = rng.choice(f["st"])
        ch = [(w["t"], None, "Correct. " + w["w"]),
              (st["t"], "opposite", "That would strengthen the argument, not weaken it. " + st["w"])]
        ch += [(x["t"], "out-of-scope", x["w"]) for x in pick(f["irr"], 3)]
        sub = WK_SUB[w["sub"]]
        emit(f"f-{fid}-wk{i+1}", "wkn", sub, "medium" if kind == "numbers" else "easy",
             con, stim, rot(W_STEMS, i + int(fid[1:]), sp=sp), ch, tk.get(f"wk{i+1}", TAKE[sub]))
    for i, s in enumerate(f["st"]):
        wk = rng.choice(f["wk"])
        ch = [(s["t"], None, "Correct. " + s["w"]),
              (wk["t"], "opposite", "That would weaken the argument, not strengthen it. " + wk["w"])]
        ch += [(x["t"], "out-of-scope", x["w"]) for x in pick(f["irr"], 3)]
        sub = ST_SUB[kind]
        emit(f"f-{fid}-st{i+1}", "str", sub, "medium" if kind == "numbers" else "easy", con, stim, rot(S_STEMS, i + int(fid[1:]), sp=sp), ch, tk.get(f"st{i+1}", TAKE[sub]))
    ch = [(f["na"]["t"], None, "Correct. " + f["na"]["w"]),
          (f["nax"]["t"], "too-strong", f["nax"]["w"])]
    ch += [(x["t"], "not-assumed", "The argument doesn’t need this. " + x["w"]) for x in pick(f["irr"], 3)]
    sub = NA_SUB[kind]
    emit(f"f-{fid}-na", "na", sub, "medium", con + ["assumption"], stim, rot(NA_STEMS, int(fid[1:]), sp=sp), ch, tk.get("na", TAKE[sub]))
    if "fl" in f:
        ch = [(f["fl"]["t"], None, "Correct. " + f["fl"]["w"])] + [(x["t"], x["trap"], x["w"]) for x in f["flx"]]
        sub = FL_SUB[kind]
        emit(f"f-{fid}-fl", "flaw", sub, "easy", con, stim, rot(FL_STEMS, int(fid[1:]), sp=sp), ch, tk.get("fl", TAKE[sub]))
    ch = [(f["ev"]["t"], None, "Correct. " + f["ev"]["w"])] + [(x["t"], "out-of-scope", x["w"]) for x in f["evx"]]
    sub = EV_SUB[kind]
    emit(f"f-{fid}-ev", "eval", sub, "medium" if kind == "numbers" else "easy", con, stim, rot(EV_STEMS, int(fid[1:]), sp=sp), ch, tk.get("ev", TAKE[sub]))

# ------------------------------------------------------------------ structure
MC_STEMS = ["Which one of the following most accurately expresses the main conclusion of the {sp} argument?",
            "Which one of the following most accurately expresses the conclusion drawn in the {sp} argument?",
            "Which one of the following most accurately expresses the overall conclusion of the {sp} argument?"]
ROLE_STEMS = ["The claim {c} plays which one of the following roles in the {sp} argument?",
              "Which one of the following most accurately describes the role played in the {sp} argument by the claim {c}?",
              "The claim {c} figures in the {sp} argument in which one of the following ways?"]
DESC = {
    "main": "It is the argument’s main conclusion.",
    "inter": "It is a conclusion that is supported by another claim in the argument and that is used to support the argument’s main conclusion.",
    "prem": "It is offered as direct support for the argument’s main conclusion, and the argument offers no support for it.",
    "prem2": "It is offered as support for a claim that is in turn used to support the argument’s main conclusion.",
    "opp": "It is a view that the argument opposes.",
    "oppev": "It is evidence offered in support of a view that the argument opposes.",
    "conc": "It is a consideration that the argument grants even though it counts against the argument’s main conclusion.",
}
SKIP = {("prem", "prem2"), ("prem2", "prem"), ("conc", "oppev"), ("oppev", "conc")}  # (described, actual)
ASSERTED = ("main", "inter", "prem", "prem2")
REJECTED = ("opp", "oppev", "conc")


def lead(d, a, mc):
    """(trap, explanation lead) for describing a claim whose actual role is a as role d."""
    if d == "main":
        return ("wrong-part" if a in ASSERTED else "opposite"), f"It isn’t the main conclusion, which is that {mc}."
    if d == "inter":
        if a == "main": return "half-right", "It is supported, but it doesn’t go on to support another claim."
        if a == "prem": return "half-right", "It does support the main conclusion, but nothing in the argument supports it, so it isn’t an intermediate conclusion."
        if a == "prem2": return "wrong-part", "It isn’t a conclusion: nothing in the argument supports it. It helps support the main conclusion only through the intermediate conclusion."
        return "opposite", "The argument doesn’t use it to support its own conclusion."
    if d == "prem":
        if a == "main": return "wrong-part", "It is the main conclusion, not support for it."
        if a == "inter": return "half-right", "It does support the main conclusion, but it isn’t unsupported: another claim is offered for it."
        return "opposite", "It doesn’t support the argument’s own conclusion."
    if d == "prem2":
        if a == "main": return "wrong-part", "It is the main conclusion, not support for another claim."
        if a == "inter": return "wrong-part", "It supports the main conclusion directly, and it is itself supported by another claim."
        return "opposite", "The argument doesn’t use it to support its own position."
    if d == "opp":
        if a in ASSERTED: return "opposite", "The argument asserts this claim; it doesn’t oppose it."
        if a == "oppev": return "wrong-part", "It isn’t the opposed view itself; it is evidence offered for that view."
        return "opposite", "The argument grants this point rather than opposing it."
    if d == "oppev":
        if a == "main": return "opposite", "It is the argument’s own position, not evidence for a view the argument opposes."
        if a in ASSERTED: return "opposite", "It supports the argument’s own position, not a view the argument opposes."
        return "wrong-part", "It is the opposed view itself, not evidence offered for it."
    if d == "conc":
        if a == "main": return "opposite", "It is the argument’s own position; it doesn’t count against it."
        if a in ASSERTED: return "opposite", "It supports the argument’s position; it doesn’t count against it."
        return "opposite", "The argument doesn’t grant this view; it opposes it."
    raise ValueError(d)


ROLE_TAKE = {
    "main": "The main conclusion is the claim the premises are offered to support, and it supports nothing further.",
    "inter": "An intermediate conclusion has support coming in and support going out. Indicator words like ‘so’ and ‘thus’ can mark one even when it isn’t the main point.",
    "prem": "A premise supports a conclusion and gets no support of its own in the argument.",
    "prem2": "Some premises support an intermediate conclusion rather than the main conclusion directly. Trace each ‘so’ and ‘thus’ back to what it was drawn from.",
    "opp": "An opposing view is a position the author argues against. It often comes first, followed by ‘but.’",
    "oppev": "Evidence that others offer for a view the author rejects is part of the opposing side, not the author’s own support.",
    "conc": "A concession is a point the author grants even though it cuts against the conclusion. ‘Admittedly,’ ‘it is true that,’ and ‘granted’ often mark one.",
}

for f in load("frames_struct.json"):
    fid, sp = f["id"], poss(f["sp"])
    stim = f["sp"] + ": " + " ".join(s["t"] for s in f["sents"])
    roles = [s["r"] for s in f["sents"]]
    mc = next(s["c"] for s in f["sents"] if s["r"] == "main")
    ch = [(f["mc"], None, "Correct. " + f["mcw"])] + [(x["t"], x["trap"], x["w"]) for x in f["mcx"]]
    emit(f"f-{fid}-mc", "mc", "mc", "medium" if "inter" in roles else "easy", ["structure"], stim,
         rot(MC_STEMS, int(fid[1:]), sp=sp), ch, f["mct"])
    for k, s in enumerate(f["sents"]):
        a = s["r"]
        present = [r for r in dict.fromkeys(roles) if r != a and (r, a) not in SKIP]
        others = [r for r in DESC if r != a and r not in present and (r, a) not in SKIP]
        rng.shuffle(present); rng.shuffle(others)
        wrong = (present + others)[:4]
        ch = [(DESC[a], None, "Correct. " + s["rw"])]
        for d in wrong:
            trap, ld = lead(d, a, mc)
            ch.append((DESC[d], trap, ld + " " + s["rw"]))
        emit(f"f-{fid}-role{k+1}", "role", "role", "easy" if a == "main" else "medium", ["structure"], stim,
             rot(ROLE_STEMS, k + int(fid[1:]), c=("that, " if s.get("ci") else "that ") + s["c"], sp=sp), ch, ROLE_TAKE[a])

# ------------------------------------------------------------------ paradoxes
P_STEMS = ["Which one of the following, if true, most helps to resolve the apparent discrepancy described above?",
           "Which one of the following, if true, most helps to explain the situation described above?",
           "Which one of the following, if true, contributes most to an explanation of the facts described above?",
           "Which one of the following, if true, most helps to reconcile the facts described above?"]
PX_STEMS = ["Each of the following, if true, helps to explain why {ex} EXCEPT:",
            "Each of the following, if true, contributes to resolving the apparent discrepancy described above EXCEPT:"]
P_TAKE = "Resolve a discrepancy with a fact that lets both observations be true at once, usually a difference or a change the passage didn’t mention. Answers that deepen the puzzle or explain only one side are traps."
PX_TAKE = "On EXCEPT questions, four answers explain the puzzle. The right answer is the one that doesn’t: it may be irrelevant, explain only one side, or even make the puzzle worse."

for f in load("frames_par.json"):
    fid, stim = f["id"], f["stim"]
    for i, r in enumerate(f["res"]):
        ch = [(r["t"], None, "Correct. " + r["w"])] + [(x["t"], x["trap"], x["w"]) for x in pick(f["non"], 4)]
        emit(f"f-{fid}-x{i+1}", "par", "exp-std", "medium", [], stim, rot(P_STEMS, i + int(fid[1:])), ch, P_TAKE)
    # two EXCEPT versions with different credited answers: one that deepens or half-explains, one that's irrelevant
    hard = [x for x in f["non"] if x["trap"] in ("opposite", "half-right")]
    soft = [x for x in f["non"] if x["trap"] not in ("opposite", "half-right")]
    for j, x in enumerate([rng.choice(hard), rng.choice(soft)]):
        ch = [(x["t"], None, "Correct. " + x["w"] + " Since it doesn’t help explain the discrepancy, it’s the exception.")]
        ch += [(r["t"], "does-task", r["w"] + " So it isn’t the exception.") for r in f["res"]]
        emit(f"f-{fid}-ex{j+1}", "par", "exp-except", "medium", [], stim,
             rot(PX_STEMS, j + int(fid[1:]), ex=f["ex"]), ch, PX_TAKE, {"except": True})

# ------------------------------------------------------------------ dialogues
D_STEMS = ["{a} and {b} disagree over whether",
           "The dialogue most strongly supports the claim that {a} and {b} disagree with each other about whether",
           "{a}’s and {b}’s statements provide the most support for holding that they disagree about whether"]
A_STEMS = ["The dialogue most strongly supports the claim that {a} and {b} agree that",
           "{a} and {b} are committed to agreeing with each other that"]
DIS_TAKE = "The answer needs a clear yes from one speaker and a clear no from the other. Points both speakers accept, and points only one of them addresses, are the usual traps."
AGR_TAKE = "On agreement questions, both speakers must be committed to the claim. ‘I agree that’ and ‘indeed’ mark shared ground; a claim only one speaker makes isn’t enough."
TAKE_OVERRIDE = {("d06", "dis"): "Speakers can share a conclusion and still disagree about a reason for it. Here the disputed point is a premise, not the conclusion."}
TRAP_OF = {"a": "one-speaker", "b": "one-speaker", "none": "out-of-scope"}

for f in load("frames_dis.json"):
    fid, stim, A, B = f["id"], f["stim"], f["a"], f["b"]
    by = {}
    for c in f["claims"]:
        by.setdefault(c["r"], []).append(c)
    assert len(by["dis"]) == 1 and len(by["both"]) == 1, fid
    dis, both = by["dis"][0], by["both"][0]
    rest = [c for c in f["claims"] if c["r"] not in ("dis", "both")]
    n = int(fid[1:])
    for kind in ("dis", "agr"):
        while True:
            extra = pick(rest, 3)
            if any(c["r"] in ("a", "b") for c in extra):
                break
        if kind == "dis":
            ch = [(dis["x"], None, "Correct. " + dis["w"]),
                  (both["x"], "agree", both["w"] + " They agree on this, so it isn’t a point of disagreement.")]
            stem, take, sub = rot(D_STEMS, n, a=A, b=B), DIS_TAKE, "dis"
        else:
            ch = [(both["x"], None, "Correct. " + both["w"]),
                  (dis["x"], "disputed", dis["w"] + " They disagree about this, so it isn’t a point of agreement.")]
            stem, take, sub = rot(A_STEMS, n, a=A, b=B), AGR_TAKE, "agr"
        ch += [(c["x"], TRAP_OF[c["r"]], c["w"]) for c in extra]
        emit(f"f-{fid}-{kind}", sub, sub, "medium", [], stim, stem, ch, TAKE_OVERRIDE.get((fid, kind), take))

# ------------------------------------------------------------------ method of reasoning (hand-written choices)
BASE = {}
for f in load("frames_struct.json"):
    BASE[f["id"]] = f["sp"] + ": " + " ".join(x["t"] for x in f["sents"])
for f in load("frames_dis.json"):
    BASE[f["id"]] = f["stim"]
for m in load("frames_method.json"):
    ch = [(c["t"], c["trap"], ("Correct. " if c["trap"] is None else "") + c["w"]) for c in m["ch"]]
    emit(f"f-{m['id']}", "method", m["sub"], "medium", ["structure"], BASE[m["base"]], m["stem"], ch, m["take"])

# ------------------------------------------------------------------ most strongly supported (hand-written choices)
MSS_STEMS = ["The statements above, if true, most strongly support which one of the following?",
             "Which one of the following is most strongly supported by the information above?",
             "The information above most strongly supports which one of the following?"]
for i, m in enumerate(load("frames_mss.json")):
    ch = [(c["t"], c["trap"], ("Correct. " if c["trap"] is None else "") + c["w"]) for c in m["ch"]]
    emit(f"f-{m['id']}", "mss", "mss", "medium", m["concepts"], m["stim"], MSS_STEMS[i % 3], ch, m["take"])

# Keep at most one question per stimulus within a type, and use a stimulus in at most three
# types, so the bank reads like the real test (content/frames_keep.json lists the survivors).
KEEP = set(json.loads((C / "frames_keep.json").read_text()))
OUT = [q for q in OUT if q["id"] in KEEP]
out = ROOT / "site" / "q-frames.json"
out.write_text(json.dumps(OUT, ensure_ascii=False, separators=(",", ":")))
from collections import Counter
print(f"q-frames.json: {len(OUT)} questions, {out.stat().st_size/1024:.0f} KB")
for k, v in sorted(Counter(q["sub"] for q in OUT).items()):
    print(f"  {k:14s} {v}")
