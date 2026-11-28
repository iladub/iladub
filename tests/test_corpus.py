"""The manifest-driven corpus battery (spec 2026-08-02 §4): for every manifest
document present in corpus/, compile through the PUBLIC document API and assert the
manifest's expected verdict. Absent documents SKIP visibly; the battery never edits
the manifest (verdict discipline — a verdict change is a measured event a loop
records in a reviewed commit). Engine glue is justified PROCEDURAL (§8).

Run locally: ./.venv/bin/python -m pytest -m corpus tests/test_corpus.py -s
"""
import functools
import hashlib
import signal
import time
from pathlib import Path

import pytest
from rdflib import Graph, Literal, Namespace, RDF, URIRef

REPO = Path(__file__).resolve().parent.parent
CORPUS = REPO / "corpus"
COR = Namespace("https://w3id.org/iladub/corpus#")

MANIFEST_GRAPH = Graph().parse(REPO / "tests" / "corpus-manifest.ttl", format="turtle")

# Wall-clock ceiling per document — test infrastructure, not a tuned semantic
# constant (precedent: tests/etkl/test_derivation_perf.py). Derivation (measured):
# loop N's 180 s figure (tests/test_corpus_stem.py::stem_document) went stale after
# loop O added licence gating; the controller's real-battery run re-measured the
# whole 3-page stem compile at 254.1 s on 2026-08-04 (this machine, post-loop-O) +
# ~26% headroom, adjudicated by François (fix round 1, 2026-08-04). Under the
# fluent-reader invariant (spec §2) a HANG is a harness defect — the alarm turns it
# into a visible failure. R39 (row-group-nesting.rq) is still the dominant cost and
# remains the named perf slice that will lower this. Never raise it to make a
# document pass without adjudication: report the overrun instead — this raise WAS
# adjudicated (see above).
BUDGET_S = 320


def manifest_entries(manifest):
    """The register, read as the oracle it is: one dict per cor:Document (a path, or a parse)."""
    g = manifest if isinstance(manifest, Graph) else Graph().parse(manifest, format="turtle")
    out = []
    for doc in g.subjects(RDF.type, COR.Document):
        def v(p):
            return g.value(doc, p)
        out.append({
            "iri": str(doc),
            "file": str(v(COR.file)),
            "sha256": str(v(COR.sha256)) if v(COR.sha256) is not None else None,
            "verdict": v(COR.expectedVerdict),
            "floor": float(v(COR.scoreFloor)) if v(COR.scoreFloor) is not None else None,
            "contract": str(v(COR.contract)) if v(COR.contract) is not None else None,
            "terms": str(v(COR.terms)) if v(COR.terms) is not None else None,
            "shapes": str(v(COR.shapes)) if v(COR.shapes) is not None else None,
        })
    return sorted(out, key=lambda e: e["file"])


ENTRIES = manifest_entries(MANIFEST_GRAPH)


def require_pinned_edition(entry, corpus_root):
    """Skip (absent / unpinned) or FAIL (edition drift); returns the on-disk path.
    Drift fails rather than skips: measuring an unpinned edition would silently
    decouple the register from the evidence."""
    dest = Path(corpus_root) / entry["file"]
    if not dest.is_file():
        pytest.skip(f"corpus not populated: {entry['file']} (scripts/fetch_corpus.py)")
    if entry["sha256"] is None:
        pytest.skip(f"unpinned edition: {entry['file']} (first fetch, then pin cor:sha256)")
    got = hashlib.sha256(dest.read_bytes()).hexdigest()
    assert got == entry["sha256"], (
        f"{entry['file']}: on-disk edition {got[:12]}… is not the pinned "
        f"{entry['sha256'][:12]}… — refetch, or pin the new edition in a reviewed commit")
    return dest


class _alarm:
    """SIGALRM budget guard (pytest runs us in the main thread)."""

    def __enter__(self):
        signal.signal(signal.SIGALRM, self._fire)
        signal.alarm(BUDGET_S)

    def _fire(self, *_):
        raise AssertionError(
            f"BUDGET EXCEEDED: compile ran past {BUDGET_S}s (R39 family) — "
            f"report the overrun; do not raise the budget")

    def __exit__(self, *_):
        signal.alarm(0)


@functools.lru_cache(maxsize=None)
def _compiled(path: str):
    """One compile per document per session: the stem alone costs ~180 s and the
    grounding test reads the same frozen DocumentReport (loop-M F7 precedent —
    ground_document writes into a caller-supplied graph, never the source)."""
    from iladub.etkl.document import compile_document
    t0 = time.monotonic()
    with _alarm():
        rep = compile_document(path)
    return rep, time.monotonic() - t0


def check_verdict(rep, entry):
    """Assert the manifest's expected verdict against a DocumentReport; returns the
    per-region verdict tuples for the caller's print."""
    verdicts = [(r.kind.name, r.verdict, r.reason)
                for p in rep.pages for r in p.regions]
    if entry["verdict"] == COR.CompilesAbove:
        assert rep.score >= entry["floor"], (
            f"score {rep.score:.4f} < floor {entry['floor']} — do NOT lower the "
            f"floor; report the measured score (Global Constraints)")
        assert any(r.verdict == "asserted"
                   for p in rep.pages for r in p.regions), verdicts
    elif entry["verdict"] == COR.SemanticEscalation:
        assert any(r.verdict == "escalated"
                   for p in rep.pages for r in p.regions), verdicts
    # cor:Unadjudicated: compile returning AT ALL is the gate (never crash, never
    # hang); the printed measurement is adjudication evidence, asserted by no one here.
    return verdicts


@pytest.mark.parametrize("entry", ENTRIES, ids=[e["file"] for e in ENTRIES])
def test_expected_verdict(entry):
    dest = require_pinned_edition(entry, CORPUS)
    try:
        rep, dt = _compiled(str(dest))
    except AssertionError:
        raise
    except Exception as e:
        raise AssertionError(
            f"{entry['file']}: compile CRASHED ({type(e).__name__}: {e}) — a measured "
            f"defect of the compiler, not necessarily your change; check "
            f"docs/superpowers/residues.md (crash class) before debugging") from e
    verdicts = check_verdict(rep, entry)
    print(f"\n{entry['file']}: score={rep.score:.4f} pages={len(rep.pages)} "
          f"chains={[len(c) for c in rep.chains]} wall={dt:.0f}s")
    if entry["verdict"] == COR.Unadjudicated:
        print(f"  UNADJUDICATED — regions: {verdicts}")


@pytest.mark.parametrize(
    "entry", [e for e in ENTRIES if e["contract"]],
    ids=[e["file"] for e in ENTRIES if e["contract"]])
def test_grounding_where_contracted(entry):
    """Spec §4: '+ grounding where a contract exists'. The §3 invariant is the gate:
    every grounded node behind exactly one accountable promotion."""
    from iladub.feed import ground_document
    from iladub.ground import load_contract
    from iladub.propose_ground import FakeGroundingProposer, GroundingProposal

    ILADUB = Namespace("https://w3id.org/iladub#")
    dest = require_pinned_edition(entry, CORPUS)
    rep, _ = _compiled(str(dest))
    contract = load_contract(str(REPO / entry["contract"]))
    terms = Graph().parse(str(REPO / entry["terms"]), format="turtle")
    shapes = Graph().parse(str(REPO / entry["shapes"]), format="turtle")
    abstain = FakeGroundingProposer(GroundingProposal(
        None, "https://example.org/shipping#x", 0.1, "n/a",
        "urn:iladub:suggester/fake"))
    g = Graph()
    # validate_shapes=True IS the promotion-invariant check. The hand-rolled Python loop that
    # used to stand here — `for n in grounded: assert len(list(g.objects(n,
    # ILADUB.wasPromotedBy))) == 1` — was a re-implementation of iladub:GroundedNodeShape
    # (vocab/shapes/iladub-shapes.ttl:37-44). Under CLAUDE.md §8 the shape is the decision and
    # the Python restating it is the defect, so the membrane verdict replaces it: the shape
    # also checks groundsTo and status, which the loop never did.
    result = ground_document(rep.graph, contract, abstain, terms, shapes, g,
                             validate_shapes=True)
    grounded = list(g.subjects(RDF.type, ILADUB.GroundedNode))
    print(f"\n{entry['file']}: records={result.records} grounded={len(grounded)} "
          f"still-quarantined={result.proposed}")
    # A DIFFERENT claim, and it stays: non-vacuity. A membrane cannot tell you the document
    # grounded anything at all — an empty graph conforms.
    assert grounded, "a contracted document must ground SOMETHING"


def test_corpus_coverage_report():
    """Spec §4: absent documents skip WITH A VISIBLE COUNT — this is the count."""
    present = [e["file"] for e in ENTRIES if (CORPUS / e["file"]).is_file()]
    absent = [e["file"] for e in ENTRIES if not (CORPUS / e["file"]).is_file()]
    print(f"\ncorpus coverage: {len(present)}/{len(ENTRIES)} present; absent: {absent}")


# The corpus mark, per test rather than module-wide (R259 § 8.3 seam 3): exactly the three tests
# that read corpus/ (via CORPUS) carry it; the adjudication oracle below reads only committed
# files and carries none. Applied here, after the definitions, rather than as decorators, so the
# edit is line-neutral above this point and no `tests/test_corpus.py:<line>` citation moves.
for _reads_corpus in (test_expected_verdict, test_grounding_where_contracted,
                      test_corpus_coverage_report):
    pytest.mark.corpus(_reads_corpus)

# ---------------------------------------------------------------------------------------------
# D3, the shared oracle (R259, spec 2026-09-18 § 3 D3, § 8, § 8.3). It reads only committed files
# — the manifest and tests/corpus-baseline/ — so it carries NO pytest.mark.corpus (§ 8.3 seam 3)
# and runs in CI. CLAUDE.md § 8: PROCEDURAL test glue; the decision itself is a SPARQL ASK over
# manifest ∪ lifted firings, the same value-equality join cor:DisposalShape uses.
from tests.corpus_firings import firing_pairs, lift_firings, live_pairs  # noqa: E402

BASELINE_DIR = REPO / "tests" / "corpus-baseline"
ADJUDICATED = MANIFEST_GRAPH + lift_firings(MANIFEST_GRAPH, BASELINE_DIR)

# `?v = ?reason` is SPARQL VALUE equality, as in cor:DisposalShape (tests/corpus-shapes.ttl):
# rdflib keeps plain "R" and "R"^^xsd:string as distinct terms, so term identity would refuse
# a disposal the membrane admits; STR() would admit "R"@en, which the membrane refuses.
_DISPOSED = """ASK {
    ?doc <https://w3id.org/iladub/corpus#adjudication> ?a .
    ?a <https://w3id.org/iladub/corpus#disposes> ?v .
    FILTER(?v = ?reason) }"""


def is_disposed(graph, doc, reason):
    """Does `doc` hold an adjudication whose cor:disposes equals `reason` by SPARQL value?"""
    return bool(graph.query(_DISPOSED, initBindings={
        "doc": URIRef(doc), "reason": Literal(reason)}).askAnswer)


def _adjudication_param(doc, reason):
    marks = () if is_disposed(ADJUDICATED, doc, reason) else (pytest.mark.xfail(
        strict=True, reason=f"{reason} fires on {doc} and no adjudication disposes it"),)
    return pytest.param(doc, reason, id=f"{doc.rsplit(':', 1)[-1]}-{reason}", marks=marks)


@pytest.mark.parametrize("doc, reason", [_adjudication_param(d, r)
                                         for d, r in firing_pairs(ADJUDICATED)])
def test_escalation_reasons_are_adjudicated(doc, reason):
    """Every reason that fires (live or superseded) on a corpus document is disposed by an
    adjudication of that document. The lift supplies the firings (never authored); the manifest
    supplies the disposals. Undisposed pairs are strict xfail, so a disposal landing turns its param green
    and a disposal that the body cannot see turns it red."""
    assert is_disposed(ADJUDICATED, doc, reason), (
        f"{reason} fires on {doc} (tests/corpus-baseline/) and no cor:adjudication of that "
        f"document carries cor:disposes \"{reason}\"")


_SIX_SUPERSEDED_ONLY = {
    ("urn:iladub:corpus:apple-fy2026q3-statements", "MATRIX_AMBIGUOUS"),
    ("urn:iladub:corpus:apple-fy2026q3-statements", "REGION_TILING_FAILED"),
    ("urn:iladub:corpus:bfs-population-bilan-2023", "BOXHEAD_EXCEEDS_RECORD"),
    ("urn:iladub:corpus:bfs-population-bilan-2023", "ROUND_TRIP_FAIL"),
    ("urn:iladub:corpus:ons-index-of-services-2026-02", "REGION_TILING_FAILED"),
    ("urn:iladub:corpus:ons-index-of-services-2026-02", "ROUND_TRIP_FAIL"),
}


def test_the_oracle_covers_every_firing_pair():
    """Spec R2, plan Reconciliation 3: the oracle's parameter set is live UNION superseded, and
    the pairs it adds over the live-only set are exactly the six superseded-only ones."""
    live = set(live_pairs(ADJUDICATED))
    assert set(firing_pairs(ADJUDICATED)) - live == _SIX_SUPERSEDED_ONLY
