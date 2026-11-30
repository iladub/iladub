"""The implicit-entity arm of the split-key cascade (implicit-entity resolver, task 5).

Spec: docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md § 5.4 (as revised by
§ 13), § 7, § 10 item 6, § 11 Q4, § 14. Admission is O1 (sibling schema-isomorphism, AXIOM) AND
O2 (exact UN/LOCODE lookup with the sibling country, PROCEDURAL); the closed-kind proposer only
opens the door, and confidence is recorded, never gated.

Everything here is synthetic: a CBH-shaped evidence graph (four chained, stacked tables whose
captionRow 0 carries the four CBH labels), a reference CSV written in-test, and the Fake kind
proposer. The contract is examples/shipping/cbh-contract.ttl with ONLY `cbh:f-port`'s
`etkl:admissibleScheme` and the `cbh:scheme-port` members removed (§ 11 Q4). The four CBH labels
are the only port names in this file (Global Constraints, anti-goals).
"""
import hashlib
from pathlib import Path

import pytest
from pyshacl import validate as pyshacl_validate
from rdflib import RDF, RDFS, Graph, Literal, Namespace, URIRef
from rdflib.namespace import SKOS, XSD

from iladub.etkl.captiongroup import caption_groups, siblings_isomorphic
from iladub.ground import load_contract
from iladub.implicitkey_reader import FakeImplicitKindProposer
from iladub.splitkey import ImplicitInputs, resolve_split_key_name
from iladub.unlocode import SeaportReference, resolve_group

ROOT = Path(__file__).resolve().parents[1]
ILADUB = Namespace("https://w3id.org/iladub#")
ETKL = Namespace("https://w3id.org/iladub/etkl#")
DEC = Namespace("https://w3id.org/iladub/dec#")
PROV = Namespace("http://www.w3.org/ns/prov#")
TAB = Namespace("https://w3id.org/iladub/tab#")
CBH = Namespace("https://example.org/cbh#")
EX = Namespace("https://example.org/doc/p0/r2#")

CONTRACT = ROOT / "examples" / "shipping" / "cbh-contract.ttl"
TERMS = ROOT / "examples" / "shipping" / "cbh-terms.ttl"

PORTS = ["GERALDTON", "KWINANA", "ALBANY", "ESPERANCE"]
HEADERS = tuple(f"H{k}" for k in range(20))
EXPECTED_ROWS = {"GERALDTON": "urn:iladub:unlocode:AUGET", "KWINANA": "urn:iladub:unlocode:AUKWI",
                 "ALBANY": "urn:iladub:unlocode:AUALH", "ESPERANCE": "urn:iladub:unlocode:AUEPR"}

CSV_HEADER = ("Change,Country,Location,Name,NameWoDiacritics,Subdivision,Status,Function,Date,"
              "IATA,Coordinates,Remarks")
PORT_FN = "1-------"


# --- fixtures -------------------------------------------------------------------------

def _reference(tmp_path) -> SeaportReference:
    """The four CBH labels' rows as § 14 measured them, including the decoys that make the
    sibling country do work: ALBANY also has a US port row, GERALDTON a CA non-port row."""
    rows = [("AU", "GET", "Geraldton", PORT_FN), ("CA", "YGQ", "Geraldton", "----4---"),
            ("AU", "KWI", "Kwinana", PORT_FN),
            ("AU", "ALH", "Albany", PORT_FN), ("US", "ALB", "Albany", PORT_FN),
            ("AU", "EPR", "Esperance", PORT_FN)]
    p = tmp_path / "code-list.csv"
    p.write_text(CSV_HEADER + "\n" + "\n".join(
        f",{c},{loc},{n},{n},,AI,{f},,,," for c, loc, n, f in rows) + "\n", encoding="utf-8")
    # A synthetic file is not the production snapshot, so it is loaded against its own digest.
    return SeaportReference.load(p, expected_sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def _stripped_contract(tmp_path):
    """§ 11 Q4: remove only `cbh:f-port etkl:admissibleScheme cbh:scheme-port`."""
    g = Graph().parse(CONTRACT, format="turtle")
    assert (CBH["f-port"], ETKL.admissibleScheme, CBH["scheme-port"]) in g
    g.remove((CBH["f-port"], ETKL.admissibleScheme, None))
    p = tmp_path / "cbh-contract-no-port-scheme.ttl"
    g.serialize(p, format="turtle")
    return load_contract(str(p))


def _stripped_terms():
    """§ 11 Q4: the `cbh:scheme-port` members removed (the held-out answer key)."""
    g = Graph().parse(TERMS, format="turtle")
    for c in list(g.subjects(SKOS.inScheme, CBH["scheme-port"])):
        g.remove((c, None, None))
    return g


def _table(g, name, labels, *, stack, continues, caption):
    t = EX[name]
    g.add((t, RDF.type, TAB.Table))
    g.add((t, TAB.inStack, stack))
    if continues is not None:
        g.add((t, TAB.continuesTable, EX[continues]))
    for k, lab in enumerate(labels):
        h, c, lc = EX[f"{name}-h{k}"], EX[f"{name}-c{k}"], EX[f"{name}-hl{k}"]
        g.add((t, TAB.hasHeaderNode, h))
        g.add((h, TAB.coversColumn, c))
        g.add((h, TAB.headerLevel, Literal(0, datatype=XSD.integer)))
        g.add((h, TAB.hasLabel, lc))
        g.add((lc, TAB.cellText, Literal(lab)))
    cap = EX[f"{name}-bandcap0"]
    g.add((t, TAB.hasCaption, cap))
    g.add((cap, RDF.type, TAB.RegionCaption))
    g.add((cap, RDF.type, TAB.SectionCaption))
    g.add((cap, TAB.captionRow, Literal(0, datatype=XSD.integer)))
    g.add((cap, TAB.captionText, Literal(caption)))


def _evidence(captions, headers_per_table=None):
    """Chained, stacked tables, one per caption, captionRow 0 = the caption."""
    g = Graph()
    stack = EX["htable1-stack"]
    g.add((stack, RDF.type, TAB.StackedGrids))
    prev = None
    for i, cap in enumerate(captions):
        name = f"htable{2 * i + 1}"
        labels = headers_per_table[i] if headers_per_table else list(HEADERS)
        _table(g, name, labels, stack=stack, continues=prev, caption=cap)
        prev = name
    (group,) = caption_groups(g)
    return g, group


class _RaisingProposer:
    """Arm 3's proposer: calling it proves the implicit arm did not replace arm 3."""
    def propose_split_key_name(self, markers, context):
        raise AssertionError("arm 3's proposer must not be called")


class _RaisingKindProposer:
    def propose_kind(self, labels, headers):
        raise AssertionError("the implicit arm must not be reached")


def _inputs(group, evidence, ref, kind="SEAPORT"):
    return ImplicitInputs(group=group, evidence=evidence, reference=ref,
                          kind_proposer=FakeImplicitKindProposer(kind, 0.9, "fake"),
                          headers=HEADERS)


def _labels(group):
    return [m[1] for m in group.members]


def _pds(g):
    return set(g.subjects(RDF.type, ILADUB.PromotionDecision))


def _decision_holons(g):
    return _pds(g) | set(g.subjects(RDF.type, DEC.DecisionHolon))


def _gns(g):
    return set(g.subjects(RDF.type, ILADUB.GroundedNode))


def _refusals(g):
    return [str(o) for o in g.objects(None, ILADUB.refusedBecause)]


def _all_shapes_and_ontology():
    shapes, ont = Graph(), Graph()
    for p in sorted((ROOT / "vocab" / "shapes").glob("*.ttl")):
        shapes.parse(p, format="turtle")
    for p in sorted((ROOT / "vocab" / "ontology").glob("*.ttl")):
        if not p.name.endswith("-align.ttl"):
            ont.parse(p, format="turtle")
    return shapes, ont


# --- F1 ---------------------------------------------------------------------------------

def test_cbh_shaped_group_promoted(tmp_path):
    evidence, group = _evidence(PORTS)
    g = Graph()
    res = resolve_split_key_name(_labels(group), _stripped_contract(tmp_path), _stripped_terms(),
                                 _RaisingProposer(), g,
                                 implicit=_inputs(group, evidence, _reference(tmp_path)))
    assert res.outcome == "asserted"
    assert res.arm == "reference-disposed"
    assert res.name == "port"
    assert res.field is not None and res.field.fills_property == str(CBH.port)
    assert dict(res.values) == EXPECTED_ROWS

    # O2's evidence: one referenceMatch per member, caption IRI -> row IRI.
    caption_of = {m[1]: URIRef(m[0]) for m in group.members}
    matches = set(g.subject_objects(ETKL.referenceMatch))
    assert matches == {(caption_of[lab], URIRef(row)) for lab, row in EXPECTED_ROWS.items()}

    # One PD, four GNs, each produced by it and grounded to its row.
    (pd,) = _pds(g)
    gns = _gns(g)
    assert len(gns) == 4
    assert set(g.objects(pd, DEC.produced)) == gns
    assert {g.value(gn, ILADUB.wasPromotedBy) for gn in gns} == {pd}
    assert {g.value(gn, ILADUB.groundsTo) for gn in gns} == {URIRef(r) for r in EXPECTED_ROWS.values()}
    # The field is data, not only prose: the one decision is regarding the property filled.
    assert set(g.objects(pd, DEC.regarding)) == {CBH.port}
    used = set(g.objects(pd, PROV.used))
    assert {URIRef(r) for r in EXPECTED_ROWS.values()} <= used
    assert set(caption_of.values()) <= used
    assert not _refusals(g)
    # Provenance to the page for the GROUP candidate (final review I3): the one candidate the
    # decision reviews is derived from every member caption, not only from the fixed
    # split-key-naming region.
    (cand,) = g.objects(pd, ILADUB.reviews)
    assert set(g.objects(cand, PROV.wasDerivedFrom)) == set(caption_of.values())

    shapes, ont = _all_shapes_and_ontology()
    conforms, _, text = pyshacl_validate(g, shacl_graph=shapes, ont_graph=ont,
                                         inference="rdfs", advanced=True)
    assert conforms, text


# --- F2 / F2b / F3 / F4: refusals -------------------------------------------------------

def test_company_plant_refused_by_o2(tmp_path):
    evidence, group = _evidence(PORTS + ["WESFARMERS"])
    assert siblings_isomorphic(evidence, group) is True        # the plant passes O1
    g = Graph()
    res = resolve_split_key_name(_labels(group), _stripped_contract(tmp_path), _stripped_terms(),
                                 _RaisingProposer(), g,
                                 implicit=_inputs(group, evidence, _reference(tmp_path)))
    assert res.outcome == "quarantined" and res.arm == "reference-refused"
    reasons = _refusals(g)
    assert len(reasons) == 1 and reasons[0].startswith("O2"), reasons
    assert not _pds(g) and not _gns(g)
    assert not set(g.subject_objects(ETKL.referenceMatch))


def test_non_isomorphic_plant_refused_by_o1(tmp_path):
    """ESPERANCE's sub-table drops a leaf column. O2 alone would admit the group (asserted
    below), so the refusal is O1's and only O1's."""
    headers = [list(HEADERS)] * 3 + [list(HEADERS[:-1])]
    evidence, group = _evidence(PORTS, headers_per_table=headers)
    ref = _reference(tmp_path)
    assert resolve_group(ref, _labels(group)) == EXPECTED_ROWS      # O2 would admit
    g = Graph()
    res = resolve_split_key_name(_labels(group), _stripped_contract(tmp_path), _stripped_terms(),
                                 _RaisingProposer(), g, implicit=_inputs(group, evidence, ref))
    assert res.outcome == "quarantined" and res.arm == "reference-refused"
    reasons = _refusals(g)
    assert len(reasons) == 1 and reasons[0].startswith("O1"), reasons
    assert not _pds(g) and not _gns(g)
    # Evidence first: O2 succeeded, so its four facts are written although O1 refused.
    assert len(set(g.subject_objects(ETKL.referenceMatch))) == 4


def test_invented_names_refused_by_o2_even_if_seaport(tmp_path):
    evidence, group = _evidence(["QUORVALE", "BRINDLEMOOR", "TASKERRY", "OLMSWICK"])
    assert siblings_isomorphic(evidence, group) is True
    g = Graph()
    res = resolve_split_key_name(_labels(group), _stripped_contract(tmp_path), _stripped_terms(),
                                 _RaisingProposer(), g,
                                 implicit=_inputs(group, evidence, _reference(tmp_path), "SEAPORT"))
    assert res.outcome == "quarantined" and res.arm == "reference-refused"
    reasons = _refusals(g)
    assert len(reasons) == 1 and reasons[0].startswith("O2"), reasons
    assert not _pds(g) and not _gns(g)


def test_cannot_tell_never_promotes(tmp_path):
    evidence, group = _evidence(PORTS)
    g = Graph()
    res = resolve_split_key_name(_labels(group), _stripped_contract(tmp_path), _stripped_terms(),
                                 _RaisingProposer(), g,
                                 implicit=_inputs(group, evidence, _reference(tmp_path),
                                                  "CANNOT_TELL"))
    assert res.outcome == "quarantined" and res.arm == "reference-refused"
    assert _refusals(g) == ["proposer: CANNOT_TELL"]
    assert not _pds(g) and not _gns(g)
    assert not set(g.subject_objects(ETKL.referenceMatch))   # O2 never ran
    # The abstention token is not a key name and is not on the page (final review Minor 2): the
    # candidate is labelled with the group's own caption labels, as its surface text joins them.
    (cand,) = g.subjects(RDF.type, ILADUB.CandidateConcept)
    assert [str(o) for o in g.objects(cand, RDFS.label)] == [", ".join(_labels(group))]
    assert g.value(cand, RDFS.label) == g.value(cand, ILADUB.surfaceText)


def test_no_port_field_refused(tmp_path):
    """Step 2: the kind implies `port`, and a contract with no field named port refuses."""
    g0 = Graph().parse(CONTRACT, format="turtle")
    g0.remove((CBH["cbh-contract"], ETKL.hasField, CBH["f-port"]))
    g0.remove((CBH["f-port"], None, None))
    p = tmp_path / "no-port.ttl"
    g0.serialize(p, format="turtle")
    evidence, group = _evidence(PORTS)
    g = Graph()
    res = resolve_split_key_name(_labels(group), load_contract(str(p)), _stripped_terms(),
                                 _RaisingProposer(), g,
                                 implicit=_inputs(group, evidence, _reference(tmp_path)))
    assert res.outcome == "quarantined" and res.arm == "reference-refused"
    assert _refusals(g) == ["no contract field named port"]
    assert not _pds(g) and not _gns(g)


@pytest.mark.parametrize("case", ["o1", "o2", "cannot_tell", "no_field"])
def test_refusal_mints_no_decision_holon(tmp_path, case):
    """§ 10 item 6: every refusal leaves exactly one quarantined, self-describing candidate and
    no decision holon of any kind. The candidate is derived from every member caption (final
    review I3), so its refusal is reachable from the page without matching surface text."""
    contract = _stripped_contract(tmp_path)
    if case == "no_field":
        g0 = Graph().parse(CONTRACT, format="turtle")
        g0.remove((CBH["cbh-contract"], ETKL.hasField, CBH["f-port"]))
        g0.remove((CBH["f-port"], None, None))
        p = tmp_path / "no-port.ttl"
        g0.serialize(p, format="turtle")
        contract = load_contract(str(p))
        evidence, group = _evidence(PORTS)
        kind = "SEAPORT"
    elif case == "o1":
        evidence, group = _evidence(PORTS, headers_per_table=[list(HEADERS)] * 3
                                    + [list(HEADERS[:-1])])
        kind = "SEAPORT"
    elif case == "o2":
        evidence, group = _evidence(["QUORVALE", "BRINDLEMOOR"])
        kind = "SEAPORT"
    else:
        evidence, group = _evidence(PORTS)
        kind = "CANNOT_TELL"
    g = Graph()
    res = resolve_split_key_name(_labels(group), contract, _stripped_terms(),
                                 _RaisingProposer(), g,
                                 implicit=_inputs(group, evidence, _reference(tmp_path), kind))
    assert res.outcome == "quarantined"
    assert not _decision_holons(g)
    assert not _gns(g)
    cands = set(g.subjects(RDF.type, ILADUB.CandidateConcept))
    assert len(cands) == 1
    (cand,) = cands
    assert g.value(cand, ILADUB.status) == ILADUB.proposed
    assert g.value(cand, ILADUB.refusedBecause) is not None
    captions = {URIRef(cap) for cap, _label, _table in group.members}
    assert set(g.objects(cand, PROV.wasDerivedFrom)) == captions
    shapes, ont = _all_shapes_and_ontology()
    conforms, _, text = pyshacl_validate(g, shacl_graph=shapes, ont_graph=ont,
                                         inference="rdfs", advanced=True)
    assert conforms, text


# --- F5 and the gate ------------------------------------------------------------------

def test_scheme_supplied_never_reaches_implicit_arm(tmp_path):
    evidence, group = _evidence(PORTS)
    g = Graph()
    res = resolve_split_key_name(
        _labels(group), load_contract(str(CONTRACT)), Graph().parse(TERMS, format="turtle"),
        _RaisingProposer(), g,
        implicit=ImplicitInputs(group=group, evidence=evidence, reference=_reference(tmp_path),
                                kind_proposer=_RaisingKindProposer(), headers=HEADERS))
    assert res.outcome == "asserted" and res.arm == "unique-admitting-field"
    assert not set(g.subject_objects(ETKL.referenceMatch))
    assert res.values == ()


def test_two_admitting_fields_go_to_arm_3_not_the_implicit_arm(tmp_path):
    """The implicit arm runs only when NO field admits; >= 2 admitting stays arm 3's."""
    from iladub.propose_ground import FakeSplitKeyNameProposer, ScoredKeyCandidate
    terms = Graph().parse(TERMS, format="turtle")
    for c in list(terms.subjects(SKOS.inScheme, CBH["scheme-port"])):
        terms.add((c, SKOS.inScheme, CBH["scheme-commodity"]))
    evidence, group = _evidence(PORTS)
    g = Graph()
    res = resolve_split_key_name(
        _labels(group), load_contract(str(CONTRACT)), terms,
        FakeSplitKeyNameProposer((ScoredKeyCandidate(
            "port", "https://w3id.org/semanticarts/ns/ontology/gist/Category", 0.9, "x"),)), g,
        implicit=ImplicitInputs(group=group, evidence=evidence, reference=_reference(tmp_path),
                                kind_proposer=_RaisingKindProposer(), headers=HEADERS))
    assert res.arm == "proposer-pick-among-verified"
    assert not set(g.subject_objects(ETKL.referenceMatch))
