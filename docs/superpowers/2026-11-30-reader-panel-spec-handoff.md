**Serves:** maintenance — loop A (reader panel) of the owner's C → A → B sequence.

# Handoff: reader-panel spec drafted; fold in the builder check, then measure (2026-11-30)

Written at ~60K working tokens, over the 50K originating floor (logged as a handoff).

## 5. Next action — PROPOSED

In a fresh session, reconcile spec § 10 into §§ 5–6. Items 1–3 and 6 are proposals; items 4–5 are
owner rulings (§ 10.1). Then run § 9's MEASURE items, M1 first. **Grade: proposition.** M1 (exact
glyph identity across iladub/pdfplumber/camelot) can refute approach 1 in minutes. If it does,
stop and return to the owner. Never add a tolerance.

## 1. Goal
Loop A: a panel of MIT readers inside the compile whose grouping disagreements flag cells for the
oracles.

## 2. Primaries
- Spec: `docs/superpowers/specs/2026-11-30-reader-panel-design.md` (branch `spec/reader-panel`).
- Evidence: `internal/briefs/2026-11-29-jepa-deep-read/06-spike-rerun/REPORT.md` (untracked). The
  spike scripts are in `06-spike-rerun/scripts/`.
- Precedent: `src/iladub/etkl/unshownink.py` (two readings, disagreement as the fact, no merge).

## 3. Decided, and where
- Inside the compile, MIT readers only (pdfplumber table finder + camelot-stream): spec § 4.
- Approach 1, grouping compared by glyph identity: spec § 4.
- Withdraw only; panel required for the baseline: spec § 10.1.

## 4. Unverified or assumed
- Every § 10 item 1–3 and 6 proposal.
- Whether camelot exposes per-glyph text (M1). Not installed in `.venv` (measured: ModuleNotFoundError).
- Whether any existing oracle can rule on a grouping flag (M5). Possibly none, so open flags may
  dominate.
- The 06 spike numbers: subagent-measured, n = 4 pages.
