"""captiongroup — caption groups and oracle O1, sibling schema-isomorphism (implicit-entity
resolver, task 3).

Spec: docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md § 5.1 and § 5.4, as
measured in § 12. Both decisions live in SPARQL (AXIOM, derivation form, open world):

- vocab/queries/caption-groups.rq — which captions share one structural position, the
  (stack-or-chain head, tab:captionRow n) pair, members in chain order;
- vocab/queries/leaf-headers.rq — one table's leaf column headers as (column, label) rows.

THIS MODULE IS PROCEDURAL ENGINE GLUE ONLY (CLAUDE.md §8; the fusion.py pattern). It asks rdflib
and assembles the rows into `CaptionGroup` values; it decides nothing geometric and carries no
tolerance or tuned constant. The one comparison it makes, in `siblings_isomorphic`, is EXACT
EQUALITY of two finite multisets of strings plus equality of two integers — decidable exact
arithmetic, irreducible to NEURAL (nothing perceptual) and kept out of SPARQL only because the
per-member rows are already in hand and a multiset equality in SPARQL needs a double NOT EXISTS
over GROUP_CONCATs that states the same thing less legibly. The queries are parsed once, at
import.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.plugins.sparql import prepareQuery

_QUERIES = Path(__file__).resolve().parents[3] / "vocab" / "queries"
CAPTION_GROUPS_RQ = _QUERIES / "caption-groups.rq"
LEAF_HEADERS_RQ = _QUERIES / "leaf-headers.rq"
_CAPTION_GROUPS = prepareQuery(CAPTION_GROUPS_RQ.read_text(encoding="utf-8"))
_LEAF_HEADERS = prepareQuery(LEAF_HEADERS_RQ.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class CaptionGroup:
    """Captions at one structural position.

    `position` = (stack-or-chain head IRI, tab:captionRow n). Each member = (caption IRI,
    caption text, table IRI), in chain order (head first)."""
    position: tuple[str, int]
    members: tuple[tuple[str, str, str], ...]


def caption_groups(graph: Graph) -> list[CaptionGroup]:
    """Every caption group in `graph`, ordered by position. One-member groups are returned too
    (O1 refuses them); a captioned table with no stack and no chain has no position and appears
    in no group. Rows come from caption-groups.rq, already grouped and ordered; this only
    gathers consecutive rows that share a position."""
    groups: dict[tuple[str, int], list[tuple[str, str, str]]] = {}
    for r in graph.query(_CAPTION_GROUPS):
        key = (str(r.pos), int(r.row))
        groups.setdefault(key, []).append((str(r.cap), str(r.text), str(r.table)))
    return [CaptionGroup(position=k, members=tuple(v)) for k, v in groups.items()]


def leaf_header_rows(graph: Graph, table: str) -> list[tuple[str, str]]:
    """The (column IRI, label) rows of `table`'s leaf column headers, from leaf-headers.rq.
    Unordered: the graph carries no column ordinal (spec § 12)."""
    return [(str(r.col), str(r.label))
            for r in graph.query(_LEAF_HEADERS, initBindings={"table": URIRef(table)})]


def siblings_isomorphic(graph: Graph, group: CaptionGroup) -> bool:
    """O1: True iff the group has at least two members and every member's table has the same
    leaf column headers.

    "The same" is EXACT: the multisets of leaf labels are equal. No tolerance. A multiset
    carries both halves of the brief's "label set + leaf count" — its support is the label set
    and its size is the leaf count — and is stricter than the pair: it also refuses
    {A, A, B} against {A, B, B}. It is a
    multiset, not a sequence, because the graph carries no tab:colIndex and the "-cN" IRI
    suffix is a stored label (spec § 12 seam).

    Fewer than two members -> False: a lone caption has no sibling to be isomorphic with.
    A member with no leaf header -> False: two empty schemas are equal vacuously, and equality
    of nothing is no evidence of a shared schema (evidence-positive, CLAUDE.md §8)."""
    if len(group.members) < 2:
        return False
    signatures = []
    for _cap, _text, table in group.members:
        rows = leaf_header_rows(graph, table)
        if not rows:
            return False
        signatures.append(Counter(label for _col, label in rows))
    first = signatures[0]
    return all(sig == first for sig in signatures[1:])
