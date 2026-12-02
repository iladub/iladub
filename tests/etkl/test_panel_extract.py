"""The reader panel's facts and the glyph join (spec 2026-11-30-reader-panel §§ 11, 13.1, 15.2)."""
import sys

import pdfplumber
import pytest
from rdflib import Graph, Literal

from iladub.etkl import panel
from iladub.etkl.compile import compile_tables
from iladub.etkl.celltype import TAB
from tests.etkl.fixtures import simple_table_pdf

MINE = [("a", 10.0, 700.0, 15.0, 710.0), ("a", 15.0, 700.0, 20.0, 710.0),
        ("b", 20.0, 700.0, 25.0, 710.0)]


# --- the bijection -------------------------------------------------------------------------

def test_exact_glyphs_join():
    reader = [MINE[2], MINE[0], MINE[1]]
    assert panel.bijection(reader, MINE) == {0: 2, 1: 0, 2: 1}


@pytest.mark.parametrize("axis", [1, 2, 3, 4])
def test_an_ulp_shift_still_joins(axis):
    moved = list(MINE[1])
    moved[axis] += 1e-12
    assert moved[axis] != MINE[1][axis]
    assert panel.bijection([MINE[0], tuple(moved), MINE[2]], MINE) == {0: 0, 1: 1, 2: 2}


def test_the_distance_is_the_largest_coordinate_difference():
    # Reader 0 is 2 from mine 1 on ALL four coordinates and 3 from mine 0 on one. The largest
    # difference prefers mine 1; a sum (8 against 3) prefers mine 0, and the matching breaks.
    reader = [("a", 0.0, 0.0, 0.0, 0.0), ("a", 3.0, 0.0, 0.0, -0.5)]
    mine = [("a", 3.0, 0.0, 0.0, 0.0), ("a", 2.0, 2.0, 2.0, 2.0)]
    assert panel.bijection(reader, mine) == {0: 1, 1: 0}


def test_a_nearest_that_is_not_mutual_refuses():
    # Reader 0 and reader 1 are both nearest to mine 0.
    reader = [("a", 0.0, 0.0, 0.0, 0.0), ("a", 1.0, 0.0, 0.0, 0.0)]
    mine = [("a", 1.0, 0.0, 0.0, 0.0), ("a", 9.0, 0.0, 0.0, 0.0)]
    assert panel.bijection(reader, mine) is None


def test_a_perturbed_character_refuses():
    reader = [("z", *MINE[0][1:]), *MINE[1:]]
    assert panel.bijection(reader, MINE) is None


@pytest.mark.parametrize("reader, mine", [
    (MINE + [MINE[1]], MINE),
    (MINE, MINE + [MINE[1]]),
    (MINE + [MINE[1]], MINE + [MINE[1]]),
], ids=["reader", "mine", "both"])
def test_an_overprinted_glyph_refuses(reader, mine):
    assert panel.bijection(reader, mine) is None


@pytest.mark.parametrize("r_order", [1, -1])
@pytest.mark.parametrize("m_order", [1, -1])
def test_a_tied_nearest_glyph_refuses_in_every_order(r_order, m_order):
    # Reader at 2 is equidistant from mine at 1 and at 3. Broken by list order, the ties complete
    # the matching in one of these four orders.
    reader = [("a", x, 0.0, x, 1.0) for x in (0.0, 2.0)][::r_order]
    mine = [("a", x, 0.0, x, 1.0) for x in (1.0, 3.0)][::m_order]
    assert panel.bijection(reader, mine) is None


# --- iladub's cells ------------------------------------------------------------------------

@pytest.fixture(scope="module")
def compiled(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("panel") / "simple.pdf")
    simple_table_pdf(path)
    graph = compile_tables(path, validate_shapes=False).graph
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[0]
        return path, graph, list(page.chars), panel.page_glyphs(page)


def _copy(graph):
    g = Graph()
    for t in graph:
        g.add(t)
    return g


def _cells(graph):
    return sorted(set(graph.objects(None, TAB.hasCell)) | set(graph.objects(None, TAB.hasDataCell)))


def test_admitted_cells_reproduce_their_text(compiled):
    _, graph, chars, glyphs = compiled
    admitted, refused = panel.admitted_cells(graph, 0, chars)
    assert len(admitted) > 0 and refused == 0
    assert set(admitted) == {c for c in _cells(graph) if (c, TAB.hasBBox, None) in graph}
    for cell, ids in admitted.items():
        # The index space is page_glyphs' list, not page.chars (which holds whitespace too).
        assert "".join(glyphs[i][0] for i in sorted(ids)) == "".join(
            str(graph.value(cell, TAB.cellText)).split())
    claimed = [i for ids in admitted.values() for i in ids]
    assert len(claimed) == len(set(claimed))


def test_whitespace_characters_do_not_move_the_index_space(compiled):
    path, graph, chars, glyphs = compiled
    assert any(not c["text"].strip() for c in chars), "the title's spaces are the control"
    inked = [c for c in chars if c["text"].strip()]
    assert len(inked) == len(glyphs)
    assert panel.admitted_cells(graph, 0, chars) == panel.admitted_cells(graph, 0, inked)


def test_a_cell_is_only_read_on_its_own_zero_based_page(compiled):
    _, graph, chars, _ = compiled
    assert panel.admitted_cells(graph, 1, chars) == ({}, 0)


def test_a_cell_whose_text_omits_a_glyph_is_refused(compiled):
    _, graph, chars, _ = compiled
    whole, _ = panel.admitted_cells(graph, 0, chars)
    g, cell = _copy(graph), sorted(whole)[0]
    g.set((cell, TAB.cellText, Literal(str(g.value(cell, TAB.cellText))[1:])))
    admitted, refused = panel.admitted_cells(g, 0, chars)
    assert refused == 1
    assert admitted == {c: ids for c, ids in whole.items() if c != cell}


def test_a_data_cell_is_an_asserted_cell(compiled):
    _, graph, chars, _ = compiled
    whole, _ = panel.admitted_cells(graph, 0, chars)
    g, cell = _copy(graph), sorted(whole)[0]
    for table in list(g.subjects(TAB.hasCell, cell)):
        g.remove((table, TAB.hasCell, cell))
        g.add((table, TAB.hasDataCell, cell))
    assert panel.admitted_cells(g, 0, chars) == (whole, 0)


def test_unshown_text_stands_in_for_an_emptied_text(compiled):
    _, graph, chars, _ = compiled
    whole, _ = panel.admitted_cells(graph, 0, chars)
    g, cell = _copy(graph), sorted(whole)[0]
    text = g.value(cell, TAB.cellText)
    g.set((cell, TAB.cellText, Literal("")))
    admitted, refused = panel.admitted_cells(g, 0, chars)
    assert refused == 1 and cell not in admitted, "empty and no unshownText: no glyphs"
    g.set((cell, TAB.unshownText, text))
    assert panel.admitted_cells(g, 0, chars) == (whole, 0)


def test_an_empty_cell_claims_no_glyph(compiled):
    _, graph, chars, _ = compiled
    whole, _ = panel.admitted_cells(graph, 0, chars)
    g = _copy(graph)
    first, second = sorted(whole)[:2]
    g.set((second, TAB.hasBBox, g.value(first, TAB.hasBBox)))
    g.set((second, TAB.cellText, Literal("")))
    admitted, refused = panel.admitted_cells(g, 0, chars)
    assert refused == 1
    assert set(admitted) == set(whole) - {second}


@pytest.mark.parametrize("same_text", [False, True])
def test_two_cells_on_one_glyph_are_both_refused(compiled, same_text):
    _, graph, chars, _ = compiled
    whole, _ = panel.admitted_cells(graph, 0, chars)
    g = _copy(graph)
    first, second = sorted(whole)[:2]
    g.set((second, TAB.hasBBox, g.value(first, TAB.hasBBox)))
    if same_text:
        g.set((second, TAB.cellText, g.value(first, TAB.cellText)))
    admitted, refused = panel.admitted_cells(g, 0, chars)
    assert refused == 2
    assert set(admitted) == set(whole) - {first, second}


# --- the reader ----------------------------------------------------------------------------

def test_importing_the_panel_does_not_import_camelot():
    import subprocess
    code = "import sys, iladub.etkl.panel as p; assert 'camelot' not in sys.modules; p.available(); " \
           "assert 'camelot' not in sys.modules"
    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True)


def test_an_absent_extra_is_a_reader_failure(compiled, monkeypatch):
    monkeypatch.setitem(sys.modules, "camelot", None)
    assert panel.available() is False
    assert panel.read_page(compiled[0], 0) == panel.ReaderPage(0, (), "reader-failed")


def test_an_unreadable_file_or_page_is_a_reader_failure(compiled, tmp_path):
    bad = tmp_path / "bad.pdf"
    bad.write_bytes(b"not a pdf")
    assert panel.read_page(str(bad), 0).no_panel == "reader-failed"
    assert panel.read_page(str(tmp_path / "absent.pdf"), 0).no_panel == "reader-failed"
    assert panel.read_page(compiled[0], 7).no_panel == "reader-failed"


def test_a_page_without_text_has_no_text_layer(tmp_path):
    from reportlab.pdfgen import canvas
    path = str(tmp_path / "drawn.pdf")
    c = canvas.Canvas(path)
    c.rect(50, 50, 100, 100)
    c.save()
    assert panel.read_page(path, 0) == panel.ReaderPage(0, (), "no-text-layer")


def test_camelot_stream_reads_the_fixture(compiled):
    pytest.importorskip("camelot")
    path, graph, chars, glyphs = compiled
    assert panel.available() is True
    read = panel.read_page(path, 0)
    assert read.page == 0 and read.no_panel is None and len(read.tables) >= 1
    for table in read.tables:
        covered = [i for ids in table.cells.values() for i in ids]
        assert covered and set(covered) <= set(range(len(glyphs)))
        assert len(covered) == len(set(covered))
    # Both sides index page_glyphs' list: the reader holds the fixture's "Hemoglobin" cell exactly
    # as iladub does.
    admitted, _ = panel.admitted_cells(graph, 0, chars)
    reader_cells = {ids for t in read.tables for ids in t.cells.values()}
    hemoglobin = next(ids for c, ids in admitted.items()
                      if str(graph.value(c, TAB.cellText)) == "Hemoglobin")
    assert hemoglobin in reader_cells


class _Fake:
    """Stands for camelot's return: one page-wide set of textlines, placed by a planted index."""

    def __init__(self, monkeypatch, textlines, place):
        camelot = pytest.importorskip("camelot")
        utils = pytest.importorskip("camelot.utils")
        table = type("T", (), {"textlines": textlines})()
        monkeypatch.setattr(camelot, "read_pdf", lambda *a, **k: [table] if textlines else [])
        monkeypatch.setattr(utils, "get_table_index",
                            lambda t, line, direction: ([(*place(line), "")], 0.0))


def _textlines(path):
    camelot = pytest.importorskip("camelot")
    return list(camelot.read_pdf(path, pages="1", flavor="stream")[0].textlines)


def test_no_reader_table_is_recorded(compiled, monkeypatch):
    _Fake(monkeypatch, [], None)
    assert panel.read_page(compiled[0], 0) == panel.ReaderPage(0, (), "no-reader-table")


def test_an_incomplete_reader_gives_no_panel(compiled, monkeypatch):
    lines = _textlines(compiled[0])
    _Fake(monkeypatch, lines[1:], lambda line: (0, 0))
    assert panel.read_page(compiled[0], 0) == panel.ReaderPage(0, (), "incomplete-bijection")


@pytest.mark.parametrize("outside", [(-1, -1), (0, -1)], ids=["outside", "beside-every-column"])
def test_a_line_outside_the_table_is_in_no_cell(compiled, monkeypatch, outside):
    lines = _textlines(compiled[0])
    out = lines[0]
    _Fake(monkeypatch, lines, lambda line: outside if line is out else (0, 0))
    (table,) = panel.read_page(compiled[0], 0).tables
    assert set(table.cells) == {(0, 0)}
    inside = len("".join("".join(x.get_text() for x in lines if x is not out).split()))
    assert inside > 0
    assert len(table.cells[0, 0]) == inside < len(compiled[3])


def test_a_glyph_in_two_reader_cells_gives_no_panel(compiled, monkeypatch):
    lines = _textlines(compiled[0])
    # The same line twice, in two cells: its glyphs deduplicate to one, so the bijection completes.
    seen = []

    def place(line):
        seen.append(line)
        return (0, 0) if line is lines[0] and seen.count(line) == 1 else (1, 0)

    _Fake(monkeypatch, lines + [lines[0]], place)
    assert panel.read_page(compiled[0], 0) == panel.ReaderPage(0, (), "overlapping-reader-cells")


def test_the_reasons_are_the_closed_list():
    assert panel.NO_PANEL_REASONS == ("no-text-layer", "reader-failed", "no-reader-table",
                                      "incomplete-bijection", "overlapping-reader-cells")
