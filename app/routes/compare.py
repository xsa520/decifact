from dataclasses import dataclass
from typing import Literal, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from canonical.boundary_reference import compute_boundary_context_hash
from canonical.canonicalize import compute_canonical_hash_dcn2
from canonical.invariants import SOVEREIGNTY_PRINCIPLE
from canonical.schema import AuthorityContext
from canonical.versions import DCN_2

router = APIRouter()


# Admission (pre-comparison), comparison determination and routing are
# kept as separate dimensions:
#   admission_status             ADMITTED | NOT_ADMITTED
#   comparability_classification None, or a classification supported by an
#                                explicit BasisRule (Phase 1: only
#                                FORMALLY_INCOMPARABLE)
#   routing                      None | HUMAN_REVIEW_REQUIRED
#
# The Phase 1 policy_reference proxy is reported separately in proxy_check.
# It never fills comparability_classification: matching submitted fields
# (including placeholder values) are not a verified comparison basis.
#
# NOT_ADMITTED is a research-semantic outcome returned with HTTP 200 for a
# well-formed comparison request whose governance evidence is missing.
# Malformed requests (unparseable JSON, wrong types, missing runtime_a /
# runtime_b) remain transport/format errors (HTTP 422).
#
# ADMITTED only means the Phase 1 required-fields check passed. It is NOT
# the README's VERIFIED_CONSTITUTED readiness state.
ADMITTED = "ADMITTED"
NOT_ADMITTED = "NOT_ADMITTED"
HUMAN_REVIEW_REQUIRED = "HUMAN_REVIEW_REQUIRED"

# Name of the admission check that was run (not its result).
ADMISSION_CHECK = "PHASE1_REQUIRED_FIELDS_CHECK"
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
    """/compare request.

    Version selection is not supported: decision hashes always use DCN-2.
    Fields not declared here (including normalization_version and
    boundary_reference_version) are ignored, not rejected, and do not
    change the response; the version used is reported in the response's
    normalization_version.
    """

    runtime_a: RuntimeInput
    runtime_b: RuntimeInput


class ProxyCheck(BaseModel):
    """Diagnostic output of the Phase 1 policy_reference proxy.

    Not a comparison determination and never a classification.
    """

    method: Literal["PHASE1_POLICY_REFERENCE_PROXY"]
    policy_reference_identical: bool = Field(
        description="Exact string equality of the two submitted policy_reference values."
    )


class CompareResponse(BaseModel):
    """Response contract for POST /compare.

    Read in this order: admission_status, then routing, then
    comparability_classification with determination_basis. proxy_check is
    diagnostic only.
    """

    admission_status: Literal["ADMITTED", "NOT_ADMITTED"] = Field(
        description=(
            "Result of the admission check named in admission_basis. "
            "ADMITTED is not VERIFIED_CONSTITUTED: the supplied governance "
            "evidence is not verified."
        )
    )
    admission_basis: Literal["PHASE1_REQUIRED_FIELDS_CHECK"] = Field(
        description=(
            "Name of the admission check that was run, not its result. "
            "PHASE1_REQUIRED_FIELDS_CHECK: decision must be a non-empty "
            "object; authority_domain, policy_reference and execution_context "
            "must be present, non-null and not empty or whitespace-only."
        )
    )
    missing_evidence: list[str] = Field(
        description=(
            "Fields that failed the admission check. Non-empty only when "
            "NOT_ADMITTED; supply these fields and resubmit."
        )
    )
    comparability_classification: Optional[
        Literal["EQUIVALENT", "NON_EQUIVALENT", "FORMALLY_INCOMPARABLE"]
    ] = Field(
        description=(
            "Set only when an explicit applicable rule supports a "
            "determination (determination_basis BASIS_RULE). Phase 1 rules "
            "can only produce FORMALLY_INCOMPARABLE and none ship, so in "
            "Phase 1 this is null: when NOT_ADMITTED, and when routed to "
            "human review. The proxy never sets it."
        )
    )
    determination_basis: Optional[Literal["BASIS_RULE"]] = Field(
        description="BASIS_RULE when a classification is set; otherwise null."
    )
    routing: Optional[Literal["HUMAN_REVIEW_REQUIRED"]] = Field(
        description=(
            "HUMAN_REVIEW_REQUIRED for every admitted pair without a "
            "rule-supported classification, whether or not the proxy "
            "matched: the current rule table has no applicable rule. Does "
            "not assign a reviewer. null when NOT_ADMITTED or classified."
        )
    )
    basis_rule_id: Optional[str] = Field(
        description="Rule that supports the classification; otherwise null."
    )
    proxy_check: Optional[ProxyCheck] = Field(
        description=(
            "Phase 1 proxy diagnostics. null when NOT_ADMITTED. Not a "
            "classification."
        )
    )
    canonical_equivalent: Optional[bool] = Field(
        description=(
            "Hash comparison of the two submitted decision objects under "
            "the normalization named in normalization_version (DCN-2: every "
            "field, top-level or nested, is hashed as submitted). "
            "Diagnostic only. null when NOT_ADMITTED."
        )
    )
    governance_equivalent: Optional[bool] = Field(
        description=(
            "Hash comparison of the submitted authority_context fields. "
            "Diagnostic only. null when NOT_ADMITTED."
        )
    )
    fracture_boundary: list[str] = Field(
        description=(
            "Diagnostics from the Phase 1 proxy check. "
            "no_shared_canonical_reference means the submitted policy_reference "
            "strings differ; it is not a finding of incomparability."
        )
    )
    normalization_version: Optional[str] = Field(
        description=(
            "Normalization used for canonical_hash_a/_b and "
            "canonical_equivalent. Always DCN-2 on admitted responses; "
            "null when NOT_ADMITTED."
        )
    )
    canonical_hash_a: Optional[str]
    canonical_hash_b: Optional[str]
    boundary_context_hash_a: Optional[str]
    boundary_context_hash_b: Optional[str]
    replayable: Optional[bool] = Field(
        deprecated=True,
        description=(
            "Deprecated static marker kept for compatibility. true on "
            "admitted responses, null when NOT_ADMITTED. Does not report "
            "that a replay was performed or is possible."
        ),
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
#
# Before adding the first real rule, the matching below must be specified
# and tested. Today it matches only the unordered pair of submitter-supplied
# policy_reference strings; authority_domain, execution_context and
# admissibility_scope do not take part, the first matching rule wins, and
# duplicate or conflicting rules are not detected. Each rule also needs a
# defined governing source, authorization, version, scope and unique ID.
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
    authority_a: AuthorityContext,
    authority_b: AuthorityContext,
    fracture_boundary: list[str],
) -> tuple[Optional[str], list[str], Optional[str], Optional[str]]:
    """Return (classification, fracture_boundary, routing, basis_rule_id).

    Only an explicit BasisRule can produce a classification. The Phase 1
    proxy (identical policy_reference strings plus hash matches) is
    reported as diagnostics and always routed to human review.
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

    # Identical references: a proxy match on unverified fields, not a
    # determination.
    return None, fracture_boundary, HUMAN_REVIEW_REQUIRED, None


@router.post("/compare", response_model=CompareResponse)
def compare(payload: CompareRequest) -> dict:
    missing = _missing_evidence("runtime_a", payload.runtime_a) + _missing_evidence(
        "runtime_b", payload.runtime_b
    )
    if missing:
        return {
            "admission_status": NOT_ADMITTED,
            "admission_basis": ADMISSION_CHECK,
            "missing_evidence": missing,
            "comparability_classification": None,
            "determination_basis": None,
            "routing": None,
            "basis_rule_id": None,
            "proxy_check": None,
            "canonical_equivalent": None,
            "governance_equivalent": None,
            "fracture_boundary": [],
            "normalization_version": None,
            "canonical_hash_a": None,
            "canonical_hash_b": None,
            "boundary_context_hash_a": None,
            "boundary_context_hash_b": None,
            "replayable": None,
            "sovereignty_principle": SOVEREIGNTY_PRINCIPLE,
        }

    ctx_a = AuthorityContext(**payload.runtime_a.authority_context.model_dump())
    ctx_b = AuthorityContext(**payload.runtime_b.authority_context.model_dump())

    canonical_hash_a = compute_canonical_hash_dcn2(payload.runtime_a.decision)
    canonical_hash_b = compute_canonical_hash_dcn2(payload.runtime_b.decision)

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
    ) = _classify_comparability(ctx_a, ctx_b, internal_fracture_boundary)

    return {
        "admission_status": ADMITTED,
        "admission_basis": ADMISSION_CHECK,
        "missing_evidence": [],
        "comparability_classification": comparability_classification,
        "determination_basis": BASIS_RULE if comparability_classification else None,
        "routing": routing,
        "basis_rule_id": basis_rule_id,
        "proxy_check": {
            "method": PHASE1_PROXY,
            "policy_reference_identical": _has_shared_canonical_reference(ctx_a, ctx_b),
        },
        "canonical_equivalent": canonical_equivalent,
        "governance_equivalent": governance_equivalent,
        "fracture_boundary": fracture_boundary,
        "normalization_version": DCN_2,
        "canonical_hash_a": canonical_hash_a,
        "canonical_hash_b": canonical_hash_b,
        "boundary_context_hash_a": boundary_context_hash_a,
        "boundary_context_hash_b": boundary_context_hash_b,
        "replayable": True,
        "sovereignty_principle": SOVEREIGNTY_PRINCIPLE,
    }
