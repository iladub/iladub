"""The declaration membrane over the `.ttl` corpus — O1–O7 (spec §7; plan Tasks 5–7).

AXIOM, constraint form, closed world (CLAUDE.md §8): `vocab/shapes/query-declaration-shapes.ttl`
decides; this module only feeds it evidence and reads its verdict. The evidence comes from
`tests/artifact_terms.py` (PROCEDURAL) and the two `CONSTRUCT` derivations in `vocab/queries/`
(AXIOM, derivation form, open world), whose own oracles are `tests/test_artifact_terms.py`.

`inference="none"` is LOAD-BEARING and inherited from R135 F1: under `inference="rdfs"` owlrl
adds `?term rdf:type rdfs:Resource` for EVERY resource in the data graph, so the shape's
`FILTER NOT EXISTS { ?term ?p ?o }` can never fire and the whole instrument is green by not
looking. `tests/test_vocab_shapes.py::_validate` hard-codes `"rdfs"` and is deliberately NOT
reused here.
"""
from rdflib import Graph, OWL, RDF, RDFS

from tests.query_terms import OWNED_ROOT, REPO

INTERNAL_DIR = REPO / "vocab" / "internal"
TYPES = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.NamedIndividual}
CORPUS = "https://w3id.org/iladub/corpus#"


def _internal_files():
    return sorted(INTERNAL_DIR.glob("*.ttl"))


def _declared_subjects(graph: Graph) -> set:
    """Owned subjects that are TERMS — the ontology DOCUMENT IRI is not one.

    The exclusion is positional (`?s a owl:Ontology`), never a name test, and it is the same
    exclusion `vocab/queries/alignment-subject.rq` makes for the same reason (spec §4.1).
    SUBSTITUTED from the plan's unfiltered `set(g.subjects())` (G6, plan rule 1): that form
    is unsatisfiable, because an ontology header carries `dcterms:title`, not `rdfs:label`,
    and `owl:Ontology` is not one of the four term types. Same force — every TERM is checked.
    """
    return {s for s in set(graph.subjects())
            if str(s).startswith(OWNED_ROOT)
            and (s, RDF.type, OWL.Ontology) not in graph}


def test_all_four_internal_vocabularies_exist():
    """RE-MEASURED 2026-08-31 (R139's instrument half): three -> four. `srccite.ttl` declares the
    terms of the source-comment citation lint, and it is under `vocab/internal/` for the reason
    `docgov.ttl`'s own header gives — the namespace is unregistered at w3id, so `vocab/ontology/`,
    the published surface, would contradict that statement."""
    assert {p.name for p in _internal_files()} == {
        "prog.ttl", "docgov.ttl", "corpus.ttl", "srccite.ttl"}


def test_every_internal_term_is_typed_and_labelled():
    """O6, first half (spec §7) — an authored vocabulary says what its terms ARE and what
    they MEAN. DELIBERATELY WEAK, and spec §7 says so: this detects a dump; it cannot detect
    a lazily worded comment. Do not overclaim it."""
    for path in _internal_files():
        g = Graph().parse(path, format="turtle")
        subjects = _declared_subjects(g)
        assert subjects, path.name
        for s in sorted(subjects):
            assert set(g.objects(s, RDF.type)) & TYPES, f"{path.name}: {s} has no owl: type"
            assert set(g.objects(s, RDFS.label)), f"{path.name}: {s} has no rdfs:label"
            assert set(g.objects(s, RDFS.comment)), f"{path.name}: {s} has no rdfs:comment"


def test_corpus_declares_terms_the_rule_never_demanded():
    """O6, second half — the authored surplus (spec §3, §2.6 class 3). A transcription of
    the census cannot pass this: enumerated individuals are node-role-only, so no positional
    rule reaches them, and an author must supply them anyway.

    This is the ONLY oracle on spec §3's independence hazard — that authoring the disposer's
    new half from a census of the proposer turns the instrument into a pin on its own
    registry.
    """
    from tests.artifact_terms import derive_vocabulary_terms
    from tests.query_terms import ETKL
    demanded = {str(o) for o in derive_vocabulary_terms().objects(None, ETKL.namesTerm)}
    g = Graph().parse(INTERNAL_DIR / "corpus.ttl", format="turtle")
    declared = {str(s) for s in _declared_subjects(g)}
    surplus = declared - demanded
    assert surplus, "corpus.ttl declares nothing beyond what the rule demanded"
    # STRENGTHENED beyond the plan's form, which could not be falsified as the plan asked
    # (G6). "Some surplus exists" has several independent sources here, so deleting the
    # verdict individuals — the plan's own falsification instruction — left it green. The
    # individuals are spec §4.5's NAMED requirement and §2.6 class 3's measured case, so
    # pin them by name; now deleting them turns this red, which is what a falsification
    # block is for.
    assert {CORPUS + n for n in ("CompilesAbove", "SemanticEscalation", "Unadjudicated")} <= surplus


def test_the_declaring_graph_now_includes_the_internal_vocabularies():
    from tests.query_terms import declaring_files
    assert {p.name for p in declaring_files()} >= {"prog.ttl", "docgov.ttl", "corpus.ttl"}


def test_the_declaring_graph_includes_the_synthetic_vocabulary():
    """2026-10-31 (synthetic contract set): `syn:` is repo-internal like `cor:` and is declared
    by ONE named file beside its examples, not under `vocab/` (a corpus-baseline input)."""
    from tests.query_terms import REPO, declaring_files
    synthetic = REPO / "examples" / "synthetic-contracts" / "synthetic.ttl"
    assert synthetic in declaring_files()
    # named, not globbed: no other file under examples/ is a declaring file
    assert [p for p in declaring_files() if (REPO / "examples") in p.parents] == [synthetic]


# =========================================================================================
# The membrane over the `.ttl` corpus — O1, O2, O4, O5, O7 (spec §7).
# =========================================================================================

import pytest
from pyshacl import validate

from tests.artifact_terms import (
    FIXTURE_DIR,
    artifact_files,
    derive_alignment_subjects,
    derive_vocabulary_terms,
    from_fixture,
)
from tests.query_terms import ETKL, declaring_graph, evidence_graph, query_files

SHAPES = REPO / "vocab" / "shapes" / "query-declaration-shapes.ttl"
LEAK_FIXTURE = FIXTURE_DIR / "artifact-undeclared-term-leak.ttl"


def _validate(data_graph):
    """`inference="none"` is LOAD-BEARING — see the module docstring. `advanced=True` is
    required because the constraint is `sh:sparql`."""
    conforms, _, text = validate(
        data_graph,
        shacl_graph=Graph().parse(SHAPES, format="turtle"),
        inference="none",
        advanced=True,
    )
    return conforms, text


def evidence() -> Graph:
    """The whole evidence graph the membrane validates: both artifact families, both demands."""
    return derive_vocabulary_terms() + derive_alignment_subjects() + evidence_graph()


def test_the_membrane_binds_one_focus_node_per_artifact():
    """O4 (spec §7) — asserted as NUMBERS, never '> 0'. A shape binding zero focus nodes is
    R97/R99's vacuity, and it passes. Both counts RE-MEASURED, never copied from the spec
    (§10 seam 6): the `.ttl` population grew to 139 when this loop authored three
    vocabularies, and the `.rq` population to 48 when it authored two derivations.

    RE-MEASURED 2026-08-30 (R128's closure): the `.ttl` population is **144** — the five added
    are `examples/supersession.ttl` and the four `tests/supersession-*.ttl` negatives, which
    bind a focus node like any other artifact and name declared terms only. The `.rq`
    population is unchanged at 48. See `test_artifact_terms.py`'s own note for why a green
    local suite run does not predict this count: the population is `git ls-files`, so a new
    `.ttl` joins it at `git add`, not at creation.

    RE-MEASURED 2026-08-31 (R139's instrument half): the `.ttl` population is **146** — the two
    added are `vocab/internal/srccite.ttl` and `vocab/shapes/source-citation-shapes.ttl`, the
    declaration and the membrane of the source-comment citation lint. The `.rq` population is
    unchanged at 48: that lint derives nothing, so it authored no query.

    RE-MEASURED 2026-09-02 (spec §10 seam 6: compute the count, never copy it): the `.rq`
    population is **49** — `vocab/queries/matrix-body-start.rq`, the AXIOM derivation the
    2026-09-02 the-body-starts-at-the-stub loop adds (spec
    `2026-09-02-the-body-starts-at-the-stub-design.md` § 3.1). The `.ttl` population is
    unchanged at 146: that loop authored no vocabulary.

    RE-MEASURED 2026-09-04: the `.rq` population is **50** — `vocab/queries/band-run.rq`, the
    adjacent-subsumption run derivation the R165 the-run-is-one-band loop adds (spec
    `2026-09-04-the-run-is-one-band-design.md` § 3.4). The `.ttl` population is unchanged at
    146: that loop declares its four new terms inside the existing `vocab/ontology/tab.ttl`.

    RE-MEASURED 2026-09-07 ([[R179]]): the `.ttl` population is **147** —
    `tests/tab-label-nobox-leak.ttl`, the negative fixture for `tab:LabelCellPhysicalShape`. The
    `.rq` population is unchanged at 50: that shape is a closed-world CONSTRAINT and derives
    nothing, so it authored no query. The shape itself is declared inside the existing
    `vocab/shapes/tab-physical-shapes.ttl`.

    RE-MEASURED 2026-09-08 ([[R187]]): the `.rq` population is **51** —
    `vocab/queries/docgov-undated-figure.rq`, the derivation that reports a corpus reading
    stated with no date in its own markdown block. The `.ttl` population is unchanged at 148:
    that loop authored no new artifact, extending `vocab/internal/corpus.ttl`,
    `vocab/internal/docgov.ttl`, `tests/corpus-shapes.ttl` and `tests/corpus-manifest.ttl`
    instead — which is why only one of these two numbers moves.

    RE-MEASURED 2026-09-12 (R201/R203, grid donation): the `.rq` population is **52** —
    `vocab/queries/grid-donation.rq`, the AXIOM derivation that enumerates, for one continuation
    band, every earlier band on the page whose wholly-drawn leaf grid it may read its column labels
    from (spec `2026-09-10-the-grid-the-author-drew-design.md` § 3-4). The `.ttl` population is
    unchanged at 154: that loop declared its five new `tab:` terms inside the existing
    `vocab/ontology/tab.ttl` and authored no new artifact — the same reason `band-run.rq` moved only
    the `.rq` count on 2026-09-04. THIS IS THE THIRD GATE PINNING THE QUERY POPULATION: the other
    two are `tests/test_query_terms.py::test_the_population_is_every_file_in_vocab_queries` and
    `tests/test_query_declarations.py::test_the_membrane_binds_one_focus_node_per_query_file`, and a
    loop adding a query must move all three."""
    data = evidence() + declaring_graph()
    vocab_nodes = set(data.subjects(RDF.type, ETKL.VocabularyArtifact))
    query_nodes = set(data.subjects(RDF.type, ETKL.QueryArtifact))
    # RE-MEASURED 2026-09-08 ([[R185]]): 147 -> 148, `tests/docgov-drains.ttl` joins the
    # population at `git add` — see test_the_population_is_every_tracked_ttl_outside_the_
    # fixture_directory for why it is not carved out.
    # RE-MEASURED 2026-09-11 (PARKED / M21): 148 -> 149, `tests/arc-m21-parked-blocker-leak.ttl`
    # joins the population at `git add`, exactly as the other `tests/arc-m*-leak.ttl` negatives
    # did. CI caught it; the loop's local run of the four register test files never can.
    # RE-MEASURED 2026-09-11 (the-negative-half): 149 -> 154, five leak fixtures under tests/
    # (dec-confidence, promotion-unaccountable, risk-assessment-contextless,
    # sensitivity-without-reads, permission-without-action).
    # RE-MEASURED 2026-09-12 ([[R212]], the ignored band's carrier): 154 -> 157, the carrier's
    # worked example plus its two must-fail negatives. The `.rq` population does NOT move: the
    # carrier is a PROCEDURAL raw-extraction step that derives nothing, so it authored no query —
    # the same asymmetry `tab-label-nobox-leak.ttl` produced on 2026-09-07. The loop's four new
    # terms and its shape went into the EXISTING `vocab/ontology/etkl.ttl` and
    # `vocab/shapes/etkl-shapes.ttl`, so no vocabulary FILE joined the population, only fixtures.
    # RE-MEASURED 2026-09-13 ([[R211]], span donation): the `.rq` population is **53** —
    # `vocab/queries/span-covers.rq`, the AXIOM derivation that places a spanning donor band's
    # labels over the recipient leaf columns inside their own drawn intervals (spec
    # `2026-09-11-the-span-the-author-drew-design.md` § 3.1). The `.ttl` population moves in the
    # same change, 157 -> **160**: the span reading's worked example
    # (`examples/tables/span-donation-conformant.ttl`) and its two must-fail negatives
    # (`tests/tab-span-doubled-label-leak.ttl`, `tests/tab-span-invented-child-leak.ttl`). The
    # loop's eight new `tab:` terms went into the EXISTING `vocab/ontology/tab.ttl` and it
    # authored no new shape at all, so no vocabulary FILE joined the population, only fixtures —
    # the same shape R212's carrier produced.
    #
    # NOTE THE TWO POPULATIONS ARE ENUMERATED DIFFERENTLY, and it decides when each gate fires:
    # `query_files()` GLOBS the directory, so a new `.rq` reddens its three gates the moment the
    # file exists; `artifact_files()` is `git ls-files`, so a new `.ttl` reddens its two only at
    # `git add`. A local run that is green on one is not evidence about the other.
    # RE-MEASURED AGAIN 2026-09-13, same loop: the `.rq` population is **54** —
    # `vocab/queries/span-donation.rq`, the relation that names a spanning donor, beside
    # `span-covers.rq`, the covering that places its labels. The `.ttl` population does not move
    # again: the relation reuses `sectiongraph.donor_evidence` unchanged and declares no term.
    # RE-MEASURED AGAIN 2026-09-13, same loop: the `.ttl` population is **163** — the capacity
    # contract, terms and shapes (`examples/shipping/capacity-*.ttl`). The `.rq` population does
    # not move again: a contract is a declaration, not a derivation, so it authored no query.
    # RE-MEASURED 2026-09-18 (R213): the `.ttl` population is **166** — the unshown-ink
    # conformant example plus its two negative fixtures (`examples/tables/unshown-ink-conformant
    # .ttl`, `tests/tab-unshown-{ink,empty}-leak.ttl`). The `.rq` population does not move: the
    # disagreement is disposed in Python over two evidence sets, not by a new query.
    # RE-MEASURED 2026-09-28 (box-split Task 2): the `.rq` population is **55** —
    # `band-boxes.rq`, the derivation that decides which text bands hold >= 2 of the author's
    # closed ruled boxes (spec `2026-09-28-box-split-design.md` § 3.2, ruling R-d). The two new
    # `tab:` terms it names (`tab:ClosedBox`, `tab:boxBandIndex`) went into the EXISTING
    # `vocab/ontology/tab.ttl`, so the `.ttl` population does not move.
    # RE-MEASURED 2026-09-28 (box-split Task 3b): the `.rq` population is **56** —
    # `rebucket-fuses.rq`, the fusion witness the R225 resolution guard now requires beside its
    # count (spec § 8.2). Its six transient `tab:` terms went into the EXISTING
    # `vocab/ontology/tab.ttl`, so the `.ttl` population does not move.
    # RE-MEASURED 2026-09-30 (box-split Task 3d.1): the `.ttl` population is **168** — the two
    # negative fixtures of `tab:boxheadAbsentBy`'s shapes (`tests/tab-boxhead-absent-{with-header,
    # undecided}-leak.ttl`), which feed `test_membrane_equiv.py`'s leak battery. Measured as a SET:
    # tracked `.ttl` outside the fixture directory, HEAD vs index, added = exactly those two,
    # removed = none. The property and its shapes went into the EXISTING `tab.ttl` and
    # `tab-shapes.ttl`. The `.rq` population does not move.
    # RE-MEASURED 2026-09-30 (box-split Task 3d.4): the `.rq` population is **57** —
    # `row-zero-differs.rq`, the one-way oracle of spec § 10.3.2. Its three transient `tab:` style
    # terms went into the EXISTING `vocab/ontology/tab.ttl`, so the `.ttl` population does not move.
    # RE-MEASURED 2026-10-01 (R261 plan Task 2): the `.ttl` population is **176** —
    # `tab:PrintedTotalShape`'s positive fixture and its seven negatives
    # (`tests/tab-printed-total-*.ttl`), which feed `tests/test_tab.py`'s new shape battery.
    # Measured as a SET: added = exactly those eight, removed = none. `tab:PrintedTotal` and
    # `tab:totalOf` went into the EXISTING `tab.ttl`, and `tab:PrintedTotalShape` into the
    # EXISTING `tab-shapes.ttl`. The `.rq` population does not move.
    # RE-MEASURED 2026-10-01 (final review, ruling R9): the `.ttl` population is **177** —
    # `tests/tab-printed-total-totalof-not-table-leak.ttl`, the negative fixture for
    # `tab:totalOf`'s new `sh:class tab:Table` constraint. Measured as a SET: added = exactly that
    # one file, removed = none. The `sh:class tab:Table` triple went into the EXISTING
    # `tab-shapes.ttl`. The `.rq` population does not move.
    # RE-MEASURED 2026-10-02 (R261 loop (b) Task 2, grand total): the `.ttl` population is **180**
    # — `tests/tab-printed-total-grand-{conformant,aggregates-cell-leak}.ttl` and
    # `tests/tab-printed-total-table-aggregates-total-leak.ttl`, the positive and two negatives for
    # the total-of-totals level feeding `test_tab.py`'s new shape battery. Measured as a SET: added
    # = exactly those three files, removed = none. The two new `sh:sparql` halves on
    # `tab:PrintedTotalShape` went into the EXISTING `tab-shapes.ttl`; no new term was declared.
    # The `.rq` population does not move: both halves are closed-world membrane constraints
    # (CLAUDE.md § 8), not derivations, so neither authored a query.
    # RE-MEASURED 2026-10-06 (held-out corpus loop): 180 -> 181 — `tests/held-out-manifest.ttl`,
    # the held-out document register, kept apart from `tests/corpus-manifest.ttl` so it never
    # joins the etkl bijection. Measured as a SET against HEAD's tracked `.ttl` files: added =
    # exactly that one file, removed = none. It uses only `cor:` terms the corpus register
    # already uses; no term was declared.
    # RE-MEASURED 2026-10-12 (matrix-cell Task 1, the field role): the `.ttl` population is
    # **182** — `tests/etkl-contract-two-cell-values-leak.ttl`, the negative fixture for
    # `etkl:ContractRoleShape`. Measured as a SET against HEAD's tracked `.ttl` files: added =
    # exactly that one file, removed = none. The five new `etkl:` terms and the two role shapes
    # went into the EXISTING `etkl.ttl` and `etkl-shapes.ttl`. The `.rq` population does not move:
    # the role shapes are closed-world membrane constraints (CLAUDE.md § 8), not derivations.
    # RE-MEASURED 2026-10-12 (matrix-cell Task 4, the worked example): the `.ttl` population is
    # **185** — `examples/finance/statement-{contract,terms,shapes}.ttl`, the role contract's
    # worked example. Measured as a SET against HEAD's tracked `.ttl` files: added = exactly those
    # three files, removed = none. They use declared `etkl:` terms and `fin:` terms outside the
    # owned root; no term was declared. The `.rq` population does not move: the example's two
    # patterns are closed-world value constraints (CLAUDE.md § 8), not derivations.
    # RE-MEASURED 2026-10-14 ([[R311]], branch role-field-oracle): **186** —
    # `tests/etkl-contract-role-without-oracle-leak.ttl`, the negative fixture for
    # `etkl:RoleFieldOracleShape`; added = exactly that file, removed = none. The shape and its one
    # declared term went into the EXISTING `etkl-shapes.ttl` and `etkl.ttl`. The `.rq` population
    # does not move: the shape is a closed-world membrane constraint, not a derivation.
    # RE-MEASURED 2026-10-15 (holon:06 Task 2, the raw→clean traversal): the `.rq` population is
    # **58** — `vocab/queries/raw-to-clean-traversal.rq`, the AXIOM derivation of the grounding
    # portal and Clean holon from present promotions. Measured as a SET against HEAD's
    # `vocab/queries/*.rq`: added = exactly that one file, removed = none. Every `etkl:` term it
    # names was declared in `etkl-holons.ttl` (Task 1). The `.ttl` population does not move.
    # RE-MEASURED 2026-10-15 (holon:06 Task 3, the Clean holon's membrane): the `.ttl` population
    # is **188** — `vocab/shapes/etkl-holon-shapes.ttl` and `tests/raw-to-clean-traversal-leak.ttl`;
    # added = exactly those two, removed = none (set-measured after `git add`). The `.rq`
    # population does not move: the shape is a closed-world constraint, not a derivation.
    # RE-MEASURED 2026-10-15 (holon:06 Task 4, the generated worked example): the `.ttl` population
    # is **189** — `examples/raw-to-clean-traversal.ttl`; added = exactly that one file, removed =
    # none (set-measured after `git add`). The `.rq` population does not move.
    # RE-MEASURED 2026-10-29 (R74 stacked-grids Task 3): the `.rq` population is **59** —
    # `vocab/queries/stacked-grids.rq`, the AXIOM derivation of tab:StackedGrids. Measured as a SET
    # against `488d439`'s `vocab/queries/*.rq`: added = exactly that one file, removed = none.
    # Every `tab:` term it names was already declared. The `.ttl` population does not move.
    # RE-MEASURED 2026-10-31 (synthetic contract set): 189 -> 253 — the 64 tracked `.ttl` under
    # `examples/synthetic-contracts/`: `synthetic.ttl` (the `syn:` vocabulary), `shapes.ttl`,
    # `templates.ttl`, `maps/*.ttl` (4), `fills/*.ttl` (12), `mixed/*.ttl` (3), `negative/*.ttl`
    # (3: map-, truth-, mixed-negative) and `truth/*.ttl` (39). Measured as a SET: `git ls-tree -r
    # --name-only 2eff2f0e` vs `git ls-files` after `git add`, `*.ttl` (191 -> 255 tracked, minus
    # the 2 carved fixtures); added = exactly those 64, removed = none. Not carved out: every
    # `syn:` term they name is declared in `synthetic.ttl`, which joined `declaring_files()` in
    # the same change. The `.rq` population does not move: the set authored no query.
    # RE-MEASURED 2026-11-02 (synthetic contract set, final-review fix wave): 253 -> 254 —
    # `examples/synthetic-contracts/negative/fill-negative.ttl`, the fill shapes' negative. Measured
    # as a SET: `git ls-tree -r --name-only ca22a4c3` vs `git ls-files` after `git add`, `*.ttl`
    # (255 -> 256 tracked, minus the 2 carved); added = exactly that one file, removed = none. Not
    # carved out: every `syn:` term it names is declared in `synthetic.ttl`.
    # RE-MEASURED 2026-11-30 (implicit-entity resolver vocabulary): 254 -> 256 — the worked example
    # `examples/reference-match-conformant.ttl` and its must-fail negative
    # `tests/reference-match-literal-leak.ttl` (CLAUDE.md § Serialization). Measured as a SET after
    # `git add`: added = exactly those two, removed = none. Not carved out: they name declared
    # `etkl:`/`iladub:` terms only (`etkl:referenceMatch`, `iladub:refusedBecause`).
    # RE-MEASURED 2026-11-30 (final-review fix wave, I2): the example's referenceMatch subject is
    # now a `tab:SectionCaption` (with `tab:captionText`), the node the code writes it on. Both
    # are declared in `tab.ttl`; the file population does not move.
    # RE-MEASURED 2026-11-30 (implicit-entity resolver Task 3): the `.rq` population is **61** —
    # `vocab/queries/caption-groups.rq` and `vocab/queries/leaf-headers.rq`. Measured as a SET
    # against `64327595`'s `vocab/queries/*.rq`: added = exactly those two, removed = none. Every
    # `tab:` term they name was already declared. The `.ttl` population does not move.
    # RE-MEASURED 2026-11-30 (implicit-entity resolver Task 6): the `.rq` population is **62** —
    # `vocab/queries/implicit-entity-flag.rq`. Measured as a SET against `a93b0fc4`: added =
    # exactly that file, removed = none. Every term it names was already declared.
    # RE-MEASURED 2026-12-02 (reader panel Task 3): the `.ttl` population is **257** —
    # `vocab/ontology/tab-panel.ttl` — and the `.rq` population is **64** —
    # `vocab/queries/reading-disagreements.rq` and `vocab/queries/reading-panel-counts.rq`. Both
    # measured as a SET against `d50a65ab` after `git add`: added = exactly those, removed = none.
    # RE-MEASURED 2026-12-02 (reader panel Task 3, review fix): the `.rq` population is **65** —
    # `vocab/queries/reading-observations.rq`. Measured as a SET against `89c044d4`: added = exactly
    # that file, removed = none. The `.ttl` population does not move.
    # RE-MEASURED 2026-12-02 (reader panel Task 5, owed by Task 4): the `.ttl` population is **258** —
    # `vocab/shapes/reading-panel-shapes.ttl`, added by `0136fa09`. The `.rq` one does not move.
    assert len(vocab_nodes) == len(artifact_files()) == 258
    assert len(query_nodes) == len(query_files()) == 65


def test_a_ttl_naming_an_undeclared_term_is_refused():
    """O5 (spec §7) — the negative fixture § Serialization requires.

    The fixture also names a DECLARED term. Without that assertion this test passes against
    a membrane that refuses EVERY term; selectivity is the claim, so assert it.
    """
    data = derive_vocabulary_terms(from_fixture(LEAK_FIXTURE)) + declaring_graph()
    conforms, report = _validate(data)
    assert not conforms, report
    assert "artifact-undeclared-term-leak.ttl" in report
    assert "etkl#NoSuchTermAnywhere" in report
    assert "etkl#SemanticDataContract" not in report


def test_a_blank_node_path_fixture_is_refused():
    """O3 (spec §7) at the MEMBRANE, not only at the derivation. Stated in this direction
    deliberately: remove the path-expression traversal and the validation CONFORMS, so this
    test FAILS — 'must pass' is ambiguous between those and they are opposites here."""
    from tests.artifact_terms import BLANK_PATH_FIXTURE
    data = derive_vocabulary_terms(from_fixture(BLANK_PATH_FIXTURE)) + declaring_graph()
    conforms, report = _validate(data)
    assert not conforms, report
    assert "etkl#NoSuchPathTermAnywhere" in report
    assert "etkl#SemanticDataContract" not in report


def test_the_exemption_is_gone():
    """O7 (spec §7). While the filter existed the instrument could not see those namespaces
    even if a term went missing — the deletion IS the oracle."""
    text = SHAPES.read_text(encoding="utf-8")
    assert "progress#" not in text
    assert "docgov#" not in text


def test_every_artifact_names_only_declared_terms():
    """O1 + O2 (spec §7) — the instrument, over the whole authored corpus, both families.

    This shipped RED, deliberately and in its own commit (36ab900), carrying an
    `xfail(strict=True)` marker and the eight quoted refusals: `etkl:Contract` in both
    federation contracts (O1) and the six `tab:aggFn*` in `tab-fno-align.ttl` (O2). The
    marker came off in the commit that repaired them. A membrane that was green on its first
    run would never have been shown to read the new files at all — that is `R143`'s own
    warning, and this is the answer to it.
    """
    conforms, report = _validate(evidence() + declaring_graph())
    assert conforms, report
