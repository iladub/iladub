**Serves:** maintenance — the coverage census of the redundancy-oracle spec (§ 3 G3), published as a negative result.

# The redundancy census: no role-binding channel on any corpus document (2026-11-28)

**Doc impact:** none — evidence only.

Spec: `docs/superpowers/specs/2026-11-28-redundancy-oracle-design.md`. Instrument:
`scripts/redundancy_census.py`. Author: François Rosselet. Licence: CC-BY-4.0 (text), Apache-2.0
(script).

## The result

**0 of 8,772 role-bearing facts are reached by a channel that binds a role to a value.** C1 (a
labelled printed total) and C2a (prose grounded to the cell's concept IRI) are carried by today's
compile on none of the 11 baseline documents. So no fact is defended against M1, a consistent column
swap: C0 and C1u are blind to it by construction (spec § 2), and C3 is one-sided everywhere (below).

The other channels reach 6,180 of 8,772 facts (70.5%), all of them from channels that cannot see M1.

## The census

One serial compile per document, in its own process, through `compile_document`. Every graph's
canonical hash matched `graph_sha256` in `tests/corpus-baseline/<stem>.json`. The script refuses
otherwise, so these counts are of exactly the graphs the committed baseline records.

| document | entry cells | facts | C0 | C1u | C3 (one side) | any | printed totals |
|---|---:|---:|---:|---:|---:|---:|---:|
| apple-fy2026q3-statements | 267 | 267 | 0 | 0 | 87 | 87 | 0 |
| arxiv-1706.03762v7 | 126 | 126 | 0 | 0 | 0 | 0 | 0 |
| bfs-population-bilan-2023 | 784 | 784 | 0 | 0 | 784 | 784 | 0 |
| caltrain-weekend-timetable | 1648 | 1648 | 0 | 0 | 1648 | 1648 | 0 |
| cbh-stem-2026-08-03 | 786 | 786 | 0 | 45 | 0 | 45 | 5 |
| fed-h41-2025-01-02 | 914 | 914 | 0 | 0 | 444 | 444 | 0 |
| graincorp-capacity-2026-08-04 | 406 | 406 | 0 | 0 | 0 | 0 | 0 |
| graincorp-stem-2026-07-31 | 2152 | 2152 | 2150 | 0 | 0 | 2150 | 0 |
| ons-index-of-services-2026-02 | 554 | 554 | 0 | 0 | 552 | 552 | 0 |
| who-covid-sitrep-41 | 470 | 470 | 0 | 0 | 470 | 470 | 0 |
| who-wfa-boys-zscore-0-5 | 665 | 665 | 0 | 0 | 0 | 0 | 0 |
| **total** | **8772** | **8772** | **2150** | **45** | **3985** | **6180** | **5** |

- **fact**: a `tab:EntryCell` with `tab:atColumn`, `tab:atRow` and `tab:cellText`. Every entry cell in
  the corpus qualifies (the two columns are equal), so the pattern excludes nothing.
- **C0**: the cell is a `tab:AggregationCell`, an operand of a non-printed-total `tab:aggregates`, in
  a `tab:AggregationRow` / `DetectedAggregationRow` / `SectionTotal` row, in an operand row, or in a
  `tab:AggregationColumn`. All of graincorp-stem's comes from its 62 `DetectedAggregationRow`s
  (124 cells in those rows, 2,026 in their operand rows). Data-grid aggregate rows are typed the same
  way (`datagrid.py`, `emit_data_grid`); `tab:AggregateWitness` (fed, bfs, caltrain, ons, apple,
  who-covid) is a grid-level `tab:conformsTo` claim that links to no fact, and is not counted.
- **C1u**: an operand of a `tab:PrintedTotal`. cbh-stem's 5 are 4 table-level totals (`374,904`,
  `737,289`, `660,363`, `178,708`, 45 operand cells) and 1 grand total (`1,951,264`, over the 4).
  Every predicate any PrintedTotal carries: `aggregates, cellText, hasBBox, onPage, totalOf, type,
  wasDerivedFrom`. None is a label, so C1 is absent from the graph itself, not only from `totals.py`.
- **C3 (one side)**: the cell's column carries `tab:columnFamily`. The channel compares that with a
  kind printed in the header, and that side is nearly absent: 2 `tab:UnitMarker` nodes in the whole
  corpus, both in apple, both attached to a region (`tab:markerRegion`), not to a column. So no fact
  has both sides. The column is an upper bound on C3, not a measure of it.
- **C2a** is not a query: `ground.ground_concept` is called in `src/iladub/etkl` only from
  `federate.py:50`, and nothing in `src/iladub` calls `federate`. **C2b** (same label and value in
  another table) is not linked by the compile and is not counted (spec § 4; owner rejected (b)).

## Falsification

Each channel pattern was broken and the count it pins was shown to move:

```
graincorp C0 full: 2150
graincorp C0 w/o aggregation-row branches: 0
graincorp C0 w/o operand-row branch only: 124
cbh C1u: 45 | C0 with PrintedTotal filter removed: 45
bfs C3: 784 | C3 on a non-predicate: 0
```

The C1u count also reconciles with the graph: cbh carries 49 `tab:aggregates` triples, 45 to entry
cells plus the grand total's 4 to printed totals.

## What it means

- **M1 is undefended on every corpus document, today.** This is the result the spec asked for, and
  it is negative. An oracle built from the document's own redundancy cannot dispose of a column swap
  until the compile carries a role-binding channel (spec § 10, "What reopens G1/G2").
- **70.5% of facts are reached by something**, but the something is arithmetic (C0, C1u) or one-sided
  kind (C3). They could at most dispose of M2–M4, and that is unmeasured: the harness is not built.
- Three documents (arxiv, graincorp-capacity, who-wfa) have no channel at all.
- graincorp-stem, the spec's worked case, is reached almost entirely (2,150 of 2,152) and defended
  against nothing in M1. That is § 2's invariant measured on the case it was written for.

## Unverified

- That every reached fact is reached *correctly*: this counts presence, not agreement. No channel
  has been evaluated.
- The baseline readings as the census denominator: a fact the compile got wrong is still counted.
- C3's two-sided count is argued from 2 region-attached unit markers, not from a query joining a
  header kind to a column family; no such link exists to join on.
- The census covers the 11 baseline documents only.

## Reproduce

```
for p in corpus/*/*.pdf held-out/*.pdf; do
  PYTHONPATH=src .venv/bin/python scripts/redundancy_census.py compile "$p" <out_dir>; done
PYTHONPATH=src .venv/bin/python scripts/redundancy_census.py count <out_dir>
```

One compile per process, serially, never beside pytest (about 25 minutes for the 11).
