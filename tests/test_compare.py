"""Spec tests for POST /compare admission and determination semantics.

Written against the confirmed semantics, not against prior behavior:

- NOT_ADMITTED: a well-formed comparison request whose governance evidence
  is missing or empty. Returned with HTTP 200; no classification is made.
- Malformed requests (unparseable JSON, wrong types, missing runtime) are
  transport/format errors (HTTP 422), not NOT_ADMITTED.
- Different policy_reference strings alone do NOT establish
  FORMALLY_INCOMPARABLE. Without an applicable rule there is no
  determination and the pair is routed to HUMAN_REVIEW_REQUIRED.
- FORMALLY_INCOMPARABLE requires an explicit applicable rule.
- The Phase 1 policy_reference proxy never sets a classification. Identical
  references and matching hashes (even of placeholder values) are reported
  as proxy diagnostics and routed to HUMAN_REVIEW_REQUIRED.
- Determination (classification) and routing are separate dimensions.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routes import compare as compare_module
from app.routes.compare import BasisRule


client = TestClient(app)


def _runtime(
    policy_reference="Framework-v1",
    authority_domain="Ministry-A",
    execution_context="deploy",
    admissibility_scope="clinical-decision-support",
    decision=None,
):
    return {
        "decision": decision
        if decision is not None
        else {"intent": "deploy_ai_system", "target": "triage_module"},
        "authority_context": {
            "authority_domain": authority_domain,
            "policy_reference": policy_reference,
            "execution_context": execution_context,
            "admissibility_scope": admissibility_scope,
        },
    }


def _post(payload):
    return client.post("/compare", json=payload)


# --- Identical references: proxy diagnostics only, never a classification ---


def _assert_dimension_invariants(data):
    if data["admission_status"] == "NOT_ADMITTED":
        assert data["comparability_classification"] is None
        assert data["routing"] is None
        assert data["proxy_check"] is None
        assert data["replayable"] is None
        assert data["normalization_version"] is None
        assert data["missing_evidence"]
    else:
        assert data["missing_evidence"] == []
        assert data["replayable"] is True
        assert data["normalization_version"] == "DCN-2"
        assert data["proxy_check"]["method"] == "PHASE1_POLICY_REFERENCE_PROXY"
        # Exactly one of: rule-supported classification, or human review.
        assert (data["comparability_classification"] is None) == (
            data["routing"] == "HUMAN_REVIEW_REQUIRED"
        )
    # The proxy never produces EQUIVALENT / NON_EQUIVALENT.
    assert data["comparability_classification"] not in ("EQUIVALENT", "NON_EQUIVALENT")
    if data["comparability_classification"] is not None:
        assert data["determination_basis"] == "BASIS_RULE"
        assert data["basis_rule_id"]
    else:
        assert data["determination_basis"] is None
    assert data["admission_basis"] == "PHASE1_REQUIRED_FIELDS_CHECK"


def test_identical_inputs_route_to_review_with_proxy_match():
    data = _post({"runtime_a": _runtime(), "runtime_b": _runtime()}).json()
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
    assert data["proxy_check"]["policy_reference_identical"] is True
    assert data["canonical_equivalent"] is True
    assert data["governance_equivalent"] is True
    assert data["fracture_boundary"] == []
    _assert_dimension_invariants(data)


@pytest.mark.parametrize(
    "runtime_b,diagnostic",
    [
        (lambda: _runtime(decision={"intent": "deploy_ai_system", "target": "other"}),
         "decision_object_divergence"),
        (lambda: _runtime(execution_context="pilot"), "authority_assumption_divergence"),
        (lambda: _runtime(admissibility_scope="clinical-oversight"),
         "acceptance_context_mismatch"),
    ],
)
def test_same_reference_divergence_is_diagnostic_not_classification(runtime_b, diagnostic):
    data = _post({"runtime_a": _runtime(), "runtime_b": runtime_b()}).json()
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
    assert data["proxy_check"]["policy_reference_identical"] is True
    assert diagnostic in data["fracture_boundary"]
    _assert_dimension_invariants(data)


@pytest.mark.parametrize(
    "runtime",
    [
        # Review counter-example 1: placeholder decision objects.
        {
            "decision": {"unrelated": True},
            "authority_context": {
                "authority_domain": "Ministry-A",
                "policy_reference": "Framework-v1",
                "execution_context": "deploy",
            },
        },
        # Review counter-example 2: placeholder governance fields.
        {
            "decision": {"intent": "deploy_ai_system", "target": "triage_module"},
            "authority_context": {
                "authority_domain": "x",
                "policy_reference": "x",
                "execution_context": "x",
            },
        },
    ],
)
def test_placeholder_inputs_are_never_classified_equivalent(runtime):
    data = _post({"runtime_a": runtime, "runtime_b": copy.deepcopy(runtime)}).json()
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
    _assert_dimension_invariants(data)


def test_reference_named_decision_fields_are_compared_under_dcn2():
    # Hash Normalization Contract r3: /compare uses DCN-2, which hashes
    # every decision field as submitted. Keys named *hash* / *reference*
    # are no longer blanked (that was DCN-1, 96aa6e4 and earlier).
    a = _runtime(decision={"intent": "x", "reference": "A"})
    b = _runtime(decision={"intent": "x", "reference": "B"})
    data = _post({"runtime_a": a, "runtime_b": b}).json()
    assert data["normalization_version"] == "DCN-2"
    assert data["canonical_equivalent"] is False
    assert data["canonical_hash_a"] != data["canonical_hash_b"]
    # Hash diagnostics never become a classification.
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"


@pytest.mark.parametrize(
    "decision_a,decision_b",
    [
        ({"intent": "x", "evidence_hash": "A"}, {"intent": "x", "evidence_hash": "B"}),
        (
            {"intent": "x", "evidence": {"evidence_hash": "A"}},
            {"intent": "x", "evidence": {"evidence_hash": "B"}},
        ),
    ],
)
def test_evidence_hash_differences_are_detected_top_level_and_nested(decision_a, decision_b):
    data = _post(
        {"runtime_a": _runtime(decision=decision_a), "runtime_b": _runtime(decision=decision_b)}
    ).json()
    assert data["canonical_equivalent"] is False
    assert data["comparability_classification"] is None


def test_identical_decisions_still_hash_equal_under_dcn2():
    d = {"intent": "x", "evidence_hash": "A"}
    data = _post({"runtime_a": _runtime(decision=d), "runtime_b": _runtime(decision=d)}).json()
    assert data["normalization_version"] == "DCN-2"
    assert data["canonical_equivalent"] is True
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"


# --- Different policy_reference: no determination without a rule ------------


@pytest.mark.parametrize(
    "ref_a,ref_b",
    [
        ("Standard-A-2025", "Standard-A-2026"),  # version difference
        ("UK-AI-Framework-v1", "UAE-AI-Framework-v2026"),  # jurisdiction
        ("Framework-v1", "framework-v1"),  # spelling/case only
    ],
)
def test_different_reference_without_rule_routes_to_human_review(ref_a, ref_b):
    data = _post(
        {
            "runtime_a": _runtime(policy_reference=ref_a),
            "runtime_b": _runtime(policy_reference=ref_b),
        }
    ).json()
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] is None
    assert data["comparability_classification"] != "FORMALLY_INCOMPARABLE"
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
    assert data["basis_rule_id"] is None
    _assert_dimension_invariants(data)


def test_phase1_ships_with_no_basis_rules():
    assert compare_module.BASIS_RULES == ()


def test_formally_incomparable_only_with_applicable_rule(monkeypatch):
    rule = BasisRule(
        rule_id="test-rule-1",
        reference_a="Standard-A-2025",
        reference_b="Standard-B-2026",
        outcome="NO_VALID_BASIS",
    )
    monkeypatch.setattr(compare_module, "BASIS_RULES", (rule,))

    # Order of A/B must not matter.
    for ref_a, ref_b in [
        ("Standard-A-2025", "Standard-B-2026"),
        ("Standard-B-2026", "Standard-A-2025"),
    ]:
        data = _post(
            {
                "runtime_a": _runtime(policy_reference=ref_a),
                "runtime_b": _runtime(policy_reference=ref_b),
            }
        ).json()
        assert data["comparability_classification"] == "FORMALLY_INCOMPARABLE"
        assert data["basis_rule_id"] == "test-rule-1"
        assert data["routing"] is None
        _assert_dimension_invariants(data)


def test_rule_for_another_pair_does_not_apply(monkeypatch):
    rule = BasisRule("test-rule-2", "X-1", "Y-1", "NO_VALID_BASIS")
    monkeypatch.setattr(compare_module, "BASIS_RULES", (rule,))
    data = _post(
        {
            "runtime_a": _runtime(policy_reference="X-1"),
            "runtime_b": _runtime(policy_reference="Z-1"),
        }
    ).json()
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"


# --- Missing governance evidence: NOT_ADMITTED (HTTP 200) -------------------


@pytest.mark.parametrize(
    "field",
    ["authority_domain", "policy_reference", "execution_context"],
)
def test_missing_required_authority_field_is_not_admitted(field):
    a = _runtime()
    del a["authority_context"][field]
    response = _post({"runtime_a": a, "runtime_b": _runtime()})
    assert response.status_code == 200
    data = response.json()
    assert data["admission_status"] == "NOT_ADMITTED"
    assert data["missing_evidence"] == [f"runtime_a.authority_context.{field}"]
    _assert_dimension_invariants(data)


@pytest.mark.parametrize("value", ["", "   "])
def test_empty_policy_reference_on_both_sides_is_not_equivalent(value):
    # Two empty references must not be read as a shared basis.
    data = _post(
        {
            "runtime_a": _runtime(policy_reference=value),
            "runtime_b": _runtime(policy_reference=value),
        }
    ).json()
    assert data["admission_status"] == "NOT_ADMITTED"
    assert data["comparability_classification"] is None
    assert set(data["missing_evidence"]) == {
        "runtime_a.authority_context.policy_reference",
        "runtime_b.authority_context.policy_reference",
    }


def test_missing_authority_context_is_not_admitted():
    b = _runtime()
    del b["authority_context"]
    data = _post({"runtime_a": _runtime(), "runtime_b": b}).json()
    assert data["admission_status"] == "NOT_ADMITTED"
    assert data["missing_evidence"] == ["runtime_b.authority_context"]


@pytest.mark.parametrize("mutate", ["delete", "empty"])
def test_missing_or_empty_decision_is_not_admitted(mutate):
    a = _runtime()
    if mutate == "delete":
        del a["decision"]
    else:
        a["decision"] = {}
    data = _post({"runtime_a": a, "runtime_b": _runtime()}).json()
    assert data["admission_status"] == "NOT_ADMITTED"
    assert data["missing_evidence"] == ["runtime_a.decision"]


def test_admissibility_scope_remains_optional():
    # Optional field: omitting it on both sides does not block admission.
    a = _runtime()
    b = _runtime()
    del a["authority_context"]["admissibility_scope"]
    del b["authority_context"]["admissibility_scope"]
    data = _post({"runtime_a": a, "runtime_b": b}).json()
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"


# --- Format errors stay format errors (HTTP 422, not NOT_ADMITTED) ----------


def test_unparseable_json_is_format_error():
    response = client.post(
        "/compare",
        content=b"{not json",
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    assert "admission_status" not in response.json()


def test_missing_runtime_is_format_error():
    response = _post({"runtime_a": _runtime()})
    assert response.status_code == 422


def test_wrong_type_is_format_error():
    a = _runtime()
    a["decision"] = "not-an-object"
    response = _post({"runtime_a": a, "runtime_b": _runtime()})
    assert response.status_code == 422


# --- Determinism -------------------------------------------------------------


def test_same_input_same_output():
    payload = {
        "runtime_a": _runtime(policy_reference="Standard-A-2025"),
        "runtime_b": _runtime(policy_reference="Standard-A-2026"),
    }
    first = _post(copy.deepcopy(payload)).json()
    second = _post(copy.deepcopy(payload)).json()
    assert first == second


# --- Determination basis ---------------------------------------------------


def test_rule_based_result_is_marked_as_rule(monkeypatch):
    rule = BasisRule("test-rule-3", "R-1", "R-2", "NO_VALID_BASIS")
    monkeypatch.setattr(compare_module, "BASIS_RULES", (rule,))
    data = _post(
        {
            "runtime_a": _runtime(policy_reference="R-1"),
            "runtime_b": _runtime(policy_reference="R-2"),
        }
    ).json()
    assert data["determination_basis"] == "BASIS_RULE"


# --- Null vs wrong type boundary ---------------------------------------------


@pytest.mark.parametrize(
    "path,expected",
    [
        (("decision",), "runtime_a.decision"),
        (("authority_context",), "runtime_a.authority_context"),
        (("authority_context", "policy_reference"),
         "runtime_a.authority_context.policy_reference"),
    ],
)
def test_explicit_null_is_missing_evidence(path, expected):
    a = _runtime()
    target = a
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = None
    response = _post({"runtime_a": a, "runtime_b": _runtime()})
    assert response.status_code == 200
    data = response.json()
    assert data["admission_status"] == "NOT_ADMITTED"
    assert data["missing_evidence"] == [expected]


def test_single_side_whitespace_reference_is_not_admitted():
    data = _post(
        {
            "runtime_a": _runtime(policy_reference="  "),
            "runtime_b": _runtime(),
        }
    ).json()
    assert data["admission_status"] == "NOT_ADMITTED"
    assert data["missing_evidence"] == ["runtime_a.authority_context.policy_reference"]


@pytest.mark.parametrize(
    "mutate",
    [
        lambda a: a.__setitem__("decision", ["not", "an", "object"]),
        lambda a: a.__setitem__("authority_context", ["not", "an", "object"]),
        lambda a: a["authority_context"].__setitem__("policy_reference", 123),
    ],
)
def test_wrong_types_are_format_errors(mutate):
    a = _runtime()
    mutate(a)
    response = _post({"runtime_a": a, "runtime_b": _runtime()})
    assert response.status_code == 422


def test_null_runtime_is_format_error():
    response = _post({"runtime_a": None, "runtime_b": _runtime()})
    assert response.status_code == 422


# --- Response contract --------------------------------------------------------


def test_human_review_after_reference_mismatch_may_report_hash_match():
    data = _post(
        {
            "runtime_a": _runtime(policy_reference="Standard-A-2025"),
            "runtime_b": _runtime(policy_reference="Standard-A-2026"),
        }
    ).json()
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
    assert data["proxy_check"]["policy_reference_identical"] is False
    assert data["canonical_equivalent"] is True
    _assert_dimension_invariants(data)


def _resolve(schema, node):
    if "$ref" in node:
        return schema["components"]["schemas"][node["$ref"].split("/")[-1]]
    return node


def _nullable(prop):
    return any(opt.get("type") == "null" for opt in prop.get("anyOf", []))


def test_openapi_declares_compare_response_contract():
    schema = client.get("/openapi.json").json()
    ok = schema["paths"]["/compare"]["post"]["responses"]["200"]
    ref = ok["content"]["application/json"]["schema"]["$ref"]
    assert ref.endswith("/CompareResponse")
    model = schema["components"]["schemas"]["CompareResponse"]
    props = model["properties"]
    from app.routes.compare import CompareResponse

    assert set(model["required"]) == set(CompareResponse.model_fields)
    nullable = {
        "comparability_classification",
        "determination_basis",
        "routing",
        "basis_rule_id",
        "proxy_check",
        "canonical_equivalent",
        "governance_equivalent",
        "normalization_version",
        "canonical_hash_a",
        "canonical_hash_b",
        "boundary_context_hash_a",
        "boundary_context_hash_b",
        "replayable",
    }
    for name, prop in props.items():
        assert _nullable(prop) == (name in nullable), name
    assert props["replayable"].get("deprecated") is True
    assert props["admission_basis"]["const"] == "PHASE1_REQUIRED_FIELDS_CHECK"
    classification = next(
        o for o in props["comparability_classification"]["anyOf"] if o.get("type") != "null"
    )
    assert set(classification["enum"]) == {
        "EQUIVALENT",
        "NON_EQUIVALENT",
        "FORMALLY_INCOMPARABLE",
    }


def _all_branch_responses(monkeypatch):
    rule = BasisRule("test-rule-4", "R-1", "R-2", "NO_VALID_BASIS")
    monkeypatch.setattr(compare_module, "BASIS_RULES", (rule,))
    missing = _runtime()
    del missing["authority_context"]["policy_reference"]
    payloads = {
        "not_admitted": {"runtime_a": missing, "runtime_b": _runtime()},
        "proxy_match": {"runtime_a": _runtime(), "runtime_b": _runtime()},
        "proxy_divergence": {
            "runtime_a": _runtime(),
            "runtime_b": _runtime(execution_context="pilot"),
        },
        "human_review": {
            "runtime_a": _runtime(policy_reference="P-1"),
            "runtime_b": _runtime(policy_reference="P-2"),
        },
        "rule_incomparable": {
            "runtime_a": _runtime(policy_reference="R-1"),
            "runtime_b": _runtime(policy_reference="R-2"),
        },
    }
    return {name: _post(p).json() for name, p in payloads.items()}


def test_every_200_branch_matches_response_model(monkeypatch):
    from app.routes.compare import CompareResponse

    expected_keys = set(CompareResponse.model_fields)
    responses = _all_branch_responses(monkeypatch)
    for name, data in responses.items():
        assert set(data) == expected_keys, name
        CompareResponse.model_validate(data)
        _assert_dimension_invariants(data)
    assert responses["not_admitted"]["replayable"] is None
    assert responses["rule_incomparable"]["comparability_classification"] == (
        "FORMALLY_INCOMPARABLE"
    )
    for name in ("proxy_match", "proxy_divergence", "human_review"):
        assert responses[name]["comparability_classification"] is None
        assert responses[name]["routing"] == "HUMAN_REVIEW_REQUIRED"




# Contract detail (review of cb41d93): /compare does not support version
# selection; undeclared request fields are ignored and change nothing.
@pytest.mark.parametrize(
    "extra",
    [
        {"normalization_version": "DCN-1"},
        {"normalization_version": "DCN-1", "boundary_reference_version": "BR-1"},
        {"normalization_version": "not-a-version"},
    ],
)
def test_compare_ignores_version_fields_in_request(extra):
    a = _runtime(decision={"intent": "x", "evidence_hash": "A"})
    b = _runtime(decision={"intent": "x", "evidence_hash": "B"})
    base = _post({"runtime_a": a, "runtime_b": b})
    resp = _post({"runtime_a": a, "runtime_b": b, **extra})
    assert resp.status_code == 200
    data = resp.json()
    assert data == base.json()
    assert data["normalization_version"] == "DCN-2"
    assert data["canonical_equivalent"] is False
    assert data["comparability_classification"] is None
    assert data["routing"] == "HUMAN_REVIEW_REQUIRED"
