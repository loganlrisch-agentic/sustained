"""Apply the independent reviewer's round-1 fixes (9 major, 26 minor) to the content files."""
import json
from pathlib import Path

C = Path(__file__).resolve().parents[1] / "content"
lr1 = json.loads((C / "lr1.json").read_text()); lr2 = json.loads((C / "lr2.json").read_text())
Q = {q["id"]: q for q in lr1 + lr2}
A, B, Cc, D, E = range(5)

def setc(qid, k, text=None, why=None, trap="__keep__"):
    q = Q[qid]
    if text is not None: q["ch"][k] = text
    if why is not None: q["why"][k] = why
    if trap != "__keep__": q["trap"][k] = trap

# --- MAJOR
setc("q13", D, why="Negate it: the author did travel outside Marlow. That alone does nothing to the argument. The letter was still written in Marlow, and travel would matter only if it brought wood-pulp paper made before 1850 into Marlow, which is a different claim (the one the correct answer rules out). The negated statement leaves the argument’s support intact, so the argument doesn’t require this.")
Q["q13"]["take"] = "Use the negation test on assumption questions: negate the answer, and if the argument falls apart, the argument requires it. ‘Falls apart’ means the premises no longer support the conclusion, not that the conclusion becomes false. Answers stronger than necessary (‘anywhere,’ ‘never’) usually fail the test."
setc("q18", B, trap="opposite", why="Diagram: Deserves → Relies on coincidence. This makes heavy coincidence a requirement for deserving a prize, the opposite of the critic’s view. Kaplan’s novel satisfies this necessary condition, which tells us nothing about whether it deserves the prize. The argument needs Coincidence → /Deserves (equivalently, Deserves → /Coincidence).")
setc("q44", A, trap="half-right", why="Relevant, but much less useful than the correct answer. Weekday riders got no free rides, so they work as a comparison group: if weekday ridership rose just as sharply, something other than the program may explain the weekend increase. But even a clear answer leaves the bigger gap open: the argument still needs the new weekend riders to be people who would otherwise have driven downtown.")
Q["q09"]["take"] = "‘Must’ introduces a necessary condition, and anything described as ‘required’ is one. Meeting a necessary condition doesn’t, by itself, guarantee the outcome. Only a sufficient condition does."

# --- MINOR (questions)
setc("q02", A, why="This is evidence. It comes after ‘After all,’ and together with the claim about how admirers view the ending, it supports the ‘So’ sentence, which in turn supports the first sentence.")
setc("q02", E, why="The critic predicts how admirers will react to one film. This choice generalizes about adaptations that change endings, which the critic never does.")
Q["q02"]["take"] = "Words like ‘so’ and ‘thus’ can mark an intermediate conclusion. The overall conclusion is the claim the premises ultimately support, directly or through a chain, and it doesn’t support anything further."
setc("q06", Cc, trap="too-strong", why="Ben says only that Ana’s conclusion doesn’t necessarily follow. He never claims music lessons hurt math performance.")
setc("q10", D, trap="wrong-flaw", why="This contradicts the editorial’s own premise and doesn’t describe the faulty inference.")
setc("q09", E, why="Nothing suggests the requirement will change, and a change wouldn’t describe the logical error. The flaw is treating a requirement as a guarantee.")
setc("q13", A, why="Stronger than needed. The argument doesn’t need wood-pulp paper to be absent everywhere, only that this letter’s paper wasn’t made elsewhere and brought to Marlow before 1850. Negate it (‘some place made wood-pulp paper before 1850’) and the argument can still stand, since that paper may never have reached Marlow.")
setc("q13", B, text="The paper on which the letter was written had not been brought to Marlow from elsewhere before 1850.")
Q["q15"]["take"] = "On necessary assumption questions, the right answer is often modest (‘can provide,’ ‘at least some’). Sweeping answers may make the argument work, but the argument usually doesn’t require them. Let the negation test decide."
setc("q16", Cc, text="A significant number of commuters who now drive into the city center would choose to park at the garage rather than drive into the center.",
     why="Correct. The premises show only that commuters will be able to avoid driving into the center. Negate this (hardly any would choose the garage over driving in) and there’s no reason to expect less congestion, so the argument depends on it.")
setc("q17", Cc, text="Anyone who does not volunteer at the campus tutoring center has a grade point average below 3.0.")
setc("q20", E, why="General year-to-year variation affects both groups of farms in the same year, so it doesn’t explain why the clover farms did better.")
Q["q24"]["why"][Cc] = Q["q24"]["why"][Cc].replace("per ride", "per cyclist")
setc("q29", E, text="Some employees at Corbel Design who work on the Ash project are permitted to skip the monthly safety review.")
setc("q32", E, text="Most members of the Riverside Book Club are retired teachers who live in Riverside.", trap="too-strong",
     why="Two ‘most’ statements guarantee only some overlap. With 10 members, 6 might live in Riverside and 6 might be retired teachers, with only 2 who are both. That isn’t most of the club.")
Q["q39"]["take"] = "‘Only if’ introduces necessary conditions. Here the conforming judgment denies the outcome because a necessary condition fails. Meeting the necessary conditions doesn’t, by itself, establish the outcome."
setc("q43", Cc, why="Shaw asserts this. Ortiz never says what a novel’s quality mainly depends on. Ortiz’s reasoning suggests characters carry a lot of weight, but that’s far weaker evidence than the direct clash over whether this is Greer’s best work.")
setc("q44", B, why="Correct. If most would otherwise have driven, the program likely did reduce downtown car traffic. If few would have (they would otherwise have walked, biked, or stayed home), ridership could double with little or no reduction in driving.")

(C / "lr1.json").write_text(json.dumps(lr1, ensure_ascii=False, indent=1))
(C / "lr2.json").write_text(json.dumps(lr2, ensure_ascii=False, indent=1))

# --- drills
dr = json.loads((C / "drills.json").read_text())
R = dr["condRules"]
R["requires"] = "‘A requires B’ and ‘To A, you must B’ are A → B: the term after ‘requires’ or ‘must’ is necessary. With ‘required’ and ‘necessary,’ the thing described as required or necessary is the necessary condition, and the term after ‘for’ or ‘to’ is sufficient: ‘B is necessary for A’ and ‘B is required to A’ are both A → B."
R["if"] = "‘If’ (but not ‘only if’) introduces the sufficient condition, wherever it appears in the sentence."
R["sufficient"] = "The thing called sufficient, or that guarantees something, is the sufficient condition: ‘A is sufficient for B’ and ‘A guarantees B’ are both A → B. Watch the passive: ‘B is guaranteed if A’ is still A → B."
T = dr["types"]
T["str"]["cue"] = "‘Which one of the following, if true, …’ plus ‘strengthens’ or ‘supports the argument’: ‘if true’ applies to the answers, so take each answer as true; it should make the conclusion more likely. Contrast Most Strongly Supported, where ‘if true’ applies to the stimulus."
T["mss"]["cue"] = "‘The statements above, if true, most strongly support…’ or ‘most strongly supported by the information above’: the stimulus supports the answer; it should be very likely, not necessarily certain."
for it in dr["cond"]:
    if it["s"].startswith("The bridge will close unless"): it["r"][0] = "inspection done by Friday"
    if it["s"].startswith("Unless the shipment arrives today"): it["r"][0] = "shipment arrives today"
    if it["s"].startswith("Only employees with security clearance"): it["r"][0] = "employee with clearance"
for it in dr["neg"]:
    if it["s"] == "Whenever the river floods, the road closes.":
        it["ch"][1] = "On at least one occasion, the river floods and the road does not close."
    if it["s"] == "At least two of the witnesses lied.":
        it["why"] = "The negation of ‘two or more’ is ‘one or none’: at most one."
W = {p["id"]: p for p in dr["quant"]}
W["V5"]["why"] = "More than half of the {B} are {A}, and more than half of the {B} are {C}. Two majorities of the same group must overlap, so some {B} are both. Those {B} are {A} who are {C}."
W["V6"]["why"] = "More than half of the {B} are {C}, so some {B} are {C}. All {B} are {A}, so those {B} are {A} who are {C}. So some {A} are {C}."
W["V9"]["why"] = "Take the {A} who are {C}. All {A} are {B}, so those {A} are {B} who are {C}. So some {B} are {C}."
W["I2"]["why"] = "The {B} who are {A} and the {B} who are {C} could be different members of the {B}. Two ‘some’ statements never combine into a conclusion."
(C / "drills.json").write_text(json.dumps(dr, ensure_ascii=False, indent=1))

# --- lessons
ls = json.loads((C / "lessons.json").read_text())
L = {l["id"]: l for l in ls}
cw = L["cond-words"]["body"]
cw[0]["list"].append("the only: ‘The only A are B’ becomes A → B (the term after ‘the only’ is sufficient)")
cw[1]["list"] = [
    "only if: ‘A only if B’ becomes A → B",
    "requires, must, depends on: ‘A requires B’ becomes A → B",
    "required, necessary: these words come after the necessary condition, not before it. ‘B is required for A’ and ‘B is necessary for A’ both become A → B",
    "only: ‘Only A are B’ becomes B → A",
]
cw[4]["list"][1] = "‘If’ (but not ‘only if’) introduces the sufficient condition wherever it appears: ‘B if A’ is A → B."
for b in L["conditional"]["body"]:
    if b.get("h") == "The only two valid moves": b["h"] = "The two valid moves with one conditional"
for b in L["numbers"]["body"]:
    if b.get("h") == "Rates vs. counts":
        b["p"] = "Risk and safety are rates, such as accidents per ride or per rider. A drop in the number of accidents doesn’t show that cycling got safer if the amount of cycling fell by as much or more. If accidents fell by half while rides fell by more than half, each ride became riskier."
for b in L["causal"]["body"]:
    if b.get("list"):
        b["list"] = [x.replace("**Third factor:** some C causes both A and B (family income leads to both music lessons and tutoring).",
                               "**Third factor:** some C causes both A and B (family income pays for music lessons and also for math tutoring, which raises math grades).") for x in b["list"]]
    if b.get("h") == "How to evaluate":
        b["p"] = "Ask what happened in a comparison group (Did farms that didn’t switch methods also improve?) and what would have happened without the supposed cause (Would the new bus riders otherwise have driven?)."
tl = L["traps"]["body"][0]["list"]
L["traps"]["body"][0]["list"] = [("**Opposite:** points the wrong way: strengthens instead of weakens, contradicts the passage, or describes the reverse of what the author does or believes." if x.startswith("**Opposite:**") else x) for x in tl]
(C / "lessons.json").write_text(json.dumps(ls, ensure_ascii=False, indent=1))

# sanity: no letter references left in explanations
import re
for q in lr1 + lr2:
    for w in q["why"]:
        if re.search(r"\(([A-E])\)", w): print("letter reference:", q["id"], w[:60])
print("round-1 fixes applied")
