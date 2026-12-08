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


def _assert_dimension_invariants(data):
    # No classification without admission.
    if data["admission_status"] == "NOT_ADMITTED":
        assert data["comparability_classification"] is None
        assert data["missing_evidence"]
    # A routed-to-review result carries no formal determination.
    if data["routing"] == "HUMAN_REVIEW_REQUIRED":
        assert data["comparability_classification"] is None
    # FORMALLY_INCOMPARABLE always cites the rule that supports it.
    if data["comparability_classification"] == "FORMALLY_INCOMPARABLE":
        assert data["basis_rule_id"]


# --- Positive cases: shared basis under the Phase 1 proxy -------------------


def test_same_reference_same_conditions_is_equivalent():
    data = _post({"runtime_a": _runtime(), "runtime_b": _runtime()}).json()
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] == "EQUIVALENT"
    assert data["routing"] is None
    assert data["fracture_boundary"] == []
    _assert_dimension_invariants(data)


def test_same_reference_different_decision_is_non_equivalent():
    b = _runtime(decision={"intent": "deploy_ai_system", "target": "other"})
    data = _post({"runtime_a": _runtime(), "runtime_b": b}).json()
    assert data["comparability_classification"] == "NON_EQUIVALENT"
    assert "decision_object_divergence" in data["fracture_boundary"]
    assert data["routing"] is None
    _assert_dimension_invariants(data)


def test_same_reference_different_authority_context_is_non_equivalent():
    b = _runtime(execution_context="pilot")
    data = _post({"runtime_a": _runtime(), "runtime_b": b}).json()
    assert data["comparability_classification"] == "NON_EQUIVALENT"
    assert "authority_assumption_divergence" in data["fracture_boundary"]
    _assert_dimension_invariants(data)


def test_same_domain_different_scope_reports_acceptance_context_mismatch():
    b = _runtime(admissibility_scope="clinical-oversight")
    data = _post({"runtime_a": _runtime(), "runtime_b": b}).json()
    assert data["comparability_classification"] == "NON_EQUIVALENT"
    assert "acceptance_context_mismatch" in data["fracture_boundary"]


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
    a = _runtime()
    b = _runtime()
    del a["authority_context"]["admissibility_scope"]
    del b["authority_context"]["admissibility_scope"]
    data = _post({"runtime_a": a, "runtime_b": b}).json()
    assert data["admission_status"] == "ADMITTED"
    assert data["comparability_classification"] == "EQUIVALENT"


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
