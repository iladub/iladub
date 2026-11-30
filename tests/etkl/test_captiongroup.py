"""Caption groups and O1, sibling schema-isomorphism (implicit-entity resolver, task 3).

Spec: docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md § 12 (the measured
graph facts) and § 5.1 / § 5.4. Both functions under test are AXIOM (SPARQL in
vocab/queries/caption-groups.rq and vocab/queries/leaf-headers.rq); these tests feed them
synthetic graphs shaped like the measured CBH compile, plus one corpus test on the real compile.

The synthetic graphs mirror § 12 exactly: a tab:continuesTable chain (2->1, 3->2, ...), every
member tab:inStack one stack, tab:hasCaption -> a caption typed tab:SectionCaption with
tab:captionRow and tab:captionText, and per table N leaf header nodes, each tab:headerLevel 0
covering exactly one column, labelled through tab:hasLabel -> tab:cellText. No tab:colIndex.
"""
from pathlib import Path

import pytest
from rdflib import RDF, Graph, Literal, Namespace, URIRef
from rdflib.namespace import XSD

from iladub.etkl.captiongroup import (
    CaptionGroup,
    caption_groups,
    leaf_header_rows,
    siblings_isomorphic,
)

TAB = Namespace("https://w3id.org/iladub/tab#")
EX = Namespace("https://example.org/doc/p0/r2#")

LABELS = [f"H{k}" for k in range(20)]


def _table(g: Graph, name: str, labels, *, stack=None, continues=None, captions=()):
    """One synthetic table: leaf headers (level 0, one column each), optional stack/chain links,
    and (row, text) SectionCaptions."""
    t = EX[name]
    g.add((t, RDF.type, TAB.Table))
    if stack is not None:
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
    for row, text in captions:
        cap = EX[f"{name}-bandcap{row}"]
        g.add((t, TAB.hasCaption, cap))
        g.add((cap, RDF.type, TAB.RegionCaption))
        g.add((cap, RDF.type, TAB.SectionCaption))
        g.add((cap, TAB.captionRow, Literal(row, datatype=XSD.integer)))
        g.add((cap, TAB.captionText, Literal(text)))
    return t


PORTS = ["GERALDTON", "KWINANA", "ALBANY", "ESPERANCE"]


def _cbh_shaped(labels_per_table=None, n_cols=20, with_notices=False):
    """Four chained, stacked tables, captionRow 0 = the port names (optionally row 1 notices)."""
    g = Graph()
    stack = EX["htable1-stack"]
    g.add((stack, RDF.type, TAB.StackedGrids))
    names = ["htable1", "htable3", "htable5", "htable7"]
    for i, name in enumerate(names):
        caps = [(0, PORTS[i])] + ([(1, f"NOTICE {i}")] if with_notices else [])
        labels = (labels_per_table[i] if labels_per_table
                  else [f"H{k}" for k in range(n_cols)])
        _table(g, name, labels, stack=stack,
               continues=names[i - 1] if i else None, captions=caps)
    return g


def test_cbh_shaped_group_found_and_isomorphic():
    g = _cbh_shaped()
    groups = caption_groups(g)
    assert len(groups) == 1
    (grp,) = groups
    assert isinstance(grp, CaptionGroup)
    assert grp.position == (str(EX["htable1-stack"]), 0)
    # chain order, not IRI order: htable1 <- htable3 <- htable5 <- htable7
    assert [m[1] for m in grp.members] == PORTS
    assert [m[2] for m in grp.members] == [str(EX[n]) for n in
                                           ("htable1", "htable3", "htable5", "htable7")]
    assert [m[0] for m in grp.members] == [str(EX[f"{n}-bandcap0"]) for n in
                                           ("htable1", "htable3", "htable5", "htable7")]
    assert siblings_isomorphic(g, grp) is True


def _with_plant(labels, base=None):
    """The CBH-shaped group (each of the four sub-tables labelled `base`, default H0..H19) plus a
    fifth chained, stacked member whose sub-table has `labels`."""
    g = _cbh_shaped(labels_per_table=[base] * 4 if base else None)
    _table(g, "htable9", labels, stack=EX["htable1-stack"], continues="htable7",
           captions=[(0, "ACME GRAIN PTY LTD")])
    (grp,) = caption_groups(g)
    assert len(grp.members) == 5          # the plant IS in the group; O1 must refuse it
    return g, grp


def test_non_isomorphic_plant_refused_fewer_columns():
    """F2b: a fifth member whose sub-table has 19 leaf columns."""
    g, grp = _with_plant(LABELS[:19])
    assert siblings_isomorphic(g, grp) is False


def test_non_isomorphic_plant_refused_one_different_label():
    """F2b: a fifth member with 20 leaf columns, one label different."""
    g, grp = _with_plant(LABELS[:19] + ["SOMETHING ELSE"])
    assert siblings_isomorphic(g, grp) is False


def test_non_isomorphic_extra_column_with_a_repeated_label():
    """Same label SET, one more column: H0..H19 plus a second H19. A set-only comparison would
    admit it; the column count refuses it."""
    g, grp = _with_plant(LABELS + ["H19"])
    assert siblings_isomorphic(g, grp) is False


def test_non_isomorphic_same_set_same_count_different_multiplicity():
    """Same label SET and same COUNT, different multiplicity: siblings {H0..H18, H0}, plant
    {H0..H18, H1}. A set + count comparison would admit it; multiset equality refuses it."""
    g, grp = _with_plant(LABELS[:19] + ["H1"], base=LABELS[:19] + ["H0"])
    assert siblings_isomorphic(g, grp) is False


def test_deeper_header_is_the_leaf():
    """A level-1 node over column c0 is that column's leaf; the level-0 node "H0" over the same
    column is not. The parent labels differ per table, the leaves do not: isomorphic."""
    g = _cbh_shaped(n_cols=2)
    for name in ["htable1", "htable3", "htable5", "htable7"]:
        t = EX[name]
        sub, subl = EX[f"{name}-sub"], EX[f"{name}-subl"]
        g.add((t, TAB.hasHeaderNode, sub))
        g.add((sub, TAB.headerLevel, Literal(1, datatype=XSD.integer)))
        g.add((sub, TAB.coversColumn, EX[f"{name}-c0"]))
        g.add((sub, TAB.parentHeader, EX[f"{name}-h0"]))
        g.add((sub, TAB.hasLabel, subl))
        g.add((subl, TAB.cellText, Literal("SUB")))
        # the parent's label differs per table; it is not a leaf, so it must not count
        g.set((EX[f"{name}-hl0"], TAB.cellText, Literal(f"PARENT {name}")))
    (grp,) = caption_groups(g)
    rows = leaf_header_rows(g, grp.members[0][2])
    assert sorted(lab for _c, lab in rows) == ["H1", "SUB"]
    assert siblings_isomorphic(g, grp) is True


def test_singleton_group_refused():
    g = _cbh_shaped()
    # only htable5 carries a row-2 caption -> a one-member group at row 2
    cap = EX["htable5-bandcap2"]
    g.add((EX["htable5"], TAB.hasCaption, cap))
    g.add((cap, RDF.type, TAB.SectionCaption))
    g.add((cap, TAB.captionRow, Literal(2, datatype=XSD.integer)))
    g.add((cap, TAB.captionText, Literal("PORT MAINTENANCE")))
    groups = {grp.position[1]: grp for grp in caption_groups(g)}
    assert len(groups[2].members) == 1
    assert siblings_isomorphic(g, groups[2]) is False
    # and a hand-built empty/one-member group is refused the same way
    assert siblings_isomorphic(g, CaptionGroup(position=("x", 0), members=())) is False


def test_headerless_siblings_are_not_vacuously_isomorphic():
    """Two members with NO leaf headers have equal (empty) multisets; that is no evidence of a
    shared schema, so O1 refuses rather than admitting vacuously."""
    g = _cbh_shaped(n_cols=0)
    (grp,) = caption_groups(g)
    assert len(grp.members) == 4
    assert siblings_isomorphic(g, grp) is False


def test_groups_split_by_caption_row():
    g = _cbh_shaped(with_notices=True)
    groups = caption_groups(g)
    assert [grp.position for grp in groups] == [(str(EX["htable1-stack"]), 0),
                                                 (str(EX["htable1-stack"]), 1)]
    assert [m[1] for m in groups[0].members] == PORTS
    assert [m[1] for m in groups[1].members] == [f"NOTICE {i}" for i in range(4)]


def test_chain_without_stack_positions_on_chain_head():
    """Failing a stack, the position is the continuesTable chain's head. The table names are
    chosen so that IRI order (ta, tm, tz) is NOT chain order (tz <- ta <- tm): members must come
    out in chain order."""
    g = Graph()
    names = ["tz", "ta", "tm"]
    for i, name in enumerate(names):
        _table(g, name, LABELS, continues=names[i - 1] if i else None,
               captions=[(0, PORTS[i])])
    (grp,) = caption_groups(g)
    assert grp.position == (str(EX["tz"]), 0)
    assert [m[2] for m in grp.members] == [str(EX[n]) for n in names]
    assert [m[1] for m in grp.members] == PORTS[:3]


def test_unchained_unstacked_caption_has_no_position():
    """A captioned table in no stack and no chain has no structural position, so no group."""
    g = Graph()
    _table(g, "table10", LABELS, captions=[(0, "GERALDTON")])
    assert caption_groups(g) == []


def test_plain_region_caption_is_not_a_group_member():
    """Scoped to tab:SectionCaption, as feed._table_captions is: a plain tab:RegionCaption is
    reading furniture, never a section key."""
    g = _cbh_shaped()
    cap = EX["htable3-furniture"]
    g.add((EX["htable3"], TAB.hasCaption, cap))
    g.add((cap, RDF.type, TAB.RegionCaption))
    g.add((cap, TAB.captionRow, Literal(0, datatype=XSD.integer)))
    g.add((cap, TAB.captionText, Literal("07 2026")))
    (grp,) = caption_groups(g)
    assert [m[1] for m in grp.members] == PORTS


def test_o1_cost_is_linear_in_columns():
    """4 x 200 columns. No timing constant: the leaf query's result row count is at most
    members x columns, which pins the absence of a cartesian product in it."""
    n = 200
    g = _cbh_shaped(n_cols=n)
    (grp,) = caption_groups(g)
    total = sum(len(leaf_header_rows(g, t)) for _c, _x, t in grp.members)
    assert total <= len(grp.members) * n
    assert total == len(grp.members) * n          # and not vacuously: every leaf is read
    assert siblings_isomorphic(g, grp) is True


# --- corpus: § 12's finding on the real compile -----------------------------------------------

REPO = Path(__file__).resolve().parents[2]
CBH = REPO / "corpus" / "ag-trade" / "cbh-stem-2026-08-03.pdf"


@pytest.fixture(scope="module")
def cbh_graph():
    """One compile per module, offline (BAML_LIVE removed), as tests/test_corpus_stacked_grids.py
    does."""
    if not CBH.is_file():
        pytest.skip("corpus not populated (scripts/fetch_corpus.py)")
    from iladub.etkl.document import compile_document
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("BAML_LIVE", raising=False)
        return compile_document(str(CBH)).graph


@pytest.mark.corpus
def test_cbh_row0_and_row1_groups_both_pass_o1(cbh_graph):
    groups = {grp.position[1]: grp for grp in caption_groups(cbh_graph)}
    tail = lambda iri: "/".join(iri.rsplit("/", 2)[-2:])  # noqa: E731  (test-side only)
    tables = [f"p0/r2#htable{i}" for i in (1, 3, 5, 7)]

    row0 = groups[0]
    assert tail(row0.position[0]) == "p0/r2#htable1-stack"
    assert [m[1] for m in row0.members] == PORTS
    assert [tail(m[2]) for m in row0.members] == tables
    assert siblings_isomorphic(cbh_graph, row0) is True

    row1 = groups[1]
    assert [tail(m[2]) for m in row1.members] == tables
    assert [m[1].split()[0] for m in row1.members] == ["BERTH", "PORT", "BERTH", "PORT"]
    assert siblings_isomorphic(cbh_graph, row1) is True     # § 12 FINDING: O1 admits notices

    # not vacuous: each member reads 20 leaf columns
    assert [len(leaf_header_rows(cbh_graph, m[2])) for m in row0.members] == [20] * 4
