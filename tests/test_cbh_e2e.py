"""tests/test_cbh_e2e.py — Loop Q Task 7 (spec 2026-08-04): the CBH end-to-end composition.

Corpus-marked, skip-if-absent like tests/test_corpus_stem.py. ONE module-scoped compile of
`corpus/ag-trade/cbh-stem-2026-08-03.pdf` via `compile_document` feeds three tests that
compose the WHOLE loop-Q chain in one document:

  (a) STRUCTURAL — the section-repair driver (§4.0/§4.1): four escalated ruled bands
      recognized as one intra-page repeating group, repaired, adopted, and chained into
      one 4-member logical table.
  (b) GROUNDING (§4.2) — `ground_document` against the CBH demo contract trio, with an
      abstaining Fake proposer (imitating tests/test_corpus_stem.py's ABSTAIN idiom): every
      GroundedNode behind exactly one accountable promotion; records carry the section
      captions as undiscriminated `is_section_marker` candidates; record identities are
      section-prefixed and distinct across sections.
  (c) THE CASCADE (§4.3) — the record identity prefixes (the table's FIRST caption, the
      value `feed.table_records` already used to keep GERALDTON's r0 distinct from
      KWINANA's r0) are the clean marker set spec §4.2's "attribution never waits for
      naming" boundary calls for; fed to `resolve_split_key_name`, they resolve the
      denormalized dimension to the contract's `port` field via the unique-admitting-field
      AXIOM arm — no LLM call needed on this specimen (a raising proposer proves the
      short-circuit) — with exactly one `iladub:PromotionDecision`. The notice strips that
      also arrive as `is_section_marker=True` candidates on the same records (Task 5:
      every caption of a captioned table is injected into every one of its records,
      undiscriminated) are NOT part of the marker set the cascade resolves against — they
      never became a record's identity prefix, so they play no part in the arm-2 whole-set
      membership check.

Tallies are printed (edition-dependent); structural invariants are asserted
(edition-independent, per the loop-K/loop-L/loop-M precedent these tests all follow).
"""
import pytest

from pathlib import Path

from rdflib import RDF, Graph, Namespace, URIRef

REPO = Path(__file__).resolve().parent.parent
CBH = REPO / "corpus" / "ag-trade" / "cbh-stem-2026-08-03.pdf"
CONTRACT = "examples/shipping/cbh-contract.ttl"
TERMS = "examples/shipping/cbh-terms.ttl"
SHAPES = "examples/shipping/cbh-shapes.ttl"

ILADUB = Namespace("https://w3id.org/iladub#")
CBHNS = Namespace("https://example.org/cbh#")

pytestmark = pytest.mark.corpus

needs_cbh = pytest.mark.skipif(not CBH.is_file(),
                                reason="corpus not populated (scripts/fetch_corpus.py)")


class _RaisingProposer:
    """Proves the cascade's arm-2 short-circuit: calling this on this specimen must never
    happen — CBH's four bare port markers whole-set-admit exactly one contract field, so
    the NEURAL arm 3 is never reached."""
    def propose_split_key_name(self, markers, context):
        raise AssertionError("the proposer must not be called — CBH's port markers "
                              "whole-set-admit a UNIQUE contract field (arm 2)")


@pytest.fixture(scope="module")
def cbh_document():
    """The whole-document compile, ONCE per module (imitates tests/test_corpus_stem.py's
    `stem_document` fixture, F7 of loop M): ~55-60s measured, shared by all three tests
    below rather than re-paid per test. `DocumentReport` is frozen and read-only from here."""
    if not CBH.is_file():
        pytest.skip("corpus not populated (scripts/fetch_corpus.py)")
    from iladub.etkl.document import compile_document
    return compile_document(str(CBH))


@pytest.fixture(scope="module")
def cbh_grounded(cbh_document):
    """Grounds the compiled document once against the CBH demo contract trio (§4.4), with
    an abstaining proposer (test_corpus_stem.py's ABSTAIN idiom: field_iri=None -> any
    non-exact-match concept falls straight to quarantine, so the port/commodity SCHEME
    membership oracle — not a proposer guess — is what grounds anything here)."""
    from iladub.feed import ground_document
    from iladub.ground import load_contract
    from iladub.propose_ground import FakeGroundingProposer, GroundingProposal

    contract = load_contract(CONTRACT)
    terms = Graph().parse(TERMS, format="turtle")
    shapes = Graph().parse(SHAPES, format="turtle")
    abstain = FakeGroundingProposer(GroundingProposal(
        None, str(CBHNS) + "x", 0.1, "n/a", "urn:iladub:suggester/fake"))
    g = Graph()
    result = ground_document(cbh_document.graph, contract, abstain, terms, shapes, g)
    return contract, terms, shapes, result, g


# --- (a) structural: repair, chain, score -------------------------------------------

@needs_cbh
def test_cbh_sections_repaired_and_chained(cbh_document):
    """The section-repair driver (spec §4.0/§4.1), measured end-to-end on the real
    document: four still-escalated ruled bands (CBH's doubled-edge geometry defeats
    band-level peel/weld, spec §4.0's own worked case) are recognized as one intra-page
    repeating group, repaired via the ink-witness path, and every one of the four
    admits through the membrane -> adopted -> chained into ONE 4-member logical table.

    The score floor is 0.90 — deliberately AT-OR-BELOW the measured value (corpus-manifest
    convention: never pin the measured number itself as the floor), so this is a
    regression guard, not a re-assertion of the measurement. The measured score is
    PRINTED for the controller's cross-check, never hardcoded as an assertion bound."""
    rep = cbh_document
    print(f"\nCBH document: score={rep.score:.4f} pages={len(rep.pages)} "
          f"repaired_bands={rep.repaired_bands} chains={rep.chains}")
    assert rep.score >= 0.90, f"score {rep.score:.4f} below the 0.90 floor"
    # four repaired sections, all adopted (repaired_bands only ever holds ADOPTED bands —
    # DocumentReport's own docstring: a candidate whose pass-2 re-read still escalates
    # leaves no entry here)
    assert len(rep.repaired_bands) == 4, rep.repaired_bands
    assert len({page for page, _ in rep.repaired_bands}) == 1     # CBH is a 1-page document
    # a 4-chain: the driver stitched all four repaired sections into one logical table
    four_chains = [c for c in rep.chains if len(c) == 4]
    assert len(four_chains) == 1, rep.chains


# --- (b) grounding: promotion invariant, section-key candidates, distinct identities ---

@needs_cbh
def test_cbh_grounds_with_section_key_candidates(cbh_document, cbh_grounded):
    """Grounding (spec §4.2) against the CBH demo contract trio: every GroundedNode behind
    exactly one accountable promotion (the §3 invariant, run here on the FULL repaired
    document, not a synthetic fixture); records of a repaired section carry that section's
    captions as undiscriminated `is_section_marker` candidates (Task 5's injection, read
    back here through the real grounding path rather than a hand-built graph); and record
    identities are section-prefixed and stay distinct across sections (no two ports'
    row 0 collide)."""
    from iladub.feed import table_records

    contract, terms, shapes, result, g = cbh_grounded
    grounded = set(g.subjects(RDF.type, ILADUB.GroundedNode))
    candidates = set(g.subjects(RDF.type, ILADUB.CandidateConcept))
    print(f"\nCBH grounding: records={result.records} grounded={result.grounded} "
          f"still-quarantined={result.proposed} candidate-pool={len(candidates)}")
    assert len(grounded) == result.grounded > 0
    assert result.proposed > 0                     # honest quarantine tally, not zero

    # the §3 invariant: every grounded node behind EXACTLY one promotion decision
    for n in grounded:
        assert len(list(g.objects(n, ILADUB.wasPromotedBy))) == 1

    # section-key candidates: at least one record carries a section marker whose text is
    # one of the contract's own scheme-port labels (GERALDTON etc.), proving Task 5's
    # injection reached the real document, not just its unit fixture.
    from rdflib.namespace import SKOS
    recs = table_records(cbh_document.graph)
    marker_texts = {c.text for r in recs for c in r.concepts if c.is_section_marker}
    port_labels = {str(terms.value(s, SKOS.prefLabel))
                   for s in terms.subjects(SKOS.inScheme, CBHNS["scheme-port"])}
    print(f"distinct is_section_marker texts: {len(marker_texts)}  "
          f"port-scheme labels present among them: {marker_texts & port_labels}")
    assert marker_texts & port_labels, marker_texts

    # identities: section-prefixed and distinct — two different sections' "row 0" never
    # collide (the record subject IS the prefixed row_id, per feed._record_uri)
    prefixed = [r.row_id for r in recs if " > " in r.row_id]
    assert prefixed, "no section-prefixed records at all"
    assert len(prefixed) == len(set(prefixed)), "section-prefixed identities collided"
    sections = {rid.split(" > ")[0] for rid in prefixed}
    print(f"section-prefixed records: {len(prefixed)} across sections: {sorted(sections)}")
    assert len(sections) >= 2, sections            # more than one section actually keyed


# --- (b2) R207: the section key reaches the RECORD as its port ------------------------

@needs_cbh
def test_cbh_every_sectioned_record_carries_its_section_port(cbh_document, cbh_grounded):
    """Before R207 (measured 2026-09-10 at `6842c5f`): 58 of 58 cbh records had NO `cbh:port`
    after grounding — the four port captions were injected on every record and quarantined on
    every record, because a marker's text is its value and `exact_field` compares text to field
    NAMES. Now every section-prefixed record carries exactly one `cbh:port`, and it is the
    section's own key (the identity prefix), grounded to the port scheme's concept through
    `scheme_member` — the marker branch (`ground.marker_field`), no proposer. The notice strips
    on the same records still ground nowhere. Corpus pin of the R207 handoff § 2."""
    from iladub.feed import _record_uri, table_records
    from rdflib.namespace import SKOS

    contract, terms, shapes, result, g = cbh_grounded
    recs = table_records(cbh_document.graph)
    sectioned = [r for r in recs if " > " in r.row_id]
    assert sectioned
    port_of_label = {str(terms.value(s, SKOS.prefLabel)): s
                     for s in terms.subjects(SKOS.inScheme, CBHNS["scheme-port"])}
    for r in sectioned:
        key = r.row_id.split(" > ")[0]
        ports = list(g.objects(_record_uri(r.row_id), CBHNS.port))
        assert [str(p) for p in ports] == [key], (r.row_id, ports)
    unsectioned = [r for r in recs if " > " not in r.row_id]
    assert not any(list(g.objects(_record_uri(r.row_id), CBHNS.port)) for r in unsectioned)
    # the scheme carries a fifth port (Bunbury) the roster never sections under: the grounded
    # targets are exactly the ports the page's sections name, no more and no fewer
    named = {port_of_label[r.row_id.split(" > ")[0]] for r in sectioned}
    grounded_to_ports = {o for o in g.objects(None, ILADUB.groundsTo)} & set(port_of_label.values())
    assert grounded_to_ports == named and len(named) == 4, (grounded_to_ports, named)
    print(f"\nR207: {len(sectioned)} sectioned records, each with its section port; "
          f"grounded={result.grounded} proposed={result.proposed}")


# --- (c) the cascade: dimension-name resolution end to end --------------------------

@needs_cbh
def test_cbh_cascade_resolves_port(cbh_document, cbh_grounded):
    """The naming cascade (spec §4.3), fed the REAL document's record identities rather
    than a synthetic marker list: the distinct section-prefix values (the table's FIRST
    caption per repaired section, per feed.table_records's "attribution never waits for
    naming" idiom — Task 5) are CBH's clean key-marker set. Fed to
    `resolve_split_key_name`, they whole-set-admit exactly one CBH contract field
    (`port`) -> the unique-admitting-field AXIOM arm asserts, no LLM call, exactly one
    `iladub:PromotionDecision`.

    The notice strips (e.g. 'BERTH MAY BE UNAVAILABLE...') are ALSO injected as
    `is_section_marker=True` candidates on the very same records (Task 5's undiscriminated
    injection), but never became a record's identity PREFIX (feed.table_records only
    prefixes with the table's FIRST caption) — so they are asserted here NOT to be part of
    the marker set the cascade actually resolves against, the concrete measured meaning of
    spec §4.3's "non-member markers quarantine as values regardless" boundary."""
    from iladub.feed import table_records
    from iladub.splitkey import resolve_split_key_name

    contract, terms, shapes, result, g = cbh_grounded
    recs = table_records(cbh_document.graph)

    prefix_markers = sorted({r.row_id.split(" > ")[0] for r in recs if " > " in r.row_id})
    all_marker_texts = {c.text for r in recs for c in r.concepts if c.is_section_marker}
    notices = all_marker_texts - set(prefix_markers)
    print(f"\nCBH cascade: prefix (identity-key) markers = {prefix_markers}")
    print(f"notice-only is_section_marker texts (present on records, excluded from the "
          f"cascade's marker set) = {len(notices)}")
    assert notices, "expected at least one notice-only marker on this specimen"
    assert not (notices & set(prefix_markers))     # disjoint by construction

    cascade_graph = Graph()
    res = resolve_split_key_name(prefix_markers, contract, terms, _RaisingProposer(),
                                  cascade_graph)
    print(f"resolution: outcome={res.outcome} name={res.name} arm={res.arm} "
          f"ambiguity_score={res.ambiguity_score}")

    assert res.outcome == "asserted"
    assert res.name == "port"
    assert res.arm == "unique-admitting-field"          # the AXIOM arm, asserted explicitly
    assert res.ambiguity_score == 1
    assert res.field is not None and res.field.fills_property == str(CBHNS.port)

    grounded_nodes = list(cascade_graph.subjects(RDF.type, ILADUB.GroundedNode))
    promotions = list(cascade_graph.subjects(RDF.type, ILADUB.PromotionDecision))
    assert len(grounded_nodes) == 1
    assert len(promotions) == 1
    assert cascade_graph.value(grounded_nodes[0], ILADUB.wasPromotedBy) is not None
    assert cascade_graph.value(grounded_nodes[0], ILADUB.groundsTo) == CBHNS.port


# --- (d) the implicit-entity resolver on the real document (spec 2026-11-30 § 6, § 11–§ 14) ---
#
# The reference is the locally fetched UN/LOCODE snapshot (`scripts/fetch_unlocode.py`; § 13:
# fetched, never committed, never in CI), so these tests skip when it is absent as well as when
# the corpus is. The kind proposer is the RECORDED one with no live reader: a replay never calls
# a model, and an unrecorded question degrades to CANNOT_TELL (`implicitkey_reader`), which
# `test_cbh_every_kind_question_is_recorded` refuses to let happen silently.
#
# Figures pinned below were MEASURED (task-7 report): on `main` @ be299da7 the scheme-supplied
# grounding is 183 grounded / 749 proposed, and the scheme-stripped one 138 / 794 (abstaining
# grounding proposer, `validate_shapes=True`). With the reference the stripped grounding is
# 187 / 745: the 49 section-prefixed records' captions are promoted, 11 + 17 + 15 + 6.

UNLOCODE = REPO / "reference" / "unlocode" / "code-list.csv"
needs_unlocode = pytest.mark.skipif(
    not UNLOCODE.is_file(), reason="UN/LOCODE reference not fetched (scripts/fetch_unlocode.py)")

ETKLNS = Namespace("https://w3id.org/iladub/etkl#")
DECNS = Namespace("https://w3id.org/iladub/dec#")
PROVNS = Namespace("http://www.w3.org/ns/prov#")
CBH_ROWS = {"GERALDTON": "urn:iladub:unlocode:AUGET", "KWINANA": "urn:iladub:unlocode:AUKWI",
            "ALBANY": "urn:iladub:unlocode:AUALH", "ESPERANCE": "urn:iladub:unlocode:AUEPR"}


class _AskedLog:
    """Wraps the recorded proposer and remembers every question key it was asked."""
    def __init__(self, inner):
        self.inner, self.keys = inner, []

    def propose_kind(self, labels, headers):
        from iladub.implicitkey_reader import question_key
        self.keys.append(question_key(labels, headers))
        return self.inner.propose_kind(labels, headers)


def _ground_implicit(doc_graph, tmp_path, *, stripped, reference):
    """Ground CBH under the § 11 Q4 strip (only `cbh:f-port etkl:admissibleScheme` and the
    `cbh:scheme-port` members removed) or the demo trio as shipped, through the membrane."""
    from rdflib.namespace import SKOS
    from iladub.feed import ground_document
    from iladub.ground import load_contract
    from iladub.implicitkey_reader import RecordedImplicitKindProposer
    from iladub.propose_ground import FakeGroundingProposer, GroundingProposal
    from iladub.unlocode import SeaportReference

    cg = Graph().parse(CONTRACT, format="turtle")
    terms = Graph().parse(TERMS, format="turtle")
    if stripped:
        assert (CBHNS["f-port"], ETKLNS.admissibleScheme, CBHNS["scheme-port"]) in cg
        cg.remove((CBHNS["f-port"], ETKLNS.admissibleScheme, None))
        for c in list(terms.subjects(SKOS.inScheme, CBHNS["scheme-port"])):
            terms.remove((c, None, None))
    p = tmp_path / "contract.ttl"
    cg.serialize(p, format="turtle")
    abstain = FakeGroundingProposer(GroundingProposal(
        None, str(CBHNS) + "x", 0.1, "n/a", "urn:iladub:suggester/fake"))
    asked = _AskedLog(RecordedImplicitKindProposer(live=None))
    kw = {}
    if reference:
        kw = {"reference": SeaportReference.load(UNLOCODE), "kind_proposer": asked}
    g = Graph()
    result = ground_document(doc_graph, load_contract(str(p)), abstain, terms,
                             Graph().parse(SHAPES, format="turtle"), g,
                             validate_shapes=True, **kw)      # the membrane must conform
    return result, g, asked


@pytest.fixture(scope="module")
def cbh_implicit(cbh_document, tmp_path_factory):
    """F1 real: scheme stripped, reference supplied — and the same strip without it."""
    if not UNLOCODE.is_file():
        pytest.skip("UN/LOCODE reference not fetched (scripts/fetch_unlocode.py)")
    tmp = tmp_path_factory.mktemp("cbh-implicit")
    return (_ground_implicit(cbh_document.graph, tmp, stripped=True, reference=True),
            _ground_implicit(cbh_document.graph, tmp, stripped=True, reference=False))


@needs_cbh
@needs_unlocode
def test_cbh_f1_real_port_captions_ground_to_unlocode(cbh_document, cbh_implicit):
    """F1 on the real document (spec § 6, § 11 Q4, § 14): with the port scheme gone and the
    reference supplied, the four row-0 captions carry their UN/LOCODE rows as `etkl:referenceMatch`
    (ALBANY through the sibling country, not its US row), and each of the 49 section-prefixed
    records' caption candidates is promoted to its section's row under a decision that is
    `dec:partOf` the group's — 11 + 17 + 15 + 6 — while the membrane conforms."""
    from collections import Counter
    from iladub.feed import _record_uri, table_records

    (res, g, _asked), (res0, _g0, _a0) = cbh_implicit
    print(f"\nF1 real: stripped {res0} -> with reference {res}")
    matches = {str(s): str(o) for s, _, o in g.triples((None, ETKLNS.referenceMatch, None))}
    caps = {s for s, _, _ in g.triples((None, ETKLNS.referenceMatch, None))}
    assert len(caps) == 4, matches
    assert sorted(str(o) for _, _, o in g.triples((None, ETKLNS.referenceMatch, None))) \
        == sorted(CBH_ROWS.values())
    for cap in caps:
        assert str(cap).endswith("-bandcap0"), cap              # the row-0 captions only

    # per-record promotions: GNs whose PD is part of a larger (group) decision
    per_record = Counter(str(g.value(gn, ILADUB.groundsTo))
                         for gn in g.subjects(RDF.type, ILADUB.GroundedNode)
                         if (g.value(gn, ILADUB.wasPromotedBy), DECNS.partOf, None) in g)
    assert per_record == Counter({CBH_ROWS["GERALDTON"]: 11, CBH_ROWS["KWINANA"]: 17,
                                  CBH_ROWS["ALBANY"]: 15, CBH_ROWS["ESPERANCE"]: 6}), per_record
    sectioned = [r for r in table_records(cbh_document.graph) if " > " in r.row_id]
    assert len(sectioned) == sum(per_record.values()) == 49
    for r in sectioned:                                  # each record carries its own port
        assert [str(p) for p in g.objects(_record_uri(r.row_id), CBHNS.port)] \
            == [r.row_id.split(" > ")[0]], r.row_id
    assert (res.grounded - res0.grounded, res0.proposed - res.proposed) == (49, 49)
    assert (res.grounded, res.proposed) == (187, 745)


@needs_cbh
@needs_unlocode
def test_cbh_row1_notices_stay_proposed(cbh_document, cbh_implicit):
    """The captionRow-1 notice group heads the same four isomorphic sub-tables, so O1 admits it
    (spec § 12); it is refused by the proposer's CANNOT_TELL (recorded) or by O2, never admitted.
    So is every other notice group. No notice text is reviewed by any decision, and no
    `etkl:referenceMatch` lands on a caption below row 0."""
    (res, g, _asked), _ = cbh_implicit
    refused = {str(g.value(cc, ILADUB.surfaceText)): [str(w) for w in g.objects(cc, ILADUB.refusedBecause)]
               for cc in set(g.subjects(ILADUB.refusedBecause, None))}
    print(f"\nrefused caption groups: {len(refused)}")
    for text, why in sorted(refused.items()):
        print(f"  {text[:60]!r} <- {why}")
    assert refused
    assert not any(lab in text for text in refused for lab in CBH_ROWS)
    for why in refused.values():
        assert why and all(w.startswith("proposer:") or w.startswith("O2") for w in why), why
    row1 = [t for t in refused if t.startswith("BERTH MAY BE UNAVAILABLE 2000HRS 04TH AUG")]
    assert len(row1) == 1 and "PORT MAINTENANCE SHUTDOWN AM 01ST SEPT" in row1[0], refused

    # PROVENANCE TO THE PAGE (final review I3): the refusal is reached FROM THE CAPTIONS, through
    # the group candidate's prov:wasDerivedFrom, never by matching its surface text. The row-1
    # group is the one at the port group's own position, one caption row down.
    from iladub.etkl.captiongroup import caption_groups
    groups = caption_groups(cbh_document.graph)
    (ports,) = [gr for gr in groups if sorted(m[1] for m in gr.members) == sorted(CBH_ROWS)]
    (notice_row,) = [gr for gr in groups if gr.position == (ports.position[0], 1)]
    notice_caps = {URIRef(cap) for cap, _l, _t in notice_row.members}
    reached = {cc for cap in notice_caps for cc in g.subjects(PROVNS.wasDerivedFrom, cap)
               if (cc, ILADUB.refusedBecause, None) in g}
    assert len(reached) == 1, reached
    (cc,) = reached
    assert set(g.objects(cc, PROVNS.wasDerivedFrom)) == notice_caps
    assert all(str(w).startswith(("proposer:", "O2")) for w in g.objects(cc, ILADUB.refusedBecause))
    # And every refusal names its whole caption group, so none is reachable only by its text.
    member_sets = [{URIRef(c) for c, _l, _t in gr.members} for gr in groups]
    for cc in set(g.subjects(ILADUB.refusedBecause, None)):
        assert set(g.objects(cc, PROVNS.wasDerivedFrom)) in member_sets, cc

    notices = [c for c in g.subjects(RDF.type, ILADUB.CandidateConcept)
               if any(k in str(g.value(c, ILADUB.surfaceText)) for k in ("BERTH", "MAINTENANCE"))]
    assert notices
    for c in notices:
        assert not set(g.subjects(ILADUB.reviews, c)), c
    for s, _, _ in g.triples((None, ETKLNS.referenceMatch, None)):
        assert str(s).endswith("-bandcap0"), s


@needs_cbh
@needs_unlocode
def test_cbh_every_kind_question_is_recorded(cbh_implicit):
    """A replay must find every question the CBH compile asks, or it silently degrades to
    CANNOT_TELL. The five keys asked are exactly the five recorded under `readings/split_key/`,
    and the port group's recorded kind is SEAPORT."""
    from iladub.implicitkey_reader import READINGS_DIR, RecordedImplicitKindProposer, question_key

    (_res, _g, asked), _ = cbh_implicit
    print(f"\nasked {len(asked.keys)} kind question(s): {asked.keys}")
    assert len(asked.keys) == len(set(asked.keys)) == 5
    missing = [k for k in asked.keys if not (READINGS_DIR / f"{k}.json").is_file()]
    assert not missing, missing
    headers = ("+/- %", "Client", "Commodity", "Date Loading", "Date Nom", "Date Nominated",
               "ETA", "ETA Time", "ETC", "ETC Time", "ETD", "ETD Time", "Loading Status",
               "Other Port/s", "Time Loading", "Time Nom", "Time Nominated", "VNA #",
               "Vessel Name", "Volume")
    ports = ["GERALDTON", "KWINANA", "ALBANY", "ESPERANCE"]
    assert question_key(ports, headers) in asked.keys
    kind, _conf, _why = RecordedImplicitKindProposer(live=None).propose_kind(ports, headers)
    assert kind == "SEAPORT"


@needs_cbh
@needs_unlocode
def test_cbh_f5_real_scheme_supplied_is_untouched(cbh_document, cbh_grounded, tmp_path):
    """F5 on the real document: with the demo port scheme supplied, the reference changes
    nothing that grounds. The port captions ground through `scheme_member` in pass 1, so no
    port group is flagged; 0 `etkl:referenceMatch`; the tally is the one measured on `main`
    @ be299da7 (183 / 749) and equals this module's no-reference grounding."""
    from iladub.feed import _record_uri, table_records

    res, g, asked = _ground_implicit(cbh_document.graph, tmp_path, stripped=False, reference=True)
    _c, _t, _s, res_none, _g = cbh_grounded
    print(f"\nF5 real: scheme+reference {res}; scheme only {res_none}; asked {len(asked.keys)}")
    # closed under replay: every kind question this grounding asks has a recorded reading, so the
    # result is the recorded proposer's, never a silent CANNOT_TELL from a missing key
    from iladub.implicitkey_reader import READINGS_DIR
    assert asked.keys
    missing = [k for k in asked.keys if not (READINGS_DIR / f"{k}.json").is_file()]
    assert not missing, missing
    assert not list(g.triples((None, ETKLNS.referenceMatch, None)))
    assert (res.grounded, res.proposed) == (res_none.grounded, res_none.proposed) == (183, 749)
    for r in table_records(cbh_document.graph):
        if " > " in r.row_id:
            assert [str(p) for p in g.objects(_record_uri(r.row_id), CBHNS.port)] \
                == [r.row_id.split(" > ")[0]], r.row_id
