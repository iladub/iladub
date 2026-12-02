"""The reader panel over the eleven baseline documents: F4 and F6 (spec
`docs/superpowers/specs/2026-11-30-reader-panel-design.md` § 6, § 14, § 15.2 items 3, 8, 12).

Corpus-marked: each document is compiled twice, with the panel and without, in one module fixture
(about an hour, serially). It needs the `panel` extra, and it reads the documents named by
`scripts/corpus_baseline.py`, so it skips where either is absent.

A different flag set is a measurement to explain, never a pin to loosen (F4)."""
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import pytest
from rdflib import RDF, BNode, Graph

from iladub.etkl import panel
from iladub.etkl.celltype import TAB
from iladub.etkl.compile import _DOC
from iladub.etkl.document import compile_document

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import corpus_baseline  # noqa: E402

DOCUMENTS = {Path(rel).stem: rel for rel in corpus_baseline.DOCUMENTS}
PANEL = f"{_DOC}/panel/"

ARXIV, CBH, FED, ONS, APPLE, BFS = (
    "arxiv-1706.03762v7", "cbh-stem-2026-08-03", "fed-h41-2025-01-02",
    "ons-index-of-services-2026-02", "apple-fy2026q3-statements", "bfs-population-bilan-2023")

# § 15.2 item 3, with the full IRIs. A split is named by its contested block, a join by the asserted
# table, the blocks joined and the reader column that joins them.
FLAGS = {
    (CBH, "split", f"{_DOC}/p0#table10-c1"),
    (CBH, "split", f"{_DOC}/p0#table10-c6"),
    (FED, "split", f"{_DOC}/p8/adopt#p8-datagrid-c0"),
    (ONS, "split", f"{_DOC}/p7/adopt#p7-datagrid-c0"),
    (ONS, "split", f"{_DOC}/p8/adopt#p8-datagrid-c0"),
    (ARXIV, "split", f"{_DOC}/p10#ttable13-r1"),
    (ARXIV, "join", f"{_DOC}/p10#ttable13", f"{_DOC}/p10#ttable13-c1", f"{_DOC}/p10#ttable13-c2",
     f"{PANEL}p10/t0/c0"),
}

pytestmark = pytest.mark.corpus


@dataclass(frozen=True)
class Compiled:
    with_panel: Graph
    without: Graph


def _compile(rel: str) -> Compiled:
    path = str(REPO / rel)
    graph = compile_document(path).graph
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(panel, "available", lambda: False)
        return Compiled(graph, compile_document(path).graph)


@pytest.fixture(scope="module")
def corpus():
    """Every document, compiled once per panel state."""
    pytest.importorskip("camelot")
    missing = [rel for rel in DOCUMENTS.values() if not (REPO / rel).is_file()]
    if missing:
        pytest.skip(f"corpus not populated: {missing}")
    return {name: _compile(rel) for name, rel in DOCUMENTS.items()}


def _split(graph):
    """(the panel's triples, the rest): by subject (§ 15.2 item 8)."""
    mine, rest = Graph(), Graph()
    for s, p, o in graph:
        (mine if str(s).startswith(PANEL) else rest).add((s, p, o))
    return mine, rest


def _form(graph):
    """The graph up to blank-node names: its ground triples, and how often each blank node's own
    triples occur. Equal forms are isomorphic graphs because no triple here joins two blank nodes.
    `rdflib.compare.isomorphic`, which needs no such premise, had not finished the saved graphs after
    seven minutes (two such runs side by side)."""
    ground, around = set(), defaultdict(set)
    for s, p, o in graph:
        assert not (isinstance(s, BNode) and isinstance(o, BNode))
        if isinstance(s, BNode):
            around[s].add((None, p, o))
        elif isinstance(o, BNode):
            around[o].add((s, p, None))
        else:
            ground.add((s, p, o))
    return ground, Counter(frozenset(triples) for triples in around.values())


def _name(graph, flag):
    """What § 15.2 item 3 names a flag by: (class, contested block) or (class, asserted table,
    contested blocks, reader block). Every value of each, so a flag with two is not hidden."""
    if (flag, RDF.type, TAB.SplitDisagreement) in graph:
        return ("split", *sorted(map(str, graph.objects(flag, TAB.contestsBlock))))
    assert (flag, RDF.type, TAB.JoinDisagreement) in graph
    readers = {r for part in graph.objects(flag, TAB.hasReadingPart)
               for r in graph.objects(part, TAB.partReaderBlock)}
    return ("join", *sorted(map(str, graph.objects(flag, TAB.contestedIn))),
            *sorted(map(str, graph.objects(flag, TAB.contestsBlock))), *sorted(map(str, readers)))


def _flags(corpus):
    return [(name, c.with_panel, flag) for name, c in corpus.items()
            for flag in c.with_panel.subjects(RDF.type, TAB.ReadingDisagreement)]


def _records(corpus):
    return [(name, c.with_panel, r) for name, c in corpus.items()
            for r in c.with_panel.subjects(RDF.type, TAB.PanelRecord)]


def test_the_seven_blocks(corpus):
    found = [(name, *_name(g, flag)) for name, g, flag in _flags(corpus)]
    assert len(found) == len(set(found)), "two flags name one contest"
    assert set(found) == FLAGS


def test_no_flag_crosses_two_tables(corpus):
    flags = _flags(corpus)
    assert flags
    contested = {}
    for name, g, flag in flags:
        (table,) = g.objects(flag, TAB.contestedIn)
        for block in g.objects(flag, TAB.contestsBlock):
            contested.setdefault((name, block), set()).add(table)
    assert {k: v for k, v in contested.items() if len(v) > 1} == {}


def test_arxiv_p3_is_no_panel(corpus):
    """The reader refuses it, and so nothing in the graph speaks of it: it holds no asserted cell, like
    the three pages after the references that it also refuses. Only a page that holds one has a record."""
    path = str(REPO / DOCUMENTS[ARXIV])
    for page in (3, 12, 13, 14):
        assert panel.read_page(path, page).no_panel == "incomplete-bijection"
    graph = corpus[ARXIV].with_panel
    asked = {int(n) for r in graph.subjects(RDF.type, TAB.PanelRecord)
             for n in graph.objects(r, TAB.onPage)}
    assert asked == {n for _, n in panel._asserted(graph)} == {0, 4, 5, 7, 8, 9, 10, 11}


def test_every_page_asked_was_compared(corpus):
    """No record of the eleven documents carries a no-panel reason."""
    records = _records(corpus)
    assert {name for name, *_ in records} == set(DOCUMENTS)
    assert [(name, str(r), str(why)) for name, g, r in records
            for why in g.objects(r, TAB.noPanelReason)] == []


def test_refused_cells(corpus):
    refused = dict.fromkeys(DOCUMENTS, 0)
    for name, g, r in _records(corpus):
        refused[name] += sum(int(n) for n in g.objects(r, TAB.refusedCells))
    assert refused == {**dict.fromkeys(DOCUMENTS, 0), APPLE: 6, BFS: 2}


def test_cbh_counts_its_asserted_cells_only(corpus):
    """Its five printed totals are in no table's cells, and are out (§ 15.2 item 12)."""
    assert len(panel._asserted(corpus[CBH].with_panel)) == 873


@pytest.mark.parametrize("name", DOCUMENTS)
def test_the_panel_changes_nothing_else(corpus, name):
    mine, rest = _split(corpus[name].with_panel)
    assert len(_split(corpus[name].without)[0]) == 0
    assert len(set(mine.subjects(RDF.type, TAB.PanelRecord))) == len(
        {n for _, n in panel._asserted(rest)}), "one record per page holding an asserted cell"
    assert _form(rest) == _form(corpus[name].without)
