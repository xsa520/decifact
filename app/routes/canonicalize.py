from fastapi import APIRouter
from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator
from canonical.schema import (
    AuthorityContext, CanonicalBoundaryObject)
from canonical.canonicalize import (
    compute_canonical_hash_for_version)
from canonical.boundary_reference import (
    compute_boundary_context_hash,
    build_boundary_reference_for_version)
from canonical.invariants import (
    SOVEREIGNTY_PRINCIPLE, INVARIANT_VERSION)
from canonical.versions import (
    DCN_1_INTEGRITY_SCOPE, LEGACY_NORMALIZATION_VERSIONS,
    VersionError, resolve_versions)

router = APIRouter()


class CanonicalizeRequest(BaseModel):
    canonical_object: dict
    authority_context: AuthorityContext
    # Omitted or explicit null -> treated identically: the default
    # (DCN-2, and the BR version paired with the normalization version).
    # Historical recompute must name DCN-1. Any other value, or a
    # disallowed pair, is rejected with 422.
    normalization_version: Optional[Literal["DCN-1", "DCN-2"]] = Field(
        default=None,
        description=(
            "DCN-2 or DCN-1. Omitted or null means DCN-2. Historical "
            "recompute must send DCN-1 explicitly."))
    boundary_reference_version: Optional[Literal["BR-1", "BR-2"]] = Field(
        default=None,
        description=(
            "BR-2 or BR-1. Omitted or null means the version paired with "
            "normalization_version (DCN-2 -> BR-2, DCN-1 -> BR-1). Any "
            "other pairing is rejected with 422."))

    @model_validator(mode="after")
    def _check_version_pair(self):
        try:
            resolve_versions(
                self.normalization_version,
                self.boundary_reference_version)
        except VersionError as exc:
            raise ValueError(str(exc)) from exc
        return self


@router.post("/canonicalize", response_model=CanonicalBoundaryObject)
def canonicalize(payload: CanonicalizeRequest):
    normalization_version, boundary_reference_version = resolve_versions(
        payload.normalization_version,
        payload.boundary_reference_version)
    canonical_hash = compute_canonical_hash_for_version(
        payload.canonical_object, normalization_version)
    boundary_context_hash = (
        compute_boundary_context_hash(
            payload.authority_context.dict()))
    boundary_reference = build_boundary_reference_for_version(
        canonical_hash, boundary_context_hash,
        boundary_reference_version)
    legacy = normalization_version in LEGACY_NORMALIZATION_VERSIONS
    return CanonicalBoundaryObject(
        canonical_hash=canonical_hash,
        boundary_context_hash=boundary_context_hash,
        boundary_reference=boundary_reference,
        canonical_timestamp=(
            datetime.utcnow().isoformat() + "Z"),
        sovereignty_principle=SOVEREIGNTY_PRINCIPLE,
        invariant_version=INVARIANT_VERSION,
        normalization_version=normalization_version,
        boundary_reference_version=boundary_reference_version,
        legacy=legacy,
        integrity_scope=DCN_1_INTEGRITY_SCOPE if legacy else None,
    )
