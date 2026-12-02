**Serves:** maintenance — loop A of the owner's ruled sequence C → A → B (2026-11-30): a panel of
independent readers whose disagreement flags a cell for the oracles.

# The reader panel: where independent readers disagree about a cell (design, 2026-11-30)

**Doc impact:** none — design draft; nothing reaches the site until a release.

**Status:** DRAFT. Written in a fresh session, inside the originating floor. Every claim about
existing code carries its measurement; § 9 lists what is still to MEASURE before the plan.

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

1. Within the compile, run each panel reader on every page that holds a table iladub has asserted.
2. Join each reader's cells to iladub's cells by **glyph identity on the page** (the shared text
   layer), never by header text.
3. For each iladub cell, decide per reader whether that reader **groups it the same way**: the same
   column-mates and the same row-mates, among cells both readers hold.
4. Record each disagreement in the graph as a **proposition**: which reader, which cell, which kind
   (column or row), and which cells it groups differently.
5. Route each flag to the oracles that can dispose it. Where one rules against iladub's reading,
   that ruling is a `dec:DecisionHolon`, and only that ruling withdraws iladub's assertion.

**Non-goals**

- No new reader beyond **pdfplumber's table finder and camelot-stream** (owner ruling, 2026-11-30:
  MIT readers only). docling, marker, pymupdf4llm and camelot-lattice stay out.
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

- **Licences.** The code is Apache-2.0. The readers must be MIT/BSD/Apache, *including their
  transitive dependencies*: camelot-lattice pulls in Ghostscript (AGPL) and PyPI `ghostscript`
  (GPL-3.0+), which is why lattice is excluded. The installed set goes in a new optional extra
  (`panel`), never in `dependencies`. **MEASURE** camelot-stream's transitive closure (§ 9 M2).
- **Corpus baseline.** `src/` and `pyproject.toml` are compile inputs, so the PR carries a
  regenerated `tests/corpus-baseline/` (CLAUDE.md § Corpus baseline). The regenerate runs **with**
  the `panel` extra installed, and `inputs.json` records the reader versions.
- **CI.** CI never sees the corpus. Unit tests run on synthetic PDFs built with reportlab (as the
  `demo` extra already does). Tests needing camelot use `importorskip`, and the CI install line
  gains the extra so they don't skip into a phantom green (the trap recorded in `pyproject.toml`'s
  `etkl` extra comment).
- **Source ownership.** Everything new lives in `tab:`/`etkl:`/`dec:` (owned). No HGA term is a
  subject.

## 4. Approaches (decided 2026-11-30)

1. **Compare grouping, joined by glyph identity. CHOSEN by the owner.** All three readers read the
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
| running a reader on a page; reading its cell grid and each cell's glyphs | PROCEDURAL | raw extraction, source → typed facts; the same class `geometry.py` names |
| glyph identity (§ 5.2) | PROCEDURAL | exact equality on what the text layer reports; no tolerance (if M1 refutes exact equality, the design stops; see § 9) |
| "does reader R group cell c as iladub does?" | AXIOM, SPARQL `SELECT`/`CONSTRUCT`, open world | derived only from present co-membership evidence; holon-scoped `NOT EXISTS` over the cells both hold |
| the flag's shape | AXIOM, SHACL | a flag has exactly one reader, one cell and one kind, and is never a `GroundedNode` |
| disposal | the existing oracles' own classes | O1 is AXIOM; O2 is PROCEDURAL; the round-trip/tiling oracles are what they are today |

There is no NEURAL part, so there's no new worker and no oracle owed.

### 5.2 The join: glyph identity

- A **glyph** is a character the text layer reports, identified by (page, the character, and its
  exact `x0, top, x1, bottom` as the PDF library reports them). iladub, pdfplumber and camelot all
  read via pdfminer.six, so the same glyph should carry the same numbers. **That is a proposition,
  and M1 tests it first.**
- A reader **holds** cell c' if c' is a cell in its output. c' **covers** a glyph if the reader
  assigns that glyph to c' (the reader's own text assignment, not a geometric containment test of
  ours).
- iladub cell c and reader cell c' **correspond** if they cover at least one common glyph. One
  iladub cell can correspond to several reader cells (the reader split it) or share one with
  another iladub cell (the reader merged them). Both are recorded as `split`/`merged` facts, and
  neither is a grouping disagreement by itself.

### 5.3 The comparison: same column-mates, same row-mates

For iladub's table T and reader R, restricted to the cells of T that have a corresponding cell in
R (the **shared cells**):

- iladub's column partition of the shared cells is from `tab:` (cells sharing a `GridColumn`); R's
  is from its own column index.
- **Column disagreement on c:** there is a shared cell d such that iladub puts c and d in one
  column and R puts them in different columns, or the reverse. Rows are the same, with row
  partitions.
- The flag names c, R, the kind, and **the witnesses** (the cells d). The witnesses make the flag
  checkable by a human and by the oracle.

A cell R doesn't hold casts no vote, and absence never creates a flag (open world, § 7). So CBH's
dropped bands produce no flags, and also no confirmations.

### 5.4 The flag in the graph

- A new class `tab:ReadingDisagreement` (name to settle in the plan), a proposition at the membrane.
  It carries `prov:wasAttributedTo` the reader agent (name + version), the cell, the kind, the
  witnesses, and `prov:wasDerivedFrom` the page.
- SHACL: no `tab:ReadingDisagreement` is a `iladub:GroundedNode`. Its existence changes no
  `tab:` assertion.
- Agreement is **not** stored per cell. It is a count, derived on demand, never a label (it would
  otherwise be a stored projection, which `risk:` already forbids by the same reasoning).

### 5.5 Routing and disposal

| flag on | oracle | if the oracle rules against iladub | if it rules for iladub, or abstains |
|---|---|---|---|
| a band / section-caption cell C already resolved | O1 (sibling isomorphism), O2 (UN/LOCODE) | a `dec:DecisionHolon` supersedes C's resolution | flag stays, linked to the decision that upheld iladub |
| a body or header cell in a grid with a round-trip recipe | `oracle.round_trip` (`src/iladub/etkl/oracle.py:64`) | **MEASURE M5** whether round-trip can rule on a single cell's column; if not, it can't dispose | open flag |
| anything else | none | — | **open flag**, counted |

Withdrawing an assertion is a superseding `dec:DecisionHolon`, the same mechanism loop B used for a
superseded firing (`specs/2026-10-29-a-superseded-firing-disposed-by-truth-design.md`). It never
deletes a triple.

**This table is the honest weak point.** 06 shows the panel can point. Whether the repo's existing
oracles can rule on most of what it points at is unknown until M5. If most flags stay open, the
loop still ships its capability: a counted, attributed list of where reading is contested, which
is what B will join. But the open-flag count becomes the next loop's target: *the oracle is the
thing to build*.

## 6. Oracles that falsify the build

- **F1, planted column swap.** Build a synthetic PDF, then plant in one reader's grid a swap of two
  column indices over k rows. Exactly the swapped cells are flagged `column`, with each other as
  witnesses. Restore, and the flag count returns to baseline. (06 § 4's falsification, at the
  compile.)
- **F2, planted row shift.** The same for a row shift. `row` flags on exactly the shifted cells.
- **F3, a dropped band is silent.** Delete a band cell from a reader's grid: no flag, no
  confirmation.
- **F4, the corpus count against 06.** On the four 06 pages, every panel flag that 06's
  header-anchored scorer marks as a real reader error (camelot-stream cbh 8 H_COL_ERROR, § 0.4) is
  flagged. **A proposition:** the two instruments differ, so a miss is a measurement to explain, not
  a test to loosen.
- **F5, extra absent ⇒ bytes unchanged.** Compile the corpus without `panel` installed:
  `corpus_baseline.py verify` byte-equal against the *pre-loop* baseline.
- **F6, no flag withdraws.** Every withdrawn assertion has a superseding `dec:DecisionHolon` whose
  `prov:used` includes an oracle verdict, by SHACL.

Each task's report carries a FALSIFICATION block (CLAUDE.md § Plan authoring, rule 4).

## 7. What is NOT done

- No JEPA, docling, marker, pymupdf4llm or camelot-lattice reader.
- No new oracle; open flags stay open.
- No consensus value, vote or confidence from agreement.
- No promotion of the 06 ag-truth to `tests/ground-truth/` (the owner's call; it changes the
  baseline).
- No OCR'd pages: glyph identity needs a text layer. A page iladub reads via `ocr` gets no panel,
  recorded as such (not as agreement).

## 8. Left to the builder

- Class and property names (§ 5.4), checked against `tab.ttl`'s existing vocabulary.
- How a reader's output becomes facts (an evidence graph per reader, as `geometry.py` does for
  ink), provided the comparison itself is SPARQL.
- The hook point in `compile.py` (`region_unshown` is called there; MEASURE the right seam).

## 9. MEASURE before the plan (each can stop the loop)

- **M1, glyph identity holds.** On the four 06 pages, the fraction of each reader's cell glyphs
  that match an iladub glyph exactly on (char, x0, top, x1, bottom). Under 100% means the readers
  don't share coordinates, and approach 1 needs a different join. **Stop and return to the owner;
  do not add a tolerance.** camelot-stream reports text per cell, not per glyph: measure whether its
  `Cell` objects expose the underlying `LTChar`s; if not, M1 fails for camelot by construction.
- **M2, licences.** The full transitive closure of `camelot-py` (stream only) and of pdfplumber's
  table finder (already a dependency of `etkl`). Any copyleft dependency stops that reader.
- **M3, the flag count on the corpus.** Flags per document across all 11 baseline documents, by
  reader and kind. If the count is in the thousands, the flags are noise and the design is wrong.
- **M4, independence from iladub.** iladub reads pdfplumber's chars, and the pdfplumber reader runs
  pdfplumber's table finder on the same chars. Measure whether iladub ↔ pdfplumber flags are
  near-zero everywhere. If they are, that reader is not independent of iladub and adds nothing.
  06 found pdfplumber-lines ≡ camelot-lattice on cbh (J 1.0).
- **M5, which flags can be disposed.** Of M3's flags, how many fall in a row of § 5.5 that has an
  oracle able to rule on that one cell.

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
