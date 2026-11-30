"""The implicit-entity resolver wired into `ground_document` (implicit-entity resolver, task 6).

Spec: docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md § 5.2 (the flag), § 5.4
(O1 ∧ O2, through Task 5's cascade arm), § 5.5 (where the result goes), § 6 F5, § 11 Q4, § 12 (the
join-key trap). Pass 1 is today's grounding loop. The flag (AXIOM SELECT,
vocab/queries/implicit-entity-flag.rq) lists the caption groups whose every member was quarantined by
the no-admissible-field rule; the cascade disposes each; pass 2 promotes the EXISTING pass-1
candidate of every record that carries an admitted caption.

Everything is synthetic: a CBH-shaped document of stacked RecordTables whose captionRow 0 carries a
port label and captionRow 1 a notice, the CBH demo contract with only `cbh:f-port`'s scheme removed,
an in-test reference CSV and the Fake kind proposer. The four CBH labels are the only port names here
(Global Constraints, anti-goals).
"""
from rdflib import RDF, Graph, Literal, Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import XSD

from iladub.feed import ground_document
from iladub.implicitkey_reader import FakeImplicitKindProposer
from iladub.propose_ground import MappingGroundingProposer
from tests.test_feed_section_keys import _caption, _table
from tests.test_splitkey_implicit import (EXPECTED_ROWS, PORTS, _reference, _stripped_contract,
                                          _stripped_terms)

ILADUB = Namespace("https://w3id.org/iladub#")
DEC = Namespace("https://w3id.org/iladub/dec#")
TAB = Namespace("https://w3id.org/iladub/tab#")
CBH = Namespace("https://example.org/cbh#")

SHAPES = Graph().parse("examples/shipping/cbh-shapes.ttl", format="turtle")
HEADERS = ["ID", "Client", "Volume"]
ROWS = {0: {0: "10097", 1: "Brahman", 2: "30,000"},
        1: {0: "10076", 1: "Cofco", 2: "50,000"}}
NOTICE = "BERTH MAY BE UNAVAILABLE 2000HRS"


def _stacked(g, page, captions, *, notice=True):
    """One tab:StackedGrids on `page`: a RecordTable per caption, `htable{1,3,5,...}` as the
    compile names them, captionRow 0 = the caption, captionRow 1 = a notice."""
    base = f"urn:doc/p{page}/r2#"
    stack = URIRef(base + "htable1-stack")
    g.add((stack, RDF.type, TAB.StackedGrids))
    for i, cap in enumerate(captions):
        t = URIRef(f"{base}htable{2 * i + 1}")
        _table(g, t, page, HEADERS, ROWS)
        # The compile states each header node's level (spec § 12: CBH's are all
        # tab:headerLevel 0); leaf-headers.rq reads only a node that carries one, so O1 sees
        # this table's schema only with it.
        for c in range(len(HEADERS)):
            g.add((URIRef(f"{t}-h{c}"), TAB.headerLevel, Literal(0, datatype=XSD.integer)))
        g.add((t, TAB.inStack, stack))
        _caption(g, t, 0, cap)
        if notice:
            _caption(g, t, 1, f"{NOTICE} {i}")
    return g


def _ground(doc, tmp_path, *, with_reference=True, kind="SEAPORT", validate=False, **kw):
    out = Graph()
    if with_reference:
        kw.setdefault("reference", _reference(tmp_path))
        kw.setdefault("kind_proposer", FakeImplicitKindProposer(kind, 0.9, "fake"))
    res = ground_document(doc, _stripped_contract(tmp_path), MappingGroundingProposer({}),
                          _stripped_terms(), SHAPES, out, validate_shapes=validate, **kw)
    return res, out


def _cands_with_text(out, text):
    return [c for c in out.subjects(RDF.type, ILADUB.CandidateConcept)
            if (c, ILADUB.surfaceText, Literal(text)) in out]


class _CountingKindProposer:
    def __init__(self):
        self.asked = []

    def propose_kind(self, labels, headers):
        self.asked.append(list(labels))
        return ("SEAPORT", 0.9, "counting fake")


# --- the four plan tests --------------------------------------------------------------------

def test_no_reference_is_todays_path(tmp_path):
    """F5 / Review Focus #4: `reference=None` is the call without the keyword — same tally and an
    isomorphic graph, whatever kind proposer rides along. Non-vacuous: WITH a reference the same
    document yields a different graph and tally, so the equality is not the keyword being ignored
    everywhere."""
    doc = _stacked(Graph(), 0, PORTS)
    today, g_today = _ground(doc, tmp_path, with_reference=False)
    none, g_none = _ground(doc, tmp_path, with_reference=False, reference=None,
                           kind_proposer=FakeImplicitKindProposer("SEAPORT"))
    assert none == today
    assert isomorphic(g_none, g_today)
    resolved, g_resolved = _ground(doc, tmp_path)
    assert resolved != today
    assert not isomorphic(g_resolved, g_today)


def test_no_label_both_grounded_and_unreviewed(tmp_path):
    """Review Focus #1. Every candidate whose text is an admitted label is `iladub:reviews`-ed by
    exactly one PD, and there are exactly as many such candidates as pass 1 minted (one per record
    per caption): pass 2 reviews the EXISTING node and mints no second one. The tally moves those
    candidates from proposed to grounded and nothing else."""
    doc = _stacked(Graph(), 0, PORTS)
    today, g_today = _ground(doc, tmp_path, with_reference=False)
    res, out = _ground(doc, tmp_path)
    for label in PORTS:
        before = _cands_with_text(g_today, label)
        after = _cands_with_text(out, label)
        assert len(before) == len(ROWS), (label, before)
        assert len(after) == len(before), (label, len(after), len(before))
        for c in after:
            reviewers = set(out.subjects(ILADUB.reviews, c))
            assert len(reviewers) == 1, (label, c, reviewers)
            (pd,) = reviewers
            assert (pd, RDF.type, ILADUB.PromotionDecision) in out
    moved = len(PORTS) * len(ROWS)
    assert res.records == today.records
    assert res.grounded == today.grounded + moved
    assert res.proposed == today.proposed - moved


def test_flag_join_is_page_unique(tmp_path):
    """Review Focus #2, the join-key trap (§ 12). Two pages each carry `htable1-bandcap0` and
    `htable3-bandcap0`. Page 0's captions are commodities, grounded in pass 1 by their scheme;
    page 1's are ports, quarantined. Only page 1's group is flagged: a join on the region's local
    name would also flag page 0's, whose local names carry page 1's quarantine verdicts."""
    doc = _stacked(Graph(), 0, ["Wheat", "Barley"], notice=False)
    _stacked(doc, 1, ["GERALDTON", "KWINANA"], notice=False)
    kp = _CountingKindProposer()
    res, out = _ground(doc, tmp_path, kind_proposer=kp)
    assert kp.asked == [["GERALDTON", "KWINANA"]]
    # The proposer count alone cannot see page 0 being flagged: the commodity scheme admits
    # Wheat and Barley whole-set, so the cascade would settle page 0 at arm 2 without asking it
    # (measured in this task's falsification). What a flag always leaves is the cascade's own
    # candidate, minted at the split-key-naming region on EVERY arm — so the groups that reached
    # the cascade are exactly the surface texts there.
    naming = URIRef("urn:iladub:region:split-key-naming")
    reached = {str(out.value(c, ILADUB.surfaceText))
               for c in out.subjects(ILADUB.fromRegion, naming)}
    assert reached == {"GERALDTON, KWINANA"}, reached
    for label in ("Wheat", "Barley", "GERALDTON", "KWINANA"):
        for c in _cands_with_text(out, label):
            assert len(set(out.subjects(ILADUB.reviews, c))) == 1, (label, c)


def test_membrane_conforms_after_pass2(tmp_path):
    """The promotion membrane (`validate_shapes=True`) holds after pass 2, and pass 2 really ran:
    each record's port is its caption grounded to the member's reference row, by a decision that
    is `dec:partOf` the group's decision."""
    doc = _stacked(Graph(), 0, PORTS)
    res, out = _ground(doc, tmp_path, validate=True)
    group_pds = {pd for pd in out.subjects(RDF.type, ILADUB.PromotionDecision)
                 if (pd, DEC.regarding, CBH.port) in out}
    assert len(group_pds) == 1, group_pds
    (group_pd,) = group_pds
    for label in PORTS:
        cands = _cands_with_text(out, label)
        for c in cands:
            (pd,) = out.subjects(ILADUB.reviews, c)
            assert pd != group_pd
            assert (pd, DEC.partOf, group_pd) in out
            assert (pd, DEC.consideredEvidence, group_pd) not in out
            (gn,) = out.objects(pd, DEC.produced)
            assert (gn, ILADUB.groundsTo, URIRef(EXPECTED_ROWS[label])) in out
    ported = {(s, str(o)) for s, o in out.subject_objects(CBH.port)}
    assert {v for _s, v in ported} == set(PORTS)
    assert len(ported) == len(PORTS) * len(ROWS)


# --- refusals move nothing ------------------------------------------------------------------

def test_refused_group_moves_nothing(tmp_path):
    """F4 at the feed: the proposer cannot tell, so the cascade refuses and pass 2 promotes no
    record. The tally is today's, and every port candidate stays unreviewed."""
    doc = _stacked(Graph(), 0, PORTS)
    today, _ = _ground(doc, tmp_path, with_reference=False)
    res, out = _ground(doc, tmp_path, kind="CANNOT_TELL")
    assert (res.grounded, res.proposed) == (today.grounded, today.proposed)
    for label in PORTS:
        for c in _cands_with_text(out, label):
            assert not set(out.subjects(ILADUB.reviews, c)), (label, c)
    assert not set(out.subject_objects(CBH.port))


def test_notice_group_stays_proposed(tmp_path):
    """The captionRow-1 notices form an isomorphic group too (spec § 12): O2 refuses it, so its
    candidates stay unreviewed while the port group's are promoted."""
    doc = _stacked(Graph(), 0, PORTS)
    _res, out = _ground(doc, tmp_path)
    for i in range(len(PORTS)):
        cands = _cands_with_text(out, f"{NOTICE} {i}")
        assert len(cands) == len(ROWS)
        for c in cands:
            assert not set(out.subjects(ILADUB.reviews, c)), c
