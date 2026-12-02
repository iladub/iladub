**Serves:** maintenance — the JEPA approach, prioritized by the owner; design starts in a fresh session.

# Handoff: prioritize the JEPA approach, carefully (2026-11-28)

Written at 90,742 working tokens, 1.8× the 50K originating floor, which is why this is a handoff and
not a design. Part 5 is graded per action.

## 5. Next action — PROPOSED (written first)

In a fresh session, run `superpowers:brainstorming` on **"which oracle can dispose of a JEPA-proposed
reading, given the census"**, and do this first, before any design:

- **5a. Check publisher truth as the role-binding oracle.** The census
  (`docs/superpowers/2026-11-28-redundancy-census.md`) found that *the document's own redundancy* binds
  no role. But the baseline's truth scoring already has a `MISATTACHED` class
  (`tests/corpus-baseline/apple-fy2026q3-statements.json` → `truth.table-1`: 57 CORRECT, 0
  MISATTACHED). If MISATTACHED fires on a planted column swap, publisher truth is an oracle for M1
  today, on the documents that have truth (apple, fed; loop B is adding firing/truth pages). Test:
  plant one column swap in apple's compiled graph, rescore, and see whether MISATTACHED moves off 0.
  Minutes to an hour. **Grade: proposition, untested.** It may fail if truth is matched on value
  alone, or if the scorer reads from a different layer than the one mutated.
- **5b. Only then choose the design route.** Candidates, none ruled:
  (i) a truth-disposed JEPA proposer, scoped to documents with publisher truth;
  (ii) building the missing channel first (prose grounded to cell concept IRIs, the census's C2a);
  (iii) something the paper suggests that the brief missed. The paper's appendix was read only via a
  summary, and its rebuttal (arXiv:2611.16182) only by abstract. Read both properly before choosing.
  **Grade: proposition. The route is the brainstorm's output, not this handoff's.**

## 1. Goal
A JEPA-style proposer, done carefully: no proposer without an oracle that can dispose of its
well-formed-but-wrong readings (CLAUDE.md § 8, "no oracle, no worker").

## 2. Primaries
- `docs/superpowers/2026-11-28-redundancy-census.md`: the negative result and its numbers.
- `docs/superpowers/specs/2026-11-28-redundancy-oracle-design.md`: § 2's invariant (only a channel
  binding a role can catch a role error) and § 10's reopening condition.
- `internal/briefs/2026-11-28-jepa-good-views-brainstorm-brief.md`,
  `internal/briefs/2026-11-28-jepa-desktop-discussion.md` (main checkout): the origin.
- arXiv:2610.39302 (the paper), arXiv:2611.16182 (the rebuttal).
- `scripts/corpus_verdict_snapshot.py` `truth_block`: where the truth scoring is produced. Find the
  scorer it calls and read how MISATTACHED is decided before running 5a.
- `scripts/redundancy_census.py`: the hash-checked compile-to-N-Triples harness. It can produce the
  graph that 5a mutates.

## 3. Decided, and where it is recorded
- **The owner prioritizes the JEPA approach, to be done carefully and without haste** (2026-11-28,
  in conversation; recorded only here).
- The redundancy oracle is closed as a negative result (spec § 10 and the census).

## 4. Unverified or assumed
- How the JEPA priority sits against the owner's earlier order (loop B → scan triage → router A2).
  Loop B's plan (#385) is ready and touches publisher truth, so it may feed 5a rather than compete
  with it. **Ask the owner; do not assume.**
- Everything in 5a: how MISATTACHED is computed, and whether a planted swap reaches it.
- Whether the HDC router's falsifier (PR #388, draft) already disposes of proposals in a way a JEPA
  proposer could reuse.
- PR #390 (this branch) is still a draft and unmerged.
