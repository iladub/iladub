"""The extractor's own oracles — O3, I2, I3 and the population pin (spec §4.3, §7).

These test `tests/query_terms.py`, the PROCEDURAL extraction step. They do NOT test the
declaration membrane; that is `tests/test_query_declarations.py` (AXIOM, constraint form).
"""
from pathlib import Path

from tests.query_terms import (
    ETKL,
    QUERY_DIR,
    extract_named_terms,
    named_terms_by_text,
    query_files,
    query_iri,
)

NESTED_FIXTURE = Path(__file__).resolve().parent / "query-nested-bind-exists.rq"


def test_a_term_nested_in_bind_exists_is_reported():
    """O3 — the only oracle that can pin I1 (spec §7).

    MEASURED 2026-08-28 (plan §0.1 F2): a walk that handles dicts and returns loses
    iladub:PromotionDecision and iladub:reviews from membrane-health.rq, and 5 tab: terms
    from 5 other files — 164 distinct instead of 171, 6 files disagreeing with method B.
    """
    g = extract_named_terms(NESTED_FIXTURE)
    named = {str(o) for o in g.objects(query_iri(NESTED_FIXTURE), ETKL.namesTerm)}
    assert "https://w3id.org/iladub#PromotionDecision" in named, named
    assert "https://w3id.org/iladub#reviews" in named, named


def test_both_extractors_agree_on_every_authored_query():
    """I2 — SHIPPED, not scaffolding (spec §2.4, §3). The parser proposes; the text scan
    disposes; disagreement in EITHER direction is a failure."""
    disagreements = {}
    for path in query_files():
        by_algebra = {str(o) for o in extract_named_terms(path).objects(None, ETKL.namesTerm)}
        by_text = named_terms_by_text(path)
        if by_algebra != by_text:
            disagreements[path.name] = sorted(by_algebra ^ by_text)
    assert not disagreements, disagreements


def test_every_authored_query_parses():
    """I3 — a parse failure is LOUD, never a skipped file. A skipped file is a silently
    narrowed population, which is I1's defect wearing a different hat (spec §5, V5)."""
    for path in query_files():
        extract_named_terms(path)          # raises, and the raise names the file


def test_the_population_is_every_file_in_vocab_queries():
    """The population is enumerated from the directory, never typed (G3). 52 today; this
    asserts the identity with the glob first, and the count second as the pin against the
    glob itself collapsing. RE-MEASURED 2026-08-29: 46 -> 48, the two queries this loop's D1 and
    D2 derivations add (`vocabulary-role.rq`, `alignment-subject.rq`).

    RE-MEASURED 2026-09-02 (spec §10 seam 6: compute the count, never copy it): 48 -> 49,
    `matrix-body-start.rq` the 2026-09-02 the-body-starts-at-the-stub loop adds (spec
    `2026-09-02-the-body-starts-at-the-stub-design.md` § 3.1).

    RE-MEASURED 2026-09-04: 49 -> 50, `band-run.rq` the R165 the-run-is-one-band loop
    adds — the adjacent-subsumption derivation that proposes a contiguous run of ruled
    bands as one band (spec `2026-09-04-the-run-is-one-band-design.md` § 3.4).

    RE-MEASURED 2026-09-08: 50 -> 51, `docgov-undated-figure.rq` the [[R187]] figure-gate
    loop adds — the derivation that reports a corpus reading stated with no date in its own
    markdown block (spec `2026-09-08-a-figure-carries-its-date-design.md` § 3.4).

    RE-MEASURED 2026-09-12: 51 -> 52, `grid-donation.rq` the R201/R203 grid-donation loop
    adds — the derivation that enumerates, for one continuation band, every earlier band on
    the page whose wholly-drawn leaf grid it may read its column labels from (spec
    `2026-09-10-the-grid-the-author-drew-design.md` § 3-4). The plan predicted this gate
    would pick the file up with no re-baseline; that prediction was REFUTED by running it —
    the population is globbed, but the COUNT is pinned, which is exactly the pin doing its
    job.

    RE-MEASURED 2026-09-13 ([[R211]], span donation): 52 -> 53, `span-covers.rq` the span
    donation loop adds — the derivation that places each label of a spanning donor band over
    the recipient leaf columns lying inside that label's own drawn interval (spec
    `2026-09-11-the-span-the-author-drew-design.md` § 3.1). Because this population is a
    directory GLOB and not `git ls-files`, all three gates pinning it reddened the moment the
    file was created, before any `git add` — the opposite of the `.ttl` population's
    behaviour, and the reason both are re-baselined in the same change.

    RE-MEASURED AGAIN 2026-09-13, same loop: 53 -> 54, `span-donation.rq` — the RELATION, where
    `span-covers.rq` is the covering. Two queries because they answer different questions of
    different subjects: which earlier band may donate a spanning header (a band pair), and which
    recipient columns each of its labels heads (an interval and a column). The second is useless
    without the first having named a donor.

    RE-MEASURED 2026-09-28 (box-split Task 2): 54 -> 55, `band-boxes.rq` — the derivation that
    decides which text bands hold >= 2 of the author's closed ruled boxes (spec
    `2026-09-28-box-split-design.md` § 3.2, ruling R-d).

    RE-MEASURED 2026-09-28 (box-split Task 3b): 55 -> 56, `rebucket-fuses.rq` — the fusion
    witness the R225 resolution guard in `compile._build_ruled_band` now requires beside its
    count (spec `2026-09-28-box-split-design.md` § 8.2).

    RE-MEASURED 2026-09-30 (box-split Task 3d.4): 56 -> 57, `row-zero-differs.rq` — the one-way
    oracle that asks whether row 0 of a region differs from its body in datatype family or drawn
    style (spec `2026-09-28-box-split-design.md` § 10.3.2).

    RE-MEASURED 2026-10-15 (holon:06 Task 2): 57 -> 58, `raw-to-clean-traversal.rq` — the AXIOM
    derivation of the grounding portal and Clean holon from present promotions (spec
    `2026-10-15-raw-to-clean-traversal-design.md` § 3.3). Measured as a set against `c92aae3`:
    added = exactly that file, removed = none.

    RE-MEASURED 2026-10-29 (R74 stacked-grids Task 3): 58 -> 59, `stacked-grids.rq` — the AXIOM
    derivation of tab:StackedGrids from intra-page tab:continuesTable runs (spec
    `2026-10-28-r74-stacked-grids-design.md` § 4.2, § 11.2 F1/F4). Measured as a set against
    `488d439`: added = exactly that file, removed = none.

    RE-MEASURED 2026-11-30 (implicit-entity resolver Task 3): 59 -> 61, `caption-groups.rq` and
    `leaf-headers.rq` — the AXIOM caption-group position and oracle O1's leaf-header read (spec
    `2026-11-30-implicit-entity-resolver-design.md` § 5.1, § 5.4, § 12). Measured as a set against
    `64327595`: added = exactly those two files, removed = none.

    RE-MEASURED 2026-11-30 (implicit-entity resolver Task 6): 61 -> 62,
    `implicit-entity-flag.rq` — the AXIOM flag over pass-1 quarantine verdicts (spec
    `2026-11-30-implicit-entity-resolver-design.md` § 5.2, § 12). Measured as a set against
    `a93b0fc4`: `git ls-files vocab/queries` = 61, `ls vocab/queries/*.rq` = 62, the one untracked
    file is exactly that one, removed = none.

    RE-MEASURED 2026-12-02 (reader panel Task 3): 62 -> 64, `reading-disagreements.rq` and
    `reading-panel-counts.rq` — the AXIOM contested-block derivation and its page record (spec
    `2026-11-30-reader-panel-design.md` § 5.3, § 15.2). Measured as a set against `d50a65ab`:
    added = exactly those two files, removed = none.

    RE-MEASURED 2026-12-02 (reader panel Task 3, review fix): 64 -> 65,
    `reading-observations.rq` — the transient observations the contested-block derivation reads.
    Measured as a set against `89c044d4`: added = exactly that file, removed = none."""
    assert query_files() == sorted(QUERY_DIR.glob("*.rq"))
    assert len(query_files()) == 65, len(query_files())
