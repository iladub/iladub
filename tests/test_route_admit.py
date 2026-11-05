"""The owner admits or refuses a proposed document type (document-router plan, Task 8)."""
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import OWL, PROV, XSD

import iladub.route.__main__ as cli
from iladub.route import admit as A
from iladub.route.lines import ROUTE
from iladub.route.oracle import DEC
from iladub.route.router import ILADUB, MembraneRefusal, _gist_anchor

REPO = Path(__file__).resolve().parent.parent
COMMITTED = REPO / "vocab" / "ontology" / "route-types.ttl"
OWNER = "François Rosselet"
LABEL = "Rules for sampling"


def _proposed_output(path, labels):
    """A router output with one route:ProposedType per label, as the router writes them."""
    g = Graph()
    for i, label in enumerate(labels):
        node = URIRef(f"urn:test:proposed:{i}")
        g.add((node, RDF.type, ROUTE.ProposedType))
        g.add((node, RDFS.label, Literal(label)))
        g.add((node, ILADUB.surfaceText, Literal(label)))
        g.add((node, ILADUB.suggestedAnchor, _gist_anchor()))
        g.add((node, ILADUB.suggestedBy, URIRef("urn:iladub:route:agent:fake-model")))
        g.add((node, ILADUB.confidence, Literal("0.9", datatype=XSD.decimal)))
        g.add((node, ILADUB.status, ILADUB.proposed))
        g.add((node, ILADUB.fromRegion, URIRef(f"urn:test:line:{i}")))
    g.serialize(destination=path, format="turtle")
    return path


@pytest.fixture
def out(tmp_path):
    return [_proposed_output(tmp_path / "out.ttl", [LABEL, "Price list", "Loan note", "Another label"])]


# A frozen header-only file: the suite must not turn red the day the owner admits a real type into the
# committed one, so the fixtures never copy it.
HEADER_ONLY = """@prefix owl:    <http://www.w3.org/2002/07/owl#> .
@prefix xsd:    <http://www.w3.org/2001/XMLSchema#> .
@prefix dcterms:<http://purl.org/dc/terms/> .

# A hand-written header that an admission must leave byte for byte as it is.

<https://w3id.org/iladub/route/types> a owl:Ontology ;
    dcterms:title "route - admitted document types"@en ;
    dcterms:created "2026-11-03"^^xsd:date ;
    owl:versionInfo "0.1.0" .
"""


@pytest.fixture
def types(tmp_path):
    path = tmp_path / "route-types.ttl"
    path.write_text(HEADER_ONLY, encoding="utf-8")
    return path


def _conforms(path):
    data = Graph().parse(path, format="turtle")
    for name in ("route", "dec", "iladub"):
        data.parse(REPO / "vocab" / "ontology" / f"{name}.ttl", format="turtle")
    shapes = Graph()
    for name in ("dec-shapes", "iladub-shapes"):
        shapes.parse(REPO / "vocab" / "shapes" / f"{name}.ttl", format="turtle")
    ok, _, text = validate(data, shacl_graph=shapes, inference="rdfs", advanced=True)
    return ok, text


def _decisions(path):
    return list(Graph().parse(path, format="turtle").subjects(RDF.type, ILADUB.PromotionDecision))


def test_admit_writes_class_and_promotion(types, out):
    anchor = _gist_anchor()
    cls = A.admit(LABEL, "SamplingRules", anchor, OWNER, types, proposed_in=out)
    assert cls == ROUTE.SamplingRules
    g = Graph().parse(types, format="turtle")
    assert (cls, RDF.type, OWL.Class) in g
    assert {(cls, RDFS.subClassOf, ROUTE.Document), (cls, RDFS.subClassOf, anchor)} <= set(g)
    (pd,) = _decisions(types)
    assert (pd, DEC.produced, cls) in g
    assert g.value(pd, DEC.chosen) == ROUTE["decision-SamplingRules-admit"]
    assert len(list(g.objects(pd, DEC.optionSpace))) == 2
    assert (pd, DEC.decidedBy, URIRef("urn:iladub:route:owner:Fran%C3%A7ois%20Rosselet")) in g
    ok, text = _conforms(types)
    assert ok, text
    assert A.admitted_types(types) == ["SamplingRules"]


def test_refuse_writes_no_class(types, out):
    A.refuse(LABEL, OWNER, types, proposed_in=out)
    g = Graph().parse(types, format="turtle")
    assert not list(g.subjects(RDF.type, OWL.Class))
    (pd,) = _decisions(types)
    assert g.value(pd, DEC.chosen) == ROUTE[f"decision-refused-{A._sha(LABEL)}-refuse"]
    assert not list(g.objects(pd, DEC.produced))
    ok, text = _conforms(types)
    assert ok, text
    assert A.admitted_types(types) == []


def test_admitted_types_lists_names(types, out):
    assert A.admitted_types(types) == []
    A.admit(LABEL, "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    A.admit("Price list", "PriceList", _gist_anchor(), OWNER, types, proposed_in=out)
    assert A.admitted_types(types) == ["PriceList", "SamplingRules"]
    ok, text = _conforms(types)
    assert ok, text


@pytest.mark.parametrize("anchor", [
    "https://example.org/Thing", "http://www.w3.org/2002/07/owl#Thing", "https://w3id.org/iladub/route#Document"])
def test_anchor_must_be_gist_or_fibo(types, out, anchor):
    before = types.read_bytes()
    with pytest.raises(ValueError, match="anchor"):
        A.admit(LABEL, "SamplingRules", URIRef(anchor), OWNER, types, proposed_in=out)
    assert types.read_bytes() == before


def test_fibo_anchor_is_accepted(types, out):
    fibo = Graph().parse(REPO / "vocab" / "ontology" / "route-align.ttl", format="turtle").value(
        ROUTE.ContractDocument, RDFS.subClassOf)
    A.admit("Loan note", "LoanNote", fibo, OWNER, types, proposed_in=out)
    assert A.admitted_types(types) == ["LoanNote"]


@pytest.mark.parametrize("name", ["", "sampling", "Sampling Rules", "Sampling#Rules", "A/B", "9Rules", "Rules:x", "Ünï"])
def test_unsafe_type_name_raises(types, out, name):
    before = types.read_bytes()
    with pytest.raises(ValueError, match="safe class name"):
        A.admit(LABEL, name, _gist_anchor(), OWNER, types, proposed_in=out)
    assert types.read_bytes() == before


def test_admitting_a_name_twice_raises(types, out):
    A.admit(LABEL, "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    before = types.read_bytes()
    with pytest.raises(ValueError, match="already defined"):
        A.admit("Another label", "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    assert types.read_bytes() == before
    assert len(_decisions(types)) == 1


def test_a_name_the_route_vocabulary_owns_raises(types, out):
    with pytest.raises(ValueError, match="already defined"):
        A.admit(LABEL, "ContractDocument", _gist_anchor(), OWNER, types, proposed_in=out)


def test_a_decided_label_cannot_be_decided_again(types, out):
    A.refuse(LABEL, OWNER, types, proposed_in=out)
    with pytest.raises(ValueError, match="already been"):
        A.admit(LABEL, "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    with pytest.raises(ValueError, match="already been"):
        A.refuse(LABEL, OWNER, types, proposed_in=out)


def test_membrane_refusal_leaves_the_bytes_unchanged(types, monkeypatch, out):
    """The real refusal path: drop the decision's agent after it is built; SHACL refuses; no write."""
    before = types.read_bytes()
    original = A._decision

    def headless(*args):
        pd = original(*args)
        args[0].remove((pd, DEC.decidedBy, None))
        return pd

    monkeypatch.setattr(A, "_decision", headless)
    with pytest.raises(MembraneRefusal):
        A.admit(LABEL, "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    assert types.read_bytes() == before


def test_header_and_metadata_survive(types, out):
    original = types.read_text(encoding="utf-8")
    A.admit(LABEL, "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    A.refuse("Price list", OWNER, types, proposed_in=out)
    text = types.read_text(encoding="utf-8")
    assert text.startswith(original)
    assert text.startswith(HEADER_ONLY)
    g = Graph().parse(types, format="turtle")
    ontology = URIRef("https://w3id.org/iladub/route/types")
    assert (ontology, RDF.type, OWL.Ontology) in g
    assert g.value(ontology, URIRef("http://www.w3.org/2002/07/owl#versionInfo")) == Literal("0.1.0")


def test_every_committed_class_was_produced_by_a_decision():
    """The invariant that holds before and after the first real admission (CLAUDE.md § 3)."""
    g = Graph().parse(COMMITTED, format="turtle")
    produced = {c for pd in g.subjects(RDF.type, ILADUB.PromotionDecision) for c in g.objects(pd, DEC.produced)}
    assert set(g.subjects(RDF.type, OWL.Class)) <= produced
    assert A.admitted_types(COMMITTED) == sorted(str(c)[len(str(ROUTE)):] for c in produced)


def test_a_class_with_no_decision_is_not_admitted(types):
    """A hand-edit adding a bare class is no admission: nothing produced it."""
    types.write_text(HEADER_ONLY + "@prefix route: <https://w3id.org/iladub/route#> .\n"
                     "route:Sneaked a owl:Class ; <http://www.w3.org/2000/01/rdf-schema#subClassOf> route:Document .\n",
                     encoding="utf-8")
    assert A.admitted_types(types) == []


def test_a_decision_alone_without_a_document_subclass_is_not_admitted(types, out):
    A.admit(LABEL, "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=out)
    g = Graph().parse(types, format="turtle")
    g.remove((ROUTE.SamplingRules, RDFS.subClassOf, ROUTE.Document))
    g.serialize(destination=types, format="turtle")
    assert A.admitted_types(types) == []


def test_the_owner_is_a_person_with_their_own_urn_segment(types, out):
    A.admit(LABEL, "SamplingRules", _gist_anchor(), "router", types, proposed_in=out)
    g = Graph().parse(types, format="turtle")
    (pd,) = _decisions(types)
    owner = g.value(pd, DEC.decidedBy)
    assert owner == URIRef("urn:iladub:route:owner:router")
    assert owner != URIRef("urn:iladub:route:agent:router")
    assert (owner, RDF.type, PROV.Person) in g
    ok, text = _conforms(types)
    assert ok, text


@pytest.mark.parametrize("anchor", [
    "https://w3id.org/semanticarts/ns/ontology/gist/",
    "https://w3id.org/semanticarts/ns/ontology/gist/a b>",
    "https://spec.edmcouncil.org/fibo/ontology/",
    "https://spec.edmcouncil.org/fibo/ontology/FND/<x>",
    "https://spec.edmcouncil.org/fibo/ontology/FND//X"])
def test_anchor_needs_an_iri_safe_local_name(types, out, anchor):
    before = types.read_bytes()
    with pytest.raises(ValueError, match="anchor"):
        A.admit(LABEL, "SamplingRules", URIRef(anchor), OWNER, types, proposed_in=out)
    assert types.read_bytes() == before


def test_a_cited_line_never_reaches_the_written_file(types, tmp_path):
    """A real route() call: the cited line's text is not the label's. Neither the router output's
    candidate nor the file written from it may carry that line."""
    pytest.importorskip("pypdfium2")
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    import io
    from iladub.route import router as R
    from iladub.route.oracle import DoctypeAnswer
    from iladub.route.proposers import Proposed
    heading = "Rules for sampling the harvest"
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(72, 800, heading)
    c.drawString(72, 780, "Rule 1")
    c.showPage()
    c.save()

    class Reader:
        client = "RouterHaiku"
        model = "fake-model"

        def boundary(self, listing, tail):
            from iladub.route.oracle import BoundaryAnswer
            return Proposed(BoundaryAnswer("CONTINUES", None, (0,)), self.model)

        def doctype(self, listing, admitted):
            return Proposed(DoctypeAnswer("OTHER", (), (), (0,), "sampling rules", None, 0.8), self.model)

    g = R.route(buf.getvalue(), learn=False, proposers=[Reader()], rules=Graph(), admitted=[])
    routed = tmp_path / "routed.ttl"
    g.serialize(destination=routed, format="turtle")
    A.admit("sampling rules", "SamplingRules", _gist_anchor(), OWNER, types, proposed_in=[routed])
    assert heading not in types.read_text(encoding="utf-8")
    assert heading not in routed.read_text(encoding="utf-8")




def test_proposals_count_distinct_labels_and_skip_decided(types, tmp_path):
    one = _proposed_output(tmp_path / "a.ttl", [LABEL, LABEL, "Price list"])
    two = _proposed_output(tmp_path / "b.ttl", [LABEL, "Loan note"])
    assert A.proposals([one, two], types) == [(LABEL, 3), ("Loan note", 1), ("Price list", 1)]
    A.refuse("Price list", OWNER, types, proposed_in=[one])
    A.admit("Loan note", "LoanNote", _gist_anchor(), OWNER, types, proposed_in=[two])
    assert A.proposals([one, two], types) == [(LABEL, 3)]


def test_a_label_no_router_output_proposed_is_refused(types, out):
    before = types.read_bytes()
    with pytest.raises(ValueError, match="no proposal labelled"):
        A.admit("Never proposed", "Nothing", _gist_anchor(), OWNER, types, proposed_in=out)
    with pytest.raises(ValueError, match="no proposal labelled"):
        A.refuse("Never proposed", OWNER, types, proposed_in=out)
    assert types.read_bytes() == before


def test_cli_proposals_admit_refuse(types, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "TYPES_PATH", types)
    out = _proposed_output(tmp_path / "a.ttl", [LABEL, LABEL, "Price list"])
    assert cli.main(["proposals", str(out)]) == 0
    assert capsys.readouterr().out.splitlines() == [f"2\t{LABEL}", "1\tPrice list"]
    anchor = str(_gist_anchor())
    why = ["--rationale", "because"]
    assert cli.main(["admit", LABEL, "SamplingRules", anchor, "--owner", OWNER, "--from", str(out), *why]) == 0
    assert cli.main(["refuse", "Price list", "--owner", OWNER, "--from", str(out), *why]) == 0
    assert A.admitted_types(types) == ["SamplingRules"]
    capsys.readouterr()
    assert cli.main(["proposals", str(out)]) == 0
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("command", [["admit", LABEL, "SamplingRules", "https://x/"], ["refuse", LABEL]])
def test_cli_requires_a_rationale(types, tmp_path, monkeypatch, command):
    monkeypatch.setattr(cli, "TYPES_PATH", types)
    with pytest.raises(SystemExit):
        cli.main([*command, "--owner", OWNER, "--from", str(_proposed_output(tmp_path / "a.ttl", [LABEL]))])
