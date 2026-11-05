"""The router: ladder, extents, trace (document-router plan, Task 6). No model is ever called here."""
import io
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import PROV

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


def _read_doctype(listing, admitted):
    """Reads what a person would: a heading of another kind, or the parties and a commitment."""
    ids = _ids(listing)
    if HEADING in ids:
        return DoctypeAnswer("OTHER", (), (), (ids[HEADING],), "sampling rules", None)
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
    assert _at(g, g.value(first, ROUTE.endsAt)) == (2, 0)
    assert g.value(tail, ROUTE.startsAt) is None and g.value(tail, ROUTE.endsAt) is None
    t = _doctype(g, tail)
    assert g.value(t, DEC.chosen) == ROUTE.RefusedOption
    assert g.value(t, ROUTE.refusalReason) == Literal("boundary-refused")
    assert len(calls) == 2
    assert g.value(_boundary(g, 3), ROUTE.refusalReason) == Literal("no-admitted-answer")
    assert g.value(_boundary(g, 4), ROUTE.refusalReason) == Literal("boundary-refused")
    assert g.value(_boundary(g, 4), ROUTE.modelId) is None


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
    shapes = Graph()
    for name in ("route-shapes.ttl", "dec-shapes.ttl"):
        shapes.parse(REPO / "vocab" / "shapes" / name, format="turtle")
    for g in outcomes:
        data = Graph()
        data += g
        for name in ("route.ttl", "dec.ttl"):
            data.parse(REPO / "vocab" / "ontology" / name, format="turtle")
        conforms, _, text = validate(data, shacl_graph=shapes, inference="rdfs", advanced=True)
        assert conforms, text


def test_nonconforming_output_raises_and_teaches_nothing(monkeypatch):
    """A rule rung carrying a model id breaks S2. The guard raises before anything is written back."""
    monkeypatch.setitem(R._MODEL_RUNG, "RouterHaiku", ROUTE.RuleRung)
    rules = Graph()
    with pytest.raises(R.MembraneRefusal, match="model identifier"):
        _route(_pdf(CONTRACT_2P), [Fake()], rules=rules, learn=True)
    assert len(rules) == 0


def test_unknown_client_raises():
    with pytest.raises(KeyError):
        _route(_pdf(CONTRACT_2P), [Fake(client="RouterNobody")])


def test_no_page_text_in_output():
    pages = [[SELLER, BUYER, DELIVER], [HEADING, "Rule 1"]]
    ttl = _route(_pdf(pages), [Fake(boundary=_starts_at(HEADING))]).serialize(format="turtle")
    for text in (SELLER, BUYER, DELIVER, HEADING, "Rule 1"):
        assert text not in ttl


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
