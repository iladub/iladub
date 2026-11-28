"""The corpus register's membrane (spec 2026-08-02 §4): the tracked manifest conforms
to tests/corpus-shapes.ttl. Always-on — the register is tracked; no network, no corpus/.
Closed-world constraint side of the §8 split: the membrane validates what may enter the
battery; it derives nothing."""
import json
import subprocess
from pathlib import Path

import pytest

from pyshacl import validate
from rdflib import RDF, Graph, Namespace, URIRef
from rdflib.namespace import SH

from tests.corpus_firings import lift_firings, lift_snapshots
from tests.test_corpus_firings import _commit, _commit_json, _git, _publish, _repo

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "tests" / "corpus-manifest.ttl"
SHAPES = REPO / "tests" / "corpus-shapes.ttl"
BASELINE = REPO / "tests" / "corpus-baseline"
BFS = "urn:iladub:corpus:bfs-population-bilan-2023"
ONS = "urn:iladub:corpus:ons-index-of-services-2026-02"

PREFIXES = """@prefix cor: <https://w3id.org/iladub/corpus#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
"""

BASE = ('<urn:x> a cor:Document ; cor:file "f.pdf" ; cor:url "https://example.org/f" ; '
        'cor:series "s" ')


def _conforms(data: Graph):
    ok, _, report = validate(
        data, shacl_graph=Graph().parse(SHAPES, format="turtle"),
        inference="rdfs", advanced=True)
    return ok, report


def _neg(ttl: str):
    ok, report = _conforms(Graph().parse(data=PREFIXES + ttl, format="turtle"))
    assert not ok, f"membrane failed to refuse:\n{ttl}"


def test_manifest_conforms():
    """The manifest is validated TOGETHER with the firings lifted from the committed baseline
    (R259 task 3): cor:DisposalShape joins an authored cor:disposes to a lifted cor:firing, so
    validating the manifest alone would refuse the first real disposal."""
    g = Graph().parse(MANIFEST, format="turtle")
    g += lift_firings(g, BASELINE)
    g += lift_snapshots(g)
    ok, report = _conforms(g)
    assert ok, report


def test_refuses_compilesabove_without_floor():
    _neg(BASE + '; cor:family "health" ; cor:expectedVerdict cor:CompilesAbove ; '
         'cor:sha256 "%s" ; cor:adjudication [ cor:by "x" ] .' % ("0" * 64))


def test_refuses_unknown_family():
    _neg(BASE + '; cor:family "crypto" ; cor:expectedVerdict cor:Unadjudicated .')


def test_refuses_adjudicated_verdict_without_pin():
    _neg(BASE + '; cor:family "health" ; cor:expectedVerdict cor:SemanticEscalation ; '
         'cor:ambiguity "which header row" ; cor:adjudication [ cor:by "x" ] .')


def test_refuses_escalation_without_named_ambiguity():
    _neg(BASE + '; cor:family "health" ; cor:expectedVerdict cor:SemanticEscalation ; '
         'cor:sha256 "%s" ; cor:adjudication [ cor:by "x" ] .' % ("0" * 64))


def test_refuses_partial_contract_triple():
    _neg(BASE + '; cor:family "health" ; cor:expectedVerdict cor:Unadjudicated ; '
         'cor:contract "examples/x.ttl" .')


def test_refuses_malformed_sha256():
    _neg(BASE + '; cor:family "health" ; cor:expectedVerdict cor:Unadjudicated ; '
         'cor:sha256 "not-a-hash" .')


# A reading is the register's machine-readable measurement (vocab/internal/corpus.ttl
# § Readings). These three refusals are what make a row traceable rather than merely
# present: an undated value is not evidence of anything, and a value with neither a
# commit nor a path is a number nobody can check.

READING = ('<urn:x> a cor:Document ; cor:file "f.pdf" ; cor:url "https://example.org/f" ; '
           'cor:series "s" ; cor:family "health" ; cor:expectedVerdict cor:Unadjudicated ; '
           'cor:reading [ a cor:Reading ; %s ] .')


def test_refuses_reading_without_a_date():
    _neg(READING % ('cor:value "0.5"^^xsd:decimal ; cor:recordedIn "docs/x.md"'))


def test_refuses_reading_without_a_value():
    _neg(READING % ('cor:readAt "2026-09-08"^^xsd:date ; cor:recordedIn "docs/x.md"'))


def test_refuses_untraceable_reading():
    """No commit and no path: the value cannot be checked, only believed."""
    _neg(READING % ('cor:value "0.5"^^xsd:decimal ; cor:readAt "2026-09-08"^^xsd:date'))


FIRING = ('<urn:x> a cor:Document ; cor:file "f.pdf" ; cor:url "https://example.org/f" ; '
          'cor:series "s" ; cor:family "health" ; cor:expectedVerdict cor:Unadjudicated ; '
          'cor:firing [ %s ] .')
OK_FIRING = ('cor:reason "KIND_NOT_SUPPORTED" ; cor:live "3"^^xsd:nonNegativeInteger ; '
             'cor:superseded "0"^^xsd:nonNegativeInteger ; '
             'cor:recordedIn "tests/corpus-baseline/f.json"')


def test_admits_a_well_formed_firing():
    ok, report = _conforms(Graph().parse(data=PREFIXES + FIRING % OK_FIRING, format="turtle"))
    assert ok, report


def test_refuses_firing_without_live_count():
    _neg(FIRING % OK_FIRING.replace('cor:live "3"^^xsd:nonNegativeInteger ; ', ''))


def test_refuses_firing_with_a_negative_count():
    _neg(FIRING % OK_FIRING.replace('"0"^^xsd:nonNegativeInteger', '"-1"^^xsd:integer'))


def test_refuses_firing_with_two_reasons():
    _neg(FIRING % (OK_FIRING + ' ; cor:reason "DATAGRID_RESIDUE"'))


def test_refuses_untraceable_firing():
    _neg(FIRING % OK_FIRING.replace(' ; cor:recordedIn "tests/corpus-baseline/f.json"', ''))


# D2 (spec 2026-09-18 § 3 as strengthened by § 8; rewritten by spec 2026-10-19 § 4.4, R323): a
# disposal is judged against its OWN dated, durable snapshot of the baseline, never the current one.
# The negatives inject into the REAL manifest's bfs / ons documents, with the REAL lifted firings.
COR = Namespace("https://w3id.org/iladub/corpus#")
M1 = "cor:disposes without exactly one cor:judgedAgainst snapshot"
M2 = "cor:judgedAgainst names a snapshot of a different document than the one holding this adjudication"
M3 = "cor:judgedAgainst names a snapshot that is not durable on main"
M4 = ("cor:disposes names a reason with no LIVE cor:firing in the snapshot this adjudication "
      "was judged against")


def _d2_refusals(g: Graph, focus=None) -> set[str]:
    """The sh:resultMessage of every result whose source shape is cor:DisposalShape or one of its
    sh:property shapes: WHICH constraint refused, not merely that something did. `focus`, when
    given, keeps only results whose sh:focusNode is that adjudication."""
    shapes = Graph().parse(SHAPES, format="turtle")
    D = COR.DisposalShape
    own = {D, *shapes.objects(D, SH.property)}
    _, rg, _ = validate(g, shacl_graph=shapes, inference="rdfs", advanced=True)
    return {str(m) for r in rg.subjects(RDF.type, SH.ValidationResult)
            if rg.value(r, SH.sourceShape) in own
            and (focus is None or rg.value(r, SH.focusNode) == focus)
            for m in rg.objects(r, SH.resultMessage)}


def _baseline_path(doc_iri: str) -> str:
    g = Graph().parse(MANIFEST, format="turtle")
    pdf = "corpus/" + str(g.value(URIRef(doc_iri), COR.file))
    for p in sorted(BASELINE.glob("*.json")):
        if json.loads(p.read_text()).get("pdf") == pdf:
            return p.relative_to(REPO).as_posix()
    raise AssertionError(f"no baseline file for {doc_iri}")


def _with_disposal(doc_iri: str, reason: str, snapshot_of: str | None = None) -> Graph:
    """The real manifest plus an injected disposal judged against a durable snapshot of
    `snapshot_of or doc_iri`'s baseline file at HEAD's blob. The lifts run AFTER the injection:
    the injected judgedAgainst node does not exist before it."""
    path = _baseline_path(snapshot_of or doc_iri)
    blob = subprocess.run(["git", "-C", str(REPO), "rev-parse", f"HEAD:{path}"], check=True,
                          capture_output=True, text=True).stdout.strip()
    g = Graph().parse(MANIFEST, format="turtle")
    g.parse(data=PREFIXES + f'<{doc_iri}> cor:adjudication [ cor:by "t" ; '
            f'cor:on "2026-10-16"^^xsd:date ; cor:rationale "t" ; cor:disposes {reason} ; '
            f'cor:judgedAgainst [ a cor:Snapshot ; cor:recordedIn "{path}" ; cor:blob "{blob}" ] ] .',
            format="turtle")
    g += lift_firings(g, BASELINE)
    g += lift_snapshots(g)
    return g


def test_admits_disposal_of_a_live_firing():          # positive control (Review Focus 4)
    g = _with_disposal(BFS, '"KIND_NOT_SUPPORTED"')
    ok, report = _conforms(g)
    assert ok, report
    assert _d2_refusals(g) == set()


def test_admits_disposal_typed_xsd_string():
    """rdflib keeps "X" and "X"^^xsd:string as two distinct terms; the join is SPARQL VALUE
    equality (`=`), under which they are equal, so the membrane admits either spelling."""
    g = _with_disposal(BFS, '"KIND_NOT_SUPPORTED"^^xsd:string')
    ok, report = _conforms(g)
    assert ok, report
    assert _d2_refusals(g) == set()


def test_refuses_disposal_of_an_unfired_reason():     # spec O2
    assert _d2_refusals(_with_disposal(BFS, '"TRANSPOSED"')) == {M4}


def test_refuses_disposal_of_a_misspelt_reason():     # spec § 8.3, O1 as amended
    assert _d2_refusals(_with_disposal(BFS, '"NOT_A_REASON"')) == {M4}


def test_refuses_disposal_of_superseded_only_ink():   # spec § 8, strengthened D2
    assert _d2_refusals(_with_disposal(BFS, '"ROUND_TRIP_FAIL"')) == {M4}   # 0 live / 6 superseded


def test_refuses_disposal_on_the_wrong_document():
    assert _d2_refusals(_with_disposal(ONS, '"REGION_TILING_FAILED"')) == {M4}  # ons: 0 live / 2 superseded


def test_refuses_language_tagged_disposal():
    """A reason code is a constant, not prose: "X"@en is not value-equal to the lifted "X" under
    SPARQL `=` (the join is value equality, not STR()), so it is refused, not silently matched."""
    assert _d2_refusals(_with_disposal(BFS, '"KIND_NOT_SUPPORTED"@en')) == {M4}


def test_refuses_disposal_without_a_reading():
    g = Graph().parse(MANIFEST, format="turtle")
    g.parse(data=PREFIXES + f'<{BFS}> cor:adjudication [ cor:by "t" ; '
            'cor:on "2026-10-19"^^xsd:date ; cor:rationale "t" ; '
            'cor:disposes "KIND_NOT_SUPPORTED" ] .', format="turtle")
    g += lift_firings(g, BASELINE)
    g += lift_snapshots(g)
    assert _d2_refusals(g) == {M1}


def test_refuses_disposal_judged_against_another_documents_reading():
    # ons fires KIND_NOT_SUPPORTED live too, so only constraint 2 can refuse this
    assert _d2_refusals(_with_disposal(BFS, '"KIND_NOT_SUPPORTED"', snapshot_of=ONS)) == {M2}


def _synthetic(blob, reason="R_X"):
    return Graph().parse(data=PREFIXES + f"""
        <urn:d:a> a cor:Document ; cor:file "fam/a.pdf" ; cor:url "https://example.org/a" ;
            cor:series "s" ; cor:family "health" ; cor:expectedVerdict cor:Unadjudicated ;
            cor:adjudication [ cor:by "t" ; cor:on "2026-10-19"^^xsd:date ; cor:rationale "t" ;
                cor:disposes "{reason}" ;
                cor:judgedAgainst [ a cor:Snapshot ;
                    cor:recordedIn "tests/corpus-baseline/a.json" ; cor:blob "{blob}" ] ] .""",
        format="turtle")


def _lifted(m, repo):
    return m + lift_firings(m, repo / "tests" / "corpus-baseline") + lift_snapshots(m, repo=repo)


def test_r323_disposal_is_judged_at_its_own_reading(tmp_path):     # spec § 5, R323 as ruled
    repo = _repo(tmp_path)
    old = _commit(repo, [("R_X", "escalated")], "fires")
    _commit(repo, [], "repaired")                                  # 0 live NOW
    _publish(repo)
    g = _lifted(_synthetic(old), repo)
    ok, report = _conforms(g)
    assert ok and _d2_refusals(g) == set(), report


def test_refuses_disposal_whose_own_reading_holds_no_live_firing(tmp_path):
    repo = _repo(tmp_path)
    old = _commit(repo, [("R_X", "superseded")], "1")
    _publish(repo)
    assert _d2_refusals(_lifted(_synthetic(old), repo)) == {M4}


def test_refuses_disposal_judged_against_a_non_durable_reading(tmp_path):
    repo = _repo(tmp_path)
    _commit(repo, [("R_X", "escalated")], "base")
    _publish(repo)
    _git(repo, "checkout", "-q", "-b", "feat")
    mid = _commit(repo, [("R_X", "escalated")] * 2, "mid")         # the #354-shaped blob
    _commit(repo, [("R_X", "escalated")] * 3, "head")
    assert _d2_refusals(_lifted(_synthetic(mid), repo)) == {M3}


def test_a_reading_less_disposal_is_refused_only_for_its_missing_reading(tmp_path):
    """Review Focus 4: constraints 2-4 must bind `$this cor:judgedAgainst ?snap`. Rebound to any
    `?snap a cor:Snapshot`, a reading-less disposal would also be refused by M3/M4 for ANOTHER
    adjudication's non-durable snapshot: one negative, one message."""
    repo = _repo(tmp_path)
    _commit(repo, [("R_X", "escalated")], "base")
    _publish(repo)
    _git(repo, "checkout", "-q", "-b", "feat")
    mid = _commit(repo, [], "mid")                                 # non-durable, holds NO live R_X
    _commit(repo, [("R_X", "escalated")] * 3, "head")
    m = _synthetic(mid)
    m.parse(data=PREFIXES + """<urn:d:a> cor:adjudication [ cor:by "t" ;
        cor:on "2026-10-19"^^xsd:date ; cor:rationale "t" ; cor:disposes "R_X" ] .""", format="turtle")
    bare = next(a for a in m.objects(URIRef("urn:d:a"), COR.adjudication)
                if m.value(a, COR.judgedAgainst) is None)
    assert _d2_refusals(_lifted(m, repo), focus=bare) == {M1}


# Loop B (tab:05, spec 2026-10-29 § 5.3 + the plan's Reconciliations 1-2): constraint (4) gains a
# superseded arm. A reason whose ink in the snapshot is superseded only is disposable when the
# snapshot's lifted truth proves the adopted reading on every page that ink sits on: every truth
# table covering such a page is perfect (CORRECT > 0, every other recorded outcome 0), and at least
# one covers it. With no lifted truth at all, the refusal stays M4 (Reconciliation 1).
M4U = ("cor:disposes names a reason whose ink in the snapshot is superseded only, on a page no "
       "truth table of that snapshot covers")
M4I = ("cor:disposes names a reason whose ink in the snapshot is superseded only, on a page "
       "covered by a truth table that is not perfect (CORRECT is 0, or another outcome is above 0)")
APPLE = BASELINE / "apple-fy2026q3-statements.json"


def _apple_variant(tmp_path, mutate):
    """The COMMITTED apple baseline (it carries truth + truth_pages: MATRIX_AMBIGUOUS is
    superseded-only, on page 2, which table-1 covers with CORRECT 57 and every other outcome 0),
    re-homed to the synthetic document, mutated, committed, published, and lifted under a
    disposal of MATRIX_AMBIGUOUS judged against that blob."""
    data = json.loads(APPLE.read_text())
    data["pdf"] = "corpus/fam/a.pdf"
    mutate(data)
    repo = _repo(tmp_path)
    blob = _commit_json(repo, data, "apple variant")
    _publish(repo)
    return _lifted(_synthetic(blob, reason="MATRIX_AMBIGUOUS"), repo)


def _drop(*keys):
    return lambda d: [d.pop(k) for k in keys]


def _set_outcome(outcome, n):
    return lambda d: d["truth"]["table-1"].__setitem__(outcome, n)


def _second_table(d):
    d["truth"]["table-2"] = {**d["truth"]["table-1"], "LOST": 1}
    d["truth_pages"]["table-2"] = [2]


def _live_elsewhere(d):
    (ma,) = [r for p in d["pages"] for r in p["regions"] if r.get("reason") == "MATRIX_AMBIGUOUS"]
    d["pages"][0]["regions"].append({**ma, "verdict": "escalated"})


def _ma_also_on(*pages):
    """MATRIX_AMBIGUOUS's superseded region copied onto each of `pages` too: the firing then sits
    on page 2 (covered perfectly by table-1) and on every page named here."""
    def mutate(d):
        (ma,) = [r for p in d["pages"] for r in p["regions"] if r.get("reason") == "MATRIX_AMBIGUOUS"]
        for page in pages:
            d["pages"][page]["regions"].append(dict(ma))
    return mutate


def _then(*mutations):
    return lambda d: [m(d) for m in mutations]


def _table_on(name, page, **outcomes):
    """A further truth table covering `page`: table-1's outcomes, overridden by `outcomes`."""
    def mutate(d):
        d["truth"][name] = {**d["truth"]["table-1"], **outcomes}
        d["truth_pages"][name] = [page]
    return mutate


@pytest.mark.parametrize("mutate, expected", [
    pytest.param(lambda d: None, set(), id="O3-control-real-blob"),
    pytest.param(_drop("truth", "truth_pages"), {M4}, id="O1-no-truth"),
    pytest.param(_drop("truth_pages"), {M4}, id="RF2-old-blob"),
    pytest.param(lambda d: d["truth_pages"].__setitem__("table-1", [0]), {M4U}, id="O1-uncovered"),
    pytest.param(_set_outcome("WRONG_VALUE", 1), {M4I}, id="O1-non-CORRECT"),
    pytest.param(_set_outcome("UNCLAIMED", 1), {M4I}, id="O1-UNCLAIMED"),
    pytest.param(_set_outcome("CORRECT", 0), {M4I}, id="O1-CORRECT-0"),
    pytest.param(_set_outcome("MARKED_LABEL", 1), {M4I}, id="RF4-marked-label"),
    pytest.param(_second_table, {M4I}, id="RF1-two-tables"),
    pytest.param(_live_elsewhere, set(), id="RF5-live-elsewhere"),
    # Final review, item 3: "EVERY page" is per page. Page 2 stays perfectly covered by table-1.
    pytest.param(_then(_ma_also_on(0), _table_on("table-2", 0)), set(),
                 id="two-pages-both-perfect"),                                   # control
    pytest.param(_ma_also_on(0), {M4U}, id="two-pages-one-uncovered"),
    pytest.param(_then(_ma_also_on(0), _table_on("table-2", 0, LOST=1)), {M4I},
                 id="two-pages-one-imperfect"),
    pytest.param(_then(_ma_also_on(0, 1), _table_on("table-2", 1, LOST=1)), {M4U, M4I},
                 id="three-pages-uncovered-and-imperfect"),
])
def test_superseded_arm_disposal(tmp_path, mutate, expected):
    assert _d2_refusals(_apple_variant(tmp_path, mutate)) == expected


def test_superseded_firing_without_a_page_fails_closed(tmp_path):
    """Final review, item 2: a superseded firing carrying NO cor:onPage, in a snapshot that holds
    truth, must not be admitted vacuously ("every page" over an empty set) while M4 stands aside:
    that would be disposal by absence (spec § 2). Today's lift always emits onPage, so the state is
    built at graph level: the cor:onPage triples are removed from the lifted firing."""
    g = _apple_variant(tmp_path, lambda d: None)
    assert _d2_refusals(g) == set()                                              # control
    (snap,) = set(g.objects(None, COR.judgedAgainst))
    (ma,) = [f for f in g.objects(snap, COR.firing)
             if str(g.value(f, COR.reason)) == "MATRIX_AMBIGUOUS"]
    assert list(g.objects(ma, COR.onPage))                                       # something to drop
    g.remove((ma, COR.onPage, None))
    assert _d2_refusals(g) == {M4U}


def test_apple_superseded_disposal_is_admitted_on_the_real_manifest():
    """Loop B Task 7 (tab:05, O3): apple's 2026-11-28 adjudication disposes of MATRIX_AMBIGUOUS
    and REGION_TILING_FAILED, both superseded-only on page 2, judged against the committed blob
    whose truth table-1 covers page 2 perfectly. Over the REAL manifest plus both lifts, no
    cor:DisposalShape constraint refuses that adjudication."""
    g = Graph().parse(MANIFEST, format="turtle")
    g += lift_firings(g, BASELINE)
    g += lift_snapshots(g)
    apple = URIRef("urn:iladub:corpus:apple-fy2026q3-statements")
    (adj,) = [a for a in g.objects(apple, COR.adjudication)
              if set(map(str, g.objects(a, COR.disposes)))
              == {"MATRIX_AMBIGUOUS", "REGION_TILING_FAILED"}]
    assert _d2_refusals(g, focus=adj) == set()
