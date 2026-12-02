**Serves:** maintenance — loop A of the owner's ruled sequence C → A → B (2026-11-30): a panel of
independent readers whose disagreement flags a cell for the oracles.

# The reader panel: where independent readers disagree about a cell (design, 2026-11-30)

**Doc impact:** none — design draft; nothing reaches the site until a release.

**Status:** DRAFT, folded 2026-12-02. §§ 1–9 are the settled design. §§ 10–14 are its evidence and
rulings, cited from here and not amended; where a question there conflicts with §§ 1–9, §§ 1–9 win.
§ 15 (adversarial review, M8–M10) **overrides §§ 5–6 and 9** where it says so.

Author: François Rosselet. Licence: CC-BY-4.0.

## 1. Intent and the why

The owner ruled the order **C → A → B** on 2026-11-30 (recorded in
`docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md` § 4):

- **C** (merged, #391, `242029eb`): the implicit-entity resolver and the first role-binding
  oracles, O1 (sibling schema-isomorphism, AXIOM) and O2 (pinned UN/LOCODE, PROCEDURAL).
- **A**, this spec: *a panel of independent readers (parsers, iladub, later a JEPA). Disagreement
  flags a cell; the oracles dispose.*
- **B**: a JEPA reader. It joins A's panel **as a reader, never as an oracle**, because the JEPA
  paper offers no per-sample check (`docs/superpowers/2026-11-29-jepa-synthesis-handoff.md` on
  PR #390, § 5b).

**Why the panel exists.** "No oracle, no worker" (CLAUDE.md § 8). B can't be admitted as a judge.
It can be admitted as one more reading whose disagreements get *routed to* judges. A builds that
route, using readers that are already measured.

**What the evidence says** (`internal/briefs/2026-11-29-jepa-deep-read/06-spike-rerun/REPORT.md`;
untracked, n = 4 pages, 1,368 truth cells):

- **Header-anchored common-mode wrong placements among parser readers: 0 on all four documents**
  (apple p2, fed p0, cbh-stem p0, graincorp-stem p0), § 0.1. When parsers are wrong, they are wrong
  *differently*, so disagreement is a signal.
- **Agreement is not proof.** On cbh, 8 cells are wrong in every working reader (§ 0.2): the 5
  unlabelled Volume totals and 3 table-6 shutdown dates whose only header is the band.
- **Voting doesn't help.** Majority vote never beat the best single reader by more than one cell
  (§ 0.3). The panel's value is *pointing*, not *choosing*.
- **Header text doesn't match up.** Readers word, split and case headers differently. CBH's port
  bands reach the header path in 4 of 32 band × reader pairs (§ 7). A comparison over header
  strings would flag wording, not reading.

## 2. Goals, non-goals, anti-goals

**Goals**

1. Within the compile, run the panel reader on every page that holds a table iladub has asserted.
2. Join the reader's cells to iladub's asserted cells by **glyph identity on the page**, never by
   header text.
3. For each asserted column and row, decide whether the reader **groups its cells the same way**.
4. Record each **contested block** in the graph as a **proposition**: which reader, which column or
   row, and how the reader splits or joins it (§ 14.6).
5. Leave every flag open. Nothing is withdrawn in this loop (§ 14.6).

**Non-goals**

- No reader but **camelot-stream** (§ 14.6). pdfplumber (both strategies), docling, marker,
  pymupdf4llm and camelot-lattice stay out.
- No disposal. The withdraw-only ruling of § 10.1 stands for the loop that has an oracle to use it.
- No JEPA (loop B).
- No voting, no consensus value, no reader weights.
- No new oracle. A flag no existing oracle can dispose stays an **open flag**: recorded, counted,
  and not acted on.
- No header-string normalisation of any kind.

**Anti-goals** (failure even if it runs)

- A flag that withdraws or demotes anything by itself (§ 3: a proposition passing as an assertion).
- Agreement recorded as confirmation, or as evidence that raises a confidence.
- A position tolerance, overlap ratio or any tuned constant in the join (CLAUDE.md § 8: a tuned
  constant is prima facie a defect).
- Making the panel a hard dependency of the compile. Without the extra installed, the compile
  output must be byte-identical to today's.

## 3. Constraints

- **Licences.** The code is Apache-2.0. The panel's closure is in a new optional extra (`panel`),
  never in `dependencies`, under the rule of § 12.1.
- **Corpus baseline.** `src/` and `pyproject.toml` are compile inputs, so the PR carries a
  regenerated `tests/corpus-baseline/` (CLAUDE.md § Corpus baseline). The regenerate refuses to run
  without the `panel` extra, and `inputs.json` records the reader versions (§ 10.1).
- **CI.** CI never sees the corpus. Unit tests run on synthetic PDFs built with reportlab (as the
  `demo` extra already does). Tests needing camelot use `importorskip`, and the CI install line
  gains the extra so they don't skip into a phantom green (the trap recorded in `pyproject.toml`'s
  `etkl` extra comment).
- **Source ownership.** Everything new lives in `tab:`/`etkl:`/`dec:` (owned). No HGA term is a
  subject.

## 4. Approaches (decided 2026-11-30)

1. **Compare grouping, joined by glyph identity. CHOSEN by the owner.** Both readers read the
   same text layer, so every value has an exact page position. That position is the join key, with
   no text to normalise. Each reader induces a partition of the shared glyphs into columns and
   rows, and a disagreement is a different partition. Header cells are glyphs too, so "which header
   sits over this value" is the same question. It is immune to wording and casing, and to bands a
   reader drops (a dropped band is a cell that reader doesn't hold, so it doesn't vote; it isn't a
   disagreement).
2. **Compare header-path strings**, as the 06 spike did. It needs a normaliser tuned to the corpus,
   and it flags CBH's dropped bands as noise. Rejected.
3. **An LLM aligns each reader's headers to iladub's.** That is a NEURAL worker with no oracle.
   Rejected by "no oracle, no worker".

Placement: **inside the compile, MIT readers only** (owner, 2026-11-30). The alternatives were a
measuring tool beside the compile (rejected: a measurement, not a capability; "a loop changes
`src/` or it is a note") and the compile with all readers (rejected: AGPL licences).

## 5. The design

### 5.1 Neurosymbolic classification (CLAUDE.md § 8, the gate)

| part | class | why |
|---|---|---|
| running the reader; its grid, and each cell's glyphs by its own rule | PROCEDURAL | raw extraction, source → typed facts |
| the glyph bijection, and the exact re-derivation of an asserted cell's glyphs (§ 5.2) | PROCEDURAL | decidable exact computation; no tolerance, and incompleteness or inequality refuses |
| "does the reader split or join this block?" | AXIOM, SPARQL, open world | derived only from present co-membership; closed only within one (iladub table, reader table) pair |
| the flag's shape | AXIOM, SHACL | one reader, one block, one kind; never a `GroundedNode` |

There is no NEURAL part, so there's no new worker and no oracle owed.

### 5.2 The join: glyph identity

- **Reader side:** the complete mutual-nearest same-character bijection of § 11.1. A page where it
  is incomplete gets no panel. A reader cell covers the glyphs of the textlines camelot places in it
  (§ 11.2).
- **iladub side:** an asserted cell covers the page's non-whitespace glyphs whose centre lies in its
  `tab:hasBBox` (closed), **only if** their character multiset equals its text, `tab:unshownText`
  standing in where the text was emptied (§ 13.1; multiset per § 14). A cell that fails, or shares a
  glyph with another asserted cell, is refused.
- **"No panel" is recorded**, per page or per cell, and is never agreement.
- **Correspondence:** iladub cell c and reader cell c' correspond if they share a glyph. The
  **shared cells** are the one-to-one correspondences. A cell in any other correspondence is
  recorded as `split` or `merged` and leaves the comparison: it is not a grouping disagreement.

### 5.3 The comparison: contested blocks

- iladub's blocks are asserted: an entry cell's `tab:atColumn` and `tab:atRow`; a label cell's
  block is the single column or row its `tab:HeaderNode` covers (§ 14.4). A label covering several
  belongs to none.
- The comparison is within one (iladub table, reader table) pair, over shared cells, for columns and
  rows separately.
- A block is **contested** if its shared cells fall in two or more reader blocks (*split*), or if
  one reader block holds shared cells of two or more iladub blocks (*joined*). The flag does not say
  which cell moved, because that would be a vote (§ 14.1).
- A cell the reader does not hold casts no vote, and absence never creates a flag.
- **Blind spot:** a permutation of whole blocks is the same partition and raises nothing (§ 14.1).

### 5.4 The flag in the graph

- A new class `tab:ReadingDisagreement` (name to settle in the plan), a proposition at the membrane.
  It carries `prov:wasAttributedTo` the reader agent (name + version), the kind (column or row), the
  contested asserted block or blocks, **the parts** (which cells the reader puts together), and
  `prov:wasDerivedFrom` the page.
- SHACL: no `tab:ReadingDisagreement` is an `iladub:GroundedNode`, and its existence changes no
  `tab:` assertion.
- Agreement is **not** stored. It is a count, derived on demand.

### 5.5 Disposal

None in this loop (§ 14.6): no flag on the corpus has an oracle that can rule on it (§ 14.3). Every
flag is an **open flag**, counted and attributed. The open flags name the next oracle to build.

## 6. Oracles that falsify the build

- **F1, planted column swap.** Swap two column indices over k of n rows in the reader's grid
  (0 < k < n, both columns otherwise agreeing): exactly those two columns are contested, and each
  flag's parts separate the swapped cells from the rest. Restore, and the flags are gone. With
  k = n, no flag: that is § 5.3's blind spot, pinned as such.
- **F2, planted row shift.** Move one column's cells down a row over k rows: exactly the rows
  concerned are contested.
- **F3, a dropped band is silent.** Delete a band cell from the reader's grid: no flag.
- **F4, the corpus.** The seven camelot blocks of § 14.2 and no others. A different set is a
  measurement to explain, not a test to loosen.
- **F5, extra absent ⇒ bytes unchanged.** Compile the corpus without `panel` installed:
  `corpus_baseline.py verify` byte-equal against the *pre-loop* baseline.
- **F6, no flag withdraws.** The graph with the panel, minus the panel's own triples, is isomorphic
  to the graph without it, for every baseline document.
- **F7, refusal is not agreement.** Perturb one glyph's character so the bijection is incomplete:
  the page is recorded as no panel, and no flag or agreement is derived from it.

Each task's report carries a FALSIFICATION block (CLAUDE.md § Plan authoring, rule 4).

## 7. What is NOT done

- No JEPA, pdfplumber, docling, marker, pymupdf4llm or camelot-lattice reader.
- No new oracle and no disposal; open flags stay open. No fix for the iladub errors § 14.2 found.
- No consensus value, vote or confidence from agreement.
- No promotion of the 06 ag-truth to `tests/ground-truth/` (the owner's call; it changes the
  baseline).
- No OCR'd pages: glyph identity needs a text layer. A page iladub reads via `ocr` gets no panel,
  recorded as such (not as agreement).

## 8. Left to the builder

- Class and property names (§ 5.4), checked against `tab.ttl`'s existing vocabulary.
- How a reader's output becomes facts (an evidence graph per reader, as `geometry.py` does for
  ink), provided the comparison itself is SPARQL.

## 9. MEASURE before the plan

M1–M7 are measured (§§ 11–14). What remains:

- **M8, the hook seam:** a post-emission point over the asserted graph, reached once per document
  (§ 12.2 rules out `region_unshown`'s).
- **M9, existing names:** what `tab.ttl` already offers for § 5.4's class and properties.
- **M10, cost:** the panel's time per document. SPARQL over cells needs a size-bearing test
  (graincorp-stem holds 2,203 cells).

## 10. Builder check (2026-11-30): six open questions, not yet folded into §§ 5–6

A fresh reader planned from §§ 1–9 and returned six questions. Two citations were re-measured:
`vocab/ontology/tab.ttl:46-47` (a `GridColumn` is "transient evidence") and `:302-305` (a grid
cell's glyphs are those "whose centre lies inside the cell's bbox"). **This section is a set of
PROPOSITIONS to be reconciled into §§ 5–6 in a fresh session. It does not yet amend them.**

1. **iladub has no per-glyph cell membership.** It decides glyph membership by bbox centre, its own
   shipped rule. *Proposed:* the join uses iladub's existing rule on its side and the reader's own
   assignment on the other. § 5.2's ban covers new tolerances in the join, not iladub's shipped
   reading. MEASURE whether that rule is applied at the asserted-cell level, or only for
   `GridCell` evidence.
2. **Which cell a flag names.** `GridColumn`/`GridCell` are transient, so § 5.3's partition source
   and § 5.4's subject must be the **asserted** cells (`tab:LeafColumn` addressing). *Proposed:* the
   flag's subject is the asserted cell; the partition is read from asserted structure. MEASURE what
   addressing each asserted cell carries.
3. **Merges and splits generate flags automatically.** *Proposed:* a cell in a merge/split
   correspondence leaves the shared set and is recorded as `merged`/`split` only. That keeps § 5.2's
   "not a grouping disagreement by itself" true, and F1–F3's expected sets exact.
4. **What a verdict against iladub does, and which oracle can rule on grouping.** O1/O2 rule on
   band resolution, not on column/row grouping. § 5.5's first row only covers flags *on band cells*.
   **For the OWNER** (asked 2026-11-30; answer recorded below when given).
5. **Panel on/off and the baseline.** If the panel switches on by "is the extra installed", compile
   output depends on the environment. **For the OWNER** (asked 2026-11-30).
6. **pdfplumber strategy (lines / text).** An unmeasured setting is a tuned parameter. *Proposed:*
   new M6 runs both strategies through M1/M3/M4. A strategy is kept only if it is independent of
   iladub (M4) and its flags are not noise (M3). Possibly neither.

### 10.1 Owner rulings on items 4 and 5 (2026-11-30, via AskUserQuestion; recorded only here)

- **Item 4: withdraw only.** A verdict against iladub supersedes its assertion with a
  `dec:DecisionHolon`, and the cell goes back to being a proposition. Nothing replaces it: the
  reader's grouping was never grounded either.
- **Item 5: required for the baseline.** The panel runs whenever the `panel` extra is installed.
  `corpus_baseline.py` refuses to regenerate without it and records the reader versions in
  `inputs.json`. Compiles without the extra stay byte-identical to today (F5).

## 11. M1 measured (2026-11-30): exact glyph identity FAILS for camelot, at float-ulp scale

Measured in a scratch venv (camelot-py 2.2.0, the 06 spike's version; pdfplumber 0.11.10 and
pdfminer.six 20260107, `.venv`'s versions). Glyph = (char, x0, y0, x1, y1) in PDF user space,
whitespace excluded. camelot's glyphs are the `LTChar`s under each stream table's `textlines`.

| page | pdfplumber glyphs | camelot glyphs | exact-equal | max \|diff\| of the rest | nearest same-char match unique? |
|---|---|---|---|---|---|
| apple p2 | 1,620 | 1,620 | 976 (60.25%) | 9.095e-13 pt | yes: 0 hit twice, 0 runner-up within 0.01 pt |
| fed p0 | 1,917 | 1,917 | 1,917 (100%) | — | — |
| cbh-stem p0 | 7,518 | 7,518 | 7,337 (97.59%) | 1.137e-13 pt | yes |
| graincorp-stem p0 | 4,814 | 4,814 | 4,622 (96.01%) | 2.274e-13 pt | yes |

**Findings, each a correction to §§ 5.2/9:**

1. **camelot 2.x does not read through pdfminer.six.** It reads through **playa-pdf**
   (`camelot/handlers.py:15`, `utils.py:28`; `Requires: … playa-pdf …`). § 5.2's premise that
   "iladub, pdfplumber and camelot all read via pdfminer.six" is false for camelot. M2's licence
   closure must include playa-pdf.
2. **Exact float equality fails on 3 of 4 pages**, but every miss is under 1e-12 pt. That is
   floating-point arithmetic order between two parsers, about ten orders of magnitude below glyph
   spacing. The glyph sets are the same size on every page, and the nearest same-character glyph is
   a **complete bijection** with no ambiguity.
3. **camelot exposes no per-cell glyphs.** `Cell.text` is an appending string setter
   (`parsers/base.py:199-241`). The assignment unit is the **textline**, placed by camelot's own
   `utils.get_table_index`. Recovering "which cell covers glyph g" means re-applying camelot's own
   rule to `table.textlines`, which is the reader's assignment, not ours. With `split_text=False`, a
   textline spanning two columns lands whole in one cell.
4. The pdfplumber reader reads `page.chars`, which are iladub's own glyphs (`geometry.py:48-55`),
   so its glyph identity is 100% by construction. That is M4's independence concern, not M1's.

Per § 9 and the handoff, **the loop stops here for the owner.** No tolerance was added. Script:
scratchpad `m1.py`/`m1b.py` (not committed; the commands and table above are the record).

### 11.1 Owner ruling (2026-11-30, via AskUserQuestion): the join is a complete bijection

A reader's glyph corresponds to the **same-character** iladub glyph it is **mutually nearest** to,
and the page joins **only if that is a complete one-to-one matching**. Otherwise the page gets no
panel, recorded as such (not as agreement). There is no tolerance and no tuned constant; the
completeness requirement is the oracle. Exact equality is the special case (fed p0). Measured
against this rule: complete on all four 06 pages (§ 11, 15,869 glyphs).

### 11.2 camelot's cell assignment is recoverable exactly (measured 2026-11-30)

Re-applying camelot's own `utils.get_table_index` to each table's `textlines` (in camelot's
reading order) reproduces `table.df` exactly. Across all 7 stream tables on the four 06 pages,
**0 cells differ**, and no textline was placed in more than one cell. `table.textlines` is
page-wide, shared across tables: lines outside a table return (-1, -1). So "camelot cell c' covers
glyph g" = g is an `LTChar` of a textline camelot places in c'. That is the reader's own rule.

## 12. M2 and the § 10 items 1–2 measured (2026-11-30)

### 12.1 M2, licences (subagent-measured in the scratch venv; dist-info METADATA + bundled LICENSE files)

- **pdfplumber 0.11.10:** the whole closure is MIT/BSD/Apache (pdfminer.six, pypdfium2 + its
  bundled PDFium licences, Pillow, charset-normalizer, cryptography, cffi, pycparser). No copyleft,
  nothing undeclared.
- **camelot-py 2.2.0 (MIT), playa-pdf 1.1.0 (MIT):** Ghostscript is never loaded by stream. But
  `camelot/core.py:18` imports `cv2` at top level, so `import camelot` loads
  **opencv-python-headless 5.1.0.95** (Apache-2.0), whose wheel **bundles FFmpeg under LGPL**
  (`LICENSE-3RD-PARTY.txt`; `cv2/.dylibs/` holds libavcodec/libavformat/…, dynamically linked per
  `otool -L`). Stream never calls cv2. numpy's libgfortran carries the GCC runtime exception.

**Owner ruling (2026-11-30, via AskUserQuestion): accept LGPL with dynamic linking.**
camelot-stream stays in the optional `panel` extra. The licence rule is amended from "no copyleft"
to: **no AGPL/GPL anywhere in the closure; LGPL allowed only when dynamically linked, unmodified,
never vendored, and in an optional extra.** The code stays Apache-2.0. § 3 and § 9 M2 are to be
amended accordingly.

### 12.2 § 10 items 1–2: how asserted cells are addressed (subagent-measured; citations are its, not re-measured here)

- **No asserted cell keeps its member words or chars**, in the graph or in Python past emission.
  The 2-D centre-in-bbox rule (`rowzero.py:89`) feeds only transient `tab:cellGlyphFont`
  evidence. Asserted cells use a **1-D x-centre rule**: `column_of((w.x0+w.x1)/2, b)`
  (`regions.py:58-71`, `cells.py:196-198`, `holon.py:816`). DataGrids re-place ink runs by run
  centre in `_place_for_emit` (`datagrid.py:854-872`), keeping `(text, x0, x1)` only. `Word`
  (`geometry.py:25-31`) keeps no chars.
- **Every asserted cell carries `tab:hasBBox`** (`holon.py:124`, `:829-835`; `datagrid.py:777-783`),
  and `prov:wasDerivedFrom #p{page}-{int(x0)}-{int(top)}`.
- **Same column / same row is answerable from asserted triples alone:** a shared `tab:atColumn`
  IRI and a shared `tab:atRow` IRI, on both paths. The precedents are `denormalization.py:235-236`
  and `recipe.py:81-82`. Holon tables: `tab:LeafColumn`/`tab:LeafRow`, with no ordinal triple.
  DataGrids: `tab:GridColumn` (`tab:colIndex`, asserted here despite `tab.ttl:46-47`; see
  `tab.ttl:96-103`) and `tab:LeafRow` (`tab:rowIndex`).
- **The hook seam is NOT `region_unshown`'s.** That call (`compile.py:652`, in `page_bands`,
  `:469`) runs before any table or graph exists, is gated by `baml_reader_available()` (`:617`),
  and `page_bands` runs 2–3 times per document (`:1224` comment). The panel needs a
  post-emission seam over the asserted graph. Still to MEASURE.

**Consequence for § 10 item 1 (a proposition for the fold):** the join's iladub side cannot be
"iladub's own glyph assignment", because none is stored. A glyph → asserted-cell mapping must be
derived from an asserted cell's `tab:hasBBox` plus the shipped 1-D x-centre rule, which is a
re-derivation of iladub's reading. Whether that is exact, i.e. whether it reproduces each asserted
cell's `tab:cellText`, is a **new MEASURE (M7)**, analogous to § 11.2's 0-mismatch check for
camelot.

## 13. M7 measured (2026-11-30): re-deriving cell glyphs from `tab:hasBBox` is NOT exact on 2 of 4 pages

For each asserted cell with a `tab:hasBBox` on the page (`compile_document`, then
`rep.graph`), the re-derived glyphs are the page's non-whitespace pdfplumber chars whose centre lies
in the bbox (closed). They are compared with `tab:cellText` (or `tab:unshownText` when the cell was
emptied), whitespace stripped, both in reading order and as a multiset. Script: scratchpad `m7.py`
(not committed).

| page | cells | exact | mismatch | glyphs in >1 cell |
|---|---|---|---|---|
| apple p2 | 90 | 84 | 6 | 0 |
| fed p0 | 205 | 205 | 0 | 0 |
| cbh-stem p0 | 878 | 878 | 0 | 0 |
| graincorp-stem p0 | 637 | 603 | 34 | 12 |

Each mismatch class has one cause, and neither is the x-centre rule:

1. **apple, 6 DataGrid cells: the bbox covers a glyph the text omits.** Each is `$NN,NNN` re-derived
   against `NN,NNN`. `datagrid.absorb_unit_markers` (`datagrid.py:160-163`) folds a lone currency
   glyph into its neighbour's run as `Run(r.x0, nxt.x1, nxt.text)`: the extent keeps the `$`, the
   text drops it. On this path the `$` is carried by no triple that was checked here.
2. **graincorp, 34 cells: a wrong `tab:onPage`.** All are hierarchical-header `LabelCell`s
   (`holon.py:765-780`, `-hl{idx}`), 17 on page 1 and 17 on page 2, each carrying `tab:onPage 0`.
   Read on their real page, the same bboxes give the right text (checked on three: `Port`,
   `DateofGrainLoadingCommencement`, `Total`, on pages 1 and 2). Read on page 0, they give `''` or
   `SHIPPFriday,`. Cause, from reading, not measured by falsification: `Word.page` defaults to 0
   (`geometry.py:31`), and two constructors build `Word`s without passing it (`geometry.py:357`,
   `:498`). `cells._cell_from` (`cells.py:101`) falls back to its `page` argument only when the
   attribute is absent, so the 0 default always wins. The 12 multiply-claimed glyphs on graincorp
   p0 are presumably these wrong-page cells landing on page-0 ink. That is unmeasured.

**Consequence.** M7 holds only where neither cause applies. Cause 2 is a provenance-to-the-page
defect (CLAUDE.md core principle 6) that exists apart from the panel. Cause 1 is a carriage question
about the absorbed unit marker. Per the handoff, both go to the owner before any fold. No tolerance
was added.

### 13.1 Owner rulings (2026-11-30, in chat, accepting the recommendations)

- **Cause 2 (wrong `tab:onPage`) is fixed first, in its own PR: #393** (`fix/word-page-carried`).
  `rule_aware_lines` now requires `page`, and the weld keeps its words' page. Measured after the
  fix, graincorp p0 has 0 mismatches and 0 multiply-claimed glyphs, so the 12 were the wrong-page
  cells. Blast radius: graincorp-stem only, −3,296 triples. These were phantom page-0 RuleSpans
  that the p1/p2 page graphs minted (see the PR).
- **Cause 1 (absorbed unit marker): exact or refused.** The iladub side of the join takes a cell
  only if re-deriving its glyphs from `tab:hasBBox` reproduces its text exactly. A cell that fails
  gets no panel and is recorded as such, not as agreement. No exception rule. On the four 06 pages,
  that refuses apple's 6 `$` DataGrid cells.

## 14. M3, M4, M5 and M6 measured (2026-12-02), and § 5.3's definition refuted

All eleven baseline documents were compiled serially from PR #393's tree (`e621b84c`), offline. The
readers ran in the § 11 scratch venv. The join is § 11.1 on the reader side and § 13.1 on iladub's
(glyph centre in `tab:hasBBox`; non-whitespace character **multiset** equal to the text; a glyph
claimed by two cells refuses both). Scripts: scratchpad `dump.py`, `readers.py`, `m3b.py` (not
committed; this section is the record). Multiset rather than reading order, because M7's
reading-order sort rounds `top`, which is a tolerance.

**iladub side:** 9,382 cells, 9,374 admitted, 8 refused (apple 6, bfs 2). **camelot side:** the
bijection completes on every page with a table except arxiv p3 (2,106 of 2,107), which gets no panel.

### 14.1 The definition in § 5.3 flags the wrong cells

The relation is symmetric: moving c away from d flags d too. So F1's "exactly the swapped cells"
cannot hold. **Positive control:** swapping camelot's two fullest columns on three mid-table rows of
each table flags 49 cbh cells where a greedy matching finds 9 displaced (fed: 425 against 65), and a
row shift is caught on all four documents tried. The instrument therefore sees disagreements, and
the per-cell count measures column height, not error. Saying *which* cell moved needs the majority
of its column, which is a vote (§ 2 non-goal). A swap over every row of both columns, header
included, is the same partition and is invisible to this comparison by construction.

### 14.2 M3 and M4: flags over the corpus

"Cells" is § 5.3's count; "blocks" is the number of contested iladub columns or rows (split across
reader blocks) plus reader blocks joining several of iladub's.

| reader | shared cells | split / merged (excluded) | cells flagged | blocks | documents |
|---|---|---|---|---|---|
| camelot-stream | 9,098 | 126 / 818 | 92 | 7 | cbh, fed, ons, arxiv |
| pdfplumber lines | 4,036 | 9 / 3,734 | 350 | 11 | caltrain, who-covid |
| pdfplumber text | 7,377 | 1,519 / 466 | 157 | 8 | cbh, ons, arxiv, who-covid |

**M3 passes:** no reader is near the thousands. Adjudicated (the page was rendered for ons p8; the
rest are read from the flag listing and have no publisher truth):

| locus | reader | who is wrong |
|---|---|---|
| ons p7 and p8, stub column | camelot, pdfplumber text | **iladub.** Year and Month are two columns on the page; iladub asserts one, and holds `2024 Dec` as one cell. Two blocks |
| arxiv p10, `ttable13` | camelot, pdfplumber text | **iladub.** A table asserted over a bibliography entry. Two blocks |
| cbh `table10` WHEAT and TOTAL headers | camelot (TOTAL: text too) | camelot. The header lands one column right of its 4 values. 2 × 4 = 06's eight H_COL_ERRORs: **F4 holds** |
| fed p8, stub | camelot | camelot, probably: an indented label split off |
| caltrain "Train No." (4 pages) | lines | pdfplumber, probably: the corner header has its own ruled box |
| who-covid p2 (7 columns, alternating rows) | lines | pdfplumber: rows alternate between two column indices |
| who-covid p2 Deaths header | text | pdfplumber, probably |

**M4/M6:** iladub ↔ pdfplumber flags are not zero, but every locus where iladub is wrong is already
found by camelot, and the lines strategy finds none. **No pdfplumber strategy adds a locus.**

### 14.3 M5: which flags an existing oracle can dispose

**None, on the evidence so far.** No flagged locus is a band or section caption, so O1/O2 have no
subject. Whether `oracle.round_trip` can rule on one column was **not** measured. An ons column
conflation would have to round-trip wrongly to be caught, and it did not stop the compile.
§ 10.1's withdraw-only machinery would ship with no customer.

### 14.4 What asserted header cells carry

A `tab:LabelCell` has no `tab:atColumn`/`tab:atRow` (apple 93 of 93, who-wfa 118 of 118). It
reaches its column through `tab:HeaderNode` (`tab:hasLabel`, `tab:coversColumn`/`tab:coversRow`).
§ 12.2's "both paths" claim holds for entry cells only. The runs above place a header in a block
when its node covers exactly one; a spanning header votes in none.

### 14.5 For the owner

1. **Flag unit:** one flag per contested block and reader, carrying the parts, instead of per cell.
2. **Drop pdfplumber** from the panel (the owner named both readers on 2026-11-30).
3. **Disposal:** ship flags as open propositions only, and build withdrawal when an oracle exists.

**Unverified:** "probably" rows above; whether ons p7's conflation shows on the rendered page;
"MISSED" errors, i.e. iladub grouping errors no reader flags (no truth for most documents), so
this measures precision of pointing and says nothing about recall. Split/merged cells were excluded
as § 10 item 3 proposes, and 818 camelot merges (737 on fed) may hide real disagreement.

### 14.6 Owner rulings on § 14.5 (2026-12-02, via AskUserQuestion)

1. The flag names the **contested block**.
2. The panel is **camelot-stream only**; both pdfplumber strategies are dropped.
3. This loop ships **open flags only**. § 10.1's withdrawal waits for an oracle with a customer.
4. PR #393 is merged to `main`.

## 15. Adversarial review, and M8–M10 measured (2026-12-02)

An independent reviewer attacked §§ 1–9 (4 single-document compiles, 2 simulations); findings marked
(R) are its own and were not re-run here. The resolutions are this session's and are recorded only here. The plan
cites § 15 wherever it overrides.

### 15.1 Measurements

- **M8, the seam exists.** In `document.compile_document`, after
  `graph += interpret.run(STACKED_GRIDS_RQ, graph)` and before its `_seal` call. The function has
  one `return DocumentReport`, and the adoption loop has finished. `compile_tables` is reached up to
  three ways per document (R) and must not carry the hook.
- **M9, no reusable name.** A grep of `tab.ttl` for disagree/contest/alternative/reading finds no
  class for a second reader's reading. `tab:licenceRefused` is the precedent for recording a
  refusal rather than dropping it.
- **M10, cheap if the query aggregates.** camelot 2.2.0 under Python 3.12 gives output equal to the
  3.13 dumps on 11 of 11 documents, at 1.8 s or less per document plus a 0.8 s import. In a SPARQL
  prototype (`GROUP BY` block, `HAVING COUNT(DISTINCT reader block) > 1`), each query takes 0.4 s or
  less on every document; graincorp-stem has 4,330 observations. A **self-join form takes 74.6 s**
  there. The size-bearing test must refuse the self-join.
- **The scope of "one-to-one" decides F4.** camelot's tables on one page **overlap**: 382 fed, 247
  who-covid, 29 cbh and 2 arxiv cells lie in more than one. Judged page-wide, the corpus yields
  **4** blocks (cbh and fed lost). Judged per reader table, it yields **7**, § 14.2's set.

### 15.2 Resolutions that override §§ 5–6

1. **One-to-one is judged within one reader table** (§ 5.2), not page-wide. (The reviewer proposed
   page-wide; 15.1 refutes it.) Within that table a reader cell meeting cells of two iladub tables
   is `merged`.
2. **A shared cell has equal glyph sets** (§ 5.2), not "shares a glyph". Otherwise a reader that
   splits a cell in two and drops one piece turns absence into a flag (R). Measured: the same 7
   blocks; 4 cells leave the comparison (bfs 1, who-wfa 3).
3. **The counting unit** (§ 5.3): a *split* is one (iladub block, reader table); a *joined* is one
   (reader block, iladub table), naming every iladub block it joins. F4's seven are 6 splits and 1
   join: splits cbh `table10-c1`, `table10-c6`; fed `p8-datagrid-c0`; ons `p7-datagrid-c0`,
   `p8-datagrid-c0`; arxiv `p10#ttable13-r1`; join arxiv `p10#ttable13` reader column 0.
4. **F1**: a k-of-n swap yields two splits and two joins; the *union* of the blocks they name is
   exactly the two columns. Both columns are filled on at least one swapped and one unswapped row.
   Silence needs every voting row swapped, header included.
5. **F2**: the shifted run must end on an empty destination or past the last row. Landing on an
   occupied cell merges and excludes both, and for k = 1 that yields **nothing** (R): pinned as a blind
   spot. The test states its expected rows explicitly.
6. **F3**: the deleted cell must be one-to-one before deletion, and is paired with the
   split-then-drop plant of item 2.
7. **F5** cannot use `verify`, which compares `inputs.json` too (R). It runs
   `corpus_verdict_snapshot.py --pdf` per document without the extra, against the eleven document
   files at the base commit.
8. **F6** compares two live compiles (a snapshot holds only a hash). The panel's triples are those
   reachable under one IRI prefix, fixed in the plan.
9. **Carrier of "recorded"** (§ 5.2): per page, one no-panel record in the graph, with its reason.
   Refused, split and merged cells are *counts* on that page's record, not per-cell triples.
10. **SHACL** (§ 5.4): "changes no assertion" is F6 only, since no shape compares two graphs. The
    flag is never typed `iladub:CandidateConcept`, which would move `etkl:membraneHealth` (R).
    "Never a GroundedNode" ships with a planted negative.
11. **The shape must run.** `_legs_for_document` runs the tab leg only on `recognized` or
    `section_facts`. The plan makes a document with panel triples open the leg that holds the shape,
    and re-measures the cost (R74's note: 41 s on the stem).
12. **Asserted cell**: the object of `tab:hasCell` or `tab:hasDataCell`, with `tab:hasBBox` and
    `tab:onPage`. cbh's 5 `tab:PrintedTotal` have neither link, and are out (873, not 878).
13. **A reader failure is no panel**, never an aborted compile: raising, no table, or an incomplete
    bijection.
14. **camelot-py and playa-pdf are pinned exactly**, because § 11.2 calls camelot internals.
15. **§ 5.1**: deriving shared/split/merged is AXIOM, closed within one reader table.
16. **Blind spots** (§ 5.3), added: a column error among row labels, which have no column block
    (76 of apple's 93 labels) (R); and item 5's.

### 15.3 For the owner, and unverified

- **`panel` + `ocr` in one environment** (R): `ocr`'s rapidocr needs `opencv-python` and camelot
  needs `opencv-python-headless`; both ship `cv2`. Untested together. The baseline needs `panel`,
  so this decides whether the maintainer's `.venv` can regenerate. MEASURE in the plan's first task.
- **CI blast radius**: 52 test files without `mark.corpus` call a compile entry point (R). Which
  pins move when CI installs the extra was counted, not run.
- The prototype read the 2026-12-02 dumps of `e621b84c`, not a fresh compile. Its scripts
  (`m10.py`, `m10b.py`, `m10c.py`) are uncommitted scratch.

## 16. Execution (2026-12-02)

Eight commits, `b08d7439`..`6598b7bf`, then the baseline. Each task was reviewed separately, and
the whole branch once. No review left a Critical or Important finding open.

### 16.1 Results

- **F4:** across the eleven documents the flags are exactly § 15.2 item 3's, 6 splits and 1 join.
- **F5:** in a venv without the panel's three distributions, 11 of 11 snapshots are byte-equal to
  `47517fef`'s, run at `b691209e`. Later commits touch no compile input.
- **F6:** on 11 of 11 documents the panel's triples are the only difference. F6 compares ground triples plus the multiset of each blank node's
  triples, because rdflib's `isomorphic` had not finished. The test asserts the premise (no blank
  node links to another).
- Asserted cells: 9,382. Refused: apple 6, bfs 2, none elsewhere; cbh compares 873.
- Splits and merges: 119 and 565 distinct cells, against § 14.2's 126 and 818. The units differ: § 14.2
  counts (cell, reader table) incidences. Whether that is the whole difference was not re-run (R361).
- **Cost:** the panel takes 7.1 s on graincorp-stem (8.9 s in an earlier run), 6.5 s on caltrain and
  5.0 s on fed, and 1.5–4.7 s on the others. The dec leg is unchanged at about 2 s on the stem.
- **CI pins:** one pin moved, by exactly 8 panel triples.
- **Baseline:** regenerated; each of the eleven snapshots moves in `graph_triples` and `graph_sha256`
  only, gaining 8 (graincorp-capacity) to 126 (ons) triples. Every score is unchanged.

### 16.2 Deviations and corrections

1. **§ 11.2 is wrong on "(-1, -1)".** camelot 2.2.0 returns `[]` or `(row, -1)`. Any -1 is outside.
2. **A tied nearest glyph refuses the page**, since the result would otherwise depend on list order.
3. **§ 14's "every page with a table except arxiv p3" is imprecise.** arxiv p3 and p12–p14
   (zero-based) are incomplete bijections but hold no asserted cell, so no record is minted. No record
   in the corpus carries a no-panel reason. The plan's arxiv p3 test was replaced by the reader's own
   result on that page plus arxiv's exact record pages.
4. **A third query**, `reading-observations.rq`, derives the shared-cell observations once; they are
   transient. The plan had two queries, with the rule pasted four times.
5. **A split's IRI also hashes its iladub table.** Otherwise a block in two tables would mint one flag
   that the membrane refuses, and a flag may not change a verdict.
6. Seven of the eight panel rows left the vacuity registry. `JoinDisagreementShape` stays: the only
   join is in a held-out document.

### 16.3 Left as is

- A block IRI used as both column and row would give one flag two axes, and be refused. No known
  producer mints one.
- A flagless page record does not name its reader. A second reader would need it.
- `release.yml` installs without the panel, so the panel tests skip there.
- `read_page` is guarded; a malformed asserted cell (no bbox coordinates, non-integer page) raises
  out of the compile. The review judged it a producer bug.
- The corpus test edited in `6598b7bf` ran on saved graphs; its full run on real compiles (17 passed)
  was on the commit before it.
