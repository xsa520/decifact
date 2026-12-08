"""Hash Normalization Contract r3 / r3-a: version identifiers and rules.

Spec: "Decifact Hash Normalization Contract" (spec r3, BR-2 finalized
2026-12-08). The three version dimensions are independent:

- normalization_version       how canonical_object is normalized (DCN-*)
- boundary_reference_version  how boundary_reference is composed (BR-*)
- invariant_version           the SOVEREIGNTY_PRINCIPLE invariant set
                              (canonical/invariants.py; unrelated to hashing)

Allowed pairs are fixed: DCN-1 only with BR-1, DCN-2 only with BR-2.
Any other combination is rejected; versions are never guessed.
"""
import re
from typing import Optional

DCN_1 = "DCN-1"
DCN_2 = "DCN-2"
BR_1 = "BR-1"
BR_2 = "BR-2"

NORMALIZATION_VERSIONS = (DCN_1, DCN_2)
BOUNDARY_REFERENCE_VERSIONS = (BR_1, BR_2)

DEFAULT_NORMALIZATION_VERSION = DCN_2

# The only valid pairings. DCN-1/BR-1 is legacy, for historical recompute.
_ALLOWED_PAIRS = {DCN_1: BR_1, DCN_2: BR_2}

LEGACY_NORMALIZATION_VERSIONS = frozenset({DCN_1})

# Integrity scope of a DCN-1 result, as stated by the spec.
DCN_1_INTEGRITY_SCOPE = (
    "DCN-1 legacy: values of top-level canonical_object keys whose names "
    "contain 'hash' or 'reference' (case-insensitive) are not covered by "
    "canonical_hash or boundary_reference."
)

BR_2_PREFIX = "dcn2.br2."
_BR_2_PATTERN = re.compile(r"dcn2\.br2\.[0-9a-f]{64}")
_BARE_HEX_PATTERN = re.compile(r"[0-9a-f]{64}")
# Patterns are applied with fullmatch: "$" would also accept a trailing "\n".


class VersionError(ValueError):
    """An unknown version or a disallowed version combination."""


def resolve_versions(
        normalization_version: Optional[str],
        boundary_reference_version: Optional[str]) -> tuple:
    """Return (normalization_version, boundary_reference_version).

    normalization_version defaults to DCN-2. boundary_reference_version,
    when omitted, is the one paired with the normalization version; when
    given, it must be exactly that pair, otherwise VersionError.
    Historical (DCN-1) recompute therefore requires an explicit
    normalization_version of DCN-1.
    """
    norm = (DEFAULT_NORMALIZATION_VERSION
            if normalization_version is None else normalization_version)
    if norm not in _ALLOWED_PAIRS:
        raise VersionError(f"unknown normalization_version: {norm!r}")
    paired = _ALLOWED_PAIRS[norm]
    if boundary_reference_version is None:
        return norm, paired
    if boundary_reference_version not in BOUNDARY_REFERENCE_VERSIONS:
        raise VersionError(
            "unknown boundary_reference_version: "
            f"{boundary_reference_version!r}")
    if boundary_reference_version != paired:
        raise VersionError(
            f"invalid version combination: {norm} with "
            f"{boundary_reference_version}; {norm} pairs only with {paired}")
    return norm, paired


def classify_boundary_reference(
        reference: str, *, from_decifact_canonicalize: bool = False) -> str:
    """Identify the boundary_reference_version of a reference string.

    - "dcn2.br2." + 64 lowercase hex -> BR-2.
    - Bare 64 lowercase hex -> BR-1 only when the caller states that the
      value is known to come from Decifact /canonicalize; an arbitrary
      64-hex string is never assumed to be a Decifact BR-1 reference.
    - Anything else (unknown prefix, uppercase hex, wrong length) is
      rejected with VersionError.
    """
    if not isinstance(reference, str):
        raise VersionError("boundary_reference must be a string")
    if _BR_2_PATTERN.fullmatch(reference):
        return BR_2
    if _BARE_HEX_PATTERN.fullmatch(reference):
        if from_decifact_canonicalize:
            return BR_1
        raise VersionError(
            "bare 64-hex value is read as BR-1 only when it is known to "
            "come from Decifact /canonicalize")
    raise VersionError("unrecognized boundary_reference format")
