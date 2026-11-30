**Serves:** maintenance — loop C (implicit-entity resolver), execution handoff.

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
