# Lessons

## Argument structure
_Find the conclusion, the support, and the claims that are neither._

### The parts
- **Conclusion:** the claim the author wants you to accept.
- **Premise:** a claim offered as a reason to accept another claim.
- **Intermediate conclusion:** a claim that is supported by a premise and then used to support the main conclusion.
- **Opposing view:** a position the author argues against (‘Some argue…’, ‘Critics claim…’).
- **Concession:** a point the author grants even though it cuts against the conclusion (‘Admittedly…’, ‘It is true that…’).
- **Background:** context that sets up the argument without supporting anything.

### Indicator words
- Conclusion: so, therefore, thus, hence, consequently, clearly, it follows that, this shows that.
- Premise: because, since, for, after all, given that, as.
- Pivot: but, however, yet, nevertheless often introduce the author’s own position after an opposing view or a concession.

### The why test
Ask ‘Why should I believe this?’ of each candidate. If other sentences answer that question, the claim is supported. The main conclusion is the claim that is supported but supports nothing else in the argument. Indicator words help, but ‘so’ and ‘thus’ can mark an intermediate conclusion, so always check how the claims connect.

### Traps
- A premise offered as if it were the conclusion.
- An intermediate conclusion (often the sentence after ‘so’).
- The opposing view.
- A claim that goes further than the author did (‘should’ when the author only said ‘would not hurt’).

## Conditional logic
_Sufficient → necessary, the contrapositive, and the two classic errors._

### What a conditional says
‘If A, then B’ (A → B) means A is enough to guarantee B (A is **sufficient**), and B must happen whenever A does (B is **necessary** for A). It does not say A is the only way to get B, and it does not say B guarantees A.

### The two valid moves with one conditional
- **A happens, so B happens.** If it rains, the game is canceled. It rained. So the game is canceled.
- **B fails, so A fails.** This is the contrapositive, /B → /A. The game wasn’t canceled. So it didn’t rain.

### The two classic errors
- **Reversal (B, so A).** The game was canceled, so it rained. Wrong: something else could cancel the game. Flaw answers call this treating a necessary condition as if it were sufficient.
- **Negation (/A, so /B).** It didn’t rain, so the game wasn’t canceled. Wrong for the same reason. Flaw answers describe it as treating a sufficient condition as if it were required, or as the only way to get the result.

### Contrapositive
Reverse the two terms and negate both: A → B becomes /B → /A. These always say the same thing. The reversal (B → A) and the negation (/A → /B) say something different from A → B, though they are equivalent to each other.

### Chains
A → B and B → C combine into A → C, whose contrapositive is /C → /A. To chain two rules, the necessary condition of the first must match the sufficient condition of the second.

### Notation
This app uses 7Sage-style notation: → for ‘then’ and / for ‘not.’ So /B → /A reads ‘if not B, then not A.’ You can switch to the word ‘not’ in Settings.

## Translating conditional words
_How to turn ‘only if,’ ‘unless,’ ‘no,’ and ‘without’ into arrows._

### Words that introduce the sufficient condition (left side)
- if, when, whenever, every time
- all, every, each, any: ‘All A are B’ becomes A → B
- provided that: ‘A, provided that B’ becomes B → A
- in order to: ‘In order to qualify, you must register’ becomes Qualify → Register
- the only: ‘The only A are B’ becomes A → B (the term after ‘the only’ is sufficient)

### Words that introduce the necessary condition (right side)
- only if: ‘A only if B’ becomes A → B
- requires, must, depends on: ‘A requires B’ becomes A → B
- required, necessary: these words come after the necessary condition, not before it. ‘B is required for A’ and ‘B is necessary for A’ both become A → B
- only: ‘Only A are B’ becomes B → A

### Unless (and ‘except when’)
‘A unless B’ and ‘Unless B, A’ both become **/A → B**: negate the part without ‘unless’ and make it sufficient; the ‘unless’ part is necessary. The equivalent contrapositive is /B → A. ‘Not A unless B’ becomes A → B. ‘Unless’ never tells you what happens when B does occur.

### No and without
- ‘No A are B’ becomes A → /B (equivalently, B → /A).
- ‘No A without B’ and ‘Without B, there is no A’ become A → B.

### Watch out
- ‘Only’ and ‘the only’ point in opposite directions.
- ‘If’ (but not ‘only if’) introduces the sufficient condition wherever it appears: ‘B if A’ is A → B.
- ‘If and only if’ means the arrow goes both ways.

## Some, most, all, none
_What follows from quantity words and what doesn’t._

### Definitions
- **Some** = at least one, possibly all.
- **Most** = more than half, possibly all.
- **All** = every one.
- **None** = not even one.

### Which statements reverse
‘Some A are B’ means the same as ‘Some B are A,’ and ‘No A are B’ means the same as ‘No B are A.’ ‘All’ and ‘most’ do not reverse: ‘All A are B’ doesn’t mean ‘All B are A.’

### Valid combinations
- All A are B + all B are C → all A are C.
- All A are B + no B are C → no A are C.
- Some A are B + all B are C → some A are C.
- Most A are B + all B are C → most A are C.
- Most A are B + most A are C → some B are C. (Two majorities of the same group must overlap.)
- All A are B + most A are C → some B are C.

### Combinations that give you nothing
- Some A are B + some B are C.
- Most A are B + most B are C.
- All A are B + some B are C.
- All A are B + all C are B.

### Negations
- The negation of ‘all’ is ‘not all’: at least one is not.
- The negation of ‘some’ is ‘none.’
- The negation of ‘most’ is ‘half or fewer.’

## Causal reasoning
_Correlation isn’t causation. Alternatives, reversals, and how to test a causal claim._

### Spotting causal claims
Words like causes, leads to, is responsible for, results in, produces, improves, increases, reduces, and because of signal a causal conclusion. The evidence is usually a correlation (A and B tend to go together) or a sequence (B happened after A).

### Why a correlation may not mean A causes B
- **Alternative cause:** something else caused B (a new apartment complex, not the playground, brought the visitors).
- **Third factor:** some C causes both A and B (family income pays for music lessons and also for math tutoring, which raises math grades).
- **Reverse causation:** B causes A (productive employees get praised, rather than praise causing productivity).
- **Chance:** the association is coincidence, especially with a small sample or a single before-and-after comparison.

### How to weaken
- Show an alternative cause or a third factor.
- Show that the causation could run in reverse.
- Show the cause without the effect, or the effect without the cause.
- Show that the numbers are counts when the claim is about rates (fewer accidents because there are fewer riders).

### How to strengthen
- Rule out alternatives: the groups compared were alike in every other relevant way.
- Show that removing the cause makes the effect go away, or that adding the cause produces the effect.
- Show a mechanism linking the cause to the effect.
- Show the direction: the effect didn’t exist before the supposed cause.

### How to evaluate
Ask what happened in a comparison group (Did farms that didn’t switch methods also improve?) and what would have happened without the supposed cause (Would the new bus riders otherwise have driven?).

## Surveys and samples
_When a sample can, and can’t, support a general conclusion._

A sample supports a conclusion about a larger group only if it represents that group.

### Ways a sample fails
- **Biased selection:** the people sampled are especially likely to answer one way (baseball fans asked about a new stadium).
- **Self-selection:** people choose whether to respond, and those who choose may differ from those who don’t.
- **Too small:** a handful of cases can’t establish a pattern.
- **Different group:** the sample comes from a different population than the one in the conclusion.

### How it’s tested
- Flaw: the argument ‘draws a conclusion about a group from a sample that is unlikely to be representative of it.’
- Weaken: show that the sample differs from the population in a way that matters.
- Strengthen: show that the sample is representative.

## Percentages, rates, and amounts
_Percentages vs. amounts, rates vs. counts, totals vs. averages._

### Percentages are not amounts
40 percent of a small number can be less than 10 percent of a large number. To compare amounts, you need the totals.

### Rates vs. counts
Risk and safety are rates, such as accidents per ride or per rider. A drop in the number of accidents doesn’t show that cycling got safer if the amount of cycling fell by as much or more. If accidents fell by half while rides fell by more than half, each ride became riskier.

### Totals and averages
Total = number × average. If the number goes up while the total goes down, the average must have gone down.

### Typical flaws
- Treating a larger percentage as a larger amount.
- Treating fewer incidents as lower risk without checking how often the activity happened.
- Ignoring the base: a 50 percent increase from a tiny starting number may still be tiny.

## Necessary vs. sufficient assumptions
_What the argument needs versus what would make it airtight, plus the negation test._

### Necessary assumption: what the argument needs
A necessary assumption must be true for the argument to work. Test each answer by negating it: if the negated answer wrecks the argument, the answer is necessary. Correct answers are often modest (‘at least some,’ ‘can,’ ‘not entirely’), and many rule out an alternative explanation.

### Sufficient assumption: what would make it airtight
A sufficient assumption, added to the premises, guarantees the conclusion. It usually bridges an idea in the premises to a new idea in the conclusion, often as a conditional. Strong words like ‘all,’ ‘any,’ and ‘no’ are fine. Diagram the premises and conclusion, find the missing link, and remember that the answer may appear as a contrapositive.

### Telling them apart
- ‘Depends on,’ ‘requires,’ ‘relies on’: necessary.
- ‘Follows logically if… assumed,’ ‘enables the conclusion to be properly drawn’: sufficient.
- Necessary answers can be weak. Sufficient answers must be strong enough to guarantee the conclusion.

### Traps
- Too strong for a necessary assumption (‘anyone,’ ‘never,’ ‘only’).
- Too weak for a sufficient assumption (‘some,’ ‘most’).
- A reversal of the link the argument needs.

## Main conclusion questions
_Find the claim everything else supports, then match its meaning._

### Approach
- Work out what each claim does. The conclusion is supported and supports nothing else.
- Expect it after an opposing view or a concession, often right after ‘but.’
- Put it in your own words before reading the choices. The correct answer may use different words.
- If the conclusion refers back (‘This proposal should be rejected’), the right answer spells out what ‘this’ refers to.

### Traps
- Premises (true in the passage, but they are support).
- An intermediate conclusion.
- The opposing view.
- An answer stronger or broader than the author’s claim.

## Role and method questions
_Describe what a statement does, or how an argument proceeds._

### Role questions
Find the main conclusion first, then classify the statement: main conclusion, intermediate conclusion (supported and supporting), premise (support only), concession (granted but outweighed), opposing view (rejected), or background. Read each answer piece by piece. One wrong detail, such as ‘offered without support,’ makes the whole answer wrong.

### Method questions
Describe the technique in general terms. Common techniques: offering an alternative explanation, giving a counterexample to a general claim, arguing by analogy, showing that a view leads to an unacceptable consequence, questioning a source’s reliability, or showing that a premise is false. For a reply in a dialogue, say what the second speaker accepts, what they dispute, and what they add: a new consideration, a counterexample, or another explanation.

### Traps
Descriptions of something the argument doesn’t do (denying the evidence when the speaker accepts it), or of a relationship backward.

## Flaw questions
_Name the gap before you read the choices. Common flaws are listed here._

### Approach
Find the conclusion and the support, then say in your own words why the support doesn’t prove the conclusion. Flaw answers usually begin ‘overlooks the possibility that,’ ‘takes for granted that,’ ‘presumes, without providing justification, that,’ or ‘fails to consider.’

### Common flaws
- **Causal:** treats a correlation or a sequence as proof of cause; ignores reverse causation or other causes.
- **Conditional reversal:** treats a necessary condition as if it were sufficient.
- **Conditional negation:** treats a sufficient condition as if it were necessary.
- **Unrepresentative sample:** generalizes from a biased or tiny group.
- **Percent vs. amount:** treats a larger share as a larger number.
- **Part to whole:** assumes what’s true of the parts is true of the whole, or the reverse.
- **Attacking the person:** rejects a claim because of who made it instead of the evidence.
- **Inappropriate authority:** relies on someone without relevant expertise.
- **Equivocation:** uses a key word in two different senses.
- **False choice:** assumes there are only two options.
- **Absence of evidence:** treats a lack of proof that something is true as proof that it’s false.
- **Circular reasoning:** assumes the conclusion in a premise.

### Traps
A real flaw that this argument doesn’t commit, or a claim that the argument assumes something stronger than it needs (‘the only factor’).

## Strengthen and weaken
_Treat each answer as true and ask what it does to the gap._

### Approach
- Find the conclusion and the gap between evidence and conclusion before reading the choices.
- Accept each answer as true, even if it brings in new information.
- Strengtheners support the assumption or rule out alternatives. Weakeners show the assumption may be false or offer an alternative.
- The right answer doesn’t have to prove or disprove the conclusion. It only has to make it more or less likely.

### Plans and predictions
Ask whether people will actually do what the plan needs, and whether some other response could defeat the goal.

### When the evidence is a number
Check two things. Did the total change (fewer hours worked, fewer surgeries, more commuters)? Then a count or a percentage can move without any real change in the rate. And did what was counted change (who was included, what qualified, what went unrecorded)? A change in counting can look like a change in the world.

### Traps
- Out of scope: cost, popularity, or other topics the argument doesn’t depend on.
- Opposite: strengthens when you need to weaken, or the reverse.
- No effect: on topic, but it doesn’t change how well the evidence supports the conclusion.

### EXCEPT versions
‘Each of the following weakens the argument EXCEPT’: four answers weaken; the right answer either strengthens or does nothing.

## Must be true and most strongly supported
_The answer must follow from the facts, with nothing added._

### Must be true
The correct answer is guaranteed by the statements. Combine statements, especially conditionals and quantifiers, and test each answer: could all the statements be true while this answer is false? If yes, eliminate it.

### Most strongly supported
The correct answer is very likely given the statements, even if it isn’t guaranteed. Prefer modest answers that stay close to the facts.

### Traps
- Extreme wording the facts don’t back (‘only,’ ‘always,’ ‘will eventually’).
- Reversals of a conditional or an ‘all’ statement.
- Predictions and recommendations the facts don’t address.
- Answers that could be true but aren’t required.

### Cannot be true
Some questions ask which answer cannot be true (or must be false). The right answer contradicts what the statements force. Answers that could be true, including ones the statements never address, are wrong, and so is anything that must be true.

## Explain a discrepancy
_Find the fact that lets both surprising statements be true._

Identify the two facts that seem to conflict. The right answer adds information that shows how both can be true at once. It doesn’t deny either fact.

### Approach
- State the paradox in one sentence: ‘X happened, yet Y also happened.’
- Look for a difference between the situations being compared, or a factor that changed.
- New information is fine, because the answer is taken as true.

### Traps
- Answers that explain only one side.
- Answers that make the conflict worse.
- Background facts that didn’t change between the periods compared.

### EXCEPT versions
Four answers explain; the right answer doesn’t, often because it’s simply irrelevant.

## Principle questions
_Justify an argument with a rule, or apply a rule to a case._

### Justify (principle in the answers)
Pick the rule that, applied to the argument’s facts, produces its conclusion. Check both halves: the facts must satisfy the rule’s condition, and the rule’s result must match the conclusion. These work like sufficient assumptions.

### Apply or conform (principle in the stimulus)
Treat the principle as a conditional rule and apply it to each answer like a judge would. With ‘only if’ or ‘must’ principles, a valid judgment usually says the outcome should not happen because a necessary condition fails.

### If–then vs. only-if principles
An ‘if’ principle (‘If A and B, then C should happen’) applies only when every condition is met, and says nothing when one fails. An ‘only if’ or ‘unless’ principle (‘C should happen only if A and B’) sets requirements: failing one rules C out, but meeting all of them doesn’t require C.

### Traps
- Treating the principle’s necessary conditions as sufficient.
- A principle that points the opposite way.
- A principle about something the argument never relies on.

## Parallel reasoning and parallel flaw
_Match the logical shape, not the topic._

### Parallel reasoning
Describe the stimulus abstractly: what kinds of premises (conditional, ‘most,’ a fact about one individual), what kind of conclusion (conditional or definite, certain or probable), and whether it’s valid. The right answer matches all of these, though its premises may come in a different order.

### Parallel flaw
Name the flaw first (reversal, negation, ‘most’ treated as ‘all’), then find the answer with the same flaw. Eliminate valid arguments immediately.

### Checks
- Conclusion type: conditional or definite; ‘must’ or ‘probably.’
- Quantifiers: ‘all,’ ‘most,’ or ‘some.’
- Valid or invalid.

## Disagreement questions
_Both speakers must take opposite sides on the answer._

On disagreement questions, the correct answer is a claim one speaker accepts and the other rejects. On agreement questions, both speakers must accept it.

### Approach
- Note what each speaker concludes and what each accepts.
- ‘I agree that X, but…’ means X is shared, not disputed.
- For each choice, ask what Speaker 1 would say and what Speaker 2 would say. You need a clear yes and a clear no.

### Traps
Issues that only one speaker addresses, and points that both speakers accept.

## Evaluate questions
_The right question has answers that push the argument in opposite directions._

Evaluate questions ask what information would help you judge the argument. Turn each choice into a yes-or-no question. If one answer would strengthen the argument and the other would weaken it, the choice is relevant.

### Common winners
- Did a comparison group change too?
- Would the people affected have behaved the same way anyway?
- Is there an alternative cause?

### Traps
Questions about cost, popularity, or other places that don’t bear on whether the evidence supports the conclusion.

## Wrong-answer traps
_The wrong-answer patterns this app tracks for you._

- **Restates a premise:** restates evidence when the question asks for the conclusion.
- **Intermediate conclusion:** a supported claim that also supports the main conclusion.
- **Opposing view:** the position the author argues against.
- **Wrong role:** describes what a different part of the argument does.
- **Too strong (extreme):** more extreme than the passage supports or than the argument needs.
- **Too weak:** not strong enough to guarantee the conclusion (‘some,’ ‘most’).
- **Mistaken reversal:** flips the direction of a conditional, an ‘all’ statement, or a causal claim.
- **Mistaken negation:** negates both sides of a conditional without reversing them.
- **Out of scope:** about something the argument doesn’t depend on.
- **Opposite:** points the wrong way: strengthens instead of weakens, contradicts the passage, or describes the reverse of what the author does or believes.
- **Unsupported:** could be true, but the passage doesn’t establish it.
- **Could be true:** on CANNOT-be-true questions, a claim the statements leave open. Only a claim that contradicts them is the answer.
- **Wrong flaw:** a real flaw, but not one this argument commits.
- **Not required:** something the argument doesn’t need.
- **No impact:** on topic, but it doesn’t change the support for the conclusion.
- **Half right, half wrong:** partly accurate, with one wrong detail.
- **Different structure:** a different logical pattern from the stimulus.
- **Only one speaker:** only one speaker addresses it.
- **Both speakers agree:** both speakers accept it.
- **They disagree on this:** on agreement questions, the point the speakers actually disagree about.
- **Does the job (EXCEPT trap):** on EXCEPT questions, a choice that does what the stem describes.
