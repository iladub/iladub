"""The owner admits or refuses a proposed document type (document-router plan, Task 8)."""
import shutil
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph, Literal, RDF, RDFS, URIRef
from rdflib.namespace import OWL, XSD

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


@pytest.fixture
def types(tmp_path):
    path = tmp_path / "route-types.ttl"
    shutil.copy(COMMITTED, path)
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
    assert (pd, DEC.decidedBy, URIRef("urn:iladub:route:agent:Fran%C3%A7ois%20Rosselet")) in g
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
def test_anchor_must_be_gist_or_fibo(types, anchor):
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
def test_unsafe_type_name_raises(types, name):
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
    assert "HEADER ONLY" in text
    g = Graph().parse(types, format="turtle")
    ontology = URIRef("https://w3id.org/iladub/route/types")
    assert (ontology, RDF.type, OWL.Ontology) in g
    assert g.value(ontology, URIRef("http://www.w3.org/2002/07/owl#versionInfo")) == Literal("0.1.0")


def test_committed_file_admits_nothing():
    assert A.admitted_types(COMMITTED) == []
    assert _decisions(COMMITTED) == []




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
    assert cli.main(["admit", LABEL, "SamplingRules", anchor, "--owner", OWNER, "--from", str(out)]) == 0
    assert cli.main(["refuse", "Price list", "--owner", OWNER, "--from", str(out)]) == 0
    assert A.admitted_types(types) == ["SamplingRules"]
    capsys.readouterr()
    assert cli.main(["proposals", str(out)]) == 0
    assert capsys.readouterr().out == ""
