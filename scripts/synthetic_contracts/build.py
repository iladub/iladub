"""Build the synthetic contract set (spec 2026-10-31 § 4.4, § 4.5, § 6). Licence: Apache-2.0.

`build()` verifies every template against the manifest first (spec § 6: it refuses on a mismatch),
then renders each committed fill in the three flavours and each committed mixed document, writing
`synthetic/out/<doc_id>.pdf` (gitignored) and `examples/synthetic-contracts/truth/<doc_id>.ttl`
(committed). `doc_id` is `<fill-id>.<flavour>`, or the mixed document's id.

A mixed document (`compose`) concatenates parts the set already has (spec § 4.4): their pages are
appended in order (pypdfium2 `import_pages`), and their truth is shifted by the page count before
them (`Truth.shift_pages`). Each component's part ids and parent references are prefixed with its
letter (`a.`, `b.`, ...), so the composed record's part ids stay unique even when a fill is composed
with itself (m3). Value field keys are not prefixed: they name the blank a value fills, and pages
tell the components apart. A mixed record carries no seed (each fill's seed is in its own record)
and no transform (any scan matrix is already applied to its component's boxes and is recorded in
that component's own record). Its review state is "owner-reviewed" only if every component's is.

A component may start part-way down the previous one's last page (`join_mid_page`; the router's
mid-page test, router spec § 7). The previous page's lowest non-space character fixes `y_ink`; the
component's first page is drawn into the band below it as a form XObject, uniformly scaled to fit,
and its truth boxes are mapped by the same scale and offset.

Justified PROCEDURAL (CLAUDE.md § 8): orchestration and PDF assembly — this module MAKES documents
and writes what it made. Nothing here reads a document to decide anything, and there is no
tolerance. The join is irreducible to AXIOM or NEURAL: it is document generation, and the
generator is the one party that is *told* where the second document starts, so it records that as
truth; `y_ink` is measured from the page it is about to draw on (raw extraction), and the scale is
exact arithmetic on it. No reader may call it (A3).
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import pypdfium2 as pdfium
from rdflib import RDF, Graph, Namespace

from scripts.synthetic_contracts.fills import FILLS_DIR, load_fill
from scripts.synthetic_contracts.flavours.formfill import map_parts, render_formfill
from scripts.synthetic_contracts.manifest import (REPO, SYNTH_ROOT, Template, load_manifest,
                                                  template_path, verify)
from scripts.synthetic_contracts.maps import Box, load_map
from scripts.synthetic_contracts.overlay import to_bytes
from scripts.synthetic_contracts.truth import PartTruth, Truth

SYN = Namespace("https://w3id.org/iladub/synthetic#")
EX = REPO / "examples" / "synthetic-contracts"
TRUTH_DIR = EX / "truth"
MIXED_DIR = EX / "mixed"
OUT_DIR = SYNTH_ROOT / "out"
FLAVOURS = ("form-fill", "word-export", "handwriting-scan")
UNFILLED = "unfilled"
LETTERS = "abcdefghijklmnopqrstuvwxyz"


@dataclass(frozen=True)
class Component:
    order: int
    flavour: str          # one of FLAVOURS, or "unfilled"
    fill: str | None      # a fill id, for a filled component
    template: str | None  # a template id, for an unfilled one
    join_mid_page: bool = False  # starts part-way down the previous component's last page


def load_mixed(path: Path) -> list[Component]:
    g = Graph().parse(Path(path), format="turtle")
    (doc,) = list(g.subjects(RDF.type, SYN.MixedDocument))
    out = []
    for n in g.objects(doc, SYN.component):
        fill, tpl = g.value(n, SYN.fillId), g.value(n, SYN.componentTemplate)
        join = g.value(n, SYN.joinMidPage)
        out.append(Component(int(g.value(n, SYN.order)), str(g.value(n, SYN.componentFlavour)),
                             str(fill) if fill is not None else None,
                             str(tpl) if tpl is not None else None,
                             join is not None and bool(join.toPython())))
    out.sort(key=lambda c: c.order)
    for c in out:
        if (c.flavour == UNFILLED) != (c.fill is None) or (c.fill is None) == (c.template is None):
            raise ValueError(f"{path}: component {c.order} must be a fill with a flavour, "
                             "or an unfilled template")
        if c.flavour != UNFILLED and c.flavour not in FLAVOURS:
            raise ValueError(f"{path}: component {c.order}: unknown flavour {c.flavour}")
    return out


def mixed_id(path: Path) -> str:
    g = Graph().parse(Path(path), format="turtle")
    (doc,) = list(g.subjects(RDF.type, SYN.MixedDocument))
    return str(g.value(doc, SYN.mixedId))


def unfilled(t: Template) -> tuple[bytes, Truth]:
    """A template's pages as-is; truth = its map's parts (blanks included), no values."""
    verify(t)
    m = load_map(t.id)
    return template_path(t).read_bytes(), Truth(
        doc_id=f"{t.id}.{UNFILLED}", flavour="form-fill", templates=(t.sha256,), fills=(),
        seed=None, review=m.review, parts=map_parts(m), values=(), transform=None)


def _prefixed(t: Truth, prefix: str) -> Truth:
    return replace(t, parts=tuple(
        PartTruth(prefix + p.id, p.type, p.boxes, None if p.parent is None else prefix + p.parent)
        for p in t.parts))


def _ink_bottom(src: pdfium.PdfDocument) -> float:
    """Top-down bottom of the lowest non-whitespace character on `src`'s last page, in points."""
    page = src[len(src) - 1]
    h = page.get_size()[1]
    tp = page.get_textpage()
    lows = [tp.get_charbox(i)[1] for i in range(tp.count_chars())
            if tp.get_text_range(i, 1).strip()]
    if not lows:
        raise ValueError("join_mid_page: the previous page has no text to measure its ink from")
    return h - min(lows)


def _join_boxes(t: Truth, join_page: int, y_ink: float, s: float, offset: int) -> Truth:
    """Map component b's truth: its first page into the band [y_ink, H] at scale `s`, left edge 0;
    later pages one page less than a plain concatenation would put them."""
    def mv(b: Box) -> Box:
        if b.page != 1:
            return replace(b, page=b.page + offset)
        return Box(join_page, b.x0 * s, y_ink + b.top * s, b.x1 * s, y_ink + b.bottom * s)
    return replace(
        t,
        parts=tuple(replace(p, boxes=tuple(mv(b) for b in p.boxes)) for p in t.parts),
        values=tuple(replace(v, box=mv(v.box)) for v in t.values))


def compose(parts: list[tuple[bytes, Truth]], doc_id: str = "mixed",
            join_mid_page: frozenset[int] = frozenset()) -> tuple[bytes, Truth]:
    """Index k in `join_mid_page` means component k's first page is drawn onto component k-1's
    last page, below its lowest ink; refused when that page has no band left."""
    if not parts or len(parts) > len(LETTERS):
        raise ValueError(f"compose needs 1..{len(LETTERS)} parts, got {len(parts)}")
    if 0 in join_mid_page or not join_mid_page <= set(range(len(parts))):
        raise ValueError(f"join_mid_page {sorted(join_mid_page)}: needs a component to join onto")
    out = pdfium.PdfDocument.new()
    keep, shifted = [], []
    prev: pdfium.PdfDocument | None = None
    for k, (pdf, t) in enumerate(parts):
        src = pdfium.PdfDocument(pdf)
        n = len(src)
        top = max((b.page for p in t.parts for b in p.boxes), default=0)
        top = max([top] + [v.box.page for v in t.values])
        if top > n:
            raise ValueError(f"{t.doc_id}: truth names page {top}, PDF has {n} page(s)")
        if k in join_mid_page:
            assert prev is not None
            if k - 1 in join_mid_page and len(prev) == 1:
                raise ValueError("join_mid_page: cannot measure a page that is itself a join")
            w, h = prev[len(prev) - 1].get_size()
            y_ink = _ink_bottom(prev)
            if y_ink >= h:
                raise ValueError(f"join_mid_page: component {k} has no band, the previous page "
                                 f"is inked to its foot (y_ink {y_ink} >= {h})")
            wk, hk = src[0].get_size()
            s = (h - y_ink) / hk
            if wk * s > w:
                raise ValueError(f"join_mid_page: component {k} scaled by {s:.3f} is wider than "
                                 "the page")
            join_page = len(out)
            page = out[join_page - 1]
            xo = pdfium.PdfMatrix().scale(s, s)  # bottom-up: the band's foot is the page's foot
            obj = src.page_as_xobject(0, out).as_pageobject()
            obj.set_matrix(xo)
            page.insert_obj(obj)
            page.gen_content()
            shifted[-1] = _clip_page(shifted[-1], join_page, y_ink)
            shifted.append(_prefixed(_join_boxes(t, join_page, y_ink, s, join_page - 1),
                                     f"{LETTERS[k]}."))
            out.import_pages(src, list(range(1, n)))
        else:
            shifted.append(_prefixed(t.shift_pages(len(out)), f"{LETTERS[k]}."))
            out.import_pages(src)
        keep.append(src)
        prev = src
    truths = [t for _, t in parts]
    reviews = {t.review for t in truths}
    composed = Truth(
        doc_id=doc_id, flavour="mixed",
        templates=tuple(s for t in truths for s in t.templates),
        fills=tuple(f for t in truths for f in t.fills), seed=None,
        review="owner-reviewed" if reviews == {"owner-reviewed"} else "draft",
        parts=tuple(p for t in shifted for p in t.parts),
        values=tuple(v for t in shifted for v in t.values), transform=None)
    pdf = to_bytes(out)
    del keep
    return pdf, composed


def _clip_page(t: Truth, page: int, y_ink: float) -> Truth:
    """Component a's boxes on the join page end where component b starts."""
    def cut(b: Box) -> Box:
        return replace(b, bottom=min(b.bottom, y_ink)) if b.page == page else b
    return replace(
        t,
        parts=tuple(replace(p, boxes=tuple(cut(b) for b in p.boxes)) for p in t.parts),
        values=tuple(replace(v, box=cut(v.box)) for v in t.values))


def _render(flavour: str, t: Template, fid: str) -> tuple[bytes, Truth]:
    m, f = load_map(t.id), load_fill(fid)
    if flavour == "form-fill":
        return render_formfill(t, m, f)
    if flavour == "handwriting-scan":
        from scripts.synthetic_contracts.flavours.handwriting import render_handwriting
        return render_handwriting(t, m, f)
    if flavour == "word-export":
        from scripts.synthetic_contracts.flavours.wordexport import render_wordexport
        return render_wordexport(t, m, f)
    raise ValueError(f"unknown flavour {flavour}")


def _write(doc_id: str, pdf: bytes, truth: Truth, out_dir: Path, truth_dir: Path) -> Path:
    if truth.doc_id != doc_id:
        raise ValueError(f"truth {truth.doc_id} written as {doc_id}")
    text = truth.to_turtle()
    out = out_dir / f"{doc_id}.pdf"
    out.write_bytes(pdf)
    (truth_dir / f"{doc_id}.ttl").write_text(text, encoding="utf-8")
    print(f"  built {doc_id} ({len(pdfium.PdfDocument(pdf))} pages)")
    return out


class NonDefaultRoot(ValueError):
    pass


def build(root: Path = SYNTH_ROOT) -> list[Path]:
    """Verify every template, then build every fill x flavour and every mixed document.

    `root` must be `SYNTH_ROOT`. The flavours (`render_formfill`, `render_handwriting`,
    `render_wordexport`, Tasks 4 to 6) verify and read their templates under `SYNTH_ROOT`, so any
    other root would verify one set of templates and render another. Rather than widening those
    signatures, `build` refuses it before it verifies or writes anything."""
    if Path(root).resolve() != SYNTH_ROOT.resolve():
        raise NonDefaultRoot(f"build root must be {SYNTH_ROOT}, got {root}: the flavours read "
                             "their templates there, so another root would verify one set of "
                             "templates and render another")
    templates = load_manifest()
    for t in templates.values():  # refuse before writing anything (spec § 6)
        verify(t, root)
    out_dir, truth_dir = OUT_DIR, TRUTH_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    truth_dir.mkdir(parents=True, exist_ok=True)
    made: dict[str, tuple[bytes, Truth]] = {}
    written = []
    for fid in sorted(p.stem for p in FILLS_DIR.glob("*.ttl")):
        t = templates[load_fill(fid).template]
        for fl in FLAVOURS:
            doc_id = f"{fid}.{fl}"
            made[doc_id] = _render(fl, t, fid)
            written.append(_write(doc_id, *made[doc_id], out_dir, truth_dir))
    for spec in sorted(MIXED_DIR.glob("*.ttl")):
        mid = mixed_id(spec)
        comps = []
        for c in load_mixed(spec):
            if c.flavour == UNFILLED:
                comps.append(unfilled(templates[c.template]))
            else:
                comps.append(made[f"{c.fill}.{c.flavour}"])
        joins = frozenset(i for i, c in enumerate(load_mixed(spec)) if c.join_mid_page)
        written.append(_write(mid, *compose(comps, doc_id=mid, join_mid_page=joins),
                              out_dir, truth_dir))
    return written
