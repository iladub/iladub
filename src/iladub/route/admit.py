"""The owner admits, or refuses, a document type the router proposed (document-router plan, Task 8).

PROCEDURAL — file IO and the minting of one record. The decision is the OWNER's, a human act this module
only records; nothing here reads a document or decides anything about one. An admission is an
`iladub:PromotionDecision` (CLAUDE.md § 3): it reviews the proposal, deliberates admit/refuse, names the
owner as `dec:decidedBy`, and produces the owned class. A refusal is the same decision choosing the other
option and produces nothing. Both land in `route-types.ttl` by APPENDING, so the hand-written header and
the ontology metadata survive byte for byte; the result is validated against the dec and iladub shapes
BEFORE the file changes, and the file is replaced atomically.

Only owned terms are subjects. The anchor must live in the gist or FIBO namespace and appears only as an
object (alignment, not import; CLAUDE.md § Source ownership). The namespace prefixes below are the guard;
no gist or FIBO term is written in this module.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import OWL, PROV

from iladub.route.lines import ROUTE
from iladub.route.oracle import DEC
from iladub.route.router import _ONTOLOGIES, _SHAPES, ILADUB, MembraneRefusal

TYPES_PATH = Path(__file__).resolve().parents[3] / "vocab" / "ontology" / "route-types.ttl"

_ANCHOR_NAMESPACES = ("https://w3id.org/semanticarts/ns/ontology/gist/",
                      "https://spec.edmcouncil.org/fibo/ontology/")
_ANCHOR_LOCAL = re.compile(r"[A-Za-z0-9_.~#-]+(/[A-Za-z0-9_.~#-]+)*")   # term existence is not checked
_SAFE_NAME = re.compile(r"[A-Z][A-Za-z0-9]*")


def _sha(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8")).hexdigest()[:16]


def _proposal(label: str) -> URIRef:
    return ROUTE[f"proposal-{_sha(label)}"]


def _read(types_path: Path) -> Graph:
    return Graph().parse(types_path, format="turtle")


def _decided(g: Graph, label: str) -> bool:
    return (None, ILADUB.reviews, _proposal(label)) in g


# AXIOM, open world: a type is admitted only when a promotion decision produced it (evidence present);
# a bare `route:X a owl:Class` is nothing. `dec:produced` is the property `_decision` writes for the product.
_ADMITTED_RQ = """SELECT DISTINCT ?c WHERE {
    ?pd a iladub:PromotionDecision ; dec:produced ?c .
    ?c rdfs:subClassOf route:Document .
}"""


def admitted_types(types_path: Path = TYPES_PATH) -> list[str]:
    """The local names of the owned classes the owner admitted, sorted."""
    rows = _read(types_path).query(_ADMITTED_RQ, initNs={"iladub": ILADUB, "dec": DEC, "route": ROUTE,
                                                          "rdfs": RDFS})
    prefix = str(ROUTE)
    return sorted({str(r.c)[len(prefix):] for r in rows if str(r.c).startswith(prefix)})


def decided_labels(types_path: Path = TYPES_PATH) -> set[str]:
    """Labels of proposals the owner has admitted or refused; `proposals` does not offer them again."""
    g = _read(types_path)
    return {str(lbl) for p in g.objects(None, ILADUB.reviews) for lbl in g.objects(p, RDFS.label)}


def proposals(outputs: list[Path], types_path: Path = TYPES_PATH) -> list[tuple[str, int]]:
    """Distinct proposed labels in router outputs, with counts, most frequent first; labels already
    admitted or refused are left out."""
    counts: Counter[str] = Counter()
    for path in outputs:
        g = Graph().parse(path, format="turtle")
        for node in g.subjects(RDF.type, ROUTE.ProposedType):
            counts.update(str(lbl) for lbl in g.objects(node, RDFS.label))
    done = decided_labels(types_path)
    return sorted(((lbl, n) for lbl, n in counts.items() if lbl not in done), key=lambda r: (-r[1], r[0]))


_CARRIED = (ILADUB.surfaceText, ILADUB.suggestedAnchor, ILADUB.suggestedBy, ILADUB.confidence,
            ILADUB.fromRegion, ILADUB.status)


def _candidate(add: Graph, label: str, proposed_in: list[Path]) -> None:
    """Carry the router's proposition into the record: `iladub:reviews` ranges over CandidateConcept, so
    the reviewed node must be one, with the provenance the candidate shape requires. The first proposal
    with this label (by IRI) in the router outputs supplies it; none found is an error, never a fake."""
    found = []
    for path in proposed_in:
        g = Graph().parse(path, format="turtle")
        for node in g.subjects(RDFS.label, Literal(label)):
            if (node, RDF.type, ROUTE.ProposedType) in g:
                found.append((str(node), g, node))
    if not found:
        raise ValueError(f"no proposal labelled {label!r} in the router outputs")
    _, g, node = min(found, key=lambda f: f[0])
    proposal = _proposal(label)
    add.add((proposal, RDF.type, ILADUB.CandidateConcept))
    add.add((proposal, RDFS.label, Literal(label)))
    for pred in _CARRIED:
        for obj in g.objects(node, pred):
            add.add((proposal, pred, obj))


def _owner(owner: str) -> URIRef:
    return URIRef(f"urn:iladub:route:owner:{quote(owner, safe='')}")


def _decision(add: Graph, label: str, owner: str, rationale: str, slug: str, chosen: str,
              proposed_in: list[Path]) -> URIRef:
    """The PromotionDecision, its two options and the proposal it reviews. `slug` keys every IRI."""
    pd, proposal = ROUTE[f"decision-{slug}"], _proposal(label)
    admit_opt, refuse_opt = ROUTE[f"decision-{slug}-admit"], ROUTE[f"decision-{slug}-refuse"]
    _candidate(add, label, proposed_in)
    add.add((pd, RDF.type, ILADUB.PromotionDecision))
    add.add((pd, ILADUB.reviews, proposal))
    add.add((pd, DEC.decidedBy, _owner(owner)))
    add.add((_owner(owner), RDF.type, PROV.Person))
    add.add((_owner(owner), RDFS.label, Literal(owner)))
    add.add((pd, DEC.rationale, Literal(rationale)))
    for opt, name in ((admit_opt, "admit as a document type"), (refuse_opt, "refuse the proposed type")):
        add.add((opt, RDF.type, DEC.Option))
        add.add((opt, RDFS.label, Literal(name)))
        add.add((pd, DEC.optionSpace, opt))
    add.add((pd, DEC.chosen, admit_opt if chosen == "admit" else refuse_opt))
    return pd


def _append(types_path: Path, add: Graph) -> None:
    """Validate existing + addition, then append. Nothing is written when the membrane refuses."""
    for prefix, ns in (("route", ROUTE), ("rdfs", RDFS), ("owl", OWL), ("dec", DEC), ("iladub", ILADUB)):
        add.bind(prefix, Namespace(ns))
    data = _read(types_path)
    data += add
    for path in _ONTOLOGIES:
        data.parse(path, format="turtle")
    shapes = Graph()
    for path in _SHAPES:
        shapes.parse(path, format="turtle")
    conforms, _, text = validate(data, shacl_graph=shapes, inference="rdfs", advanced=True)
    if not conforms:
        raise MembraneRefusal(text)
    old = types_path.read_text(encoding="utf-8")
    new = old + ("" if old.endswith("\n") else "\n") + "\n" + add.serialize(format="turtle")
    tmp = types_path.with_name(types_path.name + ".tmp")
    tmp.write_text(new, encoding="utf-8")
    tmp.replace(types_path)


def admit(proposal_label: str, type_name: str, anchor: URIRef, owner: str, types_path: Path = TYPES_PATH,
          *, proposed_in: list[Path], rationale: str = "the owner admits the proposed type") -> URIRef:
    """Admit `proposal_label` (found in the router outputs `proposed_in`) as the owned class `route:<type_name>`, anchored to gist or FIBO. Returns it."""
    if not _SAFE_NAME.fullmatch(type_name):
        raise ValueError(f"{type_name!r} is not a safe class name (a capital, then letters and digits)")
    prefix = next((p for p in _ANCHOR_NAMESPACES if str(anchor).startswith(p)), None)
    if prefix is None:
        raise ValueError(f"anchor {anchor} is not in the gist or FIBO namespace")
    if not _ANCHOR_LOCAL.fullmatch(str(anchor)[len(prefix):]):
        raise ValueError(f"anchor {anchor} needs a non-empty IRI-safe name after the namespace")
    cls = ROUTE[type_name]
    known = _read(types_path)
    if (cls, None, None) in known or (cls, None, None) in Graph().parse(_ONTOLOGIES[0], format="turtle"):
        raise ValueError(f"route:{type_name} is already defined")
    if _decided(known, proposal_label):
        raise ValueError(f"{proposal_label!r} has already been admitted or refused")
    add = Graph()
    pd = _decision(add, proposal_label, owner, rationale, type_name, "admit", proposed_in)
    add.add((cls, RDF.type, OWL.Class))
    add.add((cls, RDFS.subClassOf, ROUTE.Document))
    add.add((cls, RDFS.subClassOf, URIRef(anchor)))
    add.add((cls, RDFS.label, Literal(proposal_label)))
    add.add((pd, DEC.produced, cls))
    _append(types_path, add)
    return cls


def refuse(proposal_label: str, owner: str, types_path: Path = TYPES_PATH,
           *, proposed_in: list[Path], rationale: str = "the owner refuses the proposed type") -> URIRef:
    """Record the owner refusing `proposal_label`: the same decision, the other option, no class written."""
    if _decided(_read(types_path), proposal_label):
        raise ValueError(f"{proposal_label!r} has already been admitted or refused")
    add = Graph()
    pd = _decision(add, proposal_label, owner, rationale, f"refused-{_sha(proposal_label)}", "refuse", proposed_in)
    _append(types_path, add)
    return pd
