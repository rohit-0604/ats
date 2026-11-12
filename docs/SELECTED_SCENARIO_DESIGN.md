# Structured scenario design and selected-scope M1 review

The exact [operator-authored review subject](OPERATOR_M1_REVIEW.md) is approved at
sequence1. The [active API completion map](API_VERTICAL_SLICE.md) records the implemented
versioned selected-package/fixture projection and completed package approval at sequence2. The
original M1 shared-fixture DAG remains unchanged; execution is still disabled.

The additive [intent binding profile](SCENARIO_INTENT_BINDING.md) now compiles a
reference-only proposal to this same structured target. It preserves the existing
selected review/denominator/M2 restrictions. [Actual new response](SCENARIO_INTENT_RESULT.md)
failed intent validation; no new candidate or approval. This document's prior profile
and evidence remain binding for their own inputs.

2026-11-10 bounded product extension from checkpoint
`11d2613615e246040439da18999193534595703a`.

The prior [actual RealWorld candidate](REALWORLD_SCENARIO_ACTUAL_RESULT.md) copied
oracles but proposed malformed envelopes, literal actor names and API-as-UI evidence.
Its original response, failed outcome, explicit metadata curation and pending review
remain immutable. This increment addresses design input/validation and the documented
[partial-automation mismatch](DOMAIN_WORKFLOWS_REVIEW.md).

## Explicit additive contracts

[Selected-plan contracts](../app/selected_plan_contracts.py) add the tagged
`selected_design_v1` profile. It embeds the full criterion manifest, baseline digest
and approval sequence, onboarding/source revision digest, source-backed grounding and
original structured model proposal in the canonical plan subject. All baseline
criteria/dispositions remain present. Older V1 parsers reject the tag; the frozen
M0/M1/M2 contracts and original whole-baseline policy remain unchanged.

Every manifest row has a nonblank rationale and two independent meanings:

| Field | Meaning |
| --- | --- |
| selected | Included in this design campaign; not a tested/covered claim |
| unselected | Explicitly outside this campaign; retained in the full denominator |
| automated | Proposed API-design subset; still requires plan/code/runtime authority |
| manual | Conceptual manual design, including unresolved UI; never executable API coverage |
| deferred | No current design; unselected deferrals do not block selected review, selected deferrals do |
| unsupported | Explicit unsupported disposition consistent with M0; never converted to automation |

The RealWorld proposal preserves seven selections: five API criteria and two manual,
unresolved UI criteria. The two unselected criteria are deferred with explicit reasons.
This does not implement manual-case execution, all partial-automation lifecycles, or
project coverage aggregation.

## Grounding and deterministic checks

[Structured design](../app/core/scenario_design.py) consumes public operation contracts,
nested request fields, required/optional fields, logical fixture purposes, actor-bound
session captures, resource ownership, predecessor references and independent behavior
sequences. No application route/value/status is hardcoded in this generic module.

The model emits structured actions/checks and explicit manual/unresolved designs.
Trusted rendering constructs readable M1 steps and stable IDs; the original structured
proposal stays embedded and its original provider bytes stay in model custody. There
is no operator scenario supplementation or hidden payload/oracle correction.

Checks deny flat/dotted-envelope substitutions, unknown fields/operations/projections,
wrong or unavailable session/fixture bindings, incorrect captures, missing obligations,
API/manual evidence substitution, invalid predecessors and premature cleanup. Invalid
setup cannot contribute captures to dependent coverage. A 403 string alone cannot
count as an authorization case. Optional fields without qualified fixture support
(RealWorld `tagList`, an array) are excluded from this design subset and denied.
PUT fields remain globally optional; the selected body-change obligation separately
requires a valid nested body. These checks establish declared-contract design evidence,
not arbitrary natural-language correctness or functional test execution.

## Existing human review and recovery

[Selected policy](../app/core/selected_plan_policy.py) reuses the complete frozen M1
observation-coherence checks on a V1 projection, then evaluates selected scope without
discarding unselected rows. Its result is `ready_for_selected_review`, distinct from
legacy artifact readiness. The existing reviews store, subject/decision tables,
request-id replay, sequence checks and explicit local review commands are reused;
there is no new database or approval ledger.

The exact M1 decision reviews the embedded selection and design together. No model or
operator proposal can self-approve. A stale/revoked M0 sequence blocks eligibility.
The latest immutable selected-plan registration for that baseline is the exact current
review subject; new selection or scenario proposals invalidate older effective
eligibility while retaining raw decisions. Idempotent re-registration cannot restore
an old head. Restoring a historical selection in a new pending proposal cannot revive
an older approval. Store insertion order is explicit and append-only.

Selected review returns `reviewed_for_selected_design`, never whole-baseline or
artifact readiness. The existing product graph/CLI can inspect and explicitly review
this subject. Legacy direct M2, package and generation APIs reject the selected profile;
the product additionally reports `SELECTED_DESIGN_M2_UNQUALIFIED`. The next contract
slice must qualify selected automated scenarios and retain manual/unselected scope
before POM generation. No worker or execution authority is granted.

Embedding selection is preferred to a sidecar-only workaround: a sidecar either leaves
the original whole-baseline blocker intact or separates the selection from the review
digest. Reusing `unsupported` for intentionally unselected or unresolved UI criteria
would misrepresent approved scope. No frozen policy or test is weakened.

## Verification and remaining gates

[Focused evidence](realworld/scenario-revision-20261110/focused-verification.json)
and [late replay verification](realworld/scenario-revision-20261110/late-focused-verification.json)
record 105 unique passing checks; initial failures and independently reproduced
findings remain recorded. The historical 640-test run still has two unresolved failures;
no new full-regression claim is made. Independent Codex review is not a human audit;
FIT-03 remains OPEN. FIT-01/02/06/07/08 receive scoped contract/review/replay evidence;
FIT-09 still needs actual independent model-quality results, not schema counts.

Affected owners: CAP-MANUAL, COVERAGE, HITL, MODEL, EVAL and RECOVERY. Their complete
minimum/mature obligations remain in the [capability register](CAPABILITY_REQUIREMENTS.md)
and [19-owner delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).
Manual execution, selected M2, qualified execution, diagnosis/repair and enterprise UI
remain due at their existing triggers. No capability is removed or treated as complete
from this design increment.
