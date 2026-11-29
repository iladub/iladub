**Serves:** maintenance — handoff 2026-11-28 (JEPA priority) § 5a, run: is publisher truth a role-binding oracle?

# Publisher truth disposes a planted role error only where the paths already agree (2026-11-29)

**Doc impact:** none — evidence only.

Handoff: `docs/superpowers/2026-11-28-jepa-priority-handoff.md` § 5a. Instrument:
`docs/superpowers/evidence/2026-11-29-truth-as-role-oracle/plant_swap.py`. Author: François
Rosselet. Licence: CC-BY-4.0 (text), Apache-2.0 (script).

## The result

5a's literal prediction, *"MISATTACHED moves off 0 on a planted column swap"*, is **refuted on
apple**, but the question behind it gets a **split answer**. Truth catches both kinds of role error
on apple, where it scores them as `WRONG_VALUE`. On fed it misses a column-role error entirely.

| document | baseline (committed, = this run) | P1 column swap | P2 row swap | P3 equal-value control |
| --- | --- | --- | --- | --- |
| apple | CORRECT 57, all else 0 | CORRECT −2, WRONG_VALUE +2 | CORRECT −2, WRONG_VALUE +2 | no equal-value pair on the truth pages |
| fed | CORRECT 0, MISATTACHED 71, LOST 45, … | **{} (invisible)** | MISATTACHED −2, LOST +2, SPURIOUS +2 | {} (invisible, as it must be) |

## Why: read from the ladder, then confirmed by the run

`iladub.truth._score_row` (`src/iladub/truth.py`) matches a truth cell on **row label + column path**
first. Same path with a different value gives `WRONG_VALUE`. `MISATTACHED` fires only when **no**
compiled cell has the truth's path but one in the row has its value. That makes `MISATTACHED` a
symptom of a wrong *header text*, not of a wrong *binding*. A binding swap keeps every path present,
so it lands on `WRONG_VALUE`.

On fed, no compiled path matches a truth path (CORRECT 0). Every cell falls through to the
value-only step within its row. A column swap keeps the row's set of values, so the scorer cannot
see it. A row swap changes that set, so it shows.

## What this licenses for the JEPA brainstorm (proposition, not ruled)

- **On a document whose column paths already score CORRECT, truth is an oracle for M1 today**: a
  role proposal can only move values between paths, and any `WRONG_VALUE` it causes is a role error
  (a NEURAL worker never returns a value, so OCR cannot be the cause).
- **The oracle's reach is "documents with truth AND path agreement"**: apple, yes. Fed, no, not for
  column roles, until its header paths are fixed. Loop B's new truth pages are unmeasured here.
- **Blind spot, by construction:** a swap of two equal values. Apple has none on its truth pages;
  fed has some (`'0' <-> '0'`).

## Method

The script compiles the document once (apple 110–124 s, fed 239 s). On the compiled graph it
swaps `tab:atColumn` (P1) or `tab:atRow` (P2) between two `tab:EntryCell`s whose texts are truth
values, which is the layer `feed._read_table` / `_read_entry` read. It rescores with the production
`score_table` and `refused_texts`, then swaps back and asserts the score is restored to baseline
(the assert passed on every trial). Pairs are the first found, not chosen. One pair per plant per
document, so this is an existence result, not a rate.
