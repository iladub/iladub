"""Lift corpus firings from the committed corpus baseline JSON into RDF (R259, spec 2026-09-18 § 8).

CLAUDE.md § 8 classification: PROCEDURAL raw extraction. Irreducible to AXIOM because the input
is a JSON file, not a graph -- there is no RDF evidence yet for SPARQL/SHACL to range over; this
step is what makes it. It makes no judgment and carries no tolerance: a region's reason is a
firing iff it fully matches the escalation-constant shape [A-Z][A-Z_]*, and its verdict maps
one-to-one onto a count. Everything decidable afterwards (D1 shape, D2 oracle) is SHACL/SPARQL.

Firings are derived, never authored: nothing here is written to a tracked .ttl.

lift_snapshots (tab:07, spec 2026-10-19 § 4.1 row 3, § 4.3) is the same PROCEDURAL class: it reads a
dated git blob (`git cat-file`) and the first-parent history of origin/main (`git log --raw`) and
emits the facts it finds -- the blob's constant-reason counts, which manifest document its "pdf"
names, and whether the blob is durable. Irreducible to AXIOM for the same reason: git's object store
is not a graph. It judges nothing; admissibility of the disposal over these facts is SHACL (D2).

Loop B (tab:05, spec 2026-10-29 § 5.2, § 3 M2; 2026-11-28): both lifts also emit, per firing, the
0-based page indices (the blob's `pages` order) carrying that reason under any verdict, from the
one shared counting core so the two cannot drift. lift_snapshots now also emits the blob's truth
tables -- one cor:TruthTable per key of `truth`, with the pages `truth_pages` records and one
outcome/count pair per outcome the blob names. Same PROCEDURAL class, for the same reason: the
input is a git blob of JSON, not a graph. It judges nothing -- whether a table proves a reading is
SHACL's question, never the lift's. A blob with `truth` but no `truth_pages` (every blob written
before the pages were recorded) yields no table: pages that were never read are not invented.
"""
from __future__ import annotations

import json
import re
import subprocess
from functools import lru_cache
from collections import Counter
from pathlib import Path

from rdflib import BNode, Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import XSD

COR = Namespace("https://w3id.org/iladub/corpus#")
_CONSTANT = re.compile(r"[A-Z][A-Z_]*")
_REPO = Path(__file__).resolve().parent.parent


def _recorded_in(path: Path) -> str:
    """The path actually read: repo-relative when under the repo, else its absolute path.
    Never a path that was not read (CLAUDE.md principle 7: emit only what the source supports)."""
    resolved = path.resolve()
    try:
        return resolved.relative_to(_REPO).as_posix()
    except ValueError:
        return resolved.as_posix()


def _docs_by_pdf(manifest: Graph) -> dict[str, URIRef]:
    docs: dict[str, URIRef] = {}
    for d, f in sorted(manifest.subject_objects(COR.file)):
        key = "corpus/" + str(f)
        if key in docs and docs[key] != d:
            raise ValueError(f"cor:file {str(f)!r} is claimed by two manifest documents: "
                             f"{sorted([str(docs[key]), str(d)])}")
        docs[key] = d
    return docs


def _count_firings(pdf: str, data: dict) -> tuple[Counter, Counter, dict[str, set[int]]]:
    """The one counting core: constant-reason regions by verdict, and per reason the set of page
    indices (spec M2: a page's index in the blob's `pages` list) carrying it under any verdict.
    Shared by both lifts so their counts and pages cannot drift. One pass, linear in regions."""
    live: Counter = Counter()
    sup: Counter = Counter()
    pages: dict[str, set[int]] = {}
    for index, page in enumerate(data["pages"]):
        for region in page["regions"]:
            reason = region.get("reason")
            if not isinstance(reason, str) or not _CONSTANT.fullmatch(reason):
                continue
            verdict = region.get("verdict")
            if verdict == "escalated":
                live[reason] += 1
            elif verdict == "superseded":
                sup[reason] += 1
            else:
                raise ValueError(
                    f"{pdf}: constant reason {reason} has verdict {verdict!r}, "
                    "expected 'escalated' or 'superseded'")
            pages.setdefault(reason, set()).add(index)
    return live, sup, pages


def _emit_firings(out: Graph, subject, live: Counter, sup: Counter, pages: dict[str, set[int]],
                  recorded_in: str) -> None:
    for reason in sorted(set(live) | set(sup)):
        f = BNode()
        out.add((subject, COR.firing, f))
        out.add((f, RDF.type, COR.Firing))
        out.add((f, COR.reason, Literal(reason)))
        out.add((f, COR.live, Literal(live[reason], datatype=XSD.nonNegativeInteger)))
        out.add((f, COR.superseded, Literal(sup[reason], datatype=XSD.nonNegativeInteger)))
        out.add((f, COR.recordedIn, Literal(recorded_in)))
        for index in sorted(pages[reason]):
            out.add((f, COR.onPage, Literal(index, datatype=XSD.nonNegativeInteger)))


def lift_firings(manifest: Graph, baseline_dir: Path) -> Graph:
    """Return only the lifted triples: one cor:Firing per (document, constant reason)."""
    docs = _docs_by_pdf(manifest)
    scoped: dict[str, tuple[Path, dict]] = {}
    for path in sorted(Path(baseline_dir).glob("*.json")):
        data = json.loads(path.read_text())
        pdf = data.get("pdf")
        if not isinstance(pdf, str) or not pdf.startswith("corpus/"):
            continue
        scoped[pdf] = (path, data)

    orphans = sorted(set(scoped) - set(docs))
    if orphans:
        raise ValueError(f"baseline file(s) with no manifest document: {orphans}")
    missing = sorted(str(docs[p]) for p in set(docs) - set(scoped))
    if missing:
        raise ValueError(f"manifest document(s) with no baseline file: {missing}")

    out = Graph()
    for pdf, (path, data) in sorted(scoped.items()):
        live, sup, pages = _count_firings(pdf, data)
        _emit_firings(out, URIRef(docs[pdf]), live, sup, pages, _recorded_in(path))
    return out


def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise ValueError(f"git {' '.join(args)} failed in {repo}: {r.stderr.strip()}")
    return r.stdout


@lru_cache(maxsize=None)
def _main_blobs(repo: str, main_sha: str, path: str) -> frozenset[str]:
    """Post-image blobs of `path` over origin/main's first-parent history. One query per
    (repo, origin/main sha, path). A --raw line is `:old_mode new_mode old_sha new_sha STATUS\tpath`;
    only the post-image (field 3) counts -- a deletion's pre-image is a blob that is gone, and its
    post-image is all zeros, which is never a blob."""
    out = _git(Path(repo), "log", "--first-parent", "--raw", "--no-abbrev", "--format=",
               main_sha, "--", path)
    blobs = set()
    for line in out.splitlines():
        meta = line.split("\t", 1)[0].split()
        if len(meta) >= 5 and not set(meta[3]) <= {"0"}:
            blobs.add(meta[3])
    return frozenset(blobs)


def _durable(repo: Path, path: str, blob: str) -> bool:
    try:
        if _git(repo, "rev-parse", f"HEAD:{path}").strip() == blob:
            return True
    except ValueError:
        pass                                    # no such path in HEAD's tree: fall to history
    try:
        main_sha = _git(repo, "rev-parse", "--verify", "origin/main").strip()
    except ValueError as e:
        raise ValueError(f"cannot decide durability of {path}@{blob}: origin/main is absent "
                         f"(fetch it; never fall back to HEAD's chain): {e}") from e
    return blob in _main_blobs(str(Path(repo).resolve()), main_sha, path)


def _nonnegative_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def _emit_truth(out: Graph, snap, data: dict, where: str) -> None:
    """One cor:TruthTable per table the blob's `truth` names, with the pages `truth_pages` records
    and one cor:OutcomeCount per outcome. PROCEDURAL extraction-side guards (CLAUDE.md § Producer-
    side guards): the membrane never sees this JSON, so a malformed block fails here, naming the
    snapshot. `truth` without `truth_pages` is an old blob and yields nothing (Review Focus 2)."""
    if "truth_pages" not in data:
        return
    truth, truth_pages = data.get("truth"), data["truth_pages"]
    if not isinstance(truth, dict) or not isinstance(truth_pages, dict):
        raise ValueError(f"snapshot {where}: \"truth_pages\" needs a \"truth\" object beside it, "
                         f"both JSON objects")
    if set(truth) != set(truth_pages):
        raise ValueError(f"snapshot {where}: \"truth\" and \"truth_pages\" name different tables: "
                         f"{sorted(truth)} vs {sorted(truth_pages)}")
    for name in sorted(truth):
        counts, covered = truth[name], truth_pages[name]
        if not isinstance(counts, dict) or not isinstance(covered, list):
            raise ValueError(f"snapshot {where}: table {name!r} needs an outcome object and a "
                             f"page list")
        bad = [x for x in [*counts.values(), *covered] if not _nonnegative_int(x)]
        if bad:
            raise ValueError(f"snapshot {where}: table {name!r} holds a count or page that is not a "
                             f"non-negative int: {bad!r}")
        t = BNode()
        out.add((snap, COR.truth, t))
        out.add((t, RDF.type, COR.TruthTable))
        for index in sorted(set(covered)):
            out.add((t, COR.coversPage, Literal(index, datatype=XSD.nonNegativeInteger)))
        for outcome in sorted(counts):
            oc = BNode()
            out.add((t, COR.outcomeCount, oc))
            out.add((oc, RDF.type, COR.OutcomeCount))
            out.add((oc, COR.outcome, Literal(outcome)))
            # COR["count"], never COR.count: Namespace is a str, so .count is str.count.
            out.add((oc, COR["count"], Literal(counts[outcome], datatype=XSD.nonNegativeInteger)))


def lift_snapshots(manifest: Graph, repo: Path = _REPO) -> Graph:
    """Return only the lifted triples for each cor:judgedAgainst snapshot, attached to the same node:
    its blob's firings (with their pages), its truth tables, cor:snapshotOf, cor:durable."""
    snaps = sorted(set(manifest.objects(None, COR.judgedAgainst)))
    out = Graph()
    if not snaps:
        return out
    docs = _docs_by_pdf(manifest)
    for snap in snaps:
        # PROCEDURAL extraction-side guard (CLAUDE.md principle 8; § Producer-side guards): reading
        # a node's own blob/path literals is irreducibly procedural, and the membrane never sees
        # this lift's input, so fail fast here, naming the snapshot.
        blobs = list(manifest.objects(snap, COR.blob))
        paths = list(manifest.objects(snap, COR.recordedIn))
        if len(blobs) != 1 or len(paths) != 1:
            raise ValueError(f"snapshot {snap}: needs exactly one cor:blob and one cor:recordedIn, "
                             f"got {len(blobs)} and {len(paths)}")
        blob, path = str(blobs[0]), str(paths[0])
        data = json.loads(_git(repo, "cat-file", "-p", blob))
        if not isinstance(data, dict):
            raise ValueError(f"snapshot {path}@{blob}: blob is not a JSON object")
        pdf = data.get("pdf")
        if pdf not in docs:
            raise ValueError(f"snapshot {path}@{blob}: pdf {pdf!r} matches no manifest cor:file")
        live, sup, pages = _count_firings(pdf, data)
        _emit_firings(out, snap, live, sup, pages, f"{path}@{blob}")
        _emit_truth(out, snap, data, f"{path}@{blob}")
        out.add((snap, COR.snapshotOf, URIRef(docs[pdf])))
        out.add((snap, COR.durable, Literal(_durable(repo, path, blob), datatype=XSD.boolean)))
    return out


def live_pairs(graph: Graph) -> list[tuple[str, str]]:
    """Sorted (document IRI, reason) pairs whose cor:live is above zero."""
    pairs = set()
    for doc, f in graph.subject_objects(COR.firing):
        if not isinstance(doc, URIRef):
            continue                            # snapshot nodes are not documents (spec § 8 A8)
        if int(graph.value(f, COR.live)) > 0:
            pairs.add((str(doc), str(graph.value(f, COR.reason))))
    return sorted(pairs)


def firing_pairs(graph: Graph) -> list[tuple[str, str]]:
    """Sorted (document IRI, reason) pairs that fire at all: cor:live + cor:superseded > 0."""
    pairs = set()
    for doc, f in graph.subject_objects(COR.firing):
        if not isinstance(doc, URIRef):
            continue                            # snapshot nodes are not documents (spec § 8 A8)
        if int(graph.value(f, COR["live"])) + int(graph.value(f, COR["superseded"])) > 0:
            pairs.add((str(doc), str(graph.value(f, COR.reason))))
    return sorted(pairs)
