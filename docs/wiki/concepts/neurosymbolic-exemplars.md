---
title: Neurosymbolic exemplars — the loop-by-loop catalog
type: concept
sources:
  - tests/etkl/test_transform_gate.py
  - vocab/queries/classify-kind.rq
  - vocab/queries/header-body-split.rq
  - vocab/queries/stub-data-split.rq
  - vocab/queries/looks-transposed.rq
  - vocab/queries/transpose-coherent.rq
  - vocab/queries/grid-region.rq
  - vocab/queries/line-enclosed.rq
  - vocab/queries/section-repeat.rq
  - src/iladub/etkl/gridregion.py
  - src/iladub/etkl/geometry.py
  - src/iladub/etkl/sectiongraph.py
  - src/iladub/etkl/document.py
  - src/iladub/splitkey.py
  - tests/test_cbh_e2e.py
  - vocab/queries/matrix-body-start.rq
  - src/iladub/etkl/matrix.py
  - vocab/queries/band-run.rq
  - vocab/queries/grid-donation.rq
  - src/iladub/etkl/donation.py
  - src/iladub/etkl/compile.py
  - src/iladub/etkl/holon.py
  - src/iladub/etkl/bands.py
  - vocab/ontology/etkl.ttl
  - vocab/shapes/etkl-shapes.ttl
  - tests/etkl/test_ignored_band_carrier.py
  - vocab/queries/span-covers.rq
  - vocab/queries/span-donation.rq
  - src/iladub/etkl/spangraph.py
  - src/iladub/feed.py
  - src/iladub/ground.py
  - tests/etkl/test_span_covers_query.py
  - tests/etkl/test_span_donation_reading.py
  - tests/test_feed_key_split.py
  - vocab/queries/caption-groups.rq
  - vocab/queries/leaf-headers.rq
  - vocab/queries/implicit-entity-flag.rq
  - src/iladub/etkl/captiongroup.py
  - src/iladub/unlocode.py
  - src/iladub/implicitkey_reader.py
  - baml_src/split_key_name.baml
  - tests/test_feed_implicit.py
related: ["[[dimension-split]]"]
confidence: high
updated: 2026-11-30
promoted_to: docs/neurosymbolic-first.md
---

# Neurosymbolic gate — exemplars already shipped

The AXIOM/NEURAL/PROCEDURAL gate itself is defined in `CLAUDE.md` § Core design
principles, principle 8. This file is the growing catalog of shipped exemplars —
what compliant code looks like, loop by loop.

Exemplars already shipped: the **declarative transform substrate** —
the reshape recipe executed as fixed SPARQL `CONSTRUCT`s (`vocab/queries/*.rq`, run by
`iladub.etkl.interpret.run`) reading their params from the RDF recipe, with the flat base a
derived `hproj:Projection` and a forward-`CONSTRUCT` round-trip oracle; the *flagship AXIOM*
case, gate-enforced by `tests/etkl/test_transform_gate.py` (neurosymbolic loop one, shipped
2026-07-15) — plus **role recovery** (`recover_dimensions`: the UNPIVOT dim-name + operand-role
rules as a two-pass SPARQL `CONSTRUCT` derivation over the `tab:` header graph — the first
*derivation axiom* under the open/closed split, loop B, shipped 2026-07-15),
`reshape.certify_with_proposals` (A2.1, NEURAL propose → oracle → promote), and
**region tiling** (`iladub.etkl.tiling.region_tiles`: the tiling backstops as a SHACL oracle
over each candidate region's RDF — the closed-world *constraint* mirror of loop B's open-world
derivation, loop C, shipped 2026-07-16), the **typed-cell evidence graph** (`iladub.etkl.celltype`
+ `vocab/queries/{header-body-split,stub-data-split,looks-transposed,transpose-coherent}.rq`:
header/body split, stub/data split, and transpose orientation as SPARQL derivations over a
transient pre-holon typed-cell graph — the first evidence graph in the pipeline, loop B2a, shipped
2026-07-17; extended in B2b (2026-07-18) with an open `tab:cellDatatype` lattice — Date/Currency
body-signals + "homogeneous non-Text" queries — for date/currency recall), the **declarative kind
classification** (`iladub.etkl.regions.classify` + `iladub.etkl.classifygraph` +
`vocab/queries/classify-kind.rq`: the whole NON_TABLE/UNSUPPORTED/RECORD kind decision as ONE
holon-scoped SPARQL `SELECT` over a fresh per-band evidence graph — the band *is* the closure
boundary; a byte-identical *faithful lift* gated by a frozen `_ref_classify` differential oracle,
with `infer_leaf_grid`/`_word_in_column` staying justified PROCEDURAL geometry, loop B2c, shipped
2026-07-18), and `segment.find_table_gutter` (propose → oracle → dispose).

## Loop P (2026-08-04) — grid-region scoping (AXIOM) and hrule-box welding (justified PROCEDURAL)

Two more exemplars shipped, both green on their synthetic fixture (490/490 in
`tests/etkl/`), plus a negative lesson the gate itself does not catch.

- **`vocab/queries/grid-region.rq`** (+ `vocab/queries/line-enclosed.rq`) — an AXIOM:
  which visual lines of a ruled band sit INSIDE the author's interior-ruled grid, as an
  open-world SPARQL `SELECT` over a transient per-band evidence graph of line y-centers
  and rule spans (`src/iladub/etkl/gridregion.py` is the PROCEDURAL emitter only — no
  decision logic, every literal a fact, zero numeric literals in the query itself, per
  the §8 gate). Lines outside the grid peel and carry forward as `tab:RegionCaption`
  (loop C's carry class), never dropped.
- **`weld_hrule_boxes`** (`src/iladub/etkl/geometry.py`) — justified PROCEDURAL raw
  extraction: merges re-extracted visual rows that share one author-drawn full-width
  hrule box (a wrapped header name split across two printed lines) into one row, per
  rule-column text joined top-to-bottom. Merge-only, licensed purely by containment
  inside a drawn box — no distance, no tuned tolerance beyond the shipped `COORD_EPS`.
  Final review (F1, 2026-08-04): the licence is scoped to the grid's LEADING
  (header-)box only, per spec §3 — every later full-width box passes through unwelded.

**The negative lesson (measured, not merely argued):** a gate-clean licence — evidence-
positive, presence-tested, zero tuned constants, exactly the shape §8 asks for — can
still be the WRONG LAW if it is disposed at the wrong SCOPE. Three witness licences were
tried at the `_build_ruled_band` seam against the two real specimens (`corpus/ag-trade/
cbh-stem-2026-08-03.pdf`, `corpus/ag-trade/graincorp-stem-2026-07-31.pdf`): an
ink-witness, a rule-straddle witness, and an opening-box witness. Each one individually
passed the §8 gate and fixed the specimen it targeted, and each one broke the other
specimen — this re-measures loop L's lesson (R30/R31: a band-scoped law is blind to
context a wider scope would see) at band scope for a peel/weld decision instead of a
header-row law. All three were reverted (`1271156`) rather than shipped broken. The full
measured map — every score, mechanism, and chain/grounded count per round — WAS recorded
in the R42 row of `docs/superpowers/residues.md`, but the loop Q close (`b89cf1b`) moved
it OUT of the row to keep the closed row legible; it now lives only at that row's
PRE-CLOSE revision (`git log --follow docs/superpowers/residues.md`, commit `b89cf1b`'s
parent, `a83db3f`) and in the loop-P plan's status note — not duplicated here either. The
architectural finding is that the repair belongs at SECTION scope (loop Q), where
recognition already knows it faces a sectioned, repeated-header chain before any peel
decision is made — not at one band deciding blind.

## Loop Q (2026-08-04) — section-scope repair, monotone adoption, and a NEURAL that only narrows

Loop P's negative lesson (above) resolved: the repair moved from band scope to SECTION
scope, closing R42's both gaps, measured end-to-end on the real CBH document
(`tests/test_cbh_e2e.py`; concept page: [[dimension-split]]).

- **`vocab/queries/section-repeat.rq`** (+ `src/iladub/etkl/sectiongraph.py`'s emitter) —
  an AXIOM, the fix for loop P's whipsaw: intra-page section RECOGNITION, over a fresh
  per-page evidence graph (the page is the closure boundary), derives which ruled bands
  are the SAME repeated author-drawn section — verbatim-identical `tab:headerBoxText`
  (the leading full-width hrule box's line texts) AND `tab:ruleXsSignature` (the band's
  distinct rounded interior rule x-positions). Zero numeric literals in the query; every
  compared value is a FACT the emitter reads off raw geometry/text. Recognition is
  **verdict-independent** — it runs over ALL ruled bands, escalated and already-asserting
  alike, so the decision "is this a repeated section?" never depends on whether a
  reading happened to succeed. Measured on CBH: recognizes bands `(1, 3, 5, 7)` as one
  group; band 9 (a differently-shaped table, not a repeated section) correctly abstains.
- **The monotone repair** (`src/iladub/etkl/document.py`'s driver step 3) — justified
  PROCEDURAL glue over AXIOM decisions: a recognized group's still-escalated members are
  re-read as pass-2 candidates (ink-witness peel + weld, salvaged from loop P's reverted
  wave, now licensed only WITHIN a recognized section group rather than at any lone
  band) and disposed by the EXISTING region membrane — a candidate is adopted **iff its
  re-reading asserts**; a still-escalating candidate leaves its pass-1 report
  byte-untouched. This is monotone **by construction**, not by convention: the driver
  can only turn an escalation into a membrane-passing assertion, never touch an already-
  asserting band, never worsen anything — pinned by a stem-shaped fixture that must
  traverse the whole driver with zero repair activity (`repaired_bands == ()`). Measured
  on CBH (`tests/test_cbh_e2e.py`, reading of 2026-08-20): `repaired_bands =
  ((0,1),(0,3),(0,5),(0,7))`, score 0.0698 → 0.9047, all four
  chained into one 4-member logical table via the existing `tab:continuesTable`
  machinery — no second stitching mechanism.
- **The naming cascade's pick-among-verified discipline** (`src/iladub/splitkey.py`,
  `resolve_split_key_name`) — the clearest shipped illustration yet of §8's rule that a
  NEURAL step may only ever **narrow** a set an AXIOM already verified, never invent
  membership. Arm 2 (AXIOM: whole-set SKOS scheme membership) computes the "ambiguity
  score" — the count of contract fields whose scheme admits every recovered marker —
  BEFORE any LLM call. Arm 3 (NEURAL, `ProposeSplitKeyName`, BAML) fires only when that
  score is 0 or ≥2, and even then the proposer's ranked candidates are matched against
  the VERIFIED admitting fields only; the highest-scoring MATCH asserts, and a top
  candidate naming no verified field is walked past rather than fabricated as a pick
  (`test_two_admitting_ignores_a_proposal_that_names_no_verified_field`). Confidence
  never promotes on its own: a 0.99-scored zero-admitting guess quarantines exactly like
  a 0.1-scored one (`test_confidence_never_promotes`). Measured on CBH: the four
  recovered port markers whole-set-admit exactly ONE contract field
  (`ambiguity_score == 1`) — arm 2 asserts `port` directly, and arm 3's proposer is
  never even called (a raising proposer proves the short-circuit in both the unit
  battery and the real-document E2E test).
- **A fix-round lesson for the gate itself:** loop Q's own review (F1) reproduced a §3
  violation that had shipped inside a gate-clean-LOOKING arm — `resolve_split_key_name`'s
  arm 1 (explicit `Key: Value` naming) minted a synthetic `groundsTo` IRI and asserted
  whenever the recovered key matched NO contract field, because the SHACL membrane
  (`GroundedNodeShape`) checks only `groundsTo`'s presence, never its resolution. Fixed
  at the caller (arm 1 now quarantines an unverified explicit name); the membrane-level
  gap itself is open as R53 in `docs/superpowers/residues.md` — a reminder that the §8
  gate classifies DECISIONS, not the membrane that is supposed to catch a decision gone
  wrong, and the two need independent verification.

## The body starts at the stub (2026-09-02) — matrix body start (AXIOM) and the uncarried-ink guard (producer-side, not PROCEDURAL)

apple's `Three Months Ended … Nine Months Ended` double header was measured (this loop's spec,
`docs/superpowers/specs/2026-09-02-the-body-starts-at-the-stub-design.md` §1.1) to be a SPLIT
defect, not a tree defect: `header_body_split`'s type-transition query correctly finds a Numeric-
over-Currency boundary, but places it one line too early for a *matrix* — at the bare `2026 2025
2026 2025` years line, which carries no stub cell, rather than at the first line the author
actually headed in the stub. One AXIOM derivation and one producer-side guard close it, argued
fresh against this subject rather than inheriting either of two adjacent, non-transferable
rulings (R154's word-atomicity AXIOM; [[dimension-split]]'s Loop Q section-repair scope).

- **`vocab/queries/matrix-body-start.rq`** (+ `matrix_body_start` in
  `src/iladub/etkl/matrix.py`) — an AXIOM, open-world derivation: *which line is the first body
  line of a two-axis matrix*, answered by the **presence** of a stub cell, never by absence. The
  query runs over the same typed-cell evidence graph `header_body_split` already builds
  (`celltype.grid_evidence`), takes exactly **two bindings** it does not derive itself — `?split`
  (the type transition `header_body_split` already found) and `?k` (the stub width
  `stub_data_split` already found) — and returns `MIN(?row)` over cells with
  `tab:atGridRow >= ?split` and `tab:atGridColumn < ?k`: the first cell-bearing line at or after
  the type split that carries a cell in a STUB column, stub columns identified BY COLUMN INDEX,
  never by `tab:cellDatatype` (so a numeric stub label such as a bare year is still a stub
  label). The `MIN` is holon-scoped to one band; the query adds no vocabulary (`tab:GridCell`,
  `tab:atGridRow`, `tab:atGridColumn` are terms `header-body-split.rq` and `stub-data-split.rq`
  already read); no numeric literal is tuned — `?split`/`?k` arrive as bound integers, not
  authored constants. `header-body-split.rq` itself is deliberately **untouched**: the type
  transition stays the global header/body rule, and "stub" is a two-axis notion that only exists
  once a matrix's own stub|data split has already been derived, so this rule is matrix-scoped,
  living beside `matrix_body_start` in `matrix.py` rather than in `headers.py`. Measured on apple
  p1 band 2: type split 1, derived body start 2 — the years line becomes a header LEVEL, disposed
  by the existing column-tree and `region_tiles` machinery exactly as any other header level is,
  never asserted as a header by this rule itself. Both `classify_matrix` and `is_matrix_candidate`
  now count header levels at this DERIVED start rather than at the raw type split (controller
  ruling, spec §3.1, task 3b) — the plan that preceded that ruling had measured
  `is_matrix_candidate` as having "nothing to consume" from the new result and left it untouched;
  Task 5 then measured apple p1's TYPE split alone at 1, below EITHER gate's `>= 2` threshold, so
  the plan's own premise was a defect the controller corrected in the shipped code, not a design
  this exemplar should be read as endorsing.
- **The uncarried-ink guard** (`infer_column_tree_by_proximity`, same file) — **a closed-world
  completeness check, kept PRODUCER-SIDE under CLAUDE.md § "Producer-side guards vs the
  membrane," and explicitly NOT a third PROCEDURAL exemplar for this gate.** The constraint —
  *every header word whose centre lies over a DATA column is carried by exactly one column-tree
  node* — is closed-world over one holon (the band), which is SHACL's world in principle. But the
  membrane cannot enforce it in practice: a header word that wins no column is never emitted as a
  node at all, so the dropped ink never enters the graph for any shape to see or refuse — there is
  nothing there to validate. The guard reads only the band's own words and the nodes already
  built from them (no constant, no tolerance); it refuses (`classify_matrix` → `None`,
  `MATRIX_AMBIGUOUS`) when a data-column word's text is not among that level's node texts, and is
  explicitly exempted for a word centred in the STUB column (WHO's `Year: Month`, spec §1.5's O4
  leg), because the constraint is scoped to `data_cols` only. This is why it is not classed
  PROCEDURAL: it answers no "which columns/rows does X span" reading judgement and computes no
  arithmetic — it is a presence/membership check the membrane happens to be structurally unable to
  host, which CLAUDE.md's producer-side-guards ruling (R89/R102) treats as sufficient grounds to
  keep a guard at the producer rather than deleting it as a supposed membrane duplicate.
  Grouping unruled multi-word header spans into one label — the move that would let apple p2 band
  2 assert instead of refuse — is left undone: it is a *"which words form one label"* judgement,
  NEURAL by §8's own wording, and R155 already measured that class's geometric half
  impossible without a tuned constant. Raised as R162.

## The run is one band (2026-09-04) — the run derivation (AXIOM) and why the merge is a proposal

**Confidence: high** — measured on the shipped tree, not on the prototype every earlier
figure for this loop came from. Sources: `vocab/queries/band-run.rq`,
`sectiongraph.run_evidence` / `merge_run_candidates`, `compile.merged_run_admissible`,
`compile.merge_bands`, `tests/etkl/test_band_runs.py`,
`tests/etkl/test_run_merge_seam.py`, spec
`docs/superpowers/specs/2026-09-04-the-run-is-one-band-design.md`.

- **The adjacent-subsumption run derivation** (`vocab/queries/band-run.rq`, consumed by
  `sectiongraph.merge_run_candidates`) — **AXIOM / derivation / open world.** *Which
  contiguous ruled bands are CANDIDATES for one table?* Two adjacent bands extend the same
  run when one's set of distinct rounded rule x-positions is a subset of the other's, in
  either direction; runs are the maximal contiguous chains under that relation. It is a
  `SELECT` over a transient per-page evidence graph that `run_evidence` builds — one fresh
  `Graph` per call, the page as the closure boundary, exactly the `section-repeat.rq` /
  `classify-kind.rq` / `grid-region.rq` idiom — and it is evidence-positive: a band that
  carries no rules emits **no node at all** (`run_evidence`'s honest abstain) and so can
  never join. The two subsumption legs are holon-scoped `FILTER NOT EXISTS`, closing
  *within* the one page graph while the graph stays open, and adjacency is a **join on an
  emitted `tab:prevBandIndex` fact** rather than `?b = ?a + 1`, so the query keeps
  `section-repeat.rq`'s standing property that it contains **no numeric literal**.

- **Why this is not a NEURAL violation, and it is the whole argument.** §8 sends *"which
  columns/rows does X span / read / group"* to NEURAL. *"Are these bands one table?"* sounds
  like exactly that question — and it would be, if this derivation ANSWERED it. It does not.
  **D1 enumerates candidates and settles nothing; D2 disposes.** The judgement that decides
  whether a merged reading is admissible is `compile.merged_run_admissible`, which offers
  the merged band to the **existing, unchanged** closed-world chain
  `is_matrix_candidate → classify_matrix → assert_matrix_region → region_tiles` on a
  **scratch graph that is discarded on refusal** — the tiling membrane, reused rather than
  copied. So the shape is the §3 epistemics applied to geometry: the derivation PROPOSES,
  the oracle DISPOSES, and a refusal leaves the page's graph identical (pinned by
  `test_a_refused_run_leaves_the_page_byte_identical`, up to blank-node labelling — the
  page carries 3516 unlabelled bbox nodes, so `rdflib.compare.isomorphic` is the honest form
  of that claim and N-Triples line equality is not expressible).

- **Measured.** 14 candidate runs across all 27 corpus pages; the membrane accepts exactly
  **two**, apple p0 `2..7` and apple p1 `2..7`, and refuses 12. apple's document score moves
  0.1895 → 0.6289 (readings of 2026-09-04), **identical** under `validate_shapes=True`.
  The SPARQL form was
  cross-checked against `scripts/band_run_census.py`'s plain-Python relation on all 27
  pages: 0 mismatches. **No tuned constant anywhere**: the only number in the whole design is
  the 2dp rounding INHERITED from `sectiongraph._rule_xs_signature`, which this loop
  neither re-tuned nor justified — and which was measured to change the run set on **0 of
  27 pages**.

- **The exposure this exemplar must not hide.** The refusal is doing real work, and nothing
  specified it to. Forcing `merged_run_admissible` to accept unconditionally costs
  graincorp-capacity p0 390 asserted cells, bfs p6 216, apple p2 3 — so `is_matrix_candidate`
  is the sole guard on ink it was never designed to guard. That is **R170**, and it is made
  falsifiable (a corpus-wide per-page ink oracle) rather than guarded, because a guard tuned
  to today's evidence would be the §8 defect this entry is otherwise an example of avoiding.

## Grid donation (2026-09-12) — a header the author drew, donated to the bands beneath it

**Confidence: high** — measured on the shipped tree at commit `b2bdbbe` with a whole-corpus
before/after snapshot, not on a prototype. Sources: `vocab/queries/grid-donation.rq`,
`sectiongraph.donor_evidence`, `src/iladub/etkl/donation.py`, the `compile_tables` RECORD_TABLE
assert leg, `tests/etkl/test_{donor_evidence,grid_donation_query,grid_donation_disposal,grid_donation_seam}.py`,
spec `docs/superpowers/specs/2026-09-10-the-grid-the-author-drew-design.md`, evidence
`docs/superpowers/2026-09-12-grid-donation-evidence.md`.

- **The donor-candidate derivation** (`vocab/queries/grid-donation.rq`, read by
  `donation.donors_for`) — **AXIOM / derivation / open world.** *Which earlier band on this page may
  a continuation band read its column labels from?* It fires on four facts that are PRESENT: the
  donor is earlier on the page, its leaf-boundary vector is **wholly drawn** (every boundary is an x
  the author actually drew), it delimits the **same leaf-column count** as the continuation, and the
  page datagrid **refused its line 0 as a header**. A band owning no boundary vector emits no node
  at all — the emitter's honest abstain, and the whole protection: a node with zero boundaries would
  satisfy the drawn clause VACUOUSLY and donate to every band on the page. The query carries **no
  numeric literal**; its one string literal is the datagrid's own published refusal name,
  `HeterogeneousColumn/every-measure`, in the lexical form `emit_data_grid` writes into
  `dec:rejectedBecause`.

- **Why the tiling clause is NOT derived, which is the interesting half.** The spec lists three
  clauses — tiles, same column count, wholly drawn — and only two are derived. Deriving *tiles* in
  SPARQL would have meant putting `COORD_EPS` into a query as a numeric literal (a §8 violation) or
  serialising every word box of every band into the evidence graph to evaluate a predicate with zero
  degrees of freedom. Its shipped per-cell form, `roundtrip.cell_round_trips`, already exists on the
  closed-world side. So tiling is **disposed, not derived** — and the corpus measures the two
  formulations identical: with the tiling clause removed from the relation, the corpus yields the
  same **5 structural pairs, all 5 accepted** (readings of 2026-09-12 at `b2bdbbe`).

- **The disposal is the shipped membrane, reused rather than copied.** `donation_admissible` offers
  the donated reading to `assert_record_region` on a **scratch graph discarded either way**, and
  requires `region_tiles` *and* that every data cell round-trips into its own leaf column. Its
  placeholder doc URI was **re-measured for this chain** rather than inherited from
  `merged_run_admissible`: the five bfs p6 donations give one distinct verdict vector across three
  unrelated doc URIs, so 0 verdicts differ.

- **The donor's own header is DERIVED, not assumed** (R203) — what separates this loop from the
  defect it repairs. Nothing in the geometric clauses says the donor's line 0 is a header rather
  than its first data row, and a wrong donor would propagate a wrong header to every band beneath
  it, strictly worse than the per-band error. The licence is the page datagrid's refusal of that
  line, carried verbatim onto the donor node and matched by the query. It is emitted only where the
  band's line 0 re-identifies **uniquely by ink** among the page's text lines (R202: band words are
  word groups, so raw word-tuple equality re-identified 0 of 12); a body-row verdict, any other
  refusal, no datagrid, or a non-unique match all emit nothing.

- **Uniqueness is required and no ordering rule was added.** `donors_for` returns every qualifying
  donor; `offer` proposes only when exactly one qualifies. Two qualifying donors is a page this
  relation cannot read, and the band compiles as it does today.

- **What it measures** (readings of 2026-09-12, commit `b2bdbbe`). bfs p6: **222 → 267 entries**,
  the five continuation bands (4, 5, 6, 8, 9) each gaining 9 cells and each labelled by band 2's
  drawn header instead of a regional subtotal row. Whole-corpus before/after: **six of seven
  documents byte-identical**, bfs differing in 27 diff lines and nowhere else. The token ledger is
  unchanged — `(asserted, escalated) == (276, 25)` — so **the document score does not move**
  (0.40331491712707185 both sides): those tokens were already counted as asserted data, and what
  changed is which labels they hang under. Cost: `page_bands` call counts are identical per document
  before and after, and the only attributable wall-clock delta is bfs's +2.63s.

- **A refusal is invisible.** No triple, no decision record, no report: a page whose donation the
  membrane refuses is isomorphic to one where nothing was ever proposed. Only an accepted donation
  mints the `tab:headerDonatedBy` link and its decision holon.

- **Exposure.** R216: the disposal's refusing direction has **no corpus instance** — 5 structural
  pairs, 5 accepted, and only a synthetic straddling page refuses. R217: the R203 licence is
  exercised on **one** donor corpus-wide, and whether a page TITLE can sit inside a wholly-drawn
  grid — the case the forward direction cannot separate — is unmeasured.

## The ignored band carries its text (2026-09-12) — the PROCEDURAL step that decides nothing

**Confidence: high** — measured on the shipped tree, branch `r212-the-ignored-band-carries` cut
from `eb74caa`, with the corpus arm run locally and not inferred from CI. Sources:
`holon.emit_ignored_band`, `bands.band_text`, the `compile_tables` NON_TABLE branch,
`vocab/ontology/etkl.ttl`, `vocab/shapes/etkl-shapes.ttl`,
`tests/etkl/test_ignored_band_carrier.py`, spec
`docs/superpowers/specs/2026-09-12-the-ignored-band-carries-its-text-design.md`, evidence
`docs/superpowers/2026-09-12-the-ignored-band-carries-its-text-evidence.md`.

This entry is in the catalog as the **PROCEDURAL** exemplar, and it earns that class by what it
refuses to do rather than by what it computes.

- **The step** (`holon.emit_ignored_band`, called once in the NON_TABLE branch of `compile_tables`)
  — **PROCEDURAL, irreducible.** It is raw extraction: source → typed RDF facts. Every value it
  writes is passed in or derived mechanically — the text by concatenation (`bands.band_text`: words
  left-to-right, lines top-to-bottom, newline-joined, no normalisation and no case folding), the
  page off the region, the index off the enumeration, the reason verbatim from the classifying
  AXIOM's own published output. There is no threshold, no tolerance and no numeric literal in it.

- **Why it is not AXIOM.** There is nothing to derive. The question *which bands were ignored* was
  already answered upstream, in SPARQL, by the classifying axiom; this step reads that answer and
  writes it down. A `CONSTRUCT` here would restate an existing verdict over an evidence graph
  assembled for the purpose — the ceremony of an axiom with none of its content.

- **Why it is not NEURAL, which is the load-bearing half.** The perceptual question in the
  neighbourhood is *which* ignored bands deserve carriage — which of a page's leftovers are
  meaningful furniture and which are noise. That question is genuinely underdetermined, it is a
  reading judgment, and answering it in Python with a tuned rule would be exactly the §8 defect this
  catalog exists to name. **So the carrier does not answer it: every ignored band is carried, with
  no rule selecting among them.** The maintainer ruled *all* on 2026-09-12, and the ruling is what
  keeps the step PROCEDURAL. A later loop that wants selection owes a NEURAL proposer and a semantic
  oracle to dispose it — not a filter here.

- **The membrane half is closed-world and deliberately NOT wired.** `etkl:IgnoredBandShape` makes
  the text, the index, the reason and the page required, so the carried node can never decay into
  the typed-but-empty stub `tab:RegionCaption` became (R218). It is **not** added to the compile
  membrane's shape sets, and the reason is a measurement rather than a preference: the page membrane
  runs only when the graph already holds a table, so a page of pure furniture — precisely the page
  with the most ignored bands — never reaches a shape at all. Wiring would buy enforcement that
  *looks* total while being absent exactly where the carrier matters most, which is failing upward
  (§7). Enforcement is instead a test that validates a real compiled page graph against the shape
  file, with a focus-node census pinned beside it.

- **What it measures** (readings of 2026-09-12). Corpus-wide, ignored bands were carrying about 35%
  of all band ink to no triple at all: 146 ignored bands, every one of them with words, 2935 words.
  On `graincorp-capacity-2026-08-04.pdf` the four bands that were absent — the issuer line, the
  title and its print date, the page's real header, and the footer the capacity licence rests on —
  are now in the graph verbatim with their page and the classifier's reason, at 9 triples per band
  and a uniform document delta. The carrier touches no counter, so no document score moves.

- **Exposure.** R219: the census counts bands, not distinct text, so a running head repeated across
  pages is counted once per page and the ink figure is an upper bound on what the corpus actually
  loses. And because the shape is unwired by design, a single test is the whole enforcement — if
  that test is deleted, nothing else refuses a textless carried node.

## Span donation — the covering is the author's drawn intervals (R211, 2026-09-13)

*Readings in this section were taken on 2026-09-13.*

An **AXIOM** entry, and it earns the class on the one property that is easiest to lose: it carries
no tolerance at all.

- **The question.** A band draws nine labels over a coarse ruling; the band beneath it reads
  sixteen leaf columns on a finer one. Which columns does `Mackay` head? That is a question about
  what the author *drew*, and the answer is set containment: the recipient columns lying inside the
  donor's own drawn interval.

- **The derivation** (`vocab/queries/span-covers.rq`, with `span-donation.rq` naming the donor) —
  **AXIOM, derivation form, open world.** Geometry is emitted as evidence by
  `src/iladub/etkl/spangraph.py` and every decision lives in the query. Two containments, and the
  difference between them is load-bearing: a LABEL is placed half-open (`lo <= centre < hi`, the
  convention `regions.column_of` and `header-covers.rq` already use), while a COLUMN is placed
  closed on both sides, because an interval contains a column only if it contains the whole of it.
  That second form is what refuses a donor carrying a boundary the recipient lacks — such a
  boundary cuts a column, no interval then holds it whole, and the covering stops being total.

- **Why it is a new derivation rather than a clause on an old one.** Both shipped covering oracles
  were MEASURED unable to produce the reading: a one-row donor makes every label take the
  single-column leaf rule, leaving 7 of 16 columns uncovered and `tab:CoverageShape` refusing. They
  are ink-OVERLAP derivations over one band's own grid; this is an INTERVAL derivation across two
  bands — a different question about a different subject, so it gets its own terms, its own
  transient graph and its own query, per `tab:PageBand`'s population rule.

- **THERE IS NO TOLERANCE, and that is the point.** An earlier probe carried `eps = 0.01` and
  measured it identical to `eps = 0` on the real page, because both sides are minted by ONE
  rounding at 2dp inherited from `sectiongraph._distinct_rule_xs`. Rather than ship an inert
  constant, the constant is gone: exact comparison decides. A tolerance appearing here later is a
  review failure, not a tuning opportunity — which is the whole difference between this and the
  geometry heuristic §8 forbids.

- **The disposal is the shipped membrane, and no shape was authored.** Nine childless spanning
  nodes over sixteen leaf columns is precisely what `tab:UnambiguousAccessShape` DEFINES as
  correct — it calls a leaf header one that nothing points at via `tab:parentHeader` — so
  `region_tiles` already accepts the reading and already refuses both ways it can go wrong
  (`examples/tables/span-donation-conformant.ttl` and its two negatives).

- **What it measures.** On `graincorp-capacity-2026-08-04.pdf` page 0 the nine printed labels now
  head the columns their intervals contain, in the partition 1,1,2,2,2,2,2,2,2. Entry cells rise
  390 → 406, the +16 being exactly the leaf-column count — the band's own line 0 stops being eaten
  as a header row — while the ink ledger does not move at all, staying at 406 asserted and 0
  escalated. The page's score is unchanged. Downstream, the grounding portal splits each of the 27
  rows into one record per port: 189 records, of which all 189 ground their port name against the
  scheme.

- **Exposure.** A span whose covered columns are NON-CONTIGUOUS is refused by nothing in the
  shipped membrane — measured, and left open rather than patched, because interval containment
  makes it unreachable from this derivation and authoring a shape for it was outside this loop's
  disposal (R222).

## The implicit entity (2026-11-30) — what is GERALDTON?

*Readings in this section were taken on 2026-11-30, on `corpus/ag-trade/cbh-stem-2026-08-03.pdf`.
Spec: `docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md` §§ 11–14.*

A section caption that names an entity without naming its field (GERALDTON over a block of
vessel rows) is quarantined today when the contract's port field has no scheme. The resolver
admits such a caption group only when two independent checks agree, after a closed-kind
proposal. One exemplar per class:

- **O1, sibling schema-isomorphism — AXIOM** (`vocab/queries/caption-groups.rq`,
  `vocab/queries/leaf-headers.rq`, glued by `src/iladub/etkl/captiongroup.py`
  `siblings_isomorphic`). Which captions share one structural position is a derivation: the
  (stack-or-chain head, `tab:captionRow` n) pair, read from `tab:inStack` / `tab:continuesTable`
  and `tab:hasCaption`. Whether the members head the same schema is exact multiset equality of
  their leaf-header labels, closed within the one group (the holon is the closure boundary).
  No tolerance. It is necessary and not sufficient: on CBH the row-1 notice strips head the
  same four isomorphic sub-tables, so O1 admits them too (spec § 12), and a second check has to
  refuse them.

- **O2, the pinned reference — justified PROCEDURAL** (`src/iladub/unlocode.py`
  `resolve_group`). Exact membership in external data that is not RDF evidence: the UN/LOCODE
  code list, fetched locally and pinned by sha256, never committed. Casefolded exact equality on
  `Name`/`NameWoDiacritics` with port function `1`; the sibling country is the intersection of
  the members' countries and must hold exactly one, or the whole group is refused (§ 14). On CBH
  ALBANY matches AU ALH and US ALB, and the siblings fix it to AU. The answer is on the list,
  not a reading judgement, so it is not NEURAL, and there is no evidence graph to query, so it
  is not AXIOM.

- **The kind proposer — NEURAL, recorded** (`baml_src/split_key_name.baml`
  `ProposeImplicitKind`, `src/iladub/implicitkey_reader.py`). One small question a reader answers
  at a glance: what kind of thing are these labels? The answer is closed to K = {`SEAPORT`,
  `CANNOT_TELL`}; the key label comes from the kind through a closed table in code, never from
  the model, and the model never returns a value from the page. Answers are recorded under
  `readings/split_key/`, keyed by sha256 of the question, and replayed; a compile never calls a
  model. Confidence is recorded and never gated. On CBH five questions are asked and five are
  recorded: the port group answers `SEAPORT` (0.95), and the four notice groups answer
  `CANNOT_TELL`.

- **What it measures.** With the port scheme stripped and the reference supplied, CBH grounds
  187 / 745 instead of 138 / 794: the 49 section-prefixed records' captions are promoted
  (11 + 17 + 15 + 6) to `urn:iladub:unlocode:{AUGET,AUKWI,AUALH,AUEPR}`, each under a decision
  that is `dec:partOf` the group's, and the membrane conforms. With the scheme supplied the
  reference changes nothing (183 / 749, 0 `etkl:referenceMatch`). Pinned by
  `tests/test_cbh_e2e.py` (corpus-marked).

- **Exposure.** The proposer's web search and band crop allowed by § 5.3 were not built, and K
  holds one real kind. Both are open residues, as are the provisional `urn:iladub:unlocode:` IRI
  scheme and the licence question that fetching avoided rather than answered.
