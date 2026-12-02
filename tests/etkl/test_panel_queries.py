"""The reader panel's derivation: contested blocks, in SPARQL (spec 2026-11-30-reader-panel §§ 5, 6,
15.2). The reader here is a mirror of iladub's own blocks, so every flag comes from a plant."""
import itertools
import logging
import sys
import time

import pdfplumber
import pytest
from rdflib import PROV, RDF, BNode, Graph, Literal, URIRef, XSD

from iladub.etkl import panel
from iladub.etkl.celltype import TAB
from iladub.etkl.compile import compile_tables
from iladub.etkl.panel import NO_PANEL_REASONS, ReaderPage, ReaderTable
from tests.etkl.fixtures import simple_table_pdf

DOC = URIRef("https://example.org/etkl/doc")
BASE = f"{DOC}/panel/"
AGENT = URIRef(BASE + "reader")
RECORD = URIRef(BASE + "p0")
T0 = URIRef(BASE + "p0/t0")


@pytest.fixture(scope="module")
def simple(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("panelq") / "simple.pdf")
    simple_table_pdf(path)
    graph = compile_tables(path, validate_shapes=False).graph
    with pdfplumber.open(path) as pdf:
        cells, refused = panel.admitted_cells(graph, 0, pdf.pages[0].chars)
    assert refused == 0 and len(cells) == 12
    return path, graph, cells


def _copy(graph):
    g = Graph()
    g += graph
    return g


def mirror(graph, page, cells) -> ReaderPage:
    """iladub's own blocks as a reader: rows and columns by sorted IRI, labels on row 0."""
    cols = sorted(set(graph.objects(None, TAB.atColumn)))
    rows = sorted(set(graph.objects(None, TAB.atRow)))
    out = {}
    for cell, ids in cells.items():
        if (cell, TAB.atRow, None) in graph:
            at = (1 + rows.index(graph.value(cell, TAB.atRow)),
                  cols.index(graph.value(cell, TAB.atColumn)))
        else:
            (node,) = graph.subjects(TAB.hasLabel, cell)
            (col,) = graph.objects(node, TAB.coversColumn)
            at = (0, cols.index(col))
        assert at not in out
        out[at] = ids
    return ReaderPage(page, (ReaderTable(0, out),), None)


def _planted(read, edit):
    """The mirror with one table's cells edited in a copy."""
    cells = dict(read.tables[0].cells)
    edit(cells)
    return ReaderPage(read.page, (ReaderTable(0, cells),), None)


def _swap(*rows):
    def edit(cells):
        for r in rows:
            cells[r, 0], cells[r, 1] = cells[r, 1], cells[r, 0]
    return edit


def _derive(graph, cells, read, refused=0):
    ev = panel.evidence(graph, [(read, cells, refused)], DOC)
    return panel.derive(graph, ev)


def _flags(out, kind=TAB.ReadingDisagreement, axis=None):
    return {f for f in out.subjects(RDF.type, kind)
            if axis is None or (f, TAB.disagreementAxis, Literal(axis)) in out}


def _blocks(out, flags=None):
    return {str(b).split("#")[1] for f in (_flags(out) if flags is None else flags)
            for b in out.objects(f, TAB.contestsBlock)}


def _counts(out, record=RECORD):
    return tuple(int(out.value(record, p)) if out.value(record, p) is not None else None
                 for p in (TAB.refusedCells, TAB.splitCells, TAB.mergedCells))


def _parts(out, flag):
    return {(out.value(p, TAB.partReaderBlock), out.value(p, TAB.partBlock),
             frozenset(str(c).split("#")[1] for c in out.objects(p, TAB.partCell)))
            for p in out.objects(flag, TAB.hasReadingPart)}


def cell(name):
    return URIRef(f"{DOC}#table1-{name}")


# --- the oracles ---------------------------------------------------------------------------

def test_mirror_is_silent(simple):
    _, graph, cells = simple
    out = _derive(graph, cells, mirror(graph, 0, cells))
    assert _flags(out) == set()
    assert set(out.subjects(RDF.type, TAB.PanelRecord)) == {RECORD}
    assert out.value(RECORD, TAB.onPage) == Literal(0)
    assert _counts(out) == (0, 0, 0)
    assert out.value(RECORD, TAB.noPanelReason) is None
    assert out.value(AGENT, RDF.type) == PROV.SoftwareAgent
    assert out.value(AGENT, TAB.readerName) == Literal("camelot-stream")


def test_the_refused_count_is_the_pages(simple):
    _, graph, cells = simple
    assert _counts(_derive(graph, cells, mirror(graph, 0, cells), refused=3)) == (3, 0, 0)


def test_F1_partial_swap(simple):
    _, graph, cells = simple
    read = mirror(graph, 0, cells)
    out = _derive(graph, cells, _planted(read, _swap(1)))
    splits, joins = _flags(out, TAB.SplitDisagreement), _flags(out, TAB.JoinDisagreement)
    assert len(splits) == len(joins) == 2 and not splits & joins
    assert _flags(out) == splits | joins == _flags(out, axis="column")
    assert _flags(out, axis="row") == set()
    assert _blocks(out) == {"table1-c0", "table1-c1"}
    assert all(len(set(out.objects(f, TAB.contestsBlock))) == 1 for f in splits)
    assert all(len(set(out.objects(f, TAB.contestsBlock))) == 2 for f in joins)
    c0, c1 = URIRef(f"{T0}/c0"), URIRef(f"{T0}/c1")
    split0 = next(f for f in splits if _blocks(out, {f}) == {"table1-c0"})
    assert _parts(out, split0) == {
        (c0, cell("c0"), frozenset({"table1-lc0", "table1-e2_0", "table1-e3_0"})),
        (c1, cell("c0"), frozenset({"table1-e1_0"}))}
    join0 = next(f for f in joins if (None, TAB.partReaderBlock, c0) in out
                 and {p[0] for p in _parts(out, f)} == {c0})
    assert _parts(out, join0) == {
        (c0, cell("c0"), frozenset({"table1-lc0", "table1-e2_0", "table1-e3_0"})),
        (c0, cell("c1"), frozenset({"table1-e1_1"}))}
    for f in _flags(out):
        assert out.value(f, PROV.wasAttributedTo) == AGENT
        assert out.value(f, PROV.wasDerivedFrom) == RECORD
        assert out.value(f, TAB.inReaderTable) == T0
        assert out.value(f, TAB.contestedIn) == URIRef(f"{DOC}#table1")
    assert _flags(_derive(graph, cells, read)) == set(), "restored"


def test_F1_full_swap_is_silent(simple):
    _, graph, cells = simple
    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), _swap(0, 1, 2, 3)))
    assert _flags(out) == set() and _counts(out) == (0, 0, 0)


def test_a_header_vote_counts(simple):
    # Every body row swapped, header not: the header alone contests.
    _, graph, cells = simple
    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), _swap(1, 2, 3)))
    assert len(_flags(out)) == 4 and _blocks(out) == {"table1-c0", "table1-c1"}


def test_F2_row_shift(simple):
    _, graph, cells = simple

    def shift(at):
        at[4, 2] = at.pop((3, 2))     # x10^9/L, one row past the end
        at[3, 2] = at.pop((2, 2))     # %, into its place

    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), shift))
    assert _flags(out) == _flags(out, axis="row")
    assert _blocks(out) == {"table1-r2", "table1-r3"}
    assert len(_flags(out, TAB.SplitDisagreement)) == 2
    (join,) = _flags(out, TAB.JoinDisagreement)
    assert _blocks(out, {join}) == {"table1-r2", "table1-r3"}


def test_F2_shift_onto_an_occupied_cell_is_silent(simple):
    _, graph, cells = simple

    def shift(at):
        at[3, 2] = at[3, 2] | at.pop((2, 2))

    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), shift))
    assert _flags(out) == set()
    assert _counts(out) == (0, 0, 2)


def test_F3_dropped_cell_is_silent(simple):
    _, graph, cells = simple
    read = mirror(graph, 0, cells)
    assert read.tables[0].cells[0, 1] == cells[cell("lc1")], "shared beforehand"
    out = _derive(graph, cells, _planted(read, lambda at: at.pop((0, 1))))
    assert _flags(out) == set() and _counts(out) == (0, 0, 0)


def test_F3_split_then_drop_is_silent(simple):
    _, graph, cells = simple

    def plant(at):
        ids = at.pop((1, 0))
        at[1, 3] = frozenset(sorted(ids)[:4])

    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), plant))
    assert _flags(out) == set() and _counts(out) == (0, 0, 0)


def test_a_split_cell_is_counted_and_votes_nowhere(simple):
    _, graph, cells = simple

    def plant(at):
        ids = sorted(at.pop((1, 0)))
        at[1, 0], at[1, 3] = frozenset(ids[:4]), frozenset(ids[4:])

    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), plant))
    assert _flags(out) == set() and _counts(out) == (0, 1, 0)


def test_a_reader_cell_holding_ink_of_no_cell_is_not_shared(simple):
    # A swap that contests without the extra glyph, and does not with it.
    _, graph, cells = simple
    read = mirror(graph, 0, cells)
    outside = max(i for ids in cells.values() for i in ids) + 1

    def plant(at):
        _swap(1)(at)
        at[1, 0], at[1, 1] = at[1, 0] | {outside}, at[1, 1] | {outside + 1}

    assert len(_flags(_derive(graph, cells, _planted(read, _swap(1))))) == 4
    out = _derive(graph, cells, _planted(read, plant))
    assert _flags(out) == set() and _counts(out) == (0, 0, 0)


def test_overlapping_reader_tables_are_judged_apart(simple):
    _, graph, cells = simple
    read = mirror(graph, 0, cells)
    second = _planted(read, _swap(1)).tables[0].cells
    read = ReaderPage(0, (read.tables[0], ReaderTable(1, second)), None)
    out = _derive(graph, cells, read)
    assert len(_flags(out)) == 4
    assert {out.value(f, TAB.inReaderTable) for f in _flags(out)} == {URIRef(BASE + "p0/t1")}
    assert _counts(out) == (0, 0, 0)


@pytest.mark.parametrize("reason", NO_PANEL_REASONS)
def test_no_panel_derives_nothing(simple, reason):
    _, graph, cells = simple
    # The tables are a planted disagreement: a reason must silence them.
    tables = _planted(mirror(graph, 0, cells), _swap(1)).tables
    out = _derive(graph, cells, ReaderPage(0, tables, reason), refused=2)
    assert set(out.subjects(RDF.type, TAB.PanelRecord)) == {RECORD}
    assert out.value(RECORD, TAB.noPanelReason) == Literal(reason)
    assert _counts(out) == (None, None, None)
    assert _flags(out) == set()
    assert out.value(AGENT, TAB.readerName) == Literal("camelot-stream")


# --- which cells vote, and where -----------------------------------------------------------

def test_a_spanning_label_votes_in_no_block(simple):
    _, graph, cells = simple
    read = _planted(mirror(graph, 0, cells), lambda at: at.update(
        {(0, 0): at[0, 1], (0, 1): at[0, 0]}))          # the two labels alone are swapped
    assert len(_flags(_derive(graph, cells, read))) == 4
    g = _copy(graph)
    for node in (cell("h0"), cell("h1")):
        for col in (cell("c0"), cell("c1")):
            g.add((node, TAB.coversColumn, col))
    assert _flags(_derive(g, cells, read)) == set()


def test_an_entry_cell_that_labels_a_row_group_votes_in_its_own_row(simple):
    # rowgroups.py: a group's tab:hasLabel is the source EntryCell. Its row is tab:atRow.
    _, graph, cells = simple
    g = _copy(graph)
    grp = cell("grp")
    g.add((URIRef(f"{DOC}#table1"), TAB.hasHeaderNode, grp))
    g.add((grp, TAB.hasLabel, cell("e3_0")))
    g.add((grp, TAB.coversRow, cell("r1")))
    assert _flags(_derive(g, cells, mirror(graph, 0, cells))) == set()


def test_a_row_label_votes_in_the_row_it_covers(simple):
    # The stub column as LabelCells: no tab:atRow, a HeaderNode covering one row.
    _, graph, cells = simple
    g = _copy(graph)
    for r in (1, 2, 3):
        e, node = cell(f"e{r}_0"), cell(f"rh{r}")
        for p in (TAB.atRow, TAB.atColumn):
            g.remove((e, p, None))
        g.set((e, RDF.type, TAB.LabelCell))
        g.add((URIRef(f"{DOC}#table1"), TAB.hasHeaderNode, node))
        g.add((node, TAB.hasLabel, e))
        g.add((node, TAB.coversRow, cell(f"r{r}")))
    read = mirror(graph, 0, cells)
    assert _flags(_derive(g, cells, read)) == set()
    swap = _planted(read, lambda at: at.update({(1, 0): at[2, 0], (2, 0): at[1, 0]}))
    out = _derive(g, cells, swap)
    assert _flags(out) == _flags(out, axis="row") and len(_flags(out)) == 4
    assert _blocks(out) == {"table1-r1", "table1-r2"}


def test_two_iladub_tables_are_judged_apart(simple):
    # One reader column over blocks of two iladub tables joins nothing.
    _, graph, cells = simple
    g, table, other = _copy(graph), URIRef(f"{DOC}#table1"), URIRef(f"{DOC}#other")
    for r in (1, 2, 3):
        g.remove((table, TAB.hasCell, cell(f"e{r}_0")))
        g.add((other, TAB.hasCell, cell(f"e{r}_0")))
    read = _planted(mirror(graph, 0, cells), _swap(1))
    out = _derive(g, cells, read)
    splits = _flags(out, TAB.SplitDisagreement, "column")
    joins = _flags(out, TAB.JoinDisagreement, "column")
    assert {(out.value(f, TAB.contestedIn), *_blocks(out, {f})) for f in splits} == {
        (other, "table1-c0"), (table, "table1-c1")}
    # Reader column 1 holds e1_0 (other) and c1's cells (table1): not a join. Reader column 0 joins
    # within table1 only, by the label of c0.
    (join,) = joins
    assert out.value(join, TAB.contestedIn) == table
    assert _parts(out, join) == {
        (URIRef(f"{T0}/c0"), cell("c0"), frozenset({"table1-lc0"})),
        (URIRef(f"{T0}/c0"), cell("c1"), frozenset({"table1-e1_1"}))}


def test_a_block_in_two_tables_mints_one_flag_per_table(simple):
    _, graph, cells = simple
    g, table, other = _copy(graph), URIRef(f"{DOC}#table1"), URIRef(f"{DOC}#other")
    for c in list(g.objects(table, TAB.hasCell)):
        if (c, TAB.atRow, None) in g:
            g.add((other, TAB.hasCell, c))
    out = _derive(g, cells, _planted(mirror(graph, 0, cells), _swap(1)))
    assert all(len(set(out.objects(f, TAB.contestedIn))) == 1 for f in _flags(out))
    for kind in (TAB.SplitDisagreement, TAB.JoinDisagreement):
        assert sorted(out.value(f, TAB.contestedIn) for f in _flags(out, kind)) == [
            other, other, table, table]
    # The label votes in table1 alone: its c0 split holds it, the other table's does not.
    assert {frozenset(x for p in _parts(out, f) for x in p[2])
            for f in _flags(out, TAB.SplitDisagreement) if _blocks(out, {f}) == {"table1-c0"}} == {
        frozenset({"table1-lc0", "table1-e1_0", "table1-e2_0", "table1-e3_0"}),
        frozenset({"table1-e1_0", "table1-e2_0", "table1-e3_0"})}


def test_a_data_grids_cells_vote(simple):
    _, graph, cells = simple
    g, table = _copy(graph), URIRef(f"{DOC}#table1")
    for c in list(g.objects(table, TAB.hasCell)):
        if (c, TAB.atRow, None) in g:
            g.remove((table, TAB.hasCell, c))
            g.add((table, TAB.hasDataCell, c))
    out = _derive(g, cells, _planted(mirror(graph, 0, cells), _swap(1)))
    assert len(_flags(out)) == 4


# --- the graph it makes --------------------------------------------------------------------

def test_every_panel_subject_is_under_the_panel_prefix_and_no_blank_node(simple):
    _, graph, cells = simple
    out = _derive(graph, cells, _planted(mirror(graph, 0, cells), _swap(1)))
    assert _flags(out)
    assert all(isinstance(s, URIRef) and str(s).startswith(BASE) for s in out.subjects())
    assert not any(isinstance(n, BNode) for t in out for n in t)
    assert not any("urn:iladub:panel" in str(n) for t in out for n in t), "evidence is transient"
    assert not any(str(n).rsplit("#")[-1] in ("CandidateConcept", "GroundedNode")
                   for t in out for n in t)


def test_equal_counts_are_equal_glyph_sets():
    # Meeting counts decide sharing (the query compares integers): every pair over four glyphs.
    g, subsets = Graph(), [frozenset(s) for n in range(1, 5)
                           for s in itertools.combinations(range(4), n)]
    for mine, theirs in itertools.product(subsets, subsets):
        read = ReaderPage(0, (ReaderTable(0, {(0, 0): theirs}),), None)
        ev = panel.evidence(g, [(read, {cell("e1_0"): mine}, 0)], DOC)
        met = list(ev.subjects(RDF.type, panel.EV.Meeting))
        assert len(met) == bool(mine & theirs)
        for m in met:
            counts = {int(ev.value(m, p)) for p in (
                panel.EV.common, panel.EV.readerSize, panel.EV.assertedSize)}
            assert (len(counts) == 1) == (mine == theirs)


def test_a_cell_in_the_text_not_in_the_reader_mints_no_meeting(simple):
    _, graph, cells = simple
    read = ReaderPage(0, (ReaderTable(0, {}),), None)
    out = _derive(graph, cells, read)
    assert _flags(out) == set() and _counts(out) == (0, 0, 0)


# --- run_panel -----------------------------------------------------------------------------

def test_run_panel_reads_the_fixture(simple):
    pytest.importorskip("camelot")
    path, graph, _ = simple
    before = len(graph)
    out = panel.run_panel(graph, path, DOC)
    assert len(graph) == before
    assert _counts(out) == (0, 0, 0) and _flags(out) == set()
    assert out.value(AGENT, TAB.readerVersion) == Literal("2.2.0")


def test_run_panel_without_the_extra_is_empty(simple, monkeypatch):
    path, graph, _ = simple
    monkeypatch.setattr(panel, "available", lambda: False)
    monkeypatch.setattr(panel, "read_page", lambda *a: pytest.fail("read"))
    assert len(panel.run_panel(graph, path, DOC)) == 0


def _no_panel(out, reason):
    assert set(out.subjects(RDF.type, TAB.PanelRecord)) == {RECORD}
    assert out.value(RECORD, TAB.noPanelReason) == Literal(reason)
    assert _counts(out) == (None, None, None) and _flags(out) == set()


def test_reader_raising_is_no_panel(simple, monkeypatch, caplog):
    camelot = pytest.importorskip("camelot")
    path, graph, _ = simple

    def boom(*a, **k):
        raise RuntimeError("planted reader fault")

    monkeypatch.setattr(camelot, "read_pdf", boom)
    with caplog.at_level(logging.WARNING, logger="iladub.etkl.panel"):
        _no_panel(panel.run_panel(graph, path, DOC), "reader-failed")
    (record,) = [r for r in caplog.records if r.name == "iladub.etkl.panel"]
    assert "planted reader fault" in str(record.exc_info[1])


def test_reader_failing_to_import_is_no_panel(simple, monkeypatch):
    path, graph, _ = simple
    monkeypatch.setattr(panel, "available", lambda: True)    # the spec is found
    monkeypatch.setitem(sys.modules, "camelot", None)        # the import raises ImportError
    _no_panel(panel.run_panel(graph, path, DOC), "reader-failed")


def test_no_text_layer_is_no_panel(simple, tmp_path, monkeypatch):
    from reportlab.pdfgen import canvas
    _, graph, _ = simple
    monkeypatch.setattr(panel, "available", lambda: True)
    path = str(tmp_path / "drawn.pdf")
    c = canvas.Canvas(path)
    c.rect(50, 50, 100, 100)
    c.save()
    _no_panel(panel.run_panel(graph, path, DOC), "no-text-layer")


def test_no_asserted_table_never_starts_the_reader(simple, monkeypatch):
    monkeypatch.setattr(panel, "available", lambda: True)
    monkeypatch.setattr(panel, "read_page", lambda *a: pytest.fail("the reader was started"))
    assert len(panel.run_panel(Graph(), simple[0], DOC)) == 0


def test_only_pages_holding_an_asserted_cell_are_read(simple, monkeypatch):
    path, graph, _ = simple
    read = []
    monkeypatch.setattr(panel, "available", lambda: True)
    monkeypatch.setattr(panel, "read_page", lambda p, n: read.append(n) or ReaderPage(
        n, (), "no-reader-table"))
    g = _copy(graph)
    g.set((cell("e1_0"), TAB.onPage, Literal(4)))
    out = panel.run_panel(g, path, DOC)
    assert read == [0, 4]
    assert len(set(out.subjects(RDF.type, TAB.PanelRecord))) == 2


# --- cost ----------------------------------------------------------------------------------

def _synthetic(n, width=10):
    """n shared cells in one table; the reader swaps two columns on two rows."""
    g, table, cells, at = Graph(), URIRef(f"{DOC}#big"), {}, {}
    for i in range(n):
        r, c = divmod(i, width)
        e = URIRef(f"{table}-e{r}_{c}")
        g.add((table, TAB.hasCell, e))
        g.add((e, RDF.type, TAB.EntryCell))
        g.add((e, TAB.onPage, Literal(0, datatype=XSD.integer)))
        g.add((e, TAB.atRow, URIRef(f"{table}-r{r}")))
        g.add((e, TAB.atColumn, URIRef(f"{table}-c{c}")))
        cells[e] = at[r, c] = frozenset({i})
    _swap(1, 2)(at)
    return g, panel.evidence(g, [(ReaderPage(0, (ReaderTable(0, at),), None), cells, 0)], DOC)


@pytest.mark.serial
def test_cost_is_not_quadratic():
    def cost(n):
        g, ev = _synthetic(n)
        best = None
        for _ in range(3):
            t = time.perf_counter()
            out = panel.derive(g, ev)
            took = time.perf_counter() - t
            best = took if best is None else min(best, took)
        assert len(_flags(out)) == 4
        return best

    small, large = cost(1000), cost(4000)
    assert large / small < 8, (small, large)
