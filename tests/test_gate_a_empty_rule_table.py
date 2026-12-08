"""Gate A deployment lock: the shipped BasisRule table must be empty.

BR-ACT r1, C0 (Q1, decided 2026-12-08): the first public deployment ships
with no active BasisRule, so every admitted /compare pair receives no
classification and is routed to HUMAN_REVIEW_REQUIRED.

These tests lock the *shipped* state. They do not test rule semantics
(validity, activation, scope, revocation, conflicts); those are specified
in BR-ACT r1 and are not implemented. Tests elsewhere that inject rules
with monkeypatch are unaffected and are not evidence about the shipped
table.

Changing any assertion here requires an explicit System Owner activation
decision under BR-ACT r1 C3; a passing build is not such a decision.

Limits: these are engineering guards against accidental activation, not a
proof that rules cannot be activated. The static checks see only literal
assignments, augmented assignments and setattr() calls naming BASIS_RULES
in app/ and canonical/; dynamic imports, getattr/exec, or changes made
outside those directories are not detected. The runtime checks cover the
state reached by importing the application (app.main).
"""
import ast
import pathlib
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
COMPARE_SOURCE = REPO_ROOT / "app" / "routes" / "compare.py"


# --- 1. BASIS_RULES == () -----------------------------------------------------


def test_shipped_basis_rules_is_empty_in_a_fresh_interpreter():
    # A fresh process is immune to monkeypatching by other tests. Import the
    # application first, so changes made while the app is assembled count.
    out = subprocess.run(
        [sys.executable, "-c",
         "import app.main; import app.routes.compare as c; "
         "print(repr(c.BASIS_RULES), type(c.BASIS_RULES).__name__)"],
        cwd=REPO_ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert out == "() tuple"


def test_basis_rules_source_assignment_is_the_empty_literal():
    tree = ast.parse(COMPARE_SOURCE.read_text(encoding="utf-8"))
    assignments = []
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", None) == "BASIS_RULES":
            assignments.append(node.value)
        elif isinstance(node, ast.Assign) and any(
            getattr(t, "id", None) == "BASIS_RULES" for t in node.targets
        ):
            assignments.append(node.value)
    assert len(assignments) == 1, "BASIS_RULES must be assigned exactly once"
    value = assignments[0]
    assert isinstance(value, ast.Tuple) and value.elts == []


def test_no_application_code_mutates_basis_rules():
    # Only the declaration in compare.py may name BASIS_RULES as a target;
    # nothing under app/ or canonical/ may reassign or extend it.
    offenders = []
    for path in list((REPO_ROOT / "app").rglob("*.py")) + list((REPO_ROOT / "canonical").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Assign):
                targets = node.targets
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
                targets = [node.target]
            for t in targets:
                name = getattr(t, "id", None) or getattr(t, "attr", None)
                if name == "BASIS_RULES" and not (path == COMPARE_SOURCE and isinstance(node, ast.AnnAssign)):
                    offenders.append(f"{path.relative_to(REPO_ROOT)}:{node.lineno}")
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "setattr":
                if any(isinstance(a, ast.Constant) and a.value == "BASIS_RULES" for a in node.args):
                    offenders.append(f"{path.relative_to(REPO_ROOT)}:{node.lineno}")
    assert offenders == []


# --- 2. No rules -> admitted pairs get null + HUMAN_REVIEW_REQUIRED ------------


def _rt(ref="Framework-v1", domain="Ministry-A", ctx="deploy", scope="s1", decision=None):
    return {
        "decision": decision if decision is not None else {"intent": "deploy"},
        "authority_context": {
            "authority_domain": domain,
            "policy_reference": ref,
            "execution_context": ctx,
            "admissibility_scope": scope,
        },
    }


ADMITTED_PAIRS = {
    "identical inputs": (_rt(), _rt()),
    "different references": (_rt(ref="Std-A-2025"), _rt(ref="Std-A-2026")),
    "different jurisdictions": (_rt(ref="UK-v1", domain="UK"), _rt(ref="UAE-v2026", domain="UAE")),
    "case-only reference difference": (_rt(ref="Framework-v1"), _rt(ref="framework-v1")),
    "different decisions, same reference": (_rt(decision={"a": 1}), _rt(decision={"a": 2})),
    "different scopes, same domain": (_rt(scope="s1"), _rt(scope="s2")),
    "null scope on one side": (_rt(scope=None), _rt()),
    "hash-named decision fields differ": (
        _rt(decision={"intent": "x", "evidence_hash": "A"}),
        _rt(decision={"intent": "x", "evidence_hash": "B"}),
    ),
    "reference strings that look like rule outcomes": (
        _rt(ref="NO_VALID_BASIS"), _rt(ref="FORMALLY_INCOMPARABLE")
    ),
}


@pytest.mark.parametrize("name", ADMITTED_PAIRS)
def test_empty_table_admitted_pairs_route_to_human_review(name):
    # Judged on the /compare HTTP response only (no BASIS_RULES precondition
    # here), so an activated rule is caught at the API, not by a shortcut.
    a, b = ADMITTED_PAIRS[name]
    for first, second in ((a, b), (b, a)):
        resp = client.post("/compare", json={"runtime_a": first, "runtime_b": second})
        assert resp.status_code == 200
        data = resp.json()
        assert data["admission_status"] == "ADMITTED"
        assert data["comparability_classification"] is None
        assert data["determination_basis"] is None
        assert data["basis_rule_id"] is None
        assert data["routing"] == "HUMAN_REVIEW_REQUIRED"


def test_empty_table_never_emits_any_classification_value():
    seen = set()
    for a, b in ADMITTED_PAIRS.values():
        data = client.post("/compare", json={"runtime_a": a, "runtime_b": b}).json()
        seen.add(data["comparability_classification"])
    assert seen == {None}
