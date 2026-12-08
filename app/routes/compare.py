from dataclasses import dataclass
from typing import Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from canonical.boundary_reference import compute_boundary_context_hash
from canonical.canonicalize import compute_canonical_hash
from canonical.invariants import SOVEREIGNTY_PRINCIPLE
from canonical.schema import AuthorityContext

router = APIRouter()


# Admission (pre-comparison) vs. comparison determination vs. routing are
# kept as separate dimensions:
#   admission_status            ADMITTED | NOT_ADMITTED
#   comparability_classification EQUIVALENT | NON_EQUIVALENT |
#                               FORMALLY_INCOMPARABLE | None (no determination)
#   routing                     None | HUMAN_REVIEW_REQUIRED
#
# NOT_ADMITTED is a research-semantic outcome returned with HTTP 200 for a
# well-formed comparison request whose governance evidence is missing.
# Malformed requests (unparseable JSON, wrong types, missing runtime_a /
# runtime_b) remain transport/format errors (HTTP 422).
#
# ADMITTED here only means the required fields are present and non-empty.
# It is NOT the README's VERIFIED_CONSTITUTED readiness state: Phase 1 does
# not verify that the supplied governance evidence is genuine.
ADMITTED = "ADMITTED"
NOT_ADMITTED = "NOT_ADMITTED"
HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"

# What each part of the result actually rests on. These make the Phase 1
# proxy nature of the result explicit in every response.
ADMISSION_BASIS = "REQUIRED_FIELDS_PRESENT"
PHASE1_PROXY = "PHASE1_POLICY_REFERENCE_PROXY"
BASIS_RULE = "BASIS_RULE"

REQUIRED_AUTHORITY_FIELDS = (
    "authority_domain",
    "policy_reference",
    "execution_context",
)


class CompareAuthorityContext(BaseModel):
    # Fields are optional at the transport layer so that missing governance
    # evidence can be reported as NOT_ADMITTED instead of a 422.
    authority_domain: Optional[str] = None
    policy_reference: Optional[str] = None
    execution_context: Optional[str] = None
    admissibility_scope: Optional[str] = None


class RuntimeInput(BaseModel):
    decision: Optional[dict] = None
    authority_context: Optional[CompareAuthorityContext] = None


class CompareRequest(BaseModel):
    runtime_a: RuntimeInput
    runtime_b: RuntimeInput


class CompareResponse(BaseModel):
    """Response contract for POST /compare.

    Read in this order: admission_status, then routing, then
    comparability_classification together with determination_basis.
    """

    admission_status: Literal["ADMITTED", "NOT_ADMITTED"] = Field(
        description=(
            "ADMITTED only means the required fields are present and "
            "non-empty (see admission_basis). It is not VERIFIED_CONSTITUTED: "
            "the supplied governance evidence is not verified."
        )
    )
    admission_basis: Literal["REQUIRED_FIELDS_PRESENT"] = Field(
        description="What admission was checked against. Always field presence in Phase 1."
    )
    missing_evidence: list[str] = Field(
        description=(
            "Fields that are missing, null or empty. Non-empty only when "
            "NOT_ADMITTED; supply these fields and resubmit."
        )
    )
    comparability_classification: Optional[
        Literal["EQUIVALENT", "NON_EQUIVALENT", "FORMALLY_INCOMPARABLE"]
    ] = Field(
        description=(
            "null when NOT_ADMITTED or when routed to human review. "
            "Interpret together with determination_basis."
        )
    )
    determination_basis: Optional[
        Literal["PHASE1_POLICY_REFERENCE_PROXY", "BASIS_RULE"]
    ] = Field(
        description=(
            "PHASE1_POLICY_REFERENCE_PROXY: EQUIVALENT / NON_EQUIVALENT rest "
            "only on identical submitted policy_reference strings and hash "
            "comparison of the submitted fields; not a verified Layer 3 "
            "determination. BASIS_RULE: FORMALLY_INCOMPARABLE from the rule "
            "in basis_rule_id. null when there is no classification."
        )
    )
    routing: Optional[Literal["HUMAN_REVIEW_REQUIRED"]] = Field(
        description=(
            "HUMAN_REVIEW_REQUIRED when references differ and the current "
            "rule table has no applicable rule. Does not assign a reviewer. "
            "null otherwise, including when NOT_ADMITTED."
        )
    )
    basis_rule_id: Optional[str] = Field(
        description="Rule that supports FORMALLY_INCOMPARABLE; otherwise null."
    )
    canonical_equivalent: Optional[bool] = Field(
        description=(
            "Hash comparison of the two submitted decision objects only. "
            "Can be true even when routed to human review. null when NOT_ADMITTED."
        )
    )
    governance_equivalent: Optional[bool] = Field(
        description=(
            "Hash comparison of the submitted authority_context fields only. "
            "null when NOT_ADMITTED."
        )
    )
    fracture_boundary: list[str] = Field(
        description=(
            "Diagnostics from the Phase 1 proxy check. "
            "no_shared_canonical_reference means the submitted policy_reference "
            "strings differ; it is not a finding of incomparability."
        )
    )
    canonical_hash_a: Optional[str]
    canonical_hash_b: Optional[str]
    boundary_context_hash_a: Optional[str]
    boundary_context_hash_b: Optional[str]
    replayable: bool = Field(
        description=(
            "Static implementation marker, present in every response "
            "including NOT_ADMITTED. Does not report that a replay was performed."
        )
    )
    sovereignty_principle: str


@dataclass(frozen=True)
class BasisRule:
    """An explicit, governed rule about two different policy references.

    Phase 1 ships with no rules. A rule is the only way a pair of
    different policy references can reach a formal determination; without
    one, the pair is routed to human review. Currently the only supported
    outcome is NO_VALID_BASIS (-> FORMALLY_INCOMPARABLE). Rules that
    establish a shared basis across different references (reference
    translation) are Phase 2 work and are not supported here.
    """

    rule_id: str
    reference_a: str
    reference_b: str
    outcome: str  # "NO_VALID_BASIS"


NO_VALID_BASIS = "NO_VALID_BASIS"

# Intentionally empty in Phase 1. No comparison rule has been validated.
BASIS_RULES: tuple[BasisRule, ...] = ()


def _find_basis_rule(reference_a: str, reference_b: str) -> Optional[BasisRule]:
    for rule in BASIS_RULES:
        if {rule.reference_a, rule.reference_b} == {reference_a, reference_b}:
            return rule
    return None


def _missing_evidence(label: str, runtime: RuntimeInput) -> list[str]:
    # Explicit null counts as missing evidence (NOT_ADMITTED), the same as
    # an absent field. Wrong types are rejected earlier as format errors.
    missing: list[str] = []
    if not runtime.decision:
        missing.append(f"{label}.decision")
    ctx = runtime.authority_context
    if ctx is None:
        missing.append(f"{label}.authority_context")
        return missing
    for field in REQUIRED_AUTHORITY_FIELDS:
        value = getattr(ctx, field)
        if value is None or not value.strip():
            missing.append(f"{label}.authority_context.{field}")
    return missing


def _has_shared_canonical_reference(
    authority_a: AuthorityContext,
    authority_b: AuthorityContext,
) -> bool:
    return authority_a.policy_reference == authority_b.policy_reference


def _build_fracture_boundary(
    canonical_hash_a: str,
    canonical_hash_b: str,
    boundary_context_hash_a: str,
    boundary_context_hash_b: str,
    authority_a: AuthorityContext,
    authority_b: AuthorityContext,
) -> list[str]:
    fracture_boundary: list[str] = []

    # Phase 1 proxy: policy_reference equality as shared canonical reference check.
    # TODO: replace with reference translation admissibility check (Phase 2)
    # when schema supports canonical_reference and accepts_external_comparison fields.
    if not _has_shared_canonical_reference(authority_a, authority_b):
        fracture_boundary.append("no_shared_canonical_reference")

    if canonical_hash_a != canonical_hash_b:
        fracture_boundary.append("decision_object_divergence")

    if (
        boundary_context_hash_a != boundary_context_hash_b
        and canonical_hash_a == canonical_hash_b
    ):
        fracture_boundary.append("authority_assumption_divergence")

    if (
        authority_a.authority_domain == authority_b.authority_domain
        and authority_a.admissibility_scope != authority_b.admissibility_scope
    ):
        fracture_boundary.append("acceptance_context_mismatch")

    return fracture_boundary


def _classify_comparability(
    canonical_equivalent: bool,
    governance_equivalent: bool,
    authority_a: AuthorityContext,
    authority_b: AuthorityContext,
    fracture_boundary: list[str],
) -> tuple[Optional[str], list[str], Optional[str], Optional[str]]:
    """Return (classification, fracture_boundary, routing, basis_rule_id).

    Phase 1 proxy: equal policy_reference strings are treated as a shared
    comparison basis. Different strings do NOT by themselves establish that
    no valid basis exists, so FORMALLY_INCOMPARABLE is only returned when
    an explicit BasisRule says so. Otherwise no determination is made and
    the pair is routed to human review.
    """
    if not _has_shared_canonical_reference(authority_a, authority_b):
        rule = _find_basis_rule(
            authority_a.policy_reference, authority_b.policy_reference
        )
        if rule is not None and rule.outcome == NO_VALID_BASIS:
            return (
                "FORMALLY_INCOMPARABLE",
                ["no_shared_canonical_reference"],
                None,
                rule.rule_id,
            )
        # TODO (Phase 2): reference-translation rules that establish a
        # shared basis across different references.
        return None, ["no_shared_canonical_reference"], HUMAN_REVIEW_REQUIRED, None

    if canonical_equivalent and governance_equivalent:
        return "EQUIVALENT", [], None, None

    return "NON_EQUIVALENT", fracture_boundary, None, None


@router.post("/compare", response_model=CompareResponse)
def compare(payload: CompareRequest) -> dict:
    missing = _missing_evidence("runtime_a", payload.runtime_a) + _missing_evidence(
        "runtime_b", payload.runtime_b
    )
    if missing:
        return {
            "admission_status": NOT_ADMITTED,
            "admission_basis": ADMISSION_BASIS,
            "missing_evidence": missing,
            "comparability_classification": None,
            "determination_basis": None,
            "routing": None,
            "basis_rule_id": None,
            "canonical_equivalent": None,
            "governance_equivalent": None,
            "fracture_boundary": [],
            "canonical_hash_a": None,
            "canonical_hash_b": None,
            "boundary_context_hash_a": None,
            "boundary_context_hash_b": None,
            "replayable": True,
            "sovereignty_principle": SOVEREIGNTY_PRINCIPLE,
        }

    ctx_a = AuthorityContext(**payload.runtime_a.authority_context.model_dump())
    ctx_b = AuthorityContext(**payload.runtime_b.authority_context.model_dump())

    canonical_hash_a = compute_canonical_hash(payload.runtime_a.decision)
    canonical_hash_b = compute_canonical_hash(payload.runtime_b.decision)

    authority_a = ctx_a.model_dump()
    authority_b = ctx_b.model_dump()
    boundary_context_hash_a = compute_boundary_context_hash(authority_a)
    boundary_context_hash_b = compute_boundary_context_hash(authority_b)

    canonical_equivalent = canonical_hash_a == canonical_hash_b
    governance_equivalent = (
        boundary_context_hash_a == boundary_context_hash_b
    )

    internal_fracture_boundary = _build_fracture_boundary(
        canonical_hash_a,
        canonical_hash_b,
        boundary_context_hash_a,
        boundary_context_hash_b,
        ctx_a,
        ctx_b,
    )

    (
        comparability_classification,
        fracture_boundary,
        routing,
        basis_rule_id,
    ) = _classify_comparability(
        canonical_equivalent,
        governance_equivalent,
        ctx_a,
        ctx_b,
        internal_fracture_boundary,
    )

    if comparability_classification == "FORMALLY_INCOMPARABLE":
        determination_basis = BASIS_RULE
    elif comparability_classification is not None:
        determination_basis = PHASE1_PROXY
    else:
        determination_basis = None

    return {
        "admission_status": ADMITTED,
        "admission_basis": ADMISSION_BASIS,
        "missing_evidence": [],
        "comparability_classification": comparability_classification,
        "determination_basis": determination_basis,
        "routing": routing,
        "basis_rule_id": basis_rule_id,
        "canonical_equivalent": canonical_equivalent,
        "governance_equivalent": governance_equivalent,
        "fracture_boundary": fracture_boundary,
        "canonical_hash_a": canonical_hash_a,
        "canonical_hash_b": canonical_hash_b,
        "boundary_context_hash_a": boundary_context_hash_a,
        "boundary_context_hash_b": boundary_context_hash_b,
        "replayable": True,
        "sovereignty_principle": SOVEREIGNTY_PRINCIPLE,
    }
