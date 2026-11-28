"""The router scorer over hand-built graphs (document-router plan, Task 9). No model, no PDF."""
from rdflib import Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import XSD

from iladub.route.lines import Line, lines_graph
from scripts.synthetic_contracts.maps import Box
from scripts.synthetic_contracts.score import agree, score
from scripts.synthetic_contracts.truth import PartTruth, Truth

ROUTE = Namespace("https://w3id.org/iladub/route#")
DEC = Namespace("https://w3id.org/iladub/dec#")
SHA = "a" * 64


def L(page, index, top):
    return Line(page=page, index=index, text=f"t{page}.{index}", top=top, bottom=top + 10, x0=0, x1=100)


def truth(*parts):
    """parts: (id, type, [(page, top, bottom)...], parent)"""
    ps = tuple(PartTruth(i, t, tuple(Box(p, 0.0, a, 595.0, b) for p, a, b in boxes), parent)
               for i, t, boxes, parent in parts)
    return Graph().parse(data=Truth("t", "mixed", (), (), None, "draft", ps, (), None).to_turtle(),
                         format="turtle")


def line_node(line):
    return URIRef(f"urn:iladub:route:{SHA[:12]}:p{line.page}:l{line.index}")


class Out:
    def __init__(self, lines):
        self.g = lines_graph(lines, SHA)
        self.n = 0

    def _decision(self, cls, chosen, rung):
        self.n += 1
        d = URIRef(f"urn:t:d{self.n}")
        self.g.add((d, RDF.type, cls))
        self.g.add((d, DEC.chosen, ROUTE[chosen]))
        if rung:
            self.g.add((d, ROUTE.rung, ROUTE[rung]))
        return d

    def boundary(self, page, chosen, rung=None):
        d = self._decision(ROUTE.BoundaryDecision, chosen, rung)
        self.g.add((d, ROUTE.aboutPage, Literal(page, datatype=XSD.integer)))

    def doc(self, order, start=None, end=None, doctype=None, rung=None):
        doc = URIRef(f"urn:t:doc{order}")
        self.g.add((doc, RDF.type, ROUTE.Document))
        if start is not None:
            self.g.add((doc, ROUTE.startsAt, line_node(start)))
        if end is not None:
            self.g.add((doc, ROUTE.endsAt, line_node(end)))
        if doctype:
            d = self._decision(ROUTE.DoctypeDecision, doctype, rung)
            self.g.add((d, ROUTE.aboutDocument, doc))


# doc A (contract-form): p1, p2 above 400; doc B (rules): p2 from 400, p3.
TRUTH = truth(("a", "contract-form", [(1, 0, 842), (2, 0, 400)], None),
              ("b", "rules", [(2, 400, 842), (3, 0, 842)], None),
              ("a.blank", "blank", [(1, 100, 200)], "a"),
              ("a.table", "table", [(2, 100, 200)], "a"))
P1 = [L(1, 0, 50), L(1, 1, 300)]
P2 = [L(2, 0, 50), L(2, 1, 380), L(2, 2, 420), L(2, 3, 800)]
P3 = [L(3, 0, 50)]
LINES = P1 + P2 + P3


def test_mid_page_start_scored_exact():
    right, early, late = Out(LINES), Out(LINES), Out(LINES)
    right.doc(1, P1[0]); right.doc(2, P2[2])
    early.doc(1, P1[0]); early.doc(2, P2[1])           # one line too early: still inside doc A's box
    late.doc(1, P1[0]); late.doc(2, P2[3])             # one line too late: doc B's own first line is higher up
    assert (score(right.g, TRUTH, LINES).b1_correct, score(right.g, TRUTH, LINES).b1_wrong) == (2, 0)
    assert (score(early.g, TRUTH, LINES).b1_correct, score(early.g, TRUTH, LINES).b1_wrong) == (1, 1)
    assert (score(late.g, TRUTH, LINES).b1_correct, score(late.g, TRUTH, LINES).b1_wrong) == (1, 1)


def test_footer_listed_first_does_not_make_a_correct_start_wrong():
    # pdfium lists the page's footer (top 824, doc B's box) BEFORE the lines above it: only lines
    # strictly higher on the page than the start count as earlier.
    p2 = [L(2, 0, 824), L(2, 1, 50), L(2, 2, 380), L(2, 3, 420)]
    lines = P1 + p2 + P3
    o = Out(lines)
    o.doc(1, P1[0]); o.doc(2, p2[3])
    s = score(o.g, TRUTH, lines)
    assert (s.b1_correct, s.b1_wrong) == (2, 0)


def test_given_start_cites_the_topmost_line_when_a_footer_is_listed_first():
    p1 = [L(1, 0, 800), L(1, 1, 50), L(1, 2, 300)]     # footer listed first, as pdfium does
    lines = p1 + P2 + P3
    o = Out(lines)
    o.boundary(1, "StartsOption", "GivenRung")
    o.doc(1, p1[1]); o.doc(2, P2[2])                   # router-shaped: the topmost line starts doc 1
    s = score(o.g, TRUTH, lines)
    assert (s.b1_correct, s.b1_wrong) == (2, 0)


def test_truth_start_on_a_page_with_no_boundary_decision_is_unaccounted():
    o = Out(LINES)
    o.boundary(1, "StartsOption", "GivenRung")         # page 2 (doc B's start) carries no decision
    o.doc(1, P1[0])
    s = score(o.g, TRUTH, LINES)
    assert (s.unaccounted, s.b1_wrong, s.refused) == (1, 0, 0)
    o.boundary(2, "RefusedOption")                     # a refusal accounts for the page
    assert score(o.g, TRUTH, LINES).unaccounted == 0


def test_start_on_a_page_that_is_not_the_documents_first_is_wrong():
    o = Out(LINES)
    o.doc(1, P1[0]); o.doc(2, P3[0])                   # doc B began on page 2
    assert score(o.g, TRUTH, LINES).b1_wrong == 1


def test_continues_over_a_truth_start_is_wrong():
    o = Out(LINES)
    o.boundary(2, "ContinuesOption", "HaikuRung")      # page 2 holds doc B's start
    o.boundary(3, "ContinuesOption", "HaikuRung")      # page 3 holds none
    s = score(o.g, TRUTH, LINES)
    assert (s.b1_correct, s.b1_wrong) == (1, 1)


def test_refusal_counts_but_is_not_wrong():
    o = Out(LINES)
    o.boundary(2, "RefusedOption")
    o.doc(1, P1[0], doctype="RefusedOption")           # no rung: nobody answered
    s = score(o.g, TRUTH, LINES)
    assert (s.refused, s.b1_wrong, s.b2_wrong, s.b2_correct) == (2, 0, 0, 0)
    assert s.rung_counts == {}


def test_doctype_against_truth_and_rungs_on_non_refused_only():
    o = Out(LINES)
    o.doc(1, P1[0], P1[1], "ContractOption", "RuleRung")
    o.doc(2, P2[2], doctype="ContractOption", rung="HaikuRung")      # B is rules: wrong
    o.boundary(2, "RefusedOption", "HaikuRung")
    s = score(o.g, TRUTH, LINES)
    assert (s.b2_correct, s.b2_wrong, s.refused) == (1, 1, 1)
    assert s.rung_counts == {"RuleRung": 1, "HaikuRung": 1}


def test_withdrawn_start_is_not_an_asserted_start():
    o = Out(LINES)
    o.doc(1, P1[0], doctype="RefusedOption")
    o.doc(2, None, doctype="RefusedOption")            # start withdrawn: no startsAt
    o.boundary(2, "RefusedOption", "HaikuRung")
    s = score(o.g, TRUTH, LINES)
    assert (s.b1_correct, s.b1_wrong, s.refused) == (1, 0, 3)


def test_subparts_are_not_documents():
    # A start in a sub-part's box is judged against its parent document, and a table or blank never
    # adds an expected document: only the two top-level parts own a start page.
    o = Out(LINES)
    o.doc(1, P1[0]); o.doc(2, P2[2])
    o.boundary(3, "ContinuesOption", "RuleRung")
    s = score(o.g, TRUTH, LINES)
    assert (s.b1_correct, s.b1_wrong) == (3, 0)


def test_agree_ignores_refusals():
    a, b = Out(LINES), Out(LINES)
    a.boundary(2, "StartsOption"); b.boundary(2, "StartsOption")      # agree
    a.boundary(3, "ContinuesOption"); b.boundary(3, "RefusedOption")  # refused vs asserted
    a.doc(1, P1[0], doctype="ContractOption"); b.doc(1, P1[0], doctype="NotAContractOption")  # disagree
    a.doc(2, P2[2], doctype="RefusedOption"); b.doc(2, P2[2], doctype="RefusedOption")        # both refused
    assert agree(a.g, b.g) == (1, 1, 1)
