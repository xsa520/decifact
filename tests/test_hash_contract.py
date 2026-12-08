"""Hash Normalization Contract r3 / r3-a: DCN-1/BR-1 (frozen) and DCN-2/BR-2.

Fixed vectors were computed with main 96aa6e4 (DCN-1/BR-1) and by the
finalized BR-2 definition. authority_context: D / P / e, scope null.
"""
import hashlib
import json
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from canonical.boundary_reference import (
    build_boundary_reference,
    build_boundary_reference_br2,
    compute_boundary_context_hash,
)
from canonical.canonicalize import (
    compute_canonical_hash,
    compute_canonical_hash_dcn2,
    compute_canonical_hash_for_version,
)
from canonical.versions import (
    VersionError,
    classify_boundary_reference,
    resolve_versions,
)

client = TestClient(app)

AUTHORITY = {
    "authority_domain": "D",
    "policy_reference": "P",
    "execution_context": "e",
    "admissibility_scope": None,
}
BOUNDARY_CONTEXT_HASH = "43f774eacc8e9efe07332c050b6fc72328be057058ab1029c7060ab387f3e991"

V1 = {"intent": "approve", "target": "x"}
V2 = {**V1, "evidence_hash": "sha256:aa"}
V3 = {**V1, "canonical_hash": "customer-ledger-77"}

VECTORS = {
    "V1": (
        V1,
        "1aa2d5113579cadcf682127348faf5e7f32a46e97ca7baafb97ed2ab905f27f6",
        "9c497091185d138199fb1a5eac57a1a8a708cb9b0751ffe69e743100390acc25",
        "1aa2d5113579cadcf682127348faf5e7f32a46e97ca7baafb97ed2ab905f27f6",
        "dcn2.br2.29a81994c05dd435b3046289c847210e28ab1c81409fab2446e4773d6be39f7f",
    ),
    "V2": (
        V2,
        "551a63b15bfdeccdccd117b49052fb038de6fe673be3daa030baf343c5634d30",
        "028ac38de7c00473126fc49b01a1f426ce19b342e7022d4483cb0d1b669b85c9",
        "8fee24179fd4dacafb1f2fd656dcee85d9261771a788859cd7a8976e598703d9",
        "dcn2.br2.6c86797fee80cd450e3623afe096d94585faced98f0a6dccc1a104a32c5c4e1c",
    ),
    "V3": (
        V3,
        "7b72d17762441a7f2953764aa0fc2fa6e57872cc757a5b49e7bb346c3db34535",
        "0fb34f366a05ad79d24245b5ce334c7be310390a09ba81d04fc5b139dbc2a0a7",
        "9e5da8a3a348179153ccee31d6606800c91dae8ba82e27cb6d294e1c4be8a7b0",
        "dcn2.br2.e20e85706a47a2e26a825f426e6e30165df2385737227f9a3e0ce7ca78306317",
    ),
}


def _canonicalize(obj, **versions):
    body = {"canonical_object": obj, "authority_context": AUTHORITY, **versions}
    return client.post("/canonicalize", json=body)


def test_boundary_context_hash_unchanged():
    assert compute_boundary_context_hash(AUTHORITY) == BOUNDARY_CONTEXT_HASH


# 1. DCN-1 / BR-1 recompute is bit-identical to 96aa6e4 (functions and API).
@pytest.mark.parametrize("name", VECTORS)
def test_dcn1_br1_vectors_bit_identical(name):
    obj, dcn1, br1, _, _ = VECTORS[name]
    assert compute_canonical_hash(obj) == dcn1
    assert build_boundary_reference(dcn1, BOUNDARY_CONTEXT_HASH) == br1
    data = _canonicalize(obj, normalization_version="DCN-1").json()
    assert data["canonical_hash"] == dcn1
    assert data["boundary_reference"] == br1
    assert data["normalization_version"] == "DCN-1"
    assert data["boundary_reference_version"] == "BR-1"
    assert data["legacy"] is True
    assert "hash" in data["integrity_scope"] and "reference" in data["integrity_scope"]


@pytest.mark.parametrize("name", VECTORS)
def test_dcn2_br2_vectors_bit_identical(name):
    obj, _, _, dcn2, br2 = VECTORS[name]
    assert compute_canonical_hash_dcn2(obj) == dcn2
    assert build_boundary_reference_br2(dcn2, BOUNDARY_CONTEXT_HASH) == br2
    data = _canonicalize(obj).json()  # default: DCN-2 / BR-2
    assert data["canonical_hash"] == dcn2
    assert data["boundary_reference"] == br2
    assert data["normalization_version"] == "DCN-2"
    assert data["boundary_reference_version"] == "BR-2"
    assert data["legacy"] is False
    assert data["integrity_scope"] is None
    assert data["invariant_version"] == "1.0.0"


def test_br2_matches_finalized_composition_string():
    dcn2 = VECTORS["V2"][3]
    payload = "DCN-2:BR-2:" + dcn2 + ":" + BOUNDARY_CONTEXT_HASH
    expected = "dcn2.br2." + hashlib.sha256(payload.encode("utf-8")).hexdigest()
    assert build_boundary_reference_br2(dcn2, BOUNDARY_CONTEXT_HASH) == expected


@pytest.mark.parametrize(
    "bad",
    ["A" * 64, "a" * 63, "sha256:" + "a" * 57, "dcn2.br2." + "a" * 55],
)
def test_br2_rejects_non_lowercase_hex64_inputs(bad):
    with pytest.raises(ValueError):
        build_boundary_reference_br2(bad, BOUNDARY_CONTEXT_HASH)
    with pytest.raises(ValueError):
        build_boundary_reference_br2(VECTORS["V1"][3], bad)


# 2. V1: DCN-2 hash equals DCN-1, but BR-2 differs from BR-1.
def test_v1_same_canonical_hash_different_reference():
    obj, dcn1, br1, dcn2, br2 = VECTORS["V1"]
    assert dcn1 == dcn2
    assert br1 != br2
    assert br2.startswith("dcn2.br2.") and not br1.startswith("dcn2.")
    assert br2[len("dcn2.br2."):] != br1


# 3. Evidence field: different values -> different DCN-2 hash, top-level and nested.
@pytest.mark.parametrize(
    "make",
    [
        lambda v: {"intent": "approve", "evidence_hash": v},
        lambda v: {"intent": "approve", "evidence": {"evidence_hash": v}},
        lambda v: {"intent": "approve", "items": [{"evidence_hash": v}]},
    ],
)
def test_evidence_hash_values_change_dcn2_hash(make):
    a = _canonicalize(make("A")).json()
    b = _canonicalize(make("B")).json()
    assert a["canonical_hash"] != b["canonical_hash"]
    assert a["boundary_reference"] != b["boundary_reference"]


def test_dcn1_still_blanks_top_level_evidence_hash():
    # Documents the frozen legacy limit; this is why DCN-1 is legacy only.
    a = _canonicalize({"intent": "approve", "evidence_hash": "A"}, normalization_version="DCN-1").json()
    b = _canonicalize({"intent": "approve", "evidence_hash": "B"}, normalization_version="DCN-1").json()
    assert a["canonical_hash"] == b["canonical_hash"]


# 4. Field-name collision: a business field named canonical_hash is hashed.
def test_business_canonical_hash_field_is_hashed():
    a = _canonicalize({**V1, "canonical_hash": "customer-ledger-77"}).json()
    b = _canonicalize({**V1, "canonical_hash": "customer-ledger-78"}).json()
    assert a["canonical_hash"] != b["canonical_hash"]
    # The engine output is a separate field; the input value is not echoed.
    assert a["canonical_hash"] != "customer-ledger-77"


@pytest.mark.parametrize(
    "key", ["canonical_hash", "boundary_context_hash", "boundary_reference",
            "policy_reference", "normalization_version", "boundary_reference_version"],
)
def test_reserved_looking_names_are_ordinary_fields(key):
    a = compute_canonical_hash_dcn2({**V1, key: "one"})
    b = compute_canonical_hash_dcn2({**V1, key: "two"})
    assert a != b


# 5. Nested content (preferences) and metadata are included.
def test_preferences_change_dcn2_hash():
    a = {**V1, "preferences": {"risk": "low", "tags": ["a"]}}
    b = {**V1, "preferences": {"risk": "low", "tags": ["b"]}}
    assert compute_canonical_hash_dcn2(a) != compute_canonical_hash_dcn2(b)


def test_metadata_is_included():
    a = {**V1, "timestamp": "2026-12-08T00:00:00Z", "metadata": {"request_id": "r1"}}
    b = {**V1, "timestamp": "2026-12-08T00:00:00Z", "metadata": {"request_id": "r2"}}
    c = {**V1, "timestamp": "2026-12-09T00:00:00Z", "metadata": {"request_id": "r1"}}
    assert len({compute_canonical_hash_dcn2(x) for x in (a, b, c)}) == 3


def test_dcn2_serialization_is_dcn1_serialization_without_blanking():
    obj = {"b": 1, "a": {"y": "é", "x": [2, 1]}, "evidence_hash": "z"}
    expected = hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2).encode("utf-8")
    ).hexdigest()
    assert compute_canonical_hash_dcn2(obj) == expected


# 6. Writing outputs back into canonical_object changes the hash; input not mutated.
def test_output_backfill_changes_hash_and_input_is_not_mutated():
    obj = dict(V1)
    first = _canonicalize(obj).json()
    assert obj == V1
    backfilled = {
        **obj,
        "canonical_hash": first["canonical_hash"],
        "boundary_reference": first["boundary_reference"],
    }
    second = _canonicalize(backfilled).json()
    assert second["canonical_hash"] != first["canonical_hash"]
    assert second["boundary_reference"] != first["boundary_reference"]
    # Under DCN-1 the back-filled values were blanked, so a different
    # back-filled value went undetected (legacy behavior, kept frozen).
    other = {**backfilled, "canonical_hash": "0" * 64}
    l1 = _canonicalize(backfilled, normalization_version="DCN-1").json()
    l2 = _canonicalize(other, normalization_version="DCN-1").json()
    assert l1["canonical_hash"] == l2["canonical_hash"]


# 7. Version identification, format, and rejection of invalid combinations.
def test_default_is_dcn2_br2_and_reference_format():
    data = _canonicalize(V1).json()
    assert re.fullmatch(r"dcn2\.br2\.[0-9a-f]{64}", data["boundary_reference"])
    assert re.fullmatch(r"[0-9a-f]{64}", data["canonical_hash"])


@pytest.mark.parametrize(
    "versions",
    [
        {"normalization_version": "DCN-2", "boundary_reference_version": "BR-2"},
        {"boundary_reference_version": "BR-2"},
    ],
)
def test_explicit_valid_dcn2_pair(versions):
    data = _canonicalize(V1, **versions)
    assert data.status_code == 200
    assert data.json()["boundary_reference_version"] == "BR-2"


def test_explicit_valid_dcn1_pair():
    data = _canonicalize(V1, normalization_version="DCN-1", boundary_reference_version="BR-1")
    assert data.status_code == 200
    assert data.json()["boundary_reference"] == VECTORS["V1"][2]


@pytest.mark.parametrize(
    "versions",
    [
        {"normalization_version": "DCN-1", "boundary_reference_version": "BR-2"},
        {"normalization_version": "DCN-2", "boundary_reference_version": "BR-1"},
        # BR-1 without naming DCN-1: default DCN-2 + BR-1 is not a valid pair.
        {"boundary_reference_version": "BR-1"},
        {"normalization_version": "DCN-3"},
        {"normalization_version": "dcn-2"},
        {"boundary_reference_version": "BR-3"},
        {"normalization_version": ""},
    ],
)
def test_invalid_version_values_and_combinations_rejected(versions):
    resp = _canonicalize(V1, **versions)
    assert resp.status_code == 422


@pytest.mark.parametrize(
    "norm,br",
    [("DCN-1", "BR-2"), ("DCN-2", "BR-1"), (None, "BR-1"), ("DCN-3", None), (None, "BR-3")],
)
def test_resolve_versions_rejects(norm, br):
    with pytest.raises(VersionError):
        resolve_versions(norm, br)


def test_resolve_versions_defaults():
    assert resolve_versions(None, None) == ("DCN-2", "BR-2")
    assert resolve_versions("DCN-1", None) == ("DCN-1", "BR-1")


def test_compute_for_unknown_version_rejected():
    with pytest.raises(VersionError):
        compute_canonical_hash_for_version(V1, "DCN-9")


def test_classify_boundary_reference():
    br2 = VECTORS["V1"][4]
    br1 = VECTORS["V1"][2]
    assert classify_boundary_reference(br2) == "BR-2"
    assert classify_boundary_reference(br1, from_decifact_canonicalize=True) == "BR-1"
    # An arbitrary 64-hex string is not assumed to be a Decifact BR-1 reference.
    with pytest.raises(VersionError):
        classify_boundary_reference(br1)


@pytest.mark.parametrize(
    "ref",
    [
        "dcn3.br3." + "a" * 64,
        "dcn2.br1." + "a" * 64,
        "dcn1.br1." + "a" * 64,
        "DCN2.BR2." + "a" * 64,
        "dcn2.br2." + "A" * 64,
        "dcn2.br2." + "a" * 63,
        "dcn2.br2." + "a" * 64 + "\n",
        "A" * 64,
        "sha256:" + "a" * 64,
        "",
    ],
)
def test_classify_rejects_unknown_or_malformed(ref):
    with pytest.raises(VersionError):
        classify_boundary_reference(ref, from_decifact_canonicalize=True)


def test_openapi_canonicalize_contract():
    schema = client.get("/openapi.json").json()
    ok = schema["paths"]["/canonicalize"]["post"]["responses"]["200"]
    assert ok["content"]["application/json"]["schema"]["$ref"].endswith("/CanonicalBoundaryObject")
    props = schema["components"]["schemas"]["CanonicalBoundaryObject"]["properties"]
    for field in ("normalization_version", "boundary_reference_version", "legacy", "integrity_scope"):
        assert field in props


# 9. invariant_version stays 1.0.0 for both versions.
@pytest.mark.parametrize("norm", ["DCN-1", "DCN-2"])
def test_invariant_version_unchanged(norm):
    assert _canonicalize(V1, normalization_version=norm).json()["invariant_version"] == "1.0.0"


# Contract detail (review of cb41d93): explicit null == omitted.
@pytest.mark.parametrize(
    "versions,expected",
    [
        ({"normalization_version": None, "boundary_reference_version": None}, ("DCN-2", "BR-2")),
        ({"normalization_version": None}, ("DCN-2", "BR-2")),
        ({"boundary_reference_version": None}, ("DCN-2", "BR-2")),
        ({"normalization_version": "DCN-1", "boundary_reference_version": None}, ("DCN-1", "BR-1")),
    ],
)
def test_explicit_null_versions_equal_omitted(versions, expected):
    resp = _canonicalize(V1, **versions)
    assert resp.status_code == 200
    data = resp.json()
    assert (data["normalization_version"], data["boundary_reference_version"]) == expected
    omitted = {k: v for k, v in versions.items() if v is not None}
    assert data["boundary_reference"] == _canonicalize(V1, **omitted).json()["boundary_reference"]


def test_null_normalization_with_br1_still_rejected():
    # null means default DCN-2, so BR-1 is still a disallowed pair.
    resp = _canonicalize(V1, normalization_version=None, boundary_reference_version="BR-1")
    assert resp.status_code == 422
