"""The membrane on the reader panel's record (spec 2026-11-30-reader-panel § 5.4, § 15.2 items 9-11).

Every test that validates goes through `compile._validate`, on both engines. A planted negative
must be refused BY THE CONSTRAINT IT BREAKS, so a refusal by another shape (iladub:GroundedNodeShape, say)
cannot pass for this one. The report must name it: by its message for a property constraint, by its
shape's name for a node-level one (`sh:not`, `sh:xone`), whose `sh:message` rudof does not print.
"""
import os

import pytest
from rdflib import PROV, RDF, Graph, Literal, Namespace, URIRef
from rdflib.collection import Collection
from rdflib.namespace import SH

from iladub.etkl import compile as compile_mod
from iladub.etkl import membrane
from iladub.etkl.celltype import TAB
from iladub.etkl.panel import NO_PANEL_REASONS, ReaderPage
from tests.etkl import test_panel_queries as plants
from tests.etkl.test_panel_queries import RECORD, simple  # noqa: F401  (fixture)
from tests.etkl.test_vacuity_registry import focus_nodes, node_shapes

ILADUB = Namespace("https://w3id.org/iladub#")
SHAPES = os.path.join(os.path.dirname(__file__), "..", "..", "vocab", "shapes",
                      "reading-panel-shapes.ttl")
X = URIRef("urn:test:x")


@pytest.fixture(params=["pyshacl", "rudof"])
def engine(request, monkeypatch):
    if request.param == "rudof" and not membrane.rudof_available():
        pytest.skip("pyrudof not installed")
    monkeypatch.setenv("ILADUB_MEMBRANE", request.param)
    return request.param


@pytest.fixture(scope="module")
def derived(simple):  # noqa: F811
    """F1: a partial column swap, so two splits and two joins on one page."""
    _, graph, cells = simple
    read = plants._planted(plants.mirror(graph, 0, cells), plants._swap(1))
    return plants._derive(graph, cells, read)


@pytest.fixture(scope="module")
def unread(simple):  # noqa: F811
    """One page with a reason and no flag, for every reason."""
    _, graph, cells = simple
    return {reason: plants._derive(graph, cells, ReaderPage(0, (), reason))
            for reason in NO_PANEL_REASONS}


def _validate(graph):
    return compile_mod._validate(graph, ("dec",))


def _one(graph, cls):
    return min(graph.subjects(RDF.type, cls))


def test_the_derived_flags_conform(derived, engine):
    assert len(plants._flags(derived, TAB.SplitDisagreement)) >= 1
    assert len(plants._flags(derived, TAB.JoinDisagreement)) >= 1
    assert RECORD in set(derived.subjects(RDF.type, TAB.PanelRecord))
    conforms, report, _ = _validate(derived)
    assert conforms, report


def test_a_flag_whose_reader_version_is_unknown_conforms(derived, engine):
    g = plants._copy(derived)
    g.remove((None, TAB.readerVersion, None))
    conforms, report, _ = _validate(g)
    assert conforms, report


@pytest.mark.parametrize("reason", NO_PANEL_REASONS)
def test_a_page_with_a_reason_conforms(unread, reason, engine):
    assert unread[reason].value(RECORD, TAB.noPanelReason) == Literal(reason)
    conforms, report, _ = _validate(unread[reason])
    assert conforms, report


# --- one plant per constraint --------------------------------------------------------------

def _drop(cls, p):
    def edit(g):
        s = _one(g, cls)
        assert (s, p, None) in g
        g.remove((s, p, None))
    return edit


def _second(cls, p, value=X):
    def edit(g):
        s = _one(g, cls)
        assert (s, p, None) in g and (s, p, value) not in g
        g.add((s, p, value))
    return edit


def _set(cls, p, value):
    return lambda g: g.set((_one(g, cls), p, value))


def _type(cls, added):
    return lambda g: g.add((_one(g, cls), RDF.type, added))


def _leave_one(cls, p):
    """One value of several."""
    def edit(g):
        s = _one(g, cls)
        values = sorted(g.objects(s, p))
        assert len(values) > 1
        for v in values[1:]:
            g.remove((s, p, v))
    return edit


def _all(*edits):
    def edit(g):
        for e in edits:
            e(g)
    return edit


FLAG, SPLIT, JOIN = TAB.ReadingDisagreement, TAB.SplitDisagreement, TAB.JoinDisagreement
PART, REC = TAB.ReadingPart, TAB.PanelRecord
COUNTS = (TAB.refusedCells, TAB.splitCells, TAB.mergedCells)

NEGATIVES = {
    "axis missing": (_drop(FLAG, TAB.disagreementAxis), "exactly one axis"),
    "axis twice": (_all(_drop(FLAG, TAB.disagreementAxis),
                        lambda g: [g.add((_one(g, FLAG), TAB.disagreementAxis, Literal(a)))
                                   for a in ("column", "row")]), "exactly one axis"),
    "axis unknown": (_set(FLAG, TAB.disagreementAxis, Literal("diagonal")), "exactly one axis"),
    "contestedIn missing": (_drop(FLAG, TAB.contestedIn), "exactly one asserted table"),
    "contestedIn twice": (_second(FLAG, TAB.contestedIn), "exactly one asserted table"),
    "inReaderTable missing": (_drop(FLAG, TAB.inReaderTable), "exactly one reader table"),
    "inReaderTable twice": (_second(FLAG, TAB.inReaderTable), "exactly one reader table"),
    "wasAttributedTo missing": (_drop(FLAG, PROV.wasAttributedTo), "exactly one reader."),
    "wasAttributedTo twice": (_second(FLAG, PROV.wasAttributedTo), "exactly one reader."),
    "wasDerivedFrom missing": (_drop(FLAG, PROV.wasDerivedFrom), "exactly one page record"),
    "wasDerivedFrom twice": (_second(FLAG, PROV.wasDerivedFrom), "exactly one page record"),
    "one part": (_leave_one(FLAG, TAB.hasReadingPart), "two or more reading parts"),
    "split with no block": (_drop(SPLIT, TAB.contestsBlock), "split contests exactly one block"),
    "split with two blocks": (_second(SPLIT, TAB.contestsBlock),
                              "split contests exactly one block"),
    "join with one block": (_leave_one(JOIN, TAB.contestsBlock), "join contests two or more"),
    "flag a GroundedNode": (_type(FLAG, ILADUB.GroundedNode), "DisagreementNotGroundedShape"),
    "flag a CandidateConcept": (_type(FLAG, ILADUB.CandidateConcept),
                                "DisagreementNotCandidateShape"),
    "part with no reader block": (_drop(PART, TAB.partReaderBlock), "exactly one reader block"),
    "part with two reader blocks": (_second(PART, TAB.partReaderBlock), "exactly one reader block"),
    "part with no block": (_drop(PART, TAB.partBlock), "exactly one asserted block"),
    "part with two blocks": (_second(PART, TAB.partBlock), "exactly one asserted block"),
    "part with no cell": (_drop(PART, TAB.partCell), "at least one cell"),
    "record with no page": (_drop(REC, TAB.onPage), "exactly one page."),
    "record with two pages": (_second(REC, TAB.onPage, Literal(1)), "exactly one page."),
    "record with neither": (_all(*(_drop(REC, p) for p in COUNTS)), "PanelRecordOutcomeShape"),
    **{f"record without {p.split('#')[1]}": (_drop(REC, p), "PanelRecordOutcomeShape")
       for p in COUNTS},
    **{f"record with two {p.split('#')[1]}": (_second(REC, p, Literal(99)),
                                              "PanelRecordOutcomeShape") for p in COUNTS},
    "record with counts and a reason": (
        _set(REC, TAB.noPanelReason, Literal("reader-failed")), "PanelRecordOutcomeShape"),
}
REASON_NEGATIVES = {
    **{f"reason with {p.split('#')[1]}": (_set(REC, p, Literal(0)), "PanelRecordOutcomeShape")
       for p in COUNTS},
    "reason unknown": (_set(REC, TAB.noPanelReason, Literal("felt-like-it")), "one known reason"),
    "two reasons": (_second(REC, TAB.noPanelReason, Literal("no-reader-table")),
                    "one known reason"),
}


def _assert_refused(graph, edit, named):
    g = plants._copy(graph)
    edit(g)
    conforms, report, legs = _validate(g)
    assert not conforms and legs == ("dec",)
    assert named in report, report
    assert _validate(graph)[0], "the unplanted graph conforms"


@pytest.mark.parametrize("edit, named", NEGATIVES.values(), ids=NEGATIVES)
def test_planted_negative_is_refused(derived, edit, named, engine):
    _assert_refused(derived, edit, named)


@pytest.mark.parametrize("edit, named", REASON_NEGATIVES.values(), ids=REASON_NEGATIVES)
def test_planted_negative_on_a_reason_is_refused(unread, edit, named, engine):
    _assert_refused(unread["no-text-layer"], edit, named)


@pytest.mark.parametrize("plant, named", (
    (lambda g, f: g.remove((f, TAB.contestedIn, None)), "exactly one asserted table"),
    (lambda g, f: g.add((f, RDF.type, ILADUB.GroundedNode)), "DisagreementNotGroundedShape"),
    (lambda g, f: g.add((f, RDF.type, ILADUB.CandidateConcept)), "DisagreementNotCandidateShape"),
), ids=("cardinality", "grounded", "candidate"))
@pytest.mark.parametrize("kind", (SPLIT, JOIN), ids=("split", "join"))
def test_a_flag_typed_by_its_kind_alone_is_still_judged(derived, kind, plant, named, engine):
    # The closure carries no tab-panel.ttl axiom, so each shape must target the kinds itself.
    def edit(g):
        f = _one(g, kind)
        plant(g, f)
        g.remove((f, RDF.type, FLAG))
    _assert_refused(derived, edit, named)


def test_an_untyped_part_is_still_judged(derived, engine):
    def edit(g):
        p = _one(g, PART)
        g.remove((p, RDF.type, PART))
        g.remove((p, TAB.partCell, None))
    _assert_refused(derived, edit, "at least one cell")


# --- what the shape is, and where it does not look -----------------------------------------

def test_the_reason_list_matches_the_code():
    sg = Graph().parse(SHAPES, format="turtle")
    lists = [set(map(str, Collection(sg, head))) for ps in sg.subjects(SH.path, TAB.noPanelReason)
             for head in sg.objects(ps, SH["in"])]
    assert lists == [set(NO_PANEL_REASONS)]


def test_a_document_with_no_panel_triple_has_no_focus_node(simple, derived):  # noqa: F811
    _, graph, _ = simple
    sg = Graph().parse(SHAPES, format="turtle")
    named = node_shapes(sg)
    compile_mod._build_membrane()
    closed = membrane.subclass_closure(graph, compile_mod._FULL_ONT)
    assert named and {s: focus_nodes(closed, sg, s) for s in named} == {s: set() for s in named}
    assert all(focus_nodes(derived, sg, s) for s in named), "and each is live on F1"
