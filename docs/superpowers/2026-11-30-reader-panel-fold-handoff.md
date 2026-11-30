**Serves:** maintenance — loop A (reader panel) of the owner's C → A → B sequence.

# Handoff: reader panel — M1/M2 measured and ruled; fold §§ 10–12 into §§ 3, 5, 6, 9 (2026-11-30)

Written at ~57K working tokens, past the 50K originating floor, so the fold was not started here.

## 5. Next action — PROPOSED (written first)

In a fresh session, run **M7** first: for each asserted cell on the four 06 pages, does
re-deriving its glyphs from `tab:hasBBox` plus the shipped 1-D x-centre rule reproduce its
`tab:cellText` exactly? (Spec § 12.2 has the consequence; § 11.2 is the camelot analogue, which
gave 0 mismatches.) **Grade: proposition.** If M7 shows mismatches, the iladub side of the join has
no exact glyph membership, and that is an owner question before any fold. Ask, and add no
tolerance. If M7 holds, fold §§ 10–12 into §§ 3, 5, 6 and 9, then run M3–M6.

## 1. Goal
Loop A: a panel of permissively licensed readers inside the compile whose grouping disagreements flag
asserted cells for the oracles.

## 2. Primaries
- Spec: `docs/superpowers/specs/2026-11-30-reader-panel-design.md` (branch `spec/reader-panel`,
  PR #392, head f34098b2). §§ 11–12 are new this session.
- Scratch scripts `m1.py`, `m1b.py`, `m1c.py` and the venv `m1venv` (camelot 2.2.0, pdfplumber
  0.11.10) live in this session's scratchpad. They are not committed and may be gone. The spec's
  §§ 11–12 tables are the record, and the scripts are about 40 lines each to rewrite.
- The earlier handoff: `docs/superpowers/2026-11-30-reader-panel-spec-handoff.md`.

## 3. Decided, and where
- The glyph join is a complete mutual-nearest same-character bijection, with no constant and the
  page refused if incomplete: spec § 11.1 (owner, 2026-11-30).
- LGPL is allowed only when dynamically linked, unmodified, unvendored and in an optional extra;
  no AGPL/GPL: spec § 12.1 (owner, 2026-11-30). camelot-stream stays.
- Withdraw only; panel required for the baseline: spec § 10.1 (earlier).

## 4. Unverified or assumed
- § 12.2's citations are a subagent's and were not re-measured in this session.
- M7, M3, M4, M5 and M6 have not been run.
- The post-emission hook seam is unmeasured; `region_unshown`'s seam is ruled out (§ 12.2).
- camelot's textline is its assignment unit. A textline spanning two iladub cells becomes a
  `split`/`merged` correspondence (§ 10 item 3). How often this happens is unmeasured.
