**Serves:** maintenance — loop A (reader panel) of the owner's C → A → B sequence.

# Handoff: reader panel — M3–M6 measured, spec folded; next = adversarial review, then the plan (2026-12-02)

**Topic:** the reader-panel spec is settled in §§ 1–9; two real iladub reading errors were found on the way.

Part 5 was written first. The session was past the 50K originating floor by then (estimated about
62K working, not read from an instrument), so each action is graded.

## 5. Next action

1. **Asserted:** adversarial review of spec §§ 1–9 against §§ 11–14, in a fresh session.
2. **Asserted:** run M8, M9 and M10 (spec § 9).
3. **Proposed:** write the plan. It rests on M8 finding a post-emission seam reached once per
   document. If there is none, the hook is a design question first.
4. **Proposed, the owner's to order:** a separate loop on ons p7/p8, where iladub reads the Year and
   Month stub columns as one, or on the arxiv p10 false table. Neither has a residue row yet.

## 1. Goal

A camelot-stream panel inside the compile that records where its grouping contests iladub's, as open
propositions.

## 2. Primaries

- Spec: `docs/superpowers/specs/2026-11-30-reader-panel-design.md`, PR #392 (draft), branch
  `spec/reader-panel`, rebased on `main` at `47517fef`. §§ 1–9 are the design; § 14 is this
  session's measurement.
- Fix: PR #393, merged as `47517fef`. Worktree `../iladub-wordpage` can now be removed.
- Scripts: `/private/tmp/claude-501/-Volumes-WD-Green-dev-git-iladub/aec48aec-e850-4a07-8697-5e88068f4042/scratchpad/` (`dump.py`, `readers.py`, `m3b.py`, with their outputs in `nt/` and `ext/`).
  Uncommitted, and may be cleared. F4's seven blocks are in spec § 14.2.

## 3. Decided, and where

Contested block as the flag unit, camelot only, open flags only, merge #393: spec § 14.6 (owner,
2026-12-02). Earlier rulings: §§ 10.1, 11.1, 12.1, 13.1.

## 4. Unverified or assumed

- § 14.2's "probably" rows, and the arxiv and ons p7 rows, were read from listings. Only ons p8 was
  looked at on the rendered page.
- Recall is unmeasured: iladub grouping errors that camelot does not flag.
- 818 camelot merges (737 on fed) are excluded and unexamined. They may hide disagreement.
- Whether `oracle.round_trip` can rule on a single column.
- camelot ran in a Python 3.13 venv, and the compiles in the repo's 3.12 one. The extra's install
  into 3.12 is untested.
