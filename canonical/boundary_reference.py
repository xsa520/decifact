import hashlib, json

from canonical.versions import BR_1, BR_2, BR_2_PREFIX, VersionError


def compute_boundary_context_hash(
        authority_context: dict) -> str:
    # Frozen: BR-2 is defined over this exact computation. Any change
    # requires a new boundary_reference_version.
    normalized = json.dumps(
        authority_context, sort_keys=True,
        ensure_ascii=False, indent=2)
    return hashlib.sha256(
        normalized.encode("utf-8")).hexdigest()


def build_boundary_reference(
        canonical_hash: str,
        boundary_context_hash: str,
        version: str = "1.0.0") -> str:
    """BR-1 (legacy, frozen): bare 64 hex. Pairs only with DCN-1."""
    combined = (
        f"{canonical_hash}:"
        f"{boundary_context_hash}:{version}"
    )
    return hashlib.sha256(
        combined.encode("utf-8")).hexdigest()


def _require_lower_hex64(name: str, value: str) -> None:
    if (not isinstance(value, str) or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)):
        raise ValueError(f"{name} must be 64 lowercase hex characters")


def build_boundary_reference_br2(
        canonical_hash: str,
        boundary_context_hash: str) -> str:
    """BR-2 (finalized 2026-12-08). Pairs only with DCN-2.

    payload = "DCN-2:BR-2:" + canonical_hash + ":" + boundary_context_hash
    boundary_reference = "dcn2.br2." + lowercase_hex(SHA256(UTF8(payload)))
    """
    _require_lower_hex64("canonical_hash", canonical_hash)
    _require_lower_hex64("boundary_context_hash", boundary_context_hash)
    payload = (
        "DCN-2:BR-2:" + canonical_hash + ":" + boundary_context_hash)
    return BR_2_PREFIX + hashlib.sha256(
        payload.encode("utf-8")).hexdigest()


def build_boundary_reference_for_version(
        canonical_hash: str,
        boundary_context_hash: str,
        boundary_reference_version: str) -> str:
    if boundary_reference_version == BR_1:
        return build_boundary_reference(
            canonical_hash, boundary_context_hash)
    if boundary_reference_version == BR_2:
        return build_boundary_reference_br2(
            canonical_hash, boundary_context_hash)
    raise VersionError(
        "unknown boundary_reference_version: "
        f"{boundary_reference_version!r}")
