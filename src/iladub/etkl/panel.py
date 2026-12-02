"""panel — an independent reader's cells, and the glyph join to iladub's asserted cells.

Spec `docs/superpowers/specs/2026-11-30-reader-panel-design.md` (§§ 5.1-5.2, 11, 13.1, 15.2).

Gate classification (CLAUDE.md § 8): PROCEDURAL, and irreducible on both halves.

- `page_glyphs` and `read_page` are raw extraction: a PDF's marks and another parser's objects
  become typed facts. The reader's grid and its cell assignment are ITS rule, re-applied unchanged
  (§ 11.2); nothing here decides what a row or a column is.
- `bijection` and `admitted_cells` are decidable exact computation over numbers and character
  multisets. Neither carries a constant or a tolerance: incompleteness, a tie, or inequality
  refuses, and a refusal is never agreement.

Whether the reader SPLITS or JOINS a block is a derivation (AXIOM) and is not decided here.

One index space: `ReaderTable.cells` and `admitted_cells` both hold indices into
`page_glyphs(page)` — the page's non-whitespace glyphs in pdfplumber's order.
"""
from __future__ import annotations

import warnings
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Iterator, Mapping, Sequence

import numpy as np
import pdfplumber
from rdflib import Graph, URIRef

from .celltype import TAB

Glyph = tuple[str, float, float, float, float]   # char, x0, y0, x1, y1 in PDF user space

NO_PANEL_REASONS = ("no-text-layer", "reader-failed", "no-reader-table",
                    "incomplete-bijection", "overlapping-reader-cells")


@dataclass(frozen=True)
class ReaderTable:
    index: int
    cells: Mapping[tuple[int, int], frozenset[int]]   # (row, col) -> page-glyph indices


@dataclass(frozen=True)
class ReaderPage:
    page: int                        # zero-based, as tab:onPage
    tables: tuple[ReaderTable, ...]
    no_panel: str | None             # None, or one of NO_PANEL_REASONS


def available() -> bool:
    """Is the `panel` extra installed? Answered without importing it."""
    import importlib.util
    try:
        return importlib.util.find_spec("camelot") is not None
    except ValueError:               # sys.modules holds None, or a spec-less module
        return False


def _inked(chars) -> list[dict]:
    """The non-whitespace chars in page order: the one place the glyph index space is defined."""
    return [c for c in chars if c["text"].strip()]


def page_glyphs(page) -> list[Glyph]:
    """A pdfplumber page's non-whitespace glyphs, in PDF user space."""
    return [(c["text"], float(c["x0"]), float(c["y0"]), float(c["x1"]), float(c["y1"]))
            for c in _inked(page.chars)]


def _nearest(a: np.ndarray, b: np.ndarray) -> list[int | None]:
    """For each row of `a`, the one row of `b` at the least Chebyshev distance; None on a tie."""
    out: list[int | None] = []
    for row in a:
        d = np.abs(b - row).max(axis=1)
        hits = np.flatnonzero(d == d.min())
        out.append(int(hits[0]) if len(hits) == 1 else None)
    return out


def bijection(reader: Sequence[Glyph], mine: Sequence[Glyph]) -> dict[int, int] | None:
    """Reader index -> page index: each glyph with the same-character glyph it is MUTUALLY nearest
    to (§ 11.1), or None unless that matching covers both sides. A tie has no nearest glyph, so an
    overprint refuses on either side or on both, in any list order."""
    if len(reader) != len(mine):
        return None
    by_char: tuple[dict, dict] = (defaultdict(list), defaultdict(list))
    for side, glyphs in zip(by_char, (reader, mine)):
        for i, glyph in enumerate(glyphs):
            side[glyph[0]].append(i)
    if by_char[0].keys() != by_char[1].keys():
        return None
    out: dict[int, int] = {}
    for char, rs in by_char[0].items():
        ms = by_char[1][char]
        a = np.array([reader[i][1:] for i in rs], dtype=float)
        b = np.array([mine[i][1:] for i in ms], dtype=float)
        back = _nearest(b, a)
        for k, hit in enumerate(_nearest(a, b)):
            if hit is not None and back[hit] == k:
                out[rs[k]] = ms[hit]
    return out if len(out) == len(reader) else None


def read_page(pdf_path: str, page: int) -> ReaderPage:
    """camelot-stream's cells on one page (zero-based), as page-glyph indices.

    Any failure of the reader, the extra's absence included, is a page with no panel and never an
    aborted compile (§ 15.2 item 13)."""
    try:
        tables, reason = _read(pdf_path, page)
    except Exception:
        tables, reason = (), "reader-failed"
    return ReaderPage(page, tables, reason)


def _read(pdf_path: str, page: int) -> tuple[tuple[ReaderTable, ...], str | None]:
    with pdfplumber.open(pdf_path) as pdf:
        mine = page_glyphs(pdf.pages[page])
    if not mine:
        return (), "no-text-layer"

    import camelot
    from camelot.utils import get_table_index
    from playa.miner import LTChar, LTTextLineVertical

    with warnings.catch_warnings():  # "No tables found" is this function's return, not a warning
        warnings.simplefilter("ignore")
        found = list(camelot.read_pdf(pdf_path, pages=str(page + 1), flavor="stream",
                                      suppress_stdout=True))
    if not found:
        return (), "no-reader-table"

    # A table's textlines are page-wide and shared by every table, so a glyph recurs; its full
    # tuple is its identity. A genuine overprint then falls short of the page's count and refuses.
    ids: dict[Glyph, int] = {}
    placed: list[dict[tuple[int, int], set[int]]] = []
    for table in found:
        cells: dict[tuple[int, int], set[int]] = defaultdict(set)
        for line in sorted(table.textlines, key=lambda tl: (-tl.y0, tl.x0)):
            glyphs = {ids.setdefault((c.get_text(), c.x0, c.y0, c.x1, c.y1), len(ids))
                      for c in _leaves(line, LTChar) if c.get_text().strip()}
            direction = "vertical" if isinstance(line, LTTextLineVertical) else "horizontal"
            with warnings.catch_warnings():  # it warns of a line beside every column
                warnings.simplefilter("ignore")
                indices = get_table_index(table, line, direction)[0]
            for row, col, _text in indices:
                # -1 is camelot's "none": a line in a row's band but beside every column comes
                # back as (row, -1), and camelot's own table does not hold it.
                if min(row, col) >= 0:
                    cells[row, col] |= glyphs
        placed.append(cells)

    to_page = bijection(list(ids), mine)
    if to_page is None:
        return (), "incomplete-bijection"
    for cells in placed:
        claims = Counter(i for glyphs in cells.values() for i in glyphs)
        if any(n > 1 for n in claims.values()):
            return (), "overlapping-reader-cells"
    return tuple(
        ReaderTable(k, {at: frozenset(to_page[i] for i in glyphs) for at, glyphs in cells.items()})
        for k, cells in enumerate(placed)), None


def _leaves(obj, leaf: type) -> Iterator:
    """Every `leaf` instance at or under a layout object."""
    if isinstance(obj, leaf):
        yield obj
    elif hasattr(obj, "__iter__"):
        for child in obj:
            yield from _leaves(child, leaf)


def admitted_cells(graph: Graph, page: int, chars) -> tuple[dict[URIRef, frozenset[int]], int]:
    """The asserted cells of one page whose glyphs re-derive their text exactly, and the count
    refused (§§ 13.1, 14; which cells: § 15.2 item 12).

    `chars` are the pdfplumber page's chars. A cell's glyphs are those whose centre lies in its
    `tab:hasBBox` (closed, page-top coordinates). A cell is refused when their character multiset
    differs from its text, or when another asserted cell's bbox holds one of them — including a
    cell itself refused for its text, since either of the two may be the one misplaced."""
    inked = _inked(chars)
    centres = [((c["x0"] + c["x1"]) / 2.0, (c["top"] + c["bottom"]) / 2.0) for c in inked]
    asserted = {c for p in (TAB.hasCell, TAB.hasDataCell) for c in graph.objects(None, p)
                if (c, TAB.hasBBox, None) in graph
                and any(int(n) == page for n in graph.objects(c, TAB.onPage))}

    held = {c: _held(graph, c, centres) for c in asserted}
    claims = Counter(i for ids in held.values() for i in ids)
    admitted = {
        c: ids for c, ids in held.items()
        if ids
        and Counter("".join("".join(inked[i]["text"].split()) for i in ids)) == _text(graph, c)
        and all(claims[i] == 1 for i in ids)}
    return admitted, len(asserted) - len(admitted)


def _text(graph: Graph, cell) -> Counter:
    """The cell's characters, whitespace stripped; `tab:unshownText` where the text was emptied."""
    text = "".join(str(graph.value(cell, TAB.cellText, default="")).split())
    return Counter(text or "".join(str(graph.value(cell, TAB.unshownText, default="")).split()))


def _held(graph: Graph, cell, centres) -> frozenset[int]:
    """The glyphs whose centre the cell's bbox holds; none for a cell that states no text."""
    if not _text(graph, cell):
        return frozenset()
    box = graph.value(cell, TAB.hasBBox)
    x0, top, x1, bottom = (float(graph.value(box, p)) for p in (TAB.x0, TAB.y0, TAB.x1, TAB.y1))
    return frozenset(i for i, (x, y) in enumerate(centres) if x0 <= x <= x1 and top <= y <= bottom)
