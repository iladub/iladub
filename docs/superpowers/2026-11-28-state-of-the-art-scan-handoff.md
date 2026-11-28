# Handoff: after the state-of-the-art scan, choose loop B or the router (2026-11-28)

**Serves:** prog:criterion:tab:05 — the next session executes loop B (`prog:met false` on `origin/main` `ee9515e7`). The scan triage in § 5c comes after it.

**Topic:** tab · **Date:** 2026-11-28

**Doc impact:** none

**Cost to write:** about 83K working tokens, 1.7× the 50K originating floor. Part 5 is graded per action below.

## 5. Next action: 5a now, then 5c; 5b waits for the 5c triage

Ruled by the maintainer on 2026-11-28 (§ 3). Each step runs in its own fresh session.

**5a. Resume loop B. ASSERTED, mechanical.**
1. The maintainer reviews the plan on PR #385, branch `loop-b-superseded-firing-plan`, and confirms the method. Subagent-driven was recommended on 2026-10-30.
2. **`origin/main` HAS moved past `bbac3de`**, where the plan's line numbers were measured. Measured 2026-11-28 after `git fetch`: it now sits at `ee9515e7`, two commits on (#386, #387).
   - `git diff --stat bbac3de7 origin/main -- src vocab readings pyproject.toml` prints nothing. No compile input changed, so the plan's `src/` line numbers and the corpus baseline should still hold.
   - Non-doc changes are limited to `scripts/synthetic_contracts/`, its tests, and four test helpers: `tests/docgov_extract.py`, `tests/query_terms.py`, `tests/test_artifact_declarations.py`, `tests/test_artifact_terms.py`.
   - Rebase #385 onto `origin/main`, then re-check any plan citation that points into those four files.
3. Execute on the **same branch**, so one PR holds the plan and its execution. If you use a worktree, symlink `baml_client` into it.
- Confidence: high. This is the action the 2026-10-30 memory names, and nothing has happened since.

**5b. Router oracle. PROPOSED, and it can be refuted in minutes.**
1. First do what the router's own handoff says: measure whether p13 of `usda-ffp-cp-1/2` is a defect in the truth or in the oracle.
2. Only then run scan item **A2**: re-run the 148 forced splits through three new checks.
   - Each part must conform to a contract or holon type (SHACL).
   - Page numbering and form headers must continue (SPARQL).
   - The answer must not change when page k−1 is removed from the worker's context (metamorphic).
3. If the 4 forced splits the oracle wrongly admitted also pass all three checks, A2's premise is false. That premise is that the oracle has one check and the worker repeats the same error.
- Confidence: low to medium. The premise comes from one abstract-level paper (Jin et al., arXiv 2609.20110) and was not measured here.
- The router work lives in worktree `contract-rung-spec`, PR #388, with about 10 local commits **unpushed** as of 2026-11-11. The handoff `docs/superpowers/2026-11-11-document-router-oracle-refuted-handoff.md` exists **only in that worktree**, not on this branch.

**5c. After loop B merges: integration triage. DIRECTION ASSERTED by the maintainer (2026-11-28, in chat); the CONTENT is still to be decided.**
- The maintainer ruled the order: loop B first, then decide which scan findings to fold in to improve and upgrade iladub's methods.
- The triage has not been done. Its input is the report's A/W/S register.
- The triage session decides, item by item:
  1. Does the item become a residue row, a criterion blocker, a spec, or a ruling (e.g. a CLAUDE.md § 8 amendment)?
  2. Which items group into a single loop?
  3. Which go first?
- Do not treat the report's ordering as a plan. It was written without re-reading the repo (the A6 error shows why).
- Two items are prerequisites for others and are cheap measurements, so they are candidates to run first in that session: **A5**, the tagged-PDF count, and **profiling the 24-minute compile**, which gates A7.
- The triage is *originating* work, so it starts in its own fresh session, not at the tail of loop B's execution.

## 1. Goal

Resume development after a month's pause. Decide whether the 2026-11-28 scan changes what runs next, and run it.

## 2. Primary sources

- **Scan report:** `internal/reports/iladub state of the art scan.md`. It lists 9 items to try now (A1–A9), 11 to watch (W1–W11) and 7 to skip (S1–S7). Each item gives the open problem it targets, the cheapest test that would refute it, its evidence tag and any conflict with the rules. It is **gitignored and on this machine only**.
- **Raw notes:** `internal/research_notes/iladub state of the art scan/`: `pdf_extraction.md`, `hdc_vsa.md`, `neurosymbolic_kg.md`, `oracles_verification.md`. Open these to check any claim in the report.
- **Loop B:**
  - spec `docs/superpowers/specs/2026-10-29-a-superseded-firing-disposed-by-truth-design.md` (#383, merged)
  - plan `docs/superpowers/plans/2026-10-30-a-superseded-firing-disposed-by-truth.md` (PR #385, DRAFT)
- **Current state:** memory files `resume-after-memory-pause.md` (tab rung, loop B) and `hdc-first-contract-compiler.md` (router, contracts, HDC decision 17).

## 3. Decisions and where they are recorded

- **One decision was taken this session: the order.** Loop B comes first, then the integration triage (§ 5c). It was ruled by the maintainer in chat on 2026-11-28 and is recorded **only in this file**. 5b is therefore deferred until the triage. Otherwise the scan only produced propositions.
- Three decisions belong to the maintainer, and none is recorded anywhere yet:
  - **HDC decision 17** says to build on `torchhd`. torchhd's last commit was 2025-06-19, per `hdc_vsa.md`. Proposition: put the few HDC operations iladub needs behind an iladub interface rather than depend on torchhd directly.
  - **BAML 0.222.0.** Upstream seems to have rebranded the 0.x line as legacy "BAML v0", and 0.226.3 carries a TLS security fix. The evidence is indirect (see `neurosymbolic_kg.md` § 5).
  - **The scan's home.** The report sits in `internal/`, where it is never tracked. If it should become Evidence, it would be copied under `docs/superpowers/` through its own PR.
- **This handoff is uncommitted.** It is untracked on branch `loop-b-superseded-firing-plan`. Committing it needs a branch and a PR (§ Branch protection). It should not ride on PR #385.

## 4. Unverified or assumed

- Most 2026 figures in the scan come from abstracts or search snippets of single-group preprints. The notes tag each one.
- **Scan item A6 is wrong for the synthetic set.** It assumes AcroForm field values, but memory says the synthetic contracts have no AcroForm fields: the values are overlaid onto the page. Not re-measured.
- Liteparse:
  - Not measured: how fine its text items are (character, word or line).
  - Not measured: whether its coordinates map onto pdfplumber's without a tolerance constant. If they don't, A4 fails the neurosymbolic gate.
  - The number of tagged corpus PDFs (A5) is unknown.
- **Where the 24-minute compile spends its time** has not been profiled. A7 (pySHACL 0.40 on a pyoxigraph store) only makes sense if validation is a large share of it.
- The 2026-10-30 resume memory is the only source for loop B's status. Whether PR #385 is still a draft and unchanged has not been re-checked.
- **plimslop preflight:** logged as an *originating* override at 58,055 working tokens.
