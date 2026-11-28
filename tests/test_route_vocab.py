"""The route vocabulary, its alignment and its membrane (document-router plan, Task 2).

One worked example that conforms and one negative per shape S1..S5, each of which must fail
with that shape's own message.
"""
from pathlib import Path

import pytest
from pyshacl import validate
from rdflib import Graph

REPO = Path(__file__).resolve().parent.parent
ONT = REPO / "vocab" / "ontology"
SHAPES = [REPO / "vocab" / "shapes" / "route-shapes.ttl", REPO / "vocab" / "shapes" / "dec-shapes.ttl"]
EXAMPLE = REPO / "examples" / "router" / "route-example.ttl"

MESSAGES = {
    "s1": "must record who decided",
    "s2": "model identifier",
    "s3": "refusal",
    "s4": "contract document needs",
    "s5": "not a contract",
}


def _run(data_path: Path):
    data = Graph().parse(data_path, format="turtle")
    data.parse(ONT / "route.ttl", format="turtle")
    data.parse(ONT / "dec.ttl", format="turtle")
    shapes = Graph()
    for p in SHAPES:
        shapes.parse(p, format="turtle")
    conforms, _, text = validate(data, shacl_graph=shapes, inference="rdfs", advanced=True)
    return conforms, text


def test_example_conforms():
    conforms, text = _run(EXAMPLE)
    assert conforms, text


@pytest.mark.parametrize("shape", sorted(MESSAGES))
def test_negative_fails(shape):
    conforms, text = _run(REPO / "tests" / f"route-negative-{shape}.ttl")
    assert not conforms
    assert MESSAGES[shape] in text.lower(), text


HOLON = """
@prefix route: <https://w3id.org/iladub/route#> .
@prefix dec:   <https://w3id.org/iladub/dec#> .
@prefix prov:  <http://www.w3.org/ns/prov#> .
@prefix ex:    <https://example.org/router#> .
ex:l a route:Line .
ex:a a prov:SoftwareAgent .
ex:d a route:BoundaryDecision ; route:aboutPage 2 ;
    dec:optionSpace route:StartsOption , route:RefusedOption ;
    dec:decidedBy ex:a ; dec:rationale "r" ; %s .
"""
ANSWERED = "dec:chosen route:StartsOption ; route:admittedBy route:BoundaryOracle ; prov:used ex:l"
REFUSED = 'dec:chosen route:RefusedOption ; route:refusalReason "no-admitted-answer"'


def _run_holon(tmp_path, body):
    path = tmp_path / "holon.ttl"
    path.write_text(HOLON % body, encoding="utf-8")
    return _run(path)


def test_answered_decision_without_a_rung_fails(tmp_path):
    conforms, text = _run_holon(tmp_path, ANSWERED)
    assert not conforms
    assert "must record its rung" in text
    assert _run_holon(tmp_path, ANSWERED + " ; route:rung route:RuleRung")[0]


def test_refusal_nobody_answered_has_no_rung(tmp_path):
    assert _run_holon(tmp_path, REFUSED)[0]


def test_two_rungs_fail_on_a_refusal_too(tmp_path):
    conforms, text = _run_holon(tmp_path, REFUSED + " ; route:rung route:RuleRung , route:GivenRung")
    assert not conforms
    assert "at most one rung" in text


def test_model_rung_without_a_model_still_fails_on_a_refusal(tmp_path):
    conforms, text = _run_holon(tmp_path, REFUSED + " ; route:rung route:HaikuRung")
    assert not conforms
    assert "model identifier" in text


def test_core_module_is_standalone():
    text = (ONT / "route.ttl").read_text()
    for needle in ("w3id.org/holon", "semanticarts", "edmcouncil"):
        assert needle not in text


def test_fibo_alignment_target():
    g = Graph().parse(ONT / "route-align.ttl", format="turtle")
    from rdflib import URIRef
    from rdflib.namespace import RDFS
    R = "https://w3id.org/iladub/route#"
    fibo = URIRef("https://spec.edmcouncil.org/fibo/ontology/FND/Agreements/Contracts/ContractDocument")
    gist = URIRef("https://w3id.org/semanticarts/ns/ontology/gist/Content")
    assert (URIRef(R + "ContractDocument"), RDFS.subClassOf, fibo) in g
    assert (URIRef(R + "Document"), RDFS.subClassOf, gist) in g
