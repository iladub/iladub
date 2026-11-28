**Serves:** prog:criterion:tab:05 — resume loop B at Task 5; JEPA follows it.

# Handoff: finish loop B, then JEPA (2026-11-28)

Written from another loop's session (the redundancy oracle) at 102,823 working tokens. It holds
pointers only; part 5 is mechanical.

## 5. Next action — ASSERTED (mechanical)

In a fresh session on branch `loop-b-superseded-firing-plan`, run
`superpowers:subagent-driven-development` on
`docs/superpowers/plans/2026-10-30-a-superseded-firing-disposed-by-truth.md`, **starting at Task 5**.
Tasks 1–4 are committed. When Task 7 is done and `test` is green, enable auto-merge on PR #385.

## 1. Goal
Finish loop B (tab:05 met by publisher truth) for completeness, then turn to JEPA.

## 2. Primaries
- The plan (above), Tasks 5–7: § 283 (constraint (4)'s superseded arm, AXIOM/SHACL), § 350 (the
  oracle sees superseded firings), § 381 (apple's adjudication, R62, tab:05 met).
- Branch commits, measured 2026-11-28 with `git log origin/main..loop-b-superseded-firing-plan`:
  `efeffd66` Task 1, `87d02745` Task 2, `58b546e3` Task 3 (the regenerate), `d831c37d` Task 4.
  Pushed to PR #385 in the same change as this file.
- Spec: `docs/superpowers/specs/2026-10-29-a-superseded-firing-disposed-by-truth-design.md`.

## 3. Decided, and where it is recorded
- **Order (owner, 2026-11-28, in conversation; recorded only here and in memory):** finish loop B
  first, for completeness. Then a deep dive on JEPA, from
  `docs/superpowers/2026-11-28-jepa-priority-handoff.md` (PR #390), reading the paper's findings
  properly. This replaces the earlier "loop B → scan triage → router A2" order only in putting JEPA
  next. Where the scan triage now falls is not ruled.
- The plan's execution method is subagent-driven (memory, session 11; plan header).

## 4. Unverified or assumed
- `corpus_baseline.py check` reads `fresh` at `d831c37d` (measured). Task 4 touched only `tests/`,
  so the plan's "no baseline input after Task 3" still holds. Tasks 5–7 must keep it: measure before
  editing any `src/`, `vocab/` or `readings/` path. If one is unavoidable, the baseline regenerates
  again.
- Nothing about Tasks 5–7 was re-measured against current `main`. The plan's line numbers were
  measured at bbac3de and rebased at 3347f3f5.
- Where the scan-findings triage sits relative to JEPA.
