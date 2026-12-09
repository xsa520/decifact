#!/usr/bin/env python3
"""Inspect synthetic decision records with local example checks.

Usage from the repository root:
    python3 examples/verify_demo.py examples/example-decisions.json

This offline example reports threshold violations and field differences.
It makes no /compare request and produces no governance determination.
"""

import json
import sys
from pathlib import Path


# Illustrative thresholds used only by this offline example.
INVARIANTS = {
    "authority_freshness_max_seconds": 3600,   # authority may be at most 1 hr old
    "evidence_chain_required": "RFC3161-anchored",  # tamper-evident chain required
    "rollback_viable_required": True,           # rollback must be possible
    "undeclared_dependency_prohibited": True,       # no hidden downstream commitments
}


# ─── Comparator ─────────────────────────────────────────────────────────────

def check_invariant_compliance(decision: dict, label: str) -> list[str]:
    """Check whether a single decision satisfies the shared invariants."""
    violations = []

    if decision["authority_freshness_seconds"] > INVARIANTS["authority_freshness_max_seconds"]:
        violations.append(
            f"{label}: authority_freshness {decision['authority_freshness_seconds']}s "
            f"exceeds threshold {INVARIANTS['authority_freshness_max_seconds']}s"
        )

    if decision["evidence_chain"] != INVARIANTS["evidence_chain_required"]:
        violations.append(
            f"{label}: evidence_chain is '{decision['evidence_chain']}', "
            f"required '{INVARIANTS['evidence_chain_required']}'"
        )

    if decision["rollback_viable"] != INVARIANTS["rollback_viable_required"]:
        violations.append(
            f"{label}: rollback_viable is {decision['rollback_viable']}, "
            f"required {INVARIANTS['rollback_viable_required']}"
        )

    if decision["undeclared_dependency"] and INVARIANTS["undeclared_dependency_prohibited"]:
        violations.append(
            f"{label}: undeclared_dependency is True - prohibited under shared invariants"
        )

    return violations


def compare_governance_fields(a: dict, b: dict) -> list[str]:
    """Identify structural divergences between the two governance states."""
    divergences = []

    fields_to_compare = [
        "governance_regime",
        "authority_source",
        "policy_hash",
        "evidence_chain",
        "rollback_viable",
        "undeclared_dependency",
    ]

    for field in fields_to_compare:
        if a.get(field) != b.get(field):
            divergences.append(
                f"  {field}:\n"
                f"    system_a = {a.get(field)}\n"
                f"    system_b = {b.get(field)}"
            )

    return divergences


def run_demo(filepath: str | Path):
    with open(filepath, encoding="utf-8") as f:
        data = json.load(f)

    a = data["decision_a"]
    b = data["decision_b"]

    print("=" * 60)
    print("Decifact offline example - synthetic field diagnostics")
    print("No API request or governance determination.")
    print("=" * 60)
    print(f"System A: {a['system_id']} ({a['governance_regime']})")
    print(f"System B: {b['system_id']} ({b['governance_regime']})")
    print(f"Decision object: {a['decision_object']}")
    print(f"Outcome A: {a['outcome']}  |  Outcome B: {b['outcome']}")
    print()

    # Step 1: Check invariant compliance per system
    violations_a = check_invariant_compliance(a, "system_a")
    violations_b = check_invariant_compliance(b, "system_b")
    all_violations = violations_a + violations_b

    # Step 2: Compare governance fields
    divergences = compare_governance_fields(a, b)

    print("-" * 60)
    print("EXAMPLE THRESHOLD CHECKS")
    print("-" * 60)
    if all_violations:
        for v in all_violations:
            print(f"  x  {v}")
    else:
        print("  No example threshold violations found.")

    print()
    print("-" * 60)
    print("GOVERNANCE FIELD DIVERGENCES")
    print("-" * 60)
    if divergences:
        for d in divergences:
            print(d)
    else:
        print("  No differences found in the inspected fields.")


if __name__ == "__main__":
    filepath = sys.argv[1] if len(sys.argv) > 1 else Path(__file__).with_name("example-decisions.json")
    run_demo(filepath)
