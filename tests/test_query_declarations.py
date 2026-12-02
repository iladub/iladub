"""The declaration membrane — O1, O4, O5 (spec §7; plan Task 2).

AXIOM, constraint form, closed world (CLAUDE.md §8): `vocab/shapes/query-declaration-shapes.ttl`
decides; this module only feeds it evidence and reads its verdict. The evidence comes from
`tests/query_terms.py` (PROCEDURAL), whose own oracles are `tests/test_query_terms.py`.

`inference="none"` in `_validate` is LOAD-BEARING and MEASURED (plan §0.1 F1). Under
`inference="rdfs"` — which is what `tests/test_vocab_shapes.py:22-27` hard-codes, and why that
helper is deliberately NOT reused here — owlrl adds `?term rdf:type rdfs:Resource` for EVERY
resource in the data graph, so the shape's `FILTER NOT EXISTS { ?term ?p ?o }` can never fire
and this whole instrument is green by not looking:

    # the two-term fixture below, validated twice, changing only `inference`:
    --- inference=rdfs: conforms=True
    --- inference=none: conforms=False
    # and the closure itself:
    triples with Undeclared as subject AFTER rdfs closure:
        (…etkl#Undeclared, rdf-syntax-ns#type, rdf-schema#Resource)

`test_a_query_naming_an_undeclared_term_is_refused` is the standing pin on that measurement:
restore `"rdfs"` and it goes green.
"""
from pathlib import Path

from pyshacl import validate
from rdflib import RDF, Graph

from tests.query_terms import (
    ETKL,
    REPO,
    declaring_graph,
    evidence_graph,
    extract_named_terms,
    query_files,
)

SHAPES = REPO / "vocab" / "shapes" / "query-declaration-shapes.ttl"
LEAK_FIXTURE = Path(__file__).resolve().parent / "query-undeclared-term-leak.rq"
NESTED_FIXTURE = Path(__file__).resolve().parent / "query-nested-bind-exists.rq"

#: The smallest graph that can answer spec §10 seam 5: one query naming two terms, of which
#: exactly one is the subject of a triple. No term list (G3) — a fixture is not a population.
TWO_TERM_FIXTURE = """
@prefix etkl: <https://w3id.org/iladub/etkl#> .
@prefix owl:  <http://www.w3.org/2002/07/owl#> .

<urn:iladub:query:two-term-fixture>
    a               etkl:QueryArtifact ;
    etkl:namesTerm  etkl:Declared , etkl:Undeclared .

etkl:Declared a owl:Class .
"""


def _validate(data_graph):
    """Validate an evidence graph against the declaration membrane.

    Deliberately NOT `tests/test_vocab_shapes.py::_validate`: that helper hard-codes
    `inference="rdfs"` (`tests/test_vocab_shapes.py:22-27`), which the module docstring
    measures as fatal here. `advanced=True` is required — the constraint is `sh:sparql`.
    """
    conforms, _, text = validate(
        data_graph,
        shacl_graph=Graph().parse(SHAPES, format="turtle"),
        inference="none",
        advanced=True,
    )
    return conforms, text


def test_a_declared_and_an_undeclared_term_are_told_apart():
    """Spec §10 seam 5, on the smallest graph that can answer it: two terms, one declared.

    inference="none" is LOAD-BEARING and measured (plan §0.1 F1): under inference="rdfs",
    owlrl adds `?term rdf:type rdfs:Resource` for every resource, the NOT EXISTS never
    fires, and this instrument is green by not looking.
    """
    g = Graph().parse(data=TWO_TERM_FIXTURE, format="turtle")   # one declared, one not
    conforms, report = _validate(g)
    assert not conforms, report
    assert "etkl#Undeclared" in report
    assert "etkl#Declared" not in report


def test_a_query_naming_an_undeclared_term_is_refused():
    """O5 (spec §7) — the negative fixture CLAUDE.md § Serialization requires, and the
    standing pin on F1: restore inference="rdfs" and this test goes green."""
    data = extract_named_terms(LEAK_FIXTURE) + declaring_graph()
    conforms, report = _validate(data)
    assert not conforms, report
    assert "query-undeclared-term-leak.rq" in report
    assert "etkl#NoSuchTermAnywhere" in report
    # The fixture names one DECLARED term too. Without this, the test passes against a
    # membrane that refuses every named term — plan Task 2 Step 6 inversion 2 measured
    # exactly that: with `FILTER NOT EXISTS` deleted, the two assertions above both still
    # hold. Selectivity is the claim; assert it (G6: substitute the satisfiable form
    # carrying the same force, never weaken).
    assert "etkl#SemanticDataContract" not in report


def test_every_authored_query_names_only_declared_terms():
    """O1 (spec §7) — the instrument, over the whole authored corpus.

    THIS NODE ID IS holon:05'S SECOND prog:oracleTest (Task 4). Ablating
    vocab/ontology/etkl-holons.ttl must make it FAIL; that failure is what re-authors
    holon:05 -> holon:01, and M19 arm 1 refutes an edge only when EVERY one of the source's
    oracle tests passes (tests/test_arc_ablation.py, `ablation_refusals`, arm 1).
    """
    conforms, report = _validate(evidence_graph() + declaring_graph())
    assert conforms, report


def test_the_membrane_binds_one_focus_node_per_query_file():
    """O4 (spec §7) — asserted as a NUMBER, never as "> 0". A shape that binds zero focus
    nodes is R97/R99's vacuity, and it passes.

    RE-MEASURED 2026-09-02 (spec §10 seam 6: compute the count, never copy it): 48 -> 49,
    `matrix-body-start.rq` this loop adds (2026-09-02-the-body-starts-at-the-stub-design.md
    § 3.1).

    RE-MEASURED 2026-09-04: 49 -> 50, `band-run.rq` the R165 the-run-is-one-band loop adds
    (2026-09-04-the-run-is-one-band-design.md § 3.4).

    RE-MEASURED 2026-09-08: 50 -> 51, `docgov-undated-figure.rq` the [[R187]] figure-gate
    loop adds — the derivation that reports a corpus reading stated with no date in its own
    markdown block (spec `2026-09-08-a-figure-carries-its-date-design.md` § 3.4).

    RE-MEASURED 2026-09-12: 51 -> 52, `grid-donation.rq` the R201/R203 grid-donation loop
    adds — the derivation that enumerates a continuation band's admissible header donors
    (spec `2026-09-10-the-grid-the-author-drew-design.md` § 3-4). What the new number means
    here is narrower than in test_query_terms: it is the count of query files the membrane
    BINDS AS FOCUS NODES, so it moved only because the new file is actually read by the
    shape — a file present on disk but unbound would leave this at 51 while the glob went to
    52, which is the vacuity this assertion exists to catch.

    RE-MEASURED 2026-09-13 ([[R211]], span donation): 52 -> 53, `span-covers.rq` the span
    donation loop adds — the derivation that places each label of a spanning donor band over
    the run of recipient leaf columns inside the donor interval containing that label's ink
    centre (spec `2026-09-11-the-span-the-author-drew-design.md` § 3.1). It is a SECOND
    donation derivation, not an extension of `grid-donation.rq`: both shipped covering oracles
    were measured unable to produce the reading, because they are ink-overlap derivations over
    one band's own grid and this is an interval derivation across two.

    RE-MEASURED AGAIN 2026-09-13, same loop: 53 -> 54, `span-donation.rq`, the relation whose
    fourth clause is a STRICT SUBSET of drawn boundaries where `grid-donation.rq` joins on equal
    leaf-column counts. The older query is narrowed by nothing and keeps its own null control;
    the two are mutually exclusive by construction, since a strict subset is never an equal
    set.

    RE-MEASURED 2026-09-28 (box-split Task 2): 54 -> 55, `band-boxes.rq`, the derivation that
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
    data = evidence_graph() + declaring_graph()
    focus = set(data.subjects(RDF.type, ETKL.QueryArtifact))
    assert len(focus) == len(query_files()) == 65, sorted(focus)


def test_the_leak_fixture_is_not_in_the_population():
    """V5's shape, one directory over: a fixture that joined the population would turn the
    suite permanently red and the instrument permanently meaningless."""
    assert LEAK_FIXTURE not in query_files()
    assert NESTED_FIXTURE not in query_files()
