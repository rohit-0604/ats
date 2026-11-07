# Current state

As of 2026-11-07. C35 extends the product from parent
`9345ea4c0826acdceb5be3d2b3de587554dd9be2` (completed C34 documentation checkpoint).
[Provider proposal verification](PRODUCT_AI_PROPOSAL_VERIFICATION.md) owns C35 results
and limits; git log identifies its reviewed local checkpoint. This is an implementation summary;
[specifications](README.md#level-2---task-specific-authorities) retain contract authority.

## Supported local workflow

[The product CLI](../app/product_cli.py) and fixed
[LangGraph workflow](../app/core/product_workflow.py) support one persistent project:
structured requirements import -> explicit baseline review -> operator/fixture scenario
proposal -> whole-plan review -> authored inert multi-file candidate -> immutable M2
package -> exact file/mapping inspection -> whole-package M2-R review -> restart/recovery.
The same project/store/thread and C32 V1 checkpoints survive the additive V2 package cursor.

C35 adds explicit scenario/automation AI proposal commands, typed Groq wire preparation
and fake-response processing into the same M1/M2/M2-R review chain. Durable offline
request/outcome/cancel references survive restart without live dispatch. Real provider
inference remains disabled; a valid policy is not disclosure/spending authority.
[Current provider commands/results](PRODUCT_AI_PROPOSAL_VERIFICATION.md) own actual C35
verification: **442 tests passed in 1569.827 s**, zero failures/errors/skips (415 prior
cases + 27 new proposal methods), after correcting the recorded Windows witness-clock
failure without relaxing assertions. The [C33 package guide](PRODUCT_PACKAGE_VERIFICATION.md) retains historical
**415 passed in 544.302 s**, zero failures/errors/skips. [C32 verification](PRODUCT_WORKFLOW_VERIFICATION.md)
is the earlier intake-to-plan record. Static package review establishes byte custody and
review state; it does not establish generated-test correctness or model quality.

## Execution and product limits

| Surface | Current boundary |
| --- | --- |
| Product generation | Typed scenario/POM proposals through one [Groq protocol adapter](../app/core/generation_proposal.py); explicit fake-response dry-runs only. Live path reports LIVE_EFFECT_ADMISSION_UNAVAILABLE and four other approval/qualification blockers; no SDK call, key resolution or live quality evidence. Original inert import/disabled adapter remain compatible |
| Product execution/results | execute always denies with WORKER_UNQUALIFIED; no integrated worker, owned Lab execution, M3 result journey or evidence-based diagnosis |
| M0-M5 foundations | Approved offline services/contracts remain implemented. M3 consumes synthetic/untrusted result data; M4 V1 dispatch and M5 P1 worker evidence remain synthetic. Actual-process guard/replay tests do not qualify a real worker |
| Worker backend | Hyper-V is a conditional pilot candidate, not a mandatory product dependency. [Dated P2 readiness](M5_P2_READINESS.md) remains HOLD; [P2-P4 prerequisites](M5_VERIFICATION.md#p2-approval-prerequisites) remain open |
| Separate legacy runtime | [react_controller.py](../app/core/react_controller.py) still drives extraction/providers/host Playwright/repair without the product authority chain. All [F01-F17](AUDIT_FINDINGS.md) remain open; it is not an approved execution fallback |
| CI/release | No .github/workflows exists in this checkout. Offline CI is proposed separately from generated-test execution. No maintained CI, clean-install, professional UI, independent security review or working-product/release qualification is claimed |

[ARCHITECTURE](ARCHITECTURE.md) owns component boundaries; the
[capability register](CAPABILITY_REQUIREMENTS.md) owns product scope/acceptance. All 19
owners and remaining obligations stay in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).
The [first working-product](ROADMAP.md#first-controlled-working-product-gate) and
[initial release](ROADMAP.md#initial-product-release-gate) gates remain undelivered.
[NEXT_STEPS](NEXT_STEPS.md) owns active scope and the next proposed task.

## Historical detail

These compatibility anchors lead to preserved observations, limits and negative evidence.
Installed versions, old Git state and stored percentages are dated observations, not
current qualification. Untracked runtime evidence may be unavailable in a clean clone.

| Prior section | Historical record |
| --- | --- |
| <a id="read-this-documentation"></a>Read this documentation | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-read-this-documentation) |
| <a id="repository-provenance-and-scope"></a>Repository provenance and scope | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-repository-provenance-and-scope) |
| <a id="capability-inventory"></a>Capability inventory | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-capability-inventory) |
| <a id="historical-architecture-and-m0-specification-assessment"></a>Historical architecture and M0 specification assessment | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-historical-architecture-and-m0-specification-assessment) |
| <a id="environment-observed-during-the-audit"></a>Environment observed during the audit | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-environment-observed-during-the-audit) |
| <a id="validation-already-performed"></a>Validation already performed | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-validation-already-performed) |
| <a id="architecture-handoff-verification-2026-10-23"></a>Architecture handoff verification (2026-10-23) | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-architecture-handoff-verification-2026-10-23) |
| <a id="historical-artifact-evidence"></a>Historical artifact evidence | [Preserved](history/CONTEXT_BEFORE_2026-10-25.md#state-historical-artifact-evidence) |
