"""Validate the LSAT content, machine-check every formal-logic item, and build site/bank.json.

Checks:
  1. Structure of every LR question (5 choices, key, explanations, trap tags, known types/concepts).
  2. Quantifier drill patterns: validity proven by exhaustive model enumeration
     (Venn-region counts 0..K, K in {3,4}), under both 'sets may be empty' and
     'all named sets non-empty' conventions. Invalid patterns must still be possible.
  3. Conditional drill: the option generator is checked by truth table for every item.
  4. LR questions built on formal logic (q17 q18 q19 q29 q30 q32 q38 q39 q41 q09 q10)
     are encoded and checked: only the keyed answer is entailed / sufficient.
"""
import itertools, json, sys, datetime
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
C = ROOT / "content"
errors = []

def err(msg):
    errors.append(msg)
    print("ERROR:", msg)

lr = json.loads((C / "lr1.json").read_text()) + json.loads((C / "lr2.json").read_text())
lessons = json.loads((C / "lessons.json").read_text())
drills = json.loads((C / "drills.json").read_text())

TYPE_NAMES = {k: v["name"] for k, v in drills["types"].items()}
TYPE_LESSON = {"mc": "t-mc", "role": "t-role", "method": "t-role", "flaw": "t-flaw", "na": "assumption",
               "sa": "assumption", "str": "t-sw", "wkn": "t-sw", "mbt": "t-inference", "mss": "t-inference",
               "mbf": "t-inference", "par": "t-paradox", "prj": "t-principle", "prc": "t-principle",
               "parallel": "t-parallel", "pflaw": "t-parallel", "dis": "t-disagree", "agr": "t-disagree",
               "eval": "t-evaluate"}
TRAPS = {"premise": "Restates a premise", "intermediate": "Intermediate conclusion", "opposing": "Opposing view",
         "too-strong": "Too strong (extreme)", "too-weak": "Too weak", "reversal": "Mistaken reversal", "negation": "Mistaken negation",
         "out-of-scope": "Out of scope", "opposite": "Opposite", "unsupported": "Unsupported",
         "wrong-flaw": "Wrong flaw", "not-assumed": "Not required", "one-speaker": "Only one speaker",
         "agree": "Both speakers agree", "no-effect": "No impact", "half-right": "Half right, half wrong", "wrong-part": "Wrong role",
         "different-form": "Different structure", "does-task": "Does the job (EXCEPT trap)", "disputed": "They disagree on this",
         "could-be-true": "Could be true"}
LESSON_IDS = {l["id"] for l in lessons}
CONCEPTS = ["structure", "conditional", "quantifiers", "causal", "sampling", "numbers", "assumption"]


SUBS = {
 "mc": ["mc", "Main conclusion", "Find the claim everything else supports."],
 "role": ["role", "Role of a statement", "Say what job one claim does in the argument."],
 "method": ["method", "Argument technique", "Describe how an argument works, in general terms."],
 "method-reply": ["method", "Responses in a dialogue", "Describe how the second speaker answers the first."],
 "flaw-causal": ["flaw", "Causal reasoning", "A correlation or a sequence treated as proof of cause."],
 "flaw-rev": ["flaw", "Mistaken reversal", "A requirement treated as a guarantee: ‘A → B, and B, so A.’"],
 "flaw-neg": ["flaw", "Mistaken negation", "‘Not A, so not B’ from ‘If A, then B.’"],
 "flaw-sample": ["flaw", "Sampling", "A conclusion drawn from an unrepresentative sample."],
 "flaw-pct": ["flaw", "Relative vs. absolute", "Counts, percentages, and rates treated as if they were interchangeable."],
 "flaw-quant": ["flaw", "Most vs. all", "‘Most’ treated as ‘all.’"],
 "flaw-part": ["flaw", "Part and whole", "What's true of the parts treated as true of the whole, or the reverse."],
 "flaw-source": ["flaw", "Attacking the source", "Judging a claim by who makes it: personal attacks, authority, popularity."],
 "flaw-shift": ["flaw", "Shifting meaning", "A key word changes meaning partway through."],
 "flaw-absence": ["flaw", "Lack of evidence", "No proof treated as disproof, or 'could be' treated as 'is.'"],
 "flaw-choice": ["flaw", "False choice", "Two options treated as the only ones."],
 "flaw-circular": ["flaw", "Circular reasoning", "The conclusion is already assumed in a premise."],
 "flaw-compare": ["flaw", "Bad comparison", "A comparison or analogy that ignores a relevant difference."],
 "na-defend": ["na", "Defender", "Rules out something that would wreck the argument."],
 "na-bridge": ["na", "Supporter (bridge)", "Links the premise’s idea to the conclusion’s idea."],
 "sa-cond": ["sa", "Conditional bridge", "Diagram the argument and supply the missing link."],
 "sa-bridge": ["sa", "Bridge the gap", "Link the new idea in the conclusion to the evidence."],
 "str-causal": ["str", "Causal", "Rule out alternatives or show the cause-effect link."],
 "str-sample": ["str", "Sampling", "Show that the sample represents the group in the conclusion."],
 "str-plan": ["str", "Plans and predictions", "Show that people will respond the way the plan needs."],
 "str-evidence": ["str", "Shore up the evidence", "Make the evidence more reliable or more relevant."],
 "str-except": ["str", "EXCEPT", "Four answers strengthen; find the one that doesn't."],
 "wkn-alt": ["wkn", "Alternate explanation", "Something else could have caused the effect."],
 "wkn-rev": ["wkn", "Reverse causation", "The supposed effect may be the cause."],
 "wkn-sample": ["wkn", "Sampling", "The sample doesn’t represent the group."],
 "wkn-plan": ["wkn", "Plans and predictions", "People could respond in a way that defeats the goal."],
 "wkn-rate": ["wkn", "Rates vs. counts", "The count or share changed because the total changed."],
 "wkn-measure": ["wkn", "Measurement change", "The number changed because what was counted changed."],
 "wkn-analogy": ["wkn", "Bad comparison", "The things compared differ in a way that matters."],
 "wkn-except": ["wkn", "EXCEPT", "Four answers weaken; find the one that doesn't."],
 "mbt-cond": ["mbt", "Conditional chains", "Combine rules and use contrapositives."],
 "mbt-quant": ["mbt", "Quantifiers", "Some, most, all, none."],
 "mbt-num": ["mbt", "Numbers", "Totals, averages, and percentages."],
 "mbt-fact": ["mbt", "Combine the facts", "Put two facts together to get what has to follow."],
 "mss": ["mss", "Most strongly supported", "Very likely, with nothing added."],
 "mss-blank": ["mss", "Complete the argument", "Fill in the conclusion the premises point to."],
 "mbf-cond": ["mbf", "Conditional rules", "Find the one claim the rules rule out."],
 "mbf-quant": ["mbf", "Quantifiers", "Find the one claim that ‘most,’ ‘all,’ and ‘some’ statements make impossible."],
 "mbf-num": ["mbf", "Numbers", "Totals, rates, and percentages that rule one claim out."],
 "exp-std": ["par", "Resolve the discrepancy", "Find the fact that makes both observations true."],
 "exp-except": ["par", "EXCEPT", "Four answers explain; find the one that doesn’t."],
 "prj": ["prj", "Justify with a principle", "Pick the rule that yields the conclusion."],
 "prj-illus": ["prj", "Name the principle", "Pick the principle a situation or judgment illustrates."],
 "prj-parallel": ["prj", "Parallel principle", "Find the case that follows the same principle as the one described."],
 "prc-suff": ["prc", "If–then principles", "The rule says what follows when its conditions are met."],
 "prc-nec": ["prc", "Only-if principles", "The rule sets requirements; failing one rules the action out."],
 "par-quant": ["parallel", "Quantifier patterns", "Match how the argument combines ‘most,’ ‘all,’ and ‘some.’"],
 "par-cond": ["parallel", "Conditional patterns", "Match the logical form of the argument."],
 "par-gen": ["parallel", "Everyday patterns", "Match how the argument moves when it isn’t formal logic."],
 "pflaw-quant": ["pflaw", "Quantifier flaws", "Match the same faulty ‘most’ or ‘some’ chain."],
 "pflaw-cond": ["pflaw", "Formal logic errors", "Match the same flaw: a reversal, a negation, or ‘most’ treated as ‘must.’"],
 "pflaw-gen": ["pflaw", "Everyday flaws", "Match the same reasoning error: cause, sample, part and whole, and more."],
 "dis": ["dis", "Point of disagreement", "One speaker says yes; the other says no."],
 "agr": ["agr", "Point of agreement", "Both speakers are committed to it."],
 "eval-causal": ["eval", "Causal", "Comparison groups and alternative causes."],
 "eval-sample": ["eval", "Sampling", "Do the people sampled match the group in the conclusion?"],
 "eval-plan": ["eval", "Plans and predictions", "Will the plan reach the people and behavior it targets?"],
 "eval-numbers": ["eval", "Rates vs. counts", "Did the amount of activity or the counting change?"]
}
SUB_OF = {"q01": "mc", "q02": "mc", "q03": "mc", "q04": "role", "q05": "role", "q06": "method-reply",
 "q07": "flaw-causal", "q08": "flaw-causal", "q09": "flaw-rev", "q10": "flaw-neg", "q11": "flaw-sample", "q12": "flaw-pct",
 "q13": "na-defend", "q14": "na-defend", "q15": "na-bridge", "q16": "na-bridge", "q17": "sa-cond", "q18": "sa-cond", "q19": "sa-cond",
 "q20": "str-causal", "q21": "str-causal", "q22": "str-evidence", "q23": "str-causal", "q24": "wkn-rate", "q25": "wkn-rev", "q26": "wkn-alt",
 "q27": "wkn-plan", "q28": "wkn-sample", "q29": "mbt-cond", "q30": "mbt-cond", "q31": "mbt-num", "q32": "mbt-quant", "q33": "mss", "q34": "mss",
 "q35": "exp-std", "q36": "exp-std", "q37": "exp-except", "q38": "prj", "q39": "prc-nec", "q40": "par-cond", "q41": "pflaw-cond",
 "q42": "dis", "q43": "dis", "q44": "eval-causal", "q45": "eval-causal"}
for q in lr:
    q["sub"] = SUB_OF[q["id"]]
    if SUBS[q["sub"]][0] != q["type"]: err(f"{q['id']}: sub-type {q['sub']} does not belong to type {q['type']}")
    q["src"] = "hand"

# ---------------------------------------------------------------- 1. structure
TYPE_ORDER = ["mc", "role", "method", "flaw", "na", "sa", "str", "wkn", "mbt", "mss", "mbf", "par", "prj", "prc",
              "parallel", "pflaw", "dis", "agr", "eval"]
seen = set()

def check_struct(q):
    i = q["id"]
    if i in seen: err(f"{i}: duplicate id")
    seen.add(i)
    if q["type"] not in TYPE_NAMES: err(f"{i}: unknown type {q['type']}")
    if q["type"] not in TYPE_ORDER: err(f"{i}: type {q['type']} missing from typeOrder")
    if q.get("sub") not in SUBS: err(f"{i}: unknown sub-type {q.get('sub')}")
    elif SUBS[q["sub"]][0] != q["type"]: err(f"{i}: sub-type {q['sub']} does not belong to type {q['type']}")
    if q["diff"] not in ("seasy", "easy", "medium", "hard", "vhard"): err(f"{i}: difficulty must be seasy/easy/medium/hard/vhard")
    for c in q["concepts"]:
        if c not in CONCEPTS: err(f"{i}: unknown concept {c}")
    if len(q["ch"]) != 5: err(f"{i}: needs 5 choices")
    if len(q["why"]) != 5: err(f"{i}: needs 5 explanations")
    if len(q["trap"]) != 5: err(f"{i}: needs 5 trap tags")
    if not (0 <= q["ans"] < 5): err(f"{i}: bad key")
    for k in range(5):
        t = q["trap"][k]
        if k == q["ans"]:
            if t is not None: err(f"{i}: keyed choice has a trap tag")
            if not q["why"][k].startswith("Correct."): err(f"{i}: keyed explanation must start with 'Correct.'")
        else:
            if t not in TRAPS: err(f"{i}: choice {'ABCDE'[k]} trap tag {t!r} unknown")
            if q["why"][k].startswith("Correct"): err(f"{i}: wrong choice {'ABCDE'[k]} explained as correct")
        if not q["ch"][k].strip() or not q["why"][k].strip(): err(f"{i}: empty choice or explanation")
        if "  " in q["ch"][k] or "{" in q["ch"][k] or "{" in q["stem"]: err(f"{i}: formatting problem in choice {'ABCDE'[k]} or stem")
    if q.get("except") and "EXCEPT" not in q["stem"]: err(f"{i}: EXCEPT flag without EXCEPT stem")
    if "EXCEPT" in q["stem"] and not q.get("except"): err(f"{i}: EXCEPT stem without flag")
    if len(set(q["ch"])) != 5: err(f"{i}: duplicate choice text")
    if TYPE_LESSON[q["type"]] not in LESSON_IDS: err(f"{i}: missing type lesson")
    if not q.get("take"): err(f"{i}: missing takeaway")

for q in lr: check_struct(q)
sys.path.insert(0, str(ROOT / "tools"))
import real
real_qs = real.build(SUBS)
print(f"q-real.json: {len(real_qs)} questions from content/real and content/hard.json")
GEN_FILES = [ROOT / "site" / n for n in ("q-frames.json", "q-real.json")]
gen = []
for gf in GEN_FILES:
    arr = json.loads(gf.read_text())
    for q in arr:
        check_struct(q)
        if q.get("src") not in ("gen", "frame", "hand"): err(f"{q['id']}: generated item without src")
    gen += arr
    print(f"structure: {gf.name}: {len(arr)} questions checked")
print(f"structure: {len(lr)} hand-written questions checked")

# ---------------------------------------------------------------- 2. quantifier patterns
REG = list(itertools.product([0, 1], repeat=3))  # membership in (A,B,C) per region

def quant_tables(K):
    counts = np.array(list(itertools.product(range(K + 1), repeat=8)), dtype=np.int64)
    idx = {"A": 0, "B": 1, "C": 2}
    def size(*conds):  # conds: list of (set, member?)
        mask = [all(r[idx[s]] == m for s, m in conds) for r in REG]
        return counts[:, np.array(mask)].sum(axis=1)
    def truth(form, x, y):
        nx = size((x, 1)); nxy = size((x, 1), (y, 1)); nxny = size((x, 1), (y, 0))
        return {"all": nxny == 0, "no": nxy == 0, "some": nxy > 0, "somenot": nxny > 0, "most": 2 * nxy > nx}[form]
    nonempty = (size(("A", 1)) > 0) & (size(("B", 1)) > 0) & (size(("C", 1)) > 0)
    return truth, nonempty

for K in (3, 4):
    truth, nonempty = quant_tables(K)
    for p in drills["quant"]:
        prem = truth(*p["p"][0]) & truth(*p["p"][1])
        concl = truth(*p["c"])
        for label, scope in (("empty-ok", np.ones_like(prem)), ("nonempty", nonempty)):
            P = prem & scope
            if not P.any(): err(f"quant {p['id']}: premises unsatisfiable ({label})")
            valid = not (P & ~concl).any()
            if valid != p["valid"]: err(f"quant {p['id']}: claimed valid={p['valid']} but model check says {valid} (K={K}, {label})")
            if not p["valid"] and not (P & concl).any(): err(f"quant {p['id']}: conclusion impossible ({label})")
print("quantifier patterns: model-checked at K=3 and K=4, both conventions")

# ---------------------------------------------------------------- 3. conditional option generator
def lit_val(lit, env):  # lit = (atom, negated)
    v = env[lit[0]]
    return (not v) if lit[1] else v

def impl(a, b): return lambda env: (not lit_val(a, env)) or lit_val(b, env)
def neg(lit): return (lit[0], not lit[1])

def equivalent(f, g, atoms):
    for vals in itertools.product([False, True], repeat=len(atoms)):
        env = dict(zip(atoms, vals))
        if f(env) != g(env): return False
    return True

for it in drills["cond"]:
    if it["k"] not in drills["condRules"]: err(f"cond: unknown rule key {it['k']}")
    L = (it["l"][0], it["l"][1]); R = (it["r"][0], it["r"][1])
    if L[0] == R[0]: err(f"cond: same label both sides in {it['s']}")
    atoms = [L[0], R[0]]
    correct = impl(L, R)
    right = {"C": impl(L, R), "CP": impl(neg(R), neg(L))}
    wrong = {"REV": impl(R, L), "INV": impl(neg(L), neg(R)), "LNR": impl(L, neg(R)), "NLR": impl(neg(L), R)}
    for k, f in right.items():
        if not equivalent(f, correct, atoms): err(f"cond: right option {k} not equivalent for {it['s']}")
    for k, f in wrong.items():
        if equivalent(f, correct, atoms): err(f"cond: wrong option {k} equivalent for {it['s']}")
print(f"conditional drill: option generator verified on {len(drills['cond'])} items")

# ---------------------------------------------------------------- 4. formal LR checks
def models(props, n):
    """All interpretations of unary predicates over a domain of n individuals."""
    for bits in itertools.product([False, True], repeat=len(props) * n):
        yield [dict(zip(props, bits[i * len(props):(i + 1) * len(props)])) for i in range(n)]

def forall(D, f): return all(f(x) for x in D)
def exists(D, f): return any(f(x) for x in D)
def most(D, a, b):
    A = [x for x in D if a(x)]
    return 2 * sum(1 for x in A if b(x)) > len(A)

def check_entailment(qid, props, nmax, premises, choices, goal_kind, goal=None, key=None):
    """goal_kind 'mbt': which choices are entailed by premises. 'sa': which choices + premises entail goal."""
    winners = []
    for idx, ch in enumerate(choices):
        if ch is None: continue
        ok, consistent = True, False
        for n in range(1, nmax + 1):
            for D in models(props, n):
                if not premises(D): continue
                if goal_kind == "mbt":
                    if not ch(D): ok = False; break
                    consistent = True
                else:
                    if not ch(D): continue
                    consistent = True
                    if not goal(D): ok = False; break
            if not ok: break
        if ok and consistent: winners.append(idx)
    if winners != [key]:
        err(f"{qid}: formal check found winners {['ABCDE'[w] for w in winners]}, key is {'ABCDE'[key]}")
    else:
        print(f"{qid}: formal check OK ({'ABCDE'[key]} is the only {'entailed' if goal_kind == 'mbt' else 'sufficient'} choice)")

key = {q["id"]: q["ans"] for q in lr}

# q17  Eligible→GPA ; Eligible(m) ; ∴ Volunteer(m).  individual 0 is Marcus.
check_entailment("q17", ["E", "G", "V"], 4,
    lambda D: forall(D, lambda x: (not x["E"]) or x["G"]) and D[0]["E"],
    [lambda D: forall(D, lambda x: (not x["V"]) or x["G"]),
     lambda D: exists(D, lambda x: x["E"] and x["V"]),
     lambda D: forall(D, lambda x: x["V"] or not x["G"]),
     lambda D: forall(D, lambda x: (not x["V"]) or x["E"]),
     lambda D: most(D, lambda x: x["G"], lambda x: x["V"])],
    "sa", goal=lambda D: D[0]["V"], key=key["q17"])

# q18  Coincidence(k), AwardedPrize(k) ; ∴ ¬Deserves(k). (C = earlier novels, not formalizable -> None)
check_entailment("q18", ["Co", "De", "Wi"], 4,
    lambda D: D[0]["Co"] and D[0]["Wi"],
    [lambda D: most(D, lambda x: x["Wi"], lambda x: not x["Co"]),
     lambda D: forall(D, lambda x: (not x["De"]) or x["Co"]),
     None,
     lambda D: forall(D, lambda x: x["Co"] or x["De"]),
     lambda D: forall(D, lambda x: (not x["Co"]) or not x["De"])],
    "sa", goal=lambda D: not D[0]["De"], key=key["q18"])

# q19  propositional: G→R, R→Cl ; ∴ G→Dec.  (E introduces an unrelated atom: Visit)
check_entailment("q19", ["G", "R", "Cl", "Dec", "Vis"], 1,
    lambda D: ((not D[0]["G"]) or D[0]["R"]) and ((not D[0]["R"]) or D[0]["Cl"]),
    [lambda D: (not D[0]["Dec"]) or D[0]["Cl"],
     lambda D: D[0]["G"],
     lambda D: D[0]["G"] or not D[0]["Dec"],
     lambda D: (not D[0]["Cl"]) or D[0]["Dec"],
     lambda D: (not D[0]["R"]) or D[0]["Vis"]],
    "sa", goal=lambda D: (not D[0]["G"]) or D[0]["Dec"], key=key["q19"])

# q29  ∀(Ash→T) ; ∀(T→¬S) ; ∃(Ash∧Arch)
check_entailment("q29", ["Ash", "T", "S", "Ar"], 3,
    lambda D: forall(D, lambda x: (not x["Ash"]) or x["T"]) and forall(D, lambda x: (not x["T"]) or not x["S"])
              and exists(D, lambda x: x["Ash"] and x["Ar"]),
    [lambda D: exists(D, lambda x: x["Ar"] and not x["S"]),
     lambda D: forall(D, lambda x: (not x["Ar"]) or x["T"]),
     lambda D: forall(D, lambda x: (not x["T"]) or x["Ash"]),
     lambda D: forall(D, lambda x: (not x["Ar"]) or not x["S"]),
     lambda D: exists(D, lambda x: x["Ash"] and x["S"])],
    "mbt", key=key["q29"])

# q30  domain = days. Park→Fest ; Fest∧¬Rain→Park ; Park→Close ; day 0: Fest∧¬Close.
#      C ('canceled') modeled as an unconstrained property Can of day 0.
check_entailment("q30", ["Fest", "Rain", "Park", "Close", "Can"], 3,
    lambda D: forall(D, lambda x: (not x["Park"]) or x["Fest"]) and
              forall(D, lambda x: not (x["Fest"] and not x["Rain"]) or x["Park"]) and
              forall(D, lambda x: (not x["Park"]) or x["Close"]) and D[0]["Fest"] and not D[0]["Close"],
    [lambda D: D[0]["Park"],
     lambda D: D[0]["Rain"],
     lambda D: D[0]["Can"],
     lambda D: forall(D, lambda x: not (x["Fest"] and x["Rain"]) or not x["Park"]),
     lambda D: forall(D, lambda x: (not x["Close"]) or x["Fest"])],
    "mbt", key=key["q30"])

# q32  most M are R ; most M are T   (choices about M, R, T)
check_entailment("q32", ["M", "R", "T"], 6,
    lambda D: most(D, lambda x: x["M"], lambda x: x["R"]) and most(D, lambda x: x["M"], lambda x: x["T"]),
    [lambda D: most(D, lambda x: x["T"] and x["R"], lambda x: x["M"]),
     lambda D: exists(D, lambda x: x["M"] and x["R"] and x["T"]),
     lambda D: most(D, lambda x: x["M"] and x["R"], lambda x: x["T"]),
     lambda D: exists(D, lambda x: x["M"] and x["T"] and not x["R"]),
     lambda D: most(D, lambda x: x["M"], lambda x: x["R"] and x["T"])],
    "mbt", key=key["q32"])

# q38  facts: Harm, ¬Need, Authentic. Which principle + facts ⊨ ¬Publish ? (D,E not formalizable)
check_entailment("q38", ["Harm", "Need", "Auth", "Pub"], 1,
    lambda D: D[0]["Harm"] and not D[0]["Need"] and D[0]["Auth"],
    [lambda D: (not D[0]["Auth"]) or D[0]["Pub"],
     lambda D: not (D[0]["Harm"] and not D[0]["Need"]) or not D[0]["Pub"],
     lambda D: (not D[0]["Pub"]) or D[0]["Auth"],
     None, None],
    "sa", goal=lambda D: not D[0]["Pub"], key=key["q38"])

# q39  principle Fund→(Acc∧Vote): which judgment is entailed by principle + that answer's facts?
def q39_judgment(facts, verdict):
    def f(D):
        x = D[0]
        principle = (not x["Fund"]) or (x["Acc"] and x["Vote"])
        return principle and facts(x)
    return f, verdict
winners = []
judgments = [
    (lambda x: x["Acc"] and x["Vote"], lambda x: x["Fund"]),     # A
    (lambda x: not x["Vote"], lambda x: not x["Fund"]),          # B
    (lambda x: x["Vote"], lambda x: x["Fund"]),                  # C
    (lambda x: True, lambda x: not x["Fund"]),                   # D (cost is not in the principle)
    (lambda x: x["Acc"] and not x["Vote"], lambda x: x["Fund"]), # E
]
for idx, (facts, verdict) in enumerate(judgments):
    ok = True
    for D in models(["Fund", "Acc", "Vote"], 1):
        x = D[0]
        if ((not x["Fund"]) or (x["Acc"] and x["Vote"])) and facts(x) and not verdict(x):
            ok = False
    if ok: winners.append(idx)
if winners != [key["q39"]]: err(f"q39: formal check winners {['ABCDE'[w] for w in winners]}")
else: print("q39: formal check OK (B is the only judgment the principle requires)")

# q41  validity of each argument form: original invalid; only A shares 'All A are B; x is B; so x is A'
def valid_arg(props, prem, concl, n=3):
    for k in range(1, n + 1):
        for D in models(props, k):
            if prem(D) and not concl(D): return False
    return True
orig = valid_arg(["A", "B"], lambda D: forall(D, lambda x: (not x["A"]) or x["B"]) and D[0]["B"], lambda D: D[0]["A"])
forms = {
    "A": valid_arg(["A", "B"], lambda D: forall(D, lambda x: (not x["A"]) or x["B"]) and D[0]["B"], lambda D: D[0]["A"]),
    "B": valid_arg(["A", "B"], lambda D: forall(D, lambda x: (not x["A"]) or x["B"]) and D[0]["A"], lambda D: D[0]["B"]),
    "C": valid_arg(["A", "B"], lambda D: forall(D, lambda x: (not x["A"]) or x["B"]) and not D[0]["B"], lambda D: not D[0]["A"]),
    "D": valid_arg(["A", "B"], lambda D: most(D, lambda x: x["A"], lambda x: x["B"]) and D[0]["A"], lambda D: D[0]["B"]),
    "E": valid_arg(["A", "B"], lambda D: forall(D, lambda x: (not x["A"]) or x["B"]) and not D[0]["A"], lambda D: not D[0]["B"]),
}
if orig or forms["A"] or not forms["B"] or not forms["C"] or forms["D"] or forms["E"]:
    err(f"q41: validity pattern unexpected {orig} {forms}")
else:
    print("q41: formal check OK (original and A invalid with the same form; B, C valid; D, E different invalid forms)")

# q09 / q10  the stimulus inferences are invalid
if valid_arg(["V", "P"], lambda D: forall(D, lambda x: (not x["V"]) or x["P"]) and D[0]["P"], lambda D: D[0]["V"]):
    err("q09: coach's inference should be invalid")
if valid_arg(["R", "F"], lambda D: ((not D[0]["R"]) or D[0]["F"]) and not D[0]["R"], lambda D: not D[0]["F"], n=1):
    err("q10: editorial's inference should be invalid")
print("q09/q10: stimulus inferences confirmed invalid")

# ---------------------------------------------------------------- build bank
if errors:
    print(f"\n{len(errors)} error(s); bank not written.")
    sys.exit(1)

bank = {
    "version": datetime.date.today().isoformat(),
    "questions": lr,
    "lessons": lessons,
    "drills": drills,
    "typeLesson": TYPE_LESSON,
    "traps": TRAPS,
    "concepts": {c: next(l["title"] for l in lessons if l["id"] == c) for c in CONCEPTS},
    "subs": SUBS,
    "typeOrder": TYPE_ORDER,
    "files": [f.name for f in GEN_FILES],
}
out = ROOT / "site" / "bank.json"
out.write_text(json.dumps(bank, ensure_ascii=False, separators=(",", ":")))
print(f"\nbank.json written: {out.stat().st_size/1024:.1f} KB")

# ---------------------------------------------------------------- review packets
L = "ABCDE"
blind, keyed = [], []
for q in lr:
    head = f"### {q['id']}  ({TYPE_NAMES[q['type']]}, {q['diff']})\n\n{q['stim']}\n\n**{q['stem']}**\n\n" + \
           "\n".join(f"({L[k]}) {c}" for k, c in enumerate(q["ch"]))
    blind.append(head)
    keyed.append(head + f"\n\n**Key: ({L[q['ans']]})**\n\n" +
                 "\n".join(f"- ({L[k]}) [{q['trap'][k] or 'correct'}] {q['why'][k]}" for k in range(5)) +
                 f"\n\nTakeaway: {q['take']}")
(ROOT / "review" / "blind_questions.md").write_text("# LR questions (no key)\n\n" + "\n\n---\n\n".join(blind))
(ROOT / "review" / "keyed_questions.md").write_text("# LR questions with key and explanations\n\n" + "\n\n---\n\n".join(keyed))

def fmt(lit): return ("/" if lit[1] else "") + lit[0]
drill_txt = ["# Drill content\n", "## Conditional translations (sentence => diagram L → R)\n"]
for it in drills["cond"]:
    drill_txt.append(f"- {it['s']}  =>  {fmt(it['l'])} → {fmt(it['r'])}   [{it['k']}]")
drill_txt.append("\n### Rule explanations shown to the student\n")
for k, v in drills["condRules"].items(): drill_txt.append(f"- {k}: {v}")
drill_txt.append("\n## Negation drill (keyed answer marked *)\n")
for it in drills["neg"]:
    drill_txt.append(f"- {it['s']}\n" + "\n".join(f"    {'*' if k == it['ans'] else ' '} {c}" for k, c in enumerate(it["ch"])) + f"\n    why: {it['why']}")
drill_txt.append("\n## Question-stem identification (stem => type)\n")
for it in drills["stems"]:
    drill_txt.append(f"- {it['s']}  =>  {TYPE_NAMES[it['t']]}{' (EXCEPT)' if it.get('x') else ''}")
drill_txt.append("\n### Type cues shown to the student\n")
for k, v in drills["types"].items(): drill_txt.append(f"- {v['name']}: {v['cue']}")
drill_txt.append("\n## Quantifier patterns (already machine-verified; explanations need a wording check)\n")
for p in drills["quant"]:
    drill_txt.append(f"- {p['id']}: {p['p']} => {p['c']}  valid={p['valid']}\n    why: {p['why']}")
(ROOT / "review" / "drills.md").write_text("\n".join(drill_txt))

les_txt = ["# Lessons\n"]
for l in lessons:
    les_txt.append(f"## {l['title']}\n_{l['short']}_\n")
    for b in l["body"]:
        if b.get("h"): les_txt.append(f"### {b['h']}")
        if b.get("p"): les_txt.append(b["p"])
        for li in b.get("list", []): les_txt.append(f"- {li}")
        les_txt.append("")
(ROOT / "review" / "lessons.md").write_text("\n".join(les_txt))
print("review packets written")

# ---------------------------------------------------------------- frame review packets
fr = [q for q in gen if q["src"] == "frame"]
fb, fk = [], []
for q in fr:
    head = f"### {q['id']}  ({TYPE_NAMES[q['type']]} · {SUBS[q['sub']][1]}, {q['diff']})\n\n{q['stim']}\n\n**{q['stem']}**\n\n" + \
           "\n".join(f"({L[k]}) {c}" for k, c in enumerate(q["ch"]))
    fb.append(head)
    fk.append(head + f"\n\n**Key: ({L[q['ans']]})**\n\n" +
              "\n".join(f"- ({L[k]}) [{q['trap'][k] or 'correct'}] {q['why'][k]}" for k in range(5)) +
              f"\n\nTakeaway: {q['take']}")
(ROOT / "review" / "frames_blind.md").write_text("# Frame questions (no key)\n\n" + "\n\n---\n\n".join(fb))
(ROOT / "review" / "frames_keyed.md").write_text("# Frame questions with key and explanations\n\n" + "\n\n---\n\n".join(fk))
print(f"frame review packets written: {len(fr)} questions")
