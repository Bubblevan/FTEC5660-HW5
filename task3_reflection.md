# Task 3 Reflection

### Why PAL was the most useful decision

The most useful decision was PAL. Asking for an expression instead of a final number turns the model's job into selecting the correct row, year, sign and convention, while `calc()` produces an exact value. That matters for a desk whose tolerance is 0.5%: a model can understand the convention perfectly and still lose a question by rounding three dollars. Keeping a numeric fallback means a case that cannot be expressed as a formula is not automatically lost, and one call per question keeps the budget predictable.

### Balanced evidence and positive controls

The second useful decision was to show the optimizer both errors and correct examples, balanced across question families. The initial instructions scored 55% on check, and the single rewrite reached 100%. The optimizer did not discover one clever trick; it inferred a small set of conventions covering all six wording families at once. Positive controls are the reason I trust that result: without them, a rewrite that fixes "change" could easily have overwritten a rule that "average" already used correctly. Hill climbing then made the acceptance decision on data rather than on the optimizer's confidence, so a plausible but worse rewrite would have been thrown away.

### What one round did not test

Early stopping ended the run after one accepted round. That is a good outcome, but it also means several mechanisms were designed for rounds that never happened. The incumbent cache and the rejection feedback loop are untested on real data here; they were only exercised in the simulated tests. I would not claim the private desk will also converge in one round. It has a different house style, and the grade is on the loop, not on these six rules. The loop re-infers conventions from its own labelled learn set, but if that set is noisier or its question families are distributed differently, more rounds will be needed and the cached-rejection path becomes the important one.

### The main weakness: resolution

The main weakness is resolution. The check set has 100 questions, so the hill-climbing margin is a single question; a one-question gain may be noise rather than a better rule. Temperature 0 makes this mostly repeatable, but the earlier HW4 experience showed that API generation is not perfectly deterministic, so a borderline candidate could be accepted or rejected by chance. I would keep the same margin but confirm a borderline improvement on a second scoring pass, or hold out a slice of learn for confirmation, if I built a second version. The 18-minute soft stop is also only a guardrail: it is checked between rounds, not during a batch, so one in-flight group of requests can still overrun it. PAL has a similar boundary: it assumes the answer is expressible as arithmetic over displayed numbers, and a desk convention that depends on narrative text would fall back to the weaker numeric path.

### Why there is no second version

I did not write a second version. With 100% on the public test, a v2 would be optimizing for a result that cannot be measured better here, and it would risk damaging the generality that the private desk grades. The honest limitation is that this is one run on one desk: I cannot guarantee 85% or any specific score on the private set. What I can say is that the loop stays inside the 1,500-call limit, never touches the test data, keeps the provided code boundaries intact, and learns its rules only from the labelled examples the caller gives it.
