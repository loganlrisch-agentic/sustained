"""Generate formal-logic LR questions and machine-check every key.

Every generated item is verified with an exhaustive monadic model checker:
  - Must Be True: exactly one choice is entailed by the stimulus.
  - Sufficient Assumption: exactly one choice, added to the premises, entails the conclusion
    (and that choice is consistent with the premises).
  - Flaw / Parallel: the stimulus argument has the stated validity and form.
  - Quantifier MBT: model-checked over Venn-region counts (K=4) under both the
    'sets may be empty' and 'all named sets non-empty' conventions.
Output: site/q-formal.json
"""
import itertools, json, random, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "content"
DOMS = json.loads((C / "domains.json").read_text())
DR = json.loads((C / "drills.json").read_text())
for d in DOMS:
    d["P"] = {pid: dict(id=pid, lab=lab, s=s, base=base, ger=ger, neg="does not " + base, pl=base, plneg="do not " + base)
              for pid, lab, s, base, ger in d["preds"]}

rng = random.Random(20261129)
def cap(t): return t[0].upper() + t[1:]
def low(t): return t[0].lower() + t[1:]
def neg(L): return (L[0], not L[1])

# ------------------------------------------------------------------ rendering
def ls(d, L): return d["P"][L[0]]["neg" if L[1] else "s"]
def lpl(d, L): return d["P"][L[0]]["plneg" if L[1] else "pl"]
def lab(d, L): return ("/" if L[1] else "") + d["P"][L[0]]["lab"]
def dg(d, *Ls): return " → ".join(lab(d, L) for L in Ls)

def styles_for(P, Q, tricky=False):
    pn, qn = P[1], Q[1]
    basic, trick = [], []
    if not qn: basic += ["every", "any", "all"]
    basic.append("if")
    if not pn: trick.append("onlyif")
    if not pn and not qn: trick += ["only", "unless", "without", "requires"]
    if pn and not qn: trick.append("unless2")
    if not pn and qn: trick += ["no", "none"]
    if tricky and trick: return trick
    return basic + trick

def rule_text(d, P, Q, style, place=False):
    p, q, N, Ns = d["P"][P[0]], d["P"][Q[0]], d["noun"], d["nouns"]
    aN = ("an " if N[0] in "aeiou" else "a ") + N
    Ps, Ppl, Qs, Qpl = ls(d, P), lpl(d, P), ls(d, Q), lpl(d, Q)
    t = {"every": f"every {N} who {Ps} {Qs}",
         "any": f"any {N} who {Ps} {'' if P[1] else 'also '}{Qs}",
         "all": f"all {Ns} who {Ppl} {Qpl}",
         "if": f"if {aN} {Ps}, they {Qpl}",
         "onlyif": f"{aN} {p['s']} only if they {Qpl}",
         "only": f"only {Ns} who {q['pl']} {p['pl']}",
         "unless": f"{aN} does not {p['base']} unless they {q['pl']}",
         "unless2": f"unless {aN} {p['s']}, they {q['pl']}",
         "without": f"no {N} {p['s']} without {q['ger']}",
         "requires": f"{p['ger']} requires {q['ger']}",
         "no": f"no {N} who {p['s']} {q['s']}",
         "none": f"none of the {Ns} who {p['pl']} {q['pl']}"}[style]
    if place: t = d["place"] + " " + t
    return cap(t) + "."

def who(d, name): return f"{name}, {d['who']},"
def another(d): return "another " + d["who"].split(" ", 1)[1]
def art(n): return ("an " if n[0] in "aeiou" else "a ") + n
SIGS = set()
def fresh_sig(*sig):
    if sig in SIGS: return False
    SIGS.add(sig); return True
TRICK_STYLES = {"onlyif", "only", "unless", "unless2", "without", "requires", "no", "none"}

def any_rule(d, P, Q, tricky=False, place=False):
    return rule_text(d, P, Q, rng.choice(styles_for(P, Q, tricky)), place)

# ------------------------------------------------------------------ model checker
def holds(cl, M):
    k = cl[0]
    if k == "rule":
        _, P, Q = cl
        return all((x[P[0]] == P[1]) or (x[Q[0]] != Q[1]) for x in M)
    if k == "fact":
        _, i, L = cl
        return M[i][L[0]] != L[1]
    if k == "and2":
        _, P1, P2, Q = cl
        return all((x[P1[0]] == P1[1]) or (x[P2[0]] == P2[1]) or (x[Q[0]] != Q[1]) for x in M)
    if k == "most":
        _, P, Q = cl
        S = [x for x in M if x[P[0]] != P[1]]
        return 2 * sum(1 for x in S if x[Q[0]] != Q[1]) > len(S)
    raise ValueError(k)

def models(preds, n):
    preds = list(preds)
    for bits in itertools.product([False, True], repeat=len(preds) * n):
        yield [dict(zip(preds, bits[i * len(preds):(i + 1) * len(preds)])) for i in range(n)]

def preds_of(cls):
    s = set()
    for c in cls:
        for part in c[1:]:
            if isinstance(part, tuple): s.add(part[0])
    return s

def entails(prem, claim, n=3):
    P = preds_of(prem + [claim])
    for M in models(P, n):
        if all(holds(p, M) for p in prem) and not holds(claim, M): return False
    return True

def consistent(cls, n=3):
    P = preds_of(cls)
    return any(all(holds(c, M) for c in cls) for M in models(P, n))

def valid(prem, concl, n=3): return entails(prem, concl, n)

# ------------------------------------------------------------------ shared text
MBT_STEMS = ["If the statements above are true, which one of the following must also be true?",
             "Which one of the following must be true if the statements above are true?",
             "Which one of the following can be properly inferred from the statements above?"]
TAKE = {
 "mbt-cond": "Chain conditionals by matching the necessary condition of one rule to the sufficient condition of the next, and use contrapositives to work backward. A rule’s reversal or negation never follows from that rule alone.",
 "sa-cond": "On sufficient assumption questions, diagram the premises and the conclusion, then supply the link from the premises’ necessary condition to the conclusion’s new term. It may appear in contrapositive form.",
 "flaw-rev": "A necessary condition is a requirement, not a guarantee. From A → B, knowing B tells you nothing about A.",
 "flaw-neg": "From A → B, knowing not-A tells you nothing about B. Concluding not-B treats a sufficient condition as if it were required.",
 "par-cond": "Match the logical form, not the topic: the kind of premises, the kind of conclusion, and whether the reasoning is valid. Equivalent wordings (‘only,’ ‘only if’) count as the same rule.",
 "pflaw-cond": "Name the flaw first, then find the answer that makes the same mistake. Valid arguments are never the answer.",
 "mbt-quant": "Quantifier chains: ‘some’ statements need an ‘all’ or ‘no’ to pass through, and two ‘most’ statements about the same group guarantee only ‘some.’",
 "flaw-quant": "‘Most’ means more than half. It can support ‘probably’ about one member of the group, never ‘must.’",
 "mbf-cond": "On CANNOT-be-true questions, find what the rules force, then pick the claim that contradicts it. Claims the rules merely fail to support could still be true.",
 "prc-suff": "An ‘if’ principle tells you what follows when its conditions are met. Apply it only when every condition is met, and never run it backward or negate it.",
 "prc-nec": "An ‘only if’ principle sets requirements. Failing one requirement rules the action out; meeting all of them doesn’t require it. (Strictly, failing a requirement shows only that it isn’t the case that the action should be taken. Principle questions treat that as ‘should not,’ but when you negate a ‘should’ claim, ‘not should’ is weaker than ‘should not.’)",
 "prj": "A justifying principle works like a sufficient assumption: its conditions must match the facts given, and its result must match the conclusion.",
}

def distort(d, kind, base, chain):
    """Explanation for a distorted version of an entailed rule `base` (a pair of literals)."""
    X, Y = base
    if kind == "rev": return ("reversal", f"This reverses {dg(d, X, Y)}. Meeting a necessary condition doesn’t guarantee the sufficient one.")
    if kind == "neg": return ("negation", f"This negates both sides of {dg(d, X, Y)} without reversing them. Failing a sufficient condition tells you nothing about the necessary one.")
    if kind == "opp": return ("opposite", f"The rules give {dg(d, *chain)}: anyone who meets {lab(d, chain[0])} also meets {lab(d, chain[-1])}. This says the opposite.")
    return ("unsupported", f"Nothing in the rules takes you from {lab(d, X)} to {lab(d, Y)}.")

def finalize(qid, typ, sub, diff, concepts, stim, stem, choices):
    """choices: list of (text, why, trap) with exactly one trap None (the key)."""
    choices = choices[:]
    random.Random(qid).shuffle(choices)
    keyi = next(i for i, c in enumerate(choices) if c[2] is None)
    return {"id": qid, "type": typ, "sub": sub, "diff": diff, "concepts": concepts, "src": "gen",
            "stim": stim, "stem": stem, "ch": [c[0] for c in choices], "ans": keyi,
            "why": [c[1] for c in choices], "trap": [c[2] for c in choices], "take": TAKE[sub]}

# ------------------------------------------------------------------ 1. Must Be True: conditional
def gen_mbt(n_id, with_fact, tricky):
    d = rng.choice(DOMS)
    A, B, Cc, D = rng.sample(list(d["P"]), 4)
    LA, LB, LC, LD = (A, False), (B, rng.random() < .3), (Cc, rng.random() < .25), (D, False)
    s1, s2 = rng.choice(styles_for(LA, LB, tricky)), rng.choice(styles_for(LB, LC, tricky))
    prem = [("rule", LA, LB), ("rule", LB, LC)]
    stim = rule_text(d, LA, LB, s1, place=True) + " " + rule_text(d, LB, LC, s2)
    name = rng.choice(d["names"])
    choices = []
    if not with_fact:
        if rng.random() < .5:
            key = ("rule", LA, LC); ktxt = any_rule(d, LA, LC)
            kwhy = f"Correct. Chain the rules: {dg(d, LA, LB, LC)}. So {dg(d, LA, LC)}."
        else:
            key = ("rule", neg(LC), neg(LA)); ktxt = any_rule(d, neg(LC), neg(LA))
            kwhy = f"Correct. Chain the rules: {dg(d, LA, LB, LC)}, so {dg(d, LA, LC)}. This answer states its contrapositive, {dg(d, neg(LC), neg(LA))}, which says the same thing."
        assert entails(prem, key)
        choices.append((ktxt, kwhy, None))
        A_C, A_B, B_C = (LA, LC), (LA, LB), (LB, LC)
        classes = [[(LC, LA, "rev", A_C), (neg(LA), neg(LC), "neg", A_C)],
                   [(LB, LA, "rev", A_B), (neg(LA), neg(LB), "neg", A_B)],
                   [(LC, LB, "rev", B_C), (neg(LB), neg(LC), "neg", B_C)],
                   [(LA, neg(LC), "opp", None), (LC, neg(LA), "opp", None)],
                   [(neg(LA), LC, "none", None), (neg(LC), LA, "none", None)]]
        for cls in rng.sample(classes, 4):
            P, Q, kind, base = rng.choice(cls)
            if entails(prem, ("rule", P, Q)): return None
            trap, why = distort(d, kind, base if base else (P, Q), (LA, LB, LC))
            choices.append((any_rule(d, P, Q), why, trap))
    else:
        if rng.random() < .55:
            fact = LA; prem2 = prem + [("fact", 0, LA)]
            key_lit = LC if rng.random() < .75 else LB
            kwhy = f"Correct. {name} {ls(d, LA)}, and the rules give {dg(d, LA, LB, LC)}. So {name} {ls(d, key_lit)}."
        else:
            fact = neg(LC); prem2 = prem + [("fact", 0, neg(LC))]
            key_lit = neg(LA) if rng.random() < .75 else neg(LB)
            kwhy = f"Correct. The rules give {dg(d, LA, LB, LC)}. {name} {ls(d, neg(LC))}, so by the contrapositive ({dg(d, neg(LC), neg(LB), neg(LA))}), {name} {ls(d, key_lit)}."
        stim += f" {who(d, name)} {ls(d, fact)}."
        assert entails(prem2, ("fact", 0, key_lit))
        choices.append((f"{name} {ls(d, key_lit)}.", kwhy, None))
        pool = []
        for L in [LA, LB, LC, neg(LA), neg(LB), neg(LC), rng.choice([LD, neg(LD)])]:
            cl = ("fact", 0, L)
            if L == fact or L == key_lit or L == neg(fact): continue
            if entails(prem2, cl): continue
            if entails(prem2, ("fact", 0, neg(L))):
                pool.append(("contra", (f"{name} {ls(d, L)}.", f"This must be false. The rules, together with the fact that {name} {ls(d, fact)}, show that {name} {ls(d, neg(L))}.", "opposite")))
            else:
                p = d["P"][L[0]]
                pool.append(("open", (f"{name} {ls(d, L)}.", f"The rules don’t settle this. {name} could {p['base']} or not.", "unsupported")))
        for P, Q, kind, base in [(LC, LA, "rev", (LA, LC)), (neg(LA), neg(LC), "neg", (LA, LC)), (LB, LA, "rev", (LA, LB))]:
            if not entails(prem, ("rule", P, Q)):
                trap, why = distort(d, kind, base, (LA, LB, LC))
                pool.append(("uni", (any_rule(d, P, Q), why, trap)))
        contra = [x[1] for x in pool if x[0] == "contra"]; opn = [x[1] for x in pool if x[0] == "open"]; uni = [x[1] for x in pool if x[0] == "uni"]
        pickd = rng.sample(contra, min(1, len(contra))) + rng.sample(opn, min(2, len(opn))) + rng.sample(uni, min(2, len(uni)))
        rest = [x for x in contra + opn + uni if x not in pickd]
        while len(pickd) < 4 and rest: pickd.append(rest.pop(rng.randrange(len(rest))))
        if len(pickd) < 4: return None
        choices += pickd[:4]
    stim_final = stim
    diff = "medium" if (LB[1] or LC[1] or tricky or not with_fact) else "easy"
    return finalize(f"g-mbt-{n_id:04d}", "mbt", "mbt-cond", diff, ["conditional"], stim_final, rng.choice(MBT_STEMS), choices)

# ------------------------------------------------------------------ 2. Sufficient Assumption: conditional bridge
SA_STEMS = ["The conclusion follows logically if which one of the following is assumed?",
            "Which one of the following, if assumed, enables the conclusion to be properly drawn?",
            "The argument’s conclusion is properly inferred if which one of the following is assumed?"]
def gen_sa(n_id):
    d = rng.choice(DOMS)
    A, B, Cc = rng.sample(list(d["P"]), 3)
    LA, LB, LC = (A, False), (B, rng.random() < .25), (Cc, rng.random() < .25)
    name = rng.choice(d["names"])
    indiv = rng.random() < .7
    r1 = any_rule(d, LA, LB, place=True)
    if indiv:
        prem = [("rule", LA, LB), ("fact", 0, LA)]; goal = ("fact", 0, LC)
        stim = f"{d['speaker']}: {r1} {who(d, name)} {ls(d, LA)}. Therefore, {name} {ls(d, LC)}."
        concl_txt = f"{name} {ls(d, LC)}"
    else:
        prem = [("rule", LA, LB)]; goal = ("rule", LA, LC)
        stim = f"{d['speaker']}: {r1} So {low(rule_text(d, LA, LC, rng.choice(styles_for(LA, LC))))}"
        concl_txt = f"every {d['noun']} who {ls(d, LA)} {ls(d, LC)}" if not LC[1] else f"no {d['noun']} who {ls(d, LA)} {d['P'][LC[0]]['s']}"
    cp = rng.random() < .4
    key = ("rule", neg(LC), neg(LB)) if cp else ("rule", LB, LC)
    ktxt = any_rule(d, key[1], key[2])
    kwhy = f"Correct. Diagram: {dg(d, key[1], key[2])}" + (f", the contrapositive of {dg(d, LB, LC)}" if cp else "") + f". Chained with the premise, it gives {dg(d, LA, LB, LC)}, so {concl_txt}."
    cands = {
        "rev": (("rule", LC, LB), f"Diagram: {dg(d, LC, LB)}. It points the wrong way. You need a rule that takes you from {lab(d, LB)} to {lab(d, LC)}.", "reversal"),
        "neg": (("rule", neg(LB), neg(LC)), f"Diagram: {dg(d, neg(LB), neg(LC))}. It covers only those who don’t meet {lab(d, LB)}, so it can’t take you from {lab(d, LB)} to {lab(d, LC)}.", "negation"),
        "most": (("most", LB, LC), f"‘Most’ leaves room for exceptions, so it can’t guarantee that {concl_txt}.", "too-weak"),
        "opp": (("rule", LB, neg(LC)), f"Diagram: {dg(d, LB, neg(LC))}. Added to the premises, it would prove the opposite of the conclusion.", "opposite"),
        "back": (("rule", LC, LA), f"Diagram: {dg(d, LC, LA)}. It runs from the conclusion back to the premise, so it can’t establish {lab(d, LC)}.", "reversal"),
    }
    def txt(cl):
        if cl[0] == "most":
            return f"Most {d['nouns']} who {lpl(d, cl[1])} {lpl(d, cl[2])}."
        return any_rule(d, cl[1], cl[2])
    # verification
    if not (entails(prem + [key], goal) and consistent(prem + [key])): return None
    choices = [(ktxt, kwhy, None)]
    for k in rng.sample(list(cands), 4):
        cl, why, trap = cands[k]
        if entails(prem + [cl], goal, n=3) and consistent(prem + [cl]): return None
        choices.append((txt(cl), why, trap))
    stem = rng.choice(SA_STEMS)
    diff = "medium" if (cp or LB[1] or LC[1] or not indiv) else "easy"
    return finalize(f"g-sa-{n_id:04d}", "sa", "sa-cond", diff, ["conditional", "assumption"], stim, stem, choices)

# ------------------------------------------------------------------ 3. Flaw: reversal / negation
FLAW_STEMS = ["The reasoning in the argument is most vulnerable to criticism on the grounds that the argument",
              "The argument is flawed in that it",
              "Which one of the following most accurately describes a flaw in the argument’s reasoning?"]
def gen_flaw(n_id, kind):
    d = rng.choice(DOMS)
    A, B, D = rng.sample(list(d["P"]), 3)
    a, b, dd = d["P"][A], d["P"][B], d["P"][D]
    LA, LB = (A, False), (B, False)
    name = rng.choice(d["names"])
    style = rng.choice(styles_for(LA, LB, rng.random() < .5))
    rule = rule_text(d, LA, LB, style, place=True)
    if kind == "rev":
        stim = f"{d['speaker']}: {rule} {who(d, name)} {b['s']}. So {name} must {a['base']}."
        assert not valid([("rule", LA, LB), ("fact", 0, LB)], ("fact", 0, LA))
    else:
        stim = f"{d['speaker']}: {rule} {who(d, name)} {a['neg']}. So {name} {b['neg']}."
        assert not valid([("rule", LA, LB), ("fact", 0, neg(LA))], ("fact", 0, neg(LB)))
    # REV and NEG name the same mistaken assumption (B -> A); only one of them may appear in a question.
    stem = rng.choice(FLAW_STEMS)
    upper = stem.startswith("Which")
    ref = "it" if upper else "the argument"
    REV = f"treats {b['ger']}, which {ref} says is required for {a['ger']}, as if it guaranteed {a['ger']}"
    NEG = f"treats {a['ger']}, which {ref} says guarantees {b['ger']}, as if it were required for {b['ger']}"
    GARBLE = f"treats {b['ger']}, which {ref} says guarantees {a['ger']}, as if it were required for {a['ger']}"
    garble_why = f"This gets the premise backward: the argument says {a['ger']} guarantees {b['ger']}, not the reverse. And treating {b['ger']} as required for {a['ger']} is just what the premise says, so it isn’t a flaw."
    def f(t): return ("The argument " + t + ".") if upper else t
    if kind == "rev":
        choices = [(f(REV), f"Correct. The rule makes {lab(d, LB)} necessary for {lab(d, LA)} ({dg(d, LA, LB)}). {name} meets that necessary condition, but meeting it doesn’t guarantee {lab(d, LA)}.", None)]
    else:
        choices = [(f(NEG), f"Correct. The rule makes {lab(d, LA)} sufficient for {lab(d, LB)} ({dg(d, LA, LB)}), not necessary. {name} fails the sufficient condition, which tells us nothing about {lab(d, LB)}.", None)]
    choices.append((f(GARBLE), garble_why, "wrong-flaw"))
    others = [
        (f(f"draws a conclusion about every {d['noun']} from information about a single {d['noun']}"), f"The conclusion is only about {name}, not about every {d['noun']}.", "wrong-flaw"),
        (f(f"presumes, without providing justification, that every {d['noun']} who {a['s']} {b['s']}"), "The argument states this rule as a premise. The problem is what it infers from the rule, not the rule itself.", "wrong-flaw"),
        (f("relies on a premise that merely restates its conclusion"), f"The premises are a general rule and a fact about {name}. Neither one restates the conclusion.", "wrong-flaw"),
        (f("attacks the character of a person instead of addressing that person’s reasoning"), "The argument doesn’t attack anyone.", "wrong-flaw"),
        (f("takes a claim to be true merely because many people believe it"), "The argument never appeals to what people believe.", "wrong-flaw"),
    ]
    choices += rng.sample(others, 3)
    return finalize(f"g-flaw{kind}-{n_id:04d}", "flaw", "flaw-" + kind, "medium" if style in TRICK_STYLES else "easy", ["conditional"], stim, stem, choices)

# ------------------------------------------------------------------ 4. Parallel and parallel flaw
DESC = {"MP": "applies a rule to someone who meets its sufficient condition (valid)",
        "MT": "concludes that someone fails the sufficient condition because they fail the necessary one (the contrapositive; valid)",
        "AC": "concludes that someone meets the sufficient condition because they meet the necessary one (a reversal)",
        "DA": "concludes that someone fails the necessary condition because they fail the sufficient one (a negation error)",
        "CH": "chains two rules into a new rule (valid)",
        "CHR": "chains two rules but then reverses the result (a reversal)",
        "MOST": "moves from what is true of most to what must be true of one person (an unsupported shift)"}
VALID = ["MP", "MT", "CH"]; FLAWED = ["AC", "DA", "CHR", "MOST"]
def form_text(kind, d):
    P, Qq, R = rng.sample(list(d["P"]), 3)
    p, q, r = d["P"][P], d["P"][Qq], d["P"][R]
    LP, LQ, LR = (P, False), (Qq, False), (R, False)
    name = rng.choice(d["names"])
    r1 = rule_text(d, LP, LQ, rng.choice(["every", "if", "all", "any", "onlyif", "only"]))
    nm = who(d, name)
    if kind == "MP": t = f"{r1} {nm} {p['s']}. So {name} {q['s']}."; ok = valid([("rule", LP, LQ), ("fact", 0, LP)], ("fact", 0, LQ))
    elif kind == "MT": t = f"{r1} {nm} {q['neg']}. So {name} {p['neg']}."; ok = valid([("rule", LP, LQ), ("fact", 0, neg(LQ))], ("fact", 0, neg(LP)))
    elif kind == "AC": t = f"{r1} {nm} {q['s']}. So {name} {p['s']}."; ok = valid([("rule", LP, LQ), ("fact", 0, LQ)], ("fact", 0, LP))
    elif kind == "DA": t = f"{r1} {nm} {p['neg']}. So {name} {q['neg']}."; ok = valid([("rule", LP, LQ), ("fact", 0, neg(LP))], ("fact", 0, neg(LQ)))
    elif kind in ("CH", "CHR"):
        r2 = rule_text(d, LQ, LR, rng.choice(["every", "if", "all", "any"]))
        if kind == "CH": c = rule_text(d, LP, LR, rng.choice(["every", "if"])); ok = valid([("rule", LP, LQ), ("rule", LQ, LR)], ("rule", LP, LR))
        else: c = rule_text(d, LR, LP, rng.choice(["every", "if"])); ok = valid([("rule", LP, LQ), ("rule", LQ, LR)], ("rule", LR, LP))
        t = f"{r1} {r2} So {low(c)}"
    else:
        t = f"Most {d['nouns']} who {p['pl']} {q['pl']}. {nm} {p['s']}. So {name} must {q['base']}."
        ok = valid([("most", LP, LQ), ("fact", 0, LP)], ("fact", 0, LQ))
    assert ok == (kind in VALID), (kind, t)
    return t
def gen_parallel(n_id, flawed):
    target = rng.choice(FLAWED if flawed else VALID)
    doms = rng.sample(DOMS, 6)
    stim = form_text(target, doms[0])
    if flawed: wrong = rng.sample([k for k in FLAWED if k != target], 2) + rng.sample(VALID, 2)
    else: wrong = rng.sample([k for k in VALID if k != target], 1) + rng.sample(FLAWED, 3)
    choices = [(form_text(target, doms[1]), f"Correct. Like the original, this argument {DESC[target]}.", None)]
    for k, dm in zip(wrong, doms[2:]):
        choices.append((form_text(k, dm), f"This argument {DESC[k]}. The original {DESC[target]}.", "different-form"))
    if flawed:
        stem = rng.choice(["The flawed pattern of reasoning in the argument above is most similar to that in which one of the following?",
                           "Which one of the following arguments contains a flaw most similar to the flaw in the argument above?"])
        return finalize(f"g-pflaw-{n_id:04d}", "pflaw", "pflaw-cond", "medium", ["conditional"], stim, stem, choices)
    stem = rng.choice(["Which one of the following arguments is most similar in its pattern of reasoning to the argument above?",
                       "The reasoning in which one of the following is most similar to the reasoning in the argument above?"])
    return finalize(f"g-par-{n_id:04d}", "parallel", "par-cond", "medium", ["conditional"], stim, stem, choices)

# ------------------------------------------------------------------ 5. Quantifier MBT (Venn-region model checking)
REG = list(itertools.product([0, 1], repeat=3))
CNT = np.array(list(itertools.product(range(5), repeat=8)), dtype=np.int64)
IDX = {"A": 0, "B": 1, "C": 2}
def size(*conds):
    mask = np.array([all(r[IDX[s]] == m for s, m in conds) for r in REG])
    return CNT[:, mask].sum(axis=1)
def truth(f, x, y):
    nx, nxy, nxny = size((x, 1)), size((x, 1), (y, 1)), size((x, 1), (y, 0))
    return {"all": nxny == 0, "no": nxy == 0, "some": nxy > 0, "somenot": nxny > 0, "most": 2 * nxy > nx}[f]
NONEMPTY = (size(("A", 1)) > 0) & (size(("B", 1)) > 0) & (size(("C", 1)) > 0)
FORMS = ["all", "no", "some", "somenot", "most"]
def q_entailed(prem, cl):
    P = truth(*prem[0]) & truth(*prem[1]); c = truth(*cl)
    return (not (P & ~c).any()) and (not (P & NONEMPTY & ~c).any())
def q_not_entailed_either(prem, cl):
    P = truth(*prem[0]) & truth(*prem[1]); c = truth(*cl)
    return (P & ~c).any() and (P & NONEMPTY & ~c).any()
QWHY = {"all": "The statements are consistent with some {X} not being {Y}.",
        "no": "The statements are consistent with some {X} being {Y}.",
        "some": "The statements are consistent with no {X} being {Y}.",
        "somenot": "The statements are consistent with every one of the {X} being {Y}.",
        "most": "The statements are consistent with half or fewer of the {X} being {Y}."}
STRENGTH = {"some": 1, "most": 2, "all": 3}
QNEG = {"all": "some {X} are not {Y}", "no": "some {X} are {Y}", "some": "no {X} are {Y}",
        "somenot": "all {X} are {Y}", "most": "half or fewer of the {X} are {Y}"}
def gen_quant(n_id):
    p = rng.choice([x for x in DR["quant"] if x["valid"]])
    tri = rng.sample(rng.choice(DR["triads"]), 3); N = {"A": tri[0], "B": tri[1], "C": tri[2]}
    def S(cl):
        f, x, y = cl
        return {"all": f"All {N[x]} are {N[y]}.", "no": f"No {N[x]} are {N[y]}.", "some": f"Some {N[x]} are {N[y]}.",
                "somenot": f"Some {N[x]} are not {N[y]}.", "most": f"Most {N[x]} are {N[y]}."}[f]
    prem = [tuple(p["p"][0]), tuple(p["p"][1])]; key = tuple(p["c"])
    assert q_entailed(prem, key)
    cands = []
    for f in FORMS:
        for x, y in itertools.permutations("ABC", 2):
            cl = (f, x, y)
            if cl in prem or cl == key: continue
            if not q_not_entailed_either(prem, cl): continue
            # prefer tempting candidates: involve the conclusion's pair or reverse a premise
            tempt = (set((x, y)) == set(key[1:])) * 2 + any(set((x, y)) == set(pp[1:]) for pp in prem)
            cands.append((tempt + rng.random(), cl))
    cands.sort(reverse=True)
    canon = lambda c: (c[0],) + tuple(sorted(c[1:])) if c[0] in ("no", "some") else c
    used = {canon(key)} | {canon(c) for c in prem}
    pool = []
    for _, c in cands:
        if canon(c) in used: continue
        used.add(canon(c)); pool.append(c)
    picked = pool[:7]
    rng.shuffle(picked)
    picked = picked[:4]
    if len(picked) < 4: return None
    choices = [(S(key), "Correct. " + p["why"].replace("{A}", N["A"]).replace("{B}", N["B"]).replace("{C}", N["C"]), None)]
    P_ = truth(*prem[0]) & truth(*prem[1]) & NONEMPTY
    def low1(t): return t[0].lower() + t[1:-1]
    for cl in picked:
        f, x, y = cl
        if not (P_ & truth(*cl)).any():
            # the strongest guaranteed statement about the same two groups that rules this choice out
            fact = None
            for g in [("no", x, y), ("no", y, x), ("all", x, y), ("somenot", x, y), ("some", x, y), ("some", y, x), ("all", y, x), ("somenot", y, x)]:
                if g == cl: continue
                if not (P_ & ~truth(*g)).any() and not (NONEMPTY & truth(*g) & truth(*cl)).any():
                    fact = low1(S(g)); break
            if fact is None: fact = QNEG[f].replace("{X}", N[x]).replace("{Y}", N[y])
            choices.append((S(cl), "This must be false: the statements guarantee that " + fact + ".", "opposite"))
            continue
        why = QWHY[f].replace("{X}", N[x]).replace("{Y}", N[y])
        trap = "unsupported"
        if any(pp[0] == f and pp[1] == y and pp[2] == x and f in ("all", "most") for pp in prem + [key]): trap = "reversal"
        elif (x, y) == tuple(key[1:]) and f in STRENGTH and key[0] in STRENGTH and STRENGTH[f] > STRENGTH[key[0]]: trap = "too-strong"
        choices.append((S(cl), why + " So it isn’t guaranteed.", trap))
    pr = prem if rng.random() < .5 else prem[::-1]
    stim = " ".join(S(c) for c in pr)
    return finalize(f"g-quant-{n_id:04d}", "mbt", "mbt-quant", "medium", ["quantifiers"], stim, rng.choice(MBT_STEMS), choices)

# ------------------------------------------------------------------ 6. Flaw: 'most' treated as 'all'
def gen_flawq(n_id):
    d = rng.choice(DOMS)
    P, Qq, D = rng.sample(list(d["P"]), 3); p, q, dd = d["P"][P], d["P"][Qq], d["P"][D]
    name = rng.choice(d["names"])
    stim = f"{d['speaker']}: {d['place']} most {d['nouns']} who {p['pl']} {q['pl']}. {who(d, name)} {p['s']}. So {name} must {q['base']}."
    assert not valid([("most", (P, False), (Qq, False)), ("fact", 0, (P, False))], ("fact", 0, (Qq, False)))
    stem = rng.choice(FLAW_STEMS); upper = stem.startswith("Which")
    def f(t): return ("The argument " + t + ".") if upper else t
    choices = [(f(f"treats what is true of most {d['nouns']} who {p['pl']} as if it were true of every one of them"), f"Correct. ‘Most’ allows exceptions, so it can’t show that {name} in particular {q['s']}. At most it makes that likely.", None),
               (f(f"treats {q['ger']}, which the argument says is required for {p['ger']}, as if it guaranteed {p['ger']}"), "The argument never says one of these is required for the other, and it doesn’t reason from a requirement to a guarantee.", "wrong-flaw"),
               (f(f"draws a conclusion about every {d['noun']} from information about a single {d['noun']}"), f"The conclusion is only about {name}.", "wrong-flaw"),
               (f(f"presumes, without providing justification, that most {d['nouns']} who {p['pl']} {q['pl']}"), "The argument states this as a premise. The problem is what it concludes from it.", "wrong-flaw"),
               (f("relies on a premise that merely restates its conclusion"), f"The premises are a claim about most {d['nouns']} and a fact about {name}. Neither one restates the conclusion.", "wrong-flaw")]
    return finalize(f"g-flawq-{n_id:04d}", "flaw", "flaw-quant", "easy", ["quantifiers"], stim, stem, choices)


# ------------------------------------------------------------------ 7. Must Be False (CANNOT be true): conditional
MBF_STEMS = ["If the statements above are true, which one of the following CANNOT be true?",
             "If the statements above are true, which one of the following must be false?",
             "The statements above, if true, are inconsistent with which one of the following?"]
def gen_mbf(n_id):
    d = rng.choice(DOMS)
    A, B, Cc, D = rng.sample(list(d["P"]), 4)
    LA, LB, LC, LD = (A, False), (B, rng.random() < .3), (Cc, rng.random() < .25), (D, rng.random() < .5)
    name = rng.choice(d["names"])
    prem = [("rule", LA, LB), ("rule", LB, LC)]
    stim = any_rule(d, LA, LB, place=True) + " " + any_rule(d, LB, LC)
    fwd = rng.random() < .6
    fact = LA if fwd else neg(LC)
    prem2 = prem + [("fact", 0, fact)]
    stim += f" {who(d, name)} {ls(d, fact)}."
    chain = dg(d, LA, LB, LC); cchain = dg(d, neg(LC), neg(LB), neg(LA))
    Ns = d["nouns"]
    def some(L1, L2):  # existential about someone else (individual 1)
        return f"Some {Ns} who {lpl(d, L1)} {lpl(d, L2)}.", [("fact", 1, L1), ("fact", 1, L2)]
    keys, wrong = [], []
    if fwd:
        keys.append((f"{name} {ls(d, neg(LC))}.", [("fact", 0, neg(LC))],
                     f"Correct. {name} {ls(d, LA)}, and the rules give {chain}. So {name} {ls(d, LC)}, and this choice says the opposite."))
        keys.append((f"{name} {ls(d, neg(LB))}.", [("fact", 0, neg(LB))],
                     f"Correct. {name} {ls(d, LA)}, and the first rule gives {dg(d, LA, LB)}. So {name} {ls(d, LB)}, and this choice says the opposite."))
        wrong.append((f"{name} {ls(d, LC)}.", [("fact", 0, LC)], f"This must be true: {name} {ls(d, LA)}, and the rules give {chain}. Anything that must be true can be true.", "opposite"))
    else:
        keys.append((f"{name} {ls(d, LA)}.", [("fact", 0, LA)],
                     f"Correct. {name} {ls(d, neg(LC))}, so by the contrapositive of the rules ({cchain}), {name} {ls(d, neg(LA))}. This choice says the opposite."))
        keys.append((f"{name} {ls(d, LB)}.", [("fact", 0, LB)],
                     f"Correct. {name} {ls(d, neg(LC))}, so by the contrapositive of the second rule ({dg(d, neg(LC), neg(LB))}), {name} {ls(d, neg(LB))}. This choice says the opposite."))
        wrong.append((f"{name} {ls(d, neg(LA))}.", [("fact", 0, neg(LA))], f"This must be true: {name} {ls(d, neg(LC))}, and the contrapositive of the rules gives {cchain}. Anything that must be true can be true.", "opposite"))
    t, cl = some(LA, neg(LC))
    keys.append((t, cl, f"Correct. The rules give {chain}: every {d['noun']} who {ls(d, LA)} {ls(d, LC)}. So there can’t be any who {lpl(d, LA)} but {lpl(d, neg(LC))}."))
    N = d["noun"]
    def base(L): return d["P"][L[0]]["base"]
    def might(L): return ("might not " if L[1] else "might ") + base(L)
    t, cl = some(LC, neg(LA)); wrong.append((t, cl, f"The rules say that every {N} who {ls(d, LA)} {ls(d, LC)}. They don’t say the reverse, so this could be true.", "could-be-true"))
    t, cl = some(neg(LA), neg(LC)); wrong.append((t, cl, f"The rules say nothing about {Ns} who {lpl(d, neg(LA))}, so some of them {might(neg(LC))}. This could be true.", "could-be-true"))
    t, cl = some(neg(LA), LB); wrong.append((t, cl, f"Nothing in the rules requires {art(N)} who {ls(d, LB)} to {base(LA)}, so this could be true.", "could-be-true"))
    p = d["P"][LD[0]]
    wrong.append((f"{name} {ls(d, LD)}.", [("fact", 0, LD)], f"The statements say nothing about whether {name} {p['s']}, so this could be true.", "could-be-true"))
    other = rng.choice([n for n in d["names"] if n != name])
    wrong.append((f"{other}, {another(d)}, {ls(d, neg(LA))} {'and' if LC[1] else 'but'} {ls(d, LC)}.", [("fact", 1, neg(LA)), ("fact", 1, LC)],
                  f"Nothing in the rules requires {art(N)} who {ls(d, LC)} to {base(LA)}, so this could be true.", "could-be-true"))
    # verify every classification with the model checker
    for t, cl, why in keys:
        if consistent(prem2 + cl): return None
    keep = []
    for t, cl, why, trap in wrong:
        if not consistent(prem2 + cl): return None
        if trap == "opposite" and not all(entails(prem2, c) for c in cl): return None
        if trap == "could-be-true" and all(c[1] == 1 for c in cl) and all(entails(prem2, ("fact", 0, c[2])) for c in cl):
            continue   # the named person is an example, so this "some" claim must be true
        keep.append((t, cl, why, trap))
    wrong = keep
    if len([w for w in wrong if w[3] != "opposite"]) < 4: return None
    if not fresh_sig("mbf", d["id"], A, B, Cc, fwd): return None
    k = rng.choice(keys)
    must = [w for w in wrong if w[3] == "opposite"]; opn = [w for w in wrong if w[3] != "opposite"]
    pickw = (must if rng.random() < .7 else []) + rng.sample(opn, 4)
    pickw = pickw[:4]
    choices = [(k[0], k[2], None)] + [(w[0], w[2], w[3]) for w in pickw]
    diff = "medium" if (LB[1] or LC[1] or not fwd or k[0].startswith("Some")) else "easy"
    return finalize(f"g-mbf-{n_id:04d}", "mbf", "mbf-cond", diff, ["conditional"], stim, rng.choice(MBF_STEMS), choices)

# ------------------------------------------------------------------ 8. Principles: apply (prc) and justify (prj)
NORM = {"school": ("should be nominated for the scholars program", "should not be nominated for the scholars program", "Nominate"),
        "firm": ("should be considered for partnership", "should not be considered for partnership", "Partnership"),
        "orchestra": ("should receive a performance award", "should not receive a performance award", "Award"),
        "garden": ("should be given a second plot", "should not be given a second plot", "Second plot"),
        "museum": ("should be offered a raise", "should not be offered a raise", "Raise"),
        "runners": ("should be chosen for the regional team", "should not be chosen for the regional team", "Regional team"),
        "bakery": ("should be promoted to shift lead", "should not be promoted to shift lead", "Promote"),
        "festival": ("should be invited to the closing gala", "should not be invited to the closing gala", "Gala"),
        "chess": ("should be selected for the traveling team", "should not be selected for the traveling team", "Traveling team"),
        "paper": ("should be assigned to the investigations team", "should not be assigned to the investigations team", "Investigations")}
def with_norm(d):
    dd = dict(d); dd["P"] = dict(d["P"])
    s_, n_, l_ = NORM[d["id"]]
    dd["P"]["norm"] = dict(id="norm", lab=l_, s=s_, neg=n_, pl=s_, plneg=n_, base=s_[len("should "):], ger="")
    return dd
CN, NCN = ("norm", False), ("norm", True)
def both(d, A, B): return f"{ls(d, A)} and {ls(d, B)}"
def bothpl(d, A, B): return f"{lpl(d, A)} and {lpl(d, B)}"
def lab2(d, A, B): return f"{lab(d, A)} and {lab(d, B)}"
def suff_text(d, A, B, Q):
    N, Ns = d["noun"], d["nouns"]; aN = ("an " if N[0] in "aeiou" else "a ") + N
    return rng.choice([f"{cap(Ns)} who {bothpl(d, A, B)} {lpl(d, Q)}.",
                       f"If {aN} {both(d, A, B)}, the {N} {ls(d, Q)}.",
                       f"Any {N} who {both(d, A, B)} {ls(d, Q)}."])
def suff1_text(d, A, Q):
    N, Ns = d["noun"], d["nouns"]; aN = ("an " if N[0] in "aeiou" else "a ") + N
    return rng.choice([f"{cap(Ns)} who {lpl(d, A)} {lpl(d, Q)}.", f"If {aN} {ls(d, A)}, the {N} {ls(d, Q)}.", f"Any {N} who {ls(d, A)} {ls(d, Q)}."])
def nec_text(d, A, B, Q):
    """Q only if A and B (Q positive)."""
    N, Ns = d["noun"], d["nouns"]; aN = ("an " if N[0] in "aeiou" else "a ") + N
    cond = both(d, A, B) if B else ls(d, A)
    condpl = bothpl(d, A, B) if B else lpl(d, A)
    return rng.choice([f"{cap(aN)} {ls(d, Q)} only if the {N} {cond}.",
                       f"Only {Ns} who {condpl} {lpl(d, Q)}.",
                       f"{cap(aN)} {ls(d, neg(Q))} unless the {N} {cond}."])
def nec_cls(A, B, Q): return [("rule", Q, A)] + ([("rule", Q, B)] if B else [])

PRC_STEMS = ["Which one of the following judgments most closely conforms to the principle above?",
             "Which one of the following judgments is most clearly justified by the principle above?",
             "The principle above, if valid, most helps to justify which one of the following judgments?"]
def gen_prc(n_id, kind):
    d = with_norm(rng.choice(DOMS))
    A, B, D = [(x, False) for x in rng.sample([k for k in d["P"] if k != "norm"], 3)]
    name, other = rng.sample(d["names"], 2)
    def J(facts, concl):  # judgment text, premises, conclusion
        ft = " and ".join(ls(d, f) for f in facts)
        N = d["noun"]; aN = ("an " if N[0] in "aeiou" else "a ") + N
        form = rng.random()
        txt = (f"{name} is {aN} who {ft}, so {name} {ls(d, concl)}." if form < .5 else f"Since {name} is {aN} who {ft}, {name} {ls(d, concl)}.")
        return txt, [("fact", 0, f) for f in facts], ("fact", 0, concl)
    if kind == "suff":
        princ = [("and2", A, B, CN)]
        stim = "Principle: " + suff_text(d, A, B, CN)
        k = J([A, B], CN)
        key = (k[0], f"Correct. Diagram: {lab2(d, A, B)} → {lab(d, CN)}. {name} meets both conditions, so the principle says that {name} {ls(d, CN)}.")
        cand = [(J([A], CN), f"The principle needs both conditions. We know {name} {ls(d, A)}, but not whether {name} {ls(d, B)}.", "unsupported"),
                (J([neg(A)], NCN), f"The principle says what follows when both conditions are met. It says nothing about {d['nouns']} who {lpl(d, neg(A))}, so it can’t show that {name} {ls(d, NCN)}.", "negation"),
                (J([A, B], NCN), f"{name} meets both conditions, so the principle requires the opposite judgment.", "opposite"),
                (J([A, D], CN), f"The principle covers {d['nouns']} who {bothpl(d, A, B)}. Whether {art(d['noun'])} {ls(d, D)} isn’t one of its conditions, and nothing shows that {name} {ls(d, B)}.", "unsupported"),
                (J([neg(A), neg(B)], CN), f"{name} meets neither condition, and the principle says nothing about such cases, so it can’t justify this judgment.", "unsupported")]
    else:
        princ = nec_cls(A, B, CN)
        stim = "Principle: " + nec_text(d, A, B, CN)
        fail = rng.choice([A, B])
        k = J([neg(fail)], NCN)
        key = (k[0], f"Correct. Diagram: {lab(d, CN)} → {lab2(d, A, B)}. {name} {ls(d, neg(fail))}, so a requirement fails, and by the contrapositive {name} {ls(d, NCN)}.")
        cand = [(J([A, B], CN), f"The principle gives requirements: {lab(d, CN)} → {lab2(d, A, B)}. Meeting them doesn’t mean {name} {ls(d, CN)}. This reverses the principle.", "reversal"),
                (J([fail], CN), f"Meeting one requirement can never establish that {name} {ls(d, CN)}. This reverses the principle.", "reversal"),
                (J([neg(D)], NCN), f"The principle’s requirements are {lab2(d, A, B)}. Whether {name} {ls(d, D)} is irrelevant to it.", "unsupported"),
                (J([neg(fail)], CN), f"This violates the principle: {name} fails a requirement, so the principle rules out this judgment.", "opposite"),
                (J([fail, D], CN), f"{cap(d['P'][fail[0]]['ger'])} is only one of the two requirements, and {d['P'][D[0]]['ger']} isn’t a requirement at all. Even meeting both requirements wouldn’t show that {name} {ls(d, CN)}: an ‘only if’ principle sets requirements, not guarantees.", "reversal")]
    if not entails(princ + k[1], k[2]) or not consistent(princ + k[1]): return None
    if not fresh_sig("prc", kind, d["id"], frozenset((A, B))): return None
    picks = rng.sample(cand, 4)
    choices = [key]
    for (txt, facts, concl), why, trap in picks:
        if entails(princ + facts, concl): return None
        choices.append((txt, why, trap))
    choices = [(c[0], c[1], None) if i == 0 else c for i, c in enumerate(choices)]
    return finalize(f"g-prc-{n_id:04d}", "prc", "prc-" + kind, "medium" if kind == "nec" else "easy", ["conditional"], stim, rng.choice(PRC_STEMS), choices)

PRJ_STEMS = ["Which one of the following principles, if valid, most helps to justify the reasoning above?",
             "Which one of the following principles, if valid, most helps to justify the {sp}’s argument?",
             "The {sp}’s reasoning most closely conforms to which one of the following principles?"]
def gen_prj(n_id):
    d = with_norm(rng.choice(DOMS))
    A, B, D = [(x, False) for x in rng.sample([k for k in d["P"] if k != "norm"], 3)]
    name = rng.choice(d["names"])
    sp = d["speaker"]
    if rng.random() < .5:   # facts A and B, conclusion C
        facts, concl = [A, B], CN
        stim = f"{sp}: {who(d, name)} {both(d, A, B)}. So {name} {ls(d, CN)}."
        key = (suff_text(d, A, B, CN), [("and2", A, B, CN)],
               f"Correct. Diagram: {lab2(d, A, B)} → {lab(d, CN)}. {name} meets both conditions, so the principle yields the conclusion that {name} {ls(d, CN)}.")
        cands = [(nec_text(d, A, B, CN), nec_cls(A, B, CN), f"Diagram: {lab(d, CN)} → {lab2(d, A, B)}. That sets requirements, and meeting requirements doesn’t establish that {name} {ls(d, CN)}.", "reversal"),
                 (suff1_text(d, neg(A), NCN), [("rule", neg(A), NCN)], f"Diagram: {lab(d, neg(A))} → {lab(d, NCN)}. It covers only {d['nouns']} who {lpl(d, neg(A))}, and {name} {ls(d, A)}, so it says nothing about {name}.", "negation"),
                 (suff_text(d, A, B, NCN), [("and2", A, B, NCN)], f"Applied to {name}, this would yield the opposite conclusion.", "opposite"),
                 (suff_text(d, A, D, CN), [("and2", A, D, CN)], f"This principle covers only {d['nouns']} who also {lpl(d, D)}, and nothing says whether {name} {ls(d, D)}. So it doesn’t apply.", "no-effect")]
    else:                   # fact not-A, conclusion not-C
        facts, concl = [neg(A)], NCN
        stim = f"{sp}: {who(d, name)} {ls(d, neg(A))}. So {name} {ls(d, NCN)}."
        key = (nec_text(d, A, None, CN), nec_cls(A, None, CN),
               f"Correct. Diagram: {lab(d, CN)} → {lab(d, A)}. {name} {ls(d, neg(A))}, so by the contrapositive {name} {ls(d, NCN)}.")
        cands = [(suff1_text(d, A, CN), [("rule", A, CN)], f"Diagram: {lab(d, A)} → {lab(d, CN)}. It says what follows for those who {lpl(d, A)}, and {name} doesn’t, so it can’t justify the conclusion.", "reversal"),
                 (suff1_text(d, neg(A), CN), [("rule", neg(A), CN)], f"Applied to {name}, this would yield the opposite conclusion.", "opposite"),
                 (nec_text(d, D, None, CN), nec_cls(D, None, CN), f"Diagram: {lab(d, CN)} → {lab(d, D)}. The facts say nothing about whether {name} {ls(d, D)}, so this doesn’t apply.", "no-effect"),
                 (suff1_text(d, A, NCN), [("rule", A, NCN)], f"Diagram: {lab(d, A)} → {lab(d, NCN)}. It covers only those who {lpl(d, A)}, and {name} doesn’t, so it says nothing about {name}.", "no-effect")]
    prem = [("fact", 0, f) for f in facts]; goal = ("fact", 0, concl)
    if not entails(prem + key[1], goal) or not consistent(prem + key[1]): return None
    if not fresh_sig("prj", d["id"], frozenset(facts), concl): return None
    choices = [(key[0], key[2], None)]
    for txt, cls, why, trap in cands:
        if entails(prem + cls, goal): return None
        choices.append((txt, why, trap))
    stem = rng.choice(PRJ_STEMS).format(sp=low(sp))
    return finalize(f"g-prj-{n_id:04d}", "prj", "prj", "medium", ["conditional"], stim, stem, choices)

# ------------------------------------------------------------------ run
PLAN = [("mbt0", 150, lambda i: gen_mbt(i, False, rng.random() < .4)),
        ("mbt1", 150, lambda i: gen_mbt(10000 + i, True, rng.random() < .4)),
        ("sa", 200, gen_sa),
        ("flawrev", 120, lambda i: gen_flaw(i, "rev")),
        ("flawneg", 120, lambda i: gen_flaw(i, "neg")),
        ("par", 120, lambda i: gen_parallel(i, False)),
        ("pflaw", 120, lambda i: gen_parallel(i, True)),
        ("quant", 160, gen_quant),
        ("flawq", 80, gen_flawq),
        ("mbf", 120, gen_mbf),
        ("prcs", 60, lambda i: gen_prc(i, "suff")),
        ("prcn", 60, lambda i: gen_prc(1000 + i, "nec")),
        ("prj", 100, gen_prj)]
out, seen = [], set()
for tag, n, fn in PLAN:
    made, tries, i = 0, 0, 0
    while made < n and tries < n * 30:
        tries += 1; i += 1
        q = fn(i)
        if not q: continue
        key = q["stim"] + "|" + "|".join(sorted(q["ch"]))
        if key in seen or q["stim"] in seen: continue
        if len(set(q["ch"])) != 5: continue
        seen.add(key); seen.add(q["stim"])
        out.append(q); made += 1
    print(f"{tag}: {made} generated ({tries} tries)")
# unique ids
ids = [q["id"] for q in out]
assert len(ids) == len(set(ids)), "duplicate ids"
(ROOT / "site" / "q-formal.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
print(f"total {len(out)} -> q-formal.json {(ROOT / 'site' / 'q-formal.json').stat().st_size/1024:.0f} KB")
