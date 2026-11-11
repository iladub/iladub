# Handoff 2026-11-11: the document router, Task 9 stopped by its own falsifier

**Serves:** maintenance — project 2 of the contract:01 rescope (router).

Written at ~82K working tokens, under the 150K executing floor. Earlier state:
`docs/superpowers/2026-11-05-document-router-task9-handoff.md`.

## 5. Next concrete action (typed)

1. **Asserted** (the plan's own rule, Task 9 Step 6): the boundary oracle was refuted, so **Step 7 (the
   learning pass), Steps 8–9 and Task 10 are not run**. The next loop is *"strengthen the boundary
   oracle"* (no oracle, no worker). Nothing is recorded in `readings/` yet, so reading keys are still free
   to move.
2. **Proposed** (found out in minutes, by measuring): all 4 admitted forced splits went through the
   SPLIT arm "both answers admitted AND their kinds differ" (inferred by elimination from the refusal
   tally, which covers every other combination; not read off a per-split record). The page-13 extent
   alone was answered and admitted as "not a contract" with cited other-kind evidence. Measure first, from
   `scratchpad`-style rerun on the 4 PDFs only (8 doctype calls): which arm admitted, and what kind of
   page 13 is against the truth file. If page 13 is a genuinely separate component the truth merged, the
   **truth** is the defect, not the oracle — decide that before designing anything.
3. **Proposed**: if the oracle is the defect, the design question is what positive evidence a
   kinds-differ split must carry beyond two admitted doctype answers (e.g. the restart signal the
   same-kind arm already demands, or a boundary-evidence citation on the start line). That is a spec
   question for the owner, not a loop call.
4. **Asserted**: the 3 commits of this session (below) are local only, as were the 6 before them; CI has
   seen none of them. Push to PR #388 when the owner says so.

## 1. Goal

Execute the router plan (`docs/superpowers/plans/2026-11-02-document-router.md`): split a text PDF into
documents and type each one, traced, scored against bar B1–B6.

## 2. What this session did

- **Task 9 Steps 1–5, the scorer** — `scripts/synthetic_contracts/score.py`,
  `tests/test_synthetic_contracts_score.py`; commits 4b9505a7, 46faafa5. Reviewed clean after one fix
  round.
- **The router's given start** now cites the topmost line of page 1, not pdfium's first-listed line
  (46faafa5). Measured: the first-listed line was a footer on 11 of 27 text PDFs, so B1 would have failed
  before any model was called.
- **Task 9a (inserted), the checklist oracle's cost** — `vocab/queries/route-checklist.rq`, commit
  3f61c063. rdflib 7.6.0 ran the two `?l a route:Line` patterns before the position joins, enumerating
  line pairs: a 600-line CONTRACT check took 261.2 s, now 0.20 s; a 600+600 split 517.4 s, now 0.66 s.
  Size-bearing tests are the tripwire. Reviewed clean.
- **Task 9 Step 6, the oracle falsifier** (live Haiku, not recorded): 148 forced splits over the 16
  single-document learning PDFs; **4 admitted**, all page 13 (the last page) of
  `usda-ffp-cp-{1,2}.{form-fill,word-export}`. Refused 144: both OTHER 52; both CONTRACT without a
  restart 47; next CONTRACT refused by the checklist 31; next REFUSES 14.
- **First live evidence**: 264 doctype calls (CONTRACT 171, OTHER 79, REFUSES 14). Haiku filled
  `confidence` on **79 of 264**; `check_doctype` admitted 219, refused 45. A missing `confidence` means no
  `route:ProposedType`, so the new-type path will be thinner than B2 hopes.

## 3. Rulings (controller, unreviewed by the owner)

All are `Ruling:` lines in the local ledger `.superpowers/sdd/2026-11-02-document-router/progress.md`.

- B1's "every earlier line on that page" means a strictly smaller `Line.top`, not a smaller listing index
  (pdfium lists a footer first; m1 p9 and m4 p8 would have scored correct starts wrong).
- An asserted start is wrong unless it is on the truth document's first page (implementer's clause,
  reviewer-accepted).
- The page-1 fault was fixed in the router, not exempted in the scorer: citing a footer as "the first line
  of the PDF" is a false claim.
- `Score.unaccounted` counts truth starts on pages with no boundary decision; it is reported, not counted
  as wrong (seen only on m3, a phase-2 scan).
- Step 6 ran live but unrecorded: forced extents are not router extents.

## 4. Unverified, owed

- The arm that admitted the 4 splits is inferred, not read (§ 5 item 2).
- **Extent membership is listing order** (`router.py`, `page[start_line:]`): a footer listed before a
  mid-page start goes to the previous document, and `endsAt` is the last-listed line, not the bottom one.
  B1 scores starts only and does not see it. Task 10 owes the residue.
- Task 10's other owed residues are unchanged from the 2026-11-05 handoff, plus this one.
- The 15+ deferred minors in the ledger still await the final whole-branch review.
- No full suite run; area tests and sweepers only.
