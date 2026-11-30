**Serves:** maintenance — the owner's capability ruling of 2026-11-30 (implicit entities). First of
the ruled sequence C → A → B (the JEPA route).

# The implicit-entity resolver: what is GERALDTON? (design, 2026-11-30)

**Doc impact:** none — design draft; nothing reaches the site until a release.

**Status:** DRAFT. Written at 215K working tokens, 4.3× the 50K originating floor, with the override
logged at the owner's explicit request. Every claim about existing code below carries its
measurement. Re-measure before planning (CLAUDE.md § Plan authoring, rule 2).

Author: François Rosselet. Licence: CC-BY-4.0.

## 1. Intent and the why

The owner, 2026-11-30, on CBH's stem, where `GERALDTON`, `KWINANA`, `ALBANY` and `ESPERANCE` sit as
bands above column groups and no column is named "Port":

> GERALDTON is … implicitly the key value pair port:GERALDTON. The author decided to make it a
> title, implicitly thinking everybody will pick up that GERALDTON is a port name … for a machine
> GERALDTON is a title, for a human not familiar with the domain … people will make a search to
> confirm that this is really the port name, by double verifying other port names … When entities
> are ambiguous or implicit, this must be flagged and a search with a good reasoning be made to
> resolve what GERALDTON is.

The human procedure has three steps: notice the label is a key whose name is missing; guess the kind
of thing it is; confirm the guess two ways, once against the label's siblings and once against
the outside world. iladub's epistemics already have the shape (§ 3 of CLAUDE.md: assert what you
can ground, propose the rest, promote only by decision). What is missing is the **discovery** of a
kind the supplied knowledge does not name.

## 2. What exists today (measured 2026-11-30, `main` @ be299da7)

- **`src/iladub/splitkey.py` already answers "what dimension do these bare markers name?"**
  (found by the builder check; § 10 item 1). Its cascade:
  - arm 1: an explicit `Key: Value`;
  - arm 2: a unique admitting contract field;
  - arm 3: NEURAL `ProposeSplitKeyName` (`baml_src/split_key_name.baml`), with open names and no
    outside check. With no admitting field, the markers are quarantined with a gist anchor.

  It is called only from tests and `scripts/neural_seam_population.py`, never from the compile
  pipeline. **This design EXTENDS splitkey; it is not a second resolver:**
  - arm 3's proposer gets a closed list of kinds K;
  - O1 and O2 are added after it;
  - it is wired into the pipeline.

- **The label is already carried.** Compiling `corpus/ag-trade/cbh-stem-2026-08-03.pdf` yields
  exactly one triple with the literal `GERALDTON`: subject `…#htable1-bandcap0`, typed
  `tab:RegionCaption` and `tab:SectionCaption`, predicate `tab:captionText`.
- **The feed already offers it for grounding.** `feed._inject_section_captions`
  (`src/iladub/feed.py:576`) appends every caption of a captioned table to every record it owns, as
  a candidate `SurfaceConcept` (loop Q § 4.2). Key-vs-notice is decided downstream (§ 4.3), and
  non-members are quarantined.
- **Grounding resolves it only when the contract names the scheme.** `ground.marker_field`
  (`src/iladub/ground.py`) admits a caption by unique SKOS `prefLabel` membership in a scheme the
  contract supplies.
- **The demo contract supplies the answer by hand.** `examples/shipping/cbh-terms.ttl:8-13` declares
  `cbh:scheme-port` ("WA public ports") with GERALDTON, KWINANA, ALBANY, ESPERANCE and BUNBURY;
  `examples/shipping/cbh-contract.ttl:19` binds `cbh:f-port` to it. With that knowledge module,
  `port: GERALDTON` grounds today. **Without it, nothing asks what GERALDTON is**: the caption is
  quarantined with no suggested kind.
- **The parsers lose it more often than not.** In the 06 spike
  (`internal/briefs/2026-11-29-jepa-deep-read/06-spike-rerun/REPORT.md` § 7), over 8 parser arms
  × 4 port bands, only docling carries the band into the header path (4 of 32). This is why the
  resolver reads iladub's own compiled `tab:SectionCaption`, not a parser output.

## 3. Goals, non-goals, anti-goals

**Goals**
- **G1. Flag.** A section caption (later: any role-less label the feed injects) that the supplied
  knowledge does not ground stays a quarantined `iladub:CandidateConcept`. It now carries a stated
  reason that it is an **implicit key**: a label standing for a value whose key is unnamed.
- **G2. Propose the kind.** One NEURAL question per caption group: *"what kind of thing are these
  labels?"* The answer is a **type from a closed list**, never a value and never a label from the
  page (2026-09-17 ruling).
- **G3. Dispose twice.** The kind is admitted only if two independent checks agree:
  - **O1, siblings:** every caption in the same structural position of the same table resolves to
    the same kind. Closed within the holon, AXIOM.
  - **O2, the outside world:** each label is found in a pinned external reference for that kind.
- **G4. Promote by decision.** On O1 ∧ O2, an `iladub:PromotionDecision` produces the grounded pair
  (the implied key, the label's concept). `prov:used` records the reference rows and the sibling
  set. On any failure the caption stays a proposition: never dropped, never faked.

**Non-goals**
- No table-structure repair. That is approach A, next.
- No new parser dependency. The resolver reads iladub's own graph.
- No live open-web search at compile time. Search is a **proposer**: its answer is recorded, as
  NEURAL answers already are in `readings/`, and it is never the oracle. Reproducibility of the
  corpus baseline requires this.
- No general entity linking of every word on the page. The scope is role-less labels the feed
  already injects.

**Anti-goals**: this fails even if it works, if:
- a hand-coded list of ports appears anywhere in `src/` (that is the demo scheme moved into code);
- a kind is ever inferred from absence (§ 7, open world);
- the LLM returns the label, a corrected label, or a value;
- a single check is allowed to admit.

## 4. Approaches (recorded as decided 2026-11-30)

The owner chose the order **C → A → B** from three approaches (the conversation of 2026-11-30;
handoff `docs/superpowers/2026-11-29-jepa-synthesis-handoff.md` on PR #390):

- **C**, this spec: the implicit-entity resolver. It is the smallest, and it builds the first
  role-binding oracle. The census found none on any document (0 of 8,772 facts).
- **A**: a panel of independent readers (parsers, iladub, later a JEPA). Disagreement flags a cell;
  the header-path check, O1 and O2 dispose. The 06 spike measured 0 common-mode wrong placements
  among parsers.
- **B**: a JEPA trained across renderings of one table, with value anchors. It joins A's panel as
  a reader and never as an oracle; the paper offers no per-sample check.

C goes first because B cannot be admitted without oracles ("no oracle, no worker"), and O1/O2 are
the first ones.

## 5. The design

### 5.1 Inputs and the unit of decision
- The unit is a **caption group**: the `tab:SectionCaption`s of one logical table that sit in the
  same structural position (the same caption level, on the tables of one continuation chain or
  one stacked set).
- On CBH the group is {GERALDTON, KWINANA, ALBANY, ESPERANCE}.
- **MEASURE before planning:** how the graph states "same structural position". Captions on
  sibling tables? A shared parent? Caption order? Do not assume `_table_captions`' grouping is the
  right one.

### 5.2 Flag (AXIOM)
- A SPARQL `SELECT` lists every caption group whose members all lack a grounding through the
  supplied knowledge. It is evidence-positive: it requires the quarantine verdict to be *present*;
  it never reasons from the absence of a grounding triple.
- **MEASURE:** which triple currently records the quarantine of a caption. If none does, that triple
  is the first thing to add (vocabulary in `etkl:`/`iladub:`, ours).

### 5.3 Propose (NEURAL, BAML)
- One function, e.g. `ProposeImplicitKey`.
- **Input:** the group's labels as an indexed listing, the table's column headers, and a crop of the
  band region.
- **Output (closed):** `{ kind: <one of K>, key_label: <one of K's names>, confidence, cannot_tell }`.
- **K** is a small closed list of kinds, each bound to the reference that can check it in O2.
  Proposed for this loop: `seaport`, `country`, `currency`, `organisation`, `cannot_tell`.
  *Owner decision, § 8 Q2.*
- **Answers are recorded** like every NEURAL answer: under `readings/implicit_key/`, keyed by
  sha256 of the listing. A replay never calls a model.
- **The "search with good reasoning".** The proposer may be given a web-search tool to reach its
  kind. Its output is still only a kind from K. *Owner decision, § 8 Q1.*

### 5.4 Dispose
- **O1, siblings (AXIOM), independent of O2** (revised after the builder check, § 10 item 4). A
  SPARQL check, closed within the group, that reads only the graph and never the reference. The
  sections the captions head must be **schema-isomorphic**: the same leaf header paths beneath each
  caption, in the same order. That structure is what makes them the same kind of thing: an author
  repeats one sub-table per member of one dimension. A notice strip or a company name heads no such
  sub-table, so it is not a member of the group (it is filtered before O1, § 10 item 3), and a group
  whose sub-tables differ is refused. **MEASURE** that CBH's port sections satisfy this, and on which
  header-path predicate.
- **O2, outside reference (PROCEDURAL, exact lookup).** Each kind in K binds one pinned reference
  dataset, e.g. `seaport` → UN/LOCODE, restricted to entries with the port function.
  - **Matching:** exact on normalised name, plus an optional country filter when the document
    states one. No fuzzy matching and no tolerance.
  - **Storage:** the reference is external data we consume. It is a **read-only snapshot**,
    segregated and pinned by sha256, under a clearly marked `vendor/` path, with its licence
    recorded (CLAUDE.md § Source ownership, rule 3, applied by analogy). It is never authored
    in `vocab/`.
- **O2 writes evidence before the promotion.** The lookup emits one RDF fact per member, linking
  the caption to the IRI of the snapshot row it matched (vocabulary ours, e.g.
  `etkl:referenceMatch`). `prov:used` then points at those row IRIs (§ 10 item 5).
- **Admission = O1 ∧ O2.** An `iladub:PromotionDecision`:
  - `prov:used` the reference rows and the group;
  - `dec:chosen` the kind;
  - `dec:rejectedBecause` on the kinds not chosen;
  - `dec:produced` a grounded node per caption: the implied key (e.g. `port`) and the label's
    reference IRI.

### 5.5 Where the result goes
- Each record's caption `SurfaceConcept` gains the resolved key as its role.
- `table_records` then emits `port = GERALDTON` per record instead of a role-less rider.
- **MEASURE:** whether this changes any record id (`table_records` identity passes). If it does,
  the change is a contradiction-class Doc impact.

## 6. The falsifying oracle (before any build)

- **F1, positive.** On cbh-stem *without* the demo contract's port scheme, the group
  {GERALDTON, KWINANA, ALBANY, ESPERANCE} is promoted as `seaport`, each label linked to its
  reference entry. The demo scheme `cbh:scheme-port` is the held-out answer key: it is never an
  input.
- **F2, sibling refusal.** Plant a fifth caption that is a well-known non-port proper name (a
  company). O1 must refuse the group, and all five stay propositions.
- **F3, reference refusal.** Plant a group of invented place-like names. O2 must refuse, whatever
  the proposer says.
- **F4, proposer can't override.** Record a proposer answer of the wrong kind (`currency`) for the
  real group. O2 must refuse, with no promotion.
- **F5, no regression.** With the demo scheme supplied, grounding is unchanged and the resolver
  does not fire. Its input is "not grounded by the supplied knowledge".
- Each test carries a falsification block (rule 4): delete the check and show the test failing.

## 7. § 8 classification

| step | class | why |
|---|---|---|
| flag the ungrounded caption group | AXIOM (SPARQL SELECT) | derivation over present evidence |
| propose the kind | NEURAL (BAML, recorded) | "what kind of thing is this" is a reading judgement |
| O1 siblings | AXIOM (SPARQL, closed within the holon) | a closed-world guard local to one group |
| O2 reference lookup | PROCEDURAL | exact membership in pinned external data; irreducible, the reference is not yet RDF evidence |
| promotion | AXIOM + the dec vocabulary | the existing membrane, iladub-shapes.ttl:40 |

No tuned constant appears anywhere. The confidence the proposer returns is recorded, never gated.

## 8. Open — the owner's

- **Q1, search.** May the proposer use live web search, recorded and replayed? Or should it answer
  from the labels and page alone? Either way, O2's pinned reference is the oracle. Search changes
  only how good the proposal is, never what is admitted.
- **Q2, kinds and references.** Is `seaport → UN/LOCODE` the right first pair? Which other kinds
  belong in K for this loop? Each needs a pinned reference whose licence permits a vendored
  snapshot. UNECE's UN/LOCODE terms are **unverified here**.
- **Q3, scope.** Section captions only (CBH), or also stub/row-group keys the feed already treats as
  role-less? Proposed: captions only.

## 9. Unverified or assumed

- The CBH labels' presence in UN/LOCODE, and their exact spellings there. Not looked up.
- How "same structural position" is stated in the graph (§ 5.1 MEASURE).
- Whether a quarantine triple exists for an ungrounded caption (§ 5.2 MEASURE).
- That no record id changes (§ 5.5 MEASURE).
- Any `src/` change regenerates the corpus baseline (CLAUDE.md § Corpus baseline), about 24 minutes.

## 10. Builder check (2026-11-30): resolutions

A fresh reviewer read this design cold. Items, and where each was settled:

1. **splitkey already exists → EXTEND it** (§ 2). Claude's call, forced by rule 6 (one derivation
   per fact).
2. **What the grounded node grounds to, and where the key comes from. → THE OWNER'S, Q4 below.**
3. **Notice strips sit among the captions** (`tests/test_cbh_e2e.py:214-233`). The marker set is the
   caller's job in splitkey. Claude's call: members are the captions that head a sub-table (O1's
   structure), so notices are filtered before any check. **MEASURE** it on CBH.
4. **O1 was O2 in disguise. → Rewritten** (§ 5.4): O1 is schema isomorphism in the graph, O2 is the
   reference. They are independent, so the falsification blocks can tell them apart.
5. **How O2 reaches the graph. → O2 writes facts first** (§ 5.4). Claude's call.
6. **Does a refusal mint a holon? → No**, consistent with `ground.py:422,473-477`. The refused
   group stays quarantined and carries a stated reason. **MEASURE** whether a reason property
   exists. If not, add one in `iladub:` (ours). Claude's call.
7. **Proposer type. → Reuse `ScoredKeyCandidate`, adding a closed `kind` field.** Answers are
   recorded under `readings/split_key/`, a new directory; recording splitkey's existing proposer is
   part of this loop. Claude's call.
8. **If the reference cannot be vendored.** Q2 is settled before any plan. No fallback is designed:
   without O2 the group stays a proposition, which is the honest default.
- **F5 restated:** with the scheme supplied, splitkey arm 2 asserts the key and arm 3, O1 and O2 are
  never reached.

**Q4, the owner's.** Does the contract still name the field (`cbh:f-port`, with no scheme supplied,
so the key comes from the contract and only the values are discovered)? Or is the **key itself**
discovered, with no contract field at all, so iladub mints `port` from the kind and the reference?
The first fits today's membrane (`GroundedNodeShape` grounds to a provided concept). The second is
the full capability, but it needs a rule for what a discovered key may ground to.

## 11. Owner rulings (2026-11-30, AskUserQuestion; recorded here)

- **Q4 → only the values.** The contract keeps `cbh:f-port`. F1 removes only its
  `etkl:admissibleScheme` / scheme module. iladub discovers that GERALDTON, KWINANA, ALBANY and
  ESPERANCE fill it, and each grounds to its UN/LOCODE row IRI as a provided concept (the vendored
  snapshot is the provided ontology). `GroundedNodeShape` is unchanged. Key discovery is out of
  scope for this loop.
- **Q2 → seaports / UN/LOCODE only.** K = {`seaport`, `cannot_tell`}. With one kind, the proposer's
  choice is a binary gate, so F4 plants `cannot_tell` rather than a second kind. Verify UNECE's
  licence for a vendored snapshot **before** the plan; if it forbids one, stop and return to the
  owner.
- **Q1 → web search allowed, recorded.** The proposer may use web search. Its answer and the search
  trace are cached under `readings/split_key/` and replayed; a compile never searches. Only O1 ∧ O2
  admit.
- **Q3 → section captions only** (Claude's call, unchallenged).

**Next action, PROPOSED.** Run the four MEASURE items (§ 5.1, § 5.2, § 5.4 O1 on CBH, § 10 item 6)
and the UN/LOCODE licence check, then write the plan in a fresh session. If CBH's port sections are
not schema-isomorphic, O1 as written fails F1, and this design returns to the owner before any
plan.

## 12. The § 11 MEASURE items, run (2026-11-30, `main` @ be299da7)

Measured on one compile of `corpus/ag-trade/cbh-stem-2026-08-03.pdf` (16,159 triples, matching the
R74 figure), using throwaway scripts in the session scratchpad. They are not committed.

**§ 5.1: how "same structural position" is stated.** Three facts in the graph, and no grouping by
`_table_captions` is needed:
- the four port tables `r2#htable{1,3,5,7}` form one `tab:continuesTable` chain
  (3→1, 5→3, 7→5) and are the four members of one `tab:StackedGrids` (`r2#htable1-stack`, via
  `tab:inStack`);
- each caption hangs off its table through `tab:hasCaption` and carries `tab:captionRow`;
- the port names are exactly the captions at `tab:captionRow 0` (GERALDTON, KWINANA, ALBANY,
  ESPERANCE).

The **position** is therefore (`tab:inStack` or chain, `tab:captionRow` n). This is the value
`feed.table_records` already uses as the identity prefix.

**§ 5.2: the quarantine triple EXISTS.** Grounding was run with the demo contract but with
`cbh:scheme-port` and its members removed from the terms:
- 0 `cbh:port`, 134 grounded, 798 proposed;
- 11 `iladub:CandidateConcept`s carry the text GERALDTON, one per record of that section;
- each one has `iladub:status iladub:proposed`, `iladub:suggestedBy
  <urn:iladub:suggester/no-admissible-field-rule>` (`src/iladub/ground.py:33`),
  `iladub:suggestedAnchor gist:Category` and `iladub:fromRegion <urn:iladub:region:htable1-bandcap0>`.

So the flag can be evidence-positive on `iladub:status iladub:proposed` plus that suggester.
**JOIN-KEY TRAP:** `fromRegion` is `urn:iladub:region:<local name>`, not the caption's IRI
(`…/p0/r2#htable1-bandcap0`). The flag query joins on the local name, or a minted link is added.
Measure which approach is right before writing the query.

**§ 5.4 O1 on CBH: SATISFIED, and not vacuously.**
- All four tables have 20 leaf columns, each with exactly one header level
  (`tab:hasHeaderNode` → `tab:coversColumn`, `tab:headerLevel 0`, `tab:hasLabel` → `tab:cellText`).
- The four header paths are identical, column for column (VNA # … Time Loading).
- The headers are four separate reads of the page, not copies. For example, `-hl0` "Time Nom" sits at
  y0 = 105.44, 241.55, 434.29 and 602.56.
- **Seam:** the graph carries no `tab:colIndex` (0 occurrences). "Same order" is only recoverable
  from the `-cN` IRI suffix, which is a stored label. O1 must compare paths as a set, or use an
  emitted ordinal. Decide this in the plan.

**FINDING, which reopens § 10 item 3 and F2.**
- The notice strips sit at `tab:captionRow 1..4`, and **row 1 exists on all four tables**
  (BERTH MAY BE UNAVAILABLE…, PORT MAINTENANCE … SEPT, BERTH UNAVAILABLE … SEABED,
  PORT MAINTENANCE … AUG). That row-1 group heads the *same* four isomorphic sub-tables, so **O1 as
  written ADMITS it.** The claim in § 10 item 3, that "notices are filtered by O1's structure", is
  false on CBH.
- What refuses that group is O2 (and probably the proposer's `cannot_tell`). That still respects
  "no single check admits", but it means O1 and O2 are not independent refusers on the one specimen
  we have.
- For the same reason, **F2 as written cannot be satisfied.** A company name planted as a fifth
  caption over an isomorphic sub-table passes O1. O1 can refuse a plant only if the plant's
  sub-table differs. This is the rule-5 class of contradiction (a test whose setup the design
  cannot produce). Either F2 changes ("O2 refuses"), or O1 gains a discriminator that is not
  geometric. Both are the owner's call.

**§ 10 item 6: no reason property exists.** `vocab/ontology/iladub.ttl` declares `status`,
`surfaceText`, `suggestedAnchor`, `suggestedBy`, `confidence`, `fromRegion`, `onPage`, `reviews`,
`wasPromotedBy`, `groundsTo` and `extractor`, and nothing for a refusal reason. Adding one in
`iladub:` stands as decided.

**§ 5.5: record ids do not change.** `feed.table_records(graph)` (`src/iladub/feed.py:612`) takes
only the compiled graph. The terms and the contract never reach it. 57 records, 49
section-prefixed, with or without the port scheme. Doc impact on ids: none.

**UN/LOCODE licence: UNRESOLVED, leaning towards forbidden.**
- UNECE's own pages returned HTTP 403 to automated fetches, so nothing was read at source.
- The `datasets/un-locode` mirror calls the data's licence "unclear":
  - it quotes `unlocode.unece.org/terms` granting use "for the User's personal, non-commercial use,
    without any right to resell or redistribute them or to compile or create derivative works
    therefrom";
  - the only permissive line it found is a site footer saying "All UN/CEFACT standards are free to
    use under CC By 4.0", which may not cover the code list;
  - its own ODC-PDDL covers only the maintainers' scripts.
- Per § 11, this goes back to the owner **before any plan**. The AU rows (GERALDTON etc.) were not
  obtained either.

**Next action, PROPOSED.** The owner rules (a) on the licence, and (b) on O1's discriminator / F2.
After that, the plan.

## 13. Owner rulings on § 12 (2026-11-30, in chat; recorded here)

- **O1 stays as written** (a necessary structural check). Admission remains O1 ∧ O2.
- **F2 is restated:** a planted well-known company caption over an isomorphic sub-table is refused
  by **O2**, and stays a proposition. **F2b, new:** a planted caption whose sub-table is *not*
  schema-isomorphic is refused by **O1**. On CBH the notice row-1 group is refused by O2 (and
  `cannot_tell`), not by O1; § 10 item 3's claim stands corrected by § 12.
- **UN/LOCODE is fetched at test time, never vendored.** There is no snapshot in the repo. A script
  downloads it locally, pinned by sha256, in the same posture as the third-party corpus: it never
  reaches CI, so tests that need it are corpus-marked and skip if it is absent. This supersedes the
  "vendored snapshot under `vendor/`" wording of § 5.4 and § 11 (Q4: the row IRIs are those of the
  locally fetched snapshot). The licence question is thereby avoided, not answered. Unverified: the
  AU rows and their exact spellings, and a stable download URL to pin.

**Next action, PROPOSED.** Write the plan in a fresh session from § 5–§ 13. Its first measurement
is the UN/LOCODE download source and whether the four CBH names are present with port function '1'.
If any is absent, F1 cannot pass, and the design returns to the owner.

## 14. The UN/LOCODE gate, measured, and the owner's ruling on ambiguity (2026-11-30)

**Source.** UNECE's own endpoints `service.unece.org/trade/locode/loc24{1,2}csv.zip` and the
`unece.org` code-list page return HTTP 403 to automated fetches. `unlocode.unece.org/downloads/
unlocode-latest.zip` returns 200, but "latest" cannot be pinned. The pinnable source is the
`datasets/un-locode` mirror at commit `0fb7229b64476966c67cb4b90f000d554154591c` (2026-11-01,
"Update data from the UNECE release"):
`https://raw.githubusercontent.com/datasets/un-locode/0fb7229b64476966c67cb4b90f000d554154591c/data/code-list.csv`,
sha256 `1dc3bf5baf762ae644ec4247fefcb58f92cb1720fa84170417d71598b77843f0`, 116,477 lines.
The `Function` column's first position is `1` for a port.

**The four CBH names** (exact match on `Name`/`NameWoDiacritics`, casefolded):

| label | every match | port-function matches |
|---|---|---|
| GERALDTON | AU GET, CA YGQ | **AU GET** |
| KWINANA | AU KWI | **AU KWI** |
| ESPERANCE | AU EPR, US EPZ | **AU EPR** |
| ALBANY | AU ALH, 16 US/CA/NZ rows | **AU ALH, US ALB** |

All four are present, so F1 is reachable. But **ALBANY is ambiguous**: an exact match with no
country filter yields two port rows, and CBH states no country. `Albany Creek` (AU ACK) is not a
match, because matching is exact.

**Owner ruling (AskUserQuestion, 2026-11-30): the sibling country.** For each member, take the set
of countries of its exact port-function matches. Intersect those sets over the whole group. If
the intersection holds **exactly one** country, it filters every member's match. On CBH:
{AU} ∩ {AU} ∩ {AU} ∩ {AU, US} = {AU}, so ALBANY → AU ALH. If the intersection is empty or holds
more than one country, O2 refuses the whole group. This makes the owner's "double-verify the other
port names" exact: it is closed within the group, uses no tolerance, and adds no fuzzy step. It
supersedes § 5.4's "optional country filter when the document states one" for this loop. A member
that still has more than one row after the filter makes O2 refuse the group.

## 15. Erratum to § 12: the stripped tally (2026-11-30, Task 7)

§ 12 reports the scheme-stripped grounding as 134 grounded / 798 proposed with 0 `cbh:port`.
That figure does **not** reproduce. Measured in Task 7 with the abstaining grounding proposer of
`tests/test_cbh_e2e.py` and `validate_shapes=True`, by a scratch script run once per tree
(`PYTHONPATH=src .venv/bin/python tallies.py <scratch> "$PWD" scheme,stripped <cbh.nt>`):

```
main @ be299da7 (temporary detached worktree, since removed):
scheme   FeedResult(records=57, grounded=183, proposed=749) | cbh:port triples 49 | sectioned records w/ port 49 of 49
stripped FeedResult(records=57, grounded=138, proposed=794) | cbh:port triples 4  | sectioned records w/ port 0 of 49
spec/implicit-entity-resolver, no reference: the same 183/749 and 138/794
```

The stripped figure is **138 / 794**. The extra 4 grounded are table 10's records `p0_table10-r1..r4`,
whose `cbh:port` values are `ALB`, `ESP`, `GER` and `KWI`. They ground whenever the `cbh:f-port`
scheme is stripped, with or without the reference, so they predate this loop. The 49
section-prefixed records still carry no `cbh:port` when stripped, which is what § 12 needed. With
the reference the stripped grounding is 187 / 745 (+49, −49). Full commands and output are in the
Task 7 report (`.superpowers/sdd/2026-11-30-implicit-entity-resolver/task-7-report.md`, untracked).
