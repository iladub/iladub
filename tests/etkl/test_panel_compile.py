"""The compile runs the reader panel once per document, and the panel adds its own triples and
changes no other (spec 2026-11-30-reader-panel § 6 F5 and F6, § 15.2 items 8, 10, 11, 13).

One document here has no flag; `flagged` plants a reader that contests it, so the comparison is
also made with flags at the seal, and runs without the extra installed."""
import pdfplumber
import pytest
from rdflib import PROV, RDF, Graph, Literal
from rdflib.compare import isomorphic

from iladub.etkl import document, panel
from iladub.etkl.celltype import TAB
from iladub.etkl.compile import _DOC
from iladub.etkl.document import ETKL, compile_document
from tests.etkl import test_panel_queries as plants
from tests.etkl.fixtures import multi_section_ruled_pdf, simple_table_pdf

PANEL = f"{_DOC}/panel/"


@pytest.fixture(scope="module")
def pdf(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("panelc") / "simple.pdf")
    simple_table_pdf(path)
    return path


@pytest.fixture(scope="module")
def without(pdf):
    """The graph with the panel's call removed."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(panel, "run_panel", lambda *a: Graph())
        return compile_document(pdf).graph


@pytest.fixture
def flagged(monkeypatch, pdf, without):
    """A reader that mirrors the asserted table with two cells of one row swapped."""
    with pdfplumber.open(pdf) as doc:
        cells, refused = panel.admitted_cells(without, 0, doc.pages[0].chars)
    assert refused == 0 and len(cells) == 12
    read = plants._planted(plants.mirror(without, 0, cells), plants._swap(1))
    monkeypatch.setattr(panel, "available", lambda: True)
    monkeypatch.setattr(panel, "read_page", lambda path, page: read)


def _split(graph):
    """(the panel's triples, the rest): by subject (§ 15.2 item 8)."""
    mine, rest = Graph(), Graph()
    for s, p, o in graph:
        (mine if str(s).startswith(PANEL) else rest).add((s, p, o))
    return mine, rest


def test_extra_absent_is_identical(monkeypatch, pdf, without):
    monkeypatch.setattr(panel, "available", lambda: False)
    graph = compile_document(pdf).graph
    assert len(_split(graph)[0]) == 0
    assert isomorphic(graph, without)


def test_panel_triples_are_the_only_difference(pdf, without):
    pytest.importorskip("camelot")
    mine, rest = _split(compile_document(pdf).graph)
    assert len(mine) > 0
    assert len(set(mine.subjects(RDF.type, TAB.PanelRecord))) == 1
    assert set(mine.objects(None, TAB.noPanelReason)) == set(), "the page was compared"
    assert isomorphic(rest, without)


def test_flags_are_the_only_difference(flagged, pdf, without):
    rep = compile_document(pdf)
    mine, rest = _split(rep.graph)
    flags = plants._flags(mine)
    assert len(flags) == 4
    for f in flags:
        assert set(mine.objects(f, PROV.wasAttributedTo)) == {plants.AGENT}
        assert set(mine.objects(f, PROV.wasDerivedFrom)) == {plants.RECORD}
    assert rest.value(_DOC, ETKL.membraneHealth) is not None, "the derivation ran"
    assert isomorphic(rest, without)


def test_the_seal_sees_the_flags(flagged, pdf, monkeypatch):
    """A panel triple the shape refuses refuses the document: the call is before the membrane."""
    derive = panel.run_panel

    def two_tables(*a):
        out = derive(*a)
        out.add((min(out.subjects(RDF.type, TAB.ReadingDisagreement)), TAB.contestedIn, plants.T0))
        return out

    monkeypatch.setattr(panel, "run_panel", two_tables)
    with pytest.raises(document.MembraneRefusal, match="contested in exactly one"):
        compile_document(pdf)


def test_the_panel_runs_without_the_membrane(flagged, pdf):
    mine, _ = _split(compile_document(pdf, validate_shapes=False).graph)
    assert len(plants._flags(mine)) == 4


def test_compiling_twice_is_isomorphic(flagged, pdf):
    first, second = compile_document(pdf).graph, compile_document(pdf).graph
    assert len(plants._flags(first)) == 4
    assert isomorphic(first, second)


def test_a_raising_reader_does_not_abort_the_compile(monkeypatch, pdf, without):
    def raises(*a):
        raise RuntimeError("the reader's own")

    monkeypatch.setattr(panel, "available", lambda: True)
    monkeypatch.setattr(panel, "_read", raises)
    mine, rest = _split(compile_document(pdf).graph)
    assert mine.value(plants.RECORD, TAB.noPanelReason) == Literal("reader-failed")
    assert isomorphic(rest, without)


def test_compile_tables_does_not_run_the_panel(monkeypatch, tmp_path):
    path = str(tmp_path / "multi.pdf")
    multi_section_ruled_pdf(path)
    calls, page_compiles, compile_tables = [], [], document.compile_tables
    monkeypatch.setattr(panel, "run_panel", lambda *a: calls.append(a) or Graph())
    monkeypatch.setattr(document, "compile_tables",
                        lambda *a, **k: page_compiles.append(a) or compile_tables(*a, **k))
    rep = compile_document(path)
    assert len(page_compiles) > len(rep.pages), "the control: a page was compiled again"
    assert len(calls) == 1
    graph, pdf_path, doc_uri = calls[0]
    assert graph is rep.graph and pdf_path == path and doc_uri == _DOC
