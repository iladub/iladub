**Serves:** maintenance — the redundancy-oracle brainstorm, paused for owner answers before the spec revision.

# Handoff: the redundancy oracle, spec revision (2026-11-28)

Written at 50,975 working tokens, just over the 50K originating floor. Parts 1–4 are pointers. Part 5
is graded below.

## 5. Next action — PROPOSED (written first)

In a fresh session, **first** check whether any corpus `tab:PrintedTotal` has caption text that names
a role (graincorp-stem, apple, fed first). That takes minutes, and it can refute the design.
- If such captions exist, revise the spec to: "carry printed-total labels, disposed by exact
  column-sum arithmetic, then the harness".
- If none exists, (c) has nothing to bind. Fall back to (a): publish the census as a negative result.
  Do not fall back to (b).

Grade: proposition, untested.

Owner answers (2026-11-28, in conversation; recorded only here until the spec is revised):
- **Q1 → (c), gated by the caption check above.** The channels the spec relied on are not carried by
  today's compile. So the compile first gets to carry printed-total labels: a small closed NEURAL
  question ("which column does this total name?"), disposed by exact arithmetic (the total equals that
  column's sum). It extends R261, and it changes `src/`, so it carries a corpus-baseline regenerate.
  Rejected: (a) stopping at the census now; (b) a harness on in-grid totals and cross-table labels
  only, which measures the gap without closing it.
- **Q2 → drop the synthetic contracts from this project.** Their truth is form field → value, so none
  of the planted error types M1–M4 applies. A swapped-form-field error class is possible later.

## 1. Goal
An oracle that can dispose of a well-formed but wrong reading (for example, a column swap), measured
by an error-planting harness, before any NEURAL/JEPA proposer exists.

## 2. Primaries
- `docs/superpowers/specs/2026-11-28-redundancy-oracle-design.md` (this branch). The draft spec.
  §§ 4, 9 and 10 are superseded by the builder check below.
- `internal/briefs/2026-11-28-jepa-good-views-brainstorm-brief.md` and
  `internal/briefs/2026-11-28-jepa-desktop-discussion.md`: the origin.
- arXiv:2610.39302 (the paper). Rebuttal: arXiv:2611.16182 (only its abstract was read).
- Code checked by the builder reviewer and spot-checked by me:
  - `src/iladub/etkl/totals.py`: a PrintedTotal carries cellText and aggregates only, with no label.
  - `src/iladub/etkl/datagrid.py:737`: columnFamily is emitted only in the fallback path.
  - `src/iladub/etkl/oracle.py`: the round-trip proves a reading is lossless, not that its roles are
    right.

## 3. Decided, and where it is recorded
- The oracle is the first project, before any model (owner, in conversation). Recorded only here and
  in the spec, § 1.
- Approach 1 (redundancy) plus the error-planting harness (owner, in conversation). Recorded in spec
  § 7.
- My calls, which the owner may object to; recorded only here:
  - A fact is matched on (row key, column label, value).
  - Continuation chains are not independent channels.
  - A mutant is rewritten consistently across every layer, decision holons included.
  - False refusals are scored only on truth-confirmed tables (apple, fed).

## 4. Unverified or assumed
- The builder reviewer's finding that prose is not grounded in the etkl compile. I checked only that
  no SKOS appears in `src/iladub/etkl` outside `federate.py`.
- Whether any printed-total caption in the corpus names a role (see the refutation check in part 5).
- Every claim in the paper beyond what the fetch agent read verbatim. The appendix was read only
  through a summary.
- Scheduling against the owner's order (loop B → scan triage → router A2).

## 6. Part 5, run (2026-11-28, the next session): REFUTED → (a)

The caption check ran and refuted (c). No corpus `tab:PrintedTotal` carries caption text, so a
"which column does this total name?" question has nothing to bind.

- Asserted `tab:PrintedTotal` per committed baseline (`grep -c 'tab#PrintedTotal'
  tests/corpus-baseline/*.json`): cbh-stem **4**, the other ten **0** (graincorp-stem, apple and fed
  included).
- The four cbh lines (pdfplumber, `corpus/ag-trade/cbh-stem-2026-08-03.pdf` p0) are bare numbers, no
  words: `374,904` (L20, Geraldton), `737,289` (L42, Kwinana), `660,363` (L63, Albany), `178,708`
  (L74, Esperance).
- Every line containing "total" in the 7 corpus PDFs plus fed and who-covid is an in-grid row label
  ("Mackay Total …", "Total net sales …"), a column header ("… OTHER TOTAL"), or prose/footnote. The
  near-miss, fed p10 "Total U.S. Treasury … 6,526,716", is a row of a one-column memo table.
- Limit: a lexical scan for "total" plus a direct read of cbh, not a recompile. A printed-total
  candidate the compiler rejected and that is captioned without the word "total" would not show.
  `readings/printed_total/` stores only answers (4 files, `{"answer": "yes"}`), not line text.

Also measured, closing two part-4 items:
- C2 prose: `ground.ground_concept` is called in `src/iladub/etkl` only by `federate.py:50`, and
  nothing in `src/iladub` calls `federate` (`grep -rn federate src/iladub`, no hit outside the
  module). Prose is not grounded in the etkl compile.
- C3: `tab:columnFamily` has one emitter, `datagrid.py:737` in `emit_data_grid`, whose only caller is
  the data-grid fallback at `compile.py:1921`. graincorp-stem, the worked case, has 0 datagrid
  regions in its baseline.

Per the owner's Q1 answer, the fallback is (a). The spec is revised accordingly on this branch.
