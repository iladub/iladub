"""ground — the ground-or-propose pipeline (knowledge-first grounding).

Every concept is a proposition (iladub:CandidateConcept) first; it crosses into the grounded
graph ONLY via an iladub:PromotionDecision, and only when the contract oracle (SKOS
admissibleScheme membership + the contract SHACL shape) admits it. Confidence never promotes.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field as _dc_field
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from rdflib import RDF, RDFS, BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import SKOS

ETKL = Namespace("https://w3id.org/iladub/etkl#")
SKOSNS = SKOS
ILADUB = Namespace("https://w3id.org/iladub#")
DEC = Namespace("https://w3id.org/iladub/dec#")
SH = Namespace("http://www.w3.org/ns/shacl#")

_EXACT_RULE = "urn:iladub:suggester/exact-match-rule"
# One rule, two grains: `splitkey` applies it per NAME (a marker SET whole-set-admitted by one
# field), `marker_field` below per VALUE (one marker admitted by one field's scheme). Both mint
# this suggester, so a reader of the graph sees the same accountable rule at either grain.
_UNIQUE_ADMITTING_FIELD_RULE = "urn:iladub:suggester/unique-admitting-field-rule"
_GIST_CATEGORY = "https://w3id.org/semanticarts/ns/ontology/gist/Category"
# [[R249]]: the quarantine a proposer could not have changed. No contract field's oracle admits the
# concept's value, so every answer a proposer could give is refused by `_grounds_to` — the ask is
# skipped and this rule, not a proposer, is the candidate's accountable suggester.
_NO_ADMISSIBLE_FIELD_RULE = "urn:iladub:suggester/no-admissible-field-rule"

# A contract field's structural role in a matrix (spec 2026-10-12-a-matrix-cell-is-an-observation
# § 3.1): the three `etkl:FieldRole` individuals, as the strings `ContractField.role` carries.
ROLE_ROW_KEY = str(ETKL.RowKey)
ROLE_COLUMN_KEY = str(ETKL.ColumnKey)
ROLE_CELL_VALUE = str(ETKL.CellValue)
# Spec § 9.2: the role of a row label shared by several rows of one table, which is therefore
# not a key. NO CONTRACT CAN DECLARE IT: it is not an `etkl:FieldRole` individual, so
# `etkl:FieldRoleShape`'s closed list refuses a contract that names it and `load_contract` never
# returns it. Only a `SurfaceConcept` carries it.
SHARED_ROW_KEY = "urn:iladub:role/shared-row-key"
# Spec § 3.5 (plan D6): ONE rule for the three declared roles. The contract field that declares
# the role a concept was read in is that concept's field; which role it was is in the rationale.
_DECLARED_ROLE_RULE = "urn:iladub:suggester/declared-role-rule"
# Spec § 9.2: the quarantine of a row label several rows of one table share. The rule, not a
# proposer, is the candidate's accountable suggester — as `_NO_ADMISSIBLE_FIELD_RULE` is above.
_SHARED_ROW_LABEL_RULE = "urn:iladub:suggester/shared-row-label-rule"

_ETKL_SHAPES = Path(__file__).resolve().parents[2] / "vocab" / "shapes" / "etkl-shapes.ttl"
# The two shapes `load_contract` runs, out of the whole file. A contract file is a declaration,
# not a pipeline: the shipped `examples/shipping/*-contract.ttl` declare no `etkl:hasTargetShape`,
# which `etkl:SemanticDataContractShape` requires, so running the whole file would refuse them.
_ROLE_SHAPES = (str(ETKL.ContractRoleShape), str(ETKL.FieldRoleShape))

_ETKL_ONT = Path(__file__).resolve().parents[2] / "vocab" / "ontology" / "etkl.ttl"
_ROLE_ORACLE_SHAPE = ETKL.RoleFieldOracleShape


@dataclass(frozen=True)
class SurfaceConcept:
    text: str
    value: str
    region: str
    # Loop Q §4.2: True for a candidate injected from a section's peeled captions (feed.py's
    # `_inject_section_captions`) — undiscriminated key-or-notice evidence, never set by any
    # other caller. Defaulted so every existing 3-arg call site (positional or keyword) is
    # untouched. Grounding disposal branches on it in exactly one place (R207, 2026-09-10):
    # `ground_concept` asks `marker_field` for the unique scheme that carries the marker's
    # value when `exact_field` cannot name it — a marker's text IS its value, so a field name
    # never matches it, and without that branch every key marker was quarantined.
    is_section_marker: bool = False
    # [[R211]] Layer B: True for a SPLIT KEY — the label of a spanning childless header, minted
    # by `feed.table_records` when one row becomes one record per such header. Its text IS its
    # value, exactly as a section marker's is, which is why `marker_field` is its oracle too.
    #
    # A SIBLING FLAG, NOT A WIDENING of `is_section_marker` (plan DECISION E). The two are
    # different POPULATIONS: a section marker comes from a peeled section caption, and
    # `tests/test_corpus_stem.py` pins that NO record of the stem may carry one — a pin that
    # exists because the stem's own print-timestamp furniture was once read as a section key.
    # Teaching `is_section_marker` to also mean "split key" would leave that assertion textually
    # green while silently changing what it asserts. One oracle, two populations, both pins keep
    # meaning what they meant.
    #
    # Defaulted, so the 5 `src/` and 35 `tests/` construction sites are untouched and the sites
    # that compare SurfaceConcepts BY VALUE still compare equal — measured: both sides of
    # `tests/test_federation.py`'s `in concepts` checks carry False.
    is_split_key: bool = False
    # Spec 2026-10-12-a-matrix-cell-is-an-observation § 3.3, § 9.2: the structural role the
    # concept was READ in — `ROLE_ROW_KEY`, `ROLE_COLUMN_KEY` or `ROLE_CELL_VALUE` for a concept
    # minted from a matrix cell under a role contract, `SHARED_ROW_KEY` for a row label several
    # rows of one table share, `None` for every concept read without roles. Not set by this
    # module: it is carried here for the feed to set and for grounding to branch on.
    #
    # Defaulted, so every existing construction site is untouched and the sites that compare
    # SurfaceConcepts BY VALUE still compare equal: both sides carry None.
    role: str | None = None
    # Implicit-entity resolver Task 6: the IRI of the source NODE the feed read the concept from,
    # set by `feed._inject_section_captions` for a section caption and by nothing else. `region`
    # carries only the node's local name, and local names such as `htable1-bandcap0` repeat
    # across the pages of one document, so the region cannot say WHICH caption a candidate came
    # from; `feed.ground_document` needs exactly that to join a quarantined candidate to its
    # caption group page-uniquely. Grounding never reads it.
    #
    # `compare=False`: a SurfaceConcept is compared and hashed BY VALUE at many sites (see `role`
    # above), and carrying where a concept was read from must not make two equal readings
    # unequal. Defaulted, so every existing construction site is untouched.
    source: str | None = _dc_field(default=None, compare=False)


@dataclass(frozen=True)
class ContractField:
    iri: str
    fills_property: str
    scheme: str | None
    # The field's `etkl:fieldRole`, as one of `ROLE_ROW_KEY` / `ROLE_COLUMN_KEY` /
    # `ROLE_CELL_VALUE`; `None` for a field that declares none. Defaulted, so every
    # three-argument construction site is untouched.
    role: str | None = None


@dataclass(frozen=True)
class Contract:
    target_class: str
    fields: tuple[ContractField, ...]


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


@lru_cache(maxsize=1)
def _etkl_shapes() -> Graph:
    """`etkl-shapes.ttl`, parsed once per process: `load_contract` is called per test and per
    compile, and the shapes file does not change under it."""
    return Graph().parse(str(_ETKL_SHAPES), format="turtle")


@lru_cache(maxsize=1)
def _etkl_ontology() -> Graph:
    """`etkl.ttl`, parsed once per process, for the same reason as `_etkl_shapes`."""
    return Graph().parse(str(_ETKL_ONT), format="turtle")


@lru_cache(maxsize=1)
def _value_constraints() -> frozenset:
    """The SHACL parameters that make a property shape a VALUE constraint (as opposed to
    cardinality/path) — presence of any means the contract declares something the SHACL membrane
    can verify a proposed value against. Read from `etkl:FieldValueOracle` in the ontology, where
    the list is stated once ([[R311]]): `etkl:RoleFieldOracleShape` asks the same question of a
    role field from the same triples, and a second copy here could drift from it."""
    return frozenset(_etkl_ontology().objects(ETKL.FieldValueOracle,
                                              ETKL.valueConstraintParameter))


def require_role_oracles(contract: Contract, contract_shapes: Graph) -> None:
    """Raise `ValueError` naming each field that declares a role and no oracle for its value
    ([[R311]], ruled 2026-10-14).

    CONSTRAINT → SHACL (CLAUDE.md § 8): this RUNS `etkl:RoleFieldOracleShape` and decides nothing
    itself. The shape reads the contract and its value shapes together, and this is where the two
    first meet: `load_contract` never receives the shapes. The contract is read back to RDF from
    `contract` rather than re-parsed, so a contract built in memory is checked exactly as a loaded
    one is. Only the three properties the shape reads are written, so the scratch graph says
    nothing the contract did not; the parameter list reaches the query through the etkl ontology,
    passed as the ontology graph."""
    from .validate import validate
    if not any(f.role is not None for f in contract.fields):
        # The shape targets the subjects of `etkl:fieldRole`; with none, it targets nothing.
        # Skipped rather than run empty: one pySHACL pass per document is not free ([[R315]]).
        return
    data = Graph()
    data += contract_shapes
    for f in contract.fields:
        node = URIRef(f.iri)
        data.add((node, ETKL.fillsProperty, URIRef(f.fills_property)))
        if f.scheme is not None:
            data.add((node, ETKL.admissibleScheme, URIRef(f.scheme)))
        if f.role is not None:
            data.add((node, ETKL.fieldRole, URIRef(f.role)))
    verdict = validate(data, _etkl_shapes(), _etkl_ontology(),
                       use_shapes=[str(_ROLE_ORACLE_SHAPE)])
    if not verdict.conforms:
        raise ValueError(
            "contract declares a role field with no oracle for its value (no etkl:admissibleScheme "
            f"and no value constraint on its property):\n{verdict.report_text}")


def load_contract(contract_path: str) -> Contract:
    """The contract at `contract_path`, in memory. Raises `ValueError` naming the path for a
    contract the role shapes refuse.

    CONSTRAINT → SHACL (CLAUDE.md § 8). What a role contract must declare — one role per field,
    one of three; exactly one cell-value field; at most one field per key role — is stated once,
    in `etkl:ContractRoleShape` and `etkl:FieldRoleShape`, and this function RUNS them. It does
    not count roles itself: a Python recount would be a second statement of the membrane that
    could drift from the first. The read below therefore takes the single `etkl:fieldRole` a
    conforming field has and does not check it again.
    """
    from .validate import validate
    g = Graph().parse(contract_path, format="turtle")
    verdict = validate(g, _etkl_shapes(), Graph(), use_shapes=list(_ROLE_SHAPES))
    if not verdict.conforms:
        raise ValueError(
            f"contract {contract_path} declares field roles the contract-role shape refuses:\n"
            f"{verdict.report_text}")
    contract = next(g.subjects(ETKL.targetClass, None), None)
    target = g.value(contract, ETKL.targetClass)
    fields = []
    for f in g.objects(contract, ETKL.hasField):
        prop = g.value(f, ETKL.fillsProperty)
        scheme = g.value(f, ETKL.admissibleScheme)
        role = g.value(f, ETKL.fieldRole)
        fields.append(ContractField(str(f), str(prop), str(scheme) if scheme else None,
                                    str(role) if role else None))
    return Contract(str(target), tuple(fields))


def _fills(field: ContractField, concept: SurfaceConcept) -> bool:
    """[[R310]], ruled 2026-10-14: a field that declares a role is filled only by a concept read
    in that role. §8: AXIOM — read from the contract's `etkl:fieldRole` and the role the feed
    read the concept in, never from the value. Applied at every door a field is chosen by:
    `exact_field`, `marker_field`, `_admissible_fields` and the proposer's answer. A field that
    declares no role is open to every concept, so a role-less contract is untouched."""
    return field.role is None or field.role == concept.role


def exact_field(concept: SurfaceConcept, contract: Contract) -> ContractField | None:
    key = _norm(concept.text)
    for f in contract.fields:
        if _fills(f, concept) and _norm(f.fills_property.split("#")[-1].split("/")[-1]) == key:
            return f
    return None


def scheme_member(value: str, scheme_iri: str, terms: Graph) -> str | None:
    for c in terms.subjects(SKOSNS.inScheme, URIRef(scheme_iri)):
        for lbl in terms.objects(c, SKOSNS.prefLabel):
            if str(lbl) == value:
                return str(c)
    return None


def marker_field(concept: SurfaceConcept, contract: Contract, terms: Graph) -> ContractField | None:
    """AXIOM (R207) — the ONE scheme-bound contract field whose admissible scheme carries the
    marker's value as a `skos:prefLabel`; `None` when zero or several do.

    A section marker names no column: `feed._inject_section_captions` mints it with text ==
    value, so `exact_field` (which compares TEXT to field NAMES) can never place it, and the
    proposer behind it is asked the wrong question — "which field is called GERALDTON?". The
    right question is the contract's: "which field would ADMIT the value GERALDTON?", and the
    contract answers it decidably, through the same `scheme_member` oracle `_grounds_to` applies
    to every scheme value. Per-value counterpart of `splitkey.resolve_split_key_name`'s arm 2,
    which asks the same question of the whole marker SET to recover the dimension's NAME.

    Ambiguity abstains (§3): two admitting fields is a proposition, not an assertion, and the
    marker stays a quarantined candidate exactly as a marker no scheme carries does. Not called
    for any concept that is not a section marker — a DATA cell whose value happens to be a port
    label sits under a column the contract did not declare, and grounding it by value alone
    would let the value, not the author's structure, decide the field (§0).

    TWO POPULATIONS, ONE ORACLE ([[R211]] Layer B, plan DECISION E). A SPLIT KEY — the label of a
    spanning childless header, which `feed.table_records` carries when one row becomes one record
    per such header — is the same KIND of concept: text that IS its value, which `exact_field`
    can never place. So it reaches the same rule, through the disjunction below and nothing else.
    THE BODY OF THIS FUNCTION IS UNTOUCHED by that change: what widened is which concepts are
    admitted to ask the question, never how the question is answered. The alternative — teaching
    `is_section_marker` to mean both — would have fought an existing negative pin
    (`tests/test_corpus_stem.py`: no record of the stem may carry a furniture-sourced marker)
    while leaving its text unchanged, which is how a pin rots into a rubber stamp."""
    if not (concept.is_section_marker or concept.is_split_key):
        return None
    # A FIELD THAT DECLARES A ROLE IS NOT OFFERED (final review I-2). §8: AXIOM — the contract
    # declared that field for a role (`etkl:fieldRole`), and a concept that was not read in that
    # role is not that field's. This is read from the declaration, not inferred from the value:
    # a marker is a caption or a spanning header, never a matrix row's label, so its membership
    # of the row-key field's scheme says nothing about which row it keys. Offered, it grounded
    # as the row-key property on every cell record it rides on (`feed.table_records` carries it
    # role-less onto each), and one subject carried two values of that property. A contract that
    # declares no role has no such field, so its `admitting` list is what it was. The rule is
    # `_fills`, the one every door applies ([[R310]]); a marker carries no role, so it reads as
    # "declares no role" here.
    admitting = [f for f in contract.fields
                 if _fills(f, concept)
                 and f.scheme is not None and scheme_member(concept.value, f.scheme, terms)]
    return admitting[0] if len(admitting) == 1 else None


def _emit_candidate(g, concept, anchor_iri, suggester_iri, confidence):
    cand = BNode()
    g.add((cand, RDF.type, ILADUB.CandidateConcept))
    g.add((cand, RDFS.label, Literal(concept.text)))
    g.add((cand, ILADUB.surfaceText, Literal(concept.value)))
    g.add((cand, ILADUB.suggestedAnchor, URIRef(anchor_iri)))
    from .etkl.membrane import suggester_agent      # R129: refuse a non-IRI suggester HERE
    agent = suggester_agent(suggester_iri)
    g.add((agent, RDF.type, ILADUB.Suggester))
    g.add((cand, ILADUB.suggestedBy, agent))
    g.add((cand, ILADUB.confidence, Literal(Decimal(str(round(confidence, 6))))))
    region = URIRef("urn:iladub:region:" + concept.region)
    g.add((region, RDF.type, ILADUB.SourceRegion))
    g.add((cand, ILADUB.fromRegion, region))
    g.add((cand, ILADUB.status, ILADUB.proposed))
    return cand, agent


def _grounds_to(concept, field, terms, is_exact, contract_shapes, offer_uri, target_class):
    """`(target, admitted_because)` — the grounding TARGET for iladub:groundsTo and the ORACLE
    that admitted it, or `(None, None)` if REJECTED (→ quarantine).

    Scheme-bound field: the SKOS concept whose prefLabel == value (membership is the oracle).
    Non-scheme field that declares a value constraint: the SHACL value membrane is the oracle — the
    value MUST conform, whether the field was identified by exact label match OR by a model proposal
    (legality gates admission uniformly). Non-scheme field WITHOUT a value constraint: an exact label
    match grounds (field-identity is the oracle); a bare proposal has no oracle → None (quarantine),
    and neither has a field that declares a role ([[R311]]).

    WHY THE ORACLE IS RETURNED FROM HERE (spec 2026-08-10 §5.3): `_emit_grounded` records the
    quarantine branch as the option NOT taken, and `dec:rejectedBecause` must name *which* of the
    three refusal paths above would have applied. Deriving that at the call site would duplicate
    this function's branch and let the two drift; the branch that decides is the only place that
    can name its own refusal without re-deciding it."""
    if field.scheme is not None:
        term = scheme_member(concept.value, field.scheme, terms)
        if not term:
            return None, None
        return URIRef(term), (
            f"{concept.value!r} is a member of the admissible scheme {field.scheme}; quarantine "
            f"is the branch for a value no concept in that scheme carries as a prefLabel")
    ps = _property_shape(contract_shapes, field.fills_property)
    if ps is not None and _has_value_constraint(contract_shapes, ps):
        if not _value_conforms(offer_uri, target_class, field.fills_property, concept.value,
                               contract_shapes):
            return None, None
        return URIRef(field.fills_property), (
            f"{concept.value!r} conforms to the contract's SHACL value constraint on "
            f"{field.fills_property}; quarantine is the branch for a value the membrane refuses")
    if not is_exact or field.role is not None:
        # [[R311]], ruled 2026-10-14: field identity is not an oracle for a ROLE field — the role
        # reaches it for every key of that role, the empty key included, so it could refuse
        # nothing. Such a contract is refused whole by `etkl:RoleFieldOracleShape`
        # (`require_role_oracles`); a caller that grounds without that check quarantines here.
        return None, None
    return URIRef(field.fills_property), (
        f"the concept's label exactly identifies contract field {field.fills_property}, which "
        f"declares no value constraint, so field identity is the oracle; quarantine is the "
        f"branch for a field that was proposed rather than exactly matched")


def _admissible_fields(concept, contract, terms, contract_shapes, offer_uri, memo=None):
    """The contract fields whose oracle would admit `concept` if a proposer named them — the set
    `_grounds_to(is_exact=False)` can return a target for. Empty means every proposal is refused.

    `memo`, when given, is keyed on (value, field IRI) and is only valid while contract, terms
    and shapes stay fixed — so its owner is ONE `ground_document` call. The answer does not depend
    on `offer_uri`: `_value_conforms` uses it only as the focus node of a scratch graph. Measured
    2026-09-17 on graincorp-stem: without it the filter costs 1.2 s -> 8.6 s per grounding pass."""
    out = []
    for f in contract.fields:
        if not _fills(f, concept):
            # [[R310]]: a proposal naming this field could not be admitted, so it does not count
            # toward asking one. Measured 2026-10-14: without this, a role-less "Products" in the
            # row-key scheme put a proposer to a question whose answer the rule refuses. Outside
            # the memo, whose key carries no role.
            continue
        key = (concept.value, f.iri)
        if memo is None or key not in memo:
            ok = _grounds_to(concept, f, terms, False, contract_shapes, offer_uri,
                             contract.target_class)[0] is not None
            if memo is None:
                if ok:
                    out.append(f)
                continue
            memo[key] = ok
        if memo[key]:
            out.append(f)
    return out


def _emit_grounded(g, concept, offer_uri, target_class, field, grounds_to, cand, agent, confidence, rationale, datatype=None, admitted_because=None):
    pd = BNode()
    g.add((pd, RDF.type, ILADUB.PromotionDecision))
    g.add((pd, ILADUB.reviews, cand))
    g.add((pd, DEC.decidedBy, agent))
    g.add((pd, DEC.consideredEvidence, cand))
    g.add((pd, DEC.confidence, Literal(Decimal(str(round(confidence, 6))))))
    g.add((pd, DEC.rationale, Literal(rationale)))
    # THE DELIBERATION (spec 2026-08-10 §5.3). Read off the branch `ground_concept` already
    # takes — it branches on `field is None`, then on `grounds_to is None`, and its two
    # outcomes are "grounded" and "proposed". Naming those two invents nothing; the option
    # space is exact, not thin. §8: PROCEDURAL — it records a decision already made.
    #
    # BOTH OPTIONS ARE BNodes, and that is deliberate. `pd`, `cand` and `gn` are all BNodes
    # here (unlike promote.py, where the decision is a URIRef): the whole grounding record is
    # traversal-addressed from `offer_uri`. A URIRef option would be the ONLY named node in a
    # record whose decision, candidate and grounded node are all anonymous — a name that
    # cannot be dereferenced to its own context — and there is no stable identity to mint it
    # from, since one offer may ground several concepts to one field.
    opt_ground = BNode()
    g.add((opt_ground, RDF.type, DEC.Option))
    g.add((opt_ground, RDFS.label, Literal(f"ground to {grounds_to}")))
    g.add((pd, DEC.optionSpace, opt_ground))
    g.add((pd, DEC.chosen, opt_ground))
    opt_quarantine = BNode()
    g.add((opt_quarantine, RDF.type, DEC.Option))
    g.add((opt_quarantine, RDFS.label, Literal("quarantine as a proposition")))
    g.add((pd, DEC.optionSpace, opt_quarantine))
    if admitted_because:
        g.add((opt_quarantine, DEC.rejectedBecause, Literal(admitted_because)))
    gn = BNode()
    g.add((gn, RDF.type, ILADUB.GroundedNode))
    g.add((gn, ILADUB.wasPromotedBy, pd))
    g.add((gn, ILADUB.groundsTo, grounds_to))
    g.add((gn, ILADUB.status, ILADUB.asserted))
    g.add((pd, DEC.produced, gn))
    # the contract instance: type once + the property value, typed when the shape declares a datatype
    g.add((offer_uri, RDF.type, URIRef(target_class)))
    val = Literal(concept.value, datatype=datatype) if datatype is not None else Literal(concept.value)
    g.add((offer_uri, URIRef(field.fills_property), val))
    return gn


def ground_concept(concept, contract, offer_uri, proposer, terms, contract_shapes, g,
                   page_context: str | None = None, admissible_memo: dict | None = None) -> str:
    if concept.role == SHARED_ROW_KEY:
        # Spec § 9.2 THE REFUSAL BY RULE. §8: AXIOM — the feed's holon-scoped count already said
        # this label is shared by several rows of its table, so it identifies none of them. No
        # worker and no oracle is asked, because nothing could dispose the answer: the row-key
        # field's scheme ADMITS the label, and that admission is the defect. A proposer naming
        # that field would get the concept grounded by scheme membership, so the refusal is taken
        # here, before any field is looked for. A quarantined candidate, no decision holon.
        _emit_candidate(g, concept, _GIST_CATEGORY, _SHARED_ROW_LABEL_RULE, 1.0)
        return "proposed"
    # First match: at most one field per role is `etkl:ContractRoleShape`'s guarantee, which
    # holds only for a contract that came through `load_contract`.
    role_field = (next((f for f in contract.fields if f.role == concept.role), None)
                  if concept.role is not None else None)
    if role_field is not None:
        # Spec § 3.5 GROUNDING BY ROLE. §8: AXIOM — which field a keyed concept belongs to is
        # DECLARED in the contract (`etkl:fieldRole`) and read here, not inferred from the
        # concept's text and not proposed. The role picks the field and admits nothing: the
        # value is disposed below by `_grounds_to`, unchanged, exactly as an exact match's is.
        field = role_field
        suggester, confidence, anchor = _DECLARED_ROLE_RULE, 1.0, _GIST_CATEGORY
        rationale = (f"Declared role: the concept was read as {concept.role} and the contract "
                     f"declares {field.fills_property} as its field of that role; the field is "
                     f"read from the contract, no proposer asked.")
        is_exact = True                                     # the field is declared, not proposed
    elif (field := exact_field(concept, contract)) is not None:
        suggester, confidence, rationale, anchor = _EXACT_RULE, 1.0, "Exact contract-field match.", _GIST_CATEGORY
        is_exact = True
    elif (field := marker_field(concept, contract, terms)) is not None:   # R207: a section marker
        suggester, confidence, anchor = _UNIQUE_ADMITTING_FIELD_RULE, 1.0, _GIST_CATEGORY
        rationale = (f"Section marker: {concept.value!r} is a prefLabel in the admissible scheme of "
                     f"exactly one contract field ({field.fills_property}); unique admission "
                     f"derives the field from the contract, no proposer asked.")
        is_exact = True                                     # the field is derived, not proposed
    elif not _admissible_fields(concept, contract, terms, contract_shapes, offer_uri,
                                admissible_memo):
        # [[R249]] THE PRE-FILTER. §8: AXIOM — it asks the shipped oracle, per field, the question
        # `_grounds_to` would ask of any proposal (is_exact=False), and decides nothing else. With
        # the admitting set empty no proposal can be admitted, so asking one is a call whose answer
        # cannot change the outcome: "no oracle, no worker" (CLAUDE.md principle 8). Measured
        # 2026-09-17: 2,215 of the corpus battery's 2,364 asks (`scripts/grounding_oracle_power.py`).
        suggester, confidence, anchor = _NO_ADMISSIBLE_FIELD_RULE, 1.0, _GIST_CATEGORY
        field, is_exact = None, False
    else:
        # PASSED ONLY WHEN THERE IS ONE (plan DECISION F). The parameter is defaulted and this
        # call stays two-argument when no page was supplied, so a proposer written before the
        # slot existed keeps working on every path that does not use it — no signature
        # introspection, and no `except TypeError` that would swallow a TypeError raised
        # INSIDE the proposer.
        prop = (proposer.propose_grounding(concept, contract.fields, page_context)
                if page_context is not None
                else proposer.propose_grounding(concept, contract.fields))
        anchor, confidence, rationale, suggester = prop.anchor_iri, prop.confidence, prop.rationale, prop.suggester_iri
        # [[R310]]: a proposer naming a field the concept cannot fill named no field.
        field = (next((f for f in contract.fields if f.iri == prop.field_iri and _fills(f, concept)),
                      None) if prop.field_iri else None)
        is_exact = False
    cand, agent = _emit_candidate(g, concept, anchor, suggester, confidence)
    if field is None:                                       # novel → quarantined proposition
        return "proposed"
    grounds_to, admitted_because = _grounds_to(
        concept, field, terms, is_exact, contract_shapes, offer_uri, contract.target_class)
    if grounds_to is None:                                  # unverifiable / rejected → quarantine
        return "proposed"
    ps = _property_shape(contract_shapes, field.fills_property)
    datatype = contract_shapes.value(ps, SH.datatype) if ps is not None else None
    if field.scheme is None and not is_exact:               # grounded via the value-constraint membrane
        rationale = ("%s [grounded via SHACL value-constraint admissibility, weaker than "
                     "scheme-identity]" % rationale)
    _emit_grounded(g, concept, offer_uri, contract.target_class, field, grounds_to,
                   cand, agent, confidence, rationale, datatype, admitted_because)
    return "grounded"


def _property_shape(shapes, property_iri):
    """The sh:property node whose sh:path == property_iri, or None."""
    for ps in shapes.subjects(SH.path, URIRef(property_iri)):
        return ps
    return None


def _has_value_constraint(shapes, ps):
    """True iff the property shape declares any value constraint (not just cardinality/path)."""
    return any((ps, p, None) in shapes for p in _value_constraints())


def _value_conforms(offer_uri, target_class, property_iri, value, shapes):
    """SHACL-membrane oracle (§8, closed-world): does `value` satisfy the field's declared value
    constraints? Validates against a FOCUSED node shape targeting the offer that carries ONLY this
    field's sh:property (never the full node shape, whose other required properties would fail a
    scratch offer). The value is cast to the shape's sh:datatype: an ill-typed lexical form (e.g.
    'high' as xsd:decimal) fails sh:datatype -> correctly non-conformant."""
    from .validate import validate

    ps = _property_shape(shapes, property_iri)
    if ps is None:
        return False
    dt = shapes.value(ps, SH.datatype)

    focused = Graph()
    shape = BNode()
    focused.add((shape, RDF.type, SH.NodeShape))
    focused.add((shape, SH.targetNode, offer_uri))
    focused.add((shape, SH.property, ps))
    focused += shapes.cbd(ps)                       # bring the property shape's own constraints

    data = Graph()
    data.add((offer_uri, RDF.type, URIRef(target_class)))
    val = Literal(value, datatype=dt) if dt is not None else Literal(value)
    data.add((offer_uri, URIRef(property_iri), val))

    return validate(data, focused, Graph()).conforms
