"""The document router: bytes in, one traced graph out (document-router plan, Task 6; spec § 4-§ 5).

No decision about a page is made in this file. Each is classed (CLAUDE.md § 8):

NEURAL — Q-boundary and Q-doctype. A model proposes (proposers.py), an oracle disposes.
AXIOM — every admission (oracle.check_*, route-boundary.rq, route-checklist.rq), every rule firing
(rules.py and its queries), and what may cross (route-shapes.ttl, dec-shapes.ttl, iladub-shapes.ttl; a
non-conforming graph raises, the producer-side guard of CLAUDE.md § "Producer-side guards").
PROCEDURAL — decidable exact computation, irreducible because it only follows answers already
disposed: climbing the ladder in order, cutting extents at the admitted starts, withdrawing a start
the split oracle refused, and writing the holons. There is no tolerance and no constant here. Raw
extraction is lines.py.
The PDF's first start is GIVEN, not read (AXIOM-shaped: an exact minimum, no judgement): it is the
topmost line of page 1 (smallest `top`, ties to the lower listing index), not the first one pdfium lists,
which may be a footer. Only the cited line and `startsAt` change; the extent keeps listing order.

CALLS, each a refusal over a guess (a refusal is not wrong, spec § 6 B3):
- A refused page means nobody knows whether a document starts on it, so from there to the PDF's end
  no extent is asserted. One document with no extent stands for that tail, and its later pages are
  not put to the proposers, since no answer could assert anything: each is refused as
  `boundary-refused`, the same reason its document carries. The extent before that page keeps its
  start and its type but gets no end: the refused page may have continued it (spec § 6 B3).
- A start the split oracle refuses is withdrawn: its page's holon becomes a refusal, and that line is
  asserted nowhere, neither as the next document's start nor as the previous one's end. The two
  documents stay two (merging would assert a continuation nobody answered), both refused.
- A document whose type was already refused keeps that reason through a failed split; a holon has
  exactly one reason (S3), and this one says why the split failed.
- `previous_tail` is the previous lined page whole: any shorter tail is a line count to tune.
- A refusal carries the rung of the last answer the oracle refused. When nothing answered it carries
  no rung and its rationale says so, so a model outage never reads as a rule refusing.
- A `route:ProposedType` needs what `iladub:CandidateConceptShape` needs, confidence included, and only
  the proposer can report that. Absent or outside [0,1] means no candidate (never clamped); the "not a
  contract" stands, a label not being needed to assert it. Its `iladub:surfaceText` is the model's own
  label, so no line's text enters the graph anywhere. A label equal to a whole line of the extent
  (casefolded, whitespace normalised; not a substring, no length) is a quotation, not a name: no candidate.

Nothing is written back until the split oracle has run and the graph has crossed the membrane; rule
answers and withdrawn answers are never written back. The router reads the PDF's bytes and never its
name: every IRI is minted from the bytes' hash (lines.line_iri).
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from itertools import groupby
from pathlib import Path
from typing import Callable
from urllib.parse import quote

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, RDFS, URIRef
from rdflib.namespace import PROV, XSD

from iladub.route.lines import ROUTE, Line, _decimal, extract_lines, line_iri, lines_graph
from iladub.route.oracle import (DEC, BoundaryAnswer, DoctypeAnswer, check_boundary_local,
                                 check_boundary_split, check_doctype)
from iladub.route.proposers import Proposer, listing
from iladub.route.rules import rule_boundary, rule_doctype, write_back_boundary, write_back_doctype

ILADUB = Namespace("https://w3id.org/iladub#")

_VOCAB = Path(__file__).resolve().parents[3] / "vocab"
_ONTOLOGIES = (_VOCAB / "ontology" / "route.ttl", _VOCAB / "ontology" / "dec.ttl",
               _VOCAB / "ontology" / "iladub.ttl")
_SHAPES = (_VOCAB / "shapes" / "route-shapes.ttl", _VOCAB / "shapes" / "dec-shapes.ttl",
           _VOCAB / "shapes" / "iladub-shapes.ttl")
_ALIGNMENT = _VOCAB / "ontology" / "route-align.ttl"

# Proposer client -> rung. An unknown client raises before it is asked: configuration, not a reading.
_MODEL_RUNG = {"RouterHaiku": ROUTE.HaikuRung, "RouterJev": ROUTE.JevRung}

_BOUNDARY_SPACE = (ROUTE.StartsOption, ROUTE.ContinuesOption, ROUTE.RefusedOption)
_DOCTYPE_SPACE = (ROUTE.ContractOption, ROUTE.NotAContractOption, ROUTE.RefusedOption)

_NO_TEXT = "no-text-layer"
_NO_ANSWER = "no-admitted-answer"
_BOUNDARY_REFUSED = "boundary-refused"
_SPLIT_REFUSED = "split-refused"

_NOT_ANSWERED = DoctypeAnswer("REFUSES", (), (), (), None, None)

_ROUTER_AGENT = URIRef("urn:iladub:route:agent:router")
_RULES_AGENT = URIRef("urn:iladub:route:agent:rules")


class MembraneRefusal(ValueError):
    """The router produced a graph its own membrane refuses: a defect here, never a reading."""


@dataclass(frozen=True)
class _Reading:
    """Where the ladder stopped. `answer` is None when no answer was admitted; `rung` and `model` then
    name the last answer the oracle refused, and `rung` is None when nothing answered."""
    answer: BoundaryAnswer | DoctypeAnswer | None
    rung: URIRef | None
    model: str | None


_NOBODY = _Reading(None, None, None)


def _climb(from_rule, proposers: list[Proposer], ask: Callable, admits: Callable) -> _Reading:
    """Rule, then each proposer in order; the first answer its oracle admits is kept. A rule proposes
    like a model does, so its answer goes through the same oracle."""
    last = _NOBODY
    if from_rule is not None:
        if admits(from_rule):
            return _Reading(from_rule, ROUTE.RuleRung, None)
        last = _Reading(None, ROUTE.RuleRung, None)
    for proposer in proposers:
        rung = _MODEL_RUNG[proposer.client]
        got = ask(proposer)
        if got is None:
            continue
        if admits(got.answer):
            return _Reading(got.answer, rung, got.model)
        last = _Reading(None, rung, got.model)
    return last


def _at(line: Line) -> str:
    return f"p{line.page} l{line.index}"


def _ats(lines: list[Line]) -> str:
    return ", ".join(_at(ln) for ln in lines)


def _source(reading: _Reading) -> str:
    return reading.model or "a written-back rule"


def _who(reading: _Reading) -> str:
    return f"decided by {_source(reading)}"


def _no_admission(reading: _Reading, oracle: str) -> str:
    if reading.rung is None:
        return "no rule and no proposer answered"
    return f"the {oracle} did not admit the answer from {_source(reading)}"


def _is_confidence(x: float | None) -> bool:
    """Decidable exact arithmetic; NaN fails both comparisons."""
    return x is not None and 0 <= x <= 1


def _gist_anchor() -> URIRef:
    """`route:Document`'s superclass as the alignment module states it; no gist IRI lives in Python."""
    (anchor,) = Graph().parse(_ALIGNMENT, format="turtle").objects(ROUTE.Document, RDFS.subClassOf)
    return anchor


def _quotes_a_line(label: str, extent: list[Line]) -> bool:
    """AXIOM-shaped equality, PROCEDURAL only in being string normalisation: does the label equal a whole
    line? Why not a rule or a model: it is exact equality of two strings, with nothing to tune."""
    norm = lambda text: " ".join(text.casefold().split())  # noqa: E731
    return norm(label) in {norm(ln.text) for ln in extent}


def _doctype_lines(answer: DoctypeAnswer, extent: list[Line]) -> list[Line]:
    cited = (*answer.party_lines, *answer.commitment_lines, *answer.other_evidence_lines)
    return [extent[i] for i in sorted(set(cited))]


def _boundary_lines(answer: BoundaryAnswer, page: list[Line]) -> list[Line]:
    cited = set(answer.evidence_lines)
    if answer.start_line is not None:
        cited.add(answer.start_line)
    return [page[i] for i in sorted(cited)]


def _doctype_words(answer: DoctypeAnswer, extent: list[Line]) -> str:
    if answer.kind == "CONTRACT":
        return (f"contract: parties {_ats([extent[i] for i in answer.party_lines])}; "
                f"commitment {_ats([extent[i] for i in answer.commitment_lines])}")
    return f"not a contract: other-kind evidence {_ats([extent[i] for i in answer.other_evidence_lines])}"


class _Trace:
    """The output graph: one holon per answer, under IRIs minted from the PDF's hash alone."""

    def __init__(self, pdf_sha: str, lines: list[Line]):
        self.base = f"urn:iladub:route:{pdf_sha[:12]}"
        self.sha = pdf_sha
        self.g = lines_graph(lines, pdf_sha)
        for prefix, ns in (("dec", DEC), ("prov", PROV), ("rdfs", RDFS)):
            self.g.bind(prefix, ns)

    def line(self, line: Line) -> URIRef:
        return line_iri(self.sha, line)

    def _agent(self, reading: _Reading) -> URIRef:
        if reading.model:
            agent = URIRef(f"urn:iladub:route:agent:{quote(reading.model, safe='')}")
        elif reading.rung == ROUTE.RuleRung:
            agent = _RULES_AGENT
        else:
            agent = _ROUTER_AGENT
        self.g.add((agent, RDF.type, PROV.SoftwareAgent))
        return agent

    def _holon(self, iri: URIRef, cls: URIRef, space, chosen: URIRef, reading: _Reading,
               used: list[Line], rationale: str, *, oracle: URIRef | None = None,
               reason: str | None = None) -> None:
        g = self.g
        g.add((iri, RDF.type, cls))
        if reading.rung is not None:
            g.add((iri, ROUTE.rung, reading.rung))
        for option in space:
            g.add((iri, DEC.optionSpace, option))
        g.add((iri, DEC.chosen, chosen))
        g.add((iri, DEC.decidedBy, self._agent(reading)))
        g.add((iri, DEC.rationale, Literal(rationale)))
        if reading.model:
            g.add((iri, ROUTE.modelId, Literal(reading.model)))
        if oracle is not None:
            g.add((iri, ROUTE.admittedBy, oracle))
        if reason is not None:
            g.add((iri, ROUTE.refusalReason, Literal(reason)))
        for line in used:
            g.add((iri, PROV.used, self.line(line)))

    def boundary(self, page_no: int, chosen: URIRef, reading: _Reading, used: list[Line], rationale: str,
                 *, oracle: URIRef | None = None, reason: str | None = None) -> None:
        iri = URIRef(f"{self.base}:boundary:p{page_no}")
        self.g.add((iri, ROUTE.aboutPage, Literal(page_no, datatype=XSD.integer)))
        self._holon(iri, ROUTE.BoundaryDecision, _BOUNDARY_SPACE, chosen, reading, used, rationale,
                    oracle=oracle, reason=reason)

    def document(self, order: int) -> URIRef:
        iri = URIRef(f"{self.base}:doc:{order}")
        self.g.add((iri, RDF.type, ROUTE.Document))
        self.g.add((iri, ROUTE.order, Literal(order, datatype=XSD.integer)))
        return iri

    def doctype(self, doc: URIRef, order: int, chosen: URIRef, reading: _Reading, used: list[Line],
                rationale: str, *, oracle: URIRef | None = None, reason: str | None = None) -> None:
        iri = URIRef(f"{self.base}:doctype:{order}")
        self.g.add((iri, ROUTE.aboutDocument, doc))
        self._holon(iri, ROUTE.DoctypeDecision, _DOCTYPE_SPACE, chosen, reading, used, rationale,
                    oracle=oracle, reason=reason)

    def admitted_doctype(self, doc: URIRef, order: int, reading: _Reading, extent: list[Line]) -> None:
        answer = reading.answer
        chosen = ROUTE.ContractOption if answer.kind == "CONTRACT" else ROUTE.NotAContractOption
        self.doctype(doc, order, chosen, reading, _doctype_lines(answer, extent),
                     f"{_doctype_words(answer, extent)}; {_who(reading)}; admitted by the contract checklist",
                     oracle=ROUTE.ChecklistOracle)
        if answer.kind == "CONTRACT":
            self.g.add((doc, RDF.type, ROUTE.ContractDocument))
        elif answer.admitted_type is not None:
            self.g.add((doc, RDF.type, ROUTE[answer.admitted_type]))
        elif (answer.proposed_type is not None and _is_confidence(answer.confidence)
              and not _quotes_a_line(answer.proposed_type, extent)):
            self._proposed_type(doc, order, reading, extent)

    def _proposed_type(self, doc: URIRef, order: int, reading: _Reading, extent: list[Line]) -> None:
        answer, g = reading.answer, self.g
        proposed = URIRef(f"{self.base}:proposed:{order}")
        g.add((proposed, RDF.type, ROUTE.ProposedType))
        g.add((proposed, RDFS.label, Literal(answer.proposed_type)))
        g.add((proposed, ROUTE.proposedFor, doc))
        g.add((proposed, ILADUB.surfaceText, Literal(answer.proposed_type)))
        g.add((proposed, ILADUB.suggestedAnchor, _gist_anchor()))
        g.add((proposed, ILADUB.suggestedBy, self._agent(reading)))
        g.add((proposed, ILADUB.confidence, _decimal(answer.confidence)))
        g.add((proposed, ILADUB.status, ILADUB.proposed))
        for i in answer.other_evidence_lines:
            g.add((proposed, ILADUB.fromRegion, self.line(extent[i])))


def _check_membrane(g: Graph) -> None:
    data = Graph()
    data += g
    for path in _ONTOLOGIES:
        data.parse(path, format="turtle")
    shapes = Graph()
    for path in _SHAPES:
        shapes.parse(path, format="turtle")
    conforms, _, text = validate(data, shacl_graph=shapes, inference="rdfs", advanced=True)
    if not conforms:
        raise MembraneRefusal(text)


def _no_text_layer(pdf_sha: str) -> Graph:
    trace = _Trace(pdf_sha, [])
    trace.boundary(1, ROUTE.RefusedOption, _NOBODY, [],
                   "refused: no page of the PDF has a line of text", reason=_NO_TEXT)
    return trace.g


def route(pdf: bytes, *, learn: bool, proposers: list[Proposer], rules: Graph, admitted: list[str]) -> Graph:
    """Split one PDF into documents and say what each is. `rules` gains triples only under `learn`,
    and only in memory: persisting them is the caller's."""
    pdf_sha = hashlib.sha256(pdf).hexdigest()
    lines = extract_lines(pdf)
    if not lines:
        g = _no_text_layer(pdf_sha)
        _check_membrane(g)
        return g

    pages = [list(group) for _, group in groupby(lines, key=lambda ln: ln.page)]
    trace = _Trace(pdf_sha, lines)
    given = _Reading(None, ROUTE.GivenRung, None)
    first = min(pages[0], key=lambda ln: (ln.top, ln.index))
    trace.boundary(first.page, ROUTE.StartsOption, given, [first],
                   f"the topmost line of the PDF starts its first document: {_at(first)}")

    # Q-boundary, page by page, up to the first page nobody could answer.
    extents: list[list[Line]] = [list(pages[0])]
    starts: list[tuple[list[Line], _Reading] | None] = [None]   # per extent: the page and reading that start it
    continues: list[tuple[list[Line], _Reading]] = []
    refused_at: int | None = None
    for k, page in enumerate(pages[1:], start=1):
        tail = "\n".join(ln.text for ln in pages[k - 1])
        reading = _climb(rule_boundary(page, rules), proposers,
                         lambda p: p.boundary(listing(page), tail),
                         lambda a: check_boundary_local(a, page, first_page=False).admitted)
        answer = reading.answer
        if answer is None:
            refused_at = k
            trace.boundary(page[0].page, ROUTE.RefusedOption, reading, [],
                           f"refused: page {page[0].page}: {_no_admission(reading, 'boundary oracle')}",
                           reason=_NO_ANSWER)
            break
        if answer.verdict == "STARTS":
            extents[-1].extend(page[:answer.start_line])
            extents.append(list(page[answer.start_line:]))
            starts.append((page, reading))
        else:
            extents[-1].extend(page)
            continues.append((page, reading))
            trace.boundary(page[0].page, ROUTE.ContinuesOption, reading, _boundary_lines(answer, page),
                           f"page {page[0].page} continues the document: evidence "
                           f"{_ats(_boundary_lines(answer, page))}; {_who(reading)}; admitted by the boundary oracle",
                           oracle=ROUTE.BoundaryOracle)
    if refused_at is not None:
        for page in pages[refused_at + 1:]:
            trace.boundary(page[0].page, ROUTE.RefusedOption, _NOBODY, [],
                           f"refused: page {pages[refused_at][0].page} was refused, so no extent is "
                           f"asserted from there; page {page[0].page} was not asked",
                           reason=_BOUNDARY_REFUSED)

    # Q-doctype, per extent.
    types = set(admitted)
    doctypes = [_climb(rule_doctype(extent, rules), proposers,
                       lambda p: p.doctype(listing(extent), list(admitted)),
                       lambda a: check_doctype(a, extent, types).admitted)
                for extent in extents]

    # Every provisional start, disposed on the provisional extents.
    withdrawn = {
        k for k in range(1, len(extents))
        if not check_boundary_split(extents[k - 1], doctypes[k - 1].answer or _NOT_ANSWERED,
                                    extents[k], doctypes[k].answer or _NOT_ANSWERED,
                                    admitted_types=frozenset(admitted)).admitted
    }
    for k in range(1, len(extents)):
        page, reading = starts[k]
        start_line = page[reading.answer.start_line]
        cited = _boundary_lines(reading.answer, page)
        if k in withdrawn:
            trace.boundary(page[0].page, ROUTE.RefusedOption, reading, cited,
                           f"refused: a start at {_at(start_line)} ({_who(reading)}) was withdrawn, the "
                           "split oracle did not admit the two documents around it",
                           reason=_SPLIT_REFUSED)
        else:
            trace.boundary(page[0].page, ROUTE.StartsOption, reading, cited,
                           f"a new document starts at {_at(start_line)}: evidence {_ats(cited)}; "
                           f"{_who(reading)}; admitted by the boundary oracle",
                           oracle=ROUTE.BoundaryOracle)

    # The documents. A start is asserted only if it survived. An end only if what makes it survived: the
    # next start, or, for the last extent, the PDF's end with no refused page in between.
    for k, (extent, reading) in enumerate(zip(extents, doctypes)):
        order = k + 1
        doc = trace.document(order)
        if k not in withdrawn:
            trace.g.add((doc, ROUTE.startsAt, trace.line(first if k == 0 else extent[0])))
        before_refused_page = refused_at is not None and k == len(extents) - 1
        if k + 1 not in withdrawn and not before_refused_page:
            trace.g.add((doc, ROUTE.endsAt, trace.line(extent[-1])))
        if reading.answer is None:
            trace.doctype(doc, order, ROUTE.RefusedOption, reading, [],
                          f"refused: the document at {_at(first if k == 0 else extent[0])}: {_no_admission(reading, 'contract checklist')}",
                          reason=_NO_ANSWER)
        elif k in withdrawn or k + 1 in withdrawn:
            trace.doctype(doc, order, ROUTE.RefusedOption, reading, _doctype_lines(reading.answer, extent),
                          f"refused: {_doctype_words(reading.answer, extent)}; {_who(reading)}; withdrawn, the "
                          "split oracle did not admit a start next to this document",
                          reason=_SPLIT_REFUSED)
        else:
            trace.admitted_doctype(doc, order, reading, extent)
    if refused_at is not None:
        order = len(extents) + 1
        trace.doctype(trace.document(order), order, ROUTE.RefusedOption, _NOBODY, [],
                      f"refused: page {pages[refused_at][0].page} was refused, so this stands for everything "
                      "from there to the end of the PDF, with no extent",
                      reason=_BOUNDARY_REFUSED)

    _check_membrane(trace.g)

    if learn:
        for page, reading in continues:
            if reading.model:
                write_back_boundary(reading.answer, page, rules)
        for k in range(1, len(extents)):
            page, reading = starts[k]
            if reading.model and k not in withdrawn:
                write_back_boundary(reading.answer, page, rules)
        for k, (extent, reading) in enumerate(zip(extents, doctypes)):
            if reading.model and reading.answer is not None and k not in withdrawn and k + 1 not in withdrawn:
                write_back_doctype(reading.answer, extent, rules)
    return trace.g
