**Serves:** maintenance — the owner's capability ruling of 2026-11-30 (implicit entities); C of C → A → B.

# The implicit-entity resolver (GERALDTON = port) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Doc impact:** increment. Two new owned terms — `iladub:refusedBecause` (`vocab/ontology/iladub.ttl`) and `etkl:referenceMatch` (`vocab/ontology/etkl.ttl`) — one new shape, `etkl:ReferenceMatchShape` (`vocab/shapes/etkl-shapes.ttl`), and the exemplars section "The implicit entity (2026-11-30) — what is GERALDTON?" in `docs/wiki/concepts/neurosymbolic-exemplars.md`, a page that carries `promoted_to`. Record ids do not change (spec § 12, § 5.5). Queues for the next release; blocks nothing in this loop. (Re-graded from `none` in the final-review fix wave, following `plans/2026-08-25-the-membrane-reports-its-health.md:31`.)

**Goal:** a section-caption group that the supplied knowledge does not ground is flagged. A NEURAL proposer gives it a kind from a closed list, and it is promoted only if O1 (sibling schema-isomorphism) and O2 (exact pinned UN/LOCODE membership, with the sibling-country filter) both admit. Each label then grounds to its reference row through an `iladub:PromotionDecision`.

**Architecture:** the work extends `splitkey.resolve_split_key_name` with a fourth outcome path, used only when 0 fields admit and a reference is supplied. It does not add a second resolver (spec § 2, § 10 item 1). O1 is SPARQL over the compiled graph. O2 is an exact lookup in a locally fetched snapshot that is never committed (§ 13). `feed.ground_document` grows one keyword. When the resolver admits a group, a second pass promotes the per-record candidates that pass 1 quarantined.

**Tech Stack:** Python 3, rdflib, SPARQL, pySHACL, BAML (`baml_src/`; `baml_client/` is generated and gitignored, so regenerate it after Task 4), pytest (`-m corpus` for anything that needs `corpus/` or the reference).

**Spec:** `docs/superpowers/specs/2026-11-30-implicit-entity-resolver-design.md`. Read **§ 11–§ 14 before § 5–§ 6**, because they override them: § 12 says O1 admits the notice row-1 group; § 13 restates F2, adds F2b, and says the reference is fetched, not vendored; § 14 adds the sibling-country rule.

**Authored** at an estimated ~60–70K working tokens, above the 50K originating floor. Every seam below was measured this session at `2082f0b1`. The § 5a-style "next action" is in the PR body and is graded there.

## Global Constraints

- **§ 8 gate.** Classify each step as in spec § 7: flag = AXIOM SELECT; propose = NEURAL, recorded; O1 = AXIOM, closed within the group; O2 = PROCEDURAL exact lookup; promotion = the existing membrane. **No tuned constant anywhere.** Confidence is recorded and never gated.
- **Anti-goals (spec § 3).** No list of ports in `src/` or `tests/` other than the four CBH labels used as test input. No inference from absence. The LLM never returns a label or a value. No single check admits.
- **K = {`SEAPORT`, `CANNOT_TELL`}** (§ 11 Q2). The key label comes from the kind through a closed table in code (`SEAPORT → "port"`), never from the model.
- **Q4 (§ 11).** The contract keeps `cbh:f-port`. A test that removes the scheme removes only `etkl:admissibleScheme` and the `cbh:scheme-port` members. `GroundedNodeShape` is unchanged.
- **Reference posture (§ 13).** Fetch from `https://raw.githubusercontent.com/datasets/un-locode/0fb7229b64476966c67cb4b90f000d554154591c/data/code-list.csv`, pinned to sha256 `1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0`. Store it under a gitignored `reference/` directory, **not** under `corpus/`: `corpus_verdict_snapshot.py` rglobs `corpus/` (`.gitignore:56-58`, the `held-out/` precedent). Never commit it. Tests that need it are `@pytest.mark.corpus` and skip when it is absent.
- **O2 matching (§ 14).** Casefold, then exact equality on `Name` or `NameWoDiacritics`, with `Function[0] == "1"`. The sibling country is the intersection of the countries of each member's port matches, and it must hold exactly one country. Every member must have exactly one row after filtering, or the whole group is refused.
- **Row IRI.** `urn:iladub:unlocode:<Country><Location>`, for example `urn:iladub:unlocode:AUGET`. It is minted in our own `urn:iladub:` space because UNECE publishes no IRIs. A minted IRI that claims to be theirs would break § Source ownership.
- **Recorded NEURAL.** Recordings live under `readings/split_key/` and are keyed by sha256 of the question (the pattern at `src/iladub/etkl/caption.py:195-242`). The store is written only when `ILADUB_RECORD_READINGS=1`. A replay never calls a model, and a compile never searches. **Not built in this loop:** web search and the band crop (§ 5.3/Q1 allowed them; they are not required). Task 7 raises a residue for them.
- **Corpus baseline.** `readings/` and `src/` are inputs (`scripts/corpus_baseline.py:56`), so regenerate once, after the last input edit (Task 7).
- Rule 4 of § Plan authoring: every task report carries a `## FALSIFICATION` block.

## Review Focus

1. **The same label promoted at group level and left proposed per record.** Pass 2 must review the *existing* pass-1 candidate node, not mint a new one, or the graph carries a contradiction (Task 6 test `test_no_label_both_grounded_and_unreviewed`).
2. **The join-key trap (§ 12).** The candidate's `iladub:fromRegion` is `urn:iladub:region:<local>`, not the caption IRI. Local names like `htable1-bandcap0` may repeat across pages (Task 6 MEASURE seam and test `test_flag_join_is_page_unique`).
3. **A group with one member.** Intersection and isomorphism are both vacuous for a singleton. O1 must refuse groups with fewer than 2 members (Task 3 test `test_singleton_group_refused`).
4. **Reference absent at compile time.** `ground_document(reference=None)` must behave byte-identically to today (F5 / Task 6 `test_no_reference_is_todays_path`).
5. **Cost on big documents.** O1's SPARQL must use a size-bearing fixture (the R74 lesson: 2-cell fixtures hid a cubic query). Task 3 `test_o1_cost_is_linear_in_columns`.

---

### Task 1: Vocabulary — a refusal reason and a reference match

**Files:** Modify `vocab/ontology/iladub.ttl`, `vocab/ontology/etkl.ttl`, and the term census (`tests/test_artifact_terms.py:328 _census`, plus every other census the suite fails on). Create a worked example + negative under the existing example layout for these ontologies (MEASURE where `iladub:suggestedBy`'s example lives and follow it).

**Interfaces — Produces:** `iladub:refusedBecause` (an annotation-style datatype property on an `iladub:CandidateConcept`; range left open so `rdf:langString` is allowed, per CLAUDE.md § Serialization), and `etkl:referenceMatch` (an object property: caption → reference row IRI). Neither references `w3id.org/holon` (§ Source ownership rule 2).

- [ ] Step 1: a failing test that the two terms are declared and labelled, plus a negative example that must fail its shape (for instance, a `referenceMatch` whose object is a literal).
- [ ] Step 2: run it and see FAIL. Step 3: add the declarations. Step 4: run `pytest tests/test_artifact_terms.py tests/test_source_ownership.py` plus the new test, and see PASS. Step 5: commit.

### Task 2: The UN/LOCODE reference (PROCEDURAL)

**Files:** Create `scripts/fetch_unlocode.py`, `src/iladub/unlocode.py`, `tests/test_unlocode.py`; modify `.gitignore` (add `reference/` with a comment that cites spec § 13).

**Interfaces — Produces:**
- `fetch_unlocode.py`: downloads the pinned URL to `reference/unlocode/code-list.csv`. It **refuses on a sha256 mismatch**, deletes the partial file and exits non-zero.
- `REFERENCE_PATH: pathlib.Path`, the repository-relative `reference/unlocode/code-list.csv`.
- `class SeaportReference` with `@classmethod load(path) -> SeaportReference` (raises `FileNotFoundError` if absent), `sha256: str`, and `port_rows(label: str) -> frozenset[tuple[str, str]]` returning (country, location).
- `resolve_group(ref, labels: Sequence[str]) -> dict[str, str] | None`, mapping label → row IRI. It applies § 14 and returns `None` on any refusal.
- `row_iri(country, location) -> str`.
- The module docstring states **why it is PROCEDURAL**: exact membership in external data that is not RDF evidence (spec § 7).

- [ ] Step 1: write the failing tests over a **synthetic in-test CSV** (header copied from the real file: `Change,Country,Location,Name,NameWoDiacritics,Subdivision,Status,Function,Date,IATA,Coordinates,Remarks`). The test rows mirror § 14's table shape with invented names, so no real data is committed.
  - `test_casefold_exact`: `"FOO"` matches `Foo` but not `Foo Creek`.
  - `test_non_port_function_ignored`: a row `---4----` is not returned.
  - `test_sibling_country_disambiguates`: a 4-label group where one label has ports in {XA, XB} and the others only in XA maps all four to `urn:iladub:unlocode:XA…`.
  - `test_empty_intersection_refuses` and `test_two_country_intersection_refuses` both give `None`.
  - `test_member_with_two_rows_after_filter_refuses`.
  - `test_missing_label_refuses`.
- [ ] Step 2: run and see FAIL. Step 3: implement. Step 4: see PASS.
- [ ] Step 5: `@pytest.mark.corpus test_cbh_ports_resolve_in_pinned_snapshot` (skips if absent), which asserts exactly `{"GERALDTON": "urn:iladub:unlocode:AUGET", "KWINANA": "…AUKWI", "ALBANY": "…AUALH", "ESPERANCE": "…AUEPR"}` and `ref.sha256 == "1dc3bf5b…f0"`. Run `fetch_unlocode.py` and then `pytest -m corpus tests/test_unlocode.py`, and see PASS.
- [ ] Step 6: commit.

### Task 3: Caption groups and O1 (AXIOM)

**Files:** Create `src/iladub/etkl/captiongroup.py` and `tests/etkl/test_captiongroup.py`. Keep the SPARQL text in module constants (MEASURE how sibling `etkl/` modules hold queries and follow that).

**Interfaces — Produces:**
- `@dataclass(frozen=True) CaptionGroup(position: tuple[str, int], members: tuple[tuple[str, str, str], ...])`, where `position` = (stack-or-chain head IRI, `tab:captionRow` n) and each member = (caption IRI, caption text, table IRI) in chain order.
- `caption_groups(graph) -> list[CaptionGroup]`: a SPARQL `SELECT` over `tab:inStack` / `tab:continuesTable`, `tab:hasCaption` and `tab:captionRow` (§ 12, § 5.1).
- `siblings_isomorphic(graph, group) -> bool`: the leaf header label **sets** under each member's table are equal and have equal leaf counts. Leaf headers come from `tab:hasHeaderNode` → `tab:coversColumn`, `tab:headerLevel`, `tab:hasLabel`/`tab:cellText`. **Decision (§ 12 seam):** compare as set + count, because the graph carries no `tab:colIndex` and the `-cN` suffix is a stored label. Fewer than 2 members → `False`.

- [ ] Step 1: failing tests on a synthetic graph built in-test:
  - `test_cbh_shaped_group_found_and_isomorphic`: 4 chained tables × 20 leaf columns with identical labels.
  - **F2b** `test_non_isomorphic_plant_refused`: a 5th member whose table has 19 columns or one different label → `False`.
  - `test_singleton_group_refused`.
  - `test_groups_split_by_caption_row`: rows 0 and 1 give two groups.
  - `test_o1_cost_is_linear_in_columns`: 4 × 200 columns finishes, with no timing constant; assert the query's result row count is ≤ members × columns, which pins the absence of a cartesian product.
- [ ] Step 2: FAIL. Step 3: implement. Step 4: PASS.
- [ ] Step 5: `@pytest.mark.corpus test_cbh_row0_and_row1_groups_both_pass_o1`, which pins § 12's finding on the real compile (row 0 = the four port names; row 1 = the notices; **both** `True`).
- [ ] Step 6: commit.

### Task 4: The proposer — a closed kind, recorded (NEURAL)

**Files:** Modify `baml_src/split_key_name.baml`. Create `src/iladub/implicitkey_reader.py` (or extend splitkey's proposer seam; MEASURE the real proposer protocol that `splitkey` and `scripts/neural_seam_population.py` call, `propose_split_key_name(markers, context)`) and `tests/test_implicitkey_reader.py`.

**Interfaces — Produces:**
- BAML `enum ImplicitKind { SEAPORT CANNOT_TELL }`.
- `ScoredKeyCandidate` gains `kind ImplicitKind` (spec § 10 item 7).
- A new BAML function `ProposeImplicitKind(labels: string[], headers: string[]) -> ScoredKeyCandidate`. The prompt asks only *"what kind of thing are these labels?"* and instructs `CANNOT_TELL` when unsure.
- Python: `class RecordedImplicitKindProposer` with `propose_kind(labels: Sequence[str], headers: Sequence[str]) -> tuple[str, float, str]` returning (kind, confidence, rationale), where kind ∈ {"SEAPORT", "CANNOT_TELL"}. The key is `sha256("split_key\n" + "\n".join(labels) + "\n--\n" + "\n".join(headers))`, and the store is `readings/split_key/<key>.json`. On a miss with no live reader → `CANNOT_TELL` (the honest default). Also `FakeImplicitKindProposer(kind)` for tests.
- `KEY_LABEL_OF_KIND = {"SEAPORT": "port"}`, a closed table.

- [ ] Step 1: failing tests:
  - `test_replay_never_calls_live`, using a live stub that raises;
  - `test_miss_without_live_is_cannot_tell`;
  - `test_record_only_with_env`;
  - `test_answer_outside_k_is_rejected`: a recorded JSON with `kind: "currency"` raises on load.
- [ ] Step 2: FAIL. Step 3: implement. Then `baml-cli generate` (MEASURE the repo's generate command in `pyproject.toml`/README). The existing `ProposeSplitKeyName` callers must still type-check: run its tests.
- [ ] Step 4: PASS. Step 5: commit the BAML source and the Python only, **not `baml_client/`**.

### Task 5: The cascade extension in splitkey (O1 ∧ O2 → PromotionDecision)

**Files:** Modify `src/iladub/splitkey.py`. Create `tests/test_splitkey_implicit.py`.

**Interfaces:**
- Consumes: Tasks 2–4.
- Produces: `resolve_split_key_name(markers, contract, terms, proposer, graph, context="", *, implicit: ImplicitInputs | None = None)`, with
  `@dataclass(frozen=True) ImplicitInputs(group: CaptionGroup, evidence: Graph, reference: SeaportReference, kind_proposer, headers: tuple[str, ...])`.
- The new path runs **only** when arm 1 abstains, `len(admitting) == 0`, and `implicit is not None`. Otherwise behaviour is exactly today's (F5).
- Order:
  1. Ask the proposer for the kind. `CANNOT_TELL` → quarantine.
  2. `field = exact_field(SurfaceConcept(KEY_LABEL_OF_KIND[kind], "", "na"), contract)`. `None` → quarantine.
  3. O1 = `siblings_isomorphic`; O2 = `resolve_group`.
  4. Write O2's evidence **first**: one `(caption IRI, etkl:referenceMatch, row IRI)` triple per member, only on O2 success.
  5. On O1 ∧ O2: one `iladub:PromotionDecision` via the existing `_emit_assertion`/`_deliberate`, which states the field. `prov:used` points at each row IRI and each caption IRI. Then `dec:produced` gives one `GroundedNode` per caption, `groundsTo` its row IRI.
- Every refusal emits the quarantined candidate with `iladub:refusedBecause` naming the refuser (`"O1: …"`, `"O2: …"`, `"proposer: CANNOT_TELL"`, `"no contract field named port"`) and **mints no decision holon** (spec § 10 item 6).
- `KeyNameResolution` gains `values: tuple[tuple[str, str], ...] = ()` (label, row IRI) and new `arm` values `"reference-disposed"` / `"reference-refused"`.
- **MEASURE before writing:** whether `_emit_assertion`'s one-GN shape can be called once per caption under one PD, or whether the per-caption GNs need a sibling emitter. If a new emitter is needed, it reuses `_deliberate` and states in a comment why `_emit_assertion` could not.

- [ ] Step 1: failing tests (synthetic group + synthetic reference + Fake proposer; the contract is `cbh-contract.ttl` with the scheme stripped in-test):
  - **F1** `test_cbh_shaped_group_promoted`: 4 GNs, 4 `referenceMatch` triples, one PD, and the graph conforms under `vocab/shapes` (`pyshacl`, `inference="rdfs"`, `advanced=True`).
  - **F2** `test_company_plant_refused_by_o2`: the plant passes O1, and `refusedBecause` starts with `"O2"`.
  - **F2b** `test_non_isomorphic_plant_refused_by_o1`.
  - **F3** `test_invented_names_refused_by_o2_even_if_seaport`.
  - **F4** `test_cannot_tell_never_promotes`: the real-shaped group, 0 PDs.
  - **F5** `test_scheme_supplied_never_reaches_implicit_arm`: arm 2 asserts, and 0 `referenceMatch`.
  - `test_refusal_mints_no_decision_holon`.
- [ ] Step 2: FAIL. Step 3: implement. Step 4: PASS, plus `pytest tests/ -k splitkey`.
- [ ] Step 5: FALSIFICATION. Delete the O1 call, and F2b must fail. Delete the O2 call, and F2/F3 must fail. Restore with `cp`.
- [ ] Step 6: commit.

### Task 6: Wire into `ground_document` (flag → resolve → promote per record)

**Files:** Modify `src/iladub/feed.py` (`ground_document`, `:1121`). Create `tests/test_feed_implicit.py`.

**Interfaces:**
- Consumes: Task 5.
- Produces: `ground_document(…, *, traversal=None, reference: SeaportReference | None = None, kind_proposer=None)`. With `reference is None` the function is unchanged; that is the Review Focus #4 test.
- Pass 1 is today's loop, unchanged.
- The **flag** (AXIOM `SELECT` over `out` ∪ the compiled graph) lists caption groups (Task 3) where *every* member has a pass-1 candidate with `iladub:status iladub:proposed` and `iladub:suggestedBy <urn:iladub:suggester/no-admissible-field-rule>` (`src/iladub/ground.py:33`). It is evidence-positive and never uses `NOT EXISTS` on grounding.
- Then `resolve_split_key_name(..., implicit=…)` runs per flagged group.
- **Pass 2**: for each admitted label, every pass-1 candidate whose surface text is that label gets `_emit_grounded(out, concept, offer_uri, target_class, field, URIRef(row_iri), cand=<the existing pass-1 node>, …)` with `dec:consideredEvidence` the group PD. Tallies move proposed → grounded.
- **MEASURE before writing the join:**
  1. Whether `htable…-bandcapN` local names are unique per *document* on CBH and on the other 10 baseline documents. If they are not, the join adds the page to the key or a minted link to the caption IRI. Record what was measured in the task report.
  2. That `_emit_grounded` (`ground.py:371`) only `g.add`s and does not set a status on `cand`.
  3. How pass 1's quarantine path returns the cand node (MEASURE `ground_concept`'s return and whether `_emit_candidate`'s node can be recovered; if not, recover it from `out` by the flag's own SELECT).

- [ ] Step 1: failing tests:
  - `test_no_reference_is_todays_path`: the same graph isomorphism and tally as a call without the keyword, on a synthetic doc.
  - `test_no_label_both_grounded_and_unreviewed`: every candidate whose text is an admitted label is `iladub:reviews`-ed by exactly one PD.
  - `test_flag_join_is_page_unique`: two pages each with an `htable1-bandcap0`, only one ungrounded → only its group is flagged.
  - `test_membrane_conforms_after_pass2` (`validate_shapes=True`).
- [ ] Step 2: FAIL. Step 3: implement. Step 4: PASS, plus `pytest tests/test_concept_feed.py tests/test_cbh_e2e.py`.
- [ ] Step 5: FALSIFICATION. Make pass 2 mint a fresh cand instead of reviewing the existing one; `test_no_label_both_grounded_and_unreviewed` must fail. Restore.
- [ ] Step 6: commit.

### Task 7: Real input end-to-end, baseline, register

**Files:** Modify `tests/test_cbh_e2e.py` (corpus-marked additions), `readings/split_key/*.json` (recorded), `tests/corpus-baseline/**` (regenerated), `docs/superpowers/residues-open.md` + `residues.md`, and `docs/wiki/concepts/neurosymbolic-exemplars.md`.

- [ ] Step 1: record the CBH readings with `ILADUB_RECORD_READINGS=1` (live BAML) for the row-0 group and the row-1 notice group. Commit the JSON. **Checkpoint (PROPOSED):** row 0 → `SEAPORT`; row 1 → `CANNOT_TELL`. If row 1 comes back `SEAPORT`, O2 must still refuse it (F2's shape on real input). That is acceptable, but record it.
- [ ] Step 2: corpus tests on `corpus/ag-trade/cbh-stem-2026-08-03.pdf`:
  - **F1 real**: with `cbh:scheme-port` stripped and the reference supplied, the four labels ground to `AUGET/AUKWI/AUALH/AUEPR`; `cbh:port`-grounded count = the 49 section-prefixed records' worth (MEASURE the exact figure and pin it); the membrane conforms.
  - **Row-1 notices** stay proposed with `refusedBecause` from O2 or the proposer.
  - **F5 real**: with the demo scheme supplied, 0 `etkl:referenceMatch`, and the tallies are as before this loop (134/798 is the stripped figure; MEASURE the with-scheme figure on `main` and pin it).
- [ ] Step 3: run `PYTHONPATH=src .venv/bin/python scripts/corpus_baseline.py regenerate` once, unattended (~24 min), with no input edits during the run. **Prediction (PROPOSED):** no per-document snapshot changes and only `inputs.json` moves, because the baseline compiles and does not ground (`scripts/corpus_baseline.py` carries no grounding call: `grep -n ground` gives 1 hit, the `tests/ground-truth` input path). Any other diff is the blast radius. Explain it in the PR, and re-grade Doc impact if record ids moved.
- [ ] Step 4: raise residues (with tally snapshots):
  - (a) proposer web search + band crop not built (§ 5.3 / Q1);
  - (b) the pinned source is a mirror, and UNECE `latest` is unpinnable;
  - (c) the licence is avoided, not answered (§ 13);
  - (d) K holds only one real kind;
  - (e) the `urn:iladub:unlocode:` IRI scheme is ours and provisional.
- [ ] Step 5: add one exemplar row each for O1 (AXIOM), O2 (PROCEDURAL) and the recorded kind proposer (NEURAL) to the wiki exemplars page.
- [ ] Step 6: commit. Push. Take PR #391 out of draft (one PR = spec + plan + execution). Enable auto-merge once `test` is green.
