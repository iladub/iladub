**Serves:** maintenance — loop A (reader panel) of the owner's C → A → B sequence.

# Handoff: reader panel — M7 measured and ruled; fold §§ 10–13 into §§ 3, 5, 6, 9 (2026-12-01)

I wrote this at about 84K working tokens, past the 50K originating floor, so the fold was not
started here. Part 5 was written first. It is graded per action below.

## 5. Next action — ASSERTED, then PROPOSED

1. **Asserted (mechanical):** confirm that PR #393 (`fix/word-page-carried`) is on `main`. Then
   rebase `spec/reader-panel` (PR #392) onto `main`. The fold's M3–M6 runs need the onPage fix in
   the tree.
2. **Asserted (originating; this is the session's work):** fold spec §§ 10–13 into §§ 3, 5, 6
   and 9 of `docs/superpowers/specs/2026-11-30-reader-panel-design.md`, so that §§ 1–9 read as one
   settled design. Per CLAUDE.md § Plan authoring, rule 6, each ruling is stated once and §§ 10–13
   are cited, never re-derived. The fold is decided. What is in it is the session's own judgement.
3. **Proposed:** after the fold, run M3 (the flag count over the 11 baseline documents). If the
   count runs into the thousands, § 9 says the design is wrong, and the loop goes back to the owner
   before M4–M6.

## 1. Goal

Loop A: a panel of permissively licensed readers runs inside the compile. Where their grouping of a
cell disagrees with iladub's, the asserted cell is flagged for the oracles.

## 2. Primaries

- **The spec:** `docs/superpowers/specs/2026-11-30-reader-panel-design.md`, on branch
  `spec/reader-panel`, PR #392, head `38117b98`. §§ 10–13 are the material to fold. § 13 and
  § 13.1 are new this session.
- **The fix:** PR #393, branch `fix/word-page-carried`, commit `e621b84c`. CI was green (`test`
  14m56s, `substrate`), and the regenerated baseline was committed with it. The commit message
  carries the blast-radius explanation.
- **The worktree** `../iladub-wordpage` can be removed once #393 is merged. It holds symlinks to
  `corpus/` and `held-out/`, which git ignores.
- **Scratch scripts** in this session's scratchpad (`m7.py` for M7, `preds.py` for the per-predicate
  graph diff) are not committed and may be gone. Spec § 13 records the method, and each script is
  about 50 lines.
- **Earlier handoff:** `docs/superpowers/2026-11-30-reader-panel-fold-handoff.md`. Its part 5 (run
  M7) is done.

## 3. Decided, and where

- **The join is a complete mutual-nearest bijection** on the reader side: spec § 11.1, owner
  ruling of 2026-11-30.
- **Licences:** LGPL is allowed only dynamically linked, unmodified, unvendored, and in an optional
  extra. No AGPL or GPL. Spec § 12.1, owner ruling of 2026-11-30.
- **Withdraw only; the panel is required for the baseline:** spec § 10.1.
- **iladub side of the join:** the bbox re-derivation must reproduce the cell's text exactly, or the
  cell is refused, recorded as "no panel" and never counted as agreement. No exception rule. Spec
  § 13.1, owner in chat on 2026-11-30 (this refuses apple p2's 6 `$` DataGrid cells).
- **The onPage defect is fixed first, in its own PR:** spec § 13.1 and PR #393.

## 4. Unverified or assumed

- **Whether #393 is merged.** The owner said it was merged. When this handoff was written,
  `gh pr view 393` returned `OPEN` with `mergedAt: null`, and `origin/main` was `242029eb` (#391).
- M7 was re-run after the fix on graincorp only. It was not re-run on apple, fed or cbh, but the
  baseline shows those documents unchanged by #393.
- § 12.2's citations are a subagent's and were not re-measured.
- The post-emission hook seam is still unmeasured (§ 12.2).
- The absorbed `$` on the DataGrid path is carried by no triple that M7 checked. Whether it is
  carried anywhere else was not established. That would be a carriage question in its own right,
  not a panel one.
- How often a camelot textline spans two iladub cells (the `split`/`merged` correspondences of § 10
  item 3) is unmeasured.
- M3, M4, M5 and M6 have not been run.
