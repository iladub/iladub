"""The router scorer: a router's output graph against the synthetic truth (document-router plan,
Task 9; spec § 6 B1-B4, § 10). Licence: Apache-2.0.

Justified PROCEDURAL (CLAUDE.md § 8): this is an oracle, not a reader. It compares two finished graphs
with exact containment and equality; no decision about a page is made here and no tolerance exists.
It may read the truth because it lives in this package; no reader may call it (A3).

Scoring contract. Truth parts WITHOUT `syn:parent` are the documents; `contract-form` and
`charter-party` are contracts (`route:ContractOption`), `rules` is not (`route:NotAContractOption`);
sub-parts (`blank`, `table`) are ignored. Truth boxes are top-left origin in output-page points,
the same frame as `Line.top` (truth.py docstring), so a line's `top` is compared to a box's
`[top, bottom)` as it is, with no conversion.

B1 - an asserted start is correct iff its line lies in a box of a truth document, that page is where
that document begins, and no line on that page with a strictly smaller `top` (strictly higher up)
lies in that document's boxes: the clause catches a LATE start. It is about position on the page, not
the extractor's listing order (pdfium lists a footer before the lines above it). An asserted CONTINUES
on a page where a truth document begins is wrong. A start the split oracle withdrew is a refusal
and has no `route:startsAt`, so it is not an asserted start.
B2 - an asserted doctype is correct iff the document its extent starts in has that truth type.
A refusal is never wrong; it is counted in `refused`. A truth start on a page that carries no boundary
decision (a page with no text layer) is neither wrong nor refused: it is `unaccounted`. `rung_counts` counts non-refused decisions only.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path

from rdflib import Graph, Namespace, RDF, URIRef

from scripts.synthetic_contracts.maps import Box
from scripts.synthetic_contracts.truth import truth_from_graph

ROUTE = Namespace("https://w3id.org/iladub/route#")
DEC = Namespace("https://w3id.org/iladub/dec#")

_EXPECTED = {"contract-form": ROUTE.ContractOption, "charter-party": ROUTE.ContractOption,
             "rules": ROUTE.NotAContractOption}


@dataclass(frozen=True)
class Score:
    b1_correct: int = 0
    b1_wrong: int = 0
    b2_correct: int = 0
    b2_wrong: int = 0
    refused: int = 0
    unaccounted: int = 0
    rung_counts: dict[str, int] = field(default_factory=dict)


def _documents(truth: Graph) -> list[tuple[str, tuple[Box, ...]]]:
    t = truth_from_graph(truth)
    out = []
    for p in t.parts:
        if p.parent is None:
            if p.type not in _EXPECTED:
                raise ValueError(f"truth part {p.id}: top-level type {p.type!r} has no expected outcome")
            out.append((p.type, p.boxes))
    return out


def _inside(box: Box, page: int, top: float) -> bool:
    return box.page == page and box.top <= top < box.bottom


def _owner(docs, page: int, top: float):
    for doc in docs:
        if any(_inside(b, page, top) for b in doc[1]):
            return doc
    return None


def _decisions(g: Graph):
    return [d for cls in (ROUTE.BoundaryDecision, ROUTE.DoctypeDecision) for d in g.subjects(RDF.type, cls)]


def _line_of(g: Graph, by_pos: dict, iri: URIRef):
    return by_pos[(int(g.value(iri, ROUTE.onPage)), int(g.value(iri, ROUTE.lineIndex)))]


def _start_correct(docs, start, page_lines) -> bool:
    doc = _owner(docs, start.page, start.top)
    if doc is None or start.page != min(b.page for b in doc[1]):
        return False
    return not any(ln.top < start.top and _owner([doc], ln.page, ln.top) for ln in page_lines)


def score(route_graph: Graph, truth_graph: Graph, lines: list) -> Score:
    g, docs = route_graph, _documents(truth_graph)
    by_pos = {(ln.page, ln.index): ln for ln in lines}
    by_page: dict[int, list] = {}
    for ln in lines:
        by_page.setdefault(ln.page, []).append(ln)
    starts_pages = {min(b.page for b in boxes) for _, boxes in docs}
    c1 = w1 = c2 = w2 = refused = 0
    decided = {int(g.value(d, ROUTE.aboutPage)) for d in g.subjects(RDF.type, ROUTE.BoundaryDecision)}
    unaccounted = sum(1 for _, boxes in docs if min(b.page for b in boxes) not in decided)
    rungs: dict[str, int] = {}
    for doc in g.subjects(RDF.type, ROUTE.Document):
        iri = g.value(doc, ROUTE.startsAt)
        if iri is not None:
            start = _line_of(g, by_pos, iri)
            ok = _start_correct(docs, start, by_page[start.page])
            c1, w1 = c1 + ok, w1 + (not ok)
    for d in _decisions(g):
        chosen = g.value(d, DEC.chosen)
        if chosen == ROUTE.RefusedOption:
            refused += 1
            continue
        rung = g.value(d, ROUTE.rung)
        if rung is not None:
            name = str(rung).rsplit("#", 1)[1]
            rungs[name] = rungs.get(name, 0) + 1
        if (d, RDF.type, ROUTE.BoundaryDecision) in g:
            if chosen == ROUTE.ContinuesOption:
                ok = int(g.value(d, ROUTE.aboutPage)) not in starts_pages
                c1, w1 = c1 + ok, w1 + (not ok)
        else:
            doc = g.value(d, ROUTE.aboutDocument)
            anchor = g.value(doc, ROUTE.startsAt) or g.value(doc, ROUTE.endsAt)
            owner = None
            if anchor is not None:
                ln = _line_of(g, by_pos, anchor)
                owner = _owner(docs, ln.page, ln.top)
            ok = owner is not None and _EXPECTED[owner[0]] == chosen
            c2, w2 = c2 + ok, w2 + (not ok)
    return Score(c1, w1, c2, w2, refused, unaccounted, rungs)


def _outcomes(g: Graph) -> dict[tuple, tuple]:
    """Per decision, its key and outcome, comparable across two routings of the same PDF: a page's
    start by the start lines on that page, a document's type by the line its extent starts at."""
    out = {}
    for d in _decisions(g):
        chosen = g.value(d, DEC.chosen)
        if (d, RDF.type, ROUTE.BoundaryDecision) in g:
            page = int(g.value(d, ROUTE.aboutPage))
            starts = frozenset(
                s for doc in g.subjects(RDF.type, ROUTE.Document)
                if (s := g.value(doc, ROUTE.startsAt)) is not None and int(g.value(s, ROUTE.onPage)) == page)
            out[("boundary", page)] = (chosen, starts if chosen == ROUTE.StartsOption else None)
        else:
            doc = g.value(d, ROUTE.aboutDocument)
            out[("doctype", g.value(doc, ROUTE.startsAt) or doc)] = (chosen, None)
    return out


def agree(a: Graph, b: Graph) -> tuple[int, int, int]:
    """(agreeing, disagreeing asserted pairs, refused-vs-asserted). Both-refused and one-sided
    decisions are none of the three; a refusal is not wrong, so it cannot break agreement."""
    oa, ob = _outcomes(a), _outcomes(b)
    same = diff = mixed = 0
    for key in oa.keys() & ob.keys():
        ra, rb = oa[key][0] == ROUTE.RefusedOption, ob[key][0] == ROUTE.RefusedOption
        if ra and rb:
            continue
        if ra or rb:
            mixed += 1
        elif oa[key] == ob[key]:
            same += 1
        else:
            diff += 1
    return same, diff, mixed


def main(argv=None) -> int:
    """`python -m scripts.synthetic_contracts.score <router.ttl> <truth.ttl> <pdf>`: print the counts."""
    from iladub.route.lines import extract_lines

    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) != 3:
        print("usage: score <router.ttl> <truth.ttl> <pdf>", file=sys.stderr)
        return 2
    route_ttl, truth_ttl, pdf = args
    s = score(Graph().parse(route_ttl, format="turtle"), Graph().parse(truth_ttl, format="turtle"),
              extract_lines(Path(pdf).read_bytes()))
    print(f"b1 {s.b1_correct} correct {s.b1_wrong} wrong; b2 {s.b2_correct} correct {s.b2_wrong} wrong; "
          f"refused {s.refused}; unaccounted {s.unaccounted}; rungs {dict(sorted(s.rung_counts.items()))}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
