**Serves:** maintenance — R358, first of the owner's order R358 → R359 → R363 → loop B.

# Handoff: R358 root cause measured; next = spec the stub-level split (2026-12-03)

**Topic:** why ons p7/p8 hold Year and Month in one grid column, and the split that would separate them.

Doc impact: none

Written past the 50K originating floor, so no spec was started and each action is graded.

## 5. Next action

1. **Asserted:** write the R358 spec first, in a fresh session, from §§ 2–4. No re-measuring is needed before § 4's seams.
2. **Proposed:** the rule of § 3 moves ons p7 and p8 only. If any other grid in `corpus/` or `held-out/` changes its columns, stop: it is this reading's one geometric attempt (CLAUDE.md § 8).
3. **Proposed:** after the split, a live boxhead reading of p7 and p8 is admitted by `dispose_boxhead` with the five value headers unchanged. If it is refused, ons falls towards its pre-boxhead score and the split does not ship.

## 1. Goal

Each Year and each Month cell in its own column on p7 and p8, and `test_the_seven_blocks` re-pinned without those two splits (the R358 closure).

## 2. Measured (main at 22fccfc7)

- **Both pages rendered.** p7 was unrendered until now. On both, Year and Month are two columns. The one cell across neither is `2022 weights`, a row label.
- **One cause for both pages.** The column universe comes from the modal signature's rows, and those print a Month and no Year, so one stub column is derived. `place_indexed` and `_place_for_emit` in `src/iladub/etkl/datagrid.py` then join a second run in a non-measure column with a space (`2024 Dec`). Bare years (`2021`) land in the same column as months.
- **Census over every grid of the 11 documents:** the join fires on 8 rows of p7 and 9 of p8, and on **no other grid**. All 17 joins are a year followed by a month or quarter.
- **Extents of the joined runs:**

  | page | left level | right level | all runs in the column |
  |---|---|---|---|
  | p7 | 72.7–87.1 | 105.8–117.5 | right-hand runs 105.1–117.6; `2022 weights` 55.3–95.7 |
  | p8 | 68.8–83.2 | 101.9–113.5 | right-hand runs 101.2–113.6; `2022 weights` 55.3–95.7 |

  Every run of the column overlaps exactly one level. `2022 weights` overlaps the left one. The header word `Section` (58.9–80.5) has its centre, 69.7, left of both boundaries of § 3.

## 3. Design (not yet specified)

A row printing two runs in one stub column witnesses two levels. Split the column when, across the admitted rows:
(a) every joined row has the same number of runs in it;
(b) the levels' extents, taken over the joined rows, are disjoint and ordered;
(c) every run in the column overlaps exactly one level.
Otherwise leave the column as it is. The boundary is the midpoint between the last ink left of it and the first ink right of it, the form `_boundaries_from_alignment` uses: 100.4 on p7, 98.45 on p8 from § 2. No constant.

- **Class: AXIOM**, so a SPARQL derivation over transient run evidence, following `span-covers.rq` and `spangraph.py`. A Python rule would fail § 8 review.
- **After closure.** The split runs once admission is finished, so rows, measures, aggregates and the key column do not move.
- **A level inherits the stub's role.** A column of years would otherwise type as Quantity, become a `tab:MeasureColumn`, and leave the row key (`feed._grid_stubs` is "not a MeasureColumn"). Proposed: a level whose own family is a measure family states no `tab:columnFamily`.
- **Independent oracle:** the reader panel. Camelot separates the two columns and is not an input to the rule.

## 4. Seams to measure in the spec

1. **The boxhead recording is keyed on the column count** (`boxhead.question_key`), so 6 → 7 columns misses it on both pages and needs two live readings. ons's floor is 0.84; the boxhead recordings are what carried it over that (0.7712 → 0.8453, `readings/boxhead/README.txt`). Re-recording calls a paid API with a public page: **ask the owner first.** Check the caption recordings too; they carry the count as well.
2. Refusal strings `HeterogeneousColumn/col{k}` name the unsplit universe. Decide whether they are renumbered.
3. `emit_data_grid` labels the grid `rows x columns`, and `tab-datagrid.ttl` states the universe is fixed once. Its text must allow a post-closure refinement.
4. The feed's row key becomes the stub tuple. Month-only rows stay `Feb`: a Year is not carried down. Say so under "not done".
5. New query and terms move the artifact census pins; `test_datagrid.py`'s 46 rows must not move.

## 6. Unverified

- No split was implemented, so § 3's blast radius and the boxhead answer are predictions.
- p8's `2022 weights` in the Year column is camelot's grouping as recorded by R358, not re-run here.
