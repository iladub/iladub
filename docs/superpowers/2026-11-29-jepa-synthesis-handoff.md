**Serves:** maintenance — the JEPA deep read (owner's three asks, 2026-11-29); the synthesis needs a fresh session.

# Handoff: the JEPA deep read is done; the synthesis is not (2026-11-29)

Written at 70,798 working tokens, 1.4× the 50K originating floor. The three measurements the owner
asked for are done and saved. The fourth step, joining them into a design view, is originating work,
so it is handed off. Part 5 is graded per action.

## 5. Next action — PROPOSED (written first)

- **5a. In a fresh session, write the synthesis the owner asked for (asks 2 and 3 below), as a
  brainstorm, not a spec.** Read the three notes in § 2 in order. Answer the owner's thesis and their
  codebase question on that evidence. **Grade: proposition.** The route is the synthesis's output.
- **5b. The question the synthesis must face first:** by the paper's own definitions, successive
  glimpses of ONE page are *bad views*. They are crops of one observation and share its nuisance.
  The abstract names "parts of a single document" as bad views, and an action-conditioned predictor
  (a saccade-conditioned one) is explicitly outside the theory (notes § 4). So the owner's
  reading-as-video thesis has no support from *this* paper's theorems. It may still have support
  from V-JEPA 2-AC-style world-model work, which the paper does not cite. **Grade: assertion about
  what the paper says (quoted in the notes); proposition about what it implies for iladub.** Check
  the quotes in `01-paper-notes.md` § 4 before relying on them.
- **5c. Candidate codebase anchors, not yet ranked or argued** (leads for the synthesis, from the
  notes):
  - The pipeline already reads coarse to fine (page → bands → boxes → columns → cells), with a fixed
    raster scan as its only "attention" (`02` § 1, § 3).
  - Six image-taking NEURAL glance workers answer in addresses, never in values: `ReadBoxhead`,
    `ReadCaption`, `CountHeaderLines`, `AskPrintedTotal`, `AskTotalRole`, `ReadEmptyCells` (`03` § 1).
    These are the nearest thing to fixations in the code today.
  - `unshownink.py` already treats the text layer and the reader's view as two independent
    readings, with their disagreement as the signal.
  - The two-renderings pairs available today:
    - glyph vs ink-run reading of the same cells (stem: 441 shared, 59/51 unique);
    - band vs data-grid reading;
    - printed total vs arithmetic;
    - the synthetic-contracts renderer: 3 flavours × 12 fills, same facts. It is a good-view
      generator by construction, but it falls in the rebuttal's identity-kernel regime unless
      anchors are added.
  - No worker's oracle catches a well-formed-but-wrong role (`03` § 1). Truth catches it only where
    the paths agree (`2026-11-29-truth-as-role-oracle.md`).
  - The HDC spec's §4.5 disposal (noise gate + split conformal) is the only per-sample rejector the
    repo has designed for an embedding-like proposer. The paper has none (notes § 7).

- **5d. Owner's follow-up (2026-11-29): the same document in many representations** (PDF, HTML,
  rich text, Markdown, XML, and the outputs of several parsers, good and bad, e.g. tables with merged
  rows or columns). Answered in conversation at 101K working tokens, so this is a proposition to
  re-derive, not a conclusion. The split I proposed:
  - **(A) Representations the author issued** (e.g. SEC HTML/XBRL beside the PDF, the Fed's HTML
    beside its PDF): independent renderings by the world, so good views. XBRL tags also bind
    roles, which is the channel the census found missing.
  - **(B) Parser outputs of one PDF**: functions of one observation. Each parser's quirks are its
    own, but the PDF's ambiguity is shared, so they are good views only where parser errors are
    independent. Errors shared by every parser pass unseen (the same class as fed's equal-value
    blind spot).
  - On the rebuttal: every representation of one document is the same state, which is the vacuous
    case. But cell values appear in all of them and are exactly the anchors the rebuttal says fix
    the permutation/sign gauge; roles are what is left to align.
  - **Cheap test, before any model:** run 2–3 parsers on apple and fed and score each with
    `truth.score_table`-style matching. Do their role errors co-occur? If not, their disagreement
    is an oracle on its own. Adding parsers adds dependencies, so it is a spike for the owner to
    approve.
  - **Spike RUN (owner-approved, 2026-11-29):** `internal/briefs/2026-11-29-jepa-deep-read/04-parser-spike.md`
    (scripts and raw output in `04-parser-spike-files/`). The arms were 8 parser configurations plus
    an LLM reshape from Markdown, on apple and fed truth pages (185 cells). **Measured:**
    - No column or row role errors in any arm. The scorer was shown to catch planted swaps, but its
      value-anchored column vote is **blind to a whole-column swap (M1) by construction**, so the
      spike did not test M1.
    - Every error was value or segmentation damage (minus signs, `$` glued on, wrapped labels).
      Those errors co-occur across tools because of features of the cell (lift > 1), so parser
      errors are NOT independent.
    - There was no common-mode wrong placement.
    - pymupdf4llm (AGPL) scored 128/128 on fed, where iladub scores CORRECT 0 under its own
      header-wording scorer. The two scores are not comparable.
    - The LLM reshape was exact when the Markdown was right, and copied upstream losses faithfully
      (marker on fed 93/128).
    **The open question survives:** role-error independence needs harder tables than these two
    pages, and a header-path check that is not anchored by values.

- **5e. Ag-trade truth + spike rerun (owner, 2026-11-30). ASSERTED, mechanical, once the owner
  has checked the drafts.** The owner chose a drafted truth they check cell by cell, plus
  cbh-stem and graincorp-stem.
  - Drafts and review pages, one page per document, are being built into
    `internal/briefs/2026-11-29-jepa-deep-read/05-ag-truth/<stem>/review.html` (README alongside).
  - The owner checks every cell, and the export refuses while any cell is unchecked.
  - Then rerun every arm in `04-parser-spike-files/scripts/` on all four documents, with BOTH scorers:
    `score.py` (value-anchored) and `header_check.py` (header-anchored; falsified on a planted fed
    column swap: 128 CORRECT vs H_COL_ERROR 56, see the `04-parser-spike.md` addendum).
  - The truth stays in `internal/`. Promoting it to `tests/ground-truth/` changes the corpus
    baseline (regenerate + its own PR) and is the owner's call.
  - The arms' venvs were in the scratchpad and may be gone. Reinstall from `04-parser-spike.md`
    (versions listed there).
  - **DONE 2026-11-30: the owner checked both drafts, every cell correct.** `provenance.json`
    records the attestation for each document. The exports are byte-identical to the drafts:
    GrainCorp in full (461), CBH table-1 only (157). CBH tables 2-6 (565) rest on the owner's
    statement, and no review log arrived. Copies are in `05-ag-truth/owner-exports/`.
  - **RERUN DONE 2026-11-30, at the owner's request in this session** (override logged).
    Report: `internal/briefs/2026-11-29-jepa-deep-read/06-spike-rerun/REPORT.md`. **Measured:**
    - Common-mode wrong placements among PARSER arms, header-anchored: **0 on all 4 documents**.
      Value-anchored graincorp shows 73, all of them row-occurrence shifts from lost Port labels
      (inferred cause).
    - Header-anchored falsification passes on cbh (HCOL 20) and graincorp (HCOL 72); the
      value-anchored scorer is blind to both.
    - Real header-role errors that the value-anchored scorer misses: camelot-stream cbh 8,
      marker graincorp 41, fed marker 9.
    - Port bands: only docling carries them into the header path (4/32 band×arm); the rest are
      unspanned, stray, or vanished.
    - LLM reshape run-to-run variance: up to 132 cells (marker→graincorp); docling→cbh hit
      max_tokens.
    - Majority vote never beat the best single arm by more than 1 cell.
  - **The rerun was unblocked.** Read camelot's score as agreement with the draft, not as
    independent evidence: camelot agreed with the draft on every cell before the review.

- **5f. Owner's capability ruling (2026-11-30, in conversation; recorded only here and in memory).**
  CBH's spanning band `GERALDTON` is neither a header level nor a title. It is the implicit pair
  `port: GERALDTON`, left unstated by the author as domain knowledge. The owner, in substance:
  *parsers are useless here. When an entity is ambiguous or implicit, iladub must FLAG it and run a
  search with good reasoning to resolve what it is, confirming the reading by checking the sibling
  values (the other port names).* For the truth file, the band stays as the outer `col_path` level
  (what is printed). The README and provenance note it as an implied `port` dimension (Claude's
  call, open to the owner).
  **Mapping proposed, not designed (written at 161K):**
  - flag: `iladub:CandidateConcept`;
  - propose: a NEURAL closed question, "what kind of thing is this label", answered with a typed
    role and never a value;
  - dispose, two ways: (i) sibling consistency, where every band in the same role must resolve to
    the same kind, closed within the holon; (ii) an external registry (e.g. UN/LOCODE) as the
    role-binding channel the census found missing;
  - promote: an `iladub:PromotionDecision` carrying the evidence.
  This is a spec in its own right; it may also be the oracle the JEPA question (5a/5b) lacks.

## 1. Goal
The owner's three asks, verbatim in substance: (1) read the paper in detail, all of it; (2) consider
document understanding as vision plus experience, the eyes moving over the page as a sequence of
images, a kind of video, which is JEPA's native material; (3) review the whole codebase for elements
that fit the paper's approach.

## 2. Primaries
All under `internal/briefs/2026-11-29-jepa-deep-read/` in the main checkout (untracked, local only):
- `01-paper-notes.md`: the full read of arXiv 2610.39302v1 (all 2,549 lines, A.1–C) and the
  rebuttal 2611.16182v1 (all 755 lines), with section, equation and table numbers and quotes. Some
  display formulas were mangled by text extraction (Thm 2, ρ, τ_m, the WIT uncertainty section) and
  rebuilt from the proofs; check them against the PDFs alongside the notes before quoting them.
- `02-reading-pipeline.md`: how a page is read today, stage by stage, with file:line references.
- `03-workers-oracles-generators.md`: the NEURAL workers and their oracles, the generators, the HDC
  design, the corpus and truth assets, and the absence of prior JEPA records.
- The PDFs and their text extractions sit alongside them.
- Also: `2026-11-28-jepa-priority-handoff.md` and `2026-11-29-truth-as-role-oracle.md` (this branch).

## 3. Decided, and where it is recorded
- The owner chose to run the JEPA brainstorm ahead of scan triage and router A2 (2026-11-29, in
  conversation, via a question; recorded only here).
- Nothing about a route is decided.

## 4. Unverified or assumed
- All of `02` and `03` are subagent reports, transcribed into notes. Their file:line references were
  not re-measured in this session.
- `01` is a subagent's reading. Its "bad views" conclusion about glimpses is quoted, but the
  inference to iladub is the subagent's and mine.
- What the owner's earlier JEPA attempts were: asked on 2026-11-29 and not yet answered. Nothing in
  the repo records them.
- Whether V-JEPA 2-AC (action-conditioned world models) supports the gaze framing. It was not read;
  the paper does not cite it.
