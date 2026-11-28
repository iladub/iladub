# The redundancy oracle and the error-planting harness — design (2026-11-28)

**Serves:** maintenance — the oracle a NEURAL reading proposer would answer to; no proposer is built.

**Status:** revised 2026-11-28, after the § 9 presence check refuted the oracle as first drafted. The
project is now the **coverage census, published as a negative result** (the owner's Q1 fallback (a)).
§ 10 records what changed and why.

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
channel in § 4 is therefore labelled with the error classes it can detect.

## 3. Goals, non-goals, anti-goals

**Goal (revised)**
- G3. **A coverage census**, published as an Evidence file under `docs/superpowers/`: for each of the
  11 baseline documents, which § 4 channels today's compile carries, and the fraction of role-bearing
  facts each one reaches. A role-bearing fact is matched on (row key, column label, value). This
  number says whether real documents, *as iladub compiles them today*, check themselves enough. The
  channel-level half is already measured (§ 4) and is negative for M1.

**Deferred, not rejected** (they return when a role-binding channel exists; § 10):
- G1. An oracle giving every role-bearing fact one verdict, `corroborated | contradicted | undisposed`.
- G2. The error-planting harness of § 5.

**Non-goals**: no JEPA, no model training, no new view renderer, and **no change to what `compile`
emits** — the census reads compiled graphs only, so it carries no corpus-baseline regenerate. No
synthetic contracts (owner's Q2: their truth is form field → value, so none of M1–M4 applies). Domain
axioms (approach 2) and cross-reader agreement (approach 3) are not built. Nothing enters CI's corpus
path: the corpus is third-party and stays local, like `scripts/corpus_baseline.py`.

**Anti-goals**: these would make it a failure even if it works.
- A census that reports an absent channel as coverage, or a C0 hit as coverage of M1 (§ 2).
- Counting tuned per document until the 11-document numbers look good (the memory
  `no-overfitting-general-fixes`).
- A tolerance or threshold anywhere. Equality is exact (Decimal / string).
- A census whose count is itself a reading judgement. It counts only what the compile asserts.

## 4. Channels — what each can catch, and whether today's compile carries it

Each channel would be an **AXIOM derivation** (SPARQL `CONSTRUCT`, open world): an
`agrees`/`disagrees` link only when the second channel is **present**. What counts as a label is
**what the compile already asserts**; if the binding is not in the graph, the channel is absent, and
the oracle must not build it.

| id | channel | catches (hypothesis) | carried today? (measured 2026-11-28) |
|----|---------|----------------------|--------------------------------------|
| C1 | printed total outside the grid, with a label | column swap, header misattribution | **No.** 5 `tab:PrintedTotal` in the whole corpus, all in cbh-stem: 4 table-level (`374,904`, `737,289`, `660,363`, `178,708`; p0 L20/42/63/74) and 1 grand total (`1,951,264`), all bare numbers. No PrintedTotal carries a label predicate (census). Other 10 documents: 0. |
| C2a | restatement in prose, grounded to the same concept IRI | column swap, row shift, misattribution | **No.** `ground.ground_concept` is called in `src/iladub/etkl` only from `federate.py:50`, and nothing in `src/iladub` calls `federate`. |
| C2b | restatement in another table, same (label, value) | as C2a | Not linked by the compile; would be a string match over asserted header text. Its use as the oracle's only role channel was option (b), rejected by the owner. |
| C3 | header-declared kind vs `tab:columnFamily` | swaps between columns of different kinds only | **Partial.** One emitter, `datagrid.py:737` (`emit_data_grid`), whose only caller is the data-grid fallback at `compile.py:1921`. Datagrid regions per baseline: fed 5, caltrain 4, bfs 3, ons 2, who-covid 2, apple 1, the other five 0 — graincorp-stem, the worked case, among them. An upper bound: a column carries a family only when `col.family` is set. |
| C0 | in-grid arithmetic | row shift, misattribution; **not** a consistent column swap (§ 2) | Yes, where aggregation rows/columns are asserted. Per-document counts are the census's remaining measurement. |

**The negative result, at channel level:** no channel that binds a role to a value (C1, C2a) is
carried by today's compile on any corpus document. M1, the worked case, is undefended by
construction: C0 is blind to it (§ 2), and C3 is absent from graincorp-stem.

## 5. The error-planting harness — NOT BUILT in this project

Kept as the design that returns with G1/G2 (§ 10). Each error class produces a graph that still
passes the existing membrane; a mutant that does not pass is reported and dropped, not counted as
caught. A mutant is rewritten consistently across every layer, decision holons included.

- M1 column swap: two leaf columns of the same grid exchange header bindings.
- M2 row shift: row-header bindings shift by one within a grid.
- M3 header misattribution: a spanning header covers a different contiguous set of columns.
- M4 unit swap: a header's unit binding moves to another column.

Population when built: the 11 corpus documents, taken as correct only where the baseline records them
as asserted. False refusals are scored only on truth-confirmed tables (apple, fed).

## 6. What the census outcome means

- **The channel-level outcome has already happened:** role-binding coverage is zero, so this oracle
  alone cannot dispose of M1 on today's compile. That is the published result, not a failure to hide.
- The per-document C0/C3 fractions say how much of M2–M4 *could* be disposed today. The owner decides
  what counts as "low" after seeing them; no threshold is set in advance.
- The census does not reopen (b). A harness over C0 and C2b would measure the gap without closing it.

## 7. Approaches considered

1. **Redundancy (chosen)**: the document's own repetitions dispose of the reading. No domain
   authoring is needed. Coverage depends on each document and is unmeasured, which is why G3 exists.
2. **Domain axioms from the knowledge module**: catches swaps between columns of different kinds,
   misses same-kind swaps, needs rules written per domain, and risks tuned ranges. Deferred.
3. **Agreement across independent readers**: cheap, but readers can share a mistake. A filter, not a
   disposer. Deferred.

The owner picked 1 plus the harness (2026-11-28, in conversation; recorded only here). The § 9 check
then reduced it to the census (§ 10).

## 8. § 8 classification

The census is AXIOM counting (SPARQL `SELECT` over compiled graphs) plus PROCEDURAL raw extraction
(compiling the documents, which already exists). There is no NEURAL step and no new decision code.

## 9. Unverified or assumed

- **Closed by measurement (2026-11-28):** whether the compiled graph binds a label to a
  `tab:PrintedTotal` (no), and whether prose is grounded in the etkl compile (no). See § 4.
- The C1 scan was lexical ("total") plus a direct read of cbh, not a recompile. A rejected
  printed-total candidate captioned without the word "total" would not show.
  `readings/printed_total/` stores answers only, not line text.
- The C3 upper bound counts datagrid regions, not columns with `tab:columnFamily` set.
- That the baseline's asserted readings are correct enough to define the census denominator.
- Overlap with the HDC router's falsifier (PR #388, draft). Both dispose of proposals.
- Scheduling against the owner's order (loop B → scan triage → router A2) is the owner's call.

## 10. Revision record, and the next action

**What changed (2026-11-28).** The draft's § 10 asked for the C1/C2 presence check before any plan.
It ran and refuted the oracle as drafted (§ 4). The owner had answered in advance (handoff
`docs/superpowers/2026-11-28-redundancy-oracle-handoff.md`, Q1): if printed-total captions name a
role, (c) — carry printed-total labels in the compile, a closed NEURAL question disposed by exact
column-sum arithmetic; if none does, (a) — publish the census as a negative result; never (b). None
does, so this spec is (a). Synthetic contracts are dropped (Q2).

**What reopens G1/G2.** A compile that carries a role-binding channel: a labelled printed total, or
prose grounded to the cell concept IRIs. Either is its own loop with its own spec, and it changes
`src/`, so it carries a corpus-baseline regenerate.

**Next action — ASSERTED (mechanical).** Write the census Evidence file: the § 4 table as measured,
plus per-document counts of role-bearing facts and of those reached by C0 and by C3. The counts come
from one serial local compile of the 11 documents (the memory `corpus-runs-are-serial`), read by a
SPARQL `SELECT` script in `scripts/`. The numbers are not predicted, but no number they could take
reopens M1, so the census cannot refute this plan.

**Done (2026-11-28):** `docs/superpowers/2026-11-28-redundancy-census.md`. 0 of 8,772 facts are reached
by a role-binding channel; 6,180 are reached by C0, C1u or one-sided C3.
