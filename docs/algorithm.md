# How reviews are scheduled

Every item has a **schedule**: when it is due next and how far apart its
reviews currently are. After each review you grade how well you remembered,
and the item's strategy picks the next due time. There are three strategies.

| Strategy | In one line | Good for |
| --- | --- | --- |
| [Ebbinghaus ladder](#the-ebbinghaus-ladder-default) (default) | fixed gaps of 10 minutes, 1 day, 1 week and 1 month | a short, predictable routine |
| [FSRS-6](#fsrs-6) | models each memory and reviews it when recall falls to 90% | the fewest reviews for what you keep |
| [SM-2](#sm-2) | SuperMemo's classic ease-factor algorithm | people who know it from Anki or SuperMemo |

The rules live in [`scheduling.py`](../src/ebbinghaus_reviewer/scheduling.py)
and [`fsrs.py`](../src/ebbinghaus_reviewer/fsrs.py). They are pure functions
of the schedule, the grade and the review time, with no clock and no
database. Every rule below is pinned by a test in
[`tests/test_scheduling.py`](../tests/test_scheduling.py) and
[`tests/test_fsrs.py`](../tests/test_fsrs.py), and the browser demo replays
the same golden cases ([`tests/golden/core.json`](../tests/golden/core.json))
against its JavaScript port.

## The forgetting curve

Hermann Ebbinghaus (*Über das Gedächtnis*, 1885) measured how quickly learned
material is lost. Retention drops steeply within the first hour and day and
then levels off. Reviewing just before something is forgotten restores it and
makes the next decline slower, so the gaps between reviews can keep growing.
All three strategies turn that observation into growing review intervals.
They differ in how they decide how much to grow.

## Grades

Every review is graded with one of four answers.

| Grade | Meaning | Ladder | FSRS rating | SM-2 quality |
| --- | --- | --- | --- | --- |
| **again** | forgot it | back to the first rung | 1 | 1 (fail) |
| **hard** | recalled with serious difficulty | repeat the current rung | 2 | 3 |
| **good** | recalled after some thought | climb one rung | 3 | 4 |
| **easy** | recalled instantly | climb two rungs | 4 | 5 |

## The Ebbinghaus ladder (default)

The ladder spaces reviews **10 minutes, 1 day, 1 week and 1 month** apart.
Each rung is the gap between two consecutive reviews.

| After you | Next review in |
| --- | --- |
| study the item | 10 minutes |
| pass the first review | 1 day |
| pass the second review | 1 week |
| pass the third review | 1 month |
| pass the fourth review | never, the item is **mastered** |

Gaps are measured from the moment you actually review, not from the original
study time, so a late review never leaves the next one already overdue. A
mastered item drops out of the queue until you restart it with
`ebbinghaus restart ID`.

## FSRS-6

FSRS (Free Spaced Repetition Scheduler) is the open-source algorithm by
Jarrett Ye and the [open-spaced-repetition](https://github.com/open-spaced-repetition)
project, and the scheduler Anki has shipped since version 23.10. It describes
each memory with two numbers.

* **Stability** `S`: the number of days after which the chance of recalling
  the item has fallen to 90%.
* **Difficulty** `D`: how hard the item is for you, from 1 (easy) to 10.

### Recall over time

Recall decays along a power-law curve, which fits real review data better
than an exponential one.

```
R(t, S) = (1 + F * t / S) ^ C
C = -w20
F = 0.9 ^ (1 / C) - 1
```

`F` is chosen so that `R(S, S) = 0.9`. The next review is due when recall
falls to the desired retention `r`, which is 0.9 here.

```
I(r, S) = S / F * (r ^ (1 / C) - 1)
```

The interval is rounded to whole days, half up, and kept between 1 day and
100 years.

### Updating the memory

The weights `w0` to `w20` are the published FSRS-6 defaults, fitted to
hundreds of millions of reviews. With `G` the rating from the table above
and `R` the recall at the moment of the review:

* **First exposure.** `S0 = w[G-1]` and `D0 = w4 - e^(w5 * (G - 1)) + 1`.
  Logging a new item counts as a first exposure graded *good*, so it starts
  with a stability of about 2.3 days.
* **Difficulty.** `D' = D - w6 * (G - 3) * (10 - D) / 9`, then a small pull
  back toward `D0(easy)` with weight `w7`, kept between 1 and 10.
* **Recalled** (`G >= 2`). Stability grows by the factor
  `1 + e^w8 * (11 - D) * S^-w9 * (e^(w10 * (1 - R)) - 1)`, with the growth
  multiplied by `w15` for *hard* and `w16` for *easy*. A memory grows most
  when it is easy, still young, and reviewed after recall had already dropped.
* **Forgotten** (`G = 1`). `S' = w11 * D^-w12 * ((S + 1)^w13 - 1) * e^(w14 * (1 - R))`,
  and never more than `S / e^(w17 * w18)`.
* **Same-day review** (less than a day since the last one). Stability is
  multiplied by `e^(w17 * (G - 3 + w18)) * S^-w19`, and a pass never lowers it.

The scheduler runs without learning steps and without interval fuzz. That
matches `py-fsrs`, the reference implementation, configured with
`learning_steps=()`, `relearning_steps=()` and `enable_fuzzing=False`, and the
tests compare every update against it.

### Worked example

A new item studied on day 0, reviewed exactly when due each time:

| Review | Grade | Stability after | Difficulty after | Next interval |
| --- | --- | --- | --- | --- |
| studied | | 2.31 days | 2.12 | 2 days |
| 1 | good | 10.96 days | 2.11 | **11 days** |
| 2 | good | 46.28 days | 2.10 | **46 days** |
| 3 | easy | 264.63 days | 1.00 | **265 days** |
| 4 | hard | 603.49 days | 4.01 | **603 days** |
| 5 | again | 7.04 days | 8.02 | **7 days** |
| 6 | good | 15.19 days | 8.00 | **15 days** |

## SM-2

SM-2 is SuperMemo's classic algorithm (P. A. Woźniak, *Optimization of
learning*, 1990). Each item carries a repetition count `n`, an **ease factor**
`EF` (starting at 2.5) and the current interval `I` in days. With `q` the
SM-2 quality of the grade:

1. **Failed review** (`q < 3`, which is *again*). `n = 0` and `I = 1` day.
   `EF` is unchanged, as the original says: "start repetitions from the
   beginning without changing the E-Factor".
2. **Passed review.** `n = n + 1`, then `I = 1` day for `n = 1`, `I = 6` days
   for `n = 2`, and `I = ceil(I_previous * EF)` days afterwards. The original
   rounds a fractional interval up, and the multiplication uses the ease
   factor from *before* this review.
3. **Ease factor.** `EF' = EF + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))`,
   floored at 1.3. In practice *easy* adds 0.10, *good* keeps it and *hard*
   subtracts 0.14.

Two small choices are documented in the code.

* Logging a new SM-2 item counts as its first presentation, so the first
  review is due one day later.
* Intervals are capped at 100 years. Without a cap, a long streak of *easy*
  grades grows them exponentially until dates overflow. Property-based tests
  found exactly that. The cap is applied before rounding up, so even an
  absurd ease factor gives 100 years rather than an overflow.

SM-2's optional step 7, drilling every item graded below 4 again within the
same session, is not implemented. *Hard* counts as a pass.

### Worked example

A new item studied on day 0 (`n = 0`, `EF = 2.5`, first review due on day 1),
reviewed exactly when due each time:

| Review | Grade (q) | n | Interval | EF after |
| --- | --- | --- | --- | --- |
| 1 | easy (5) | 1 | 1 day | 2.60 |
| 2 | easy (5) | 2 | 6 days | 2.70 |
| 3 | good (4) | 3 | ceil(6 × 2.70) = ceil(16.2) = **17 days** | 2.70 |
| 4 | hard (3) | 4 | ceil(17 × 2.70) = ceil(45.9) = **46 days** | 2.56 |
| 5 | again (1) | 0 | 1 day | 2.56 (unchanged) |
| 6 | good (4) | 1 | 1 day | 2.56 |

This exact sequence is asserted by `TestSM2.test_worked_example`.

## Estimated recall

Item pages and tables show an **estimated chance of recall** right now and
draw the forgetting curve since the last review
([`retention.py`](../src/ebbinghaus_reviewer/retention.py)).

* **FSRS items** use their own memory: `R(t, S)` above, with the item's
  stability.
* **Ladder and SM-2 items** have no memory model, so they get the
  exponential curve Ebbinghaus observed, with its stability chosen so that
  recall has fallen to 90% exactly when the item is due. That simplifies to
  `R(t) = 0.9 ^ (t / interval)`. It shows how far along the curve an item is.
  It is an assumption about a well calibrated schedule, not a measurement,
  and it never changes when an item is due.

## The plumbob

Like the plumbob above a Sim's head in *The Sims*, every item carries a
diamond whose colour and face show how it is doing
([`plumbob.py`](../src/ebbinghaus_reviewer/plumbob.py)).

| Plumbob | State | When |
| --- | --- | --- |
| green, happy | **fresh** | not due yet, or mastered |
| yellow, neutral | **due** | due, with an estimated recall of 80% or more |
| red, worried | **fading** | due, with an estimated recall below 80% |

On the exponential curve, recall is 90% when an item becomes due and 80%
after about 2.1 intervals. A ladder item therefore turns red about one
interval after it became due: about 11 minutes late on the first rung, 8 days
late on the one-week rung. The power-law curve of FSRS falls more slowly, so
an FSRS item reaches 80% after about 3.3 times its stability. The Today page
and `ebbinghaus stats` show the plumbob of the whole collection, which is the
worst state among the items due. Like the recall estimate, the plumbob never
changes scheduling.

## References

* H. Ebbinghaus, *Über das Gedächtnis: Untersuchungen zur experimentellen
  Psychologie*, 1885. English translation: *Memory: A Contribution to
  Experimental Psychology*, 1913.
* J. Ye, J. Su and Y. Cao, *A Stochastic Shortest Path Algorithm for
  Optimizing Spaced Repetition Scheduling*, KDD 2022, and the
  [FSRS algorithm description](https://github.com/open-spaced-repetition/fsrs4anki/wiki/The-Algorithm).
* P. A. Woźniak, *Optimization of learning*, master's thesis, University of
  Technology in Poznań, 1990. The SM-2 description is at
  <https://www.supermemo.com/en/archives1990-2015/english/ol/sm2>.
