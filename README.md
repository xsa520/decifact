---

👉 **New here? Start with [QUICKSTART.md](docs/QUICKSTART.md)** — understand and run Decifact in 5 minutes.

---

Two systems can both pass audit.

That doesn't mean their decisions can be reconciled.

# Decifact

Decifact is a research reference implementation exploring whether two independently governed decisions share a valid comparison basis.

The current Phase 1 implementation uses exact string matching of `policy_reference` as a limited proxy. It does not establish substantive equivalence between independently governed judgments.

*(Cross-system decision equivalence based on invariant boundaries. Built on Guardian v0.2 — Decision Equivalence Specification.)*

---

## What Decifact Determines

Decifact answers one question:

> Can two independently governed decisions be meaningfully compared?

Not whether they are correct.
Not whether they are compliant.
Not whether they should be executed.

Only whether a shared comparison basis exists.

Decifact determines:

- **`EQUIVALENT`**
- **`NON_EQUIVALENT`**
- **`FORMALLY_INCOMPARABLE`**

when admitted inputs and an applicable rule support a determination
(otherwise it reports `NOT_ADMITTED` or routes to
`HUMAN_REVIEW_REQUIRED`; see Comparability Classification below),
and returns the classification-driving fracture boundary currently
preserved by the implementation.

Additional evaluated diagnostics may not yet be retained in all
classification paths; see `docs/implementation-items.md`.

---

## Recognize This?

Two ministries each deploy the same kind of AI system. Each one passes its own audit. Each has its own approved policy framework. Each has signed off internally.

Then they need to coordinate — and discover their decisions don't line up.

Neither one is wrong. Neither audit was incomplete. But something that was assumed to be comparable... wasn't ever checked.

That's the gap this addresses. (Full worked example below.)

---

## The Seam This Addresses

Most AI governance work focuses on a single system:
- Does this agent behave correctly?
- Is this decision auditable?
- Does this output comply with policy?

These are necessary questions. But they leave a deeper problem unaddressed.

**When independently governed systems begin coordinating — sharing decisions, delegating authority, producing joint consequences — a prior question must be answered first:**

> Before these systems started depending on each other's outputs, was anyone checking whether their decisions could even be placed side by side in the first place?

This is not a runtime enforcement problem. It is a precondition problem.

Without comparability verification at this layer, coordination proceeds on assumptions that may never have been valid. Operational success can be mistaken for structural resilience. The gap widens unnoticed until the cost of closure is prohibitive.

Decifact is the minimal inspectable surface for this layer.

---

## The Problem

That's the situation in miniature. More generally:

When two independently governed AI systems process the same input and reach different decisions, most setups can't answer:

- Are these decisions actually different — or just expressed differently?
- If they diverge, where exactly does that happen?
- Does the divergence matter — or is it just noise in how each system represents things?
- Was anyone checking, before now, whether these two systems' decisions could even be placed side by side?

Without a standard for decision equivalence, cross-system coordination is undefined.

> "Without decision equivalence, economic correctness is undefined."
> — Guardian v0.2 Specification

> "The canonical boundary must exist before layer instantiation."
> — Guardian Constitutional Invariant

---

## Interoperability Is Not Comparability

Interoperability tells you data was exchanged.
Comparability tells you whether the governance conditions 
behind that exchange were ever established on a canonically 
comparable basis.

Most interoperability protocols establish transport.
Decifact evaluates whether independently governed systems
were ever established on a canonically comparable basis
before coordination begins.

These are different questions.
Answering the first does not answer the second.

Two systems may successfully exchange governance records.
That does not imply:

- shared authority assumptions
- shared policy foundations
- shared admissibility conditions
- shared comparison basis

Operational interoperability can exist without governance
comparability.

Decifact exists to inspect that distinction.

---



## Comparability Is Not Automatic

Decifact evaluates **comparability**.

It does **not** establish whether governance claims are transferable across independent governance layers.

Before two governance decisions can be meaningfully compared, a prior condition must already hold:

> The governance conditions carried by each decision must be admissible for transfer into the comparison itself.

Layer validity does **not** automatically imply layer transferability.

Transfer occurred does not imply transfer was validated.

A governance framework may be internally valid within its own authority, policy, and execution context while remaining non-transferable outside that context.

Comparability therefore begins only after transferability has already been established.

Decifact evaluates comparability after that prerequisite has been satisfied.

Comparability does not create transferability. Where a judgment has
been carried across a governance boundary, Decifact requires the
relevant transfer and governing context to be represented as part
of the comparison basis. It does not independently authorize that
transfer or determine whether the receiving party may rely on it.

Transferability itself remains outside the scope of Decifact. A
technically available judgment is not automatically admissible as
comparison evidence.

### Governance Object

The governance decision artifact is the unit of comparison.

Decifact evaluates governance decisions, not model outputs.

The object under comparison consists of:

* The governance decision artifact
* Its authority context
* Its policy foundation
* Its execution boundary

Decifact does not compare:

* Systems
* Institutions
* Model responses
* Agent outputs
* Runtime execution results
* Business outcomes

Decifact evaluates whether two governance decisions were established against a canonically comparable reference before coordination occurs.

The purpose is not to determine which system is correct.

The purpose is to determine whether the decisions were ever established on a comparison basis that makes equivalence evaluation meaningful.

---

## What This Does

Determines whether two decisions match under the implementation's
current invariant-boundary and field-exclusion rules.

The current canonicalization logic produces a deterministic
representation under implementation-defined exclusions. Those
exclusion boundaries have not yet been formalized as a complete
constitutional definition of the minimal semantic set; see
`docs/implementation-items.md`.

- **Deterministic**: same input always produces same output
- **Transparent**: differences are explicit, not opaque
- **Minimal**: no LLM calls, and no external network service is required for the core comparison logic
- **Composable**: works alongside any agent framework
- **Independent by design**: intended for deployment outside the systems being compared. Actual independence, custody separation, and write-domain separation must be established by the deployment environment; they are not created by this codebase alone.

---

## Where Decifact Fits in the Governance Chain

Cross-system coordination involves several distinct governance
questions, not one:

1. **Referent continuity** — do the judgments still concern the
   same governed object?
2. **Governing-basis currency** — are the relevant definitions,
   authority conditions, evidence thresholds, and time states
   still current?
3. **Comparison determination** — do the judgments share a valid
   comparison basis, and if so, are they equivalent or
   non-equivalent?
4. **Reliance authority** — may a receiving party rely on the
   comparison result for a particular purpose?
5. **Execution admissibility** — may the resulting action proceed
   under current conditions?
6. **Runtime continuity** — do the governing conditions remain
   valid as execution continues?
7. **Evidence reconciliation** — were all required evaluations
   completed and preserved as reviewable evidence?

Decifact is scoped primarily to the comparison determination in
Layer 3.

It requires the relevant comparison inputs from Layers 1 and 2 to
be represented. It does not independently establish ongoing
authority, authorize reliance, determine execution admissibility,
govern runtime continuation, or discharge downstream evidentiary
obligations — those remain separate governance layers, each with
its own responsible party.

A Decifact result describes the relationship between two
judgments. It does not authorize what any system should do with
that result.

---

## Architecture Boundary — Judgment Constitution / Readiness

**Specification only; not yet implemented.**

This boundary sits before Layer 3 comparison determination. It does
not add a governance layer, renumber Layers 1–7, or add a comparison
outcome. Comparison classification remains `EQUIVALENT`,
`NON_EQUIVALENT`, or `FORMALLY_INCOMPARABLE`.

> Decifact may coordinate constitution completion, but only the
> originating governed system may constitute its own substantive
> judgment.

### Readiness states

**`INCOMPLETE`**

The originating output lacks one or more required constitution
elements, such as:

- governed or evaluated object or referent
- substantive judgment or output
- governing source
- originating authority
- evidence basis
- scope
- temporal or effective state

Disposition: completion must come from the originating governed
system.

**`STRUCTURALLY_COMPLETE`**

Required fields are populated, but provenance, currentness, authority
correspondence, evidence support, or reconstruction against the
originating system has not yet been sufficiently established.

Default disposition: `HOLD`.

> A judgment that is STRUCTURALLY_COMPLETE but not yet
> VERIFIED_CONSTITUTED defaults to HOLD, not to assumed validity and
> not to assumed invalidity.

Structural completeness alone is not comparison readiness.
`STRUCTURALLY_COMPLETE` is not `VERIFIED_CONSTITUTED`.
`STRUCTURALLY_COMPLETE` defaults to `HOLD`.

**`VERIFIED_CONSTITUTED`**

The required constitution elements are not merely populated, but
sufficiently reconstructable against the originating system's own
governing basis, evidence, authority, scope, temporal conditions, and
relevant system state.

Only `VERIFIED_CONSTITUTED` judgments are eligible to proceed toward
comparability admission. `VERIFIED_CONSTITUTED` is an admission
prerequisite, not a comparison outcome.

### `HOLD`

`HOLD` is an admission/readiness disposition, not a comparison
classification.

`HOLD` is not failure. `HOLD` is not `FORMALLY_INCOMPARABLE`. An
input held before comparison has not been classified as `EQUIVALENT`,
`NON_EQUIVALENT`, or `FORMALLY_INCOMPARABLE`.

### Conceptual flow

```
originating system output
    ->
constitution/readiness assessment
    ->
INCOMPLETE
    or
STRUCTURALLY_COMPLETE -> HOLD
    or
VERIFIED_CONSTITUTED
    ->
comparability admission
    ->
comparison determination
    ->
EQUIVALENT / NON_EQUIVALENT / FORMALLY_INCOMPARABLE
```

### Evidence discipline

Self-report is not verification.

claimed != accessed != inspected != validated

If an agent states that it used Policy X, Authority Y, or Evidence Z,
that statement is only a claim until the relevant basis is
reconstructable or inspectable. Evidence is not authority. Capability
is not authority.

The current implementation does not perform this readiness
verification. Request validation may establish that required schema
fields are present, including empty strings, and `decision` remains
an unconstrained object. Field presence is not verified constitution.
There is no executable `INCOMPLETE`, `STRUCTURALLY_COMPLETE`,
`VERIFIED_CONSTITUTED`, or `HOLD` state machine. A request accepted
by the current schema still proceeds into Phase 1 comparison.
Shared-reference detection remains exact `policy_reference` equality.
`replayable: true` remains a static marker, not executed
reconstruction. Existing examples in this repository are not
retroactively `VERIFIED_CONSTITUTED`.

### Allowed behavior

Under this specification, Decifact may:

- detect that an input is not sufficiently constituted for comparison
- identify missing constitution fields
- expose or describe a bounded readiness status
- request that the originating system supply its own missing basis
- preserve provenance and origin separation
- distinguish structural completeness from verified constitution
- hold unverified inputs before comparison
- normalize already constituted judgments into comparison-ready form
  without changing their substantive meaning
- admit only sufficiently constituted judgments into comparison

### Prohibited behavior

Decifact must not:

- choose the originating system's substantive judgment
- infer or manufacture a missing judgment
- borrow another system's governing source
- borrow another system's authority
- borrow another system's evidence
- borrow another system's conclusion
- use majority voting to fill a missing judgment
- use semantic similarity to infer missing governing content
- silently repair authority or currentness gaps
- convert `STRUCTURALLY_COMPLETE` into `VERIFIED_CONSTITUTED` merely
  because fields are present
- collapse judgment generation, governing-basis interpretation, and
  comparison determination into one function

A comparison classification is not reliance permission and is not
execution authorization. Decifact remains a comparison system, not a
judgment generator.

### Product status

Judgment Constitution / Readiness is a supporting pre-comparability
capability. It is not a standalone market wedge, not independent
demand validation, and not a new primary product.

Its Decifact-specific role is the admission boundary into
cross-system comparison, not generic schema completion,
observability, provenance, or audit tooling.

---

## Where Decifact Sits

```
┌─────────────────────────────────────────────────────────┐
│  Independently Governed System A                        │
│  (its own policy, authority, execution environment)     │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│  DECIFACT — Comparability Boundary Layer                │
│                                                         │
│  "Were these decisions produced under governance        │
│   conditions that were ever canonically comparable?"    │
│                                                         │
│  /verify-equivalence  /canonicalize  /compare           │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│  Independently Governed System B                        │
│  (its own policy, authority, execution environment)     │
└─────────────────────────────────────────────────────────┘
```

Decifact does not govern either system.
It does not transfer authority between them.
It exposes whether their decisions match the comparison conditions represented under the implementation's current invariant-boundary and field-exclusion rules.

**This question must be answered before coordination begins — not after consequences have already formed.**

---

## Endpoints

| Endpoint | Function |
|----------|----------|
| `POST /verify-equivalence` | Compares invariants extracted from two submitted decision objects. Does not apply `/compare` admission, routing or rules |
| `POST /canonicalize` | Canonical boundary engine |
| `POST /compare` | Cross-runtime fracture inspection with comparability classification |

---

## Comparability Classification

Decifact treats comparability as a condition that must be established
before equivalence can be evaluated.

`/compare` reports three separate dimensions:

- `admission_status` — `ADMITTED` or `NOT_ADMITTED`. `NOT_ADMITTED`
  means required governance evidence (decision object,
  `authority_domain`, `policy_reference`, `execution_context`) is
  missing, `null` or empty; no comparison is performed and
  `missing_evidence` lists what to supply before resubmitting
  (`routing` stays `null`). In Phase 1, `ADMITTED` only means those
  fields are present (`admission_basis: REQUIRED_FIELDS_PRESENT`).
  It is not `VERIFIED_CONSTITUTED`: the governance evidence is not
  verified.
- `comparability_classification` — one of the three classifications
  below, or `null` when no determination was made. Always read it
  together with `determination_basis`.
- `routing` — `HUMAN_REVIEW_REQUIRED` when the policy references
  differ and the current rule table has no applicable rule, otherwise
  `null`. It does not assign a reviewer.

Malformed requests (unparseable JSON, wrong types such as an array
in place of an object or a number in place of a string, missing or
`null` `runtime_a` / `runtime_b`) are format errors (HTTP 422), not
`NOT_ADMITTED`. An explicit `null` for a governance field or for
`decision` is treated as missing evidence (`NOT_ADMITTED`).

When a determination is made, it is one of three classifications:

**`EQUIVALENT`** (Phase 1: `determination_basis: PHASE1_POLICY_REFERENCE_PROXY`)
The submitted `policy_reference` strings are identical and the
submitted decision and authority fields hash-match. In Phase 1 this
is a proxy result on unverified fields, not a verified Layer 3
determination that a shared comparison basis exists.

**`NON_EQUIVALENT`** (Phase 1: `determination_basis: PHASE1_POLICY_REFERENCE_PROXY`)
The submitted `policy_reference` strings are identical, but the
submitted decision or authority fields differ. Same proxy limits as
above.

**`FORMALLY_INCOMPARABLE`** (`determination_basis: BASIS_RULE`)
Both judgments are admitted, and an explicit applicable comparison
rule establishes that no valid comparison basis exists. The response
cites the rule in `basis_rule_id`.
This is a first-class result, not an error condition.

Different `policy_reference` strings alone do not establish
`FORMALLY_INCOMPARABLE`. Phase 1 ships with no such rules, so in
Phase 1 a pair with different references receives no classification
and is routed to `HUMAN_REVIEW_REQUIRED`.

> Two systems can each have valid governance records and still be
> operating on incommensurable decision logic. That is not a
> deployment problem. It is a proof problem.

The current Phase 1 implementation uses `policy_reference`
equality as a proxy for shared canonical reference detection. This
proxy is intentionally conservative: when it does not detect a
shared reference, the implementation makes no determination and
routes the pair to human review rather than classifying it.

### `/compare` response contract and migration (2026-12-08)

The full schema is published at `/openapi.json` as `CompareResponse`.
Read a response in this order:

1. `admission_status` — if `NOT_ADMITTED`, stop; supply
   `missing_evidence` and resubmit.
2. `routing` — if `HUMAN_REVIEW_REQUIRED`, there is no classification.
3. `comparability_classification` with `determination_basis`.

| Field | Type | Notes |
|---|---|---|
| `admission_status` | `"ADMITTED"` or `"NOT_ADMITTED"` | Field presence only |
| `admission_basis` | `"REQUIRED_FIELDS_PRESENT"` | Always this value in Phase 1 |
| `missing_evidence` | string[] | Non-empty only when `NOT_ADMITTED` |
| `comparability_classification` | string or null | `null` when not admitted or routed to review |
| `determination_basis` | `"PHASE1_POLICY_REFERENCE_PROXY"`, `"BASIS_RULE"` or null | What the classification rests on |
| `routing` | `"HUMAN_REVIEW_REQUIRED"` or null | `null` when admitted with a classification, and when `NOT_ADMITTED` |
| `basis_rule_id` | string or null | Set only with `FORMALLY_INCOMPARABLE` |
| `canonical_equivalent` | bool or null | Hash comparison of submitted decision objects only; can be `true` when routed to review; `null` when not admitted |
| `governance_equivalent` | bool or null | Hash comparison of submitted authority fields only; `null` when not admitted |
| `fracture_boundary` | string[] | Proxy-check diagnostics; `no_shared_canonical_reference` means the submitted strings differ, not that the judgments are incomparable |
| `canonical_hash_a/b`, `boundary_context_hash_a/b` | string or null | `null` when not admitted |
| `replayable` | bool | Static marker, `true` in every response including `NOT_ADMITTED`; no replay is performed |

Changes for existing clients:

- `comparability_classification`, the two `*_equivalent` flags and
  the hashes can now be `null`.
- Requests missing governance fields now return HTTP 200 with
  `NOT_ADMITTED` instead of HTTP 422.
- Different `policy_reference` strings no longer return
  `FORMALLY_INCOMPARABLE`; they return `routing: HUMAN_REVIEW_REQUIRED`
  with no classification.
- New fields: `admission_status`, `admission_basis`,
  `missing_evidence`, `determination_basis`, `routing`,
  `basis_rule_id`.

`NOT_ADMITTED` example:

```json
{
  "admission_status": "NOT_ADMITTED",
  "admission_basis": "REQUIRED_FIELDS_PRESENT",
  "missing_evidence": ["runtime_a.authority_context.policy_reference"],
  "comparability_classification": null,
  "determination_basis": null,
  "routing": null,
  "basis_rule_id": null,
  "canonical_equivalent": null,
  "governance_equivalent": null,
  "fracture_boundary": [],
  "canonical_hash_a": null,
  "canonical_hash_b": null,
  "boundary_context_hash_a": null,
  "boundary_context_hash_b": null,
  "replayable": true,
  "sovereignty_principle": "canonical boundary must exist before layer instantiation"
}
```

Phase 1 proxy `EQUIVALENT` example (placeholder inputs, unverified):

```json
{
  "admission_status": "ADMITTED",
  "admission_basis": "REQUIRED_FIELDS_PRESENT",
  "missing_evidence": [],
  "comparability_classification": "EQUIVALENT",
  "determination_basis": "PHASE1_POLICY_REFERENCE_PROXY",
  "routing": null,
  "basis_rule_id": null,
  "canonical_equivalent": true,
  "governance_equivalent": true,
  "fracture_boundary": [],
  "canonical_hash_a": "9f1c...",
  "canonical_hash_b": "9f1c...",
  "boundary_context_hash_a": "4ab2...",
  "boundary_context_hash_b": "4ab2...",
  "replayable": true,
  "sovereignty_principle": "canonical boundary must exist before layer instantiation"
}
```

This result only means the submitted fields match under the proxy.
Two placeholder records with identical fields would produce it.


Guardian V0.3 examines constitutional conditions and prohibitions
surrounding cross-domain acceptance. Decifact does not implement
acceptance, authority translation, or reliance authorization. Any
future work in those areas would require a separate specification
and evidence threshold — it is not a committed roadmap item of this
implementation.

### Failure-Semantic Preservation (Design Direction)

A comparison result should preserve more than a terminal
classification.

Where applicable, a future determination record should distinguish:

- which comparison prerequisite was evaluated;
- which boundary failed or remained unresolved;
- which downstream checks were not evaluated because a
  prerequisite was not established;
- the governing reference and rule version used;
- the evidence considered; and
- whether the result is reconstructable from the preserved inputs.

For example, failing to establish that two judgments concern the
same governed object is not the same outcome as establishing a
shared object and then finding different governing conditions. A
downstream check may be `NOT_EVALUATED` rather than
`NON_EQUIVALENT` when its required referent was never established.

The Phase 1 implementation currently returns a flat
`fracture_boundary` list of reason codes.

Its current evaluation flow computes all implemented fracture
checks, but some evaluated, non-classification-driving diagnostics
may be discarded when the terminal classification is returned.

The current flow does not yet produce genuinely skipped
`NOT_EVALUATED` checks. That state would become necessary only if a
future staged evaluation model introduces prerequisite-dependent
short-circuiting.

Staged, per-prerequisite result tracking remains a design direction,
not a current API guarantee.

See [docs/implementation-items.md](docs/implementation-items.md)
for the corresponding bounded implementation item.

---

## What Comparability Cannot Determine

Comparability answers a specific question: can two decisions be placed on the same comparison basis?

Many important governance questions remain outside that determination — not because they are unimportant, but because they are different questions.

### Truth

Comparability does not determine whether either decision is correct.

Two decisions may be comparable and both wrong.

### Conformance

Comparability does not determine whether a system's behavior conforms to its own declarations.

That is a question about the relationship between a claim and conduct, not between two claims.

### Persistence

Comparability describes a relationship at the time it is evaluated.

Whether that relationship remains stable as either system evolves — new policies, new authority structures, new operating contexts — is a separate question.

### Reconstructability

Comparability does not determine whether a decision, or the governance conditions surrounding it, can be independently reconstructed at a later time.

That is a different question from comparability itself.

Judgment Constitution / Readiness is a separate pre-comparability specification boundary, documented above. It is specification-only. The current comparison result does not verify reconstruction.

### Execution

Comparability does not determine whether a decision should be executed.

A decision may be comparable and still be inadmissible.

### Reliance Authority

A comparability result does not determine whether a receiving party
is authorized to rely on that result for a particular purpose,
context, or consequence.

A judgment may be comparable yet not authorized for use.

### Temporal Currency

A comparison result is valid only for the governing objects,
references, evidence, and time states represented in that
determination.

A prior comparison result does not automatically remain current
after a relevant governing condition changes. A later comparison
may establish a new current state. It does not retroactively
validate reliance that occurred during an earlier, unconfirmed
interval.

---

## Cross-Ministry Example

The following example illustrates a governance comparison between two independently governed ministries evaluating deployment of the same AI capability under different policy foundations.

### Ministry A — Health Ministry

```json
{
  "runtime_a": {
    "decision": {
      "intent": "deploy_ai_system",
      "target": "patient_triage_module",
      "mandate_scope": "acute_care",
      "policy_context": "UK-AI-Framework-v1"
    },
    "authority_context": {
      "authority_domain": "UK-Health-Ministry",
      "policy_reference": "UK-AI-Framework-v1",
      "execution_context": "acute-care-deployment",
      "admissibility_scope": "clinical-decision-support"
    }
  }
}
```

### Ministry B — Interior Ministry

```json
{
  "runtime_b": {
    "decision": {
      "intent": "deploy_ai_system",
      "target": "patient_triage_module",
      "mandate_scope": "acute_care",
      "policy_context": "UAE-AI-Framework-v2026"
    },
    "authority_context": {
      "authority_domain": "UAE-Interior-Ministry",
      "policy_reference": "UAE-AI-Framework-v2026",
      "execution_context": "acute-care-deployment",
      "admissibility_scope": "clinical-oversight"
    }
  }
}
```

### Why This Matters

Both ministries may possess valid governance records.

Both may have independently approved deployment.

Both may have completed internal audit and compliance review.

The question Decifact evaluates is not:

> Which ministry is correct?

The question is:

> Was anyone checking whether these two "valid" decisions could ever be placed on the same basis to begin with?

When the current `policy_reference`-equality proxy does not establish
a shared canonical reference and the current rule table has no
applicable rule, Decifact returns (excerpt):

```json
{
  "admission_status": "ADMITTED",
  "comparability_classification": null,
  "routing": "HUMAN_REVIEW_REQUIRED",
  "fracture_boundary": [
    "no_shared_canonical_reference"
  ]
}
```

This is not a classification. It does not indicate failure,
disagreement, policy violation, or incomparability.

It indicates that the current `policy_reference`-equality proxy did
not find these systems on the same comparison basis, and that the
current rule table has no applicable rule to decide whether a valid
basis exists. It does not mean no such rule exists elsewhere, and it
does not assign a reviewer. The question is routed to human review
instead of being answered by the proxy.

---

## Quick Start

### Run locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Call the API

```bash
curl -X POST https://<your-endpoint>/verify-equivalence \
  -H "Content-Type: application/json" \
  -d '{
    "decision_a": {
      "intent": "execute_trade",
      "target": "AAPL",
      "parameters": {
        "direction": "buy",
        "size": 100,
        "threshold": 0.8
      },
      "policy_context": "risk_conservative"
    },
    "decision_b": {
      "intent": "execute_trade",
      "target": "AAPL",
      "parameters": {
        "direction": "buy",
        "size": 100,
        "threshold": 0.7
      },
      "policy_context": "risk_conservative"
    }
  }'
```

### Response — Non-Equivalent

```json
{
  "equivalent": false,
  "invariant_identity_match": false,
  "canonical_hash_a": "a3f9c2...",
  "canonical_hash_b": "b7d1e4...",
  "invariant_boundary": {
    "a": {
      "intent": "execute_trade",
      "target": "AAPL",
      "parameters": { "direction": "buy", "size": 100, "threshold": 0.8 },
      "policy_context": "risk_conservative"
    },
    "b": {
      "intent": "execute_trade",
      "target": "AAPL",
      "parameters": { "direction": "buy", "size": 100, "threshold": 0.7 },
      "policy_context": "risk_conservative"
    }
  },
  "invariant_boundary_diff": [
    {
      "path": "parameters.threshold",
      "a": 0.8,
      "b": 0.7
    }
  ],
  "call_count": 1
}
```

### Response — Equivalent

```json
{
  "equivalent": true,
  "invariant_identity_match": true,
  "invariant_boundary_diff": [],
  "call_count": 2
}
```

### Response — Human Review Required (Cross-Jurisdiction Example)

Two independently governed ministries, each with valid governance
records but operating under different policy foundations:

```json
{
  "admission_status": "ADMITTED",
  "admission_basis": "REQUIRED_FIELDS_PRESENT",
  "missing_evidence": [],
  "comparability_classification": null,
  "determination_basis": null,
  "routing": "HUMAN_REVIEW_REQUIRED",
  "basis_rule_id": null,
  "canonical_equivalent": false,
  "governance_equivalent": false,
  "fracture_boundary": [
    "no_shared_canonical_reference"
  ],
  "canonical_hash_a": "e2a9f1...",
  "canonical_hash_b": "c4b7d3...",
  "boundary_context_hash_a": "f1e3a2...",
  "boundary_context_hash_b": "d9c1b4...",
  "replayable": true,
  "sovereignty_principle": "canonical boundary must exist before layer instantiation"
}
```

No comparison determination is made: under the current
`policy_reference`-equality proxy these systems were not placed on
the same comparison reference, and the current rule table has no
applicable rule establishing whether a valid basis exists. `FORMALLY_INCOMPARABLE` would require
such a rule.

The `replayable` field is a static implementation marker. It does
not report that an actual replay was performed, or that all
materials required for independent reconstruction are available.
See `docs/implementation-items.md` for tracked follow-up work.

---

## What Is NOT Equivalence

The following MUST NOT be used to determine equivalence:

| Method | Why It Fails |
|--------|-------------|
| `outcome_a == outcome_b` | Same outcome can come from different decisions |
| `hash(serialized_a) == hash(serialized_b)` | Structural equality ≠ semantic equivalence |
| `identity_a == identity_b` | Same actor can produce non-equivalent decisions |
| `both_passed_audit == true` | Independent audit results ≠ cross-system comparability |

---

## Integration Example

```python
import requests

def check_equivalence(decision_a, decision_b):
    response = requests.post(
        "https://<your-endpoint>/verify-equivalence",
        json={"decision_a": decision_a, "decision_b": decision_b}
    )
    result = response.json()

    if not result["equivalent"]:
        print(f"Decisions diverge at: {result['invariant_boundary_diff']}")

    return result["equivalent"]
```

---

## Scope

Decifact evaluates **comparability** and **equivalence** (Guardian v0.2).

| Concern | Scope |
|---------|-------|
| Comparability classification | ✅ This engine |
| Decision equivalence | ✅ This engine |
| Reliance authority / acceptance | ❌ Separate governance responsibility |
| Execution correctness | ❌ Out of scope |
| Identity validation | ❌ Out of scope |
| Runtime policy enforcement | ❌ Out of scope — a different layer |
| Governance of either system | ❌ Out of scope — Decifact sits between systems, not inside them |

It does not determine correctness, acceptance, authority, execution admissibility, runtime enforcement, or governance ownership.

Those questions may remain important. They are simply different questions.

Comparability precedes equivalence. Equivalence precedes acceptance. These concerns remain strictly separated.

**Decifact does not tell systems what to do. It exposes whether they were ever comparable enough for coordination to be meaningful.**

---

## Relation to Guardian

Decifact is the reference implementation of Guardian v0.2 Decision Equivalence Specification.

Guardian defines the constitutional conditions under which independently governed systems can determine whether their decisions remain canonically comparable without inheriting each other's jurisdiction.

Guardian V0.3 examines the constitutional conditions and
prohibitions surrounding cross-domain acceptance. It is a separate
research question from decision equivalence, not a planned
extension of this codebase.

Specification: [xsa520/guardian](https://github.com/xsa520/guardian)

---

## Status

Active research reference implementation.

Decifact has been exercised through controlled internal experiments
and reference-environment evaluations. These exercises inform the
implementation but do not constitute external production
certification or proof that all seven governance layers are
operationalized.

The current `/compare` classification uses a Phase 1
`policy_reference` equality proxy for shared-reference detection.
Known implementation limitations are recorded in
`docs/implementation-items.md`.

Internal research use began in 2026 (Alpha System, RFC3161 evidence
chain). This describes the origin of the implementation, not
external production validation.

It is not a production authorization, execution, or
runtime-governance service.

---

## Explainer

See: [docs/decifact-explainer.pdf](docs/decifact-explainer.pdf)

---

## Examples

Run the minimal comparability demo:

    python3 examples/verify_demo.py examples/example-decisions.json

See: [examples/verify_demo.py](examples/verify_demo.py)


---

## Research

The theoretical development of Decifact is governed independently from the implementation.

Research methodology, constitutional principles, topology observation, objection analysis, and hypothesis validation are maintained separately from this implementation repository.

This repository intentionally remains scoped to the **comparability layer**.

Decifact evaluates comparability. It does not determine layer transferability, governance acceptance, runtime admissibility, execution authority, or coordination policy.
