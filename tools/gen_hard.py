#!/usr/bin/env python3
"""Hard questions for the top steps of the Daily Climb.

Generated families, each checked by exhaustive model search:
  mbt-quant    two quantified statements ('most', 'all', 'some', 'no') with exactly one valid consequence
  mbf-quant    the one claim those statements make impossible
  mbt-cond     five-rule conditional chains in mixed phrasing
  sa-cond      the missing link in a three-rule argument
  par-quant    match a valid quantifier pattern
  pflaw-quant  match a flawed quantifier pattern
Correct answers come only from known-valid patterns, and the model check must agree. A wrong answer is used
only when the check finds a countermodel (for 'must be true') or a model (for 'cannot be true'), so every
wrong answer is proven wrong. Hand-written hard questions come from content/hard.json.
Writes site/q-hard.json.
"""
import itertools, json, random
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DOMAINS = json.loads((ROOT / "content" / "domains.json").read_text())
HAND = json.loads((ROOT / "content" / "hard.json").read_text())
rng = random.Random(20261130)
L5 = "ABCDE"


class Dom:
    def __init__(s, d):
        s.d, s.id, s.noun, s.place = d, d["id"], d["noun"], d["place"]
        s.nouns = d.get("nouns", d["noun"] + "s")
        s.preds, s.names, s.who, s.speaker = d["preds"], d.get("names", []), d.get("who", ""), d.get("speaker", "")
    def sg(s, i): return s.preds[i][2]
    def pl(s, i): return s.preds[i][3]
    def lab(s, i): return s.preds[i][1]
    def art(s): return "an" if s.noun[0] in "aeiou" else "a"
    def grp(s, i): return f"{s.nouns} who {s.pl(i)}"


DOMS = [Dom(d) for d in DOMAINS]
cap = lambda t: t[0].upper() + t[1:]

# ------------------------------------------------------------------ quantifier model check
# Three groups A, B, C; a model gives a head count (0-3) to each of the 8 Venn regions.
REG = list(itertools.product([0, 1], repeat=3))
M = np.array(list(itertools.product(range(4), repeat=8)), dtype=np.int16)
_cc = {}
def card(x, y, yv):
    k = (x, y, yv)
    if k not in _cc:
        idx = [i for i, r in enumerate(REG) if r[x] == 1 and r[y] == yv]
        _cc[k] = M[:, idx].sum(1)
    return _cc[k]

def ev(st, imp):
    k, x, y = st
    xy, xn = card(x, y, 1), card(x, y, 0)
    if k == "all": v = xn == 0; return v & ((xy + xn) > 0) if imp else v
    if k == "no": v = xy == 0; return v & ((xy + xn) > 0) if imp else v
    if k == "some": return xy > 0
    if k == "somenot": return xn > 0
    if k == "most": return xy > xn
    if k == "mostnot": return xn > xy
    raise ValueError(k)

def sat(sts, imp):
    v = np.ones(len(M), bool)
    for s in sts: v &= ev(s, imp)
    return v

def both(f):
    """Same verdict whether or not 'all' and 'no' are read as implying the group is nonempty; else None."""
    a, b = f(False), f(True)
    return a if a == b else None

def entails(prem, c): return both(lambda imp: not (sat(prem, imp) & ~ev(c, imp)).any())
def consistent(prem, c): return both(lambda imp: bool((sat(prem, imp) & ev(c, imp)).any()))
def canon(st): k, x, y = st; return (k, min(x, y), max(x, y)) if k in ("some", "no") else st

KINDS = ["all", "some", "no", "most", "mostnot", "somenot"]
POOL = sorted({canon((k, x, y)) for k in KINDS for x in range(3) for y in range(3) if x != y})

def qtext(D, P, st, v=None):
    k, x, y = st
    X, Y = P[x], P[y]
    v = rng.randrange(2) if v is None else v
    if k in ("some", "no") and rng.random() < 0.5: X, Y = Y, X
    if k == "all": return [f"every {D.noun} who {D.sg(X)} {D.sg(Y)}", f"all {D.nouns} who {D.pl(X)} {D.pl(Y)}"][v]
    if k == "some": return [f"some {D.nouns} who {D.pl(X)} {D.pl(Y)}", f"at least one {D.noun} who {D.sg(X)} {D.sg(Y)}"][v]
    if k == "no": return [f"no {D.noun} who {D.sg(X)} {D.sg(Y)}", f"none of the {D.nouns} who {D.pl(X)} {D.pl(Y)}"][v]
    if k == "most": return [f"most {D.nouns} who {D.pl(X)} {D.pl(Y)}", f"more than half of the {D.nouns} who {D.pl(X)} {D.pl(Y)}"][v]
    if k == "mostnot": return f"most {D.nouns} who {D.pl(X)} do not {D.pl(Y)}"
    if k == "somenot": return f"some {D.nouns} who {D.pl(X)} do not {D.pl(Y)}"

def topic(D, P, st):
    k, x, y = st
    if k in ("some", "no"): return f"whether any {D.noun} who {D.sg(P[x])} {D.sg(P[y])}"
    return f"what share of the {D.grp(P[x])} {D.pl(P[y])}"

def stronger(target):
    k, x, y = target
    if k == "some": return {canon(("most", x, y)), canon(("most", y, x)), ("all", x, y), ("all", y, x)}
    if k == "most": return {("all", x, y)}
    if k == "mostnot": return {canon(("no", x, y))}
    if k == "somenot": return {("mostnot", x, y), canon(("no", x, y))}
    return set()

MBT = {
 "V1": ([("most", 0, 1), ("most", 0, 2)], ("some", 1, 2)),
 "V2": ([("most", 0, 1), ("all", 1, 2)], ("most", 0, 2)),
 "V3": ([("most", 0, 1), ("no", 1, 2)], ("mostnot", 0, 2)),
 "V4": ([("all", 0, 1), ("most", 2, 0)], ("most", 2, 1)),
 "V5": ([("no", 0, 1), ("most", 2, 0)], ("mostnot", 2, 1)),
 "V6": ([("some", 0, 1), ("all", 1, 2)], ("some", 0, 2)),
 "V7": ([("some", 0, 1), ("no", 1, 2)], ("somenot", 0, 2)),
}

def why_valid(pid, D, P):
    a, b, c = P
    g, s, p, n, nn = D.grp, D.sg, D.pl, D.noun, D.nouns
    return {
     "V1": f"More than half of the {g(a)} {p(b)}, and more than half {p(c)}. Two groups that each make up more than half of the same group must overlap, so at least one {n} {s(b)} and {s(c)}.",
     "V2": f"Every {n} who {s(b)} {s(c)}, and most {g(a)} {p(b)}. All of those {nn} {p(c)}, so most {g(a)} {p(c)}.",
     "V3": f"Most {g(a)} {p(b)}, and no {n} who {s(b)} {s(c)}. So all of those {nn} fail to {p(c)}: most {g(a)} do not {p(c)}.",
     "V4": f"Most {g(c)} {p(a)}, and every {n} who {s(a)} {s(b)}. So most {g(c)} {p(b)}.",
     "V5": f"Most {g(c)} {p(a)}, and no {n} who {s(a)} {s(b)}. So most {g(c)} do not {p(b)}.",
     "V6": f"Some {g(a)} {p(b)}, and every {n} who {s(b)} {s(c)}. So those {nn} {p(c)} too.",
     "V7": f"Some {g(a)} {p(b)}, and no {n} who {s(b)} {s(c)}. So those {nn} do not {p(c)}.",
    }[pid]

TAKE_Q = {
 "V1": "Two ‘most’ statements about the same group force an overlap: if most A are B and most A are C, some B are C. Two ‘most’ statements that chain from one group to another force nothing.",
 "V2": "‘Most’ carries through an ‘all’: most A are B and all B are C gives most A are C. It doesn’t carry through another ‘most.’",
 "V3": "Combine ‘most’ with ‘no’: most A are B and no B are C gives most A are not C.",
 "V4": "‘Most’ carries through an ‘all’: most C are A and all A are B gives most C are B.",
 "V5": "Combine ‘most’ with ‘no’: most C are A and no A are B gives most C are not B.",
 "V6": "‘Some’ carries through an ‘all’: some A are B and all B are C gives some A are C.",
 "V7": "‘Some’ combined with ‘no’: some A are B and no B are C gives some A are not C.",
}

def pick_domain_preds(D, k=3):
    return rng.sample(range(len(D.preds)), k)

def stim_from(D, P, prem):
    order = prem[:]
    rng.shuffle(order)
    sents = [qtext(D, P, s) for s in order]
    return f"{D.place} {sents[0]}. " + " ".join(cap(t) + "." for t in sents[1:])

STEM_MBT = ["Which one of the following must be true if the statements above are true?",
            "If the statements above are true, which one of the following must also be true?",
            "Which one of the following can be properly inferred from the statements above?"]
STEM_MBF = ["If the statements above are true, which one of the following CANNOT be true?",
            "Which one of the following must be false if the statements above are true?"]

def finalize(q, ch, why, trap, ans_text):
    """Shuffle choices with a seed taken from the id so rebuilding gives the same order."""
    r = random.Random(q["id"])
    idx = list(range(5)); r.shuffle(idx)
    q["ch"] = [ch[i] for i in idx]; q["why"] = [why[i] for i in idx]; q["trap"] = [trap[i] for i in idx]
    q["ans"] = q["ch"].index(ans_text)
    return q

def gen_mbt_quant(pid, D, n):
    prem, target = MBT[pid]
    P = pick_domain_preds(D)
    assert entails(prem, target) is True, (pid, "target not entailed")
    pc = {canon(s) for s in prem}
    cands = []
    for c in POOL:
        if c in pc or c == canon(target): continue
        e, k = entails(prem, c), consistent(prem, c)
        if e is not False or k is None: continue          # entailed, or unclear: never used as a wrong answer
        if not k: tag = "opposite"
        elif any(c == (s[0], s[2], s[1]) for s in prem if s[0] in ("all", "most", "mostnot", "somenot")): tag = "reversal"
        elif c in stronger(target): tag = "too-strong"
        else: tag = "unsupported"
        score = {"reversal": 3, "too-strong": 3, "opposite": 1.5, "unsupported": 1}[tag]
        if set(c[1:]) == set(target[1:]): score += 1.5
        cands.append((score + rng.random(), c, tag))
    cands.sort(reverse=True)
    chosen, tags = [], {}
    for _, c, tag in cands:
        if tags.get(tag, 0) >= 2: continue
        chosen.append((c, tag)); tags[tag] = tags.get(tag, 0) + 1
        if len(chosen) == 4: break
    assert len(chosen) == 4
    tt = cap(qtext(D, P, target)) + "."
    ch, why, trap = [tt], ["Correct. " + why_valid(pid, D, P)], [None]
    for c, tag in chosen:
        t = cap(qtext(D, P, c)) + "."
        if tag == "opposite":
            w = "This can’t be true given the statements."
            if not consistent([target], c): w += f" They guarantee that {qtext(D, P, target, 0)}."
        elif tag == "reversal":
            w = f"This reverses the given statement about {D.grp(P[c[2]])}. What share of one group belongs to a second says nothing about what share of the second belongs to the first."
        elif tag == "too-strong":
            w = f"Too strong. The statements guarantee only that {qtext(D, P, target, 0)}."
        else:
            w = f"This could be false. The statements don’t settle {topic(D, P, c)}."
        ch.append(t); why.append(w); trap.append(tag)
    if len(set(ch)) < 5: return None
    q = {"id": f"h-mbtq-{n:03d}", "type": "mbt", "sub": "mbt-quant", "diff": "hard", "concepts": ["quantifiers"], "src": "gen",
         "stim": stim_from(D, P, prem), "stem": rng.choice(STEM_MBT), "take": TAKE_Q[pid]}
    return finalize(q, ch, why, trap, tt)

MBF = {
 "C1": ([("most", 0, 1), ("most", 0, 2)], [("no", 1, 2)], "V1"),
 "C2": ([("most", 0, 1), ("all", 1, 2)], [("no", 0, 2), ("mostnot", 0, 2)], "V2"),
 "C3": ([("most", 0, 1), ("no", 1, 2)], [("most", 0, 2), ("all", 0, 2)], "V3"),
 "C4": ([("all", 0, 1), ("most", 2, 0)], [("no", 2, 1), ("mostnot", 2, 1)], "V4"),
 "C5": ([("some", 0, 1), ("all", 1, 2)], [("no", 0, 2)], "V6"),
 "C6": ([("no", 0, 1), ("most", 2, 0)], [("most", 2, 1), ("all", 2, 1)], "V5"),
}

def gen_mbf_quant(pid, D, n):
    prem, bad, vid = MBF[pid]
    P = pick_domain_preds(D)
    target = rng.choice(bad)
    assert consistent(prem, target) is False, (pid, target)
    pc = {canon(s) for s in prem}
    cands = []
    for c in POOL:
        if c in pc or canon(c) in {canon(b) for b in bad}: continue
        if consistent(prem, c) is not True: continue
        e = entails(prem, c)
        if e is None: continue
        score = (2 if set(c[1:]) == set(target[1:]) else 0) + (1.5 if c[0] in ("no", "mostnot", "somenot") else 0) + rng.random()
        cands.append((score, c, e))
    cands.sort(reverse=True)
    chosen = cands[:4]
    tt = cap(qtext(D, P, target)) + "."
    ch = [tt]; why = ["Correct. This can’t be true. " + why_valid(vid, D, P)]; trap = [None]
    for _, c, e in chosen:
        ch.append(cap(qtext(D, P, c)) + ".")
        why.append("This must be true, so it can certainly be true." if e else f"This could be true. The statements don’t settle {topic(D, P, c)}.")
        trap.append("could-be-true")
    if len(set(ch)) < 5: return None
    q = {"id": f"h-mbfq-{n:03d}", "type": "mbf", "sub": "mbf-quant", "diff": "hard", "concepts": ["quantifiers"], "src": "gen",
         "stim": stim_from(D, P, prem), "stem": rng.choice(STEM_MBF),
         "take": "To find what can’t be true, work out what must be true first. The answer contradicts it. " + TAKE_Q[vid]}
    return finalize(q, ch, why, trap, tt)

# ------------------------------------------------------------------ conditional model check (one person, six traits)
ROWS = list(itertools.product([False, True], repeat=6))
def lit_val(row, L): return row[L[0]] == L[1]
def holds(rules, row): return all((not lit_val(row, a)) or lit_val(row, b) for a, b in rules)
def c_entails(rules, a, b): return all((not lit_val(r, a)) or lit_val(r, b) for r in ROWS if holds(rules, r))
def c_possible(rules, a): return any(lit_val(r, a) for r in ROWS if holds(rules, r))
neg = lambda L: (L[0], not L[1])

def sgL(D, L): return D.sg(L[0]) if L[1] else "does not " + D.pl(L[0])
def plL(D, L): return D.pl(L[0]) if L[1] else "do not " + D.pl(L[0])
def labL(D, L): return D.lab(L[0]) if L[1] else "/" + D.lab(L[0])
def sym(D, a, b): return f"{labL(D, a)} → {labL(D, b)}"

def ctext(D, a, b, allow_contra=True):
    """One English sentence saying 'a → b', in a randomly chosen form; sometimes stated as its contrapositive."""
    if allow_contra and rng.random() < 0.45: a, b = neg(b), neg(a)
    forms = [lambda: f"every {D.noun} who {sgL(D, a)} {sgL(D, b)}"]
    if a[1]: forms.append(lambda: f"{D.art()} {D.noun} {D.sg(a[0])} only if they {plL(D, b)}")
    if a[1]: forms.append(lambda: f"only {D.nouns} who {plL(D, b)} {D.pl(a[0])}")
    if b[1]: forms.append(lambda: f"unless {D.art()} {D.noun} {D.sg(b[0])}, they {plL(D, neg(a))}")
    if not b[1]: forms.append(lambda: f"no {D.noun} who {sgL(D, a)} {D.sg(b[0])}")
    if a[1] and b[1]: forms.append(lambda: f"all {D.nouns} who {D.pl(a[0])} {D.pl(b[0])}")
    return rng.choice(forms)()

def ctext2(D, a, b, allow_contra=True):
    """Like ctext, but also reports whether the sentence states the contrapositive."""
    contra = allow_contra and rng.random() < 0.45
    return (ctext(D, neg(b), neg(a), False) if contra else ctext(D, a, b, False)), contra

def classify(rules, a, b):
    if c_entails(rules, a, neg(b)):
        return "opposite"
    if c_entails(rules, b, a):
        return "negation" if (not a[1] and not b[1]) else "reversal"
    return "unsupported"

def cond_why(D, tag, a, b):
    if tag == "opposite": return f"This contradicts the rules. They give {sym(D, a, neg(b))}."
    if tag == "reversal": return f"This reverses {sym(D, b, a)}. Meeting a necessary condition doesn’t guarantee the sufficient one."
    if tag == "negation": return f"This negates both sides of {sym(D, neg(a), neg(b))} without reversing them. Failing a sufficient condition tells you nothing about the necessary one."
    return f"Nothing in the rules takes you from {labL(D, a)} to {labL(D, b)}."

def pick_cond(cands, k=4):
    cands.sort(reverse=True)
    out, tags, seen = [], {}, set()
    for score, a, b, tag in cands:
        key = frozenset([(a, b), (neg(b), neg(a))])
        if key in seen or tags.get(tag, 0) >= 2: continue
        seen.add(key); tags[tag] = tags.get(tag, 0) + 1; out.append((a, b, tag))
        if len(out) == k: break
    return out

LITS = [(a, p) for a in range(6) for p in (True, False)]

def gen_mbt_cond(D, n):
    atoms = rng.sample(range(6), 6)
    chain = [(a, rng.random() < 0.6) for a in atoms[:5]]
    noise = (atoms[5], rng.random() < 0.6)
    rules = [(chain[i], chain[i + 1]) for i in range(4)] + [(noise, chain[rng.choice([2, 3])])]
    start, end = rng.choice([(0, 4), (0, 4), (0, 3), (1, 4)])
    ta, tb = chain[start], chain[end]
    assert c_entails(rules, ta, tb)
    cands = []
    for a in LITS:
        for b in LITS:
            if a[0] == b[0] or not c_possible(rules, a) or c_entails(rules, a, b): continue
            tag = classify(rules, a, b)
            score = rng.random() + {"reversal": 3, "negation": 2.5, "opposite": 1, "unsupported": 0}[tag]
            if {a[0], b[0]} <= {c[0] for c in chain[start:end + 1]}: score += 1.5
            if noise[0] in (a[0], b[0]): score += 1
            cands.append((score, a, b, tag))
    picks = pick_cond(cands)
    tt, contra = ctext2(D, ta, tb)
    tt = cap(tt) + "."
    path = " → ".join(labL(D, c) for c in chain[start:end + 1])
    w = f"Correct. Chain the rules: {path}. So {sym(D, ta, tb)}."
    if contra: w += f" This choice states the contrapositive, {sym(D, neg(tb), neg(ta))}, which says the same thing."
    ch, why, trap = [tt], [w], [None]
    for a, b, tag in picks:
        ch.append(cap(ctext(D, a, b, False)) + "."); why.append(cond_why(D, tag, a, b)); trap.append(tag)
    if len(set(ch)) < 5: return None
    order = rules[:]; rng.shuffle(order)
    sents = [ctext(D, a, b) for a, b in order]
    stim = f"{D.place} {sents[0]}. " + " ".join(cap(t) + "." for t in sents[1:])
    q = {"id": f"h-mbtc-{n:03d}", "type": "mbt", "sub": "mbt-cond", "diff": "hard", "concepts": ["conditional"], "src": "gen",
         "stim": stim, "stem": rng.choice(STEM_MBT),
         "take": "Translate every rule into an arrow first, including the ‘unless’ and ‘only’ rules, then chain them. Watch for a rule that joins the chain partway: it guarantees what comes after the join, not what comes before."}
    return finalize(q, ch, why, trap, tt)

STEM_SA = ["The conclusion follows logically if which one of the following is assumed?",
           "Which one of the following, if assumed, enables the conclusion above to be properly drawn?"]

def gen_sa_cond(D, n):
    atoms = rng.sample(range(6), 5)
    L = [(a, rng.random() < 0.6) for a in atoms]
    rules = [(L[0], L[1]), (L[2], L[3]), (L[3], L[4])]
    need = (L[1], L[2])
    suff = lambda c: c_entails(rules + [c], L[0], L[4])
    assert not suff((L[0], L[0])) and suff(need)
    cands = []
    lits = [(a, p) for a in atoms for p in (True, False)]
    for a in lits:
        for b in lits:
            if a[0] == b[0] or suff((a, b)): continue
            if (a, b) in (need, (neg(need[1]), neg(need[0]))): continue
            if c_entails(rules, a, b): tag, w, sc = "premise", f"The argument already gives this, so it adds nothing. The gap between {labL(D, L[1])} and {labL(D, L[2])} remains.", 1.5
            elif (a, b) in ((L[2], L[1]), (neg(L[1]), neg(L[2]))):
                tag = "negation" if (a, b) == (neg(L[1]), neg(L[2])) else "reversal"
                w = f"This {'negates both sides of' if tag == 'negation' else 'reverses'} the link the argument needs, {sym(D, L[1], L[2])}. It still doesn’t take you from {labL(D, L[1])} to {labL(D, L[2])}."
                sc = 3
            elif (a, b) in ((L[4], L[0]), (neg(L[0]), neg(L[4]))):
                tag = "negation" if a == neg(L[0]) else "reversal"
                w, sc = f"This {'negates' if tag == 'negation' else 'reverses'} the conclusion rather than supporting it. The gap between {labL(D, L[1])} and {labL(D, L[2])} remains.", 2.5
            else:
                tag, w, sc = "unsupported", f"Even with this, nothing connects {labL(D, L[1])} to {labL(D, L[2])}, so the conclusion still doesn’t follow.", 0
            if {a[0], b[0]} & {L[1][0], L[2][0]}: sc += 1
            cands.append((sc + rng.random(), a, b, tag, w))
    cands.sort(reverse=True)
    picks, tags, seen = [], {}, set()
    for _, a, b, tag, w in cands:
        key = frozenset([(a, b), (neg(b), neg(a))])
        if key in seen or tags.get(tag, 0) >= 2: continue
        seen.add(key); tags[tag] = tags.get(tag, 0) + 1; picks.append((a, b, tag, w))
        if len(picks) == 4: break
    tt, contra = ctext2(D, *need)
    tt = cap(tt) + "."
    w = f"Correct. It supplies the missing link: {' → '.join(labL(D, x) for x in L)}."
    if contra: w += f" It’s stated as the contrapositive, {sym(D, neg(L[2]), neg(L[1]))}, which says the same thing."
    ch, why, trap = [tt], [w], [None]
    for a, b, tag, ww in picks:
        ch.append(cap(ctext(D, a, b, False)) + "."); why.append(ww); trap.append(tag)
    if len(set(ch)) < 5: return None
    order = rules[:]; rng.shuffle(order)
    sents = [ctext(D, a, b) for a, b in order]
    body = f"{D.place} {sents[0]}. " + " ".join(cap(t) + "." for t in sents[1:])
    if D.names and rng.random() < 0.5:
        nm = rng.choice(D.names)
        concl = f" {nm}, {D.who}, {sgL(D, L[0])}. So {nm} {sgL(D, L[4])}."
    else:
        concl = " So " + ctext(D, L[0], L[4], False) + "."
    q = {"id": f"h-sa-{n:03d}", "type": "sa", "sub": "sa-cond", "diff": "hard", "concepts": ["conditional", "assumption"], "src": "gen",
         "stim": f"{D.speaker}: {body}{concl}", "stem": rng.choice(STEM_SA),
         "take": "Diagram the premises and the conclusion. The assumption that makes it valid fills the one gap in the chain, and it may be stated as a contrapositive."}
    return finalize(q, ch, why, trap, tt)

# ------------------------------------------------------------------ parallel patterns
PAT = {
 "V1": ([("most", 0, 1), ("most", 0, 2)], ("some", 1, 2)),
 "V2": ([("most", 0, 1), ("all", 1, 2)], ("most", 0, 2)),
 "V3": ([("most", 0, 1), ("no", 1, 2)], ("mostnot", 0, 2)),
 "V4": ([("all", 0, 1), ("most", 2, 0)], ("most", 2, 1)),
 "V6": ([("some", 0, 1), ("all", 1, 2)], ("some", 0, 2)),
 "I1": ([("most", 0, 1), ("most", 1, 2)], ("most", 0, 2)),
 "I2": ([("all", 0, 1), ("some", 1, 2)], ("some", 0, 2)),
 "I3": ([("most", 0, 1), ("all", 2, 1)], ("some", 0, 2)),
 "I4": ([("most", 0, 1), ("some", 1, 2)], ("some", 0, 2)),
 "I5": ([("all", 0, 1), ("most", 1, 2)], ("most", 0, 2)),
}
PATTXT = {
 "V1": "most A are B, most A are C, so some B are C", "V2": "most A are B, all B are C, so most A are C",
 "V3": "most A are B, no B are C, so most A are not C", "V4": "all A are B, most C are A, so most C are B",
 "V6": "some A are B, all B are C, so some A are C", "I1": "most A are B, most B are C, so most A are C",
 "I2": "all A are B, some B are C, so some A are C", "I3": "most A are B, all C are B, so some A are C",
 "I4": "most A are B, some B are C, so some A are C", "I5": "all A are B, most B are C, so most A are C",
}
FLAW = {
 "I1": "the A’s that are B might all be among the B’s that aren’t C.",
 "I2": "the B’s that are C might not include any A’s.",
 "I3": "A’s and C’s both fall inside B, but they could fill different parts of it.",
 "I4": "the B’s that are C might not include any A’s.",
 "I5": "all the A’s could be among the B’s that aren’t C.",
}
PFLAW_SET = {"I1": ["V2", "V1", "I4", "I3"], "I2": ["V6", "V4", "I3", "I1"], "I3": ["V2", "V1", "I2", "I4"],
             "I4": ["V1", "V6", "I1", "I2"], "I5": ["V4", "V2", "I2", "I3"]}
PAR_SET = {"V1": ["I1", "I4", "V2", "V6"], "V2": ["I1", "I5", "V6", "V3"], "V3": ["I1", "I5", "V2", "V6"],
           "V4": ["I5", "I1", "V2", "V6"], "V6": ["I2", "I4", "V2", "V1"]}
for k, (pr, cn) in PAT.items():
    assert entails(pr, cn) is (k[0] == "V"), k

CONC = ["So", "Therefore,", "Hence,", "It follows that"]
def arg_text(D, pid):
    pr, cn = PAT[pid]
    P = pick_domain_preds(D)
    order = pr[:]; rng.shuffle(order)
    a, b = (qtext(D, P, s) for s in order)
    return f"{D.place} {a}. {cap(b)}. {rng.choice(CONC)} {qtext(D, P, cn)}."

def gen_parallel(kind, pid, n):
    doms = rng.sample(DOMS, 6)
    stim = f"{doms[0].speaker}: " + arg_text(doms[0], pid)
    others = (PFLAW_SET if kind == "pflaw" else PAR_SET)[pid]
    tt = arg_text(doms[1], pid)
    if kind == "pflaw": w0 = f"Correct. Same pattern: {PATTXT[pid]}. Same flaw: {FLAW[pid]}"
    else: w0 = f"Correct. Same valid pattern: {PATTXT[pid]}."
    ch, why, trap = [tt], [w0], [None]
    for D, x in zip(doms[2:], others):
        ch.append(arg_text(D, x)); trap.append("different-form")
        if kind == "pflaw":
            why.append(f"This argument is valid ({PATTXT[x]}), so it doesn’t share the flaw." if x[0] == "V"
                       else f"This is flawed too, but its pattern is different: {PATTXT[x]}. The argument above is {PATTXT[pid]}.")
        else:
            why.append(f"This one is flawed ({PATTXT[x]}): {FLAW[x]}" if x[0] == "I"
                       else f"Valid, but a different pattern: {PATTXT[x]}. The argument above is {PATTXT[pid]}.")
    if len(set(ch)) < 5: return None
    if kind == "pflaw":
        q = {"id": f"h-pflaw-{n:03d}", "type": "pflaw", "sub": "pflaw-quant",
             "stem": "The flawed pattern of reasoning in the argument above is most similar to that in which one of the following arguments?",
             "take": "Match the quantifier in every statement and which group each statement is about. A look-alike with ‘all’ where the original has ‘most’ is often valid."}
    else:
        q = {"id": f"h-par-{n:03d}", "type": "parallel", "sub": "par-quant",
             "stem": "Which one of the following arguments is most similar in its pattern of reasoning to the argument above?",
             "take": "Write each argument as a pattern of ‘most,’ ‘all,’ ‘some,’ and ‘no,’ then match it exactly. A flawed look-alike usually changes one quantifier or swaps which group a statement is about."}
    q.update({"diff": "hard", "concepts": ["quantifiers"], "src": "gen", "stim": stim})
    return finalize(q, ch, why, trap, tt)

# ------------------------------------------------------------------ build
def many(fn, count, args_cycle):
    out, stims, n, tries = [], set(), 1, 0
    while len(out) < count and tries < count * 20:
        tries += 1
        q = fn(*args_cycle(len(out)), n)
        if q and q["stim"] not in stims:
            stims.add(q["stim"]); out.append(q); n += 1
    return out

def main():
    qs = []
    mv = list(MBT)
    qs += many(gen_mbt_quant, 70, lambda i: (mv[i % len(mv)], DOMS[i % len(DOMS)]))
    cv = list(MBF)
    qs += many(gen_mbf_quant, 48, lambda i: (cv[i % len(cv)], DOMS[(i * 3) % len(DOMS)]))
    qs += many(gen_mbt_cond, 50, lambda i: (DOMS[i % len(DOMS)],))
    qs += many(gen_sa_cond, 50, lambda i: (DOMS[(i * 7) % len(DOMS)],))
    pf = list(PFLAW_SET)
    qs += many(lambda pid, n: gen_parallel("pflaw", pid, n), 30, lambda i: (pf[i % len(pf)],))
    pv = list(PAR_SET)
    qs += many(lambda pid, n: gen_parallel("par", pid, n), 25, lambda i: (pv[i % len(pv)],))
    for h in HAND:
        q = dict(h); q["diff"] = "hard"; q["src"] = "hand"; qs.append(q)
    (ROOT / "site" / "q-hard.json").write_text(json.dumps(qs, ensure_ascii=False, indent=0))
    from collections import Counter
    print("q-hard.json:", len(qs), "questions", dict(Counter(q["sub"] for q in qs)))
    print("keys:", dict(Counter("ABCDE"[q["ans"]] for q in qs)))

if __name__ == "__main__":
    main()
