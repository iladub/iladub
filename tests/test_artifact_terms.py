"""Oracles for the artifact dataset and the two demands (spec §4.1–§4.4, plan Tasks 1–4).

PROCEDURAL step under test in this first block: `tests/artifact_terms.py` attributes and
parses; it decides nothing. The deciding is done by the two `CONSTRUCT` derivations
(AXIOM, open world) and by the membrane (AXIOM, closed world, `tests/test_artifact_declarations.py`).
"""
import subprocess

import pytest
from rdflib import Literal, URIRef

from tests.artifact_terms import (
    FIXTURE_DIR,
    artifact_dataset,
    artifact_files,
    artifact_graph_iri,
)
from tests.query_terms import ETKL, OWNED_ROOT, REPO


def _tracked_ttl() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z", "*.ttl"], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout
    return [p for p in out.split("\0") if p]


def test_the_population_is_every_tracked_ttl_outside_the_fixture_directory():
    """Enumerated from git, never typed (G3). Asserted as a NUMBER, not '> 0' (R97/R99).

    SUBSTITUTED from the plan's `len(artifact_files()) == len(tracked) == 136` (G6, plan
    rule 1: a plan-supplied test is a proposition). That form is unsatisfiable from Task 3
    onward: the corpus is EVERY tracked `.ttl`, so the negative fixtures this loop must
    commit would join their own population and turn it permanently red. They are carved out
    by DIRECTORY — a population definition, exactly as `query_files()`'s
    `vocab/queries/*.rq` is one — and this test asserts the carve-out arithmetic rather
    than assuming the directory is empty. Same force: the population is git's answer, minus
    a named directory, and both halves are counted.
    """
    # RE-MEASURED after Task 5 (spec §10 seam 6: compute the count, never copy it):
    # 136 -> 139, the three authored vocabularies under vocab/internal/. They are artifacts
    # like any other and are read by the same rule that reads the rest.
    #
    # RE-MEASURED AGAIN 2026-08-30 (R128's closure): 139 -> 144, `git ls-files "*.ttl"` = 146
    # minus the 2 carved. The five are `examples/supersession.ttl` and the four
    # `tests/supersession-*.ttl` negatives. They are NOT carved out and must not be: the
    # carve-out is by DIRECTORY (`tests/artifact-fixtures/`) and exists only for fixtures that
    # would fail THIS membrane by design. These four are negatives for `dec-shapes.ttl` and
    # name declared terms only, so they belong in the population like
    # `tests/expansion-request-leak.ttl` before them.
    #
    # RE-MEASURED AGAIN 2026-08-31 (R139's instrument half): 144 -> 146, `vocab/internal/
    # srccite.ttl` and `vocab/shapes/source-citation-shapes.ttl` — the declaration and the
    # membrane of the source-comment citation lint. Both are artifacts like any other.
    #
    # WHY CI CAUGHT THIS AND A LOCAL RUN DID NOT: the population is `git ls-files`, so a new
    # `.ttl` joins it at `git add`, not at creation. A full local suite run against an
    # uncommitted tree is green on a count this test will fail the moment the files are staged.
    #
    # RE-MEASURED AGAIN 2026-09-07 ([[R179]]): 146 -> 147, `tests/tab-label-nobox-leak.ttl` — the
    # negative fixture for `tab:LabelCellPhysicalShape` that CLAUDE.md § Serialization requires of
    # every shape. It is NOT carved out and must not be: it names declared `tab:` terms only, so it
    # belongs in the population exactly like the `tests/supersession-*.ttl` negatives above. The
    # RE-MEASURED AGAIN 2026-09-08 ([[R185]]): 147 -> 148, `tests/docgov-drains.ttl` — the
    # contradiction-drain register that unblocks the release gate. It is NOT carved out and must
    # not be: it names declared `docgov:` terms only and conforms to the docgov membrane, so it
    # belongs in the population exactly like `tests/corpus-manifest.ttl`, the register it is
    # modelled on. It is a REGISTER rather than a fixture, which is the same reason again — the
    # carve-out is for fixtures that would fail THIS membrane by design.
    #
    # RE-MEASURED AGAIN 2026-09-11 (PARKED / M21): 148 -> 149, `tests/arc-m21-parked-blocker-
    # leak.ttl` — the negative fixture for M21 (a criterion `prog:blockedBy` a parked row). It is
    # NOT carved out and must not be: it names declared `prog:` terms only, like every other
    # `tests/arc-m*-leak.ttl` negative already in the population. `git ls-files "*.ttl"` = 151
    # minus the 2 carved.
    tracked = _tracked_ttl()
    carved = [p for p in tracked if p.startswith(FIXTURE_DIR.relative_to(REPO).as_posix() + "/")]
    # RE-MEASURED 2026-09-11 (the-negative-half): 149 -> 154, five leak fixtures under tests/
    # (dec-confidence, promotion-unaccountable, risk-assessment-contextless,
    # sensitivity-without-reads, permission-without-action).
    # RE-MEASURED 2026-09-12 ([[R212]], the ignored band's carrier): 154 -> 157 — the carrier's
    # worked example (`examples/ignored-band-conformant.ttl`) and its two must-fail negatives
    # (`tests/ignored-band-textless-leak.ttl`, `tests/ignored-band-pageless-leak.ttl`), which
    # CLAUDE.md § Serialization requires of every new shape (`etkl:IgnoredBandShape`). NOT carved
    # out, for the same reason as the negatives above: they name declared `etkl:`/`iladub:` terms
    # only. This is the hazard the WHY-CI-CAUGHT-THIS paragraph above names, observed again: the
    # loop's own local runs of THIS test were green while the three files were untracked, and only
    # the committed tree fails. Measured as a SET, not a count — tracked `.ttl` outside the fixture
    # directory at HEAD~1 vs HEAD gives added = exactly those three, removed = none.
    # RE-MEASURED 2026-09-13 ([[R211]], span donation): 157 -> 160 — the span reading's worked
    # example (`examples/tables/span-donation-conformant.ttl`) and its two must-fail negatives
    # (`tests/tab-span-doubled-label-leak.ttl`, `tests/tab-span-invented-child-leak.ttl`), which
    # CLAUDE.md § Serialization requires of every new vocabulary. NOT carved out, for the reason
    # every negative above is not: they name declared `tab:` terms only. The loop authored NO new
    # shape (plan DECISION C — the shipped tiling membrane already accepts the reading and
    # refuses both ways it can go wrong), so the three files are a vocabulary's example set, not
    # a shape's. Measured as a SET, not a count: tracked `.ttl` outside the fixture directory
    # before vs after gives added = exactly those three, removed = none.
    # RE-MEASURED AGAIN 2026-09-13, same loop: 160 -> 163 — the capacity contract, its borrowed
    # port terminology and its value membrane (`examples/shipping/capacity-{contract,terms,
    # shapes}.ttl`), which put graincorp-capacity under `test_grounding_where_contracted` for the
    # first time. They name `ship:` and `etkl:` terms only; `ship:` is not an owned namespace, so
    # the declaration membrane's single-root filter passes over it exactly as it does for the
    # stem and cbh contracts beside them.
    # RE-MEASURED 2026-09-18 (R213): 163 -> 166 — the unshown-ink conformant example and its
    # two negatives. Measured as a SET, not a count: added = exactly those three, removed = none.
    # All three name `tab:` terms only, the namespace they exercise.
    # RE-MEASURED 2026-09-30 (box-split Task 3d.1): 166 -> 168 — the two negative fixtures of
    # `tab:boxheadAbsentBy`'s shapes (`tests/tab-boxhead-absent-{with-header,undecided}-leak.ttl`).
    # Measured as a SET: added = exactly those two, removed = none. Both name `tab:` terms, plus
    # `dec:` and `rdfs:` terms written as full IRIs for the decision the statement points at.
    # RE-MEASURED 2026-10-01 (R261 plan Task 2): 168 -> 176 — `tab:PrintedTotalShape`'s positive
    # and its seven negatives (`tests/tab-printed-total-{conformant,no-celltext-leak,
    # one-aggregate-leak,two-totalof-leak,no-bbox-leak,no-onpage-leak,not-total-leak,
    # wrong-judgement-leak}.ttl`). Measured as a SET: added = exactly those eight, removed =
    # none. All eight name `tab:` terms plus `dec:`/`rdfs:` full IRIs for the decision link
    # (D2), same pattern as the boxhead pair above. `tab:PrintedTotal` and `tab:totalOf` went
    # into the EXISTING `vocab/ontology/tab.ttl`, so this is the fixtures' count moving, not a
    # second source.
    # RE-MEASURED 2026-10-01 (final review, ruling R9): 176 -> 177 —
    # `tests/tab-printed-total-totalof-not-table-leak.ttl`, the negative fixture for
    # `tab:totalOf`'s new `sh:class tab:Table` constraint. Measured as a SET: added = exactly that
    # one file, removed = none. It names `tab:` terms plus `dec:`/`rdfs:` full IRIs, same pattern
    # as the other eight printed-total fixtures. The `sh:class tab:Table` triple went into the
    # EXISTING `vocab/shapes/tab-shapes.ttl`, so this is the fixtures' count moving, not a second
    # source.
    # RE-MEASURED 2026-10-02 (R261 loop (b) Task 2, grand total): 177 -> 180 —
    # `tests/tab-printed-total-grand-{conformant,aggregates-cell-leak}.ttl` and
    # `tests/tab-printed-total-table-aggregates-total-leak.ttl`, the positive and two negatives for
    # the total-of-totals level (`tab:PrintedTotalShape`'s two new `sh:sparql` halves). Measured as
    # a SET: added = exactly those three files, removed = none. All three name `tab:` terms plus
    # `dec:`/`rdfs:` full IRIs, same pattern as the existing printed-total fixtures. No new term was
    # declared in `vocab/ontology/tab.ttl` (only comments changed) and the new constraints went into
    # the EXISTING `vocab/shapes/tab-shapes.ttl`, so this is the fixtures' count moving, not a second
    # source.
    # RE-MEASURED 2026-10-06 (held-out corpus loop): 180 -> 181 — `tests/held-out-manifest.ttl`,
    # the held-out document register, kept apart from `tests/corpus-manifest.ttl` so it never
    # joins the etkl bijection. Measured as a SET against HEAD's tracked `.ttl` files: added =
    # exactly that one file, removed = none. It uses only `cor:` terms the corpus register
    # already uses; no term was declared.
    # RE-MEASURED 2026-10-12 (matrix-cell Task 1, the field role): 181 -> 182 —
    # `tests/etkl-contract-two-cell-values-leak.ttl`, the negative fixture for
    # `etkl:ContractRoleShape`. Measured as a SET against HEAD's tracked `.ttl` files: added =
    # exactly that one file, removed = none (`git ls-files "*.ttl"` = 184 minus the 2 carved).
    # NOT carved out, for the reason every negative above is not: it names declared `etkl:` terms
    # only, plus `ex:` terms outside the owned root. The five new terms (`etkl:FieldRole`,
    # `etkl:fieldRole`, `etkl:RowKey`, `etkl:ColumnKey`, `etkl:CellValue`) and the two role shapes
    # went into the EXISTING `vocab/ontology/etkl.ttl` and `vocab/shapes/etkl-shapes.ttl`, so no
    # vocabulary FILE joined the population. The census pins below (67, 72, 21) were re-run in the
    # same change and did not move: every new term is declared where it is used.
    # RE-MEASURED 2026-10-12 (matrix-cell Task 4, the worked example): 182 -> 185 —
    # `examples/finance/statement-{contract,terms,shapes}.ttl`, the role contract's worked example
    # (spec § 4). Measured as a SET against HEAD's tracked `.ttl` files: added = exactly those
    # three files, removed = none (`git ls-files "*.ttl"` = 187 minus the 2 carved). NOT carved
    # out: they name declared `etkl:` terms only (`etkl:fieldRole` and its three individuals, all
    # declared in Task 1), plus `fin:` terms under `https://example.org/finance#`, outside the
    # owned root exactly as the shipping examples' `ship:` terms are. No term was declared. The
    # census pins below (67, 72, 21) were re-run in the same change and did not move.
    # RE-MEASURED 2026-10-14 ([[R311]], branch role-field-oracle): 185 -> 186 —
    # `tests/etkl-contract-role-without-oracle-leak.ttl`, the new shape's negative fixture (CI's
    # report: 188 tracked minus 2 carved). Not carved out: it names declared `etkl:` terms and
    # `ex:` terms outside the owned root, as the two-cell-values fixture beside it does.
    # RE-MEASURED 2026-10-15 (holon:06 Task 3, the Clean holon's membrane): 186 -> 188 —
    # `vocab/shapes/etkl-holon-shapes.ttl` (the shape) and `tests/raw-to-clean-traversal-leak.ttl`
    # (its negative fixture). Measured as a SET against HEAD's tracked `.ttl` files after `git add`:
    # added = exactly those two, removed = none (190 tracked minus 2 carved). Not carved out: both
    # name declared `etkl:` terms only (portalSource/portalTarget declared in Task 1).
    # RE-MEASURED 2026-10-15 (holon:06 Task 4, the generated worked example): 188 -> 189 —
    # `examples/raw-to-clean-traversal.ttl`, written by `scripts/raw_to_clean_example.py`. Measured
    # as a SET against HEAD's tracked `.ttl` files after `git add`: added = exactly that one file,
    # removed = none (191 tracked minus 2 carved). Not carved out: it names declared `etkl:` terms
    # and `ex:`/`tx:` terms outside the owned root, as the shipping examples do.
    # RE-MEASURED 2026-10-31 (synthetic contract set): 189 -> 253 — the 64 tracked `.ttl` under
    # `examples/synthetic-contracts/`: `synthetic.ttl`, `shapes.ttl`, `templates.ttl`, `maps/` (4),
    # `fills/` (12), `mixed/` (3), `negative/` (3) and `truth/` (39). Measured as a SET against
    # `2eff2f0e`'s tracked `.ttl` files after `git add`: added = exactly those 64, removed = none
    # (255 tracked minus 2 carved). Not carved out: the three negatives fail `shapes.ttl`, not this
    # membrane — every `syn:` term they name is declared in `synthetic.ttl`.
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
    # RE-MEASURED 2026-12-02 (reader panel Task 3): 256 -> 257 — `vocab/ontology/tab-panel.ttl`, the
    # panel's vocabulary. Measured as a SET against `d50a65ab` after `git add`: added = exactly that
    # file, removed = none. Not carved out: every term it names it or `tab.ttl` declares.
    # RE-MEASURED 2026-12-02 (reader panel Task 5, owed by Task 4): 257 -> 258 —
    # `vocab/shapes/reading-panel-shapes.ttl`, the panel's membrane, added by `0136fa09`. Measured as
    # a SET of `.ttl` against `main`: added = the two panel files, removed = none.
    assert len(artifact_files()) == len(tracked) - len(carved) == 258


def test_each_file_gets_its_own_named_graph():
    """Role is per-graph (spec §2.1); a flat union would destroy it."""
    ds = artifact_dataset()
    contexts = {c.identifier for c in ds.graphs() if len(c)}
    assert artifact_graph_iri(REPO / "vocab" / "ontology" / "etkl.ttl") in contexts
    assert len(contexts) == len(artifact_files())


def test_the_graph_iri_is_repo_relative():
    """No absolute local path may reach a failure message."""
    iri = artifact_graph_iri(REPO / "vocab" / "ontology" / "etkl.ttl")
    assert iri == URIRef("urn:iladub:artifact:vocab/ontology/etkl.ttl")
    assert str(REPO) not in str(iri)


def test_a_parse_failure_names_the_file(tmp_path, monkeypatch):
    """Never a silent skip: a skipped file is an instrument that is green by not looking."""
    bad = tmp_path / "broken.ttl"
    bad.write_text("@prefix ex: <http://example.org/> .\nex:a ex:b", encoding="utf-8")
    monkeypatch.setattr("tests.artifact_terms.artifact_files", lambda: [bad])
    with pytest.raises(ValueError, match="broken.ttl"):
        artifact_dataset()


def test_owned_prefixed_literals_are_not_mistaken_for_terms():
    """Spec §2.7: owned-root-prefixed LITERALS exist (sh:namespace, vann:preferredNamespaceUri).

    This is the standing pin on the `isinstance(node, URIRef)` guard. Without it the
    register's own headline count was inflated by 6.

    SUBSTITUTED from the plan's `len(literals) >= 12` (G6, plan rule 1). That assertion is
    unsatisfiable and its subject was the wrong set: distinct `Literal` TERMS number 11, not
    12, because the same namespace string appears both as `xsd:anyURI` (sh:namespace) and as
    a plain string (vann:preferredNamespaceUri) and those are two distinct terms. Spec §2.7's
    figure is 18, and 18 is the OCCURRENCE count — MEASURED 2026-08-29 over this population:

        occurrences 18   (sh:namespace 11, vann:preferredNamespaceUri 7)   [136 artifacts]
        distinct values 7

    RE-MEASURED after Task 5, which authors three more artifacts each carrying its own
    `vann:preferredNamespaceUri`:

        occurrences 21   distinct values 8   [139 artifacts]

    The eighth distinct value is `https://w3id.org/iladub/docgov#`, present now as a plain
    string as well as the `xsd:anyURI` a shape already carried.

    RE-MEASURED 2026-08-31 (R139's instrument half), which authors a fourth internal
    vocabulary carrying its own `vann:preferredNamespaceUri`:

        occurrences 22   distinct values 9   [146 artifacts]

    The ninth is `https://w3id.org/iladub/srccite#`. It appears ONCE, not twice as `docgov#`
    does: `source-citation-shapes.ttl` writes full IRIs inside its `sh:select` rather than
    declaring an `sh:namespace`, so no `xsd:anyURI` twin exists.

    RE-MEASURED 2026-09-30 (box-split Task 3d.1), which declares one more `sh:prefixes` node in
    `tab-shapes.ttl` (`tab:boxheadPrefixes`, for `tab:BoxheadAbsenceDecidedShape`'s body, which
    joins into the decision log and so names `dec:` and `rdfs:` terms beside `tab:`):

        occurrences 24   distinct values 9   [168 artifacts]

    +2 occurrences, both `xsd:anyURI` (`tab#` and `dec#`); the file's owned `sh:namespace` count
    goes 1 -> 3. No new distinct value: both strings were already carried.

    RE-MEASURED 2026-10-14 ([[R311]]), which declares one more `sh:prefixes` node in
    `etkl-shapes.ttl` (`etkl:prefixes-role-oracle`, for `etkl:RoleFieldOracleShape`'s body):

        occurrences 25   distinct values 9

    +1 occurrence, `xsd:anyURI` (`etkl#`); its `sh#` twin is not owned. No new distinct value.

    RE-MEASURED 2026-10-15 (holon:06 Task 3), which declares one more `sh:prefixes` node in the
    new `etkl-holon-shapes.ttl` (`etkl:holonShapesPrefixes`, for the source-equality constraint):

        occurrences 26   distinct values 9

    +1 occurrence, `xsd:anyURI` (`etkl#`); `prov#` and `sh#` are not owned. No new distinct value.

    RE-MEASURED 2026-10-31 (synthetic contract set), which declares one `sh:prefixes` node in the
    new `examples/synthetic-contracts/shapes.ttl` (`<urn:iladub:synthetic:shapes>`, for its
    `sh:sparql` bodies):

        occurrences 27   distinct values 10

    +1 occurrence, `xsd:anyURI` (`synthetic#`), and it is a NEW distinct value: `synthetic.ttl`
    carries no `vann:preferredNamespaceUri`, so no plain-string twin exists.

    (§2.7's sub-breakdown "×12, ×8" does not reproduce; the total 18 does. Recorded as a
    correction, not adjusted away.) Asserted here as EXACT NUMBERS rather than the plan's
    floor — a floor cannot detect the guard silently collecting fewer, which is the failure
    this test exists to catch.
    """
    ds = artifact_dataset()
    occurrences = [o for _, _, o, _ in ds.quads((None, None, None, None))
                   if isinstance(o, Literal) and str(o).startswith(OWNED_ROOT)]
    # 27 -> 28, 2026-12-02 (reader panel Task 3): `tab-panel.ttl`'s `vann:preferredNamespaceUri`,
    # `https://w3id.org/iladub/tab#` again, so the distinct values do not move.
    assert len(occurrences) == 28
    assert len({str(o) for o in occurrences}) == 10
    assert not any(isinstance(o, URIRef) for o in occurrences)


# =========================================================================================
# D1 — the vocabulary-role derivation (spec §2.1, §4.3). AXIOM, derivation form, open world.
# Numbers below are spec §2.2/§2.3, re-measured here.
# =========================================================================================

PROG = "https://w3id.org/iladub/progress#"


def _demanded() -> set[str]:
    from tests.artifact_terms import derive_vocabulary_terms
    return {str(o) for o in derive_vocabulary_terms().objects(None, ETKL.namesTerm)}


def _declared() -> set[str]:
    """Everything the disposer declares TODAY: published ontologies + vocab/internal."""
    from tests.query_terms import declaring_graph
    return {str(s) for s in declaring_graph().subjects()}


def _declared_by_published_only() -> set[str]:
    """The disposer as it stood BEFORE this loop widened it — the PUBLISHED, w3id-registered
    ontologies alone.

    Two different questions were being asked under one name, and Task 5 forced them apart
    (recorded here as a plan defect, G6). "How many terms does the rule DEMAND that no
    published ontology declares?" is the CENSUS — spec §2.2's 53 and §2.3's 55 — and it is a
    property of the rule and the tree, fixed for good. "How many demands are still
    undischarged?" is the INSTRUMENT's live reading, and authoring vocab/internal/ is exactly
    what was supposed to drive it to the two real defects. Measuring the first against the
    widened disposer collapses it to the second and destroys the census; the plan's Task 2 and
    Task 3 tests did that, because they were written before Task 5 existed.
    """
    from rdflib import Graph
    from tests.query_terms import ONTOLOGY_DIR
    graph = Graph()
    for path in sorted(ONTOLOGY_DIR.glob("*.ttl")):
        if not path.name.endswith("-align.ttl"):
            graph.parse(path, format="turtle")
    return {str(s) for s in graph.subjects()}


def _census() -> set[str]:
    """The rule's yield against the published ontologies — spec §2.2/§2.3's question."""
    return _demanded() - _declared_by_published_only()


#: The commit at which the 136-artifact tree below was the whole tree: the parent of the commit
#: that added `vocab/internal/`. `git log --diff-filter=A -- vocab/internal/docgov.ttl` names the
#: adder, `435049f8`, and `git ls-tree -r --name-only 72d0cffc | grep -c '\.ttl$'` is 137, minus
#: the one fixture = **136**. RE-MEASURED 2026-08-31.
_PRE_INTERNAL_COMMIT = "72d0cffcecf8081ed1c1b3905a3dbbd51c2a0c19"


def _pre_loop_artifacts():
    """The 136 tracked `.ttl` spec §2.2/§2.3 measured, i.e. before vocab/internal/ existed.

    RECONSTRUCTED FROM GIT, not proxied. This used to be `artifact_files()` minus
    `vocab/internal/`, which was exact when written and silently drifts afterwards: EVERY later
    loop's non-internal `.ttl` joins a population that is supposed to be a fixed historical tree.
    It had already drifted to 141 by R128's five `supersession-*.ttl`, and stayed green only
    because those five happen to name no undeclared owned term — so the defect was invisible
    until a loop added one that does (R139's `srccite:Citation`, 2026-08-31, which is exactly
    what exposed it). Naming the commit removes the hazard instead of guarding it; a file
    deleted since is simply absent from `artifact_files()` and drops out on its own.
    """
    tracked_then = set(subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", _PRE_INTERNAL_COMMIT],
        cwd=REPO, capture_output=True, text=True, check=True,
    ).stdout.split())
    return [p for p in artifact_files() if p.relative_to(REPO).as_posix() in tracked_then]


def _census_over(files) -> set[str]:
    """The census restricted to a chosen sub-population, so the two trees stay comparable."""
    from rdflib import Dataset
    from tests.artifact_terms import artifact_graph_iri, derive_vocabulary_terms
    dataset = Dataset()
    for path in files:
        dataset.graph(artifact_graph_iri(path)).parse(path, format="turtle")
    demanded = {str(o) for o in derive_vocabulary_terms(dataset).objects(None, ETKL.namesTerm)}
    return demanded - _declared_by_published_only()


def _undeclared_demands() -> set[str]:
    """What the instrument still refuses TODAY, against the full declaring graph."""
    return _demanded() - _declared()


CORPUS = "https://w3id.org/iladub/corpus#"

#: The two artifacts the census is measured over, and why there are two. Spec §2.2/§2.3
#: measured the rule's yield over the 136 tracked `.ttl` that existed BEFORE this loop
#: authored three more; those three are themselves artifacts, read by the same rule.
#:
#: EXTENDED 2026-08-31 (R139's instrument half). The set is the difference between the census
#: over the live tree and the census over the 136-artifact tree, so EVERY later loop that
#: authors an owned term outside that historical tree belongs in it. `srccite:Citation` is
#: R139's. The O6 AUTHORSHIP CLAIM below is unchanged and is about the first two only: those
#: are the terms an author supplied that no positional rule demanded.
SRCCITE = "https://w3id.org/iladub/srccite#"
DOCGOV = "https://w3id.org/iladub/docgov#"
_SURPLUS_IN_CENSUS = {
    CORPUS + "Verdict", CORPUS + "Adjudication",   # 2026-08-30, R128's loop
    SRCCITE + "Citation",                          # 2026-08-31, R139's loop
    CORPUS + "Firing",                             # 2026-10-17, R259: a CLASS demanded only as the range of cor:firing in the vocab (live tree), not by any shape
    # 2026-09-08, R187's figure gate. Two CLASSES and none of the nine properties
    # beside them. MEASURED, not assumed: `_demanded()` collects terms NAMED AS OBJECTS
    # (`etkl:namesTerm`), so `docgov:FigureOccurrence` and `docgov:Reading` are demanded
    # by the rdfs:domain/rdfs:range of the properties around them in
    # `vocab/internal/docgov.ttl`, while those properties are named by nothing but their
    # own declaration and so are demanded by no artifact at all. That is a DIFFERENT
    # asymmetry from srccite:Citation's, which turned on seven properties appearing only
    # inside an `sh:select` string; do not read the two as one rule.
    DOCGOV + "FigureOccurrence", DOCGOV + "Reading",
    # 2026-11-28, loop B task 2 added CORPUS + "TruthTable" and CORPUS + "OutcomeCount" here, as
    # classes demanded only as the rdfs:domain/range of the eight new corpus: terms in the live
    # vocabulary. 2026-11-28, loop B task 4 (MEASURED) removed them again: `tests/corpus-shapes.ttl`,
    # INSIDE the 136-artifact tree, now names both as sh:targetClass (TruthTableShape,
    # OutcomeCountShape), so they are demanded there and are no longer live-census surplus.
}

#: 2026-10-31 (synthetic contract set). `syn:` is demanded only by files OUTSIDE the 136-artifact
#: tree (all under `examples/synthetic-contracts/`) and declared in no published ontology, so every
#: demanded `syn:` term is live-census surplus. The set is taken from the DECLARING file, not from
#: the census, so the third census assertion compares two independent derivations. MEASURED: the
#: 52 subjects `synthetic.ttl` declares under `syn:` are exactly the 52 `syn:` terms demanded.
SYN = "https://w3id.org/iladub/synthetic#"


def _syn_declared() -> set[str]:
    from rdflib import Graph
    from tests.query_terms import SYNTHETIC_VOCAB
    return {str(s) for s in Graph().parse(SYNTHETIC_VOCAB, format="turtle").subjects()
            if str(s).startswith(SYN)}


def test_the_census_chain_from_53_to_57_with_every_step_earned():
    """Every step of the census is a NUMBER, and every step was EARNED by a named change in
    the commit that caused it — never adjusted to make a suite go green:

        53   spec §2.2, over the 136 tracked .ttl, before the SHACL path traversal
        55   + the path traversal of §4.4 (docgov:cites, docgov:citesExternal)
        57   + vocab/internal/ joining the population as three more artifacts
        56   - etkl:Contract, repaired; and 54 over the 136-artifact tree
        57   + srccite:Citation, R139's citation membrane (2026-08-31)
        62   + the five docgov: drain terms, R185's release-gate repair (2026-09-08);
             and 59 over the 136-artifact tree
        69   + the seven cor: reading terms, R187's figure register (2026-09-08);
             and 66 over the 136-artifact tree
        71   + docgov:FigureOccurrence and docgov:Reading, the same loop's gate — LIVE ONLY,
             so 66 over the 136-artifact tree is UNCHANGED and the surplus set grows by two
        72   + docgov:SourceFile, the code-scope figure gate (2026-09-09) — demanded by
             `doc-governance-shapes.ttl` as an sh:targetClass, INSIDE the 136-artifact tree,
             so BOTH numbers move by one (67 over that tree) and the surplus is unchanged

    THE LAST TWO STEPS MOVE BOTH NUMBERS BY THE SAME AMOUNT, AND THAT IS THE POINT.
    The seven cor: terms (corpus:Reading, :reading, :value, :readAt, :atCommit, :recordedIn,
    :notQuotable) repeat the drain terms' shape exactly: demanded by `tests/corpus-shapes.ttl`
    and `tests/corpus-manifest.ttl`, both INSIDE the 136-artifact tree, and declared in
    `vocab/internal/corpus.ttl`, which is not a published ontology. Same reasoning, same
    invariant, `_SURPLUS_IN_CENSUS` unchanged again — held by the third assertion below. The terms
    (docgov:ContradictionDrain, :drains, :drainedOn, :drainedBy, :drainEvidence) are demanded by
    `vocab/shapes/doc-governance-shapes.ttl`, which is INSIDE the 136-artifact tree, and declared
    in `vocab/internal/docgov.ttl`, which is not a published ontology — so they are census terms in
    the historical tree and in the live tree alike, and `_SURPLUS_IN_CENSUS` is UNCHANGED. Measured,
    not reasoned: the third assertion below is what holds it, and it would have caught the mistake
    of adding them to the surplus set.

    THAT LAST STEP IS ONE TERM, NOT EIGHT: `source-citation-shapes.ttl` names
    `srccite:Citation` as an `sh:targetClass` OBJECT, and its seven properties appear only
    inside the `sh:select` STRING, where they are a run of characters and not RDF nodes at
    all. R150's class, live again — and the reason `srccite.ttl` declares all eight anyway.

    The plan pinned 53 and 55 and stopped there, so Tasks 5 and 7 each invalidated a constant
    the plan had written as fixed (G6, recorded rather than quietly retuned). That is not a
    tuned constant: a census is a measurement OF A TREE, and this loop changes the tree twice
    — once by authoring vocabulary, once by repairing a leak. Both deltas are asserted below.

    Measured against the PUBLISHED ontologies: this is the CENSUS question — what the rule
    demands that no published ontology declares — and it is a property of the rule and the
    tree. It is NOT the instrument's live reading, which `test_the_only_undeclared_demands_
    left_are_the_two_live_defects` holds. Conflating the two destroys the census, and the
    plan's Task 2 and Task 3 tests did exactly that, having been written before Task 5 existed.

    THE DELTA IS THE AUTHORSHIP EVIDENCE, and this is a second and sharper O6 (spec §7).
    Authoring the three internal vocabularies moved the census by exactly two, and the two
    are `corpus:Verdict` and `corpus:Adjudication` — classes the pre-loop tree NEVER demanded,
    which exist because an author decided what the verdict individuals and the adjudication
    nodes ARE. A transcription of the census cannot move the census.
    """
    # 71 / 77 since R259 task 1: cor:firing, :reason, :live, :superseded are demanded by
    # `tests/corpus-shapes.ttl` (FiringShape), INSIDE the tree, and declared in the internal
    # `vocab/internal/corpus.ttl` — both numbers move by four, the surplus is unchanged.
    # 72 / 78 since R259 task 3: cor:disposes is demanded by `tests/corpus-shapes.ttl`
    # (DisposalShape) and declared in the same internal vocabulary — both move by one.
    # 73 / 80 since tab:07 task 2 (MEASURED; the spec's A9 prediction of 75/81 was a proposition
    # and was refuted): only cor:judgedAgainst is demanded INSIDE the 136-artifact tree, as a
    # sh:path in DisposalShape, so the historical count moves by one. cor:snapshotOf, :durable
    # and the snapshot's firing terms appear only inside `sh:select` strings, which are not RDF
    # nodes, so they are demanded by nothing. cor:Snapshot is demanded only as the rdfs:range
    # of cor:judgedAgainst in the live vocabulary, like cor:Firing, so it joins
    # `_SURPLUS_IN_CENSUS` and the live count moves by two.
    # 75 / 81 since tab:07 task 4 (MEASURED): the first two real disposals in
    # `tests/corpus-manifest.ttl`, INSIDE the tree, use `a cor:Snapshot` and `cor:blob`, so both
    # are demanded there and the historical count moves by two. cor:Snapshot was already in the
    # live census, so it LEAVES `_SURPLUS_IN_CENSUS` and the live count moves by one (cor:blob).
    # This is the spec's A9 prediction of 75/81, met one task later than it predicted.
    # 75 / 133 since 2026-10-31 (synthetic contract set, MEASURED): the 52 `syn:` terms are
    # demanded only outside the 136-artifact tree, so the historical count does not move and the
    # live count moves by 52; they join the surplus as `_syn_declared()`, which is exactly them.
    assert len(_syn_declared()) == 52
    # 75 / 135 since loop B task 2 (MEASURED): the eight truth-table / firing-page terms are
    # declared in `vocab/internal/corpus.ttl` and demanded by no shape yet, so the historical count
    # does not move (75). Two CLASSES, corpus:TruthTable and corpus:OutcomeCount, are demanded as
    # the domain/range of the new properties, so the live count moves by two (133 -> 135) and they
    # join `_SURPLUS_IN_CENSUS`, like cor:Firing. The six properties are demanded by nothing.
    # 82 / 140 since loop B task 4 (MEASURED, 2026-11-28): `tests/corpus-shapes.ttl`, INSIDE the
    # tree, gains five sh:path uses -- cor:onPage (FiringShape), cor:coversPage, cor:outcomeCount
    # (TruthTableShape), cor:outcome, cor:count (OutcomeCountShape) -- and two sh:targetClass uses,
    # cor:TruthTable and cor:OutcomeCount. All seven are now demanded in the historical tree, so it
    # moves by seven (75 -> 82). The five properties are new to the live census (135 -> 140); the two
    # classes were already in it, so they LEAVE `_SURPLUS_IN_CENSUS` instead of moving the count.
    assert len(_census_over(_pre_loop_artifacts())) == 82
    assert len(_census()) == 140
    assert _census() - _census_over(_pre_loop_artifacts()) == _SURPLUS_IN_CENSUS | _syn_declared()


def test_the_prog_vocabulary_is_21_terms():
    """Spec §2.3 (M3): the role rule reproduces R142's corrected census term-for-term,
    by a method that shares nothing with the lexical scan that produced it."""
    assert len({t for t in _census() if t.startswith(PROG)}) == 21


def test_the_etkl_leak_is_repaired_and_nothing_is_left_undeclared():
    """Spec §2.4 (M4) — O1's subject, AFTER the repair.

    Written as a pin on the repair rather than on the defect, because Task 7 removes the
    defect and a test asserting `etkl:Contract in _undeclared_demands()` — which is what the
    plan supplied — cannot survive its own loop (G6). The evidence that the defect was real
    is the RED commit 36ab900, which quotes the eight refusals, and the FALSIFICATION block
    that restores `etkl:Contract` and shows O1 red again.

    The second assertion is the stronger claim: after both repairs NOTHING the two demands
    reach is undeclared. That is the state the membrane is now holding.
    """
    from tests.query_terms import REPO
    for name in ("doc-a-contract.ttl", "doc-b-contract.ttl"):
        text = (REPO / "examples" / "federation" / name).read_text(encoding="utf-8")
        assert "etkl:SemanticDataContract" in text
        assert "etkl:Contract " not in text and "etkl:Contract;" not in text
    assert _undeclared_demands() == set()


def test_an_arc_instance_iri_is_not_demanded():
    """Spec §2.2. NOTE (plan-rule 5, spec §9): this asserts the term is NOT DEMANDED.
    It does NOT assert the term 'is an instance' — spec §9 scopes that claim out, and
    the rule makes no such claim. Do not strengthen this assertion."""
    assert PROG + "criterion:holon:05" not in _demanded()


def test_a_shacl_shape_node_is_not_demanded():
    """Spec §2.2: no owned IRI is used as a SHACL metaclass, and sh:node with an owned
    object has zero occurrences — so shape nodes fall out on their own, unfiltered."""
    assert "https://w3id.org/iladub/docgov#DocumentShape" not in _demanded()


def test_every_artifact_is_typed_for_the_membrane():
    """O4's precondition: the membrane targets etkl:VocabularyArtifact by class."""
    from rdflib import RDF
    from tests.artifact_terms import derive_vocabulary_terms
    g = derive_vocabulary_terms()
    typed = set(g.subjects(RDF.type, ETKL.VocabularyArtifact))
    assert len(typed) == len(artifact_files())
    assert all(isinstance(s, URIRef) for s in typed)


# =========================================================================================
# Task 3 — SHACL property-path traversal (spec §2.3, §4.4). Positional, not heuristic: a term
# inside a property path IS being used as a property, and the construct set is exhaustively
# fixed by the SHACL recommendation, so completeness is by construction, not by tuning.
# =========================================================================================

DOCGOV = "https://w3id.org/iladub/docgov#"


def test_a_term_inside_a_blank_node_path_is_reached():
    """O3 (spec §7). The sole blank-node sh:path in the tree hides docgov:citesExternal
    behind an RDF list (spec §2.3); its sibling docgov:cites survives only by accident,
    because a .rq also names it."""
    assert DOCGOV + "citesExternal" in _demanded()


def test_the_path_traversal_adds_exactly_two_terms():
    """Spec §2.3, MEASURED by running the traversal rather than predicting it: over the
    136-artifact tree the census was 53 without it and 55 with it, and the two added are
    docgov:cites and docgov:citesExternal. Over the .ttl corpus ALONE both are hidden —
    docgov:cites's rescuing occurrence is in the .rq population, which this derivation does
    not read. Asserting the DELTA as well as the total is what makes this a check that the
    traversal does not OVER-reach.

    The total here is 54, not 55: repairing etkl:Contract removed one term from the same
    tree (see `test_the_census_chain_from_53_to_57_with_every_step_earned` for the full
    chain). The two terms this test is about are unaffected, and are asserted by name — the
    number alone was never the claim.

    67, not 66, since 2026-09-09: `docgov:SourceFile` joined the same tree the same way the
    drain terms did — demanded by a shape inside it, declared in an internal vocabulary. The
    two terms this test is about are still asserted by name and still unaffected.
    71 since R259 task 1 (four cor: firing terms, same way); 72 since R259 task 3
    (cor:disposes, demanded by DisposalShape, same way); 73 since tab:07 task 2
    (cor:judgedAgainst, a sh:path of DisposalShape, same way); 75 since tab:07 task 4
    (cor:Snapshot and cor:blob, used by the two real disposals in the manifest); 82 since loop B
    task 4, 2026-11-28 (cor:onPage, :coversPage, :outcomeCount, :outcome, :count as sh:path and
    cor:TruthTable, :OutcomeCount as sh:targetClass in `tests/corpus-shapes.ttl`, same way)."""
    assert len(_census_over(_pre_loop_artifacts())) == 82
    assert {DOCGOV + "cites", DOCGOV + "citesExternal"} <= _census()


def test_the_fixture_path_hides_an_undeclared_term_from_a_naive_reading():
    """The traversal, isolated on the fixture, WITH its selectivity asserted.

    Both owned terms sit behind the same blank node and the same RDF list, so a derivation
    that reads only the direct object of sh:path sees NEITHER. One of them is declared and
    one is not, so a derivation that demands everything it reaches would fail this too.
    """
    from tests.artifact_terms import (
        BLANK_PATH_FIXTURE,
        derive_vocabulary_terms,
        from_fixture,
    )
    demanded = {str(o) for o in
                derive_vocabulary_terms(from_fixture(BLANK_PATH_FIXTURE)).objects(None, ETKL.namesTerm)}
    assert "https://w3id.org/iladub/etkl#NoSuchPathTermAnywhere" in demanded
    assert "https://w3id.org/iladub/etkl#SemanticDataContract" in demanded
    assert demanded - _declared() == {"https://w3id.org/iladub/etkl#NoSuchPathTermAnywhere"}
    assert demanded - _declared_by_published_only() == {"https://w3id.org/iladub/etkl#NoSuchPathTermAnywhere"}


def test_the_fixtures_are_not_in_the_population():
    """A fixture that joined the population would turn the suite permanently red and the
    instrument permanently meaningless."""
    names = {p.name for p in artifact_files()}
    assert "artifact-blank-path-fixture.ttl" not in names
    assert "artifact-undeclared-term-leak.ttl" not in names


# =========================================================================================
# D2 — align-module subjects (spec §4.1). R117's own sentence, turned into an oracle.
# AXIOM, derivation form, open world; licensed by the PURPOSE of the file family rather than
# by triple position, which is exactly why it cannot be folded into D1.
# =========================================================================================

TAB = "https://w3id.org/iladub/tab#"


def _align_demanded() -> set[str]:
    """Everything D2 demands, before any disposer is consulted."""
    from tests.artifact_terms import derive_alignment_subjects
    return {str(o) for o in derive_alignment_subjects().objects(None, ETKL.namesTerm)}


def _align_demands() -> set[str]:
    """What D2 demands that nothing declares — the instrument's live reading."""
    return _align_demanded() - _declared()


#: R117's live instance, dangling from the day tab-fno-align.ttl was written until 2026-08-29.
AGG_FNS = {TAB + n for n in
           ("aggFnSum", "aggFnMean", "aggFnMin", "aggFnMax", "aggFnCount", "aggFnProduct")}


def test_the_six_aggregation_terms_are_demanded_and_now_declared():
    """O2's subject (spec §2.5, M5) — R117's live instance, and its repair.

    D2 still DEMANDS all six: that is the demand R117 asked for and it must not weaken.
    What changed is the disposer — vocab/ontology/tab.ttl declares them — so the demand is
    now discharged rather than dangling. Asserting both halves is what keeps this a test of
    the instrument and not merely of the repair: `_align_demanded()` is the raw demand,
    `_align_demands()` is what survives the declaring graph.
    """
    assert AGG_FNS <= _align_demanded()
    assert _align_demands() == set()


def test_ontology_document_iris_are_not_demanded():
    """Spec §4.1: 9 before the owl:Ontology exclusion, 6 after. An ontology document IRI
    is not a vocabulary term and no ontology declares it."""
    assert "https://w3id.org/iladub/hga-alignment" not in _align_demanded()
    assert "https://w3id.org/iladub/dec/hga-alignment" not in _align_demanded()


def test_d2_reaches_something_d1_cannot():
    """The whole justification for a second demand (spec §4.1), measured WHERE IT IS TRUE:
    over the align family itself.

    Spec §2.6 class 1 measures the align family's vocabulary-role count at ZERO — an aligned
    term is always a SUBJECT, so D1 is structurally blind there. Restricted to
    `tab-fno-align.ttl`, D1 reaches nothing and D2 reaches all six.

    RESTRICTED to that one file rather than asserting over the whole tree (G6): since Task 7
    declared the six in tab.ttl, D1 now reaches them THERE, as the objects of their own
    `rdf:type` triples. That is real and harmless, and it would silently hollow out the
    whole-tree form of this assertion — which is exactly the kind of test that passes while
    pinning nothing.
    """
    from rdflib import Dataset
    from tests.artifact_terms import (artifact_graph_iri, derive_alignment_subjects,
                                      derive_vocabulary_terms)
    from tests.query_terms import ONTOLOGY_DIR
    align = ONTOLOGY_DIR / "tab-fno-align.ttl"
    ds = Dataset()
    ds.graph(artifact_graph_iri(align)).parse(align, format="turtle")
    d1 = {str(o) for o in derive_vocabulary_terms(ds).objects(None, ETKL.namesTerm)}
    d2 = {str(o) for o in derive_alignment_subjects(ds).objects(None, ETKL.namesTerm)}
    assert d1 == set()
    assert d2 == AGG_FNS
