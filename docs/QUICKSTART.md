## 1. The Problem

Two AI systems can each have valid governance records, pass every audit, and still be operating on incommensurable decision logic.

When they coordinate — sharing decisions, delegating authority, producing joint consequences — most systems assume their governance conditions are comparable.

They are often not.

Decifact exposes that boundary before coordination begins.

## 2. Three Scenarios

**Scenario A — Hospital Triage**
Hospital A (UK framework) approves AI-assisted triage.
Hospital B (UAE framework) approves AI-assisted triage.
Same intent. Different governance foundations.
Are they operating under comparable conditions?

**Scenario B — Cross-Ministry AI Deployment**
Agriculture Ministry approves an AI crop-monitoring system.
Finance Ministry approves the same system for subsidy allocation.
Each approval is internally valid.
Can these approvals be placed on the same comparison basis?

**Scenario C — Multi-Agent Financial System**
Agent A produces: BUY NVDA
Agent B produces: SELL NVDA
Both are operating under valid policies.
Is this a disagreement — or an incomparability?

## 3. The Three Classifications

| Classification | Meaning |
|---|---|
| EQUIVALENT | Reserved for a rule-supported determination on a valid shared basis. Not returned in Phase 1. |
| NON_EQUIVALENT | Reserved for a rule-supported determination on a valid shared basis. Not returned in Phase 1. |
| FORMALLY_INCOMPARABLE | Both judgments admitted, and an applicable comparison rule establishes that no valid comparison basis exists. Not a disagreement. A structural finding. |

> FORMALLY_INCOMPARABLE is not an error. It is a first-class governance result.

Two other outcomes are not classifications:

| Outcome | Meaning |
|---|---|
| NOT_ADMITTED | Required governance evidence is missing, `null` or empty. No comparison is performed; supply the fields in `missing_evidence` and resubmit. |
| HUMAN_REVIEW_REQUIRED (routing) | Admitted, but the current rule table has no applicable rule, whether or not the Phase 1 proxy matched. No classification is made and no reviewer is assigned. This is not a finding of incomparability or of equivalence. |

> `ADMITTED` only means the Phase 1 required-fields check passed. The
> Phase 1 proxy (`proxy_check`, hash flags, `fracture_boundary`) is
> diagnostic only: identical references and matching hashes, even of
> placeholder values, are never reported as `EQUIVALENT`. Full
> response contract: README, "`/compare` response contract and
> migration".

> **Current implementation note**
>
> Shared-reference detection currently uses exact `policy_reference`
> equality as a Phase 1 proxy. Different references alone never
> produce `FORMALLY_INCOMPARABLE`; Phase 1 ships with no comparison
> rules, so such pairs are routed to `HUMAN_REVIEW_REQUIRED`.
>
> Classification result ≠ permission to rely or execute.

### Before comparison

Architecturally, before comparison, Decifact is intended to assess whether each input represents a sufficiently constituted and reconstructable judgment. Inputs that are structurally complete but not sufficiently verified should be held rather than silently completed, assumed valid, or treated as comparable.

Current implementation status: this readiness stage is specification-only and is not yet enforced by the executable Phase 1 comparison path.

## 4. Quickstart (5 minutes)

The example below runs Scenario A (Hospital Triage) — two independently approved systems being checked against each other before coordination begins.

### Install and run

```bash
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

There is no hosted Decifact API. To try it in a browser, open
`docs/playground.html` while the API is running; the page only calls a
local API (`http://127.0.0.1:8000` by default).

### Call /compare — Hospital Example

```bash
curl -X POST http://127.0.0.1:8000/compare -H "Content-Type: application/json" -d '{"runtime_a":{"decision":{"intent":"deploy_ai_triage","target":"patient_triage_module"},"authority_context":{"authority_domain":"UK-Health-Ministry","policy_reference":"UK-AI-Framework-v1","execution_context":"deploy","admissibility_scope":"clinical-decision-support"}},"runtime_b":{"decision":{"intent":"deploy_ai_triage","target":"patient_triage_module"},"authority_context":{"authority_domain":"UAE-Health-Ministry","policy_reference":"UAE-AI-Framework-v2026","execution_context":"deploy","admissibility_scope":"clinical-oversight"}}}'
```

runtime_a:
decision.intent = "deploy_ai_triage"
decision.target = "patient_triage_module"
authority_context.authority_domain = "UK-Health-Ministry"
authority_context.policy_reference = "UK-AI-Framework-v1"
authority_context.admissibility_scope = "clinical-decision-support"

runtime_b:
decision.intent = "deploy_ai_triage"
decision.target = "patient_triage_module"
authority_context.authority_domain = "UAE-Health-Ministry"
authority_context.policy_reference = "UAE-AI-Framework-v2026"
authority_context.admissibility_scope = "clinical-oversight"

### Expected response (excerpt; see README for the full response)

```json
{"admission_status":"ADMITTED","comparability_classification":null,"routing":"HUMAN_REVIEW_REQUIRED","proxy_check":{"method":"PHASE1_POLICY_REFERENCE_PROXY","policy_reference_identical":false},"fracture_boundary":["no_shared_canonical_reference"],"replayable":true}
```

> **Replayability note**
>
> `replayable` is a deprecated static implementation marker (`true`
> on admitted responses, `null` on `NOT_ADMITTED`). It does not mean that replay was performed, that a replay
> engine is available, or that all materials required for independent
> reconstruction have been preserved.
>
> See `docs/implementation-items.md` for the deferred response-model
> review.

### What this means

The hospitals are not classified as disagreeing under the current
evaluation model.

Their `policy_reference` values differ, so the Phase 1 proxy did not
establish a shared comparison basis. Coordination would therefore
require a separately established comparison basis or translation
mechanism before this implementation could treat the judgments as
comparable.

## 5. Three Endpoints

`POST /canonicalize` — Extract canonical invariants from a governance object
`POST /compare` — Check admission of two governance decisions, run the Phase 1 proxy diagnostics, and classify only where an applicable rule supports it (Phase 1: NOT_ADMITTED or HUMAN_REVIEW_REQUIRED; FORMALLY_INCOMPARABLE only with a rule)
`POST /verify-equivalence` — Compare the invariants extracted from two submitted decision objects. It does not apply `/compare` admission, routing or rules, and is not an alternative path to a `/compare` determination

## 6. What Decifact Does NOT Do

- Does not govern either system
- Does not transfer authority between systems
- Does not determine which system is correct
- Does not replace runtime enforcement
- Does not require systems to share infrastructure

## 7. One line at the bottom

> Comparability before coordination. Decifact exposes the boundary.
