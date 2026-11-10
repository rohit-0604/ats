# Scenario intent and deterministic contract binding

2026-11-10, additive `intent_binding_v1` profile after recovered local checkpoint
`3878cac5f0630ab94570b46051fe626a25391491`. This is a bounded application profile,
not a universal test language, runner, new graph, database or provider subsystem.

The two preserved [first](REALWORLD_SCENARIO_ACTUAL_RESULT.md) and
[second](REALWORLD_SCENARIO_REVISION_RESULT.md) responses show both mechanical errors
and substantive omissions. Flat/dotted payload envelopes, literal usernames, capture
metadata and session aliases are mechanical responsibilities. Missing B authentication,
missing selected controls, empty manual design and wrong dependency order are test
design failures; the compiler must reject them. Neither sample establishes model
incapability. Prompt influence is a hypothesis; no controlled causal comparison exists.

The simpler alternative was to add schema defaults/examples to the structured-step
prompt. That could reduce missing `saves` errors but still makes the model invent
payload, identity and response-path mechanics. Instead, retain the existing structured
contracts as the compiler target and use one small reference-only input profile.
Reject this approach if independent source review or adversarial tests demonstrate
that binding changes a scenario's approved meaning, or if a new application requires
unsupported contracts. Do not infer those contracts from model output.

The [implementation](../app/core/scenario_intent.py) accepts purpose, requirement and
criterion identities, case type, evidence type, preconditions, dependency keys and
approved request/oracle/manual references. Request references explicitly identify the
actor, session relationship, resource and captures in the supplied catalog. The model
cannot supply raw endpoints, payloads, credentials, selectors, status/check overrides,
dispositions or authority fields. Positive/negative/boundary/manual types exist; the
current selected campaign permits no new unselected boundary cases.

[Reviewed grounding](realworld/scenario-intent-20261110/grounding.json) retains the
previous pinned OpenAPI/Hurl/API operation contracts, fixture aliases, environment
identity, all nine M0 criteria, exact sequence-1 selection and independent obligations.
Request templates explicitly supply nested `user`/`article` envelopes, actor-specific
private-session aliases and returned `article.slug` capture. Oracle references match
the existing approved interactions exactly, including 403 and retained body/survival.
Private credential/session values are never part of this catalog or wire. These are
design contracts; no new runtime session or target was qualified.

Compilation never adds missing scenarios, reorders actions/dependencies, invents setup,
changes selection, edits an oracle or repairs wrong references. It only resolves exact
reviewed templates, copies the unchanged M0 oracle, derives the full disposition
inventory from the sealed selection, and renders stable M1 identities. The qualified
subset accepts complete approved interaction blocks; generic response paths are not
permission to interleave contradictory actions. Resource/session availability and
cleanup order reuse the existing structured validator. All changes are traceable by
raw intent, source catalog, per-binding digests and compiled proposal.

The original intent and grounding remain inside the exact selected M1 subject with a
tagged evidence profile. Review/import recompile and compare the projection, so an
edited compiled status or payload cannot retain the old intent identity. Existing
selected-scope M1 decisions, latest-subject/M0 fencing, revocation and replay behavior
remain binding. Frozen full-baseline M1 and M0-M5 contracts stay unchanged. Selected
M2 remains `SELECTED_DESIGN_M2_UNQUALIFIED`; no POM or code execution is in this task.

Manual references bind meaningful approved conceptual procedures plus explicit
unobserved navigation, browser-session and DOM prerequisites. Both UI criteria remain
selected manual designs; they are neither API coverage nor executed checks. The two
intentionally unselected criteria remain visible/deferred in a nine-row inventory.
Eight scenarios in the labelled operator example cover seven criteria because A/B
authentication is split into two scenarios. This example is not provider output and
has not been registered or approved in the actual project.

Free-text purpose/preconditions remain inert and require semantic/human review.
Reference validity cannot establish arbitrary prose correctness, practical execution,
AI quality, UI observations, defect detection or portability. An independent reviewer
also found a title/precondition boundary that could strand a provider receipt; raw
fields now align with M1 and plan errors translate to durable generation failure.

| Acceptance | Verification / limit |
| --- | --- |
| INT-01 Preserve criterion/requirement/selection/oracle | Source-backed examples and wrong-ID/403/selection tests; nine inventory rows, seven selected |
| INT-02 Bind mechanics explicitly | Exact nested envelopes, A/B session captures, slug and replacement-body fixture; dotted/flat templates and model mechanics denied |
| INT-03 Reject missing/incorrect intent | Missing selected UI, absent B auth, unknown refs, wrong operation/oracle, uncreated resources and contradictory ordering tests |
| INT-04 Manual and partial semantics | Meaningful unresolved procedures, API substitution denial, 7/9 and five-API/two-manual distinction; selected M2 still blocked |
| INT-05 Provenance/custody/replay | Original intent retained, projection tamper denial, actual fake-provider native settlement, pending M1, restart, revoke and no-lookup replay |
| INT-06 Actual quality | At most one new independently reviewed real attempt; report its raw quality separately from compilation; stop on failure |

Affected [tracker](ROADMAP.md#persistent-capability-delivery-tracker) reconciliation:
MODEL/EVAL are due for one measured proposal after offline qualification, never a
general quality claim; AUTHENV/COVERAGE/MANUAL/HITL receive scoped design/review proof;
RECOVERY/OBS/DATA retain immutable raw evidence, unknown holds and no-send replay.
Selected M2/POM/FRAMEWORK remain blocked on human review plus separately qualified
selected artifact semantics. EXEC/LAB/DIAG remain blocked on real worker/target and
defect-evidence gates. WORKFLOW/EFFICIENCY/EXT broader integration, professional HITL
UI, mature manual/data/observability lifecycles and MODEL adaptive routing remain
deferred to their existing next approved workstream/release triggers. PORT/SHOWCASE
retain deployment/publication gates. All 19 owners remain required; no CAP is removed.

FIT-01/02/06/07/08/11 receive only scoped source/contract/security/replay evidence.
FIT-03 stays OPEN: independent Codex review is not a human audit. FIT-09 receives
only the actual result if an authorized attempt occurs; FIT-04/05/10/12/14 remain
unqualified. FIT-13 requires accurate result/handoff and local link checks. Historical
full regression remains 640 tests with two unresolved failures; run focused checks only.
