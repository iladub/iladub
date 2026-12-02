"""The redundancy-oracle coverage census (spec `docs/superpowers/specs/2026-11-28-redundancy-oracle-design.md`
§ 3 G3, § 10): for each baseline document, how many role-bearing facts today's compile asserts, and how
many of them each carried channel (§ 4) reaches.

    PYTHONPATH=src .venv/bin/python scripts/redundancy_census.py compile <pdf> <out_dir>
    PYTHONPATH=src .venv/bin/python scripts/redundancy_census.py count <out_dir>

`compile` runs ONE document per process (the memory `corpus-runs-are-serial`: one compile at a time,
never beside pytest) and writes its graph as N-Triples. Before writing, it checks the graph's canonical
hash against `tests/corpus-baseline/<stem>.json`'s `graph_sha256`, so the census counts exactly the
graph the committed baseline records, or refuses.

Gate classification (CLAUDE.md § 8): `compile` is PROCEDURAL raw extraction (it calls the existing
compile and writes it down). `count` is AXIOM: SPARQL `SELECT` over the asserted graph, counting only
what the compile asserts. It decides nothing and has no constant.
"""
from __future__ import annotations

import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
BASELINE = REPO / "tests" / "corpus-baseline"


def compile_one(pdf: str, out_dir: str) -> None:
    sys.path.insert(0, str(REPO / "scripts"))
    from corpus_verdict_snapshot import _canonical_hash
    from iladub.etkl.document import compile_document

    stem = pathlib.Path(pdf).stem
    expected = json.loads((BASELINE / f"{stem}.json").read_text())["graph_sha256"]
    rep = compile_document(pdf)
    got = _canonical_hash(rep.graph)
    if got != expected:
        raise SystemExit(f"{stem}: graph hash {got} != baseline {expected}; refusing to census a "
                         "graph the committed baseline does not record")
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rep.graph.serialize(destination=str(out / f"{stem}.nt"), format="nt")
    print(f"{stem}: {len(rep.graph)} triples, hash matches baseline")


PREFIX = "PREFIX tab: <https://w3id.org/iladub/tab#>\n"

# A role-bearing fact: an entry cell addressed by a column and a row, carrying text (spec § 3 G3).
FACT = "?c a tab:EntryCell ; tab:atColumn ?col ; tab:atRow ?row ; tab:cellText ?v ."

# Each channel's reach, as an open-world pattern over the fact's ?c / ?col / ?row: a fact is reached
# only when the second statement is PRESENT (spec § 4). Classes are listed explicitly, because the
# graph carries no vocabulary and no RDFS inference is run here.
CHANNELS = {
    # C0: in-grid arithmetic — the cell is an aggregate or an operand of one, or sits in an
    # aggregation row/column or an operand row. Blind to a consistent column swap (spec § 2).
    "C0": """{ ?c a tab:AggregationCell } UNION { ?agg tab:aggregates ?c . FILTER NOT EXISTS { ?agg a tab:PrintedTotal } }
            UNION { ?row a tab:AggregationRow } UNION { ?row a tab:DetectedAggregationRow }
            UNION { ?row a tab:SectionTotal } UNION { ?aggr tab:aggregates ?row }
            UNION { ?col a tab:AggregationColumn }""",
    # C1u: an operand of a printed total. Bound by arithmetic only — no label (spec § 4) — so it is
    # as blind to M1 as C0.
    "C1u": "{ ?pt a tab:PrintedTotal ; tab:aggregates ?c }",
    # C3 upper bound: the cell's column carries a family. The channel would also need a kind printed
    # in the header to compare it against; this counts only that one side is present.
    "C3": "{ ?col tab:columnFamily ?f }",
}

def _count(g, where: str) -> int:
    q = PREFIX + f"SELECT (COUNT(DISTINCT ?c) AS ?n) WHERE {{ {FACT} {where} }}"
    return int(next(iter(g.query(q)))[0])


def count(out_dir: str) -> None:
    from rdflib import Graph

    rows = []
    for nt in sorted(pathlib.Path(out_dir).glob("*.nt")):
        g = Graph().parse(str(nt), format="nt")
        facts = _count(g, "")
        reach = {k: _count(g, w) for k, w in CHANNELS.items()}
        any_ = _count(g, " UNION ".join(f"{{ {w} }}" for w in CHANNELS.values())) if facts else 0
        pt_preds = sorted({str(r[0]).rsplit("#", 1)[-1] for r in g.query(
            PREFIX + "SELECT DISTINCT ?p WHERE { ?pt a tab:PrintedTotal ; ?p ?o }")}) if facts else []
        n_pt = int(next(iter(g.query(PREFIX + "SELECT (COUNT(?pt) AS ?n) WHERE { ?pt a tab:PrintedTotal }")))[0])
        entry = int(next(iter(g.query(PREFIX + "SELECT (COUNT(DISTINCT ?c) AS ?n) WHERE { ?c a tab:EntryCell }")))[0])
        rows.append({"document": nt.stem, "entry_cells": entry, "facts": facts, **reach, "any": any_,
                     "printed_totals": n_pt, "printed_total_predicates": pt_preds})
    print(json.dumps(rows, indent=1))


def main(argv: list[str]) -> None:
    if len(argv) == 4 and argv[1] == "compile":
        compile_one(argv[2], argv[3])
    elif len(argv) == 3 and argv[1] == "count":
        count(argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
