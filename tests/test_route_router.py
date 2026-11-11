"""The router: ladder, extents, trace (document-router plan, Task 6). No model is ever called here."""
import hashlib
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import PROV, XSD

pytest.importorskip("pypdfium2")
canvas = pytest.importorskip("reportlab.pdfgen.canvas")

import iladub.route.__main__ as cli  # noqa: E402
from iladub.route import router as R  # noqa: E402
from iladub.route.lines import ROUTE, extract_lines  # noqa: E402
from iladub.route.oracle import DEC, BoundaryAnswer, DoctypeAnswer  # noqa: E402
from iladub.route.proposers import Proposed  # noqa: E402
from iladub.route.rules import write_back_boundary, write_back_doctype  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
MODEL = "fake-model"

SELLER, BUYER, DELIVER = "Sellers: ACME SA", "Buyers: Beta Ltd", "The Sellers shall deliver the goods"
SELLER2, BUYER2, DELIVER2 = "Lessor: Gamma AG", "Lessee: Delta SpA", "The Lessee shall pay the rent"
HEADING = "Rules for sampling"


def _pdf(pages):
    """One page per list of strings, top to bottom; an empty list is a page with no text."""
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for strings in pages:
        for k, text in enumerate(strings):
            c.drawString(72, 800 - 20 * k, text)
        c.showPage()
    c.save()
    return buf.getvalue()


def _ids(listing):
    return {row.split("\t", 1)[1]: int(row.split("\t", 1)[0]) for row in listing.split("\n")}


def _continues(listing, tail):
    return BoundaryAnswer("CONTINUES", None, (0,))


def _starts_at(text):
    def answer(listing, tail):
        ids = _ids(listing)
        if text in ids:
            return BoundaryAnswer("STARTS", ids[text], (ids[text],))
        return BoundaryAnswer("CONTINUES", None, (0,))
    return answer


ILADUB = Namespace("https://w3id.org/iladub#")
RULES_AGENT = URIRef("urn:iladub:route:agent:rules")


def _read_doctype(listing, admitted):
    """Reads what a person would: a heading of another kind, or the parties and a commitment."""
    ids = _ids(listing)
    if HEADING in ids:
        return DoctypeAnswer("OTHER", (), (), (ids[HEADING],), "sampling rules", None, 0.8)
    for party_a, party_b, commitment in ((SELLER, BUYER, DELIVER), (SELLER2, BUYER2, DELIVER2)):
        if party_a in ids:
            return DoctypeAnswer("CONTRACT", (ids[party_a], ids[party_b]), (ids[commitment],), (), None, None)
    return DoctypeAnswer("REFUSES", (), (), (), None, None)


class Fake:
    """A proposer with scripted answers; an answer of None is no answer."""

    def __init__(self, boundary=_continues, doctype=_read_doctype, model=MODEL, client="RouterHaiku"):
        self.client, self.model = client, model
        self._boundary, self._doctype = boundary, doctype
        self.boundary_calls, self.doctype_calls = [], []

    def boundary(self, listing, previous_tail):
        self.boundary_calls.append((listing, previous_tail))
        got = self._boundary(listing, previous_tail)
        return None if got is None else Proposed(got, self.model)

    def doctype(self, listing, admitted):
        self.doctype_calls.append((listing, list(admitted)))
        got = self._doctype(listing, admitted)
        return None if got is None else Proposed(got, self.model)


class Untouchable:
    client = "RouterHaiku"

    def boundary(self, listing, previous_tail):
        raise AssertionError("the proposer must not be asked")

    def doctype(self, listing, admitted):
        raise AssertionError("the proposer must not be asked")


def _route(pdf, proposers, *, learn=False, rules=None, admitted=()):
    return R.route(pdf, learn=learn, proposers=proposers,
                   rules=Graph() if rules is None else rules, admitted=list(admitted))


def _docs(g):
    return sorted(g.subjects(RDF.type, ROUTE.Document), key=lambda d: int(g.value(d, ROUTE.order)))


def _boundary(g, page):
    (holon,) = [h for h in g.subjects(RDF.type, ROUTE.BoundaryDecision) if int(g.value(h, ROUTE.aboutPage)) == page]
    return holon


def _doctype(g, doc):
    (holon,) = list(g.subjects(ROUTE.aboutDocument, doc))
    return holon


def _at(g, line):
    return int(g.value(line, ROUTE.onPage)), int(g.value(line, ROUTE.lineIndex))


def test_given_start_cites_the_topmost_line_not_the_first_listed():
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 30, "Page 1 of 2")           # a footer, drawn (so listed) first
    for k, text in enumerate([SELLER, BUYER, DELIVER]):
        c.drawString(72, 800 - 20 * k, text)
    c.showPage()
    c.drawString(72, 800, "Clause 2 of the same contract")
    c.showPage()
    c.save()
    pdf = buf.getvalue()
    lines = [ln for ln in extract_lines(pdf) if ln.page == 1]
    assert lines[0].top > lines[1].top             # the footer is listed first
    top = min(lines, key=lambda ln: ln.top)
    g = _route(pdf, [Fake()])
    (doc,) = _docs(g)
    assert _at(g, g.value(doc, ROUTE.startsAt)) == (1, top.index)
    assert _at(g, g.value(_boundary(g, 1), PROV.used)) == (1, top.index)


CONTRACT_2P = [[SELLER, BUYER, DELIVER], ["Clause 2 of the same contract"]]


def test_single_contract():
    g = _route(_pdf(CONTRACT_2P), [Fake()])
    (doc,) = _docs(g)
    assert (doc, RDF.type, ROUTE.ContractDocument) in g
    assert _at(g, g.value(doc, ROUTE.startsAt)) == (1, 0)
    assert _at(g, g.value(doc, ROUTE.endsAt)) == (2, 0)
    assert len(list(g.subjects(RDF.type, ROUTE.BoundaryDecision))) == 2
    assert len(list(g.subjects(RDF.type, ROUTE.DoctypeDecision))) == 1

    given = _boundary(g, 1)
    assert g.value(given, ROUTE.rung) == ROUTE.GivenRung
    assert g.value(given, DEC.chosen) == ROUTE.StartsOption
    assert g.value(given, ROUTE.admittedBy) is None
    assert g.value(given, PROV.used) == g.value(doc, ROUTE.startsAt)

    p2 = _boundary(g, 2)
    assert g.value(p2, DEC.chosen) == ROUTE.ContinuesOption
    assert g.value(p2, ROUTE.rung) == ROUTE.HaikuRung
    assert g.value(p2, ROUTE.modelId) == Literal(MODEL)
    assert g.value(p2, ROUTE.admittedBy) == ROUTE.BoundaryOracle

    t = _doctype(g, doc)
    assert g.value(t, DEC.chosen) == ROUTE.ContractOption
    assert g.value(t, ROUTE.admittedBy) == ROUTE.ChecklistOracle
    assert g.value(t, ROUTE.modelId) == Literal(MODEL)
    assert sorted(_at(g, u) for u in g.objects(t, PROV.used)) == [(1, 0), (1, 1), (1, 2)]
    assert str(g.value(t, DEC.rationale)) == (
        f"contract: parties p1 l0, p1 l1; commitment p1 l2; decided by {MODEL}; "
        "admitted by the contract checklist")


def test_doctype_positions_span_the_extent_not_the_page():
    """A doctype answer numbers the extent, so position 3 is p2 l0 here, not a fourth line of p1."""
    g = _route(_pdf([[SELLER, BUYER, "Preamble"], [DELIVER]]), [Fake()])
    (doc,) = _docs(g)
    t = _doctype(g, doc)
    assert sorted(_at(g, u) for u in g.objects(t, PROV.used)) == [(1, 0), (1, 1), (2, 0)]
    assert "commitment p2 l0" in str(g.value(t, DEC.rationale))


def test_mid_page_start():
    pages = [[SELLER, BUYER, DELIVER], ["Last clause of the contract", "Signed by both", HEADING, "Rule 1"]]
    fake = Fake(boundary=_starts_at(HEADING))
    g = _route(_pdf(pages), [fake])
    first, second = _docs(g)
    assert _at(g, g.value(second, ROUTE.startsAt)) == (2, 2)
    assert _at(g, g.value(second, ROUTE.endsAt)) == (2, 3)
    assert _at(g, g.value(first, ROUTE.endsAt)) == (2, 1)
    assert (first, RDF.type, ROUTE.ContractDocument) in g
    assert (second, RDF.type, ROUTE.ContractDocument) not in g
    assert g.value(_doctype(g, second), DEC.chosen) == ROUTE.NotAContractOption
    assert g.value(_doctype(g, second), ROUTE.admittedBy) == ROUTE.ChecklistOracle
    assert g.value(_boundary(g, 2), DEC.chosen) == ROUTE.StartsOption
    # Each proposer saw its own extent, renumbered from 0.
    assert fake.doctype_calls[1][0] == f"0\t{HEADING}\n1\tRule 1"
    (proposed,) = list(g.subjects(RDF.type, ROUTE.ProposedType))
    assert g.value(proposed, RDFS.label) == Literal("sampling rules")
    assert g.value(proposed, ROUTE.proposedFor) == second


SAME_KIND = [[SELLER, BUYER, DELIVER], [SELLER2, BUYER2, DELIVER2]]


def test_split_refused_withdraws_both():
    """Two contracts of one kind with no restart: the split oracle refuses, so nothing is asserted
    about that start and neither document is typed. They are not merged into one either."""
    g = _route(_pdf(SAME_KIND), [Fake(boundary=_starts_at(SELLER2))])
    first, second = _docs(g)
    assert list(g.subjects(RDF.type, ROUTE.ContractDocument)) == []
    assert list(g.subjects(RDF.type, ROUTE.ProposedType)) == []
    for doc in (first, second):
        t = _doctype(g, doc)
        assert g.value(t, DEC.chosen) == ROUTE.RefusedOption
        assert g.value(t, ROUTE.refusalReason) == Literal("split-refused")
        assert g.value(t, ROUTE.admittedBy) is None
    withdrawn = _boundary(g, 2)
    assert g.value(withdrawn, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(withdrawn, ROUTE.refusalReason) == Literal("split-refused")
    assert g.value(withdrawn, ROUTE.admittedBy) is None
    # The withdrawn start is asserted nowhere: not as the second's start, not as the first's end.
    assert g.value(first, ROUTE.startsAt) is not None
    assert g.value(first, ROUTE.endsAt) is None
    assert g.value(second, ROUTE.startsAt) is None


def test_split_admitted_by_verbatim_restart():
    """The twin of the refusal above: the same two contracts with a restart line are two documents."""
    title = "SALE CONTRACT"
    pages = [[title, SELLER, BUYER, DELIVER], [title, SELLER2, BUYER2, DELIVER2]]
    g = _route(_pdf(pages), [Fake(boundary=_restart_on_page_two(title))])
    assert len(list(g.subjects(RDF.type, ROUTE.ContractDocument))) == 2
    first, second = _docs(g)
    assert _at(g, g.value(second, ROUTE.startsAt)) == (2, 0)
    assert _at(g, g.value(first, ROUTE.endsAt)) == (1, 3)


def _restart_on_page_two(title):
    def answer(listing, tail):
        return BoundaryAnswer("STARTS", _ids(listing)[title], (_ids(listing)[title],))
    return answer


def test_refused_doctype_spreads_through_the_split_and_keeps_its_own_reason():
    def doctype(listing, admitted):
        return None if HEADING in _ids(listing) else _read_doctype(listing, admitted)
    pages = [[SELLER, BUYER, DELIVER], [HEADING, "Rule 1"]]
    g = _route(_pdf(pages), [Fake(boundary=_starts_at(HEADING), doctype=doctype)])
    first, second = _docs(g)
    assert list(g.subjects(RDF.type, ROUTE.ContractDocument)) == []
    assert g.value(_doctype(g, first), ROUTE.refusalReason) == Literal("split-refused")
    assert g.value(_doctype(g, second), ROUTE.refusalReason) == Literal("no-admitted-answer")


def test_blank_page_is_absorbed():
    fake = Fake()
    g = _route(_pdf([[SELLER, BUYER, DELIVER], [], ["Clause 2"]]), [fake])
    (doc,) = _docs(g)
    assert _at(g, g.value(doc, ROUTE.endsAt)) == (3, 0)
    assert sorted(int(g.value(h, ROUTE.aboutPage)) for h in g.subjects(RDF.type, ROUTE.BoundaryDecision)) == [1, 3]
    assert len(fake.boundary_calls) == 1
    assert fake.boundary_calls[0] == ("0\tClause 2", f"{SELLER}\n{BUYER}\n{DELIVER}")


def test_blank_first_page_gives_the_first_lined_page():
    g = _route(_pdf([[], [SELLER, BUYER, DELIVER]]), [Fake()])
    assert g.value(_boundary(g, 2), ROUTE.rung) == ROUTE.GivenRung
    assert _at(g, g.value(_docs(g)[0], ROUTE.startsAt)) == (2, 0)


def test_scan_refuses_whole_pdf():
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.rect(72, 72, 300, 300, fill=1)
    c.showPage()
    c.save()
    g = _route(buf.getvalue(), [Untouchable()])
    (holon,) = list(g.subjects(RDF.type, ROUTE.BoundaryDecision))
    assert g.value(holon, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(holon, ROUTE.refusalReason) == Literal("no-text-layer")
    assert g.value(holon, ROUTE.rung) is None
    assert _docs(g) == []
    assert list(g.subjects(RDF.type, ROUTE.DoctypeDecision)) == []
    assert list(g.subjects(RDF.type, ROUTE.Line)) == []


def test_refused_page_stops_extents_there():
    """Pages 1-2 are one document; page 3 gets no answer, so nothing is asserted from it on, and the
    proposers are not asked about page 4: what they said could assert nothing."""
    calls = []

    def boundary(listing, tail):
        calls.append(listing)
        return None if "Page three" in listing else BoundaryAnswer("CONTINUES", None, (0,))

    pages = [[SELLER, BUYER, DELIVER], ["Page two"], ["Page three"], ["Page four"]]
    g = _route(_pdf(pages), [Fake(boundary=boundary)])
    first, tail = _docs(g)
    assert (first, RDF.type, ROUTE.ContractDocument) in g
    # The refused page may have continued it: its start and type stand, its end is not known.
    assert _at(g, g.value(first, ROUTE.startsAt)) == (1, 0)
    assert g.value(first, ROUTE.endsAt) is None
    assert g.value(tail, ROUTE.startsAt) is None and g.value(tail, ROUTE.endsAt) is None
    t = _doctype(g, tail)
    assert g.value(t, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(t, ROUTE.refusalReason) == Literal("boundary-refused")
    assert len(calls) == 2
    assert g.value(_boundary(g, 3), ROUTE.refusalReason) == Literal("no-admitted-answer")
    assert g.value(_boundary(g, 4), ROUTE.refusalReason) == Literal("boundary-refused")
    assert g.value(_boundary(g, 4), ROUTE.modelId) is None
    # Nothing answered, so no rung names itself, and the rationale says who did not answer.
    for holon in (_boundary(g, 3), _boundary(g, 4), t):
        assert g.value(holon, ROUTE.rung) is None
    assert "no rule and no proposer answered" in str(g.value(_boundary(g, 3), DEC.rationale))


def test_off_page_answer_is_refused_and_the_next_proposer_is_asked():
    wild = Fake(boundary=lambda listing, tail: BoundaryAnswer("CONTINUES", None, (99,)), model="wild")
    silent = Fake(boundary=lambda listing, tail: None, model="silent")
    good = Fake(model="good")
    g = _route(_pdf(CONTRACT_2P), [silent, wild, good])
    assert (len(silent.boundary_calls), len(wild.boundary_calls), len(good.boundary_calls)) == (1, 1, 1)
    assert g.value(_boundary(g, 2), ROUTE.modelId) == Literal("good")


def test_no_admitted_answer_refuses_the_page_naming_the_last_model():
    wild = Fake(boundary=lambda listing, tail: BoundaryAnswer("CONTINUES", None, (99,)), model="wild")
    g = _route(_pdf(CONTRACT_2P), [wild])
    p2 = _boundary(g, 2)
    assert g.value(p2, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(p2, ROUTE.modelId) == Literal("wild")
    assert g.value(p2, ROUTE.rung) == ROUTE.HaikuRung
    assert "the boundary oracle did not admit the answer from wild" in str(g.value(p2, DEC.rationale))


def test_model_outage_is_not_a_rule_refusal():
    silent = Fake(boundary=lambda listing, tail: None, doctype=lambda listing, admitted: None)
    g = _route(_pdf(CONTRACT_2P), [silent])
    (doc, _tail) = _docs(g)
    for holon in (_boundary(g, 2), _doctype(g, doc)):
        assert g.value(holon, DEC.chosen) == ROUTE.RefusedOption
        assert g.value(holon, ROUTE.rung) is None
        assert g.value(holon, DEC.decidedBy) != RULES_AGENT
        assert "no rule and no proposer answered" in str(g.value(holon, DEC.rationale))


def test_contract_without_second_party_is_refused_not_other():
    """A missing party supports a refusal, never a "not a contract"."""
    fake = Fake(doctype=lambda listing, admitted: DoctypeAnswer("CONTRACT", (0,), (1,), (), None, None))
    g = _route(_pdf([[SELLER, DELIVER]]), [fake])
    (doc,) = _docs(g)
    t = _doctype(g, doc)
    assert g.value(t, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(t, ROUTE.refusalReason) == Literal("no-admitted-answer")
    assert (doc, RDF.type, ROUTE.ContractDocument) not in g
    # The extent is still known: only the type was refused.
    assert g.value(doc, ROUTE.startsAt) is not None and g.value(doc, ROUTE.endsAt) is not None


def test_admitted_type_is_used_instead_of_a_proposal():
    def doctype(listing, admitted):
        assert admitted == ["RulesDocument"]
        return DoctypeAnswer("OTHER", (), (), (0,), None, "RulesDocument")
    g = _route(_pdf([[HEADING]]), [Fake(doctype=doctype)], admitted=["RulesDocument"])
    (doc,) = _docs(g)
    assert (doc, RDF.type, ROUTE.RulesDocument) in g
    assert list(g.subjects(RDF.type, ROUTE.ProposedType)) == []


def test_type_nobody_admitted_is_refused():
    fake = Fake(doctype=lambda listing, admitted: DoctypeAnswer("OTHER", (), (), (0,), None, "RulesDocument"))
    g = _route(_pdf([[HEADING]]), [fake])
    (doc,) = _docs(g)
    assert g.value(_doctype(g, doc), DEC.chosen) == ROUTE.RefusedOption
    assert (doc, RDF.type, ROUTE.RulesDocument) not in g


def _rules_for(pages):
    """Rules firing on `pages`: page 2 continues, and the whole text is a contract."""
    lines = extract_lines(_pdf(pages))
    page_two = [ln for ln in lines if ln.page == 2]
    rules = Graph()
    write_back_boundary(BoundaryAnswer("CONTINUES", None, (0,)), page_two, rules)
    write_back_doctype(DoctypeAnswer("CONTRACT", (0, 1), (2,), (), None, None), lines, rules)
    return rules


def test_rule_rung_decides_before_models():
    g = _route(_pdf(CONTRACT_2P), [Untouchable()], rules=_rules_for(CONTRACT_2P))
    (doc,) = _docs(g)
    assert (doc, RDF.type, ROUTE.ContractDocument) in g
    for holon in (_boundary(g, 2), _doctype(g, doc)):
        assert g.value(holon, ROUTE.rung) == ROUTE.RuleRung
        assert g.value(holon, ROUTE.modelId) is None
        assert g.value(holon, ROUTE.admittedBy) is not None
    assert "decided by a written-back rule" in str(g.value(_doctype(g, doc), DEC.rationale))


def test_rule_answer_is_disposed_by_the_oracle():
    """A rule proposes: one that cannot pass the checklist (one party) falls through to the model."""
    rules = Graph()
    pages = [[SELLER, BUYER, DELIVER]]
    write_back_doctype(DoctypeAnswer("CONTRACT", (0,), (2,), (), None, None), extract_lines(_pdf(pages)), rules)
    fake = Fake()
    g = _route(_pdf(pages), [fake], rules=rules)
    (doc,) = _docs(g)
    assert len(fake.doctype_calls) == 1
    assert g.value(_doctype(g, doc), ROUTE.rung) == ROUTE.HaikuRung


def test_refused_rule_answer_stays_on_the_rule_rung():
    rules = Graph()
    pages = [[SELLER, BUYER, DELIVER]]
    write_back_doctype(DoctypeAnswer("CONTRACT", (0,), (2,), (), None, None), extract_lines(_pdf(pages)), rules)
    g = _route(_pdf(pages), [], rules=rules)
    t = _doctype(g, _docs(g)[0])
    assert g.value(t, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(t, ROUTE.rung) == ROUTE.RuleRung
    assert g.value(t, DEC.decidedBy) == RULES_AGENT
    assert "did not admit the answer from a written-back rule" in str(g.value(t, DEC.rationale))


def test_withdrawn_rule_answer_says_a_rule_decided_in_both_places():
    lines = extract_lines(_pdf(SAME_KIND))
    first, second = [ln for ln in lines if ln.page == 1], [ln for ln in lines if ln.page == 2]
    rules = Graph()
    write_back_boundary(BoundaryAnswer("STARTS", 0, (0,)), second, rules)
    for extent in (first, second):
        write_back_doctype(DoctypeAnswer("CONTRACT", (0, 1), (2,), (), None, None), extent, rules)
    g = _route(_pdf(SAME_KIND), [Untouchable()], rules=rules)
    withdrawn = _boundary(g, 2)
    assert g.value(withdrawn, ROUTE.refusalReason) == Literal("split-refused")
    assert g.value(withdrawn, DEC.decidedBy) == RULES_AGENT
    assert "a written-back rule" in str(g.value(withdrawn, DEC.rationale))
    (doc, _second) = _docs(g)
    assert g.value(_doctype(g, doc), DEC.decidedBy) == RULES_AGENT
    assert "a written-back rule" in str(g.value(_doctype(g, doc), DEC.rationale))


def test_learn_false_never_writes_rules():
    rules = Graph()
    _route(_pdf(CONTRACT_2P), [Fake()], rules=rules, learn=False)
    assert len(rules) == 0


def test_learn_writes_model_answers():
    rules = Graph()
    _route(_pdf(CONTRACT_2P), [Fake()], rules=rules, learn=True)
    assert len(list(rules.subjects(RDF.type, ROUTE.BoundaryRule))) == 1
    assert len(list(rules.subjects(RDF.type, ROUTE.DoctypeRule))) == 1
    # What was learned decides the same PDF with no model.
    g = _route(_pdf(CONTRACT_2P), [Untouchable()], rules=rules)
    assert g.value(_doctype(g, _docs(g)[0]), ROUTE.rung) == ROUTE.RuleRung


def test_learn_never_writes_rule_answers():
    rules = _rules_for(CONTRACT_2P)
    before = set(rules)
    _route(_pdf(CONTRACT_2P), [Untouchable()], rules=rules, learn=True)
    assert set(rules) == before


def test_learn_never_writes_what_the_split_withdrew():
    """Controller ruling: the withdrawn start and its two refused extents teach nothing; the CONTINUES
    answer on a page the split did not touch still does."""
    pages = [[SELLER, BUYER, DELIVER], ["Second page"], [SELLER2, BUYER2, DELIVER2]]
    rules = Graph()
    _route(_pdf(pages), [Fake(boundary=_starts_at(SELLER2))], rules=rules, learn=True)
    assert list(rules.subjects(RDF.type, ROUTE.DoctypeRule)) == []
    assert {str(o) for o in rules.objects(None, ROUTE.verdict)} == {str(ROUTE.ContinuesOption)}
    assert len(list(rules.subjects(RDF.type, ROUTE.BoundaryRule))) == 1


def _starts_at_any(*texts):
    def answer(listing, tail):
        ids = _ids(listing)
        for text in texts:
            if text in ids:
                return BoundaryAnswer("STARTS", ids[text], (ids[text],))
        return BoundaryAnswer("CONTINUES", None, (0,))
    return answer


def test_chain_with_one_withdrawn_and_one_surviving_start():
    """Contract | contract | rules: the first start fails the split (same kind, no restart), the second
    passes (kinds differ). Doc 2 loses its start and keeps the end the survivor gives it."""
    pages = [[SELLER, BUYER, DELIVER], [SELLER2, BUYER2, DELIVER2], [HEADING, "Rule 1"]]
    rules = Graph()
    g = _route(_pdf(pages), [Fake(boundary=_starts_at_any(SELLER2, HEADING))], rules=rules, learn=True)
    one, two, three = _docs(g)
    assert _at(g, g.value(one, ROUTE.startsAt)) == (1, 0) and g.value(one, ROUTE.endsAt) is None
    assert g.value(two, ROUTE.startsAt) is None and _at(g, g.value(two, ROUTE.endsAt)) == (2, 2)
    assert _at(g, g.value(three, ROUTE.startsAt)) == (3, 0) and _at(g, g.value(three, ROUTE.endsAt)) == (3, 1)
    for doc in (one, two):
        assert g.value(_doctype(g, doc), ROUTE.refusalReason) == Literal("split-refused")
    assert g.value(_doctype(g, three), DEC.chosen) == ROUTE.NotAContractOption
    assert g.value(_boundary(g, 2), ROUTE.refusalReason) == Literal("split-refused")
    assert g.value(_boundary(g, 3), DEC.chosen) == ROUTE.StartsOption
    # Write-back keeps only the survivor: its start and its type.
    heading_sha = hashlib.sha256(HEADING.encode("utf-8")).hexdigest()
    (boundary_rule,) = list(rules.subjects(RDF.type, ROUTE.BoundaryRule))
    assert rules.value(boundary_rule, ROUTE.cueSha) == Literal(heading_sha)
    assert rules.value(boundary_rule, ROUTE.verdict) == ROUTE.StartsOption
    (doctype_rule,) = list(rules.subjects(RDF.type, ROUTE.DoctypeRule))
    assert rules.value(doctype_rule, ROUTE.verdict) == ROUTE.NotAContractOption


def test_refused_tail_after_an_admitted_start():
    def boundary(listing, tail):
        return None if "Page three" in listing else _starts_at(HEADING)(listing, tail)
    pages = [[SELLER, BUYER, DELIVER], [HEADING, "Rule 1"], ["Page three"]]
    g = _route(_pdf(pages), [Fake(boundary=boundary)])
    one, two, tail = _docs(g)
    assert _at(g, g.value(one, ROUTE.endsAt)) == (1, 2)
    assert (one, RDF.type, ROUTE.ContractDocument) in g
    assert _at(g, g.value(two, ROUTE.startsAt)) == (2, 0) and g.value(two, ROUTE.endsAt) is None
    assert g.value(_doctype(g, two), DEC.chosen) == ROUTE.NotAContractOption
    assert g.value(tail, ROUTE.startsAt) is None
    assert g.value(_doctype(g, tail), ROUTE.refusalReason) == Literal("boundary-refused")


def test_mid_page_withdrawn_start():
    """The split sees the page cut at the proposed line; once withdrawn that line is asserted nowhere."""
    pages = [[SELLER, BUYER, DELIVER], ["Last clause", SELLER2, BUYER2, DELIVER2]]
    fake = Fake(boundary=_starts_at(SELLER2))
    g = _route(_pdf(pages), [fake])
    one, two = _docs(g)
    assert fake.doctype_calls[1][0].startswith(f"0\t{SELLER2}")
    assert "Last clause" in fake.doctype_calls[0][0]
    assert g.value(one, ROUTE.endsAt) is None and g.value(two, ROUTE.startsAt) is None
    assert _at(g, g.value(two, ROUTE.endsAt)) == (2, 3)
    withdrawn = _boundary(g, 2)
    assert g.value(withdrawn, ROUTE.refusalReason) == Literal("split-refused")
    assert [_at(g, u) for u in g.objects(withdrawn, PROV.used)] == [(2, 1)]
    assert list(g.subjects(RDF.type, ROUTE.ContractDocument)) == []


def _shapes(*names):
    shapes = Graph()
    for name in names:
        shapes.parse(REPO / "vocab" / "shapes" / name, format="turtle")
    return shapes


def _inferable(g):
    data = Graph()
    data += g
    for name in ("route.ttl", "dec.ttl", "iladub.ttl"):
        data.parse(REPO / "vocab" / "ontology" / name, format="turtle")
    return data


def test_proposed_type_is_a_conforming_candidate():
    g = _route(_pdf([["Preamble", HEADING, "Rule 1"]]), [Fake()])
    (proposed,) = list(g.subjects(RDF.type, ROUTE.ProposedType))
    assert g.value(proposed, ILADUB.surfaceText) == Literal("sampling rules")   # the label, never the line
    align = Graph().parse(REPO / "vocab" / "ontology" / "route-align.ttl", format="turtle")
    assert g.value(proposed, ILADUB.suggestedAnchor) == align.value(ROUTE.Document, RDFS.subClassOf)
    assert g.value(proposed, ILADUB.suggestedBy) == g.value(_doctype(g, _docs(g)[0]), DEC.decidedBy)
    assert g.value(proposed, ILADUB.confidence) == Literal("0.8", datatype=XSD.decimal)
    assert g.value(proposed, ILADUB.status) == ILADUB.proposed
    assert [_at(g, r) for r in g.objects(proposed, ILADUB.fromRegion)] == [(1, 1)]
    conforms, _, text = validate(_inferable(g), shacl_graph=_shapes("iladub-shapes.ttl"),
                                 inference="rdfs", advanced=True)
    assert conforms, text
    # The shape does bite here: the same node without its confidence fails it.
    g.remove((proposed, ILADUB.confidence, None))
    assert not validate(_inferable(g), shacl_graph=_shapes("iladub-shapes.ttl"),
                        inference="rdfs", advanced=True)[0]


def test_router_source_holds_no_gist_iri():
    assert "semanticarts" not in (REPO / "src" / "iladub" / "route" / "router.py").read_text(encoding="utf-8")


@pytest.mark.parametrize("confidence", [None, -0.1, 1.5, float("nan"), float("inf")])
def test_no_usable_confidence_no_candidate_but_the_negative_stands(confidence):
    fake = Fake(doctype=lambda listing, admitted: DoctypeAnswer("OTHER", (), (), (0,), "rules", None, confidence))
    g = _route(_pdf([[HEADING]]), [fake])
    assert list(g.subjects(RDF.type, ROUTE.ProposedType)) == []
    assert list(g.subjects(RDF.type, ILADUB.CandidateConcept)) == []
    assert list(g.objects(None, ILADUB.confidence)) == []
    assert g.value(_doctype(g, _docs(g)[0]), DEC.chosen) == ROUTE.NotAContractOption


@pytest.mark.parametrize("confidence", [0, 1, 0.0, 1.0])
def test_the_ends_of_the_range_are_confidences(confidence):
    fake = Fake(doctype=lambda listing, admitted: DoctypeAnswer("OTHER", (), (), (0,), "rules", None, confidence))
    assert len(list(_route(_pdf([[HEADING]]), [fake]).subjects(RDF.type, ROUTE.ProposedType))) == 1


def test_no_label_no_candidate_but_the_negative_stands():
    fake = Fake(doctype=lambda listing, admitted: DoctypeAnswer("OTHER", (), (), (0,), None, None, 0.8))
    g = _route(_pdf([[HEADING]]), [fake])
    assert list(g.subjects(RDF.type, ROUTE.ProposedType)) == []
    assert g.value(_doctype(g, _docs(g)[0]), DEC.chosen) == ROUTE.NotAContractOption


def test_output_conforms_to_membrane():
    """Independently of the router's own guard: every outcome together, one graph per PDF."""
    outcomes = [
        _route(_pdf(CONTRACT_2P), [Fake()]),
        _route(_pdf([[SELLER, BUYER, DELIVER], [HEADING]]), [Fake(boundary=_starts_at(HEADING))]),
        _route(_pdf(SAME_KIND), [Fake(boundary=_starts_at(SELLER2))]),
        _route(_pdf([[SELLER, BUYER, DELIVER], ["a"], ["b"]]), [Fake(boundary=lambda listing, tail: None)]),
        _route(_pdf([[]]), []),
        _route(_pdf(CONTRACT_2P), [Untouchable()], rules=_rules_for(CONTRACT_2P)),
    ]
    shapes = _shapes("route-shapes.ttl", "dec-shapes.ttl", "iladub-shapes.ttl")
    for g in outcomes:
        conforms, _, text = validate(_inferable(g), shacl_graph=shapes, inference="rdfs", advanced=True)
        assert conforms, text


def test_nonconforming_output_raises_and_teaches_nothing(monkeypatch):
    """A rule rung carrying a model id breaks S2. The guard raises before anything is written back."""
    monkeypatch.setitem(R._MODEL_RUNG, "RouterHaiku", ROUTE.RuleRung)
    rules = Graph()
    with pytest.raises(R.MembraneRefusal, match="model identifier"):
        _route(_pdf(CONTRACT_2P), [Fake()], rules=rules, learn=True)
    assert len(rules) == 0


def test_router_guard_applies_the_candidate_shape(monkeypatch):
    """The router's own membrane, not only the test's: a candidate out of range raises."""
    monkeypatch.setattr(R, "_decimal", lambda x: Literal("1.5", datatype=XSD.decimal))
    with pytest.raises(R.MembraneRefusal, match="confidence in"):
        _route(_pdf([[HEADING]]), [Fake()])


def test_unknown_client_raises():
    with pytest.raises(KeyError):
        _route(_pdf(CONTRACT_2P), [Fake(client="RouterNobody")])


@pytest.mark.parametrize("pages", [CONTRACT_2P, CONTRACT_2P[:1]], ids=["boundary", "doctype"])
def test_unknown_client_raises_even_with_no_answer_to_give(pages):
    """A misconfigured proposer with no recording answers None; that must not read as a refusal."""
    silent = Fake(boundary=lambda listing, tail: None, doctype=lambda listing, admitted: None,
                  client="RouterNobody")
    with pytest.raises(KeyError):
        _route(_pdf(pages), [silent])


def test_no_page_text_in_output():
    """A contract and a rules document, learning on. No line's text enters the trace: the candidate's
    surface text is the model's own label (ruled, Task 8 fix 1)."""
    pages = [[SELLER, BUYER, DELIVER], [HEADING, "Rule 1"]]
    rules = Graph()
    g = _route(_pdf(pages), [Fake(boundary=_starts_at(HEADING))], rules=rules, learn=True)
    ttl = g.serialize(format="turtle")
    written = rules.serialize(format="turtle")
    assert len(rules) > 0
    for text in (SELLER, BUYER, DELIVER, HEADING, "Rule 1"):
        assert text not in ttl
        assert text not in written


# --- the CLI ---------------------------------------------------------------------------------------

def _run_cli(monkeypatch, tmp_path, pdf_path, out_name, *flags, proposers=None):
    rules_path = tmp_path / "rules.ttl"
    if not rules_path.exists():
        rules_path.write_text("# header\n", encoding="utf-8")
    monkeypatch.setattr(cli, "RULES_PATH", rules_path)
    monkeypatch.setattr(cli, "default_proposers", lambda: proposers if proposers is not None else [Fake()])
    out = tmp_path / "out" / out_name
    assert cli.main(["run", str(pdf_path), "-o", str(out), *flags]) == 0
    return out, rules_path


def test_route_ignores_file_name(monkeypatch, tmp_path):
    """`route()` takes no name, so the plan's form (same bytes, compare after replacing the source IRI)
    could not fail: nothing can differ. The only place a name exists is the CLI, so that is what runs:
    one byte string under two names, through a multi-page ladder, gives the same triples, the name is
    nowhere in them, and the IRIs do follow the bytes (the control: a different PDF differs)."""
    pdf = _pdf(CONTRACT_2P)
    first = tmp_path / "gafta-contract.pdf"
    second = tmp_path / "rules-notice.pdf"
    other = tmp_path / "other.pdf"
    first.write_bytes(pdf)
    second.write_bytes(pdf)
    other.write_bytes(_pdf(CONTRACT_2P + [["One more page"]]))

    a, _ = _run_cli(monkeypatch, tmp_path, first, "a.ttl")
    b, _ = _run_cli(monkeypatch, tmp_path, second, "b.ttl")
    c, _ = _run_cli(monkeypatch, tmp_path, other, "c.ttl")
    ga, gb, gc = (Graph().parse(p, format="turtle") for p in (a, b, c))
    assert set(ga) == set(gb)
    assert a.read_text(encoding="utf-8") == b.read_text(encoding="utf-8")
    assert "gafta-contract" not in a.read_text(encoding="utf-8")
    assert "rules-notice" not in b.read_text(encoding="utf-8")
    assert set(ga) != set(gc)


def test_cli_without_learn_never_writes_rules(monkeypatch, tmp_path):
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(_pdf(CONTRACT_2P))
    _, rules_path = _run_cli(monkeypatch, tmp_path, pdf, "x.ttl")
    assert rules_path.read_text(encoding="utf-8") == "# header\n"


def test_cli_learn_persists_rules(monkeypatch, tmp_path):
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(_pdf(CONTRACT_2P))
    _, rules_path = _run_cli(monkeypatch, tmp_path, pdf, "x.ttl", "--learn")
    text = rules_path.read_text(encoding="utf-8")
    assert text.startswith("# Written-back router rules")
    persisted = Graph().parse(data=text, format="turtle")
    assert len(list(persisted.subjects(RDF.type, ROUTE.DoctypeRule))) == 1
    assert SELLER not in text
    # The next process starts from what was persisted, and the rules decide with no model.
    out, _ = _run_cli(monkeypatch, tmp_path, pdf, "y.ttl", proposers=[Untouchable()])
    g = Graph().parse(out, format="turtle")
    assert g.value(_doctype(g, _docs(g)[0]), ROUTE.rung) == ROUTE.RuleRung


def test_python_dash_m_runs_with_no_recording_and_no_key(tmp_path):
    """The real entry point: no recording and no live model, so the type is refused and the rules file
    is untouched."""
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(_pdf([[SELLER, BUYER, DELIVER]]))
    out = tmp_path / "x.ttl"
    rules_file = REPO / "readings" / "route" / "rules.ttl"
    before = rules_file.read_bytes()
    env = {k: v for k, v in os.environ.items() if k not in ("BAML_LIVE", "ILADUB_RECORD_READINGS")}
    env["PYTHONPATH"] = str(REPO / "src")
    done = subprocess.run([sys.executable, "-m", "iladub.route", "run", str(pdf), "-o", str(out)],
                          env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    g = Graph().parse(out, format="turtle")
    (doc,) = _docs(g)
    assert g.value(_doctype(g, doc), DEC.chosen) == ROUTE.RefusedOption
    assert rules_file.read_bytes() == before


def test_route_takes_no_name():
    import inspect
    assert list(inspect.signature(R.route).parameters) == ["pdf", "learn", "proposers", "rules", "admitted"]


def test_cli_passes_admitted_types_to_the_proposers(monkeypatch, tmp_path):
    """The owner's admitted types reach `proposer.doctype(..., admitted)`; none admitted, an empty list."""
    pdf = tmp_path / "x.pdf"
    pdf.write_bytes(_pdf(CONTRACT_2P))
    types = tmp_path / "route-types.ttl"
    types.write_text("@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
                     "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n"
                     "@prefix dec: <https://w3id.org/iladub/dec#> .\n"
                     "@prefix iladub: <https://w3id.org/iladub#> .\n"
                     "@prefix route: <https://w3id.org/iladub/route#> .\n"
                     "route:SamplingRules a owl:Class ; rdfs:subClassOf route:Document .\n"
                     "route:d a iladub:PromotionDecision ; dec:produced route:SamplingRules .\n", encoding="utf-8")
    monkeypatch.setattr(cli, "TYPES_PATH", types)
    fake = Fake()
    _run_cli(monkeypatch, tmp_path, pdf, "a.ttl", proposers=[fake])
    assert fake.doctype_calls
    assert all(admitted == ["SamplingRules"] for _, admitted in fake.doctype_calls)
    types.write_text("# header only\n", encoding="utf-8")
    bare = Fake()
    _run_cli(monkeypatch, tmp_path, pdf, "b.ttl", proposers=[bare])
    assert bare.doctype_calls
    assert all(admitted == [] for _, admitted in bare.doctype_calls)


def _label_answer(label):
    def doctype(listing, admitted):
        return DoctypeAnswer("OTHER", (), (), (_ids(listing)[HEADING],), label, None, 0.8)
    return doctype


@pytest.mark.parametrize("label", ["rules for sampling", "  RULES   for\tsampling ", HEADING])
def test_a_label_equal_to_a_whole_line_is_no_candidate(label):
    """A model that quotes a line is not proposing a name: no ProposedType, and the document is
    still not a contract. Equality modulo case and whitespace, not a substring."""
    g = _route(_pdf([[HEADING, "Rule 1"]]), [Fake(doctype=_label_answer(label))])
    assert list(g.subjects(RDF.type, ROUTE.ProposedType)) == []
    assert list(g.subjects(RDF.type, ROUTE.ContractDocument)) == []


@pytest.mark.parametrize("label", ["Rules for sampling harvests", "sampling", "sampling rules for grain"])
def test_a_label_sharing_words_with_a_line_is_still_a_candidate(label):
    g = _route(_pdf([[HEADING, "Rule 1"]]), [Fake(doctype=_label_answer(label))])
    (proposed,) = list(g.subjects(RDF.type, ROUTE.ProposedType))
    assert g.value(proposed, RDFS.label) == Literal(label)
