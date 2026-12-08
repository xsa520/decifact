# Clarification: Comparison Determination Is Not Generic Comparison

A Decifact comparison determination presupposes a valid comparison
basis. A classification is only made where an applicable rule
supports it; the current Phase 1 implementation has no such rules
and does not itself establish a comparison basis.

Classifications:

- `EQUIVALENT`
- `NON_EQUIVALENT`
- `FORMALLY_INCOMPARABLE`

`FORMALLY_INCOMPARABLE` means an applicable comparison rule
established that no valid comparison basis exists. It is distinct
from a completed comparison that found non-equivalence.

`EQUIVALENT` and `NON_EQUIVALENT` are reserved for rule-supported
determinations on a valid shared basis. Phase 1 does not return them.

Two outcomes are not classifications:

- `NOT_ADMITTED`: required governance evidence is missing, `null` or
  empty. No comparison is performed; the missing fields are listed.
- `HUMAN_REVIEW_REQUIRED` (routing): the pair is admitted, but the
  current rule table has no applicable rule. This applies whether the
  submitted `policy_reference` strings differ or are identical. No
  classification is made and no reviewer is assigned.

The Phase 1 `policy_reference` proxy is reported as diagnostics
(`proxy_check`, hash flags, `fracture_boundary`). Identical references
and matching hashes, even of placeholder values, are not a finding of
equivalence.

A Decifact result describes a relationship between judgments. It does
not establish correctness, reliance authority, execution
admissibility, or runtime permission.

`HOLD` is an admission/readiness disposition, not a comparison
classification.

An input held before comparison has not been classified as equivalent,
non-equivalent, or formally incomparable.

That disposition is specification-only. The current comparison path
does not return `HOLD`.
