**Serves:** maintenance — loop C (implicit-entity resolver), execution handoff.

**Topic:** contracts and grounding · **Date:** 2026-11-30

# Handoff: execute the implicit-entity resolver plan (2026-11-30)

**Doc impact:** none.

## 5. Next action — ASSERTED (mechanical)

In a **fresh session**, in worktree `/Volumes/WD Green/dev/git/iladub-implicit-entity` on branch
`spec/implicit-entity-resolver` (PR #391, DRAFT), run superpowers:subagent-driven-development on
`docs/superpowers/plans/2026-11-30-implicit-entity-resolver.md`, starting with Task 1. The owner
chose this method in chat on 2026-11-30. Before Task 2's corpus step, run
`scripts/fetch_unlocode.py`, which Task 2 itself creates.

The first **PROPOSED** checkpoint is in Task 7 Step 1: the recorded kind for the row-1 notice
group. If it comes back `SEAPORT`, O2 must still refuse that group. If O2 *admits* it, stop: the
oracles are not independent enough, and the design goes back to the owner.

## 1. Goal

Ship C: a caption group that the supplied knowledge does not ground is promoted as a seaport only
when O1 (sibling isomorphism) and O2 (pinned UN/LOCODE with the sibling-country filter) both admit
it. One PR carries the spec, the plan and the execution.

## 2. Primaries

- Spec: `docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md`. Read § 11–§ 14
  first; they override § 5–§ 6.
- Plan: `docs/superpowers/plans/2026-11-30-implicit-entity-resolver.md` (commit 68c2eedf). Its
  seams were measured at `2082f0b1`.
- Reference: `datasets/un-locode` @ `0fb7229b…`, sha256 `1dc3bf5b…` (spec § 14).

## 3. Decisions and where they are recorded

- The sibling-country rule for ALBANY: spec § 14 (owner, AskUserQuestion).
- O1 compares sets plus counts, because there is no `tab:colIndex`. The `reference/` directory is
  not `corpus/`. The row IRI is `urn:iladub:unlocode:<CC><LOC>`. Web search and the band crop are
  deferred. All four are recorded only in the plan's Global Constraints, so they can be reversed.
- Subagent-driven execution: owner, in chat. Recorded only here.

## 4. Unverified or assumed

- Whether caption local names (`htable…-bandcapN`) are unique per document (Task 6 MEASURE).
- Whether `_emit_assertion` can be called once per caption under one PD (Task 5 MEASURE).
- That the baseline regenerate moves only `inputs.json`. This is a prediction (Task 7 Step 3).
- The plan was authored above the 50K originating floor (estimated 60–70K working tokens).
- `baml_client/` is gitignored. In a worktree it must be regenerated or symlinked before any
  corpus run.

---

## Resume after Tasks 1–4 (2026-11-30, same day; handed off at ~135K working, executing floor 150K)

### 5. Next action — ASSERTED (mechanical)
In a fresh session, in the same worktree and branch, run superpowers:subagent-driven-development
**from Task 5**. The SDD ledger is `.superpowers/sdd/2026-11-30-implicit-entity-resolver/progress.md`
(gitignored; backup at the session scratchpad `sdd-backup/`). Read it first: it holds the rulings,
the deferred minors and the briefs. If it is lost, `git log d0c4b449..HEAD` is the record: Tasks
1–4 = 818e93f8, 64327595, f8771514, f48fba28, each reviewed clean.

### 3. Decisions taken during execution (recorded in the ledger; restated here because it is gitignored)
- `kind ImplicitKind?` is OPTIONAL on `ScoredKeyCandidate`, which keeps `ProposeSplitKeyName`'s parse contract.
- O1 compares leaf labels as **multisets**, and a member with no leaf headers is refused.
- `baml_client/` in the worktree is a **copy**, not a symlink, because Task 4 regenerates it
  (`.venv/bin/baml-cli generate --from baml_src`).
- The queries live in `vocab/queries/caption-groups.rq` and `vocab/queries/leaf-headers.rq`, and
  the `.rq` population pins moved from 59 to 61.
- For Task 6: on real CBH, `caption_groups` also returns groups of 1–2 members (caption rows 2–4),
  and O1 refuses the singletons.
- The reference CSV was fetched into `reference/unlocode/` by `scripts/fetch_unlocode.py`; its
  sha256 is verified.
- Mutation loops must set `PYTHONDONTWRITEBYTECODE=1`.

### 4. Unverified
- 14 Minor findings were deferred, and they are listed in the ledger for the final whole-branch
  review to triage. The ones that matter most: the `unlocode.py` CSV split uses `splitlines()`;
  the fetch overwrites a good file before checking the sha; `.gitignore` has an unanchored
  `reference/`; and `BamlImplicitKindProposer` is untested against the generated client.
- The live BAML path has never been called (that happens in Task 7 Step 1).
