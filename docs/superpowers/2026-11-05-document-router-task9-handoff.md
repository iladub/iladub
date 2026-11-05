# Handoff 2026-11-05: the document router, Task 8 done, resume at Task 9

**Serves:** maintenance — project 2 of the contract:01 rescope (router).

Written at ~125K working tokens, under the 150K executing floor. The session stopped here because Task 9
holds live model runs and an owner stop, and would likely cross the floor. Earlier state:
`docs/superpowers/2026-11-05-document-router-task6-handoff.md`.

## 5. Next concrete action (typed)

1. **Asserted** (mechanical): resume superpowers:subagent-driven-development on
   `docs/superpowers/plans/2026-11-02-document-router.md`, branch `document-router-plan`, worktree
   `.claude/worktrees/contract-rung-spec`, PR #388 (DRAFT), at **Task 9**, Steps 1–5 (the scorer, on
   hand-built graphs, no model). The ledger `.superpowers/sdd/2026-11-02-document-router/progress.md`
   (gitignored, local) names the completed tasks, every ruling and the `Task 9 owes:` lines. Update the
   `Claude-Session:` trailer in `common.md` there before the first dispatch.
2. **Proposed** (may fail; found out in minutes, by measuring): B1's clause "every earlier line on that
   page lies outside that document's boxes" may mark a correct start wrong, because `extract_lines` lists
   lines in stream order, not top-down. On m4 p8 the rules document's footer line is listed before a line
   higher on the page; m1 p9 alike. Measure on m1 and m4 before the scorer is frozen. If it bites, the
   scorer's clause or the line order changes, and a `lines.py` change moves reading keys only if done after
   recording, so settle it before Step 6.
3. **Proposed** (may fail; costs a model pass): Task 9 Step 6, the boundary-oracle falsifier. If any forced
   start is admitted the plan stops there and Step 7 does not run. Nothing in this session bears on it.
4. **Proposed** (first live evidence): whether Haiku fills `confidence` and gives usable labels. If it does
   not fill `confidence`, no `route:ProposedType` is emitted and `proposals` lists nothing, so the owner stop
   in Step 7 has nothing to ask.

## 1. Goal

Execute the router plan: split a text PDF into documents and type each one, traced, scored against
bar B1–B6.

## 2. Where the primaries are

- Plan and spec: as in the 2026-11-03 handoff. Tasks 9–10 and spec § 6 are what remains to read.
- Task 6: `src/iladub/route/router.py`, `__main__.py`, `tests/test_route_router.py`; commits 196f68dc, 0cc11722.
- Task 7: `scripts/synthetic_contracts/build.py`, `examples/synthetic-contracts/{mixed,truth}/m4.ttl`; commit e1fd605d.
- Task 8: `src/iladub/route/admit.py`, `tests/test_route_admit.py`; commits 5f9f6d7e, a00acc4a.
- Task reports with TDD and falsification evidence: `task-{6,7,8}-report.md` in the ledger directory.

## 3. What was decided, and where

All of these are in the ledger as `Ruling:` lines; the code changes are in the commits above. The first
four depart from the plan's text and are controller rulings the owner has not reviewed.

- **No `endsAt` on the extent before a refused page.** Spec B3 over the plan's "extents before it are
  unaffected".
- **A refusal carries no `route:rung` when nothing answered**; S1 in `route-shapes.ttl` relaxed accordingly.
- **`route:ProposedType` stays a real `iladub:CandidateConcept`**: `DoctypeReading` gained a model-reported
  `confidence float?`, unusable values mean no candidate, never clamped; the anchor is read from
  `route-align.ttl`; `surfaceText` is the model's label.
- **A label equal to a whole extent line is dropped**; a label sharing words with a line is kept. The owner
  sees every label before commit. Told to the owner in chat; no answer yet on whether to tighten it.
- `admit`/`refuse` take `proposed_in` / `--from` and a required `--rationale`, widening the plan's interface.
- `admitted_types` is a SELECT over `dec:produced`, so an undecided class is not offered.

## 4. Unverified or assumed

- **No live call has reached either `RouteBoundaryHaiku` or `RouteDoctypeHaiku`**; prompts changed this
  session and first run in Task 9.
- **A label that quotes part of a line can still reach `route-types.ttl`** if the owner admits or refuses it.
  Task 9 checks recordings for page text before committing them.
- **`baml_client/` regeneration is local and gitignored**; re-run `baml-cli generate` if the next session sees
  a shape error.
- **Refusal rates are unmeasured.** A doctype refusal spreads to neighbours through the split, and two adjacent
  "not a contract" documents are refused; Task 9 measures it on m1, m2, m4.
- **The router never asks page 1**, so a document starting partway down page 1 is absorbed; B1 scores asserted
  starts only and would not catch it. Task 9 lists any such truth page; Task 10 owes the residue.
- `tests/test_artifact_terms.py`'s census chain tests were not confirmed after a real admission, because the
  reviewer's copy had no git history. Confirm on the real tree in Task 9.
- **This session ran area tests and sweepers only**, never the full suite, and nothing is pushed: commits
  196f68dc through this handoff are local, and CI has not seen them.
- `tests/etkl/test_vacuity_registry.py::test_every_idle_shape_is_registered`: still not re-measured on `main`.
- Everything from Task 9 onward, including the final whole-branch review, and the deferred minors in the ledger (15 `minor (deferred)` lines)
  that the review must triage.
