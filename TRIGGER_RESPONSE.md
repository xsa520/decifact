# Clarification: Comparison Determination Is Not Generic Comparison

Decifact first determines whether a valid comparison basis is
represented under the implemented evaluation model.

Possible outcomes:

- `EQUIVALENT`
- `NON_EQUIVALENT`
- `FORMALLY_INCOMPARABLE`

`FORMALLY_INCOMPARABLE` means an applicable comparison rule
established that no valid comparison basis exists. When the
implementation simply cannot establish a basis (for example,
different `policy_reference` strings with no applicable rule), it
makes no classification and routes the pair to
`HUMAN_REVIEW_REQUIRED`.

Two outcomes are not classifications:

- `NOT_ADMITTED`: required governance evidence is missing, `null` or
  empty. No comparison is performed; the missing fields are listed.
- `HUMAN_REVIEW_REQUIRED` (routing): references differ and the
  current rule table has no applicable rule. No classification is
  made and no reviewer is assigned.

In Phase 1, `EQUIVALENT` and `NON_EQUIVALENT` are proxy results on
unverified submitted fields (`determination_basis:
PHASE1_POLICY_REFERENCE_PROXY`), not verified determinations. It is distinct from a completed
comparison that found non-equivalence.

A Decifact result describes a relationship between judgments. It does
not establish correctness, reliance authority, execution
admissibility, or runtime permission.

`HOLD` is an admission/readiness disposition, not a comparison
classification.

An input held before comparison has not been classified as equivalent,
non-equivalent, or formally incomparable.

That disposition is specification-only. The current comparison path
does not return `HOLD`.
