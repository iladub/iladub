"""Conformance tests for the ET(K)L and dec vocabularies: a worked example
that CONFORMS and a negative example that must FAIL, for each shape set."""
import os
import pytest
from rdflib import Graph
from pyshacl import validate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ONT = os.path.join(ROOT, "vocab", "ontology")
SH = os.path.join(ROOT, "vocab", "shapes")
EX = os.path.join(ROOT, "examples")
TST = os.path.join(ROOT, "tests")


def _g(*paths):
    g = Graph()
    for p in paths:
        g.parse(p, format="turtle")
    return g


def _validate(data, shapes, ont):
    conforms, _, text = validate(
        _g(*data), shacl_graph=_g(shapes), ont_graph=_g(*ont),
        inference="rdfs", advanced=True,
    )
    return conforms, text


# --- ET(K)L conformance (knowledge-first is a checkable property) ---

def test_etkl_conformant_pipeline():
    c, t = _validate(
        [os.path.join(EX, "etkl-conformant.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        [os.path.join(ONT, "etkl.ttl")],
    )
    assert c, t


def test_etkl_knowledge_free_pipeline_rejected():
    c, _ = _validate(
        [os.path.join(TST, "etkl-bad.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        [os.path.join(ONT, "etkl.ttl")],
    )
    assert not c


# --- dec decision accountability ---

def test_hol_decision_conformant():
    c, t = _validate(
        [os.path.join(EX, "promotion.ttl")],
        os.path.join(SH, "dec-shapes.ttl"),
        [os.path.join(ONT, "dec.ttl")],
    )
    assert c, t


def test_hol_rubber_stamp_rejected():
    c, _ = _validate(
        [os.path.join(TST, "dec-bad.ttl")],
        os.path.join(SH, "dec-shapes.ttl"),
        [os.path.join(ONT, "dec.ttl")],
    )
    assert not c


# --- membrane health: the signal minted after validation is governed by SHACL ---

def test_membrane_health_conformant():
    c, t = _validate(
        [os.path.join(EX, "membrane-health-conformant.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        [os.path.join(ONT, "etkl-holons.ttl")],
    )
    assert c, t


@pytest.mark.parametrize("bad", ["membrane-health-bad-two-values.ttl",
                                 "membrane-health-bad-outside-enum.ttl"])
def test_membrane_health_malformed_rejected(bad):
    c, _ = _validate(
        [os.path.join(TST, bad)],
        os.path.join(SH, "etkl-shapes.ttl"),
        [os.path.join(ONT, "etkl-holons.ttl")],
    )
    assert not c


# --- dec:02 (arc): the negative half of dec:ConfidenceShape, pinned to its constraints ---

def _violations(data, shapes, ont):
    """(focus node, result path, constraint component) per violation, read from pySHACL's
    results graph — not the bare verdict. A fixture that fails for a NEIGHBOUR shape's reason
    would pass `not conforms` while pinning nothing (CLAUDE.md § Plan authoring, defect 5, in
    fixture form). sh:sourceShape is not used: on a property constraint it is the anonymous
    property shape, which names nothing a test can spell."""
    from rdflib.namespace import SH as SHACL
    _, results, _ = validate(
        _g(*data), shacl_graph=_g(shapes), ont_graph=_g(*ont),
        inference="rdfs", advanced=True,
    )
    return {(results.value(r, SHACL.focusNode), results.value(r, SHACL.resultPath),
             results.value(r, SHACL.sourceConstraintComponent))
            for r in results.subjects(SHACL.sourceConstraintComponent, None)}


def _messages(data, shapes, ont):
    """The sh:resultMessage of every violation. Used instead of `_violations` for
    etkl:IgnoredBandShape's negatives for the reason that function's own docstring
    records one case further down: its page requirement is a SEQUENCE path
    (iladub:fromRegion / iladub:onPage), which pySHACL reports as a blank-node list
    in sh:resultPath — nothing a test can spell. A message is authored per property
    shape, so it names which constraint fired as precisely as a path would, and
    distinguishes the two negatives, which otherwise both read as a MinCount
    violation at the same focus node."""
    from rdflib.namespace import SH as SHACL
    _, results, _ = validate(
        _g(*data), shacl_graph=_g(shapes), ont_graph=_g(*ont),
        inference="rdfs", advanced=True,
    )
    return {str(o) for o in results.objects(None, SHACL.resultMessage)}


def test_confidence_out_of_range_rejected():
    """A decision holon carrying dec:confidence 1.5 AND a second value trips BOTH arms of
    dec:ConfidenceShape — [0,1] and maxCount 1 — on dec:confidence, at that node."""
    from rdflib import URIRef
    from rdflib.namespace import SH as SHACL
    node = URIRef("https://example.org/demo#decision-overconfident")
    path = URIRef("https://w3id.org/iladub/dec#confidence")
    fired = _violations(
        [os.path.join(TST, "dec-confidence-leak.ttl")],
        os.path.join(SH, "dec-shapes.ttl"),
        [os.path.join(ONT, "dec.ttl")],
    )
    assert (node, path, SHACL.MaxInclusiveConstraintComponent) in fired, fired
    assert (node, path, SHACL.MaxCountConstraintComponent) in fired, fired


# --- R212: the band the reader ignored carries its text ---

_IGNORED_ONT = [os.path.join(ONT, "etkl.ttl"), os.path.join(ONT, "iladub.ttl")]


def test_ignored_band_conformant():
    """A carried ignored band with its text, its index, its verdict reason and a
    region that carries the page CONFORMS. iladub.ttl is in the ont list because the
    example uses iladub: terms — without it a negative could fail for the wrong reason."""
    c, t = _validate(
        [os.path.join(EX, "ignored-band-conformant.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        _IGNORED_ONT,
    )
    assert c, t


def test_ignored_band_textless_rejected():
    """A carried band with NO etkl:bandText is refused, and refused BY the text
    requirement — not by a neighbour constraint that happens to also fire."""
    fired = _messages(
        [os.path.join(TST, "ignored-band-textless-leak.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        _IGNORED_ONT,
    )
    assert "An ignored band must carry the band's exact surface text — that text is " \
           "the whole reason the node exists." in fired, fired


def test_ignored_band_pageless_rejected():
    """A carried band whose source region carries no page is refused: provenance to
    the page (CLAUDE.md §6) reaches the node through iladub:fromRegion / iladub:onPage."""
    fired = _messages(
        [os.path.join(TST, "ignored-band-pageless-leak.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        _IGNORED_ONT,
    )
    assert "An ignored band must reach a page through its source region " \
           "(provenance to the page)." in fired, fired


# --- implicit-entity resolver vocabulary: a refusal reason and a reference match ---

def test_resolver_terms_declared_and_labelled():
    """iladub:refusedBecause and etkl:referenceMatch are declared in their own ontologies,
    labelled, and neither ontology gains a w3id.org/holon reference (source ownership)."""
    from rdflib import URIRef, RDF, RDFS, OWL
    ilad = _g(os.path.join(ONT, "iladub.ttl"))
    etkl = _g(os.path.join(ONT, "etkl.ttl"))
    rb = URIRef("https://w3id.org/iladub#refusedBecause")
    rm = URIRef("https://w3id.org/iladub/etkl#referenceMatch")
    assert (rb, RDF.type, OWL.DatatypeProperty) in ilad
    assert (rm, RDF.type, OWL.ObjectProperty) in etkl
    assert (rb, RDFS.label, None) in ilad and (rm, RDFS.label, None) in etkl
    assert (rb, RDFS.range, None) not in ilad  # open: rdf:langString must be admitted
    for path in (os.path.join(ONT, "iladub.ttl"), os.path.join(ONT, "etkl.ttl")):
        assert "w3id.org/holon" not in open(path, encoding="utf-8").read()


_RESOLVER_ONT = [os.path.join(ONT, "etkl.ttl"), os.path.join(ONT, "iladub.ttl")]


def test_reference_match_conformant():
    c, t = _validate(
        [os.path.join(EX, "reference-match-conformant.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        _RESOLVER_ONT,
    )
    assert c, t


def test_reference_match_literal_rejected():
    """A referenceMatch whose object is a literal is refused BY the IRI requirement."""
    fired = _messages(
        [os.path.join(TST, "reference-match-literal-leak.ttl")],
        os.path.join(SH, "etkl-shapes.ttl"),
        _RESOLVER_ONT,
    )
    assert "An etkl:referenceMatch must point at a reference row IRI, never a literal." in fired, fired


def test_reference_match_example_subject_is_a_section_caption():
    """The worked example puts etkl:referenceMatch on the node the code writes it on — a
    tab:SectionCaption (src/iladub/splitkey.py `_resolve_implicit`) — and the refusal on a
    CandidateConcept derived from its caption (final review I2)."""
    from rdflib import Namespace, RDF
    ETKLNS = Namespace("https://w3id.org/iladub/etkl#")
    TABNS = Namespace("https://w3id.org/iladub/tab#")
    ILNS = Namespace("https://w3id.org/iladub#")
    PROVNS = Namespace("http://www.w3.org/ns/prov#")
    g = _g(os.path.join(EX, "reference-match-conformant.ttl"))
    subjects = set(g.subjects(ETKLNS.referenceMatch, None))
    assert subjects and all((s, RDF.type, TABNS.SectionCaption) in g for s in subjects), subjects
    refused = set(g.subjects(ILNS.refusedBecause, None))
    assert refused and all((c, RDF.type, ILNS.CandidateConcept) in g for c in refused), refused
    for c in refused:
        caps = set(g.objects(c, PROVNS.wasDerivedFrom))
        assert caps and all((cap, RDF.type, TABNS.SectionCaption) in g for cap in caps), c
