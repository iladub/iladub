"""compile — the closing slice: PDF -> classify -> round-trip -> score + holon.

compile_tables runs the whole loop on one page and returns a CompilationReport
whose score is asserted_cells / (asserted + escalated) over table-candidate
regions. Non-table regions are reported but excluded from the ratio. Residue is
never dropped: every table-candidate region is asserted or escalated in-band.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from decimal import Decimal
from rdflib import Graph, URIRef, RDF

from .geometry import extract_words, text_lines
from .bands import band_text, detect_bands
from .regions import classify, RegionKind, column_of
from .roundtrip import cell_round_trips
from .holon import assert_record_region, escalate_region, emit_ignored_band, TAB

_DOC = URIRef("https://example.org/etkl/doc")


def _tiles_rationale(tiles: bool, n: int, unit: str) -> str:
    """Formats the (tiles, n) pair a region_tiles gate call already produced into a
    diagnostic rationale distinct from the "tiles"/"does_not_tile" chosen label — pure
    formatting of state already computed at the call site, no judgement re-evaluated.

    `unit` names what `n` actually counts at THIS call site — the five assert_*_region
    functions do not all return the same kind of quantity. Four (assert_record_region,
    assert_transposed_region, assert_row_hier_region, assert_matrix_region) increment by
    1 per tab:EntryCell (holon.py:108,168,268,363) — "entries". assert_hier_region
    increments by len(cell.words) per cell (holon.py:482) — its own docstring
    (holon.py:382) calls this the "body-token count", so "body tokens" here, not
    "entries" — a cell with 2 words would otherwise be misreported as 2 entries."""
    return (f"region_tiles {'validated' if tiles else 'rejected'} "
            f"the {n} {unit} asserted into scratch")


# Which OTHER kind each `regions._reason` observation genuinely refutes (final-review C2).
# `_reason` (regions.py:88-98) returns a justification of the CHOSEN kind, NOT a per-option
# refutation, so broadcasting it onto every loser asserted observations the classifier never
# made (measured on apple page 0: 1 of 4 emitted refutations was true). What each observation
# actually says, read off `_reason`:
#   * NON_TABLE          -> "fewer than 2 lines" / "fewer than 2 columns": the band has no
#     table shape at all, which refutes BOTH table kinds.
#   * UNSUPPORTED_TABLE  -> "header has N words but M columns" / "header word 'X' is not
#     aligned 1:1 with column K": a header/column-ALIGNMENT observation, which is exactly what
#     separates the two TABLE kinds. It refutes RECORD_TABLE and says nothing whatever about
#     NON_TABLE (the band is a table either way).
#   * RECORD_TABLE       -> "flat single-level header": a POSITIVE justification of the winner.
#     It refutes nothing, so nothing is emitted — silence is the honest record (§7).
# A kind absent from a tuple carries no dec:rejectedBecause at all: the option is still in the
# dec:optionSpace (it was considered), it simply carries no refutation the reader ever made.
_KIND_REFUTED_BY_REASON = {
    "NON_TABLE": ("RECORD_TABLE", "UNSUPPORTED_TABLE"),
    "UNSUPPORTED_TABLE": ("RECORD_TABLE",),
    "RECORD_TABLE": (),
}


def _kind_refutations(chosen_name: str, reason: str | None) -> dict:
    """`{option name: the observation that genuinely refutes it}` for one kind judgement.

    Pure lookup over `_KIND_REFUTED_BY_REASON` — no judgement is re-evaluated here, and an
    absent reason yields no refutation at all."""
    if not reason:
        return {}
    return {name: reason for name in _KIND_REFUTED_BY_REASON.get(chosen_name, ())}


def _word_column_count(sub) -> int | None:
    """The band's OWN word structure as a column count — its gutter-profile leaf grid.

    Taken on a RULES-FREE copy of the band deliberately: `infer_leaf_grid` short-circuits on
    `_rule_boundaries` (grid.py:113) and would otherwise measure the author's drawn marks
    against themselves, making any comparison with those same marks vacuous. The gutter path
    is the only measure here that is independent of what was drawn.

    None when the band carries no words (`infer_leaf_grid` raises ValueError), which is not a
    refusal — a caller cannot compare against a measure that does not exist.
    """
    from .bands import Band
    from .grid import infer_leaf_grid
    try:
        return infer_leaf_grid(Band(tuple(sub.lines), sub.top, sub.bottom)).ncols
    except ValueError:
        return None


def _build_ruled_band(sub, sub_rules, sub_hrules, page_chars, section_repair=False):
    """Construct the Band for a RULED sub-band. THE SEAM for the no-synthesised-Rule guard:
    tests call this directly, so the guard exercises production code, not a copy (attempt 1's
    guard replicated this logic in its test body and was proven tautological).

    `section_repair` (loop Q Tasks 3-4, default False): False is byte-identical to before this
    parameter existed — the peel below reads grid_lines' default (band-level, MIN/MAX-x)
    interior test, vocab/queries/grid-region.rq, exactly as shipped, and the weld reads
    leading_hrule_box's full-width test exactly as shipped. True switches the repair pair on
    (spec §4.0's 'peel leading non-grid strips + weld the leading header box'): the SAME peel
    call reads the repair-scoped ink-witness variant (grid_lines(..., ink_witness=True) ->
    grid-region-ink.rq, salvaged from reverted b515283), and the SAME weld call falls back to
    the x-extent-free leading-box candidate (geometry.leading_box_y_fallback — Task 2's
    justified candidate rule, see the weld call site below) ONLY when the full-width test
    abstains, which is exactly what a doubled-edge border forces (measured: the CBH shape's
    hrules start strictly inside the border twins, so no hrule is ever full-width).
    Everything else in this function (the enclosed-lines guard, the leading-prefix rule in
    peel_leading_captions) is UNCHANGED, still reading `xs` (every rule x, not the
    ink-interior subset). Only `compile.page_bands` ever passes True, and only for a band
    index the caller's `section_repair_bands` names (loop Q Task 4 wires that from the
    driver's recognized, still-escalated repeat groups) — no other caller of this function is
    affected.

    Flow — every refusal exits to the author-bucketed band, i.e. main's behavior:
      author-bucketed lines -> candidate boundaries (geometry.refine_rule_columns) ->
      provisional grid + header/body split (locates the header region; computed on the
      AUTHOR-bucketed band so confirmation never depends on the candidates it judges) ->
      header-CONFIRMED boundaries (boundary.confirmed_boundaries, the confirm-boundary.rq AXIOM)
      -> re-bucket with author+confirmed and set Band.column_xs.

    sub_rules passes through UNTOUCHED — no Rule is ever synthesised; derived boundaries live
    only in Band.column_xs (the author's marks and the derived list are kept distinct on
    purpose). A single-row band has no header/body split, so nothing is ever confirmable there
    (closes attempt 1's single-row over-split structurally)."""
    from dataclasses import replace as _replace
    from .bands import Band
    from .geometry import refine_rule_columns, rule_aware_lines

    xs = sorted({round(r.x, 2) for r in sub_rules})

    # Loop P peel: full-width strips ABOVE the ruled grid (key headings, notices) are
    # never grid rows — split them off the WORD-based sub band (never rule-re-extracted)
    # BEFORE anything downstream reads sub.lines/sub.top, so they cannot leak into the
    # grid as fabricated all-column header levels. grid_lines is the AXIOM (interior-rule
    # presence, vocab/queries/grid-region.rq); this call site is the PROCEDURAL peel only.
    # Fix round 2 (regression repair): peel scope is a LEADING strip only (spec §3) —
    # peel_leading_captions leaves interior and TRAILING non-grid lines (e.g. a
    # below-grid total row) untouched in the band, main's byte-identical behavior. It
    # ALSO requires the leading run to be ENCLOSED by some rule's y-extent (measured:
    # "leading-only" alone still swallowed a floating merged-header row with no rule
    # near it, e.g. "Voyage" — see gridregion.peel_leading_captions's docstring).
    from .gridregion import grid_lines as _grid_lines, enclosed_lines as _enclosed_lines, \
        peel_leading_captions
    gset = _grid_lines(sub, sub_rules, ink_witness=section_repair)
    enclosed = _enclosed_lines(sub, sub_rules)
    caption_lines, kept_lines = peel_leading_captions(sub.lines, gset, enclosed)
    if caption_lines:
        sub = _replace(sub, lines=kept_lines, top=kept_lines[0].top)

    band_chars = [c for c in page_chars if c.top >= sub.top - 0.5 and c.bottom <= sub.bottom + 0.5]
    # R225 arm B — the author's marks may re-bucket this band only when they RESOLVE AT LEAST
    # AS FINELY as the band's own word structure. `xs` of length 2 is an outer BOX, not a set of
    # separators (`grid._rule_boundaries` already refuses exactly that shape for the leaf grid,
    # "a frame is not a grid"), and re-bucketing on it can only FUSE, never split — contradicting
    # this function's own docstring. Measured: 41 border-only bands corpus-wide lose every column.
    # The comparison is ORDINAL, not a threshold, and carries no tuned constant — it is the
    # shape `derive_data_grid` once selected its column universe with ("decoration wins only
    # when it resolves at least as finely as alignment"), applied at the one site that never
    # consulted it. THAT SELECTION WAS RETIRED 2026-09-17, when the decoration universe was
    # refused blanket (R238/R239), so this site is now the only place the shape survives —
    # which is why it is stated here rather than cited.
    #
    # PLACEMENT (corrected 2026-09-14, spec § 1e). An earlier draft refused here and returned,
    # which skipped `refine_rule_columns` below entirely — and that refinement IS [[R13]]'s
    # closure, the confirmed-boundary path that recovers columns in exactly the case where the
    # author's rules are COARSER than the columns. Refusing before it disabled the repair
    # instead of extending it (measured: a fixture's 4 recovered columns collapsed to 2).
    # So an under-resolving band is NOT returned here: it falls through with `relines` empty
    # and is judged again below, against the DERIVED boundaries, which is the comparison
    # `grid._rule_boundaries` itself makes (it prefers `band.column_xs` over the raw marks).
    #
    # THE COUNT IS NECESSARY, NOT SUFFICIENT (box-split Task 3b, spec 2026-09-28 § 8). The count
    # is a proxy for "can only fuse", and cbh T1 refuted it: a header word lying wholly beside
    # the body numbers of its own ruled cell adds a gutter the count reads as a column, though no
    # line has two words that gutter separates. So the refusal now also requires an exact FUSION
    # WITNESS (`fusion.fusion_witness`, the rebucket-fuses.rq AXIOM): a cell the accept path
    # would SHIP whose extent holds a point no word of the band covers. It is read off the lines
    # themselves, never a model of them (§ 8.6: the author-interval model of § 8.2 missed edge
    # columns extended to the ink and dividers dropped per row by R154). The lines judged are
    # the LAST cell-forming stage before this band can be returned: the re-bucket AND the weld
    # below, which re-assigns the welded rows' cells by centre over the author rules and so can
    # itself join ink side by side (Task 3b re-review N1: an extended left-edge cell dropped into
    # the last column). Hence the weld runs first, then the witness. Where no witness exists,
    # re-bucketing joins nothing the band's layout separates, and the refusal was never
    # justified; the band is then built from the SAME lines the witness judged. The witness
    # runs only when the count refuses (`and` short-circuits); the re-bucket and the weld are
    # pure and computed exactly as before, so every band the count accepts is untouched. The
    # post-refinement site below is NOT changed: it refused nothing in the spec's census (§ 8.2).
    from .fusion import fusion_witness
    _word_cols = _word_column_count(sub)
    # The page the band's ink is on: its own words carry it (`extract_words` stamps every Word).
    # Passed, never defaulted -- a defaulted 0 put pages 1+ of graincorp-stem on page 0 in the
    # graph (reader-panel spec § 13, M7).
    page = sub.lines[0].words[0].page
    relines = rule_aware_lines(band_chars, xs, page=page) if len(xs) >= 2 else []
    if relines:
        from .geometry import weld_hrule_boxes
        # Loop Q Task 4 — the WELD half of the §4.0 repair ("peel leading non-grid strips
        # + weld the leading header box"). A doubled-edge border defeats leading_hrule_box's
        # full-width test (the hrules start strictly inside the border twins, measured on
        # the CBH shape), so under section_repair ONLY, when that test abstains, the weld
        # reads sectiongraph's x-extent-free candidate instead (geometry.
        # leading_box_y_fallback — same §8 posture: a PROCEDURAL candidate whose disposal
        # is the region membrane the pass-2 re-read must still pass; a wrong candidate
        # welds a wrong header row, which the tiling shapes then refuse — escalation, never
        # a false assertion). The default path passes box=None: byte-identical to shipped.
        weld_box = None
        if section_repair:
            from .geometry import leading_hrule_box, leading_box_y_fallback
            if leading_hrule_box(sub_hrules, xs) is None:
                weld_box = leading_box_y_fallback(sub_hrules)
        relines = weld_hrule_boxes(relines, sub_hrules, xs, box=weld_box)
    _under_resolved = (_word_cols is not None and len(xs) >= 2
                       and len(xs) - 1 < _word_cols
                       and fusion_witness(sub.lines, relines))
    if _under_resolved:
        relines = []
    # The word-based band is the fallback AND, for an under-resolved band, the evidence the
    # refinement below is judged on: the rule-re-bucketed band is fused there (one column), so
    # `recover_leaf_grid` would measure the fusion rather than the band and refuse at `ncols < 2`
    # before any candidate could be confirmed.
    word_band = _replace(sub, rules=sub_rules, hrules=sub_hrules, captions=caption_lines)
    if not relines and not _under_resolved:
        return word_band
    band = (Band(tuple(relines), sub.top, sub.bottom, sub_rules, sub_hrules,
                 captions=caption_lines) if relines else word_band)

    candidates = [x for x in refine_rule_columns(band_chars, xs) if x not in xs]
    if not candidates:
        return band
    from .cells import recover_leaf_grid
    from .headers import header_body_split
    try:
        grid = recover_leaf_grid(band)
    except ValueError:
        # verified: recover_leaf_grid's only fallible path is infer_leaf_grid, which raises
        # ValueError ONLY ("band has no words") — nothing else escapes here. That matters
        # because recover_leaf_grid/header_body_split now run earlier in the pipeline than on
        # main (main never called them from this seam); if either ever raised a DIFFERENT
        # exception type it would propagate up and abort the whole compile, where main had
        # not yet touched these functions at this point and so could not have aborted here.
        return band
    if grid.ncols < 2:
        return band
    split = header_body_split(band, grid)
    if split is None or not (1 <= split < len(band.lines)):
        return band                        # no header region -> nothing can be confirmed
    body_top = band.lines[split].top
    # verified invariant (do not "fix" this into a tolerance): Line.top is the MIN ink-char top
    # over the chars on that line, so every ink char belonging to a line at or below the split
    # has a center strictly greater than body_top — a body char can NEVER leak into the header
    # evidence via this midpoint filter. Checked on both measured documents: the filter selected
    # exactly the chars of band.lines[:split], 12/12 and 262/262.
    header_glyphs = [c for c in band_chars
                     if c.text.strip() and (c.top + c.bottom) / 2.0 < body_top]
    from .boundary import confirmed_boundaries
    triples = []
    for bx in candidates:
        lo = max(x for x in xs if x < bx)
        hi = min(x for x in xs if x > bx)
        triples.append((bx, lo, hi))
    confirmed = confirmed_boundaries(header_glyphs, triples)
    if not confirmed:
        return band
    col_xs = sorted(set(xs) | confirmed)
    # THE RESOLUTION TEST, applied to the DERIVED boundaries rather than the raw marks. A band
    # whose author-drawn rules under-resolve may still be re-bucketed once refinement has
    # recovered the interior boundaries the author left out — that is R13's case and it must
    # keep working. It is refused only if even the refined set still resolves more coarsely than
    # the band's own word structure, because re-bucketing on that can still only fuse.
    if _word_cols is not None and len(col_xs) - 1 < _word_cols:
        return band
    relines2 = rule_aware_lines(band_chars, col_xs, page=page)
    if not relines2:
        return band
    return Band(tuple(relines2), sub.top, sub.bottom, sub_rules, sub_hrules, tuple(col_xs),
               captions=caption_lines)


def _emit_band_captions(graph, table_uri, band):
    """Loop P §5/§7 carry: one tab:RegionCaption per peeled strip line. captionRow is
    the line's index within the ORIGINAL band (captions precede the grid, so their
    order is their index).

    ALSO typed tab:SectionCaption (fix round, 2026-08-04, stem-pollution close): this is
    THE emitter for a peeled leading strip above a grid — the only kind of caption a
    section repair (or the ordinary leading-peel this function has always served) ever
    produces — and feed.py now reads ONLY tab:SectionCaption as candidate-key evidence.
    Loop C's row-role reading-furniture captions (rowrole.emit_reading_evidence, a
    print-timestamp/title line inside a header region) are a DIFFERENT emitter and stay
    tab:RegionCaption only — untouched by this change, never a candidate key.

    A box band's TITLE-BAR lines (box-split spec § 1, 2026-09-30) are the one exception inside
    this emitter. They are typed `tab:RegionCaption` only, because a table's title is not a
    section key. The band says which lines they are (`Band.title_captions`, set by
    `boxsplit._box_band`), and every other caption on every band keeps both types. PROCEDURAL:
    emission of a fact the band already carries; it judges nothing about the page."""
    from rdflib import Literal, RDF, URIRef
    from rdflib.namespace import XSD
    titles = getattr(band, "title_captions", ()) or ()
    for k, ln in enumerate(getattr(band, "captions", ()) or ()):
        cap = URIRef("%s-bandcap%d" % (table_uri, k))
        graph.add((cap, RDF.type, TAB.RegionCaption))
        if ln not in titles:
            graph.add((cap, RDF.type, TAB.SectionCaption))
        graph.add((cap, TAB.captionText, Literal(" ".join(w.text for w in ln.words))))
        graph.add((cap, TAB.captionRow, Literal(k, datatype=XSD.integer)))
        graph.add((table_uri, TAB.hasCaption, cap))


def _emit_unit_markers(graph, table_uri, band, boundaries):
    """Spec 2026-08-05 §4 carry: one tab:UnitMarker per absorbed currency-marker
    column, attached to the SURVIVING neighbor column's URI (resolved against the
    FINAL grid boundaries via the carried neighbor_x). Provenance rides
    tab:markerRegion -> tab:BBox — deliberately NOT tab:hasBBox, whose rdfs:domain
    would type the marker as tab:Cell and trip WrappedCellShape at the gate (R19).
    STILL LIVE, and [[R182]] is the case that proves it. That loop measured the
    MEMBRANE (subclass-only closure, no domain/range typing) and concluded the hazard
    was dead; it then emitted tab:hasBBox on a tab:HeaderSourceCell and the closure
    differential (tests/etkl/test_closure_equiv.py, membrane.rdfs_closure's owlrl leg)
    refused 26 nodes the membrane admitted. The membrane is not the only consumer of
    full RDFS closure in this repo. Do not collapse this property into tab:hasBBox.

    `boundaries=None` (fix round 1, transposed branch ONLY): assert_transposed_region
    mints its `{table_uri}-c{k}` leaf-column URIs keyed by PHYSICAL ROW index (the axis
    flip — logical column k <- physical row k), while column_of(neighbor_x, boundaries)
    would resolve a PHYSICAL COLUMN index — a different axis entirely. Reusing that index
    against the flipped leaf columns would attach the marker to a coincidentally-numbered,
    semantically unrelated column: a false claim the evidence does not support. Rather
    than assert a mapping across an axis the flip does not preserve, a caller passing
    boundaries=None gets the marker attached to the TABLE itself instead — still carries
    the ink (CLAUDE.md §5: context is carried, not discarded), makes no column claim.
    Unmeasured shape: no document seen so far exhibits a marker column in a transposed
    table."""
    from rdflib import Literal, RDF, URIRef
    for k, (sym, neighbor_x, regions) in enumerate(getattr(band, "unit_markers", ()) or ()):
        um = URIRef("%s-um%d" % (table_uri, k))
        graph.add((um, RDF.type, TAB.UnitMarker))
        graph.add((um, TAB.markerSymbol, Literal(sym)))
        for j, (x0, top, x1, bottom) in enumerate(regions):
            bb = URIRef("%s-um%d-r%d" % (table_uri, k, j))
            graph.add((bb, RDF.type, TAB.BBox))
            graph.add((bb, TAB.x0, Literal(Decimal(str(round(x0, 2))))))
            graph.add((bb, TAB.y0, Literal(Decimal(str(round(top, 2))))))
            graph.add((bb, TAB.x1, Literal(Decimal(str(round(x1, 2))))))
            graph.add((bb, TAB.y1, Literal(Decimal(str(round(bottom, 2))))))
            graph.add((um, TAB.markerRegion, bb))
        if boundaries is None:
            graph.add((table_uri, TAB.hasUnitMarker, um))
        else:
            col = column_of(neighbor_x, boundaries)
            graph.add((URIRef("%s-c%d" % (table_uri, col)), TAB.hasUnitMarker, um))


def _marker_word_count(band) -> int:
    """Final-review fix (C1): one accounted word per carried glyph region — the same
    unit an asserted branch counts (len(cell.words)). Used to restore token-accounting
    parity on an escalation/ignored path, where the marker ink is carried into the
    graph (via _emit_unit_markers, attached to the region/table node) but was never
    part of a Cell the round-trip accounting already counts."""
    return sum(len(m[2]) for m in getattr(band, "unit_markers", ()) or ())


def _book_recovered_ink(band, booked, recovered_extents) -> tuple[int, int]:
    """R176: the band ink an assert branch's own arithmetic did not count, split in two.

    Returns `(asserted_delta, escalated_delta)` for every word of `band` that is not in
    `booked` — asserted when some structure the branch CARRIED into the graph holds it,
    escalated when nothing does.

    WHY THIS EXISTS. Four assert branches book a SUBSET of their band — the data cells — while
    every escalate branch books all of it. Measured over the corpus before this function existed:
    an asserted band booked 89.4% of its ink (262 of 2482 words, 17 of 24 bands), an escalated
    band 100%. So the score's denominator was a property of the VERDICT rather than of the page,
    and `score` was not comparable between two readings of one page. See
    `docs/superpowers/specs/2026-09-07-the-denominator-that-moves-design.md` § 1.1 and
    `scripts/unbooked_ink_census.py`, which re-measures it.

    § 8 CLASSIFICATION — AXIOM in form. A word is booked `asserted` only when supporting
    structure is PRESENT; nothing is inferred from absence, and unsupported ink defaults to the
    conservative side. Monotonic: carrying more structure can only move ink from `escalated` to
    `asserted`. It is not lowered to SPARQL because the evidence — the band's individual words —
    is not in RDF and has no consumer that would want it there; serialising every word to
    evaluate a predicate with zero degrees of freedom buys nothing. The summation itself is
    PROCEDURAL (decidable exact arithmetic), like the accumulators it feeds.

    NO TOLERANCE, and that is structural rather than lucky. `recovered_extents` are
    `(x0, top, x1, bottom)` read off the objects the branch emitted — never off the graph, where
    `holon.py` rounds them to 2 dp. A `Cell`'s extent is min/max over its own words and a
    `ColHeaderNode`/row-header node is built from a single word (`matrix.py:101-103`), so a word
    a structure carried lies inside it EXACTLY, and a word no structure carried lies outside every
    one of them. There is no epsilon to tune and none is needed.
    """
    boxes = tuple(recovered_extents)
    a = e = 0
    for ln in band.lines:
        for w in ln.words:
            if w in booked:
                continue
            if any(x0 <= w.x0 and w.x1 <= x1 and y0 <= w.top and w.bottom <= y1
                   for (x0, y0, x1, y1) in boxes):
                a += 1
            else:
                e += 1
    return a, e



def _book_hier_band(band, n, header_extents) -> tuple[int, int]:
    """The `#htable` assert branches' booking: body tokens `n`, plus the header ink the same
    `assert_hier_region` call CARRIED, asserted; the rest of the band escalated.

    Until 2026-09-27 these branches booked `max(0, tokens - n)` escalated, so a header the reading
    had derived, emitted and tiled was counted as unread -- all of cbh's escalated ink, and all but
    one or three words of graincorp-stem's and who's
    (`docs/superpowers/2026-09-27-cbh-boxhead-is-bookkeeping-evidence.md`). The header words are
    counted with R176's `_book_recovered_ink` against the emitted nodes' own boxes, with nothing
    pre-booked: a header node's box is min/max over its own words, so it holds no body word and
    the count is exact. Totals are unchanged -- ink only moves from `escalated` to `asserted`.
    """
    tokens = sum(len(ln.words) for ln in band.lines)
    carried, _ = _book_recovered_ink(band, frozenset(), header_extents)
    return n + carried, max(0, tokens - n - carried)


def _header_lines_decision(region, pdf_path: str, page_number: int,
                           brec) -> tuple[int, "URIRef | None"]:
    """The RECORD path's header-lines ask (box-split spec § 10.3.4): `(header_lines, absent_by)`
    for `assert_record_region`.

    The caller asks only for a region `classify` built — never for a donation — and this function
    applies, in order:
      1. `row-zero-differs.rq` (`rowzero.row_zero_differs`, AXIOM, one-way). A witness means the
         region is not asked: the ruling's refusal of a `0`, applied before the question.
      2. `headerlines.ask_header_lines` with `headerlines.default_reader()` (NEURAL — the reader
         proposes). None — no reader, no recording, a raise, an answer outside `0..nlines` — is
         no claim: nothing is recorded and today's positional header stands.
      3. An answer is recorded as ONE `header_lines` decision, `no_boxhead` for `0` and `boxhead`
         otherwise, before the caller emits, because `absent_by` is that decision. An answer
         above 1 is returned as it is, and the caller ESCALATES the region: the record path
         carries one header level, so asserting lines 2..k as entries would assert what this
         reader called header (revises § 10.6; `2026-10-05-r293-p6-adopts.md` § 2.4).

    Every module is looked up at call time, so a test's patch reaches it (the `_donation.offer`
    late binding). No `evidence=` is passed: the decision points at no table or cell, so
    `document._band_reading_subgraph` (outgoing edges from the log) never walks into a table
    (measured: `docs/superpowers/2026-09-28-box-split-evidence.md` § 4.9; § 4.6, corpus).

    Gate classification (CLAUDE.md § 8, spec § 10.4): PROCEDURAL — the ask gate. It applies the
    oracle's verdict and the reader's answer and decides nothing itself: no Python here reads
    header-vs-data, and there is no constant. Irreducible to AXIOM because it sequences a query,
    a reader and a recorder that live outside any one graph."""
    from . import headerlines as _hl
    from . import rowzero as _rz
    if _rz.row_zero_differs(region, pdf_path, page_number):
        return 1, None
    reading = _hl.ask_header_lines(region, pdf_path, page_number, _hl.default_reader())
    if reading is None:
        return 1, None
    k = reading.header_lines
    chosen = "no_boxhead" if k == 0 else "boxhead"
    beyond = (" (more header lines than the record path carries: the region is escalated)"
              if k > 1 else "")
    d = brec.record(
        "header_lines", ["boxhead", "no_boxhead"], chosen,
        f"the reader counted {k} leading header line(s) of {len(region.band.lines)}{beyond}; "
        f"its note: {reading.note}; row-zero-differs.rq found no witness that row 0 differs from "
        f"the body of its column (one-way: that silence refutes nothing)")
    return (0, d) if k == 0 else (k, None)


def page_bands(pdf_path: str, page_number: int = 0,
               section_repair_bands: frozenset[int] | None = None):
    """The page's bands, exactly as compile_tables reads them (band i here IS band i there).

    THE SEAM for loop M's document driver: continuation recognition must read the SAME bands the
    compile reads, or the recognized band and the compiled table are two different things and the
    chain links the wrong URIs. Extracted verbatim from compile_tables (which now calls it), so
    there is one band-construction path, not a copy that can drift.

    BAND-INDEX ENUMERATION (loop Q Task 3, stated precisely since this is the load-bearing
    contract for `section_repair_bands`): the index at which a band ends up in the `bands` list
    THIS function returns is `len(bands)` at the moment of its append below — i.e. its final
    position in append order, for a RULED band exactly as much as an unruled one (every sub-band
    consumes one index, ruled or not). `compile_tables` calls `page_bands` and then enumerates
    that SAME returned list unchanged (`for idx, band in enumerate(bands)`), so an index in
    `section_repair_bands` names the identical band both here (feeding `_build_ruled_band`'s
    `section_repair` flag) and in the driver's per-band verdict/report — there is exactly one
    band-construction path and exactly one indexing scheme, never two that could drift apart.
    `section_repair_bands=None` (the default) is falsy for every index, so every band builds with
    `section_repair=False` — byte-identical to before this parameter existed.

    WHAT AN INDEX NAMES, since R165 (the run is one band): a band, OR A MERGED RUN OF BANDS.
    Where band-run.rq proposes a contiguous run of ruled bands as one table and
    `merged_run_admissible` (the existing tiling membrane) accepts it, the run's bands are
    REPLACED by their merge, at the run's first index. Later indices therefore shift down by
    `last - first`, and the bands the run absorbed no longer have an index of their own. Three
    other modules are written against this docstring, so read that literally: an index is still
    a position in the list THIS function returns and still names the identical band in
    `compile_tables`' `for idx, band in enumerate(bands)` — but it may now name a band no single
    `segment` call produced. When the membrane REFUSES a proposal (the case on 12 of the corpus's
    14 candidate runs) the list is exactly what it was before this paragraph existed.

    `section_repair_bands` indexes the UNREPAIRED list — the one built above, before any merge —
    which is invariant M1 (spec 2026-09-04-the-run-is-one-band-design.md § 3.1): the partition
    must not depend on the repair set, or two callers passing different repair sets would be
    talking about two different index spaces.

    Disambiguation (review round 1, minor): "the driver's per-band verdict/report" above means
    THIS function's own caller, `compile_tables`'s per-PAGE loop (`for idx, band in
    enumerate(bands)`) — NOT `document.py`'s multi-PAGE driver, which enumerates pages, not
    bands, and (loop Q Task 4) will compute a fresh `section_repair_bands` per page from
    `sectiongraph.section_candidates` before calling `compile_tables` again for that page's
    pass-2 read. The index space this docstring pins is always page-local.
    """
    from .geometry import extract_rules, extract_chars, extract_hrules
    from dataclasses import replace as _replace
    from .segment import segment
    from .trailing import cut_trailing_notes
    words = extract_words(pdf_path, page_number)
    page_rules = extract_rules(pdf_path, page_number)
    page_hrules = extract_hrules(pdf_path, page_number)
    page_chars = extract_chars(pdf_path, page_number) if page_rules else []
    raw_bands = detect_bands(text_lines(words))
    bands = []
    # Per index, the (sub, sub_rules, sub_hrules, chars) a RULED band was built from, or None for
    # an unruled one (and for a box band, spec 2026-09-28-box-split-design.md § 3.6). Kept so a
    # named band can be REBUILT with section_repair=True after the run
    # partition has been decided on the unrepaired list — that is invariant M1, and it costs
    # exactly +1 _build_ruled_band per named band: the page's extract_*/detect_bands/segment
    # machinery still runs once.
    specs: list[tuple | None] = []

    def _build_sub(sub, keep=None):
        # PROCEDURAL (CLAUDE.md § 8): construction only. It filters page marks by exact interval
        # overlap and calls the unchanged builders; it decides no table question of its own.
        # One sub-band -> (its Band, its specs entry). The per-sub-band body this loop always had,
        # factored out UNCHANGED so the box split's residue (boxsplit.split_band, I-3d) runs the
        # identical code rather than a copy of it. `keep` (the residue's scope, split_band) admits
        # only the rules, horizontals and glyphs outside every box band's regions; None — every
        # band the split does not touch — reads the page's own lists, exactly as before.
        rules, hrules, chars = page_rules, page_hrules, page_chars
        if keep is not None:
            rules = [r for r in page_rules if keep(r)]
            hrules = [h for h in page_hrules if keep(h)]
            chars = [c for c in page_chars if keep(c)]
        sub_rules = tuple(r for r in rules if r.top <= sub.bottom and r.bottom >= sub.top)
        sub_hrules = tuple(h for h in hrules if sub.top <= h.y <= sub.bottom)
        if not sub_rules:
            return (_replace(sub, hrules=sub_hrules) if sub_hrules else sub), None
        # RULED band: re-extract cells by the ruled columns (splits pdfplumber-merged blobs at
        # the author's exact boundaries) — else keep pdfplumber's words. Candidate boundaries
        # become columns only when the header confirms them (_build_ruled_band, the seam).
        return (_build_ruled_band(sub, sub_rules, sub_hrules, chars, section_repair=False),
                (sub, sub_rules, sub_hrules, chars))

    # BOX SPLIT (spec 2026-09-28-box-split-design.md § 3.1-3.6): a raw band holding two or more
    # of the author's closed ruled boxes is split before `segment` ever sees it. `bands_to_split`
    # is the AXIOM decision over THIS `raw_bands` list (R2: its keys are indices into it) and the
    # boxes exactly as `page_boxes` returns them; a band it does not select takes the unchanged
    # path below (I-3f). Box bands carry the spec None (§ 3.6): `section_repair_bands` naming one
    # rebuilds nothing. Looked up on the module so a test can disable the split outright.
    from . import boxsplit as _boxsplit
    from .boxes import page_boxes
    to_split = _boxsplit.bands_to_split(raw_bands, page_boxes(pdf_path, page_number))
    if to_split and not page_chars:
        page_chars = extract_chars(pdf_path, page_number)   # a box band is built from glyphs
    for i, band in enumerate(raw_bands):
        if i in to_split:
            built = _boxsplit.split_band(band, to_split[i], page_chars, pdf_path, page_number,
                                         build_sub=_build_sub)
        else:
            # The notes below a table's last row get a band of their own (trailing.py,
            # 2026-09-19): set at the row pitch they fuse with the row above them, and their
            # full-width ink closes that row's gutters. The page datagrid's verdicts decide
            # which lines they are.
            built = [_build_sub(sub)
                     for sub in cut_trailing_notes(segment(band), pdf_path, page_number)]
        for b, spec in built:
            bands.append(b)
            specs.append(spec)
    from .unitmarker import absorb_unit_markers
    bands = [absorb_unit_markers(b) for b in bands]

    # PROPOSE (AXIOM, open world) then DISPOSE (the existing closed-world tiling membrane).
    # Both read the UNREPAIRED list: M1 says the partition is a pure function of the build with
    # section_repair=False, for every value of section_repair_bands. `merged_run_admissible` is
    # looked up as a module global on purpose — that late binding is O5's only patch point.
    from .sectiongraph import merge_run_candidates
    accepted = [(first, last) for first, last in merge_run_candidates(bands)
                if merged_run_admissible(merge_bands(bands, first, last),
                                         first, last, page_number)]

    # Only NOW is the repair flag applied, to the constituent bands WITHIN the fixed partition.
    if section_repair_bands:
        for idx in sorted(section_repair_bands):
            if 0 <= idx < len(specs) and specs[idx] is not None:
                # The glyphs the band was first built from, so a scoped residue (box split) is
                # rebuilt from its own scope; every other band carries `page_chars` itself.
                sub, sub_rules, sub_hrules, sub_chars = specs[idx]
                bands[idx] = absorb_unit_markers(
                    _build_ruled_band(sub, sub_rules, sub_hrules, sub_chars,
                                      section_repair=True))

    # Splice DESCENDING by first, so an earlier run's indices are not invalidated mid-splice.
    for first, last in sorted(accepted, reverse=True):
        bands[first:last + 1] = [merge_bands(bands, first, last)]

    # R213 — ink the page does not show. LAST, on the FINAL partition, because the disposal
    # answers in (row, col) of the band's own grid and a run-merge renumbers every row. One ask
    # per gridded region, disposed by the three refusals in `unshownink.dispose`.
    #
    # Gated exactly as `propose.baml_proposer_available` gates every other NEURAL worker, so the
    # corpus battery, the instruments and CI stay offline and deterministic. With the gate off
    # this loop assigns nothing, Band.unshown stays () on every band, and the whole carriage is
    # the identity — which is what makes O3's six-document null hold by construction rather than
    # by prediction (and therefore a WEAKER control than § 5 assumed; the plan says to report it
    # as such).
    from .unshownink import baml_reader_available
    if baml_reader_available():
        from .regions import classify as _classify
        from .unshownink import BamlRegionReader, CachingRegionReader, region_unshown
        # One ask per distinct crop, not per call site: `page_bands` runs twice per
        # `compile_document` and three times on a section-repaired page (measured 2026-09-18 —
        # bfs, 18 calls for 7 pages), and every pass re-asked the reader about every region.
        # R255/R256. The cache is process-wide and keyed on the crop's content, so a new
        # `BamlRegionReader` per pass still hits it.
        reader = CachingRegionReader(BamlRegionReader())
        for i, band in enumerate(bands):
            reg = _classify(band)
            if reg.grid is None:
                continue
            # `spanned` IS NOT SUPPLIED, AND THE READER NOW ANSWERS IT INSTEAD (2026-09-18).
            # What follows is the state this call site shipped in, kept because it is the
            # measurement that motivated the repair; the last paragraph says what changed.
            # § 8.7's refusal 3 is scoped to text-layer-empty positions NOT inside a spanning
            # cell's extent, because a reader who reads a span as occupied is reading correctly.
            # Nothing in the pipeline can hand that set over today: the span reading R211 built
            # is a HEADER reading, and gcap's confounder is a body-column year label spanning
            # rows. With no scope the refusal demands the reader report the 25 positions the
            # prompt tells it are covered, so it refuses gcap band 3 outright — a live O2 run
            # returns 110 addresses, and `dispose` types 0. Fail-closed and correct: no claim,
            # never a false one. But it means this wiring types NOTHING end-to-end until the
            # spanned set exists, which is why it stays behind the gate. Raised as a residue.
            #
            # REPAIRED 2026-09-18. The set is not computable here — a merged cell's coverage is
            # DRAWN, not written, and its label's word box is small — so it is asked, per
            # CLAUDE.md § "One geometric attempt, then NEURAL": `ReadEmptyCells` returns
            # `covered_cells` beside `empty_cells`, and `unshownink.dispose`'s refusal 3 accepts
            # a text-layer-empty position accounted for in either. A live-shaped answer now types
            # all 110 on gcap band 3, pinned by
            # `tests/etkl/test_unshown_ink.py::test_the_answer_a_LIVE_reader_actually_gives_now_reaches_the_graph`.
            # `spanned` stays a caller argument: supplying it narrows what the reader must
            # account for, and nothing here supplies it yet.
            found = region_unshown(pdf_path, page_number, band, reg.grid, reader)
            if found:
                bands[i] = _replace(band, unshown=tuple(sorted(found)))
    return bands


def merge_bands(bands, first: int, last: int):
    """The run `bands[first..last]` as one `Band`. Lines in document order; top/bottom the run's
    extent; rules/hrules/captions/unit_markers concatenated. `column_xs` is taken from the first
    band in the run that carries any — NOT unioned: `column_xs` is a boundary vector, and mixing
    two vectors would invent boundaries no band derived.

    Promoted verbatim from scripts/one_band_matrix_spike.py (R165), which now imports it: a
    second copy of the constructor is exactly the drift `page_bands`' own docstring exists to
    prevent, and the script is committed evidence whose output must stay reproducible.

    It covers TEN of `Band`'s eleven fields (`title_captions`, 2026-09-30, is concatenated
    like `captions`, of which it is a subset: a title stays a title inside a run). The
    eleventh, `frame`, is dropped BY DESIGN (box-split
    spec § 9.3): a run that swallows a box band is not a box band, so it meets the multi-table
    gate exactly as before. Any further field would be silently defaulted here and nothing else in
    the suite would notice, which is why tests/etkl/test_band_runs.py pins the count -- and R213's
    `unshown` is the case that proves the pin works: it was added to `Band` and missed here, and
    only that test said so.

    `unshown` is the one field that cannot be concatenated, because it is ADDRESSED. Its members
    are (row, col) in the band's OWN row space, and a run renumbers rows -- band `first+1`'s row
    0 becomes row `len(bands[first].lines)` of the merge. Each constituent's addresses are
    therefore OFFSET by the lines that precede it. Exact integer arithmetic over a count, with no
    tolerance and nothing to tune.

    In the shipped flow this is always the identity: `page_bands` attaches `unshown` AFTER the
    splice, on the final partition, precisely so no address is ever expressed in a row space that
    a later merge will renumber. The offset is here for the callers that do not go through
    `page_bands` -- scripts/one_band_matrix_spike.py imports this constructor -- because a field
    silently dropped is the defect this docstring already warns about."""
    from .bands import Band
    run = bands[first:last + 1]
    lines = tuple(ln for b in run for ln in b.lines)
    col_xs = next((b.column_xs for b in run if b.column_xs), ())
    unshown, row0 = [], 0
    for b in run:
        unshown.extend((row0 + r, c) for r, c in b.unshown)
        row0 += len(b.lines)
    return Band(
        lines=lines,
        top=min(b.top for b in run),
        bottom=max(b.bottom for b in run),
        rules=tuple(r for b in run for r in b.rules),
        hrules=tuple(h for b in run for h in b.hrules),
        column_xs=col_xs,
        captions=tuple(c for b in run for c in b.captions),
        title_captions=tuple(c for b in run for c in b.title_captions),
        unit_markers=tuple(m for b in run for m in b.unit_markers),
        unshown=tuple(sorted(unshown)),
    )



# The scratch document a run PROPOSAL is offered against. It is a placeholder and never
# reaches any graph that survives: MEASURED 2026-09-04 over all 14 corpus runs against three
# unrelated (doc, fragment) pairs, 0 verdicts differ — no stage of the disposal chain reads
# either URI. That is why merged_run_admissible does not take a doc URI.
_RUN_PROPOSAL_DOC = URIRef("urn:iladub:run-proposal")


def merged_run_admissible(merged, first: int, last: int, page_number: int) -> bool:
    """Does the existing tiling membrane accept the merged run `first..last` as ONE table?

    THE WHOLE OF D2 (spec § 2), and deliberately a single named module-level function
    rather than four inlined stages. It offers `merged` to the identical chain
    `compile_tables` already runs for a matrix band — is_matrix_candidate ->
    classify_matrix -> assert_matrix_region -> region_tiles — on a SCRATCH graph that is
    discarded either way. The derivation (band-run.rq) enumerates; this disposes.

    A refusal costs nothing observable: the scratch graph is dropped, no decision-log node
    is recorded, no report is written, and the page is byte-identical to a page whose
    proposal was never made (spec § 3.2, pinned by test_a_refused_run_leaves_the_page_byte_identical).
    It is NOT free on the clock — graincorp-stem p0's refusal costs 3.06s at
    is_matrix_candidate alone (R172).

    `first`/`last` are in the signature because O5 keys its forced acceptance on the RUN
    (`(first, last) == (2, 5)`) rather than on a band's line count; `page_bands` looks this
    function up as a plain module global, so monkeypatching the module attribute reaches
    it — the same late binding the shipped chain already relies on."""
    from .matrix import is_matrix_candidate, classify_matrix
    from .holon import assert_matrix_region
    from .tiling import region_tiles
    if not is_matrix_candidate(merged):
        return False
    mreg = classify_matrix(merged)
    if mreg is None:
        return False
    scratch = Graph()
    assert_matrix_region(scratch, mreg, merged,
                         URIRef(f"{_RUN_PROPOSAL_DOC}#mtable{first}"),
                         _RUN_PROPOSAL_DOC, page_number)
    return bool(region_tiles(scratch))


@dataclass(frozen=True)
class RegionReport:
    kind: RegionKind
    # "asserted" | "escalated" | "ignored" | "superseded". The fourth is written only by the
    # R73 adoption branch below, and only over a band that had booked escalated tokens whose ink
    # the adopted data grid then read: the band's own record no longer describes what happened to
    # that ink, so it neither escalates (the grid read it) nor asserts (this band did not read
    # it). Its tokens move to the grid region and to the DATAGRID_RESIDUE region, which is why a
    # "superseded" report always carries tokens_escalated == 0.
    verdict: str
    cells: int                 # asserted entry-cell count (0 otherwise)
    reason: str | None
    anchor: str | None
    text: str
    # The URI of the table holon this band was compiled into, or None when nothing was asserted
    # (escalated/ignored bands have no table). Loop M's document driver reads it to link
    # continuation chains without having to guess the URI a branch happened to mint.
    table_uri: URIRef | None = None
    # The band's CONFIRMED header-block reading (ruledroles.CarriedHeaderReading), or None when
    # this band's reading did not come from the loop-L law (every other branch, unchanged). Loop
    # M's driver carries it onto the next page when the continuation AXIOM licenses the pair —
    # it is never read for any other purpose, so a None here only means "nothing to carry".
    header_reading: object | None = None
    # THIS band's own contribution to the page's asserted/escalated token totals (loop Q Task 4).
    # Recorded by DIFFERENCING the running totals around each band's turn of the loop below —
    # never a re-derivation, so the invariant sum(r.tokens_*) == CompilationReport.asserted/
    # escalated holds by construction. The document driver's section repair needs it to
    # recompute a page's score honestly after swapping ONE band's report for its pass-2 re-read
    # (the page aggregates alone cannot be split back into per-band contributions).
    tokens_asserted: int = 0
    tokens_escalated: int = 0
    # On an ADOPTED data-grid region only: the band indices THIS grid superseded. A page can
    # carry more than one grid (R290), and the document driver must attach each superseded
    # band to the grid that actually re-read its lines, not to whichever grid comes first.
    supersedes: tuple[int, ...] = ()
    # On an APPENDED (fallback) data-grid region only (R301): the indices into the
    # page's `_lines` — the fallback's `text_lines(...)` filtered on `ln.words` and sorted by
    # `top` — that THIS region read. Set to `tuple(grid.rows)` where the region is minted;
    # every band report leaves it at the default. Its one reader, `adoption.build_ledger`, joins
    # an appended region back to the lines it read without re-deriving the grid.
    line_indices: tuple[int, ...] = ()


@dataclass(frozen=True)
class CompilationReport:
    score: float
    regions: tuple[RegionReport, ...]
    graph: Graph
    # The score's own operands, kept so a caller can re-aggregate over several pages: a document
    # score is asserted/(asserted+escalated) over the WHOLE document, which cannot be recovered
    # from per-page ratios (loop M).
    asserted: int = 0
    escalated: int = 0
    # R301 (spec 2026-10-08-r301-producer-guard-design.md § 2.5): what the adoption gate DID, so a
    # caller reads the cause instead of inferring one from a missing region (F3). Exactly one of
    # "not_opened" (adoption off, nothing escalated, or no grid derived — the last is the plan's
    # flagged reading: no ledger was built, so nothing was compared), "ledger_refused",
    # "guard_refused" or "adopted". Last and defaulted, so the positional constructor stands.
    adoption: str = "not_opened"

    def to_turtle(self) -> str:
        return self.graph.serialize(format="turtle")


def _repo_vocab():
    """Locate vocab/ by walking up from this file (works in-repo/dev checkout)."""
    d = os.path.dirname(os.path.abspath(__file__))
    while d != os.path.dirname(d):
        cand = os.path.join(d, "vocab")
        if os.path.isdir(cand):
            return cand
        d = os.path.dirname(d)
    raise FileNotFoundError("vocab/ not found (needed for SHACL validation)")


_TAB_SHAPES = None
_DEC_SHAPES = None
_FULL_ONT = None

# The membrane's shape set, split by WHAT IT VALIDATES — the tab graph and the decision graph
# are two different closed-world membranes (spec 2026-08-10 §5.4) — and no longer by engine.
#
# Until 2026-08-13 `_DEC_SHAPES` also carried `_DEC_ENGINE = "pyshacl"`, because both files
# carry an `sh:sparql` constraint, the promotion emitters mint blank-node subjects, and rudof
# raises rather than answering on that combination. `membrane._payload` now skolemizes, so the
# membrane cannot produce a blank-node focus node at all and both legs run on whichever engine
# the process selected (spec 2026-08-13-membrane-parity-design.md §4.3, closing R88). The split
# is still per shape SET, never per graph: no verdict depends on what happens to be in the data.
_TAB_SHAPE_FILES = ("tab-shapes.ttl", "tab-physical-shapes.ttl")
# `escalation-shapes.ttl` joins the DEC set here (R87 Task 4). Until this line it was wired
# into no membrane at all and could refuse nothing — the whole of R87.
#
# COMPILE LEG ONLY; the GROUNDING membrane (`feed.py:586`'s `_GROUND_SHAPE_FILES`) is
# deliberately untouched (G4, spec §4.3). Grounding decisions are `iladub:PromotionDecision`s
# whose chosen option is never "escalated", so the derivation furnishes nothing there and
# wiring the shape into that leg would re-create exactly the vacuity this loop repairs.
#
# THE SHAPE IS LIVE ON ONE LEG AND IDLE ON THE OTHER, and that is a property of this set,
# not of the shape. `_validate` is called at page scope and at document
# scope (`document.py`), with this one shape set both times. THE CALL IS CITED BY GREP AND NOT
# BY LINE, deliberately (R139, plan-rule 7): this comment carried line 1083, was corrected to
# line 1124 on 2026-08-17, and BOTH rotted — the second was 76 lines out when R139's census
# found it on 2026-08-31, inside the sentence explaining that such a citation rots. The call is
# `grep -n 'conforms, text, legs = _validate'`. While the furnishing runs at document
# scope only — measured: page-scope furnishing raises 4 spurious expansion requests on
# cbh-stem and 5 on apple: page graphs never carry section repair's or adoption's supersedes.
# So `dec:EscalationShape` binds rows on the document leg and none on the page leg. Task 5's
# vacuity registry has to be able to say that; a registry keyed on shape name alone cannot.
#
# The file is self-sufficient: it declares its own `dec:escPrefixes` (`escalation-shapes.ttl:12`)
# for the `sh:sparql` body, so it needs no companion edit here.
#
# `reading-panel-shapes.ttl` judges the reader panel's flags and page records. It is on this leg
# because this leg always runs: `document._legs_for_document` gates the tab leg, and its gate is
# untouched (spec 2026-11-30-reader-panel § 15.2 item 11). Its shapes target panel classes only.
_DEC_SHAPE_FILES = ("dec-shapes.ttl", "iladub-shapes.ttl", "escalation-shapes.ttl",
                    "reading-panel-shapes.ttl")


def _build_membrane():
    global _TAB_SHAPES, _DEC_SHAPES, _FULL_ONT
    v = _repo_vocab()

    def _shapes(names):
        g = Graph()
        for n in names:
            g.parse(os.path.join(v, "shapes", n), format="turtle")
        return g

    _TAB_SHAPES = _shapes(_TAB_SHAPE_FILES)
    # R82: the membrane validates the DECISION graph too, not only the tab graph. A page
    # carrying an iladub:PromotionDecision with no deliberated option space used to cross
    # here unchallenged, which made "every grounded node is produced by an accountable
    # promotion decision" a claim rather than an enforced fact.
    _DEC_SHAPES = _shapes(_DEC_SHAPE_FILES)
    o = Graph()
    o.parse(os.path.join(v, "ontology", "tab.ttl"), format="turtle")
    # LOAD-BEARING, not decoration: the promotion shapes target dec:DecisionHolon, and only
    # `iladub:PromotionDecision rdfs:subClassOf dec:DecisionHolon` (iladub.ttl) puts an
    # emitted promotion under that target once the subclass closure runs. Without these two
    # files the dec shapes are parsed and target nothing at all.
    #
    # MEASURED (2026-08-10), because enlarging the ontology also enlarges the closure the TAB
    # shapes see: all 7 corpus documents were compiled once and validated twice against the
    # tab shapes alone — with tab.ttl, then with tab.ttl+dec.ttl+iladub.ttl. Every verdict was
    # (conforms=True, 0 refusing focus nodes, 0 results) both times. No tab verdict moves,
    # which is why ONE ontology graph serves both legs.
    o.parse(os.path.join(v, "ontology", "dec.ttl"), format="turtle")
    o.parse(os.path.join(v, "ontology", "iladub.ttl"), format="turtle")
    #
    # `tab-datagrid.ttl` IS DELIBERATELY ABSENT — R103, DECIDED 2026-08-20, and this is the
    # record of that decision. It was the open half of R103 since 2026-08-17; do not re-add
    # the file without reading this and re-running the measurement below.
    #
    # WHY IT LOOKED LIKE A GAP: `datagrid.py` emits a vocabulary the membrane cannot see, and
    # `scripts/probe_domain_range_agreement.py` reports 12 nodes as OUTSIDE-MEMBRANE for
    # exactly that reason (the six `tab:GridAxiom` individuals). The obvious repair is to load
    # the file here.
    #
    # WHY THAT REPAIR IS A NO-OP, WHICH IS THE ACTUAL FINDING: `membrane.subclass_closure`
    # (`membrane.py:448`) reads ONLY `rdfs:subClassOf` out of this graph and NEVER mixes the
    # ontology into the validated payload — pinned by
    # `test_subclass_closure_injects_no_ontology_triples`. So of the 160 triples the file
    # would add, the membrane consults 6 axioms, and every one of them is inert:
    #   UniformGrid/MixedGrid <= DataGrid   already explicit — `datagrid.py:641-642` emits
    #                                       `tab:DataGrid` AND `TAB[grid.grid_type]` on the
    #                                       same node, so the closure would re-derive a
    #                                       triple that is already there
    #   AggregatingGrid <= DataGrid         `tab:AggregatingGrid` is emitted nowhere in src/
    #   Decoration/AlignmentUniverse
    #                   <= ColumnUniverse   emitted as the OBJECT of `tab:universeSource`
    #                                       (`datagrid.py:645`), never as an `rdf:type`, and
    #                                       the closure fires on `rdf:type` triples only
    #   PivotFieldRepeatLabels
    #                   <= SuppressedRepeat emitted nowhere in src/
    #
    # MEASURED (2026-08-20), by the same protocol the 2026-08-10 note above records, widened
    # to answer what the change BUYS rather than only whether it breaks something: all 7
    # corpus documents compiled once, 27 pages, each closed TWICE — against this graph, then
    # against this graph + `tab-datagrid.ttl` — and validated on BOTH legs each time.
    # **Closure delta: 0 triples on every one of the 27 pages.** Every verdict identical,
    # (conforms=True, 0 results), tab and dec. Not "no verdict moved" — nothing moved at all,
    # so there is no ambiguity about whether the change was merely harmless.
    #
    # AND THE 12 OUTSIDE-MEMBRANE NODES ARE NOT REPAIRED BY LOADING IT. Their types are
    # `rdf:type` triples on ONTOLOGY subjects, and no ontology subject ever reaches an engine
    # (measured: 0 tab-namespace subjects in the 4,773-triple closure of ons p7). Loading the
    # file here cannot make the membrane see `tab:NonDegeneracy a tab:GridAxiom` any more than
    # `tab.ttl` makes it see `tab:Quantity a tab:CellDatatypeFamily` — which it does not.
    # The emitter/vocabulary disagreements those nodes represent are real (see R103's row),
    # but the membrane ontology list is not where they are fixed.
    #
    # THE CONDITION THAT WOULD REVERSE THIS is pinned, not left to this comment:
    # `test_tab_datagrid_axioms_are_unreachable_by_every_membrane_shape` fails the moment any
    # membrane shape targets or `sh:class`-constrains `tab:DataGrid`, `tab:ColumnUniverse` or
    # `tab:SuppressedRepeat`. That test failing means REOPEN R103.
    _FULL_ONT = o


def _validate(graph: Graph,
              legs: tuple[str, ...] = ("tab", "dec")) -> tuple[bool, str, tuple[str, ...]]:
    """R104: the third element carries the LEG IDENTITY of every leg in `legs` that refused, in
    `legs`' own order — so a caller building a diagnostic message can name the vocabulary that
    actually refused instead of a hardcoded one (see `_refusal_message`)."""
    if _TAB_SHAPES is None:
        _build_membrane()
    from . import membrane
    # I-B: every leg named in `legs` always runs, even after an earlier one refuses. A
    # membrane that reported only the first failing shape set would make a page look like a
    # tab defect when it is also a promotion defect, and the caller raises on the combined
    # verdict either way.
    if not legs:
        # R133 — THE ZERO-LEG VERDICT, and it is a REFUSAL, not a conformance.
        #
        # Before this branch, `legs=()` reached the conforming path below and crashed there with
        # `IndexError: tuple index out of range` on `legs[0]`: the membrane's own entry point
        # crashed rather than answering. The two possible answers were conform-with-empty-report
        # and refuse; CLAUDE.md § Core design principles 7 decides it. A validation that checked
        # NOTHING and returned True is failing upward — it would license a caller to treat an
        # unvalidated graph as one the membrane had passed, which is the precise class §7 forbids.
        #
        # `refusing` is `()` and that is honest, not a gap: no leg refused, because no leg ran.
        # It is also why the reason has to travel in the TEXT — `MembraneRefusal.legs` is
        # documented as "never empty on a real refusal and never invented here", and inventing a
        # leg name to fill it would make this refusal look like a SHACL verdict it is not.
        #
        # UNREACHABLE FROM INSIDE THIS TREE, deliberately kept anyway: every legs tuple the repo
        # builds comes from `document._legs_for_document`, which is total over its two booleans
        # and returns `("tab", "dec")` or `("dec",)` — never `()`
        # (`test_legs_for_document_never_returns_an_empty_tuple`). `_validate` is nonetheless a
        # seam external callers and tests reach directly, and CLAUDE.md § Producer-side guards
        # is on the point: this fails fast at the call site that asked for nothing.
        #
        # Gate classification (CLAUDE.md §8): PROCEDURAL. It is the guard on this function's own
        # argument, not a decision about a graph — it inspects no triple, consults no shape and
        # carries no tuned constant. Irreducible to AXIOM because the emptiness it tests is a
        # property of a Python call, not of any RDF evidence graph; irreducible to NEURAL because
        # nothing about it is underdetermined.
        return False, ("no membrane leg was named: `legs` was empty, so no shape set ran and "
                       "nothing about this graph was checked"), ()
    _shapes_for = {"tab": _TAB_SHAPES, "dec": _DEC_SHAPES}
    verdicts = {leg: membrane.validate(graph, _shapes_for[leg], _FULL_ONT) for leg in legs}
    refusing = tuple(leg for leg in legs if not verdicts[leg][0])
    if not refusing:
        # I-E (spec §3.2's `:463` ruling — out of scope to "fix" here): the conforming path's
        # returned text stays the TAB leg's report, even though the dec leg ran too and its
        # own (also-conforming) report is discarded.
        text = verdicts["tab"][1] if "tab" in verdicts else verdicts[legs[0]][1]
        return True, text, ()
    return False, "\n".join(verdicts[leg][1] for leg in refusing), refusing


def _refusal_message(subject: str, legs: tuple[str, ...], text: str) -> str:
    """PROCEDURAL, not AXIOM/NEURAL (CLAUDE.md's neurosymbolic gate): this is diagnostic string
    formatting over facts `_validate` has ALREADY decided — it makes no judgment of its own (no
    leg selection, no verdict, no tuned constant or tolerance), so there is nothing here to
    express declaratively or perceptually. It is irreducible to AXIOM because it produces
    human-readable text, not a graph fact; irreducible to NEURAL because nothing in it is
    underdetermined."""
    return f"{subject} failed {', '.join(legs)}: SHACL:\n{text}"


def _operand_table_band(reports: "list[RegionReport]", table_uri: URIRef) -> int | None:
    """R261 loop (b) plan D1: the band index of an operand total's table — the UNIQUE `j` whose
    report names `table_uri` (`reports[j]` is band `j`'s, one report per band, M2). Zero or several
    such `j` is None: the operand's table band cannot be resolved, so the derived crop cannot be
    built and the caller makes no claim (ruling R3) — never a band guessed from the total's own
    position (`j - 1`). THE REAL REASON is this uniqueness refusal itself, not any one cause of a
    mismatch: a table URI's index need not be its band's at all, of which the grid-donation path
    (naming its donor's index, plan N3) is the cited example, not the whole justification.

    PROCEDURAL raw extraction: an exact lookup over the reports the compile already wrote, no
    judgement and no constant. Irreducible to AXIOM because `RegionReport` is a Python record of
    the band loop, not an RDF fact; irreducible to NEURAL because nothing in it is underdetermined."""
    if table_uri is None:
        return None
    hits = [j for j, r in enumerate(reports) if r.table_uri == table_uri]
    return hits[0] if len(hits) == 1 else None


def _total_operand(graph: Graph, pt: URIRef, table_band) -> "Operand | None":
    """One `totalrole.Operand` for the table-level PrintedTotal `pt`: its table band (resolved by
    the caller, D1), its `tab:cellText`, and its `tab:hasBBox` extent `(x0, y0, x1, y1)` as
    `holon.emit_printed_total` wrote it (2 dp, N4). None when either is absent — then no crop can be
    built and the caller makes no claim.

    PROCEDURAL raw extraction: it reads back triples the emitter already wrote, no judgement and no
    constant. Irreducible to AXIOM because the product is a Python `Operand` the crop/render
    functions consume, not a graph fact a SPARQL `CONSTRUCT` could produce; irreducible to NEURAL
    because nothing in it is underdetermined."""
    from .totalrole import Operand
    text = graph.value(pt, TAB.cellText)
    bb = graph.value(pt, TAB.hasBBox)
    if text is None or bb is None:
        return None
    box = tuple(graph.value(bb, p) for p in (TAB.x0, TAB.y0, TAB.x1, TAB.y1))
    if any(c is None for c in box):
        return None
    return Operand(table_band=table_band, total_text=str(text),
                   total_box=tuple(c.toPython() for c in box))


def _bind_printed_totals(pdf_path: str, page_number: int, doc: URIRef, idx: int, band,
                         bands: list, reports: "list[RegionReport]", graph: Graph,
                         brec) -> tuple[object, int, int]:
    """R261 spec § 2 / D5, and loop (b) spec § 2 (`2026-10-02-r261-grand-total-design.md`): bind
    the lone numbers of `band` that are a printed total. Returns `(remainder, asserted_delta,
    escalated_delta)`; the remainder IS `band` (the same object) when nothing bound.

    TWO LEVELS, per candidate line (`totals.candidate_lines`), in order (plan D3):

    THE TABLE LEVEL — tried only when band `idx - 1`'s report (`reports[-1]`, M2) ASSERTED with a
    `table_uri`; its table band is `bands[idx - 1]` (plan D2).
      1. THE ARITHMETIC, first. `totals.match_table` over the table's column sums. It is the SOLE
         enforcement of the sum property — a PROCEDURAL producer-side guard the membrane cannot
         repeat, because `tab:cellText` is an `rdfs:Literal`, never `xsd:decimal` (spec § 4;
         CLAUDE.md § Producer-side guards, R89). No match: nothing is asked or recorded.
      2. THE READER, only on a match (`printedtotal.ask_printed_total`, NEURAL, closed answer).
         None — no reader, no recording, a raise, an answer outside the closed set — is NO CLAIM:
         nothing is recorded and nothing binds (ruling R3).
      3. `yes` binds: one `printed_total` decision chosen `total`, the `tab:PrintedTotal` it
         produced (with `tab:totalOf` the table), and the word booked asserted through
         `_book_recovered_ink` against its own extent. `no` / `cannot_tell` records the decision
         chosen `not_total` and binds nothing.

    THE TOTALS LEVEL — tried on every line the table level did not BIND, NOT gated by the table
    level's guard (loop (b) spec § 2: a grand total's previous band is typically a carved total band,
    asserted with `table_uri` None, which that guard turns away). A line the table level recorded
    `not_total` may still be tried here; each level records its own decision.
      1. THE OPERANDS are `totals.table_level_totals(graph)` — every PrintedTotal carrying
         `tab:totalOf` on this page's graph (N2) AT THIS LINE, so a total bound on an earlier line
         of this band is one (Review Focus 1); a grand total never is (ruling R-f).
      2. THE ARITHMETIC, first: `totals.match_totals` — the whole set, at least 2, exact `Decimal`
         sum equal to the value. No match: nothing is asked and nothing is recorded.
      3. THE CROP needs each operand's table band: `_operand_table_band` (plan D1). Any operand
         unresolved is NO CLAIM — no ask, no record (Review Focus 2).
      4. THE READER (`totalrole.ask_total_role`, NEURAL, closed answer); no claim as above.
      5. `total_of_totals` binds: one `printed_total` decision chosen `total`, the PrintedTotal
         with NO `tab:totalOf` whose `tab:aggregates` are the operand PrintedTotals (ruling R-h),
         and the word booked and carved exactly as the table level does. `table_total` / `other` /
         `cannot_tell` records `not_total` and binds nothing (plan D5).

    Every rationale is built from the arithmetic (the level, what was summed, how many) and the
    closed answer, never from model text (spec § 2.4; loop (b) spec § 2 step 4).

    THE CARVE removes bound lines by their index in the uncarved band — never a y-strip, because a
    band's lines can interleave in y with another band's (spec § 3.1). The remainder keeps the
    band's own `top`/`bottom`: they are the author's band bounds, and `adoption.build_ledger` joins
    lines to bands by interval containment on them, so a carved word must stay inside the extent
    of the band whose report booked it (measured for the task-4 report, MEASURE (c)).

    Every module is looked up at call time, so a test's patch of `printedtotal.default_reader` or
    `totalrole.default_reader` reaches it. Gate classification (CLAUDE.md § 8, spec § 7, loop (b)
    spec § 9): PROCEDURAL — the bind gate. It sequences exact-arithmetic oracles, readers and a
    recorder that live outside any one graph, and applies their verdicts; no Python here judges
    whether a number is a total or what role it plays, and there is no constant."""
    from dataclasses import replace as _replace
    from . import printedtotal as _pt
    from . import totalrole as _tr
    from . import totals as _tot
    from .holon import emit_printed_total
    cands = _tot.candidate_lines(band)
    if not cands:
        return band, 0, 0
    table_band = bands[idx - 1] if idx else None
    prev_report = reports[-1] if reports else None
    table_uri = None
    if table_band is not None and prev_report is not None and prev_report.verdict == "asserted":
        table_uri = prev_report.table_uri
    operands = _tot.column_operands(graph, table_uri) if table_uri is not None else {}
    reader = role_reader = None
    carved: set[int] = set()
    a_delta = e_delta = 0

    def _bind(line_no, line, word, aggregates, total_of, decision):
        nonlocal a_delta, e_delta
        emit_printed_total(graph, doc, idx, line_no, word, page_number, word.text, aggregates,
                           total_of, decision)
        a, e = _book_recovered_ink(_replace(band, lines=(line,)), frozenset(),
                                   [(word.x0, word.top, word.x1, word.bottom)])
        a_delta += a
        e_delta += e
        carved.add(line_no)

    for line_no, line, value in cands:
        word = line.words[0]
        # ---- the table level
        hit = _tot.match_table(value, operands) if table_uri is not None else None
        if hit is not None:                            # the arithmetic: sole enforcement (R89)
            col, cells = hit
            if reader is None:
                reader = _pt.default_reader()
            reading = _pt.ask_printed_total(pdf_path, page_number, table_band, band, line_no,
                                            line, word.text, reader)
            if reading is not None:                    # None is no claim (R3): nothing recorded
                facts = (f"table level: the {len(cells)} numeric entry cells of column {col} of "
                         f"{table_uri} sum exactly (Decimal) to the printed value")
                if reading.answer == "yes":
                    d = brec.record("printed_total", ["total", "not_total"], "total",
                                    f"{facts}; the reader answered yes")
                    _bind(line_no, line, word, cells, table_uri, d)
                    continue
                brec.record("printed_total", ["total", "not_total"], "not_total",
                            f"{facts}; the reader answered {reading.answer}, so the conjunction "
                            f"is not met")
        # ---- the totals level (D3: only a line the table level did not bind)
        bound = _tot.table_level_totals(graph)
        members = _tot.match_totals(value, [(pt, v) for pt, _t, v in bound])
        if members is None:                            # the arithmetic: sole enforcement (R89)
            continue
        role_operands = []
        for pt, t, _v in bound:
            j = _operand_table_band(reports, t)
            op = None if j is None else _total_operand(graph, pt, bands[j])
            if op is None:
                break
            role_operands.append(op)
        if len(role_operands) != len(bound):
            continue                                   # D1: no crop, no claim — nothing recorded
        if role_reader is None:
            role_reader = _tr.default_reader()
        reading = _tr.ask_total_role(pdf_path, page_number, role_operands, band, line_no, line,
                                     word.text, role_reader)
        if reading is None:
            continue                                   # no claim (R3): nothing recorded
        facts = (f"totals level: the {len(members)} table-level PrintedTotals on this page "
                 f"({', '.join(str(m) for m in members)}) sum exactly (Decimal) to {word.text}")
        if reading.answer != "total_of_totals":
            brec.record("printed_total", ["total", "not_total"], "not_total",
                        f"{facts}; the reader answered {reading.answer}, so the conjunction "
                        f"is not met")
            continue
        d = brec.record("printed_total", ["total", "not_total"], "total",
                        f"{facts}; the reader answered total_of_totals")
        _bind(line_no, line, word, members, None, d)
    if not carved:
        return band, 0, 0
    remainder = _replace(band, lines=tuple(ln for k, ln in enumerate(band.lines)
                                           if k not in carved))
    return remainder, a_delta, e_delta


def compile_tables(pdf_path: str, page_number: int = 0,
                   validate_shapes: bool = True, span_proposer=None,
                   row_role_proposer=None, doc_uri: URIRef | None = None,
                   carried_header_roles: dict | None = None,
                   section_repair_bands: frozenset[int] | None = None,
                   datagrid_fallback: bool = True,
                   datagrid_adopt: bool = False) -> CompilationReport:
    """Compile one page. `doc_uri` names the document holon every URI this page mints hangs off;
    it defaults to `_DOC`, so a single-page call is byte-identical to before. Loop M's driver
    passes a PAGE-SCOPED URI (`{_DOC}/p{n}`) because two pages of one document otherwise mint the
    same `doc#table0` and their graphs collide when merged.

    `carried_header_roles` (loop M task 3) is `{band index on THIS page: CarriedHeaderReading}` —
    the previous page's CONFIRMED header-block reading, to be carried onto that band. The driver
    passes an entry ONLY for a band the continuation AXIOM recognized as continuing the previous
    page's table, so carriage cannot reach an unrecognized page at all: a caller that passes
    nothing (every single-page call, and every unrecognized page) gets exactly the pre-loop-M
    behaviour. What the carriage may then do at the band is stated in
    ruledroles.resolve_ruled_header_rows; it still has to pass the same SHACL tiling oracle.

    CARRIAGE IS ONLY SOUND WHERE CONTINUATION RECOGNITION LICENSED IT (review finding F3, stated
    here because this is a PUBLIC parameter and nothing in this signature enforces it): handing in
    a reading for a band that `document.compile_document`'s continuation AXIOM did not license
    means asserting one table's header reading over another table's rows. The in-repo call graph
    upholds the invariant — `compile_document` is the only producer, and it keys the map by the
    recognized band — but an external caller can bypass it. Registered as part of residue R34.

    `section_repair_bands` (loop Q Task 3, keyword-only, default None): forwarded verbatim to
    `page_bands` — see its docstring for the exact band-index enumeration this parameter names
    (the SAME index the `for idx, band in enumerate(bands)` loop just below uses, since `bands`
    here IS `page_bands`' returned list, unmodified). None (the default — every caller before
    this parameter existed, and every caller that omits it) makes `page_bands` build every band
    with `section_repair=False`, byte-identical to before."""
    from .segment import is_multi_table_ambiguous
    doc = _DOC if doc_uri is None else doc_uri
    bands = page_bands(pdf_path, page_number, section_repair_bands=section_repair_bands)
    # Grid donation (R201/R203): the page-scoped donor-evidence graph, built ONCE before the
    # band loop and carrying donor-side facts only. The continuation's leaf-column count is
    # bound per-band instead (donation.donors_for), because the loop already derives it once
    # per band at `classify(band)` and emitting it up front would run infer_leaf_grid twice
    # per band — the duplication R168 records. `head_line_refusals` does not touch the
    # datagrid at all when no band on this page owns a rule-boundary vector (M1).
    from . import donation as _donation
    from .sectiongraph import donor_evidence
    donor_ev = donor_evidence(bands, _donation.head_line_refusals(pdf_path, page_number, bands))
    graph = Graph()
    from .decisionlog import ReadingRecorder
    recorder = ReadingRecorder(graph, doc, page_number)
    reports: list[RegionReport] = []
    asserted_total = escalated_total = 0

    # Per-band token accounting (loop Q Task 4): snapshot the running totals at the TOP of each
    # band's turn (the one point every branch passes through — `continue` never skips it), close
    # with a sentinel after the loop, and difference. Every branch appends exactly one report per
    # band, so band_marks[i+1] - band_marks[i] IS band i's own contribution, exactly.
    band_marks: list[tuple[int, int]] = []

    for idx, band in enumerate(bands):
        band_marks.append((asserted_total, escalated_total))
        brec = recorder.band(idx)
        # R261 (spec § 2, D5): a total printed beneath the previous band's table — or, at the
        # totals level (loop (b) spec § 2), a grand total summing the page's table totals — binds
        # BEFORE this band is read, so the line it sat on is carved out and the remainder is
        # classified on its own. Here, after `band_marks` took this band's opening totals, so the
        # carved word is booked to band `idx`; and before `classify` and the lone-line donation
        # hook, so a bound line is never offered for donation (Review Focus 5).
        _carved, _pt_a, _pt_e = _bind_printed_totals(
            pdf_path, page_number, doc, idx, band, bands, reports, graph, brec)
        if _carved is not band:
            # D8: the loop's list as well as the local name — `donation` and `span_*` read
            # `bands[idx]` directly (M3).
            band = bands[idx] = _carved
            asserted_total += _pt_a
            escalated_total += _pt_e
            if not band.lines:
                # D6: every line bound, so there is no band left to read. No TABLE node is minted
                # (spec § 2.4); the band still records its one verdict (`document._verdict_decision`
                # reads exactly one per band) and appends exactly ONE report, M2's invariant —
                # `asserted` (its ink is carried, by the PrintedTotal) with `table_uri` None (it
                # asserted no table, so nothing downstream may treat it as one: MEASURE (a)).
                # Unit-marker ink is carried as the NON_TABLE branch carries it, touching no
                # counter — but WHEN unit_markers are present, `_emit_unit_markers` DOES write a
                # `#region{idx}` node (as its `table_uri` argument, below): band and table are two
                # different nodes, and only the latter stays unminted here (final review item 3 —
                # the prior wording of this comment overstated "NO band node is minted").
                if getattr(band, "unit_markers", ()):
                    _emit_unit_markers(graph, URIRef(f"{doc}#region{idx}"), band, None)
                brec.record("verdict", ["asserted", "escalated", "ignored"], "asserted",
                            "every line of the band bound as a printed total")
                reports.append(RegionReport(RegionKind.NON_TABLE, "asserted", 0, None,
                                            str(TAB.PrintedTotal), ""))
                continue
        surface_text = band_text(band)
        if band.frame is not None:
            # Box-split spec § 9 (PROCEDURAL: it applies boxsplit.bands_to_split's AXIOM product,
            # deciding nothing and carrying no constant). A box band was cut from ONE closed frame
            # the author drew, so how many tables it holds is already answered, and the gate's
            # geometric proxy must not overrule the mark. The skip is accounted for HERE, in the
            # decision log. The frame is named in the rationale, not passed as `evidence`:
            # dec:consideredEvidence is an owl:ObjectProperty ranged prov:Entity (dec.ttl), and a
            # bbox is not a node.
            multi_table = False
            brec.record("multi_table", ["single", "multi"], "single",
                        f"single table: cut from one closed frame the author drew, "
                        f"bbox (x0, x1, top, bottom) = {band.frame}")
        else:
            multi_table = is_multi_table_ambiguous(band)
            brec.record("multi_table", ["single", "multi"],
                        "multi" if multi_table else "single",
                        "MULTI_TABLE_AMBIGUOUS" if multi_table else "single table")
        if multi_table:
            cand_uri = URIRef(f"{doc}#region{idx}")
            escalate_region(graph, cand_uri, doc, surface_text, "MULTI_TABLE_AMBIGUOUS",
                            TAB.HierarchicalTable, 0.4, page_number)
            if getattr(band, "unit_markers", ()):
                _emit_unit_markers(graph, cand_uri, band, None)
                escalated_total += _marker_word_count(band)
            escalated_total += sum(len(ln.words) for ln in band.lines)
            brec.record("verdict", ["asserted", "escalated", "ignored"],
                        "escalated", "MULTI_TABLE_AMBIGUOUS")
            reports.append(RegionReport(RegionKind.UNSUPPORTED_TABLE, "escalated", 0,
                                        "MULTI_TABLE_AMBIGUOUS", str(TAB.HierarchicalTable), surface_text))
            continue
        region = classify(band)
        _kind_options = ["RECORD_TABLE", "UNSUPPORTED_TABLE", "NON_TABLE"]
        brec.record("kind", _kind_options, region.kind.name, region.reason or "",
                    rejected=_kind_refutations(region.kind.name, region.reason))

        # Bound per band, so the RECORD path's header-lines ask (box-split § 10.3.4) can tell a
        # lone-line donation from a `classify`-built region even where `offer` declines it.
        _lone = None
        if region.kind is RegionKind.NON_TABLE and len(band.lines) == 1 and donor_ev is not None:
            # A LONE DATA ROW (2026-09-18, bfs p6: `Total`, `Zurich`, `Tessin`). A one-line band
            # cannot hold a header and a body, so `classify` calls it NON_TABLE and it was
            # ignored — three entries of the page's one table dropped with their ink booked
            # nowhere. It is offered the reading its neighbours already get; the membrane
            # disposes, and a refusal leaves it ignored exactly as before.
            _lone = _donation.offer_single_line(bands, idx, donor_ev, page_number)
            if _lone is not None:
                region = _lone.region

        if region.kind is RegionKind.NON_TABLE:
            # C1 fix, extended by R212's carrier: an ignored band never contributed to the
            # score, so NOTHING on this path touches a counter. The one invariant that
            # applies is "ink the reader did not read still lands in the graph with
            # provenance", and both emissions below serve it — unit markers for the
            # absorbed marker ink, the carrier for the band's own surface text.
            if getattr(band, "unit_markers", ()):
                cand_uri = URIRef(f"{doc}#region{idx}")
                _emit_unit_markers(graph, cand_uri, band, None)
            # Mints `{doc}#ignored{idx}`, deliberately disjoint from the `cand_uri` hanger
            # above — emit_ignored_band's docstring states why.
            emit_ignored_band(graph, doc, idx, band, page_number, region.reason)
            brec.record("verdict", ["asserted", "escalated", "ignored"], "ignored", "")
            reports.append(RegionReport(region.kind, "ignored", 0,
                                        region.reason, None, surface_text))
            continue

        if region.kind is RegionKind.RECORD_TABLE:
            from .orientation import looks_transposed, transpose_is_coherent
            from .rowheaders import looks_row_grouped
            is_transposed = looks_transposed(region)
            brec.record("transposed", ["upright", "transposed"],
                        "transposed" if is_transposed else "upright",
                        "looks transposed" if is_transposed else "upright")
            if is_transposed:
                is_coherent = transpose_is_coherent(region)
                brec.record("transpose_coherent", ["coherent", "incoherent"],
                            "coherent" if is_coherent else "incoherent",
                            "coherence oracle accepted the transposed reading"
                            if is_coherent else
                            "coherence oracle refused the transposed reading")
                if is_coherent:
                    # compile by axis-flip: records run along columns -> a correct,
                    # un-inverted RecordTable (tab:sourceOrientation "transposed").
                    from .holon import assert_transposed_region
                    from .tiling import region_tiles
                    table_uri = URIRef(f"{doc}#ttable{idx}")
                    # R17 gate (loop J): scratch -> region_tiles -> commit-or-escalate, the
                    # same backstop as the hierarchical/matrix/row-hier paths. A defective
                    # region escalates in-band instead of crashing final validation.
                    scratch = Graph()
                    n = assert_transposed_region(scratch, region, table_uri, doc, page_number)
                    tiles = region_tiles(scratch) if n else None
                    if tiles is not None:
                        brec.record("region_tiles", ["tiles", "does_not_tile"],
                                    "tiles" if tiles else "does_not_tile",
                                    _tiles_rationale(tiles, n, "entries"))
                    if n and not tiles:
                        cand_uri = URIRef(f"{doc}#region{idx}")
                        escalate_region(graph, cand_uri, doc, surface_text,
                                        "REGION_TILING_FAILED", TAB.RecordTable, 0.4, page_number)
                        if getattr(band, "unit_markers", ()):
                            _emit_unit_markers(graph, cand_uri, band, None)
                            escalated_total += _marker_word_count(band)
                        escalated_total += sum(len(ln.words) for ln in band.lines)
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "escalated", "REGION_TILING_FAILED")
                        reports.append(RegionReport(region.kind, "escalated", 0,
                                                    "REGION_TILING_FAILED",
                                                    str(TAB.RecordTable), surface_text))
                    else:
                        graph += scratch
                        _emit_band_captions(graph, table_uri, band)
                        # fix round 1: this branch's leaf-column URIs are keyed by PHYSICAL
                        # ROW (the axis flip — see assert_transposed_region), not physical
                        # column, so column_of(neighbor_x, region.grid.boundaries) would name
                        # the wrong axis entirely. boundaries=None attaches the marker to the
                        # table instead of asserting an unsupported column mapping.
                        _emit_unit_markers(graph, table_uri, band, None)
                        b = region.grid.boundaries
                        value_cells = [c for c in region.cells if c.col >= 1]
                        asserted_total += sum(len(c.words) for c in value_cells if cell_round_trips(c, b))
                        escalated_total += sum(len(c.words) for c in value_cells if not cell_round_trips(c, b))
                        # R176: book the ink the two lines above do not. MIRRORS the emitter —
                        # assert_transposed_region's LabelCells are exactly `by_rc[(k, 0)]`, the
                        # col-0 cells (holon.py:181-188). Corpus: bfs-population p5 band 13, 9
                        # words dropped here before this call existed.
                        _a, _e = _book_recovered_ink(
                            band, {w for c in value_cells for w in c.words},
                            (c.bbox for c in region.cells if c.col == 0))
                        asserted_total += _a
                        escalated_total += _e
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "asserted", "")
                        reports.append(RegionReport(region.kind, "asserted", n, None,
                                                    str(TAB.RecordTable), surface_text,
                                                    table_uri))
                else:
                    # detected but not confidently compilable — escalate (Loop 3 behaviour)
                    cand_uri = URIRef(f"{doc}#region{idx}")
                    escalate_region(graph, cand_uri, doc, surface_text, "TRANSPOSED",
                                    TAB.TransposedTable, 0.4, page_number)
                    if getattr(band, "unit_markers", ()):
                        _emit_unit_markers(graph, cand_uri, band, None)
                        escalated_total += _marker_word_count(band)
                    escalated_total += sum(len(ln.words) for ln in band.lines)
                    brec.record("verdict", ["asserted", "escalated", "ignored"],
                                "escalated", "TRANSPOSED")
                    reports.append(RegionReport(region.kind, "escalated", 0, "TRANSPOSED",
                                                str(TAB.TransposedTable), surface_text))
            else:
                is_row_grouped = looks_row_grouped(region)
                brec.record("row_grouped", ["flat", "row_grouped"],
                            "row_grouped" if is_row_grouped else "flat",
                            "row-grouping oracle read repeated row labels as record groups"
                            if is_row_grouped else
                            "row-grouping oracle found no repeated row-label groups")
                if is_row_grouped:
                    from .rowheaders import classify_row_hier
                    from .holon import assert_row_hier_region
                    from .tiling import region_tiles
                    rreg = classify_row_hier(band)
                    table_uri = URIRef(f"{doc}#rhtable{idx}")
                    scratch = Graph()
                    if rreg is not None:
                        n = assert_row_hier_region(scratch, rreg, band, table_uri, doc, page_number)
                    tiles = region_tiles(scratch) if rreg is not None else None
                    if tiles is not None:
                        brec.record("region_tiles", ["tiles", "does_not_tile"],
                                    "tiles" if tiles else "does_not_tile",
                                    _tiles_rationale(tiles, n, "entries"))
                    if rreg is not None and tiles:
                        graph += scratch
                        _emit_band_captions(graph, table_uri, band)
                        _emit_unit_markers(graph, table_uri, band, rreg.grid.boundaries)
                        b = rreg.grid.boundaries
                        _booked = set()
                        for rb in rreg.leaf_rows:
                            for c in rb.cells:
                                col = column_of((c.x0 + c.x1) / 2.0, b)
                                if col in rreg.data_cols:
                                    fits = all(b[col] - 0.5 <= w.x0 and w.x1 <= b[col + 1] + 0.5 for w in c.words)
                                    (asserted_total, escalated_total) = (
                                        (asserted_total + len(c.words), escalated_total) if fits
                                        else (asserted_total, escalated_total + len(c.words)))
                                    _booked.update(c.words)
                        # R176: MIRRORS the emitter — assert_row_hier_region carries TWO label
                        # structures, the first band line's words keyed by column
                        # (holon.py:225-229, emitted at :245-257) and the row-header tree
                        # `rreg.tree` (:267-289). NO corpus document reaches this branch, so the
                        # oracle here is `tests/etkl/test_read_band_books_every_word.py`'s
                        # row_grouped_table_pdf fixture and nothing else.
                        _a, _e = _book_recovered_ink(
                            band, _booked,
                            [(w.x0, w.top, w.x1, w.bottom)
                             for w in (band.lines[0].words if band.lines else ())]
                            + [(nd.x0, nd.top, nd.x1, nd.bottom) for nd in rreg.tree])
                        asserted_total += _a
                        escalated_total += _e
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "asserted", "")
                        reports.append(RegionReport(region.kind, "asserted", n, None,
                                                    str(TAB.HierarchicalTable), surface_text,
                                                    table_uri))
                    else:
                        cand_uri = URIRef(f"{doc}#region{idx}")
                        escalate_region(graph, cand_uri, doc, surface_text, "ROW_GROUP_AMBIGUOUS",
                                        TAB.HierarchicalTable, 0.4, page_number)
                        if getattr(band, "unit_markers", ()):
                            _emit_unit_markers(graph, cand_uri, band, None)
                            escalated_total += _marker_word_count(band)
                        escalated_total += sum(len(ln.words) for ln in band.lines)
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "escalated", "ROW_GROUP_AMBIGUOUS")
                        reports.append(RegionReport(region.kind, "escalated", 0, "ROW_GROUP_AMBIGUOUS",
                                                    str(TAB.HierarchicalTable), surface_text))
                else:
                    # ---- existing RECORD_TABLE assert logic ----
                    from .tiling import region_tiles
                    table_uri = URIRef(f"{doc}#table{idx}")
                    # Grid donation (R201/R203), offered HERE and nowhere earlier: after
                    # looks_transposed and looks_row_grouped have run on the band's OWN
                    # reading, so a band that would escalate under its own reading is never
                    # offered a donation. `offer` is looked up through the module so a test
                    # patching donation.* reaches it (the late binding merged_run_admissible
                    # already relies on). It returns None unless exactly one donor qualifies
                    # AND the membrane accepts the donated reading; a refusal is invisible.
                    donated = _donation.offer(bands, idx, region, donor_ev, page_number)
                    if donated is not None:
                        region = donated.region
                    # SPAN donation (R211), offered ONLY where the equal-count relation found
                    # nothing: the two are mutually exclusive by construction (a strict subset
                    # is never an equal set), so this is belt-and-braces over a derivation that
                    # cannot fire twice — and it keeps the older path's behaviour reachable
                    # unchanged for any reader auditing this seam.
                    #
                    # IT LEAVES BY `continue`, and that is deliberate: the reading it produces
                    # is a HierRegion, so it compiles through `assert_hier_region` and the
                    # hierarchical ink accounting rather than through `assert_record_region`
                    # below. Returning here rather than wrapping the record path in an `else`
                    # keeps that path byte-identical for every band that is not donated to.
                    span = (_donation.span_offer(bands, idx, donor_ev, page_number)
                            if donated is None else None)
                    if span is not None:
                        from .holon import assert_hier_region
                        htable = URIRef(f"{doc}#htable{idx}")
                        # `#htable{idx}`, NOT a fragment kind of its own: the product IS a
                        # hierarchical table, and test_run_merge_seam's O4 reads every minted
                        # fragment against a fixed alternation — a new kind would be unmatched.
                        scratch = Graph()
                        n = assert_hier_region(scratch, span.region, band, htable, doc,
                                               page_number)
                        # NO SECOND region_tiles CALL. `span_offer` accepted this reading only
                        # after `span_donation_admissible` ran assert_hier_region + region_tiles
                        # over the IDENTICAL reading on a scratch graph; the two differ by the
                        # document URI alone, and no tab: shape reads a URI. Re-validating here
                        # would pay for a SHACL pass per accepted donation to re-derive a
                        # verdict already taken — the duplicate the disposal exists to avoid.
                        graph += scratch
                        _emit_band_captions(graph, htable, band)
                        _emit_unit_markers(graph, htable, band, span.region.grid.boundaries)
                        # THE PROVENANCE LINK, pointed at whatever the donor band actually
                        # became. Every span donor measured so far is a band the reader IGNORED
                        # (graincorp p0's band 2, and the CI fixture's band 0), which R212's
                        # carrier now gives a text-bearing node; a donor that compiled to a
                        # table is named by its table URI instead. The donor's own report is
                        # already appended — `donor_index < idx`, and every branch appends
                        # exactly one report per band.
                        _donor_report = reports[span.donor_index]
                        graph.add((htable, TAB.spanHeaderDonatedBy,
                                   URIRef(f"{doc}#ignored{span.donor_index}")
                                   if _donor_report.verdict == "ignored"
                                   else URIRef(_donor_report.table_uri)))
                        tokens = sum(len(ln.words) for ln in band.lines)
                        asserted_total += n
                        escalated_total += max(0, tokens - n)
                        _span_line0 = " ".join(
                            w.text for w in sorted(bands[span.donor_index].lines[0].words,
                                                   key=lambda w: w.x0))
                        brec.record(
                            "span_donation", ["donated", "own_line_0"], "donated",
                            f"read spanning column labels from band {span.donor_index}, whose "
                            f"wholly-drawn boundary vector is a strict subset of this band's "
                            f"and whose line 0 the page datagrid refused as a header "
                            f"(HeterogeneousColumn/every-measure): {_span_line0[:120]}")
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "asserted", "")
                        reports.append(RegionReport(region.kind, "asserted", n, None,
                                                    str(TAB.HierarchicalTable), surface_text,
                                                    htable))
                        continue
                    # BOX-SPLIT § 10.3.4: how many leading lines are header, asked of a reader
                    # only for a region `classify` built — never for a donation, whose row 0 is
                    # the donor's line, already disposed by the donation membrane, and whose rows
                    # outrun its band (`donation.donated_region`). An answer is recorded BEFORE
                    # the emission, because a `0` states its decision as `absent_by`.
                    if donated is None and _lone is None:
                        header_lines, absent_by = _header_lines_decision(
                            region, pdf_path, page_number, brec)
                    else:
                        header_lines, absent_by = 1, None
                    # A BOXHEAD DEEPER THAN THE RECORD PATH CARRIES (R293). The reader counted k > 1
                    # header lines and `assert_record_region` takes 0 or 1, so emitting would
                    # assert lines 2..k as entries — measured on bfs p6 `#table2`: `Cantons`,
                    # `dépendance`, `des jeunes 1` … asserted as `tab:EntryCell`s. The region is
                    # proposed instead, exactly as a tiling failure is, and a reader that can carry
                    # the boxhead (the page's data grid, via adoption) is left free to supersede it.
                    # Gate classification (CLAUDE.md §8): PROCEDURAL, the ask gate's other arm. It
                    # applies the reader's recorded answer and compares it to the path's one header
                    # level; no constant, no geometry.
                    if header_lines > 1:
                        cand_uri = URIRef(f"{doc}#region{idx}")
                        escalate_region(graph, cand_uri, doc, surface_text,
                                        "BOXHEAD_EXCEEDS_RECORD", TAB.RecordTable, 0.4,
                                        page_number)
                        if getattr(band, "unit_markers", ()):
                            _emit_unit_markers(graph, cand_uri, band, None)
                            escalated_total += _marker_word_count(band)
                        escalated_total += sum(len(ln.words) for ln in band.lines)
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "escalated", "BOXHEAD_EXCEEDS_RECORD")
                        reports.append(RegionReport(region.kind, "escalated", 0,
                                                    "BOXHEAD_EXCEEDS_RECORD",
                                                    str(TAB.RecordTable), surface_text))
                        continue
                    # R17 gate (loop J): see the transposed branch above.
                    scratch = Graph()
                    n = assert_record_region(scratch, region, table_uri, doc, page_number,
                                             header_lines=header_lines, absent_by=absent_by)
                    tiles = region_tiles(scratch) if n else None
                    if tiles is not None:
                        brec.record("region_tiles", ["tiles", "does_not_tile"],
                                    "tiles" if tiles else "does_not_tile",
                                    _tiles_rationale(tiles, n, "entries"))
                    if n and not tiles:
                        cand_uri = URIRef(f"{doc}#region{idx}")
                        escalate_region(graph, cand_uri, doc, surface_text,
                                        "REGION_TILING_FAILED", TAB.RecordTable, 0.4, page_number)
                        if getattr(band, "unit_markers", ()):
                            _emit_unit_markers(graph, cand_uri, band, None)
                            escalated_total += _marker_word_count(band)
                        escalated_total += sum(len(ln.words) for ln in band.lines)
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "escalated", "REGION_TILING_FAILED")
                        reports.append(RegionReport(region.kind, "escalated", 0,
                                                    "REGION_TILING_FAILED",
                                                    str(TAB.RecordTable), surface_text))
                    else:
                        graph += scratch
                        if donated is not None:
                            # ONLY an accepted donation is recorded (Global Constraint 6): the
                            # provenance link into the compiled graph, and one decision holon.
                            # A refused donation reaches neither, so the page is isomorphic to
                            # one where nothing was ever proposed.
                            graph.add((table_uri, TAB.headerDonatedBy,
                                       URIRef(f"{doc}#table{donated.donor_index}")))
                            _donor_line0 = " ".join(
                                w.text for w in sorted(bands[donated.donor_index].lines[0].words,
                                                       key=lambda w: w.x0))
                            brec.record(
                                "grid_donation", ["donated", "own_line_0"], "donated",
                                f"read the column labels of band {donated.donor_index}, whose "
                                f"line 0 the page datagrid refused as a header "
                                f"(HeterogeneousColumn/every-measure): {_donor_line0[:120]}")
                        _emit_band_captions(graph, table_uri, band)
                        _emit_unit_markers(graph, table_uri, band, region.grid.boundaries)
                        b = region.grid.boundaries
                        data_cells = [c for c in region.cells if c.row >= header_lines]
                        asserted_total += sum(len(c.words) for c in data_cells if cell_round_trips(c, b))
                        escalated_total += sum(len(c.words) for c in data_cells if not cell_round_trips(c, b))
                        # R176: MIRRORS the emitter — assert_record_region turns every
                        # `row < header_lines` cell into a tab:LabelCell and skips it from the
                        # entry count (holon.py, `def assert_record_region`). 11 corpus bands
                        # dropped 102 words here. The count, never the literal row 0 (box-split
                        # § 10.3.4): with 0 header lines every cell is a data cell and no label
                        # ink is booked; with 1 the two tests are today's `row > 0` / `row == 0`.
                        _a, _e = _book_recovered_ink(
                            band, {w for c in data_cells for w in c.words},
                            (c.bbox for c in region.cells if c.row < header_lines))
                        asserted_total += _a
                        escalated_total += _e
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "asserted", "")
                        reports.append(RegionReport(region.kind, "asserted", n, None,
                                                    str(TAB.RecordTable), surface_text,
                                                    table_uri))
        else:  # UNSUPPORTED_TABLE
            from .matrix import is_matrix_candidate
            is_matrix = is_matrix_candidate(band)
            brec.record("matrix_candidate", ["matrix", "not_matrix"],
                        "matrix" if is_matrix else "not_matrix",
                        "matrix-candidacy oracle read the band as a two-axis matrix header"
                        if is_matrix else
                        "matrix-candidacy oracle found no two-axis matrix header structure")
            if is_matrix:
                from .matrix import classify_matrix
                from .holon import assert_matrix_region
                from .tiling import region_tiles
                mreg = classify_matrix(band)
                table_uri = URIRef(f"{doc}#mtable{idx}")
                scratch = Graph()
                if mreg is not None:
                    n = assert_matrix_region(scratch, mreg, band, table_uri, doc, page_number)
                tiles = region_tiles(scratch) if mreg is not None else None
                if tiles is not None:
                    brec.record("region_tiles", ["tiles", "does_not_tile"],
                                "tiles" if tiles else "does_not_tile",
                                _tiles_rationale(tiles, n, "entries"))
                if mreg is not None and tiles:
                    graph += scratch
                    _emit_band_captions(graph, table_uri, band)
                    _emit_unit_markers(graph, table_uri, band, mreg.grid.boundaries)
                    b = mreg.grid.boundaries
                    _booked = set()
                    for rb in mreg.leaf_rows:
                        for sc in rb.cells:
                            col = column_of((sc.x0 + sc.x1) / 2.0, b)
                            if col in mreg.data_cols:
                                fits = all(b[col] - 0.5 <= w.x0 and w.x1 <= b[col + 1] + 0.5 for w in sc.words)
                                if fits:
                                    asserted_total += len(sc.words)
                                else:
                                    escalated_total += len(sc.words)
                                _booked.update(sc.words)
                    # R176: MIRRORS the emitter — assert_matrix_region's LabelCells are exactly
                    # the `col_tree` and `row_tree` nodes (holon.py:361, :383). This is the
                    # largest of the four sites: 151 of the corpus' 262 dropped words, including
                    # every one of apple p0's 48 and p1's 42. It is also the only site with a
                    # measured ORPHAN — who-wfa's `Year: Month` axis caption, one word per page,
                    # which the column-tree inference leaves unassigned and which now books
                    # escalated instead of vanishing.
                    _a, _e = _book_recovered_ink(
                        band, _booked,
                        [(nd.x0, nd.top, nd.x1, nd.bottom)
                         for nd in tuple(mreg.col_tree) + tuple(mreg.row_tree)])
                    asserted_total += _a
                    escalated_total += _e
                    brec.record("verdict", ["asserted", "escalated", "ignored"],
                                "asserted", "")
                    reports.append(RegionReport(region.kind, "asserted", n, None,
                                                str(TAB.HierarchicalTable), surface_text,
                                                table_uri))
                else:
                    cand_uri = URIRef(f"{doc}#region{idx}")
                    escalate_region(graph, cand_uri, doc, surface_text, "MATRIX_AMBIGUOUS",
                                    TAB.HierarchicalTable, 0.4, page_number)
                    if getattr(band, "unit_markers", ()):
                        _emit_unit_markers(graph, cand_uri, band, None)
                        escalated_total += _marker_word_count(band)
                    escalated_total += sum(len(ln.words) for ln in band.lines)
                    brec.record("verdict", ["asserted", "escalated", "ignored"],
                                "escalated", "MATRIX_AMBIGUOUS")
                    reports.append(RegionReport(region.kind, "escalated", 0, "MATRIX_AMBIGUOUS",
                                                str(TAB.HierarchicalTable), surface_text))
            else:
                # ---- existing Loop 2 hierarchical path, UNCHANGED ----
                from .hierarchical import classify_hierarchical
                from .holon import assert_hier_region
                hreg = classify_hierarchical(band)
                brec.record("hierarchical", ["hierarchical", "not_hierarchical"],
                            "hierarchical" if hreg is not None else "not_hierarchical",
                            f"hierarchical oracle inferred a {len(hreg.tree)}-node header tree"
                            if hreg is not None else
                            "hierarchical oracle inferred no header tree")
                from .headers import merge_tiling_ok
                # LOOP L (AXIOM) — the header-stack law. Under RULED evidence the author drew the
                # columns, so which header row is the leaf and what each row above it is are FACTS
                # (vocab/queries/header-row-role.rq), not reading judgments. Tried FIRST because a
                # derivable answer outranks a proposal (§8: the default is semantic). It abstains
                # unless the band is ruled, the leaf row aligns 1:1 with the ruled columns, and the
                # derived reading passes the SHACL tiling+conservation oracle — so every borderless
                # region, and every ruled region whose rows are all genuine levels, reaches the
                # unchanged branches below exactly as before.
                ruled_reading = None
                if hreg is not None:
                    from .ruledroles import resolve_ruled_header_rows
                    table_uri = URIRef(f"{doc}#htable{idx}")
                    ruled_scratch = Graph()
                    # LOOP M: the carried reading, present only for a band the continuation AXIOM
                    # recognized (see the parameter's docstring). `.get` is the whole guard —
                    # every other band, and every page the driver did not recognize, passes None.
                    _hext = []
                    ruled_reading = resolve_ruled_header_rows(
                        ruled_scratch, hreg, band, table_uri, doc, page_number,
                        carried=(carried_header_roles or {}).get(idx), header_extents=_hext)
                if ruled_reading is not None:
                    n_ruled, reading = ruled_reading
                    graph += ruled_scratch
                    _emit_band_captions(graph, table_uri, band)
                    _emit_unit_markers(graph, table_uri, band, hreg.grid.boundaries)
                    _a, _e = _book_hier_band(band, n_ruled, _hext)
                    asserted_total += _a
                    escalated_total += _e
                    brec.record("verdict", ["asserted", "escalated", "ignored"],
                                "asserted", "")
                    reports.append(RegionReport(region.kind, "asserted", n_ruled, None,
                                                str(TAB.HierarchicalTable), surface_text,
                                                table_uri, reading))
                elif hreg is not None and not merge_tiling_ok(hreg.tree, hreg.grid):
                    table_uri = URIRef(f"{doc}#htable{idx}")
                    resolved = None
                    _hext = []
                    if span_proposer is not None:
                        from .span import resolve_ambiguous_merge
                        resolved = resolve_ambiguous_merge(
                            graph, hreg, band, table_uri, doc, page_number, span_proposer,
                            _hext)
                    if resolved is None and row_role_proposer is not None:
                        # Loop C NEURAL slice. The narrow-flank resolver keeps priority: it fires
                        # on an explicit ambiguous_flank flag, a strictly narrower trigger. This
                        # handles the general tiling failure (caption / wrap-continuation rows).
                        from .rowrole import resolve_header_row_roles
                        _hext = []                    # a refused span reading carried nothing
                        resolved = resolve_header_row_roles(
                            graph, hreg, band, table_uri, doc, page_number, row_role_proposer,
                            _hext)
                    if resolved is not None:
                        n, _promos = resolved
                        _emit_band_captions(graph, table_uri, band)
                        _emit_unit_markers(graph, table_uri, band, hreg.grid.boundaries)
                        _a, _e = _book_hier_band(band, n, _hext)
                        asserted_total += _a
                        escalated_total += _e
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "asserted", "")
                        reports.append(RegionReport(region.kind, "asserted", n, None,
                                                    str(TAB.HierarchicalTable), surface_text,
                                                    table_uri))
                    else:
                        cand_uri = URIRef(f"{doc}#region{idx}")
                        escalate_region(graph, cand_uri, doc, surface_text, "MERGE_AMBIGUOUS",
                                        TAB.HierarchicalTable, 0.4, page_number)
                        if getattr(band, "unit_markers", ()):
                            _emit_unit_markers(graph, cand_uri, band, None)
                            escalated_total += _marker_word_count(band)
                        escalated_total += sum(len(ln.words) for ln in band.lines)
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "escalated", "MERGE_AMBIGUOUS")
                        reports.append(RegionReport(region.kind, "escalated", 0, "MERGE_AMBIGUOUS",
                                                    str(TAB.HierarchicalTable), surface_text))
                elif hreg is not None:
                    table_uri = URIRef(f"{doc}#htable{idx}")
                    # THE MEMBRANE BACKSTOP (loop G attempt 2): assert into a SCRATCH graph and
                    # let region_tiles dispose it, exactly as the matrix and row-hier paths
                    # already do. The PLAIN HIERARCHICAL path wrote directly into the graph —
                    # which is why a defective region here CRASHED compile_tables at final
                    # validation (attempt 1's counter-example) instead of escalating.
                    # Loop J closed R17: the record and transposed paths now carry the same gate.
                    from .tiling import region_tiles
                    scratch = Graph()
                    _hext = []
                    n = assert_hier_region(scratch, hreg, band, table_uri, doc, page_number,
                                           _hext)
                    tiles = region_tiles(scratch) if n else None
                    if tiles is not None:
                        brec.record("region_tiles", ["tiles", "does_not_tile"],
                                    "tiles" if tiles else "does_not_tile",
                                    _tiles_rationale(tiles, n, "body tokens"))
                    if n and not tiles:
                        cand_uri = URIRef(f"{doc}#region{idx}")
                        escalate_region(graph, cand_uri, doc, surface_text,
                                        "REGION_TILING_FAILED", TAB.HierarchicalTable, 0.4, page_number)
                        if getattr(band, "unit_markers", ()):
                            _emit_unit_markers(graph, cand_uri, band, None)
                            escalated_total += _marker_word_count(band)
                        escalated_total += sum(len(ln.words) for ln in band.lines)
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "escalated", "REGION_TILING_FAILED")
                        reports.append(RegionReport(region.kind, "escalated", 0,
                                                    "REGION_TILING_FAILED",
                                                    str(TAB.HierarchicalTable), surface_text))
                    else:
                        # n == 0 keeps main's behavior byte-identical: assert_hier_region already
                        # wrote its ROUND_TRIP_FAIL escalation into scratch; merge and report as
                        # before. A tiling region merges exactly as it always did.
                        graph += scratch
                        if n:
                            _emit_band_captions(graph, table_uri, band)
                            _emit_unit_markers(graph, table_uri, band, hreg.grid.boundaries)
                        _a, _e = _book_hier_band(band, n, _hext)
                        asserted_total += _a
                        escalated_total += _e
                        # No escalate_region() call on this path (n == 0 short-circuits the
                        # gate above), so the honest rationale is "" even when the verdict
                        # itself is "escalated" (ROUND_TRIP_FAIL never reaches escalate_region).
                        brec.record("verdict", ["asserted", "escalated", "ignored"],
                                    "asserted" if n else "escalated", "")
                        reports.append(RegionReport(
                            region.kind,
                            "asserted" if n else "escalated",
                            n,
                            None if n else "ROUND_TRIP_FAIL",
                            str(TAB.HierarchicalTable),
                            surface_text,
                            table_uri if n else None,
                        ))
                else:
                    # Not hierarchical — escalate whole region in-band
                    cand_uri = URIRef(f"{doc}#region{idx}")
                    escalate_region(graph, cand_uri, doc, surface_text,
                                    reason="KIND_NOT_SUPPORTED",
                                    anchor=TAB.HierarchicalTable, confidence=0.4, page=page_number)
                    if getattr(band, "unit_markers", ()):
                        _emit_unit_markers(graph, cand_uri, band, None)
                        escalated_total += _marker_word_count(band)
                    tokens = sum(len(ln.words) for ln in band.lines)
                    escalated_total += tokens
                    brec.record("verdict", ["asserted", "escalated", "ignored"],
                                "escalated", "KIND_NOT_SUPPORTED")
                    reports.append(RegionReport(region.kind, "escalated", 0,
                                                "KIND_NOT_SUPPORTED",
                                                str(TAB.HierarchicalTable), surface_text))

    # --- DATA-GRID FALLBACK (spec 2026-08-08-data-grid-types-elements-axioms.md §8.18)
    #
    # Only where the shipped path asserts NOTHING. Measured on the corpus, the two paths
    # segment cells differently — on the stem they share 441 cells with 59 old-only and
    # 51 new-only, because the ruled path re-extracts by drawn columns while the data
    # grid reads ink runs. Replacing wholesale would churn the one document with an
    # adjudicated floor (0.95) for no measured gain, so it does not replace: it fills in
    # where the page currently yields zero cells (apple page 1, ons page 7, cbh).
    #
    # The gate is NOTHING AT ALL — no assertion and no escalation. Not merely "asserted
    # nothing": a page that ESCALATED has already accounted for its ink, and appending a
    # reading there does two forbidden things. It masks an honest escalation, which §7
    # and the fluent-reader invariant require be FIXED rather than papered over. And it
    # DOUBLE-COUNTS — those lines' tokens are already in escalated_total, so adding them
    # to asserted_total inflates the ratio. Measured: apple page 1 reported 0.5941 under
    # the broader gate, a number in which the same tokens sat on both sides.
    #
    # Found by the suite, not by reasoning: four escalation-path tests failed because a
    # second region appeared on a page they had pinned to exactly one.
    if datagrid_fallback and asserted_total == 0 and escalated_total == 0:
        from .datagrid import derive_data_grids, emit_data_grid
        from .bands import Band
        _lines = [ln for ln in text_lines(extract_words(pdf_path, page_number))
                  if ln.words]
        _lines.sort(key=lambda ln: ln.top)
        # Every grid on the page (R290), each its own region; numbered as adoption numbers them.
        for _k, _grid in enumerate(derive_data_grids(pdf_path, page_number), start=1):
            _before = len(list(graph.subjects(RDF.type, TAB.EntryCell)))
            _grid_uri = emit_data_grid(graph, _grid, _lines, doc, page_number,
                                       URIRef(f"{doc}#p{page_number}-datagrid-{_k}")
                                       if _k > 1 else None)
            _cells = len(list(graph.subjects(RDF.type, TAB.EntryCell))) - _before
            _tokens = sum(len(_lines[i].words) for i in _grid.rows)
            # CLOSE THE LAST BAND'S SLOT BEFORE this region's ink is added (R224 D2). The ledger
            # snapshots at the TOP of each band's turn and differences, so the mark appended here
            # is the one that closes band `len(bands)-1`; appending it AFTER `asserted_total +=
            # _tokens` booked this grid's tokens onto that band — 285 words onto a 6-word ignored
            # prose band on ons p7, 286 on p8 — while the grid's own report booked 0. Totals were
            # preserved either way, which is why no score moved and no sum identity caught it.
            band_marks.append((asserted_total, escalated_total))
            asserted_total += _tokens
            # R301: this region's own lines (`_grid.rows`) and their exact text (R318), so the
            # producer guard (`ruleguard.guard`) can escalate THIS region without re-deriving the
            # grid, and `adoption.build_ledger` can join it back to the page's `_lines`.
            _grid_lines = tuple(_lines[i] for i in _grid.rows)
            _grid_text = band_text(Band(lines=_grid_lines,
                                        top=_grid_lines[0].top, bottom=_grid_lines[-1].bottom))
            reports.append(RegionReport(RegionKind.RECORD_TABLE, "asserted", _cells,
                                        None, str(TAB.DataGrid), _grid_text,
                                        table_uri=_grid_uri,
                                        line_indices=tuple(_grid.rows)))

    band_marks.append((asserted_total, escalated_total))
    from dataclasses import replace as _dc_replace
    reports = [_dc_replace(r,
                           tokens_asserted=band_marks[i + 1][0] - band_marks[i][0],
                           tokens_escalated=band_marks[i + 1][1] - band_marks[i][1])
               for i, r in enumerate(reports)]

    # R301 (spec 2026-10-08-r301-producer-guard-design.md § 2.1 steps 3-4): the PRODUCER now
    # withdraws and escalates a table whose cell an author's rule separates, before the adoption
    # gate below ever sees it — the membrane used to be the first and only place this was caught,
    # raising `MembraneRefusal` well after the per-band totals (and `tokens_asserted`/
    # `tokens_escalated` above) had already been fixed. `carry_from_pdf` runs here (idempotent,
    # G4) so the guard's select — read from `tab:RuleSeparatedInkShape` itself (`ruleguard._select`)
    # — has the rule-ink facts it reads on THIS graph, not only on the one the later, unconditional
    # call at the bottom of this function carries them onto. Imported function-locally: `ruleguard`
    # imports `document`, which imports this module at top level (handoff U4).
    from .ruleink import carry_from_pdf
    from .ruleguard import guard
    carry_from_pdf(graph, str(doc), pdf_path)
    reports, asserted_total, escalated_total = guard(
        graph, reports, asserted_total, escalated_total, doc, page_number)

    # --- ADOPTION (R73). A page that read NOTHING and escalated everything is a total
    # failure of the shipped reader, and where the data grid reads it completely the
    # escalation is superseded rather than supplemented. Withdrawal is exact: the page's
    # graph is rebuilt from the grid alone, so no token is ever counted on both sides —
    # the defect that made the first wiring's 0.5941 meaningless.
    #
    # Warranted by an oracle, not by preference: apple page 1 is transcribed at 28 entry
    # rows and the grid reads 28 of 28 with nothing leaked, while the pipeline asserts
    # zero cells there.
    #
    # OFF by default at PAGE scope, and the reason is NOT the one this comment used to give.
    # The old reason — "the driver compiles each page standalone before re-compiling
    # continuation pages" — is MEASURED FALSE: `document.compile_document` makes ONE pass and
    # page N-1's carried reading is an INPUT to page N's compile, so forcing adoption on every
    # page leaves the stem document byte-identical at 0.9654553611484971 (read 2026-08-20).
    #
    # The real reason is the REFUSAL BRANCH, and its FIRST half is structural, not numeric: a
    # single-page compile is INCAPABLE OF CHAINING AT ALL — `CompilationReport` carries no chain
    # concept; chains exist only on the driver's `DocumentReport`. Whatever a page scores
    # standalone, it can never see the pages it continues onto.
    #
    # The score corroborates it, SAME PAGE under both scopes: stem p1 standalone with adoption
    # scores 0.9588 (measured this loop), against 0.9706 for the driver's own reading of that
    # same page 1 (Loop M, recorded at docs/superpowers/residues.md R29). Page scope is refused
    # not because the isolated reading would score deceptively HIGHER, but because it scores
    # measurably LOWER. NB the two COUNTS are not comparable and are not compared: R29's figure
    # is 825 TOKENS asserted under the driver, the standalone figure is 811 CELLS — only the two
    # scores share a scale. At document scope the whole stem is one chain of 3, 2152 cells, at
    # 0.9654553611484971 (read 2026-08-20). Pinned by tests/test_corpus_stem.py::
    #     test_page_scope_adoption_would_have_taken_the_page_the_driver_reads
    # (whose assertion pins the full-precision document floor, not the 4-decimal 0.9706).
    #
    # Adoption is therefore the DOCUMENT's last reader (`document.compile_document`), and this
    # flag stays the explicit page-scope API that measurement needs.
    #
    # IT RUNS HERE — AFTER the per-band differencing above and BEFORE the score — and the
    # position is load-bearing, not cosmetic. `RegionReport.tokens_escalated` defaults to 0
    # and the differencing block is the ONLY place it is ever set, so a branch placed before
    # it would hand `build_ledger` a `reports` list in which every band reads 0 escalated
    # tokens. The ledger's untouched-band term would then contribute nothing and an escalated
    # band the grid never touched would have its ink vanish from the denominator — the page
    # scoring higher than it read, the exact failure this loop exists to prevent. Running
    # afterwards also leaves `band_marks` untouched, so the differencing block's
    # `len(reports) == len(band_marks) - 1` invariant is not something adoption has to repair.
    # The move is behaviour-preserving for every other path: this branch's gate
    # (escalated_total > 0) and the fallback's (escalated_total == 0) are mutually exclusive,
    # so neither can now observe the other's writes any more than it could before.
    # THE PRECONDITION WIDENED 2026-09-14 (R225 arm B, D2 — spec
    # `2026-09-14-the-gate-not-the-predicate-design.md` § 2). It was
    # `asserted_total == 0 and escalated_total > 0`: adoption only where the page read NOTHING.
    # That absence test was an adequate proxy for "the bands failed" only while they failed
    # TOTALLY — a page holding a PARTIAL band reading and a COMPLETE grid reading is excluded by
    # the partial reading merely existing, which is the defect. `escalated_total > 0` STAYS: a
    # page that left no ink unread has nothing for the grid to supersede, and it is what keeps
    # the fallback's gate (`escalated_total == 0`) mutually exclusive with this one.
    #
    # ABSENCE IS REPLACED BY AN ORDINAL COMPARISON OF UNREAD INK, never by a cell count: the two
    # paths SEGMENT cells differently (`:1334-1339`), so more cells is not a better reading —
    # measured at baseline, a cell-count predicate fires on 12 pages including graincorp-capacity
    # p0, which reads perfectly (spec § 4 D2). The quantity both sides agree on is the ink each
    # leaves UNREAD: the bands leave `escalated_total`, the adopted page would leave
    # `_led.escalated_tokens`. Adopt only when the grid leaves strictly less.
    #
    # Gate classification (CLAUDE.md §8): PROCEDURAL, and irreducible for the same reason
    # `build_ledger` is — it is an exact integer comparison of two token counts this function has
    # already derived, carrying no threshold, no tolerance and no tuned constant. STRICTLY less,
    # so a tie refuses: a grid that reads no more of the unread ink than the bands did is not a
    # better reader, and refusing on equality keeps adoption from churning a page for nothing.
    adoption = "not_opened"                # § 2.5: overwritten only where the gate opens
    if datagrid_adopt and escalated_total > 0:
        from .adoption import build_ledger
        from .datagrid import derive_data_grids as _dgs, emit_data_grid as _emit
        _grids = _dgs(pdf_path, page_number)
        if _grids:
            _lines = sorted([ln for ln in text_lines(extract_words(pdf_path, page_number))
                             if ln.words], key=lambda ln: ln.top)
            # THE GRID'S BOXHEAD (2026-09-18). `datagrid.py` derives entries and no header, so an
            # adopted grid asserted cells with coordinates and no column identity — ons: 552 cells,
            # 0 labels, and all 175 of its escalated tokens were header ink nothing read. The
            # refused block above the first row is read by a NEURAL worker (recorded, replayed
            # offline, disposed by the grid's own columns on every compile — `boxhead.py`). A
            # header line READ IN FULL joins the admitted lines, so the line-granular ledger
            # below books it exactly as it books a data row: its band is touched, its ink is
            # asserted, anything unread beside it stays residue. With no recording and no live
            # reader `_hdr` is empty and this is the identity.
            #
            # EVERY GRID ON THE PAGE (R290). Each grid reads its own boxhead and carries its own
            # header lines; the ledger books their union, so a line is counted once whichever
            # grid read it. Each grid's OWN ledger names the bands that grid touched, which is
            # what the document driver attributes supersession by.
            #
            # THE GRID'S OWN CAPTION (R336, spec 2026-10-24 § 3.4). After the boxhead is read and
            # its spanners disposed (R334: survivors are in `_boxhead.spanners` and
            # `carried_lines` already counts their words), a SEPARATE NEURAL worker is asked which
            # of the block's leftover lines are the table's title and unit line (`caption.py`,
            # recorded, replayed offline, disposed on every compile). A disposed caption line joins
            # the grid's read lines exactly as a header line does, and is emitted as a
            # `tab:RegionCaption` beside the boxhead. With no recording and no live reader the
            # worker returns `()` and this is the identity for captions.
            from .boxhead import (carried_lines, default_reader, emit_boxhead, header_block,
                                  read_grid_boxhead)
            from . import caption as _caption
            _reader = default_reader()
            _cap_reader = _caption.default_reader()
            _read = []                          # (grid, block, boxhead, captions, read lines)
            for _grid in _grids:
                _block = header_block(_lines, _grid)
                _boxhead = read_grid_boxhead(pdf_path, page_number, _lines, _grid, _reader)
                _caps = _caption.read_grid_captions(pdf_path, page_number, _lines, _grid,
                                                    _boxhead, _cap_reader)
                _read.append((_grid, _block, _boxhead, _caps,
                              tuple(_grid.rows) + carried_lines(_lines, _block, _boxhead)
                              + _caps))
            _led = build_ledger(_lines, tuple(j for *_, rl in _read for j in rl),
                                bands, reports)
        else:
            _led = None
        if _led is not None and _led.escalated_tokens < escalated_total:
            # WHAT `rep.graph` IS AUTHORITATIVE FOR AT PAGE SCOPE (final review I2). The rebuild
            # discards every pass-1 escalation candidate on the page, including those of bands
            # the grid never TOUCHED — whose tokens `build_ledger` still books
            # (`adoption.py:90-93`, the untouched term). So for an untouched escalated band the
            # returned report books escalated ink that nothing in this graph escalates: at PAGE
            # scope `rep.graph` is authoritative for the TOUCHED bands, the grid and the residue,
            # and the REPORT (`RegionReport.tokens_escalated`, kept verbatim for an untouched
            # band) is the authority for the rest. `sum(r.tokens_escalated) == escalated_total`
            # is unaffected — the disagreement is graph-vs-ledger, never ledger-internal.
            #
            # NOT REPAIRED HERE, on purpose. Re-escalating the untouched bands into the rebuilt
            # graph would fix page scope and BREAK document scope: `document.compile_document`
            # withdraws only the SUPERSEDED bands' candidates and merges this graph wholesale
            # (document.py:1445-1447), so the driver's own untouched-band candidate would still
            # be standing under the page doc URI and a re-escalated copy would arrive beside it
            # under the adoption doc URI — two escalating nodes over one band's ink, against a
            # ledger that books it once. That is the double count R73 exists to prevent, moved
            # to the other side. The DOCUMENT path has no gap: it keeps the original page graph.
            #
            # MEASURED, so the exposure is stated rather than assumed: on both adopting pages in
            # the corpus the untouched term is EMPTY. stem p1 (`compile_tables(STEM, 1,
            # validate_shapes=False, datagrid_adopt=True)`) has exactly one escalated band
            # (region 1, REGION_TILING_FAILED) and the grid touches it — the other two bands are
            # `ignored` at 0 escalated tokens — leaving 1025 asserted / 44 escalated at 0.9588,
            # all 44 of them the grid's OWN residue candidate, which the rebuild does emit.
            # apple p1 likewise. Registered as residue R83.
            #
            # BUILT UNDER A LOCAL NAME, INSTALLED ONLY AFTER THE GUARD (R301, spec § 2.1 step 5).
            # `graph = Graph()` used to be the install itself, so nothing could refuse the rebuild
            # once it had begun. `_new` is the page graph rebuilt from the grids alone; `graph`,
            # `reports` and both totals keep their pre-adoption values until the select is empty.
            _new = Graph()                    # withdrawal: the page graph is rebuilt
            # The first grid keeps the URI a one-grid page has always had; a further grid is
            # numbered from 2, so no single-grid page mints a different triple.
            _emitted = []                                # (uri, cells, read lines)
            for _k, (_grid, _block, _boxhead, _caps, _rl) in enumerate(_read, start=1):
                _before = len(list(_new.subjects(RDF.type, TAB.EntryCell)))
                _grid_uri = _emit(_new, _grid, _lines, doc, page_number,
                                  URIRef(f"{doc}#p{page_number}-datagrid-{_k}")
                                  if _k > 1 else None)
                emit_boxhead(_new, _grid_uri, _lines, _block, _boxhead, page_number)
                # UNMEASURED: two grids whose header blocks overlap could each dispose one page line
                # as a caption, and it would be emitted under both grid URIs. The ledger unions read
                # lines, so nothing is double-counted; only the graph would carry the line twice.
                # No such page is known in the corpus.
                _caption.emit_captions(_new, _grid_uri, _lines, _caps, page_number, _block)
                _emitted.append((_grid_uri,
                                 len(list(_new.subjects(RDF.type, TAB.EntryCell))) - _before,
                                 _rl))
            # THE ADOPTION SITE'S GUARD: the same select the pre-adoption guard and the membrane
            # run (`ruleguard.rule_separated_cells`, read from `tab:RuleSeparatedInkShape`), over
            # the NEW graph once `carry_from_pdf` has given it the rule-ink facts the select joins
            # on. Any cell refuses the adoption WHOLE, never grid by grid: the ledger was computed
            # once over every grid (R290), so withdrawing one would void the comparison the gate
            # made (spec § 2.1; grid by grid is § 7). AXIOM consumer (spec § 3) — the select
            # decides; this line only records it. Called through the module so the guard and this
            # site resolve one name.
            from . import ruleguard as _rg
            carry_from_pdf(_new, str(doc), pdf_path)
            adoption = "guard_refused" if _rg.rule_separated_cells(_new) else "adopted"
        elif _led is not None:
            adoption = "ledger_refused"
        if adoption == "adopted":
            graph = _new
            # THE LEDGER IS LINE-GRANULAR (spec §5.3). Zeroing `escalated_total` would score
            # the page 1.0000 whatever the grid missed; withdrawing band-by-band would count
            # the read lines twice (0.594). Only the line is a unit both sides agree on.
            # PROCEDURAL and justified (CLAUDE.md §8): exact counting over line-index sets,
            # no threshold and no tolerance — see adoption.build_ledger's classification.
            asserted_total = _led.asserted_tokens
            escalated_total = _led.escalated_tokens
            # Band index IS region index: touched bands are SUPERSEDED in place, untouched
            # bands keep their report verbatim, and the grid (plus any residue) is appended.
            # The predicate is `tokens_escalated > 0`, the SAME one `build_ledger` selects its
            # escalated bands by, and it has to be: the ledger has already turned this band's
            # unread lines into residue, so leaving its own count standing would book that ink
            # twice. Keying on the verdict string here while the ledger keys on the tokens would
            # reopen the invariant sum(r.tokens_escalated) == escalated_total from the other side.
            # WIDENED WITH THE LEDGER, 2026-09-14 (R225 D2), and the comment above says why it
            # HAS to move: `build_ledger` now selects its booked bands by `tokens_asserted +
            # tokens_escalated > 0` (`7f365ce`, spec § 1f), so a TOUCHED band that asserted has
            # already had its unread lines turned into residue and its read lines handed to the
            # grid. Leaving it labelled "asserted" with its own `tokens_asserted` standing would
            # book that ink twice and break `sum(r.tokens_asserted) == asserted_total` from the
            # side nothing tested — every band on an adopting page used to have
            # `tokens_asserted == 0`, which is why the two predicates could differ and not show.
            # `cells` AND `table_uri` GO WITH THE TOKENS, and the reason is the one this comment
            # already gives for the ink: a superseded band's reading was REPLACED. Until the gate
            # widened every superseded band had escalated, so both fields were already empty and
            # the question could not arise. A superseded band that ASSERTED would otherwise keep
            # claiming its cells — `sum(r.cells)` then counts them beside the grid's, the cell-level
            # form of the double count this branch exists to prevent (apple p2 would read 90 = 87
            # + 3, bfs p5 411 = 404 + 7) — and keep naming a table that is in NO graph: the page
            # rebuild discards it here, and `document.py`'s §1g withdrawal removes it there. The
            # `reason` and the `kind` STAY: those are history, not quantities, and the same
            # distinction the ink half already draws.
            reports_before_adoption = reports
            reports = [
                _dc_replace(r, verdict="superseded", tokens_asserted=0, tokens_escalated=0,
                            cells=0, table_uri=None)
                if i in _led.touched and (r.tokens_asserted + r.tokens_escalated) > 0 else r
                for i, r in enumerate(reports)
            ]
            # THE GRID REGION BOOKS THE ADMITTED LINES ONLY — never `_led.asserted_tokens`.
            # The ledger's asserted term is the PAGE's (admitted lines PLUS the asserted ink of
            # booked bands the grid never touched, whose own reports still carry it), so booking
            # the page total here would count every untouched band's asserted ink twice. Inert
            # until D2: before the gate widened, no band on an adopting page asserted anything,
            # so the second term was identically zero and the two quantities were the same number.
            # With more than one grid, each region books the admitted lines IT read: the union
            # partitions `_led.admitted`, because the grids' rows are disjoint by construction
            # (`derive_data_grids`) and a carried header line sits above its own grid's body.
            _superseded_now = {i for i in _led.touched
                               if (reports_before_adoption[i].tokens_asserted
                                   + reports_before_adoption[i].tokens_escalated) > 0}
            for _grid_uri, _cells, _rl in _emitted:
                _own = set(_rl) & set(_led.admitted)
                _mine = build_ledger(_lines, _rl, bands, reports_before_adoption).touched
                reports.append(RegionReport(RegionKind.RECORD_TABLE, "asserted", _cells,
                                            None, str(TAB.DataGrid), "",
                                            table_uri=_grid_uri,
                                            tokens_asserted=sum(len(_lines[j].words)
                                                                for j in _own),
                                            supersedes=tuple(sorted(
                                                set(_mine) & _superseded_now))))
            if _led.residue:
                _text = "\n".join(" ".join(w.text for w in _lines[j].words)
                                  for j in _led.residue)
                _res_uri = URIRef(f"{doc}#p{page_number}-datagrid-residue")
                escalate_region(graph, _res_uri, doc, _text,
                                "DATAGRID_RESIDUE", TAB.DataGrid, 0.0, page_number)
                reports.append(RegionReport(RegionKind.UNSUPPORTED_TABLE, "escalated", 0,
                                            "DATAGRID_RESIDUE", str(TAB.DataGrid), "",
                                            tokens_escalated=sum(len(_lines[j].words)
                                                                 for j in _led.residue)))

    denom = asserted_total + escalated_total
    if denom:
        score = asserted_total / denom
    else:
        # NOTHING was read. Whether that is right depends on whether there was anything
        # to read, and the page-level grid gate answers exactly that (R72). A page of
        # prose has nothing to read and scores 1.0; a page carrying a table that yielded
        # no cells FAILED, and a failure must not score perfect.
        #
        # Measured before this change: 11 of 27 corpus pages scored a degenerate 1.0 on
        # an empty reading — nine of them correctly (prose the gate discards) and two
        # (ons pages 7 and 8) real tables the reader produced nothing for.
        from .datagrid import page_has_table
        score = 0.0 if page_has_table(pdf_path, page_number) else 1.0

    # Spec 2026-10-08-rule-separated-ink-design.md § 2: carry the author's vertical rules and each
    # cell's glyph extents into the page graph, so tab:RuleSeparatedInkShape can refuse a cell whose
    # ink a rule separates. One seam for every producer (each cell emitter writes tab:onPage beside
    # tab:hasBBox). Runs whether or not shapes are validated, so the returned graph does not depend
    # on the flag; adds nothing on a page with no rule.
    from .ruleink import carry_from_pdf
    carry_from_pdf(graph, str(doc), pdf_path)

    if validate_shapes and (
        any(graph.subjects(RDF.type, TAB.RecordTable))
        or any(graph.subjects(RDF.type, TAB.HierarchicalTable))
    ):
        conforms, text, legs = _validate(graph)
        if not conforms:
            # R131(a) — a PAGE-scope refusal is a membrane verdict too, and now says so by TYPE.
            #
            # Before this, the document seam raised `membrane.MembraneRefusal` and this one raised
            # a bare `AssertionError`, so a caller could not write one `except` clause that sees
            # both scopes: the least-clean document — the one that aborts here, before `_seal` is
            # ever reached — was the one a caller could not recognise as having refused.
            #
            # `str(exc)` is byte-identical to the bare `AssertionError` this replaces, and
            # `MembraneRefusal` is an `AssertionError` subclass whose interceptors in this repo
            # are all isinstance-based (see its docstring), so every existing catcher is unaffected.
            # `legs` is `_validate`'s third element verbatim — the legs that REFUSED — and is
            # never empty here, because a non-conforming verdict from a non-empty `legs` always
            # names at least one refusing leg (the empty-`legs` verdict added for R133 cannot
            # reach this call site: `_validate(graph)` takes the default `("tab", "dec")`).
            #
            # R131(b) — MINTING PAGE-SCOPE MEMBRANE HEALTH — IS NOT DONE HERE. That is the
            # modelling half of the row ("is a page graph a holon with its own membrane health?")
            # and it is `holon:06`'s. `graph` travels with the refusal so that half becomes
            # answerable; it does not answer it. The graph carried here has NO health triple,
            # unlike the document-scope refusal's.
            #
            # Gate classification (CLAUDE.md §8): PROCEDURAL. Exception plumbing over a verdict
            # `_validate` has already decided — same classification, and for the same reason, as
            # `MembraneRefusal` itself.
            from . import membrane          # local, matching `_validate`'s own import idiom
            raise membrane.MembraneRefusal(
                _refusal_message("asserted holon", legs, text), graph, legs)

    return CompilationReport(score, tuple(reports), graph, asserted_total, escalated_total,
                             adoption=adoption)
