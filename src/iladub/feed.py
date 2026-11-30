"""feed — the ET(K)L → grounding bridge (closes raw-doc→grounded-graph).

PROCEDURAL raw extraction: reads asserted tab:RecordTable cells out of a compiled
CompilationReport.graph into per-cell SurfaceConcepts (row = record), then grounds them via the
shipped ground_concept oracle (unchanged — no new grounding decision here). RDF reads only; no
tuned constant, no IRI-name parsing. This is the RawDocument→grounding-portal traversal.

Loop M adds the CHAIN-WALK: a table and the tables that `tab:continuesTable` it are read as ONE
logical table (`_logical_tables`), so a document whose table was cut across page breaks feeds
the portal the record sequence its author wrote, not one fragment per page. Undoing pagination
is a READING act — the graph keeps the page-scoped tables and the link the continuation AXIOM
licensed; nothing is rewritten, merged, or re-derived, and the decision that licensed the link
was taken at compile time (vocab/queries/continuation-of.rq), never here.

Loop N carries that to the ROW AXIS: a chain's row groups and row identities are read off the
whole logical table (`_inject_group_keys`, `_logical_row_paths`), because the compile now
derives them there — over the document-confirmed arithmetic, attached to the chain's head, with
`tab:coversRow` edges that cross member tables. Still no decision here: the groups, their keys
and their nesting are AXIOM derivations already asserted in the graph, and the correspondence
between a member's column and the head's is the asserted `tab:continuesColumn` — read, never
parsed out of an IRI.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, replace as _replace
from pathlib import Path

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import RDF

from .etkl.celltype import is_blank
from .ground import (ROLE_CELL_VALUE, ROLE_COLUMN_KEY, ROLE_ROW_KEY, SHARED_ROW_KEY,
                     SurfaceConcept)

TAB = Namespace("https://w3id.org/iladub/tab#")
PROV = Namespace("http://www.w3.org/ns/prov#")
ETKL = Namespace("https://w3id.org/iladub/etkl#")
_ILADUB = Namespace("https://w3id.org/iladub#")


def _page_context(graph: Graph) -> str | None:
    """The document's own FURNITURE as one text — every `etkl:IgnoredBand`'s carried surface
    text, in band order — or None when the graph carries none ([[R211]] Task 6, [[R212]]).

    WHAT IT IS FOR. The maintainer ruled (spec § 0) that the MACHINE derives an unlabelled
    measure's name rather than the contract author. An unlabelled leaf reaches the portal with
    `text == ""`, so the proposer is asked "which field is called ''?" — a question with a
    blank subject. The page's title, date line and footer are what answer it, and until R212's
    carrier they reached no triple at all. MEASURED on graincorp-capacity: four ignored bands,
    of which one is the title ('ELEVATION CAPACITY TABLE / As At …') and one the footer
    ('GrainCorp advise that the tonnages shown are indicative only …').

    IT IS NOT A READING. Nothing here decides which band is a title, which is a footer, or what
    any of them MEAN — every ignored band is carried, in the order the compiler enumerated
    them, and the proposer is left to make what it can of them under the assert/propose
    epistemics. Choosing among them would be a reading judgement needing an oracle (§8), and
    this function has none.

    Ordered by `etkl:bandIndex` then node IRI: the index is per-page, so a multi-page document
    interleaves pages at equal index, and the IRI is the deterministic tie-break rather than
    rdflib's iteration order."""
    bands = []
    for b in graph.subjects(RDF.type, ETKL.IgnoredBand):
        text = graph.value(b, ETKL.bandText)
        if text is None:
            continue
        idx = graph.value(b, ETKL.bandIndex)
        bands.append((int(idx) if idx is not None else 0, str(b), str(text)))
    return "\n".join(t for _, _, t in sorted(bands)) or None


@dataclass(frozen=True)
class Record:
    row_id: str
    concepts: tuple[SurfaceConcept, ...]


def _logical_tables(graph: Graph, tables: set) -> list[tuple]:
    """The document's LOGICAL tables: each head table followed by its continuation chain.

    Loop M. `tab:continuesTable` links a continuation table to the one it continues, so a table
    that HAS a predecessor is never read on its own: its rows belong to the logical table its
    head opens, and they join that table's record sequence in PAGE ORDER (the link direction IS
    the page order — a continuation continues an EARLIER page).

    No decision is made here (§8): the "is this a continuation?" decision was taken at compile
    time by the AXIOM `vocab/queries/continuation-of.rq` and is already an asserted fact in the
    graph. This walk only CONSUMES that fact — RDF reads, no tuned constant.

    Three structural guards, because a record must never be lost or read twice:
      * the predecessor is the LOWEST `tab:continuesTable` object, not an arbitrary one — a
        malformed table naming two predecessors must still read the same way on every run;
      * `seen` — a table reached twice (a malformed graph in which two tables continue the same
        one) is read once, under the first head that reaches it;
      * the sweep-up at the end — every table of a CYCLE has a predecessor, so the cycle has no
        head and its records would vanish. The lowest member is read as the head instead, and
        the rest of the cycle joins it as one logical table.

    ORDER of the logical tables is by the head's PAGE first, string second. Sorting by URI alone
    is only accidentally page order: `p10#t0` sorts before `p2#t0`, so a ten-page document read
    its tables out of order (F7). Pages are read (`tab:onPage`), never parsed out of the IRI, and
    a graph that records none falls back to the `sorted(key=str)` order the pre-chain feed used.
    """
    successors: dict = {}
    heads: list = []
    for t in sorted(tables, key=str):
        prev = min((o for o in graph.objects(t, TAB.continuesTable)
                    if o != t and o in tables), key=str, default=None)
        if prev is not None:
            successors.setdefault(prev, []).append(t)
        else:
            heads.append(t)
    out: list[tuple] = []
    seen: set = set()

    def _walk(head) -> tuple:
        chain, queue = [], [head]
        while queue:
            t = queue.pop(0)
            if t in seen:
                continue
            seen.add(t)
            chain.append(t)
            queue.extend(successors.get(t, ()))
        return tuple(chain)

    for head in sorted(heads, key=lambda t: (_table_page(graph, t), str(t))):
        out.append(_walk(head))
    for t in sorted(tables, key=str):                 # cycle sweep-up: no table goes unread
        if t not in seen:
            out.append(_walk(t))
    return out


def _table_page(graph: Graph, table) -> float:
    """The page a table was read from — its lowest cell `tab:onPage`; `inf` when none records one
    (an unpaged graph then keeps its pre-chain `sorted(key=str)` reading order)."""
    pages = [int(p) for e in graph.objects(table, TAB.hasCell)
             for p in graph.objects(e, TAB.onPage)]
    return float(min(pages)) if pages else float("inf")


def _row_page(graph: Graph, row) -> int | None:
    """The page a row was read from (`tab:onPage`, off its own cells), or None if unrecorded.

    `min` is a deterministic choice, not a judgment: a row whose cells claim two pages is
    malformed (the compile emits one page per region), and the discriminator only has to be
    STABLE for such a row — `table_records`' final uniqueness pass, not this number, is what
    guarantees two rows never share a subject.
    """
    pages = {int(p) for e in graph.subjects(TAB.atRow, row)
             for p in graph.objects(e, TAB.onPage)}
    return min(pages) if pages else None


def _row_discriminator(graph: Graph, row) -> str:
    """The row's opaque discriminator: its URI fragment, PAGE-QUALIFIED — always.

    A fragment is unique inside ONE table and nowhere else. The pages of a document compile
    under page-scoped document URIs (`document.page_doc_uri`), so `p1#htable1-r7` and
    `p2#htable1-r7` are DIFFERENT rows sharing a fragment — measured on the stem, 65 of page 2's
    row fragments also name a page-1 row; measured on the case-1 two-page fixture, a shipping row
    and a lab row both landed on `urn:iladub:record:table0-r1_table0-r1`.

    Qualification is UNCONDITIONAL (F1). Making it conditional on chain membership was the
    defect: an UNCHAINED multi-page document is exactly where nothing else disambiguates the two
    pages, and "byte-identical when unchained" preserved the weld rather than fixing it. The page
    is READ (`tab:onPage`), never parsed out of the IRI.

    A graph recording no page keeps the bare fragment — readable, and NOT the uniqueness
    guarantee: that is `table_records`' final pass, which appends the row's own IRI to any id
    two rows would otherwise share. Nothing here is allowed to be silently wrong (F6/§7).
    """
    frag = str(row).split("#")[-1]
    page = _row_page(graph, row)
    return frag if page is None else f"p{page} {frag}"


def _logical_column(graph: Graph, col):
    """The HEAD table's column this one continues — `tab:continuesColumn` walked to its end.

    The logical column identity across a chain, READ from the graph (loop N). A member table
    mints its own column nodes, so "the Month column" is a different URI on every page; the
    compile commits the correspondence as `tab:continuesColumn` at the same moment, and on the
    same licence, as `tab:continuesTable` (see `document._link_columns`). Nothing is parsed out
    of an IRI here — the feed's standing rule.

    The compile MATERIALIZES that closure as `tab:inLogicalColumn` (one hop, straight to the
    chain's head — see `document._link_columns`), so the normal path is a single lookup. The
    pairwise walk stays as the fallback for a graph that records only `tab:continuesColumn`: the
    two agree by construction, and the fallback is what lets a hand-built fixture (or a graph
    compiled before the closure was materialized) read identically.

    A column with no link at all is its own logical column, so every unchained graph behaves
    exactly as before. A malformed cycle terminates on `seen` rather than spinning: the first
    repeat wins, deterministically.

    DEGRADES DIFFERENTLY FROM THE QUERY (task 4 carry-in (a), stated so the two are never
    confused): on a graph carrying NEITHER `tab:inLogicalColumn` NOR `tab:continuesColumn` for a
    column, THIS function falls back all the way to returning the column itself — a column with
    no link is its own logical column, by the same reading convention loop M already used for an
    unlinked table. `row-group-key-logical.rq` has no such fallback: it requires the
    `tab:inLogicalColumn` edge to exist as a triple, and REFUSES (zero rows) in its absence. The
    two are not required to agree here — this function is a per-record READ that must always
    return *some* column identity so the feed can group cells table by table, while the query is
    an AXIOM deciding whether the KEY is grounded at all, and honest refusal is the right answer
    when the correspondence was never asserted. Both readings agree on every graph the compiler
    actually produces, because `document._link_columns` always asserts both predicates together.
    """
    canonical = min(graph.objects(col, TAB.inLogicalColumn), key=str, default=None)
    if canonical is not None:
        return canonical
    seen = set()
    while col is not None and col not in seen:
        seen.add(col)
        nxt = min((o for o in graph.objects(col, TAB.continuesColumn) if o not in seen),
                  key=str, default=None)
        if nxt is None:
            return col
        col = nxt
    return col


class _CellEntry(tuple):
    """One read entry cell: the `(x0, y0, concept, col)` tuple `_read_table` has always
    appended, which also remembers the `tab:EntryCell` it was read from (`.cell`).

    The per-cell reading needs the cell's own IRI: two cells of one row share the row's IRI, so
    only the cell's can settle an id they would otherwise share (`table_records`, pass 3). It
    rides as an attribute and not as a fifth field because every reader of these tuples unpacks
    four, in this module and in `tests/etkl/test_unshown_ink.py`, and none of them needs it.
    An INJECTED concept (a group key, a section caption) is appended as a plain tuple and has no
    `.cell`: that absence is how the per-cell reading tells a cell from a rider."""
    cell = None


def _read_table(graph: Graph, t) -> tuple[list, dict, dict]:
    """One table's CELL reading: `(ordered_rows, {row: [(x0, y0, concept)]},
    {row: {logical_column}})`.

    Deliberately PER-TABLE, even when the table is one member of a continuation chain (R34's
    third face): every field name here comes from THIS table's own header path. Recognition's
    evidence stops at the LEAF header row, so a licensed chain can span tables whose header
    blocks differ ABOVE it — on the stem the three tables' column paths are label-identical by
    MEASUREMENT, not by law, and where they could differ the per-table reading is the honest
    one.

    GROUP KEYS ARE NO LONGER READ HERE (loop N). They were, per table, and the note that used to
    stand at this spot said cross-member injection was structurally impossible — true then,
    because loop I could only derive a group inside one page's window. The document-level pass
    now derives a chain's groups over the LOGICAL table and attaches them to its HEAD, so the
    keys must reach every member's rows; `_inject_group_keys` does that at the logical level and
    states the reading in full. R34's third face is unchanged in substance: a chain's keys still
    come from THIS logical table's own derivation, and each row's FIELD NAME still comes from
    its own member table's header path.
    """
    header = _column_header_path(graph, t)
    rows: dict = {}
    row_cols: dict = {}
    for e in graph.subjects(RDF.type, TAB.EntryCell):
        if (t, TAB.hasCell, e) not in graph:
            continue
        entry = _read_entry(graph, e, header)
        if entry is None:
            continue
        row = graph.value(e, TAB.atRow)
        rows.setdefault(row, []).append(entry)
        row_cols.setdefault(row, set()).add(_logical_column(graph, entry[3]))
    ordered = sorted(rows, key=lambda r: min(y0 for _, y0, _, _ in rows[r]))
    return ordered, rows, row_cols


def _read_entry(graph: Graph, e, header: dict) -> _CellEntry | None:
    """One entry cell read through THE skip rules, or None when the cell is not an entry.

    The ONE site for them (spec 2026-10-29 § 6.2, O6): `_read_table` and `_read_grid` both call
    it, so a record table and an adopted grid cannot drift apart on what counts as a record's
    content. In order: a cell of an aggregation row is skipped; then `_shown_text` — a cell
    carrying `tab:unshownText` raises if it also carries text and is otherwise skipped; a blank
    cell — `is_blank`, which includes the declared nil spellings ([[R167]]) — is skipped.
    """
    row = graph.value(e, TAB.atRow)
    if row is not None and (row, RDF.type, TAB.AggregationRow) in graph:
        return None           # a subtotal is not a record (§7): its cells mint no subject
    col = graph.value(e, TAB.atColumn)
    txt = _shown_text(graph, e)
    if txt is None:
        return None
    prov = graph.value(e, PROV.wasDerivedFrom)
    region = str(prov).split("#")[-1] if prov is not None else str(e).split("#")[-1]
    concept = SurfaceConcept(header.get(col, ""), txt, region)
    x0, y0 = _bbox_xy(graph, e)
    # THE COLUMN IS CARRIED ALONGSIDE ([[R211]] Layer B). It was dropped here, and the flat
    # per-record cell list is precisely what a key split cannot work from: deciding which
    # record a cell belongs to is a question about its COLUMN. Nothing reads it unless the
    # table carries spanning keys, so every other table's reading is untouched.
    entry = _CellEntry((x0, y0, concept, col))
    entry.cell = e
    return entry


def _shown_text(graph: Graph, e) -> str | None:
    """A cell's text as the page shows it, or None when it shows none — the unshown-ink and
    blank rules of `_read_entry`, and their ONE site.

    A grid's stub cell is its row's KEY, not an entry, so in per-cell mode it never reaches
    `_read_entry`; `_grid_row_keys` reads its text here, so a key cannot carry ink an entry
    could not (controller ruling, Task 2 review). The aggregation-row rule is NOT here: it
    decides whether a row mints a record, not what a cell reads, and an aggregation row's label
    is still the author's text (it is counted for SHARED_ROW_KEY like any other).
    """
    txt = str(graph.value(e, TAB.cellText))
    unshown = graph.value(e, TAB.unshownText)
    if unshown is not None:
        # R213, § 8.5 clause 2 in its ONLY honest form. No asserted contract value may be
        # sourced from a cell whose ink the page does not show: grounding it would assert a
        # tonnage no reader of that page can see, the § 7 false assertion this term exists
        # to refuse.
        #
        # WHY A PRODUCER-SIDE GUARD AND NOT SHACL. Measured, not supposed
        # (scripts/unshown_ink_prov_probe.py): the grounding membrane validates the GROUNDED
        # graph, which holds 0 tab: triples of any kind, while every tab:EntryCell lives in
        # the DOCUMENT graph. A shape over tab:EntryCell written into the grounding membrane
        # has zero focus nodes, forever — a green suite pinning nothing. The two graphs are
        # deliberately not unioned to manufacture a subject (§ 8.5: do not invent a path).
        # PROCEDURAL, and that is the irreducibility: no declarative constraint can see both
        # ends of a join whose two halves are never in one graph.
        #
        # It is NOT a duplicate of the empty tab:cellText that already makes is_blank skip
        # below. CLAUDE.md § Producer-side guards vs the membrane: a guard is deleted only on
        # PROVABLE total coverage, and the emptying is a convention six minting sites must
        # each honour, not a proof. This raise names the one site that broke it, with that
        # site on the stack — where a silent is_blank skip would ground the value and say
        # nothing.
        if not is_blank(txt):
            raise AssertionError(
                f"{e}: carries tab:unshownText {unshown!r} AND a non-empty tab:cellText "
                f"{txt!r} — a cell cannot simultaneously be read and not read. The two "
                f"crossings disagree (spec 2026-09-17 § 8.6); refusing to ground it.")
        return None
    if is_blank(txt):
        return None           # loop K: a placeholder has no content to ground — dropping
                              # it also leaves the column OPEN for group-key injection
    return txt


def _read_grid(graph: Graph, grid, *, stubs_are_entries: bool) -> tuple[list, dict, dict, tuple]:
    """An adopted `tab:DataGrid`'s CELL reading: `(ordered, rows, row_cols, stubs)`.

    `ordered`, `rows` and `row_cols` have `_read_table`'s shape and meaning, so the passes after
    it run unchanged. It differs from `_read_table` in three places only (spec § 6.2, § 12):

    * JOIN — entries are the `tab:EntryCell`s the grid names by `tab:hasDataCell`.
    * ORDER — `ordered` is by the row's asserted `tab:rowIndex`, its position top-to-bottom in
      the grid the compiler admitted. No y0 is read here: the order is a fact in the graph, so
      re-deriving it from geometry would be a second answer to a question already answered.
    * STUBS — `stubs` is the grid's columns NOT typed `tab:MeasureColumn`, ordered by their
      asserted `tab:colIndex`. When `stubs_are_entries` is false a stub cell is not an entry
      (it is the row's key, not a value); when true it is read like any other cell.

    Every cell passes through `_read_entry`, the skip rules `_read_table` uses (O6). RDF reads
    only; no tuned constant, no IRI-name parsing.
    """
    stubs = _grid_stubs(graph, grid)
    stub_set = set(stubs)
    header = _column_header_path(graph, grid)
    rows: dict = {}
    row_cols: dict = {}
    for e in graph.objects(grid, TAB.hasDataCell):
        if (e, RDF.type, TAB.EntryCell) not in graph:
            continue
        if not stubs_are_entries and graph.value(e, TAB.atColumn) in stub_set:
            continue
        entry = _read_entry(graph, e, header)
        if entry is None:
            continue
        row = graph.value(e, TAB.atRow)
        rows.setdefault(row, []).append(entry)
        row_cols.setdefault(row, set()).add(_logical_column(graph, entry[3]))
    ordered = sorted(rows, key=lambda r: int(graph.value(r, TAB.rowIndex)))
    return ordered, rows, row_cols, stubs


def _grid_stubs(graph: Graph, grid) -> tuple:
    """The grid's STUB columns: those not typed `tab:MeasureColumn`, ordered by their asserted
    `tab:colIndex` (spec § 6.2 item 3; § 12.1 item 5 makes the index exactly one per column)."""
    return tuple(sorted(
        (c for c in graph.objects(grid, TAB.hasGridColumn)
         if (c, RDF.type, TAB.MeasureColumn) not in graph),
        key=lambda c: int(graph.value(c, TAB.colIndex))))


def _grid_row_keys(graph: Graph, grid) -> dict:
    """Each grid row's KEY: `{row: (text, region)}` — the ONE function the feed and the scorer
    both call for a grid row's identity (spec § 6.2, row identity; § 12.2).

    * POPULATION — every `tab:hasGridRow` of the grid, aggregation rows and rows with no value
      cell included: a label is the author's on those rows too, so it counts when deciding
      whether another row's key is shared (the existing rule, § 12.2 SHARED_ROW_KEY bullet).
    * TEXT — the row's stub-cell texts in `_grid_stubs` order, each read by `_shown_text`
      (unshown ink with text raises; unshown-empty, blank and nil spellings give nothing), the
      non-blank ones joined by one space as a hierarchical path's labels are.
    * REGION — `_label_region(graph, row)[1]`, the same call pass 2's `_key_region` makes on
      the row node, so neither side writes `str(row)` itself. It is the ROW's region, not a stub
      cell's: three rows reading `Other` stay three rows.

    A row whose text is empty is absent: it takes the opaque path (`_row_discriminator`).
    PROCEDURAL raw extraction — RDF reads and exact string joins, no judgement taken.
    """
    stubs = _grid_stubs(graph, grid)
    at: dict = {}
    for e in graph.objects(grid, TAB.hasDataCell):
        col = graph.value(e, TAB.atColumn)
        if col in stubs and (e, RDF.type, TAB.EntryCell) in graph:
            at.setdefault((graph.value(e, TAB.atRow), col), []).append(e)
    out: dict = {}
    for row in graph.objects(grid, TAB.hasGridRow):
        texts = [t for c in stubs for e in sorted(at.get((row, c), ()), key=str)
                 if (t := _shown_text(graph, e)) is not None]
        if texts:
            out[row] = (" ".join(texts), _label_region(graph, row)[1])
    return out


def _spanning_keys(graph: Graph, table) -> tuple:
    """The table's SPANNING KEYS: `(label, region, frozenset(leaf columns))` per header node that
    covers more than one leaf column and has neither a parent nor a child ([[R211]] Layer B,
    spec § 3.2). `()` for every table that carries none, which is the overwhelming majority.

    THE THREE CLAUSES, and why each is the one written:

    * NO PARENT rather than `tab:headerLevel 0`. `holon.assert_hier_region` promotes every
      parentless node to level 0 regardless of the syntactic level it appeared at, so the level
      literal is a consequence of parentlessness and not an independent fact; reading the level
      would be reading the emitter's arithmetic back.
    * NO CHILD. A node with children is a column GROUP whose members name the columns — apple's
      two and who's six multi-column level-0 nodes are exactly that, and splitting them would
      turn a group header into a record key. Delete this clause and those two documents split.
    * MORE THAN ONE COLUMN. A one-column header is an ordinary field name: graincorp's `Year`
      and `Elevation Period` span one column each and must stay field names. Delete this clause
      and `Year` becomes a key.

    `tab:coversColumn`, never `tab:covers`: the latter has domain `tab:HeaderCell`, is transient
    covering evidence, and is never asserted into a holon — reading it here would find nothing
    on a compiled graph and silently disable the split.

    Ordering is by node URI, which is the emitter's left-to-right minting order, so a document's
    records come out in a stable sequence rather than rdflib's iteration order.
    """
    out = []
    for h in sorted(graph.objects(table, TAB.hasHeaderNode), key=str):
        if (h, TAB.parentHeader, None) in graph:
            continue
        if (None, TAB.parentHeader, h) in graph:
            continue
        cols = frozenset(graph.objects(h, TAB.coversColumn))
        if len(cols) < 2:
            continue
        lc = graph.value(h, TAB.hasLabel)
        label = str(graph.value(lc, TAB.cellText)) if lc is not None else ""
        prov = graph.value(lc, PROV.wasDerivedFrom) if lc is not None else None
        if prov is not None:
            region = str(prov).split("#")[-1]
        else:
            region = str(lc if lc is not None else h).split("#")[-1]
        out.append((label, region, cols))
    return tuple(out)


def _inject_group_keys(graph: Graph, members, rows: dict, row_cols: dict, owner: dict) -> None:
    """Inject every derived row group's KEY into the records it covers — logical-table scoped.

    Loop K: recovered group keys become groundable concepts. A suppressed key (the author writes
    Month once per group) never appears among the row's own cells; the derived row group carries
    it with provenance to the SOURCE cell (§5/§6 — context is carried, to the page).
    Column-identity-driven, injected only where the record has no non-blank concept at that
    column, once per column (nested groups can share one label cell). The y-sort key is the
    ROW's own extent, not the source cell's, so record ordering is untouched — and this pass now
    runs AFTER each member's rows were ordered, so it cannot perturb the order even in principle.

    LOOP N — WHY THE SCOPE IS THE LOGICAL TABLE. A chain's groups are derived over the logical
    table and attached to its HEAD (`document._derive_document_row_groups`), with `coversRow`
    edges that deliberately cross member tables: the whole point is that a subtotal on page 2
    keys rows on pages 0-2. Reading groups per member would leave every non-head member's rows
    keyless. So the sources are ALL members' group nodes — which is not a widening of what may
    reach a row, because a group still reaches exactly the rows it COVERS, and covering is an
    asserted fact, never inferred from membership of the chain. Every member is read (not just
    the head) so that a chain the arithmetic pass ABSTAINED on — whose members therefore keep
    their page-local groups — loses no key it had.

    THE COLUMN IDENTITY is logical (`_logical_column`): the group's label cell may sit on a
    different page from the row being keyed, where "the same column" is a different node. The
    occupancy test and the once-per-column guard both run on the logical column, so a row can
    never receive a key at a column where it already wrote a value.

    THE FIELD NAME stays the row's OWN table's header path (R34's third face): the label may
    come from page 0, but a page-2 record's field is named by page 2's reading of that column.
    `locals_by_table` inverts each member's leaf columns onto their logical column, so the row's
    own node is what the header path is looked up by; where the graph records no correspondence
    (an unchained table, a fixture with no leaf columns) that falls back to the label's own
    column — exactly what the per-table reading used.
    """
    headers = {t: _column_header_path(graph, t) for t in members}
    locals_by_table = {}
    for t in members:
        locals_by_table[t] = {_logical_column(graph, c): c
                              for c in graph.objects(t, TAB.hasLeafColumn)}
    for t in members:
        for h in sorted(graph.objects(t, TAB.hasHeaderNode), key=str):
            if (h, RDF.type, TAB.DerivedRowGroup) not in graph:
                continue
            label = graph.value(h, TAB.hasLabel)
            col = graph.value(label, TAB.atColumn) if label is not None else None
            if col is None:
                continue
            lcol = _logical_column(graph, col)
            key = str(graph.value(label, TAB.cellText))
            prov = graph.value(label, PROV.wasDerivedFrom)
            region = str(prov).split("#")[-1] if prov is not None else str(label).split("#")[-1]
            x0, _ = _bbox_xy(graph, label)
            for row in graph.objects(h, TAB.coversRow):
                if row not in rows or lcol in row_cols.get(row, set()):
                    continue
                own = owner.get(row)
                local = locals_by_table.get(own, {}).get(lcol, col)
                own_y = min(y for _, y, _, _ in rows[row])
                rows[row].append((x0, own_y,
                                  SurfaceConcept(headers.get(own, {}).get(local, ""),
                                                 key, region),
                                  local))
                row_cols.setdefault(row, set()).add(lcol)


def _table_captions(graph: Graph, table) -> list[tuple[str, str, str]]:
    """A table's `tab:SectionCaption`s (a `tab:RegionCaption` SUBCLASS), ordered POSITIONALLY
    (`tab:captionRow`, the caption node as a deterministic tie-break) — `[(text, region, iri), ...]`.
    Empty for the vast majority of tables, which assert no `tab:hasCaption` at all (every table
    before loop Q, and every table loop Q's section repair never touched).

    Loop Q (spec §4.0-§4.2): a repaired section table's leading strips (the KEY line plus any
    berth-notice furniture) are peeled and committed as `tab:RegionCaption` + `tab:SectionCaption`
    at compile time (`compile._emit_band_captions`), then survive `document._band_subgraph`'s
    adoption merge for free — that function copies every triple reachable from the table's own
    URI, and `hasCaption`/`captionText`/`captionRow`/`rdf:type` are exactly such triples
    (measured on the real CBH fixture: both adopted section tables carry their captions
    post-adoption). This function only READS what compile already asserted — no new decision, §8.

    SCOPED TO `tab:SectionCaption` ONLY (fix round, 2026-08-04 — the real stem's own furniture
    was measured injected as a false candidate key before this scoping existed): a PLAIN
    `tab:RegionCaption` with no `tab:SectionCaption` type is loop C's reading-furniture shape
    (`rowrole.emit_reading_evidence` — a print-timestamp/title line found inside a table's
    header region, carried so its text is never lost) and was NEVER a section key; measured on
    the real GrainCorp stem, its own furniture captions ('Friday, 31'/'July 2026') were being
    read here before this filter existed, injecting false candidates and prefixing every
    record's identity with print-timestamp text (`still-quarantined` drifted 1265→1341). Every
    caption `compile._emit_band_captions` emits carries BOTH types (it is the one emitter for
    the peeled-leading-strip mechanism), so the section-repair path is unaffected by this scope.

    `region` is the caption node's OWN fragment: a `RegionCaption` asserts no separate
    `prov:wasDerivedFrom` (compile.py commits captionText/captionRow directly on it), so this
    is the SAME fallback `_read_table` and `_inject_group_keys` already use when a node names
    its own provenance rather than pointing at one — not a new provenance convention.

    The third member is the caption node's full IRI (implicit-entity resolver Task 6): the
    fragment alone repeats across a document's pages, so `_inject_section_captions` carries the
    IRI on the concept as `SurfaceConcept.source`."""
    caps = []
    for cap in graph.objects(table, TAB.hasCaption):
        if (cap, RDF.type, TAB.SectionCaption) not in graph:
            continue
        text = graph.value(cap, TAB.captionText)
        if text is None:
            continue
        row_lit = graph.value(cap, TAB.captionRow)
        row = int(row_lit) if row_lit is not None else 0
        caps.append((row, str(cap), str(text)))
    caps.sort(key=lambda t: (t[0], t[1]))
    return [(text, str(cap).split("#")[-1], cap) for _, cap, text in caps]


def _inject_section_captions(graph: Graph, members, rows: dict, owner: dict) -> None:
    """Inject every captioned member table's captions into EVERY record it owns — loop Q §4.2,
    imitating `_inject_group_keys`'s SHAPE (one SurfaceConcept appended per row, provenanced to
    the SOURCE node, the row's own extent as the y-sort key so record ORDER is untouched) over
    a NEW evidence source that is table-wide rather than column-scoped.

    NO OCCUPANCY GUARD (the one deliberate divergence from `_inject_group_keys`): a suppressed
    group key fills a specific COLUMN a row might already have written; a caption names no
    column at all — 'GERALDTON' is not a value ANY of the section's own cells could already
    carry, so there is nothing to avoid overwriting. Every record of a captioned table gets
    every one of that table's captions, undiscriminated (key-vs-notice is §4.3's job, not this
    layer's — feed injects ALL captions as candidates; §7's honest refusal quarantines the
    non-members downstream).

    ORDER: captions are given NEGATIVE x0 (by caption index, so multiple captions keep their
    OWN positional order) — they read as the heading evidence the record's cells sit under,
    ahead of the record's own leftmost cell, never interleaved among them."""
    for t in members:
        caps = _table_captions(graph, t)
        if not caps:
            continue
        for row, cells in rows.items():
            if owner.get(row) != t:
                continue
            own_y = min(y for _, y, _, _ in cells)
            for k, (text, region, cap_iri) in enumerate(caps):
                # Column None: a caption names no column, so a key split copies it into EVERY
                # record of the row rather than into one — the same reading the missing
                # occupancy guard above already takes.
                cells.append((-1000.0 + k, own_y,
                             SurfaceConcept(text, text, region, is_section_marker=True,
                                            source=cap_iri),
                             None))


def table_records(graph: Graph, *, per_cell: bool = False) -> list[Record]:
    """Each asserted tab:RecordTable OR tab:HierarchicalTable -> one Record per data row; each data
    cell -> a SurfaceConcept (text=its column's HEADER PATH, value=cell text, region=cell provenance).
    For a flat RecordTable the path reduces to the single column label (backward compatible). RDF
    reads only; no tuned constant, no IRI-name parsing.

    Loop M — a table and its `tab:continuesTable` chain are ONE logical table: the head's rows
    first, then each continuation's, in page order, under one identity space, and a continuation
    table is never read separately (so no row is read twice). What is NOT assumed across a link:
    label identity — see `_read_table`. Undoing pagination is a READING act, not a rewrite: the
    graph keeps three page-scoped tables linked by the fact the AXIOM licensed; the feed reads
    them as the one table the author cut.

    THE IDENTITY INVARIANT, enforced in three passes rather than argued: no two rows of the
    document ever mint the same record id. Pass 3 is what makes that a guarantee instead of a
    property of the emitter's naming — see there.

    `per_cell` (default off; spec 2026-10-12-a-matrix-cell-is-an-observation § 3.3, § 9): a row
    that has a row header path, in a table with no spanning key, mints one record PER ENTRY CELL
    instead of one per row. Each carries the row key, the column key where the column has a
    header path, and the cell, each with its `role`. Every other row keeps the branch it had.
    With the keyword off nothing below differs from what it was.

    An adopted `tab:DataGrid` is read too (spec 2026-10-29 § 6.2, § 12), after every table, as a
    single-member logical table: its rows are keyed by their stub cells (`_grid_row_keys`), and
    passes 2 and 3 read them exactly as they read a table's rows.
    """
    out: list[Record] = []
    tables = (set(graph.subjects(RDF.type, TAB.RecordTable))
              | set(graph.subjects(RDF.type, TAB.HierarchicalTable)))
    # Adopted grids (spec 2026-10-29 § 6.2). Not passed to `_logical_tables`: a grid is a
    # single-member logical table (no grid is in a continuation chain, § 4). They are read
    # AFTER every record and hierarchical table, so no existing record changes position.
    grids = sorted(graph.subjects(RDF.type, TAB.DataGrid),
                   key=lambda gr: (min((int(p) for p in graph.objects(gr, TAB.onPage)),
                                       default=float("inf")), str(gr)))
    # Pass 1: build each LOGICAL table's row cells + rid, WITHOUT minting anything yet. The
    # multiplicity count is hoisted ACROSS all tables (loop I final review, I-1): two
    # tables each with a same-named group (e.g. two 'Mackay' groups in different
    # HierarchicalTables) must not mint the SAME record subject — a per-table count missed
    # that cross-table collision entirely.
    per_logical: list[tuple] = []
    multiplicity: dict = {}
    for members in _logical_tables(graph, tables):
        ordered: list = []
        rows: dict = {}
        row_cols: dict = {}
        owner: dict = {}
        for t in members:                      # chain order == page order
            m_ordered, m_rows, m_cols = _read_table(graph, t)
            ordered.extend(m_ordered)          # head's rows first, then each continuation's
            rows.update(m_rows)                # row URIs are page-scoped: no key ever clashes
            row_cols.update(m_cols)
            owner.update({r: t for r in m_ordered})
        # Group keys and row identities are read at the LOGICAL level, after every member's
        # rows exist and are ordered: a chain's groups hang off its HEAD and cover rows on
        # every page (loop N). Injection cannot perturb the order — `ordered` is already fixed.
        _inject_group_keys(graph, members, rows, row_cols, owner)
        _inject_section_captions(graph, members, rows, owner)
        row_path = _logical_row_paths(graph, members)
        # Per-cell only (spec § 9.3): each row's KEY TEXT, the labels of its header path joined
        # by one space, with the path's deepest node, and whether another row of this logical
        # table delivers the same text. The count runs over every row the path map holds,
        # including a row that mints no record (all its cells blank, or an aggregation row):
        # the label is the author's on that row too, and it does not identify the row that
        # does mint. It is NOT `multiplicity`, which spans every table of the document and is
        # keyed on the row id with its caption prefix.
        #
        # WHAT IS COUNTED IS THE DELIVERED TEXT, not the label sequence (final review I-1).
        # The text is the string the row-key concept carries and the portal grounds, so it is
        # what must identify the row. Two paths that differ as sequences can join to one
        # text: ("Total", "current assets") and ("Total current", "assets"), or ("A", "") and
        # ("A",), since the join drops an empty label. Counted as sequences, both rows would
        # keep the role and ground one line item twice. The text is built ONCE, here, and
        # the minting branch below takes it from `row_keys`, so the string counted and the
        # string delivered cannot differ. Equal sequences join to equal text, so every row
        # shared by its sequence is still shared.
        #
        # PROCEDURAL: decidable exact arithmetic (CLAUDE.md § 8), scoped to one holon, the
        # logical table. It is exact string equality, with no tolerance and no normalisation,
        # over the paths `_header_parts` has ALREADY selected procedurally (deepest cover, then
        # its tie-break), and over nothing else. That is why it is not a query: a SELECT would
        # need either a second selection of the covering header, which could disagree with
        # the first and is what the region rule forbids, or the Python-selected paths
        # materialised into a throwaway graph only to be counted back.
        #
        # What it is NOT: it derives no fact into the graph and infers nothing from absence.
        # It marks a key, and the portal then refuses that key by rule (spec § 9.2).
        row_keys: dict = {}
        if per_cell:
            parts = _header_parts(graph, tuple(members), TAB.coversRow)
            key_text = {r: " ".join(lb for lb in labels if lb)
                        for r, (labels, _node) in parts.items()}
            seen_texts: dict = {}
            for text in key_text.values():
                seen_texts[text] = seen_texts.get(text, 0) + 1
            row_keys = {r: (key_text[r], node, seen_texts[key_text[r]] > 1)
                        for r, (_labels, node) in parts.items()}
        # Loop Q §4.2: a captioned member's FIRST caption (positionally) prefixes every one of
        # ITS OWN rows' identity — "GERALDTON > p0 table0-r0" — before anything has decided
        # what to CALL that value (§4.3's cascade names the field later; attribution never
        # waits for naming). A table with no captions computes an empty list here and every one
        # of its rows keeps exactly today's identity — the byte-identity guarantee for every
        # table loop Q never touched.
        #
        # CAVEAT (reviewer's minor, task-5 review 2026-08-04; AMENDED final-review F3 — the
        # "unreachable" claim below is now false): the prefixed id is a STRING, " > "-joined
        # like every other rid this function mints — nothing in feed.py itself parses it back
        # apart, and production reads `rid` only as an opaque grounding-portal subject key
        # (`_record_uri` slugs it whole). But `tests/test_cbh_e2e.py` DOES now parse it, at
        # three sites (:159 `" > " in r.row_id`, :162 `rid.split(" > ")[0]`, :191
        # `r.row_id.split(" > ")[0]`) — an e2e-only MARKER-DERIVATION pattern, recovering the
        # section-key set for its cascade assertions, not a production consumer. The SAFE
        # DIRECTION: this function inserts exactly one " > " and the key is always the
        # LEFTMOST segment, so `split(" > ")[0]` recovers the key regardless of how many
        # further " > " sequences the BASE (a row path / discriminator) happens to contain.
        # The one case this does NOT cover — an honestly-named, unmitigated DEGRADATION, not a
        # guard that exists: a caption whose own text contains the literal substring " > "
        # would make `[0]` return only the caption's own prefix, silently truncating the
        # recovered key instead of the whole caption. No specimen has produced such a caption;
        # named here so a future consumer does not assume `split(" > ")[0]` is a general-purpose
        # row_id parser, or that today's e2e usage proves it safe in general. A caption text
        # that happened to look like `_row_discriminator`'s own output shape (`^p\d+ \S+$`,
        # e.g. a caption literally reading "p0 table0-r0") remains a second, separate way the
        # prefixed id can be ambiguous to a pattern-matching parser, as originally noted.
        section_key = {t: (caps[0][0] if (caps := _table_captions(graph, t)) else None)
                       for t in members}
        rid_of = {}
        for row in ordered:
            base = row_path[row] if row in row_path else _row_discriminator(graph, row)
            key = section_key.get(owner.get(row))
            rid_of[row] = f"{key} > {base}" if key is not None else base
        for rid in rid_of.values():
            multiplicity[rid] = multiplicity.get(rid, 0) + 1
        per_logical.append((ordered, rows, rid_of, owner, row_keys))
    for grid in grids:
        # Ruling 3: a grid with no stub column has no row key the author wrote, so it
        # contributes nothing and raises nothing (O5).
        if not _grid_stubs(graph, grid):
            continue
        # PRODUCER-SIDE GUARD (CLAUDE.md § Producer-side guards). A grid carrying a spanning
        # key would take pass 2's key split, and in per-cell mode its stub cells are not
        # entries, so the split would silently drop the row's stub key (§ 12.2). No corpus
        # grid carries one (0 of 17), and nothing downstream validates the feed's in-memory
        # records, so this raise is the only place the drop can be refused.
        if _spanning_keys(graph, grid):
            raise AssertionError(
                f"{grid}: an adopted tab:DataGrid carries a spanning key; the key split would "
                f"drop its stub row key. The grid branch does not read it (spec 2026-10-29 "
                f"§ 12.2).")
        ordered, rows, _row_cols, _stubs = _read_grid(graph, grid, stubs_are_entries=not per_cell)
        owner = {r: grid for r in ordered}
        grid_keys = _grid_row_keys(graph, grid)
        # No section-key prefix: no grid caption is a `tab:SectionCaption` (§ 12.2).
        rid_of = {r: grid_keys[r][0] if r in grid_keys else _row_discriminator(graph, r)
                  for r in ordered}
        for rid in rid_of.values():
            multiplicity[rid] = multiplicity.get(rid, 0) + 1
        # Per-cell only: SHARED_ROW_KEY by the same count over DELIVERED TEXT as the logical
        # tables above, over the whole `_grid_row_keys` population of THIS grid. The node is the
        # row itself, so pass 2's `_key_region(row)` names the region `_grid_row_keys` names.
        row_keys: dict = {}
        if per_cell:
            seen_texts: dict = {}
            for text, _region in grid_keys.values():
                seen_texts[text] = seen_texts.get(text, 0) + 1
            row_keys = {r: (text, r, seen_texts[text] > 1)
                        for r, (text, _region) in grid_keys.items()}
        per_logical.append((ordered, rows, rid_of, owner, row_keys))
    # Pass 2: mint ids using the GLOBAL (cross-table) multiplicity — collision guard
    # (loop I; closes the PR #59 recorded minor): two rows sharing a header path, whether
    # in the same table or across tables, must never mint the same record subject — each
    # colliding row keeps its opaque discriminator appended.
    #
    # THE KEY SPLIT ([[R211]] Layer B, spec § 3.2) happens HERE, and only here: a row of a table
    # carrying spanning keys mints one record PER KEY instead of one. A table with no spanning
    # key takes the `if not keys` branch and reads exactly as it did before — which is every
    # table of six of the seven corpus documents, and every table of all seven before Layer A.
    minted: list[tuple] = []           # (row, rid, concepts, what pass 3 settles a tie by)
    keys_cache: dict = {}
    col_parts: dict = {}               # per-cell: a table's column paths, as labels and node
    region_of: dict = {}               # per-cell: label cell -> the region its keys carry
    region_taken: dict = {}            # per-cell: region -> the label cell that holds it

    def _key_region(node) -> str:
        """`_label_region`, made a guarantee: no two label cells of one call share a region.
        The readable form names a page and a fragment, which is the emitter's naming; a second
        label cell that reads the same takes its own IRI instead."""
        cell, region = _label_region(graph, node)
        if cell not in region_of:
            if region_taken.setdefault(region, cell) != cell:
                region = str(cell)
                region_taken[region] = cell
            region_of[cell] = region
        return region_of[cell]

    for ordered, rows, rid_of, owner, row_keys in per_logical:
        for row in ordered:
            entries = sorted(rows[row], key=lambda kc: kc[0])
            rid = rid_of[row]
            if multiplicity[rid] > 1:
                rid = f"{rid} > {_row_discriminator(graph, row)}"
            own = owner.get(row)
            if own not in keys_cache:
                keys_cache[own] = _spanning_keys(graph, own) if own is not None else ()
            keys = keys_cache[own]
            if not keys and row in row_keys:
                # ONE RECORD PER CELL (spec § 3.3, § 9.1, § 9.3).
                #
                # PROCEDURAL, and it decides nothing (CLAUDE.md § 8; spec § 3.6, last row).
                # Which cells are entries, which header node covers a row or a column, and
                # what the paths are were all asserted at compile. This reads those triples
                # into the feed's in-memory `Record`, the same class of step as the key split
                # below. It is irreducible to AXIOM because its product is not RDF: nothing is
                # stored in the graph, so there is no CONSTRUCT to write and no shape to
                # validate; and to NEURAL because no judgement is taken.
                #
                # A table WITH spanning keys never reaches here: it keeps the key split.
                text, node, shared = row_keys[row]
                row_key = SurfaceConcept(text, text, _key_region(node),
                                         role=SHARED_ROW_KEY if shared else ROLE_ROW_KEY)
                # A concept that is no cell (an injected group key, a section caption) rides
                # on every record of the row, role-less, as the key split carries a caption
                # onto every key's record.
                riders = tuple(en[2] for en in entries if getattr(en, "cell", None) is None)
                if own not in col_parts:
                    col_parts[own] = _header_parts(graph, (own,), TAB.coversColumn)
                for en in entries:
                    cell = getattr(en, "cell", None)
                    if cell is None:
                        continue
                    _x, _y, concept, col = en
                    concepts = riders + (row_key,)
                    cid = rid
                    if col in col_parts[own]:
                        clabels, cnode = col_parts[own][col]
                        ctext = " ".join(lb for lb in clabels if lb)
                        concepts += (SurfaceConcept(ctext, ctext, _key_region(cnode),
                                                    role=ROLE_COLUMN_KEY),)
                        cid = f"{rid} > {' > '.join(clabels)}"
                    # A column no header covers gives the record no column key and adds
                    # nothing to its id: there is no label to add. Two such cells of one row
                    # then share the id, and pass 3 settles it by the cell.
                    concepts += (_replace(concept, text="", role=ROLE_CELL_VALUE),)
                    minted.append((row, cid, concepts, cell))
                continue
            if not keys:
                minted.append((row, rid, tuple(c for _, _, c, _ in entries), row))
                continue
            covered = {c for _, _, cols in keys for c in cols}
            for label, region, cols in keys:
                cells = []
                for _x, _y, concept, col in entries:
                    if col is not None and col in covered and col not in cols:
                        continue          # a SIBLING key's column: not this record's
                    if col is not None and col in cols:
                        # § 3.2: this key's own leaf cells carry an EMPTY header text. The
                        # label has become the record's KEY, so it no longer names the field
                        # its columns sit under, and no other name exists without inventing
                        # one (CLAUDE.md §7). This is the collapse the split repairs: before
                        # it, a port's two measures both read text='Mackay' and landed on one
                        # property.
                        concept = _replace(concept, text="")
                    cells.append(concept)
                cells.append(SurfaceConcept(label, label, region, is_split_key=True))
                minted.append((row, f"{rid} > {label}", tuple(cells), row))
    # Pass 3: the guarantee (F1). Everything above is READABILITY — a header path, a page, a
    # fragment — and every one of them is the emitter's naming, which the feed does not control
    # and must not trust: appending a discriminator that EQUALS the id it disambiguates is a
    # no-op, and that is exactly how two pages' `table0-r1` welded a shipping row and a lab row
    # onto one subject (measured on the case-1 fixture). So any id two rows still share is
    # settled by the row's own IRI, which RDF guarantees unique. A collision here means the
    # readable forms ran out, never that a record is lost.
    #
    # PER RECORD, not per row. A row record and a key-split record are settled by the row's
    # IRI, as before. A per-cell record is settled by its CELL's IRI: two cells of one row
    # share the row's, so appending it would leave them on one id.
    #
    # Under `per_cell` the tie is counted on the SUBJECT, not the id string. `_record_uri`
    # maps every run of non-alphanumerics to '_', so two different ids can name one subject
    # ('A > B C' and 'A B > C'), and a per-cell id is long and punctuated. Counting the slug
    # catches every tie the string count catches, because equal ids have equal slugs. With the
    # keyword off the count is on the id, as it has always been.
    tie = _record_uri if per_cell else (lambda rid: rid)
    residual: dict = {}
    for _row, rid, _cells, _by in minted:
        residual[tie(rid)] = residual.get(tie(rid), 0) + 1
    for _row, rid, cells, by in minted:
        out.append(Record(f"{rid} > {by}" if residual[tie(rid)] > 1 else rid, cells))
    return out


def _bbox_xy(graph: Graph, entry_cell) -> tuple[float, float]:
    """Read (x0, y0) off an EntryCell's tab:hasBBox node; missing bbox sorts as (0.0, 0.0)."""
    bbox = graph.value(entry_cell, TAB.hasBBox)
    if bbox is None:
        return (0.0, 0.0)
    x0 = graph.value(bbox, TAB.x0)
    y0 = graph.value(bbox, TAB.y0)
    return (float(x0) if x0 is not None else 0.0, float(y0) if y0 is not None else 0.0)


def _header_path(graph: Graph, tables, cover_pred) -> dict:
    """Map each target (column or row) covered by `tables`' header trees to its HEADER PATH: the
    deepest HeaderNode covering the target (via `cover_pred` = TAB.coversColumn or TAB.coversRow),
    walked up parentHeader to the root, labels joined ' > '. For a flat axis (level-0, single target,
    no parent) this is the single label. Returns {} when no header node covers via `cover_pred`.
    RDF reads only; no tuned constant, no IRI-name parsing.

    `tables` is a SEQUENCE (loop N) so a continuation chain's row identities can be read off the
    whole logical table at once: the document-level groups hang off the head but cover member
    rows, and the deepest-header selection must then compare candidates ACROSS members rather
    than per table — merging per-table results would pick a shallower header whenever two members
    covered one row. Column paths stay single-table (R34's third face).

    THE TIE-BREAK IS DETERMINISTIC, AND IT IS NOT A SEMANTIC CLAIM (loop N review). Two derived
    groups can cover ONE row at the SAME level — R18's co-resident case, which the nesting query
    creates by REFUSING to link groups with identical member sets (§7: refusal over a guess).
    Measured on the stem after the document-level derivation: 7 of 132 covered rows, up from 2,
    e.g. `p1#htable1-r66` covered by both `Mar 27` and `Portland` at level 1. R18 already records
    what happens then — the deepest-cover selection keeps ONE and silently drops the other, a §5
    context loss. What it did NOT record is that the survivor was whichever the graph handed over
    first, i.e. rdflib's iteration order: the SAME document could mint DIFFERENT record subjects
    on a different run, store or rdflib version. That is a reproducibility defect independent of
    the context loss, and it is what this ordering fixes: among equal levels the lexicographically
    first (label, node) wins. Which one wins carries NO meaning — neither group is more the row's
    header than the other — but it is now the same one every time, everywhere. The §5 loss itself
    stands as R18 describes it."""
    return {u: " > ".join(labels)
            for u, (labels, _node) in _header_parts(graph, tables, cover_pred).items()}


def _header_parts(graph: Graph, tables, cover_pred) -> dict:
    """`_header_path` before the join: each target mapped to `(labels, node)`, where `labels`
    is the path's labels root to leaf and `node` is the deepest header node the selection
    chose. `_header_path` is this with the labels joined; the selection and its tie-break are
    stated there and happen once, here.

    The per-cell reading needs both halves the joined string loses. The labels as a sequence,
    because a key's text joins them with a space and a label may itself contain ' > ', so the
    joined string cannot be split back. And the node, because the key's region is that node's
    label cell (`_label_region`) and must come from this selection, not from a second one."""
    label: dict = {}
    parent: dict = {}
    best: dict = {}                                 # target -> (level, header_node)
    for h in (h for t in tables for h in graph.objects(t, TAB.hasHeaderNode)):
        lc = graph.value(h, TAB.hasLabel)
        label[h] = str(graph.value(lc, TAB.cellText)) if lc is not None else ""
        parent[h] = graph.value(h, TAB.parentHeader)
        lvl_lit = graph.value(h, TAB.headerLevel)
        lvl = int(lvl_lit) if lvl_lit is not None else 0
        for u in graph.objects(h, cover_pred):
            held = best.get(u)
            if held is None or lvl > held[0] or (
                    lvl == held[0]
                    and (label[h], str(h)) < (label[held[1]], str(held[1]))):
                best[u] = (lvl, h)
    paths: dict = {}
    for u, (_, h) in best.items():
        parts: list = []
        cur = h
        while cur is not None:
            parts.append(label.get(cur, ""))
            cur = parent.get(cur)
        paths[u] = (tuple(reversed(parts)), h)
    return paths


def _label_region(graph: Graph, node) -> tuple:
    """`(label cell, region)` for a header node whose label is a row key or a column key
    (spec § 9.1): the label cell named by its `tab:onPage` and its own IRI fragment.

    No header label cell carries `prov:wasDerivedFrom` ([[R309]]; measured on apple, 0 of 90),
    so there is no provenance region to read, and the fragment alone names different cells on
    different pages (42 of apple's 48 distinct label fragments occur on both). Both parts are
    RDF reads: the page is the `tab:onPage` literal, the fragment is the opaque tail of the
    IRI, used whole as `_row_discriminator` uses a row's.

    THE FORM is `p<page>#<fragment>`. The '#' is what keeps a key's region out of the entry
    cells' space by construction: every entry region, and every injected concept's, is the
    text after the LAST '#' of an IRI, so none contains one.

    A label cell that records NO page takes its whole IRI. The fragment would not do: unpaged
    label cells of two page-scoped tables share it. A header node with no label cell at all is
    named the same way, by the node."""
    cell = graph.value(node, TAB.hasLabel)
    if cell is None:
        cell = node
    page = graph.value(cell, TAB.onPage)
    if page is None:
        return cell, str(cell)
    return cell, f"p{int(page)}#{str(cell).split('#')[-1]}"


def _column_header_path(graph: Graph, table) -> dict:
    """Column paths (deepest coversColumn header walked to root). Single label per column for a flat
    RecordTable (backward compatible). ONE table, always — a member's fields are named by its own
    reading (R34's third face)."""
    return _header_path(graph, (table,), TAB.coversColumn)


def _row_header_path(graph: Graph, table) -> dict:
    """Row paths (deepest coversRow header walked to root) — a cross-tab's row identity. {} when the
    table has no row-header tree (RecordTable / plain hierarchical)."""
    return _header_path(graph, (table,), TAB.coversRow)


def _logical_row_paths(graph: Graph, members) -> dict:
    """Row paths over a whole LOGICAL table (loop N): the chain's members read as one row axis.

    A chain's row groups are derived over the logical table and attached to its HEAD, so a
    member's rows are covered by a header node belonging to another table — read per member,
    those rows would fall back to an opaque discriminator and the document would carry two kinds
    of record identity. Identical to `_row_header_path` for a single-member logical table."""
    return _header_path(graph, tuple(members), TAB.coversRow)


def _record_uri(row_id: str) -> URIRef:
    """Mint a URI-safe record subject from a row id. Preserves an already-safe opaque fragment
    (e.g. 'table0-r1'); slugs a header path ('Region > North' -> 'Region_North')."""
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", row_id).strip("_") or "record"
    return URIRef("urn:iladub:record:" + slug)


@dataclass(frozen=True)
class FeedResult:
    records: int
    grounded: int
    proposed: int


@dataclass(frozen=True)
class Traversal:
    """The caller-supplied identities of the raw→clean traversal (spec 2026-10-15 § 3.4).

    The Raw and Semantic holon IRIs are the caller's because no evidence in the graph names them
    (spec § 1 items 3-4, § 3.6 last row). Both refusals are producer-side guards (CLAUDE.md
    § Producer-side guards): an empty `semantic` would derive a portal with no `portalTarget`, and
    a `raw` already carrying a fragment would mint `…#x#clean`, which is not an IRI — each would
    otherwise surface far from this call site, at the membrane or at serialisation."""
    raw: URIRef
    semantic: tuple[URIRef, ...]

    def __post_init__(self):
        if not self.semantic:
            raise ValueError("Traversal.semantic must name at least one Semantic holon")
        if "#" in str(self.raw):
            raise ValueError(f"Traversal.raw must carry no fragment, got {self.raw}: the portal "
                             f"and Clean holon IRIs are minted as fragments of it")


def _derive_traversal(scope, traversal: Traversal) -> Graph:
    """Run `raw-to-clean-traversal.rq` over `scope` — the triples ONE `ground_document` call
    produced — once per Semantic holon, and return the union of what it constructs.

    CLAUDE.md § 8: PROCEDURAL engine glue, like `etkl/membrane.py`. Every decision — which region
    is reconciled, whether a portal and Clean holon exist at all — is the query's (spec § 3.6).
    Irreducible: a query must be invoked from somewhere, and the invocation decides nothing. One
    execution per Semantic IRI because `initBindings` binds one value per variable; the portal
    IRI is minted from ?raw alone, so the executions' triples land on one portal."""
    from .etkl.compile import _repo_vocab       # the walk-up locator, as _build_ground_membrane
    q = Path(_repo_vocab(), "queries", "raw-to-clean-traversal.rq").read_text()
    out = Graph()
    for sem in traversal.semantic:
        out += scope.query(q, initBindings={"raw": URIRef(str(traversal.raw)),
                                            "sem": URIRef(str(sem))}).graph
    return out


_GROUND_SHAPES = None
_GROUND_ONT = None

# The grounding membrane's shape set (spec 2026-08-10 §5.4). `iladub:GroundedNodeShape` is the
# differentiator itself — "every grounded node must be produced by a promotion decision" — and
# `dec-shapes.ttl` is what makes that decision accountable rather than a bare link. The
# ontology carries `iladub:PromotionDecision rdfs:subClassOf dec:DecisionHolon`, without which
# the dec shapes target nothing.
_GROUND_SHAPE_FILES = ("iladub-shapes.ttl", "dec-shapes.ttl", "etkl-holon-shapes.ttl")
_GROUND_ONT_FILES = ("iladub.ttl", "dec.ttl")


def _build_ground_membrane():
    global _GROUND_SHAPES, _GROUND_ONT
    from rdflib import Graph
    from .etkl.compile import _repo_vocab       # the walk-up locator, not a relative path

    v = _repo_vocab()
    s = Graph()
    for f in _GROUND_SHAPE_FILES:
        s.parse(os.path.join(v, "shapes", f), format="turtle")
    o = Graph()
    for f in _GROUND_ONT_FILES:
        o.parse(os.path.join(v, "ontology", f), format="turtle")
    _GROUND_SHAPES, _GROUND_ONT = s, o


def _validate_grounding(g) -> tuple[bool, str]:
    if _GROUND_SHAPES is None:
        _build_ground_membrane()
    from .etkl import membrane
    # No engine pin (spec 2026-08-13-membrane-parity-design.md §4.3, closing R88). This call
    # used to borrow `compile._DEC_ENGINE` because `ground._emit_grounded` mints BOTH the
    # candidate and the decision as blank nodes (ground.py:90,145) — so EVERY promotion here is
    # a blank-node focus, the one thing rudof raised on. `membrane._payload` now skolemizes, so
    # there is no blank-node focus node left to protect against and this membrane runs on
    # whichever engine the process selected, like every other.
    return membrane.validate(g, _GROUND_SHAPES, _GROUND_ONT)


_IMPLICIT_FLAG = None


def _implicit_flag_query():
    """`vocab/queries/implicit-entity-flag.rq`, prepared once per process."""
    global _IMPLICIT_FLAG
    if _IMPLICIT_FLAG is None:
        from rdflib.plugins.sparql import prepareQuery
        from .etkl.compile import _repo_vocab   # the walk-up locator, as _derive_traversal
        _IMPLICIT_FLAG = prepareQuery(
            Path(_repo_vocab(), "queries", "implicit-entity-flag.rq").read_text(encoding="utf-8"))
    return _IMPLICIT_FLAG


class _NoSplitKeyName:
    """Arm 3's proposer for the cascade calls `ground_document` makes: it proposes nothing, so
    arm 3, if ever reached, quarantines nothing and asserts nothing. `ground_document` takes no
    split-key-name proposer, and the implicit arm replaces arm 3 on exactly the groups it is
    called for (no contract field admits a quarantined-by-no-admissible-field member)."""

    def propose_split_key_name(self, markers, context):
        return []


def _resolve_implicit_entities(graph, out, pass1_markers, pass1_of, contract, terms, shapes,
                               reference, kind_proposer, context) -> int:
    """Flag → resolve → promote per record (implicit-entity resolver Task 6; spec § 5.2, § 5.4,
    § 5.5). Returns how many pass-1 candidates pass 2 promoted.

    §8 classes, per step:
    - FLAG — AXIOM. `implicit-entity-flag.rq` (a SELECT, open world, evidence-positive, no NOT
      EXISTS) lists the captions whose pass-1 candidate carries the no-admissible-field
      quarantine, joined on the caption's own IRI. It runs over `pass1_markers` — the triples
      THIS call's pass 1 wrote for section captions, a subset of `out` — ∪ the compiled graph,
      so a `g` that already holds another call's candidates cannot flag anything here.
      The one step outside the query, keeping a group only when EVERY member was returned, is
      exact set inclusion over the rows in hand (decidable, no constant), the same glue as
      `captiongroup.siblings_isomorphic`; it is holon-scoped to the one group.
    - RESOLVE — Task 5's cascade, `resolve_split_key_name(..., implicit=...)`, writing into `out`.
      The markers ARE the group's labels, so the proposer, O2 and the candidate's surface text all
      read one list.
    - PROMOTE — PROCEDURAL recording. Each admitted member's pass-1 candidates are promoted
      through `ground._emit_grounded` with `cand` = the EXISTING node (no candidate is minted),
      decided by the O1 ∧ O2 rule, and `dec:partOf` the group's decision. The decision
      was made by O1 ∧ O2; this only records it per record."""
    from .etkl.captiongroup import caption_groups, leaf_header_rows
    from .etkl.membrane import suggester_agent
    from .ground import DEC, ILADUB, SH, _emit_grounded, _property_shape
    from .implicitkey_reader import default_proposer
    from .splitkey import _REFERENCE_RULE, ImplicitInputs, resolve_split_key_name

    scope = Graph()
    scope += pass1_markers
    scope += graph
    quarantined: dict = {}
    for r in scope.query(_implicit_flag_query()):
        quarantined.setdefault(str(r.cap), []).append(r.cand)
    if not quarantined:
        return 0
    if kind_proposer is None:
        kind_proposer = default_proposer()

    moved = 0
    for group in caption_groups(graph):
        if not all(cap in quarantined for cap, _label, _table in group.members):
            continue
        labels = [label for _cap, label, _table in group.members]
        # The proposer's context, and part of its recorded question key: the head member's leaf
        # header labels, SORTED — the graph carries no column ordinal (spec § 12), so sorting is
        # what makes the key the same on every compile of one document.
        headers = tuple(sorted(label for _col, label in
                               leaf_header_rows(graph, group.members[0][2])))
        res = resolve_split_key_name(
            labels, contract, terms, _NoSplitKeyName(), out, context or "",
            implicit=ImplicitInputs(group=group, evidence=graph, reference=reference,
                                    kind_proposer=kind_proposer, headers=headers))
        if not res.values:                       # refused, or an arm that names without values
            continue
        group_pd = out.value(res.node[0], ILADUB.wasPromotedBy)
        confidence = float(out.value(group_pd, DEC.confidence))
        rule = suggester_agent(_REFERENCE_RULE)
        field = res.field
        ps = _property_shape(shapes, field.fills_property)
        datatype = shapes.value(ps, SH.datatype) if ps is not None else None
        row_of = dict(res.values)
        for cap, label, _table in group.members:
            for cand in quarantined[cap]:
                subject, concept = pass1_of[cand]
                gn = _emit_grounded(
                    out, concept, subject, contract.target_class, field, URIRef(row_of[label]),
                    cand, rule, confidence,
                    "Caption %r is a member of the caption group at position %s, admitted as a "
                    "whole by O1 (sibling schema-isomorphism) and O2 (the pinned reference) under "
                    "one promotion decision; this record's caption candidate is grounded to the "
                    "member's reference row %s." % (label, group.position, row_of[label]),
                    datatype,
                    "the caption group this candidate belongs to was admitted by O1 and O2 under "
                    "one promotion decision; quarantine is the branch for a member of a group "
                    "either oracle refuses")
                # The per-record decision is PART OF the group's (dec:partOf, dec.ttl: decision →
                # larger decision; both ends are dec:DecisionHolon). Not dec:consideredEvidence,
                # whose range is prov:Entity: a decision is a prov:Activity, and PROV-O makes the
                # two disjoint (the misuse compile.py refuses at its multi_table record).
                out.add((out.value(gn, ILADUB.wasPromotedBy), DEC.partOf, group_pd))
                moved += 1
    return moved


def ground_document(graph, contract, proposer, terms, shapes, g,
                    validate_shapes: bool = False, *,
                    traversal: Traversal | None = None,
                    reference=None, kind_proposer=None) -> FeedResult:
    """Ground a compiled document's record tables against a contract: one subject per row, each
    cell grounded via the shipped ground_concept oracle (unchanged). Populates `g` with grounded
    nodes + promotion decisions + propositions; returns the grounded/proposed tally.

    A contract that declares a cell-value field (`etkl:fieldRole etkl:CellValue`) is read one
    subject per CELL instead: see `table_records`' `per_cell`.

    `validate_shapes=True` puts `g` through the grounding membrane before returning, raising
    `AssertionError` with the report rather than handing back a graph that violates the
    promotion invariant. It defaults to False so every existing positional call site is
    unchanged; the corpus battery and the contracted paths pass it explicitly.

    `traversal`, when given, also derives this call's GroundingPortal and CleanDocumentHolon
    (spec 2026-10-15 § 3.4) into `g`, before the membrane runs. `None` runs no query.

    `reference` (a `unlocode.SeaportReference`; implicit-entity resolver Task 6, spec § 5), when
    given, adds the implicit-entity resolver after pass 1: each section caption's candidate is
    linked to its caption node (`prov:wasDerivedFrom`), the caption groups every member of which
    pass 1 quarantined by the no-admissible-field rule are flagged and disposed by
    `splitkey.resolve_split_key_name`'s implicit arm, and every pass-1 candidate of an admitted
    member is promoted in place — the tally moves it from proposed to grounded. `kind_proposer`
    is the closed-kind proposer (default: `implicitkey_reader.default_proposer()`, recorded
    replay). `reference=None` runs none of it: the call is the one without the keyword.
    """
    from .ground import ROLE_CELL_VALUE, ground_concept, require_role_oracles

    # [[R311]]: a role field must declare an oracle, and the contract and its value shapes first
    # meet HERE. Refused before any record is read.
    require_role_oracles(contract, shapes)

    # Spec 2026-10-12-a-matrix-cell-is-an-observation § 3.3 THE SWITCH. §8: AXIOM — whether a
    # document is read one record per cell is DECLARED by the contract, in the one field whose
    # role is `etkl:CellValue`, and read here. Nothing about the document is inspected to decide
    # it, and a contract that declares no role reads exactly as it did. `etkl:ContractRoleShape`
    # guarantees a role contract has that field, so its presence is the whole test.
    #
    # The role-less call passes NO keyword, so it is the call this function always made: a
    # caller that substitutes a one-argument `table_records` keeps working
    # (`tests/test_concept_feed.py::test_feed_is_load_bearing_red_check` does).
    if any(f.role == ROLE_CELL_VALUE for f in contract.fields):
        records = table_records(graph, per_cell=True)
    else:
        records = table_records(graph)
    # The page's own furniture, read ONCE per document and handed to every proposal (Task 6).
    # It is the same text for every concept of the document, so building it per concept would
    # re-walk the graph 769 times on graincorp for one unchanging string.
    context = _page_context(graph)
    grounded = proposed = 0
    admissible_memo = {}            # [[R249]]: valid for this call's fixed contract/terms/shapes
    # THE TRAVERSAL'S SCOPE (spec 2026-10-15 § 3.3 "Invariant (scope)"): only THIS call's records.
    # With a traversal the call grounds into a fresh graph, merged into `g` afterwards. Sound
    # because `g` is WRITE-ONLY on the grounding path: `ground_concept` touches it only through
    # `_emit_candidate` and `_emit_grounded`, and both only `g.add` (measured 2026-10-15, task-2
    # report seam 1). Not a before/after set difference over `g`: that holds this call's
    # promotions today only because `_emit_candidate`/`_emit_grounded` mint FRESH BNodes per call,
    # so scope would silently ride on an identity choice made for other reasons, and it costs a
    # copy of all of `g`. The fresh graph IS this call's output, whatever its node identities.
    out = Graph() if traversal is not None else g
    # Implicit-entity resolver (Task 6): with a reference, each section caption's concept is
    # grounded into a scratch graph first, so its candidate node — which `ground_concept` does not
    # return — is the one `iladub:CandidateConcept` there (every path of `ground_concept` mints
    # exactly one, through `_emit_candidate`). The scratch is merged into `out` unchanged: `out` is
    # write-only on this path (see THE TRAVERSAL'S SCOPE above), so the triples are today's.
    pass1_markers = Graph() if reference is not None else None
    pass1_of: dict = {}
    for rec in records:
        subject = _record_uri(rec.row_id)
        for concept in rec.concepts:
            if pass1_markers is not None and concept.source is not None:
                scratch = Graph()
                status = ground_concept(concept, contract, subject, proposer, terms, shapes,
                                        scratch, page_context=context,
                                        admissible_memo=admissible_memo)
                cands = list(scratch.subjects(RDF.type, _ILADUB.CandidateConcept))
                if len(cands) != 1:
                    raise AssertionError(
                        f"ground_concept must mint exactly one iladub:CandidateConcept per call "
                        f"(every path goes through _emit_candidate once); it minted {len(cands)} "
                        f"for the caption concept {concept.value!r} from {concept.source}")
                (cand,) = cands
                # The minted link the flag joins on (spec § 12 JOIN-KEY TRAP): the caption node
                # itself, never the region's local name, which repeats across pages.
                scratch.add((cand, PROV.wasDerivedFrom, URIRef(concept.source)))
                pass1_markers += scratch
                out += scratch
                pass1_of[cand] = (subject, concept)
            else:
                status = ground_concept(concept, contract, subject, proposer, terms, shapes, out,
                                        page_context=context, admissible_memo=admissible_memo)
            if status == "grounded":
                grounded += 1
            else:
                proposed += 1
    if pass1_markers is not None:
        moved = _resolve_implicit_entities(graph, out, pass1_markers, pass1_of, contract, terms,
                                           shapes, reference, kind_proposer, context)
        grounded += moved
        proposed -= moved
    if traversal is not None:
        derived = _derive_traversal(out, traversal)
        g += out
        g += derived                # before the membrane, so validate_shapes checks it (§ 3.4)
    if validate_shapes:
        conforms, report = _validate_grounding(g)
        assert conforms, f"grounded graph violates the promotion membrane:\n{report}"
    return FeedResult(len(records), grounded, proposed)
