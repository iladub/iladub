**Serves:** maintenance — loop A (reader panel) of the owner's C → A → B sequence.

# Reader Panel Implementation Plan

**Doc impact:** increment — a new optional extra and new tab: terms, queued for the next release.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (- [ ]) syntax for tracking.

**Goal:** Inside the compile, record every column or row block where camelot-stream's grouping contests iladub's, as an open proposition that changes nothing else.

**Architecture:** A PROCEDURAL module extracts glyph-count facts from the reader and from the asserted graph into a transient evidence graph. Two CONSTRUCT queries derive the flags and the page counts from them. A SHACL file on the dec leg holds the flag's shape. compile_document calls it once, before _seal.

**Tech Stack:** Python ≥ 3.11, pdfplumber, rdflib, SHACL (rudof/pySHACL), camelot-py 2.2.0 (optional extra).

**Spec:** docs/superpowers/specs/2026-11-30-reader-panel-design.md. § 15 overrides §§ 5–6 and 9. Written below as "spec § n".

**Approved by the owner 2026-12-02; execution method: subagent-driven.**

Author: François Rosselet. Licence: CC-BY-4.0.

## Global Constraints

- CLAUDE.md § 8 gate, classified in spec § 5.1 with § 15.2 item 15. No NEURAL part. No tolerance, ratio or tuned constant in the join.
- Extra absent ⇒ compile bytes unchanged (spec § 6 F5). The base commit for every "before" is 47517fef.
- No flag withdraws, demotes, confirms or raises a confidence (spec § 2 anti-goals). Agreement is never stored.
- No HGA term appears anywhere in this loop's files.
- Every task report carries a FALSIFICATION block (CLAUDE.md § Plan authoring, rule 4).
- Corpus compiles run serially, never beside pytest. The regenerate happens once, in Task 6; after it no compile input may change.
- One PR (#392) carries spec, plan and execution.

## Measured for this plan (2026-12-02)

**M11, panel + ocr in one environment (closes spec § 15.3's first item).** A scratch Python 3.12 venv, built from .venv's pip freeze (opencv-python 5.0.0.93, rapidocr 3.9.2), then camelot-py==2.2.0 added. OCR of page 0 of apple and cbh at scale 2:

| state | cv2 loaded | apple lines, hash | cbh lines, hash |
|---|---|---|---|
| before camelot | 5.0.0 | 188, 5225c86c3bf3 | 899, 068a94838564 |
| pip install camelot-py==2.2.0 (pulls headless 5.1.0.95) | 5.1.0 | **189, 5228def60b44** | 899, **ca0a443a6612** |
| same, repeated | 5.1.0 | 189, 5228def60b44 | 899, ca0a443a6612 |
| then opencv-python-headless==5.0.0.93 | 5.0.0 | 188, 5225c86c3bf3 | 899, 068a94838564 |

So the two extras run together (pip check clean, both import and read), **but an unpinned headless OpenCV silently changes OCR's reading.** The panel extra pins it to 5.0.0.93. camelot reads cbh p0 identically under both (3 tables: 8×5, 74×20, 7×11). Both OpenCV wheels write the same cv2 directory, so install order still decides when the versions differ: the pin is what makes the order irrelevant.

**M12.** No baseline document has a page without a text layer (pdfplumber extract_words, all 11 documents), so OCR cannot move the baseline. who-wfa's three pages have rotation 90; every other page is unrotated with cropbox = mediabox. The spec § 14 runs compared PDF user-space y0/y1 on both sides, and completed on who-wfa.

**M13, the seam.** src/iladub/etkl/document.py: graph += interpret.run(STACKED_GRIDS_RQ, graph), then _seal(graph, _legs_for_document(recognized, section_facts), validate_shapes), then the only return DocumentReport.

**M14, which leg (decides spec § 15.2 item 11).** _legs_for_document returns the dec leg unconditionally and the tab leg only on recognized or section_facts. The shape therefore goes on the **dec** leg, in its own file. It always runs, and the tab leg's gate is untouched. The legs tuple is pinned at tests/etkl/test_compile_membrane_shapes.py:71.

**Design note (a consequence of spec § 15.2 items 1–2, not a new rule).** Admitted iladub cells are glyph-disjoint (spec § 5.2 refuses shared glyphs), and this plan refuses a reader table whose cells overlap. Under those two facts, "equal glyph sets" implies one-to-one within the reader table, and equality is three equal counts: common = reader size = asserted size. So the evidence needs counts, not glyph triples.

## Review Focus

1. **camelot present but unimportable or raising** (missing system library): the compile completes, the page is recorded as reader-failed. Task 3.
2. **A page whose table was read by OCR** (no text layer): recorded as no-text-layer, no flag. Task 3.
3. **Overprinted glyphs** (one character drawn twice at one place, as fake bold): the bijection is incomplete, so no panel and no partial comparison. Task 2.
4. **A document with no asserted table:** no panel triple at all, and the reader is never started. Task 3.
5. **Compiling the same document twice in one process:** isomorphic graphs, so flag IRIs are deterministic. Task 5.

## File structure

| file | responsibility |
|---|---|
| src/iladub/etkl/panel.py (create) | PROCEDURAL extraction: reader grid, bijection, admitted cells, evidence; run_panel |
| vocab/ontology/tab-panel.ttl (create) | the owned terms |
| vocab/queries/reading-disagreements.rq, reading-panel-counts.rq (create) | AXIOM derivations |
| vocab/shapes/reading-panel-shapes.ttl (create) | the membrane |
| src/iladub/etkl/document.py, compile.py (modify) | the one call; _DEC_SHAPE_FILES |
| pyproject.toml, .github/workflows/ci.yml, scripts/corpus_baseline.py (modify) | extra, CI install, baseline refusal |
| tests/etkl/test_panel_extract.py, test_panel_queries.py, test_panel_shapes.py, test_panel_compile.py, tests/test_corpus_panel.py (create) | oracles |

---

### Task 1: The extra, CI and the baseline's refusal

**Files:** Modify pyproject.toml, .github/workflows/ci.yml (the test job's install line), scripts/corpus_baseline.py. Test: the existing baseline-script test file (git grep corpus_baseline -- tests).

**Produces:** extra panel = camelot-py==2.2.0, playa-pdf==1.1.0, opencv-python-headless==5.0.0.93, with a comment citing M11 for the third. DISTRIBUTIONS gains the three names. _refusals() gains one line when camelot-py is not installed.

- [ ] **Step 1: Failing tests.**
  - test_the_panel_extra_pins_exactly: the parsed pyproject extra equals those three strings.
  - test_regenerate_refuses_without_camelot: with metadata.version patched to raise PackageNotFoundError for camelot-py, some line of _refusals() contains "camelot-py".
  - test_ci_installs_the_panel_extra: the test job's install line contains "panel".
- [ ] **Step 2:** Run them; expect three failures.
- [ ] **Step 3:** Implement. Install: .venv/bin/pip install -e ".[panel]".
- [ ] **Step 4:** Run; expect pass. Also run .venv/bin/pip check (clean) and print cv2.__version__ (5.0.0).
- [ ] **Step 5:** Commit: "build: panel extra, pinned; baseline refuses without it".

**Measure:** _refusals() also gates verify(). The existing tests of both must still pass in an environment without camelot.

### Task 2: Reader facts and the join

**Files:** Create src/iladub/etkl/panel.py. Test: tests/etkl/test_panel_extract.py.

**Produces:**

~~~python
Glyph = tuple[str, float, float, float, float]        # char, x0, y0, x1, y1 in PDF user space
@dataclass(frozen=True)
class ReaderTable:
    index: int
    cells: Mapping[tuple[int, int], frozenset[int]]   # (row, col) -> page-glyph indices
@dataclass(frozen=True)
class ReaderPage:
    page: int
    tables: tuple[ReaderTable, ...]
    no_panel: str | None                              # None, or one of NO_PANEL_REASONS
NO_PANEL_REASONS = ("no-text-layer", "reader-failed", "no-reader-table",
                    "incomplete-bijection", "overlapping-reader-cells")
def available() -> bool
def page_glyphs(page) -> list[Glyph]                  # pdfplumber page, non-whitespace chars
def bijection(reader: Sequence[Glyph], mine: Sequence[Glyph]) -> dict[int, int] | None
def read_page(pdf_path: str, page: int) -> ReaderPage
def admitted_cells(graph: Graph, page: int, chars) -> tuple[dict[URIRef, frozenset[int]], int]
~~~

Invariants:

- bijection: spec § 11.1. Distance is the largest of the four coordinate differences. None unless the matching covers both sides.
- read_page: spec § 11.2. Textlines are taken in camelot's order (-y0, x0), placed by camelot.utils.get_table_index; a line at (-1, -1) is outside. A reader glyph is deduplicated by its full tuple. A glyph in two cells of one table gives overlapping-reader-cells.
- admitted_cells: the cells of spec § 15.2 item 12 under the exact-or-refused rule of § 13.1 (multiset, § 14). The int is the count refused. Glyph centres here use top/bottom, because tab:hasBBox holds page-top coordinates. Equal whitespace-stripped multisets; an empty text with no tab:unshownText has no glyphs and is refused.
- camelot is imported only inside read_page. Importing panel without the extra works.

- [ ] **Step 1: Failing tests.** No camelot needed except the last:
  - test_exact_glyphs_join, test_an_ulp_shift_still_joins (one coordinate + 1e-12): full mapping.
  - test_a_perturbed_character_refuses (F7): change one char; bijection is None.
  - test_an_overprinted_glyph_refuses: one duplicated glyph on one side; None.
  - test_admitted_cells_reproduce_their_text: compile simple_table_pdf (tests/etkl/fixtures.py). Every asserted cell is admitted, refused is 0, and the sets are pairwise disjoint. Assert the cell count is > 0.
  - test_a_cell_whose_text_omits_a_glyph_is_refused: remove one character from one tab:cellText; refused is 1.
  - test_two_cells_on_one_glyph_are_both_refused: copy one cell's bbox onto another.
  - test_camelot_stream_reads_the_fixture (importorskip("camelot")): no_panel is None, at least one table, and the covered glyph indices are a subset of the page's.
- [ ] **Step 2:** Run; expect import failures.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run; expect pass, with none skipped in .venv.
- [ ] **Step 5:** Commit: "feat(panel): reader facts and the glyph join".

### Task 3: Vocabulary and the two queries

**Files:** Create vocab/ontology/tab-panel.ttl and the two .rq files; extend src/iladub/etkl/panel.py. Test: tests/etkl/test_panel_queries.py.

**Consumes:** Task 2's types.

**Produces:**

~~~python
def evidence(graph: Graph, pages: Sequence[tuple[ReaderPage, Mapping[URIRef, frozenset[int]], int]],
             doc_uri: URIRef) -> Graph
def derive(graph: Graph, evidence: Graph) -> Graph    # runs both queries; engine glue only
def run_panel(graph: Graph, pdf_path: str, doc_uri: URIRef) -> Graph   # empty Graph if not available()
~~~

All panel IRIs start with {doc_uri}/panel/ (spec § 15.2 item 8): page record …/p{page}; reader table …/p{page}/t{i}; reader column …/t{i}/c{j}; reader row …/t{i}/r{j}; agent …/reader. Flag IRIs are built in the query from the reader IRI and SHA1 of the contested IRI. No blank node.

Transient evidence (namespace urn:iladub:panel:, never merged into the document graph): one ev:Meeting per (reader cell, admitted iladub cell) sharing at least one glyph, with the reader table, reader row and column, the asserted cell, and the three integers common, readerSize, assertedSize. One page fact per page holding an asserted cell, with the refused count or the no-panel reason, and the reader's name and version. Reader size counts **all** the reader cell's glyphs, including those in no iladub cell. Meetings are minted only for pages with no_panel None.

Asserted terms (tab-panel.ttl; each with label, comment, domain, range):

| term | on |
|---|---|
| tab:ReadingDisagreement, with subclasses tab:SplitDisagreement and tab:JoinDisagreement | the flag |
| tab:disagreementAxis ("column" or "row") | flag |
| tab:contestsBlock (1 for a split; ≥ 2 for a join) | flag |
| tab:inReaderTable, tab:contestedIn (the iladub tab:Table) | flag |
| tab:hasReadingPart → tab:ReadingPart | flag |
| tab:partReaderBlock, tab:partBlock, tab:partCell | part |
| tab:PanelRecord, tab:onPage (reused) | page |
| tab:noPanelReason, or the three integers tab:refusedCells, tab:splitCells, tab:mergedCells | record |
| tab:readerName, tab:readerVersion | the prov:SoftwareAgent |

Flags carry prov:wasAttributedTo the agent and prov:wasDerivedFrom the page record. A part is one (reader block, iladub block) pair of the flag, holding its shared cells.

reading-disagreements.rq: a shared cell is a Meeting with the three counts equal. Its block on an axis is spec § 5.3's, with a HeaderNode covering exactly one block. Split and join use the counting unit of § 15.2 item 3. Reduce to DISTINCT rows before joining, as stacked-grids.rq documents; no self-join of observations (spec § 15.1 M10). reading-panel-counts.rq: splitCells is the number of distinct iladub cells meeting ≥ 2 reader cells of one reader table; mergedCells the number of distinct iladub cells met by a reader cell that meets ≥ 2.

**Test helper** mirror(graph, page, cells) -> ReaderPage: one ReaderTable whose (row, col) come from iladub's own blocks (sorted IRIs, header labels placed by their single covered column, on their own row). Plants edit its cells. Measure first that simple_table_pdf compiles to a tab:Table with three columns and header labels covering one column each; if it does not, choose another fixture from tests/etkl/fixtures.py that has ≥ 3 columns and ≥ 3 body rows, and say so.

- [ ] **Step 1: Failing tests.**
  - test_mirror_is_silent: 0 flags, one PanelRecord, refused = split = merged = 0.
  - test_F1_partial_swap: swap columns 0 and 1 on one body row. 2 splits and 2 joins on axis column, 0 on row; the union of tab:contestsBlock is exactly those two columns; each split's parts separate the swapped cell from the rest. Restored ⇒ 0.
  - test_F1_full_swap_is_silent: swapped on every row, header included ⇒ 0 flags (the pinned blind spot).
  - test_F2_row_shift: move the last column's bottom body cell one row past the end, then the one above it into its place (the run ends past the last row). The test states the contested row IRIs literally, derived by hand from the fixture.
  - test_F2_shift_onto_an_occupied_cell_is_silent (k = 1): the moved cell's glyphs are unioned into the occupied cell ⇒ 0 flags, mergedCells is 2.
  - test_F3_dropped_cell_is_silent: delete a header cell that is shared beforehand (assert that first) ⇒ 0 flags.
  - test_F3_split_then_drop_is_silent: keep only part of a cell's glyphs, in another column ⇒ 0 flags.
  - test_overlapping_reader_tables_are_judged_apart: the same table given twice, the second with a swap. Flags only in the second table (spec § 15.1, 4 against 7).
  - test_no_panel_derives_nothing, parametrised over NO_PANEL_REASONS: exactly one PanelRecord with that reason, no counts, no flag.
  - test_reader_raising_is_no_panel: read_page's camelot call patched to raise ⇒ reader-failed; run_panel returns normally. The same for an ImportError raised by import camelot with the spec found.
  - test_no_text_layer_is_no_panel and test_no_asserted_table_never_starts_the_reader (read_page patched to fail the test if called).
  - test_cost_is_not_quadratic (pytest.mark.serial): synthetic evidence of 1,000 and 4,000 shared cells in one table. The time ratio is below 8 (linear is 4, a self-join 16).
- [ ] **Step 2:** Run; expect failures.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run; expect pass. Then run tests/test_query_declarations.py, tests/test_query_terms.py, tests/test_artifact_declarations.py, tests/test_artifact_terms.py and tests/etkl/test_transform_gate.py. Their .rq and term populations move; re-pin each **by measured set difference**, naming exactly the new members.
- [ ] **Step 5:** Commit: "feat(panel): contested blocks derived in SPARQL".

**Measure:** whether the declaring graph those tests build picks up tab-panel.ttl by glob or by a list (tab-datagrid.ttl is the precedent).

### Task 4: The membrane

**Files:** Create vocab/shapes/reading-panel-shapes.ttl; modify _DEC_SHAPE_FILES in src/iladub/etkl/compile.py. Test: tests/etkl/test_panel_shapes.py; re-pin tests/etkl/test_compile_membrane_shapes.py and tests/etkl/test_vacuity_registry.py.

**Consumes:** Task 3's terms.

Constraints: a flag has exactly one axis from {"column", "row"}, one contestedIn, one inReaderTable, one wasAttributedTo, one wasDerivedFrom and ≥ 2 parts. A split contests exactly 1 block, a join ≥ 2. A flag is neither an iladub:GroundedNode nor an iladub:CandidateConcept. A part has one reader block, one block and ≥ 1 cell. A record has one tab:onPage and either exactly one reason from NO_PANEL_REASONS or all three counts, never both.

- [ ] **Step 1: Failing tests.**
  - test_the_derived_flags_conform: F1's derived graph, through compile._validate(g, ("dec",)), conforms, with ≥ 1 flag asserted present.
  - test_planted_negative_is_refused, parametrised, one per constraint above. Typing the flag as GroundedNode, and as CandidateConcept, are two of the cases.
  - test_the_reason_list_matches_the_code: the shape's sh:in equals set(NO_PANEL_REASONS).
- [ ] **Step 2:** Run; expect failures.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run; expect pass. Re-pin the two registry tests, each re-pin with its reason. On rudof and on pySHACL both.
- [ ] **Step 5:** Commit: "feat(panel): the flag's shape, on the dec leg".

### Task 5: The compile calls it

**Files:** Modify src/iladub/etkl/document.py at M13's seam. Test: tests/etkl/test_panel_compile.py.

**Consumes:** panel.run_panel(graph, pdf_path, doc_uri) -> Graph; doc_uri is the module's _DOC. One added statement between the stacked-grids line and _seal, independent of validate_shapes.

- [ ] **Step 1: Failing tests.**
  - test_extra_absent_is_identical (F5 at unit scale): available patched False ⇒ graph isomorphic to the graph with the call removed, and no subject under /panel/.
  - test_panel_triples_are_the_only_difference (F6): available True (importorskip("camelot")) against False; with subjects under {_DOC}/panel/ removed, the graphs are isomorphic. Assert the panel subgraph is non-empty first.
  - test_compiling_twice_is_isomorphic.
  - test_a_raising_reader_does_not_abort_the_compile.
  - test_compile_tables_does_not_run_the_panel: run_panel patched to count calls; compile_document gives exactly 1 on a document that recompiles a page (take such a fixture from tests/etkl/test_section_repair.py).
- [ ] **Step 2:** Run; expect failures.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run; expect pass. Then pytest -q -n auto -m "not serial and not substrate and not corpus" once. spec § 15.3's unmeasured CI blast radius is settled here: list every pin that moves. A moved pin must move by exactly panel triples; a moved pin of any other kind stops the task.
- [ ] **Step 5:** Commit: "feat(panel): the compile runs the reader panel".

**Measure:** whether the membrane-health or escalation-furnish derivations match any panel triple (they run after it, inside _seal). F6 pins the answer. If membraneHealth moves, that is a defect here.

### Task 6: The corpus

**Files:** Create tests/test_corpus_panel.py (pytest.mark.corpus); regenerate tests/corpus-baseline/; modify residues (index + open).

- [ ] **Step 1: F5, the extra absent.** In a venv without panel (pip freeze of .venv minus the three distributions, plus PYTHONPATH=src), run scripts/corpus_verdict_snapshot.py <tmp> --pdf <doc> for each of the eleven DOCUMENTS, serially, about 24 minutes. Byte-compare each with git show 47517fef:tests/corpus-baseline/<name>.json. Expected: 11 of 11 equal. Any difference stops the loop.
- [ ] **Step 2: F4 and F6 tests.**
  - test_the_seven_blocks: across the eleven documents, the flags equal spec § 15.2 item 3's set (6 splits, 1 join), compared on (document, class, contestsBlock or contestedIn + reader column). The test lists the full IRIs, read from the first run and checked by hand against item 3's short names.
  - test_arxiv_p3_is_no_panel: reason incomplete-bijection.
  - test_refused_cells: apple 6, bfs 2 in total, 0 elsewhere (spec § 14). cbh counts 873 cells.
  - test_the_panel_changes_nothing_else (F6): for every document, as Task 5.
  - Compile each document once per panel state, in one module-scoped fixture.
- [ ] **Step 3:** Run it alone. A different flag set is a measurement to explain to the owner, not a test to loosen.
- [ ] **Step 4: Cost.** Report the panel's seconds per document and the dec leg's seconds before and after, on graincorp-stem. No threshold; over 5 s is reported in the PR body.
- [ ] **Step 5: Residues.** Append a row each for: the ons p7/p8 Year + Month stub conflation; the arxiv p10 table over a bibliography entry; arxiv p3's one missing glyph; the 818 camelot merges (evidence spec § 14.2); and LiteParse, never measured as a panel reader (owner, 2026-12-02). That last row closes on one measurement over the eleven documents: whether the § 11.1 join completes on its output, and whether it finds an iladub error camelot misses. Unknown: whether its text items are characters, words or lines (docs/superpowers/2026-11-28-state-of-the-art-scan-handoff.md § 4). Re-pin tests/test_residue_graph.py's census under a control.
- [ ] **Step 6:** git add everything, then PYTHONPATH=src .venv/bin/python scripts/corpus_baseline.py regenerate. In the diff, each document with a panel page gains exactly its panel triples in graph_triples and a new graph_sha256; every other field is unchanged. Then scripts/corpus_baseline.py verify: all byte-equal.
- [ ] **Step 7:** Append an execution section to the spec (§ 16: results, deviations). Commit; take #392 out of draft; enable auto-merge; merge only on a green test.

## Reconciled with the spec's § 7

No test here asserts a disposal, a withdrawal, a vote, a second reader or any fix of iladub's own errors. F7's "no agreement is derived" is tested as absence of counts, since agreement is never stored.
