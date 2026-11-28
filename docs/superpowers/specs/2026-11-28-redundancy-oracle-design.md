# The redundancy oracle and the error-planting harness — design (2026-11-28)

**Serves:** maintenance — the oracle a NEURAL reading proposer would answer to; no proposer is built.

**Doc impact:** none — evidence only; nothing on iladub.dev describes this until a release adopts it.

Author: François Rosselet. Licence: spec CC-BY-4.0; any code it leads to Apache-2.0.

## 1. Intent

The owner's aim (brainstorm 2026-11-28, from `internal/briefs/2026-11-28-jepa-good-views-brainstorm-brief.md`):
a model that has learned what a document *means*, such as a good-view JEPA (arXiv:2610.39302), could
propose readings far richer than hand-written heuristics, **so the effort moves to validation**.
CLAUDE.md § 8 already says so: *"no oracle, no worker"*. The brainstorm then found that iladub has
no oracle able to dispose of a reading that is **well-formed but wrong**. That oracle is therefore the
first project. The model comes later, if at all.

**The gap, measured.** `src/iladub/etkl/oracle.py` (`round_trip`) certifies a recipe when replaying
it regenerates the grid's cell values exactly. That proves the reading is lossless. It does not prove
the cells were given the right roles. Worked case: a reading of a GrainCorp stem table swaps the
tonnage and berth-date columns. Every value still regenerates, every node is typed, and the SHACL
membrane passes it.

## 2. The principle: the document checks itself

Real documents say many things twice: a caption total, a sentence in the text restating a figure, the
same figure in a second table, a unit in a header. A reading is **corroborated** when an independent
channel agrees with it, **contradicted** when an independent channel disagrees, and **undisposed**
when no channel reaches the fact. Undisposed is never reported as a pass, and wrongness is never
inferred from a missing channel (§ 8 open world, § 7).

**Load-bearing invariant: only a channel that binds a *role* to a value can catch a role error.**
Arithmetic inside the grid (an `tab:AggregationRow`/`tab:AggregationColumn`) is invariant under a
consistent permutation of columns: the totals move with the columns and still add up. Such a channel
can catch a row shift or a cell attached to the wrong header. It cannot catch a column swap. Every
channel in § 4 is therefore labelled with the error classes it can detect, and the harness (§ 5)
measures that labelling instead of trusting it.

## 3. Goals, non-goals, anti-goals

**Goals**
- G1. An oracle that gives every role-bearing fact of a compiled reading one verdict:
  `corroborated | contradicted | undisposed`, with the channel and page region that produced it.
- G2. An error-planting harness that takes readings believed correct, plants well-formed errors in
  them, and measures per error class: **caught** (contradicted), **missed** (corroborated or passed),
  **abstained** (undisposed). It also measures **false refusals** on the unmutated readings.
- G3. A coverage census: the fraction of role-bearing facts that any channel reaches, per document.
  This is the number that says whether real documents check themselves enough.

**Non-goals**: no JEPA, no model training, no new view renderer, and no change to what `compile`
emits (the oracle reads a compiled graph and adds verdicts beside it). Domain axioms (approach 2) and
cross-reader agreement (approach 3) are not built; they are later layers. Nothing here enters CI's
corpus path: the corpus is third-party and stays local, like `scripts/corpus_baseline.py`.

**Anti-goals**: these would make it a failure even if it works.
- An oracle that marks a planted error as corroborated (a silent pass). A miss must stay visible.
- Channels tuned per document until the 11-document numbers look good (overfitting; the memory
  `no-overfitting-general-fixes`). A channel that fires on one document's quirk is a defect.
- A tolerance or threshold inside a channel. Equality is exact (Decimal / string); a tuned constant
  is a § 8 review failure.
- An oracle whose check is itself a reading judgement. Corroboration must come from channels iladub
  already asserts under its own epistemics, never from a heuristic written for the oracle.

## 4. Channels — what each can catch

Each channel is an **AXIOM derivation** (SPARQL `CONSTRUCT`, open world): it adds an
`agrees`/`disagrees` link only when the second channel is **present**. Value comparison is
PROCEDURAL exact arithmetic or string equality, justified in code as in `oracle.py`.

| id | channel | source of the second statement | catches (hypothesis, to be measured) |
|----|---------|--------------------------------|---------------------------------------|
| C1 | printed total outside the grid | `tab:PrintedTotal` + `tab:aggregates` (R261), when it carries a label | column swap, header misattribution |
| C2 | restatement | the same (role label, value) pair asserted elsewhere: another table, or prose grounded to the same concept IRI (principle 5) | column swap, row shift, misattribution |
| C3 | header-declared kind | a unit or kind printed in the header vs the column's `tab:columnFamily` | swaps between columns of different kinds only |
| C0 | in-grid arithmetic | `tab:AggregationRow`/`Column` | row shift, misattribution; **not** a consistent column swap (§ 2) |

What counts as "a label" in C1/C2 is **what the compile already asserts**. If the label binding is
not in the graph, the channel is absent. The oracle must not build it.

## 5. The error-planting harness

**Populations**
- P1: the 11 corpus documents (`tests/corpus-baseline/` names them), compiled locally. The readings
  are taken as correct *where the baseline records them as asserted*. Any other part is excluded,
  not assumed.
- P2: the synthetic contract set (`scripts/synthetic_contracts/`, 39 truth records), where truth is
  known exactly.

**Error classes**: each produces a graph that still passes the existing membrane. That is the
point; an error the membrane already refuses is not what this oracle is for.
- M1 column swap: two leaf columns of the same grid exchange header bindings.
- M2 row shift: row-header bindings shift by one within a grid.
- M3 header misattribution: a spanning header covers a different contiguous set of columns.
- M4 unit swap: a header's unit binding moves to another column.

The harness checks that each mutant passes the existing membrane. A mutant that does not pass is
reported and dropped, not counted as caught.

**Output**: a table per population × error class × channel of caught / missed / abstained, plus
false refusals on unmutated readings and the G3 coverage census. It is written as an Evidence file
under `docs/superpowers/`.

**§ 8 classification**: the harness MAKES graphs, the same class as `scripts/synthetic_contracts/`
(justified PROCEDURAL, generation only, never called from a reader). The channels are AXIOM. The
comparisons are PROCEDURAL exact arithmetic. There is no NEURAL step in this project.

## 6. How it could fail, and what each outcome means

- **Coverage is low** (most role-bearing facts are undisposed): real documents do not check
  themselves enough for this oracle alone. That is a result, and it is published as one. Approaches 2
  and 3 come back to the table, and the owner decides what counts as "low" after seeing the census.
  No threshold is set in advance.
- **M1 caught only by C1/C2, and those are rare**: the swap case is undefended. That is the most
  likely outcome for the GrainCorp-type stem tables, and it is a proposition (§ 9).
- **Any false refusal on unmutated readings**: either the channel is wrong or the baseline reading is
  wrong. Each one is opened by hand and recorded; none is silenced.

## 7. Approaches considered

1. **Redundancy (chosen)**: the document's own repetitions dispose of the reading. No domain
   authoring is needed. Coverage depends on each document and is unmeasured, which is why G3 exists.
2. **Domain axioms from the knowledge module**: catches swaps between columns of different kinds,
   misses same-kind swaps, needs rules written per domain, and risks tuned ranges. Deferred.
3. **Agreement across independent readers**: cheap, but readers can share a mistake. A filter, not a
   disposer. Deferred.

The owner picked 1 plus the harness (2026-11-28, in conversation; recorded only here).

## 8. Left to the builder

- Where the verdict vocabulary lives (`tab:` vs `etkl:`), subject to § Source ownership.
- Whether mutants are built as graph rewrites (SPARQL `DELETE/INSERT`) or in Python. The harness is
  generation, so either is allowed; SPARQL is preferred.
- The serialization of the results table.

## 9. Unverified or assumed: measure before building on it

- **Whether the compiled graph binds a role label to a `tab:PrintedTotal`** (C1) and **whether prose
  is grounded to the same concept IRIs as table cells** (C2). If neither holds today, C1/C2 are
  absent and the oracle reduces to C0 + C3, which cannot catch M1. This is the first measurement.
- That the baseline's asserted readings are correct enough to serve as P1's "known good".
- That the synthetic contract fills repeat any value across blanks (a C2 channel in P2).
- That M1–M4 mutants pass the existing membrane.
- Overlap with the HDC router's falsifier (PR #388, draft). Both dispose of proposals. Check before
  building a second disposer.
- Scheduling against the owner's order (loop B → scan triage → router A2) is the owner's call.

## 10. Next action — PROPOSED

Run the C1/C2 presence check from § 9 on one compiled corpus document (GrainCorp stem first, the
worked case). It refutes the design in minutes if no label binding exists. If it holds, write the
plan.
