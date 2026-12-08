import hashlib, json

from canonical.versions import DCN_1, DCN_2, VersionError


def compute_canonical_hash(canonical_object: dict) -> str:
    """DCN-1 (legacy, frozen). Must stay bit-identical to 96aa6e4.

    Values of top-level keys whose names contain "hash" or "reference"
    (case-insensitive) are blanked before hashing.
    """
    cleaned = {
        k: ("" if "hash" in k.lower()
                or "reference" in k.lower()
            else v)
        for k, v in canonical_object.items()
    }
    normalized = json.dumps(
        cleaned, sort_keys=True,
        ensure_ascii=False, indent=2)
    return hashlib.sha256(
        normalized.encode("utf-8")).hexdigest()


def compute_canonical_hash_dcn2(canonical_object: dict) -> str:
    """DCN-2: every field, top-level or nested, is hashed as submitted.

    No field is excluded or transformed by name. Serialization is the
    same as DCN-1. Engine outputs are returned separately and are never
    written back into canonical_object.
    """
    normalized = json.dumps(
        canonical_object, sort_keys=True,
        ensure_ascii=False, indent=2)
    return hashlib.sha256(
        normalized.encode("utf-8")).hexdigest()


def compute_canonical_hash_for_version(
        canonical_object: dict, normalization_version: str) -> str:
    if normalization_version == DCN_1:
        return compute_canonical_hash(canonical_object)
    if normalization_version == DCN_2:
        return compute_canonical_hash_dcn2(canonical_object)
    raise VersionError(
        f"unknown normalization_version: {normalization_version!r}")
