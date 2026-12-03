# FTEC5660 Homework 5: A Self-Improving Analyst

An equity research desk answers questions about company annual reports in its
own **house style**. For example, it may always answer "the change in revenue"
as a percentage, or "growth over three years" as an average per year. The
house style is **not written down anywhere**. New analysts learn it by being
corrected.

In this homework your LLM analyst learns the house style the same way. You
build a **self-improving loop** (Pattern 16, Learning and Adaptation; Tutorial
11, Part 3):

```
   instructions ──► answer last quarter's questions ──► compare with the desk
        ▲                                                       │
        │ keep the new version only if it scores better         ▼
   new instructions ◄────────── an optimizer LLM reads the mistakes
```

**We grade your loop, not your instructions.** Task 1 runs your `improve()`
on a different desk (also a research desk, with the same kinds of questions)
whose house style is different. Rules you copy by hand from this desk's
answers will not help there: only a loop that really learns will.

## The data

`public_desk/` is the Harbour Equity Research desk:

| File | Questions | What it is for |
| --- | --- | --- |
| `learn.json` | 80 | last quarter's questions **with the desk's answers**: find the mistakes here |
| `check.json` | 100 | more answered questions: test a new version here before you keep it |
| `test.json` | 100 | new questions, used only at the end to print your score |

Each question is about a **real** table and its notes from a company's annual
report (from the TAT-QA dataset, see below). One item looks like this (shortened):

```json
{
  "id": "L000",
  "report": "TABLE\n | 2019 | 2018\nPackaging | 110 | 102\n...\n\nTEXT\n[1] ...",
  "question": "What was the average Packaging over 2018 and 2019?",
  "answer": 106.0
}
```

`answer` is always a number: an amount in the units of the table, or a
percentage written as a number (12.5 means 12.5%). An answer is **correct** if
it is within 0.5% of the desk's number (or within 0.01). So **do not round**:
3.0 for 3.0221 is wrong. Watch for optimizer rules like "round to one decimal".

## Setup

You need **Python 3.10 or newer** (on a Mac, the built-in `python3` may be 3.9:
install a newer Python, e.g. from python.org, and use `python3.12 -m venv .venv`).

```bash
git clone <your fork's url>
cd FTEC5660-HW5
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "DEEPSEEK_API_KEY=your_key_here" > .env
python3 hw5.py --desk public_desk
```

The starter runs as it is, without learning anything. It prints the score of
`INITIAL_INSTRUCTIONS` on `test.json` and writes:

- `best_instructions.txt`: the instructions your loop kept,
- `history.csv`: one row per round of your loop,
- `results.csv`: every test question with your answer and the desk's answer.

A full run with a working loop takes about 5-15 minutes and about US$0.30-0.50
of DeepSeek credit.

## What you write

In `hw5.py`:

| Part | Must you change it? | What it is |
| --- | --- | --- |
| `improve(llm, llm_creative, learn, check, max_rounds)` | **yes** (`### YOUR CODE HERE`) | your self-improving loop; returns `(best_instructions, history)` |
| `INITIAL_INSTRUCTIONS` | optional | where the loop starts (do **not** write this desk's house style here) |
| `answer(llm, instructions, item)` | optional | how the analyst answers one question; e.g. ask for a formula and compute it with `calc()` |

`llm` (temperature 0) answers the questions. `llm_creative` (temperature 0.8)
is for your optimizer, which writes new instructions. Useful helpers, all
provided:

| Helper | What it does |
| --- | --- |
| `score(llm, instructions, items)` | answers every item, returns `(accuracy %, rows)`; each row has `id`, `question`, `report`, `model_answer`, `correct_answer`, `correct` |
| `mistake_text(row)` | one wrong row as text, ready for your optimizer prompt |
| `ask(llm, system, user)` | one model call, returns the reply text |
| `parse_json(text)`, `to_float(x)` | read the model's JSON reply / a number |
| `calc(formula)` | a safe calculator: `calc("(169.8 - 157.5) / 157.5 * 100")` |

Limits (set in `hw5.py`, the same when we grade): at most **5 rounds** and
**1,500 model calls** in `improve()`. After 1,500 calls the model returns empty
replies, so stop before that. One `score()` on `check.json` is 100 calls.

## Data source

The tables and their notes come from TAT-QA (Zhu et al., "TAT-QA: A Question
Answering Benchmark on a Hybrid of Tabular and Textual Content in Finance",
ACL 2021, <https://github.com/NExTplusplus/TAT-QA>), licence CC BY 4.0. The
questions and the desks' answers were written for this course.

## Homework 5 solution

### Task 2 report

#### Design of the loop

The implementation keeps the provided evaluation, call counting, file writing and grading regions unchanged. All changes are inside `improve()`, `answer()` and the two instruction/prompt constants. The loop is the required Pattern 16 reflection cycle, with six additions that improve reliability or cost without reading the test set or any extra files.

```mermaid
flowchart TD
    I[INITIAL_INSTRUCTIONS] --> C0[Score on check, 100 calls]
    C0 --> L[Score on learn, 80 calls, cache results]
    L --> E[Balanced errors + positive controls]
    E --> O[Optimizer LLM rewrites instructions, 1 call]
    O --> C[Score candidate on check, 100 calls]
    C -->|improved by >= 1 question| A[Accept candidate, invalidate learn cache]
    C -->|otherwise| R[Reject, reuse cached learn, feed failure reason back]
    A --> L2[Re-evaluate learn with accepted instructions, 80 calls]
    L2 --> S{100%, budget or time limit?}
    R --> S
    S -->|no| E
    S -->|yes| B[best_instructions.txt + history.csv + results.csv]
```

| Module | Implementation | Purpose |
| --- | --- | --- |
| PAL | `answer()` asks for `{"formula": "..."}` and evaluates it with the provided `calc()`; a numeric `answer` field or a bare number is a fallback | The model chooses the row, year, sign and convention; `calc()` does the arithmetic, removing rounding and computation errors. Still one model call per question. |
| Category-balanced sampling | `_balanced_examples()` buckets learn rows by question wording and round-robins up to 24 errors and 12 controls | Prevents the optimizer from fitting only the largest error family. |
| Positive controls | Correct learn examples are included next to the errors | Preserves rules that already work, so fixing one convention does not break another. |
| Hill climbing | A candidate is kept only if check accuracy improves by at least one question (`100/len(check)`) | Blocks regressions from an over-general rewrite. |
| Incumbent cache | On rejection the previous learn evaluation is reused; only an accepted candidate invalidates it | Saves 80 calls per rejected round. |
| Early stopping | Stop at 100% check, at the call ceiling, or after an 18-minute soft limit | Preserves budget and leaves time for the fixed final test. |

The `ANSWER_FORMAT` and `OPTIMIZER_SYSTEM` prompts deliberately say "infer conventions from the supplied examples" and forbid hard-coded values, company names and rounding, so the same code can learn a different desk's house style.

#### Call budget and runtime

Worst case with five rounds, from the provided 80 learn and 100 check questions:

| Stage | Maximum calls |
| --- | ---: |
| Initial check evaluation | 100 |
| Five learn evaluations | 400 |
| Five optimizer rewrites | 5 |
| Five candidate check evaluations | 500 |
| **Improve total** | **1,005** |
| Allowed limit | 1,500 |
| Remaining headroom | 495 |

Actual run (one round only, because the candidate reached 100% and early stopping fired):

| Stage | Calls |
| --- | ---: |
| Initial check | 100 |
| Learn evaluation | 80 |
| Optimizer rewrite | 1 |
| Candidate check | 100 |
| **Total in `improve()`** | **281** |

The run made 281 calls with 255,728 input and 71,626 output tokens and finished in 1.1 minutes. The 18-minute soft threshold was never approached. A rejected candidate would have reused the cached learn results, so a multi-round run would have cost less than the 1,005 worst case. The final test uses a separate model instance with its own limit.

#### Results

| Round | Check score | Best check | Kept | Calls | Reason |
| --- | ---: | ---: | --- | ---: | --- |
| 0 | 55.0% | 55.0% | yes | 100 | initial baseline |
| 1 | 100.0% | 100.0% | yes | 281 | improved check score |

#### Check score across optimization rounds

```mermaid
xychart-beta
    title "Check Accuracy by Optimization Round"
    x-axis ["Round 0", "Round 1"]
    y-axis "Accuracy (%)" 0 --> 100
    line [55, 100]
```

The final test score is **100/100 (100.0%)**, with no incorrect rows in `results.csv`. The learned instructions infer six conventions from the labelled learn examples: signed percent change for "change", CAGR for multi-year "growth", an absolute difference in original units for "by how much", an arithmetic mean for "average", a plain quotient for "ratio", and a percentage-point difference for "share" changes. These are conclusions drawn from the examples, not rules copied from the desk's test answers.

The runner generated `best_instructions.txt`, `history.csv` and `results.csv` as expected.

#### Remaining errors and limitations

The final analyst answered all 100 public test questions correctly under the official numerical tolerance, so there is no observed incorrect test prediction to analyze. The largest error relative to the permitted tolerance occurred on T010, where the analyst returned `0.23365384615384616` against a reference value of `0.2337`. The absolute difference is about `0.00004615`, roughly 0.46% of the allowed `0.01`, which is consistent with reference rounding rather than an incorrect calculation convention. Reporting a fabricated wrong answer would be misleading, so no example error is invented here.

However, perfect public-set accuracy does not establish generalization to another desk. The remaining risks include incorrect row or year selection, ambiguous accounting signs, unfamiliar calculation conventions, and stochastic optimizer behavior. These limitations must be evaluated on the private desk rather than inferred from the public score.

#### Verification

- Python syntax check passed.
- The regions marked "Everything below is provided" were kept verbatim.
- Simulated tests confirmed that the loop accepts an improved candidate, rejects a regression, stops at a perfect score, and that formula evaluation shares the call counter correctly.
- No Harbour-specific formula is hard-coded; the test set and its answers are never read by `improve()`; no custom API client was introduced.
- The earlier report noted that a real DeepSeek end-to-end run had not yet been done. This run closes that gap: the preflight call and the full 281-call experiment both succeeded against the configured `deepseek-v4-flash` endpoint.

### Task 3 reflection

The English reflection is available as a [PDF](task3_reflection.pdf), with the [Markdown source](task3_reflection.md). It follows the Task 3 theme of best practices for human–AI collaboration and uses the same layout as the HW4 submission.

### Discussion

The earlier technical reflection on the loop's design is kept here for completeness. It is discussion material rather than the Task 3 submission.

#### Why PAL was the most useful decision

The most useful decision was PAL. Asking for an expression instead of a final number turns the model's job into selecting the correct row, year, sign and convention, while `calc()` produces an exact value. That matters for a desk whose tolerance is 0.5%: a model can understand the convention perfectly and still lose a question by rounding three dollars. Keeping a numeric fallback means a case that cannot be expressed as a formula is not automatically lost, and one call per question keeps the budget predictable.

#### Balanced evidence and positive controls

The second useful decision was to show the optimizer both errors and correct examples, balanced across question families. The initial instructions scored 55% on check, and the single rewrite reached 100%. The optimizer did not discover one clever trick; it inferred a small set of conventions covering all six wording families at once. Positive controls are the reason I trust that result: without them, a rewrite that fixes "change" could easily have overwritten a rule that "average" already used correctly. Hill climbing then made the acceptance decision on data rather than on the optimizer's confidence, so a plausible but worse rewrite would have been thrown away.

#### What one round did not test

Early stopping ended the run after one accepted round. That is a good outcome, but it also means several mechanisms were designed for rounds that never happened. The incumbent cache and the rejection feedback loop are untested on real data here; they were only exercised in the simulated tests. I would not claim the private desk will also converge in one round. It has a different house style, and the grade is on the loop, not on these six rules. The loop re-infers conventions from its own labelled learn set, but if that set is noisier or its question families are distributed differently, more rounds will be needed and the cached-rejection path becomes the important one.

#### The main weakness: resolution

The main weakness is resolution. The check set has 100 questions, so the hill-climbing margin is a single question; a one-question gain may be noise rather than a better rule. Temperature 0 makes this mostly repeatable, but the earlier HW4 experience showed that API generation is not perfectly deterministic, so a borderline candidate could be accepted or rejected by chance. I would keep the same margin but confirm a borderline improvement on a second scoring pass, or hold out a slice of learn for confirmation, if I built a second version. The 18-minute soft stop is also only a guardrail: it is checked between rounds, not during a batch, so one in-flight group of requests can still overrun it. PAL has a similar boundary: it assumes the answer is expressible as arithmetic over displayed numbers, and a desk convention that depends on narrative text would fall back to the weaker numeric path.

#### Why there is no second version

I did not write a second version. With 100% on the public test, a v2 would be optimizing for a result that cannot be measured better here, and it would risk damaging the generality that the private desk grades. The honest limitation is that this is one run on one desk: I cannot guarantee 85% or any specific score on the private set. What I can say is that the loop stays inside the 1,500-call limit, never touches the test data, keeps the provided code boundaries intact, and learns its rules only from the labelled examples the caller gives it.

