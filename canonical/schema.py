from pydantic import BaseModel, Field
from typing import Optional


class AuthorityContext(BaseModel):
    authority_domain: str
    policy_reference: str
    execution_context: str
    admissibility_scope: Optional[str] = None


class CanonicalBoundaryObject(BaseModel):
    canonical_hash: str
    boundary_context_hash: str
    boundary_reference: str
    canonical_timestamp: str
    sovereignty_principle: str
    invariant_version: str = "1.0.0"
    replayable: bool = True
    normalization_version: str = Field(
        description="DCN-2 (default) or DCN-1 (legacy, explicit request only).")
    boundary_reference_version: str = Field(
        description="BR-2 (pairs with DCN-2) or BR-1 (pairs with DCN-1).")
    legacy: bool = Field(
        description="True only for a DCN-1/BR-1 historical recompute.")
    integrity_scope: Optional[str] = Field(
        description=(
            "Set on legacy results: which input values the hash does not "
            "cover. null for DCN-2."))
