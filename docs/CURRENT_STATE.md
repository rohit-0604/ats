# Active engineering state

Updated2026-11-12. This is the compact authoritative entry point for actual status,
current development and the next acceptance test. Contracts/approvals retain their
own authorities; a registered requirement is not an implemented capability.

## Current objective and boundary

The bounded engineering reset is implemented: provider-neutral scenario routing over the existing
V2 ledger/graph, controlled two-adapter qualification, focused regression, recoverable
repository cleanup and a reviewed local checkpoint preparation. No UI redesign,
fresh inference, credential access, target/Docker mutation, application-specific
implementation, install, commit, push or deployment is authorized here.

## Implemented and demonstrated

| Capability | Verified scope / evidence |
| --- | --- |
| M0/M1/M2/M2-R | Immutable requirement/scenario/package identities and explicit subject/sequence reviews; [binding contracts](README.md#binding-contracts) |
| Real API lifecycle | One owned RealWorld package,6pass/0fail/0skip/0not-run,13historical requests;5API criteria passed,2manual/UI HOLD,2deferred. [Actual result](realworld/api-execution-20261111/ACTUAL_RESULT.md) |
| Diagnosis/repair | One33-request seeded batch; application/automation/environment causes distinguished; one-field repair passes correct build and still detects defective build. [Actual result](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md) |
| Operator console | Connected persistent inspection, search/filter/test/criterion/control/diff/review views; read-only loopback. [Guide](OPERATOR_CONSOLE.md) |
| Model effects and routing | Existing V2 grant/reservation/launch/custody/accounting plus provider-neutral finite scenario policy, two distinct controlled adapters, per-attempt disclosure/grant and no-send replay. [Qualification](PRODUCT_MODEL_EFFECT_VERIFICATION.md#provider-neutral-routing-offline-qualification) |

Real scenario-generation attempts retain their original raw outputs and rejected
outcomes. [Cart assessment](first-call/ACTUAL_RESULT.md) found2/5authored behaviors;
[latest RealWorld intent assessment](SCENARIO_INTENT_RESULT.md) rejected a schema-valid
design. These are different tasks/prompts and not a cross-provider quality benchmark.
The working API design was operator-authored with assistance and explicitly approved.

## Architecture reality check

A=implemented and verified in the stated scope; B=contract exists, not demonstrated;
C=implementation/qualification required; D=optional technique without demonstrated need.

| Requirement | Class | Concrete evidence / missing extension |
| --- | --- | --- |
| Second unrelated application | C | [Onboarding scope](../app/core/application_scope.py) is generic; [API execution](../app/core/api_execution.py) pins the RealWorld target/profile and username/article envelopes. Add a qualified target/session/data adapter; no second app demonstrated |
| Different auth and test data | C | Alias/context contracts exist; actual API worker expects the owned Token/username/article profile. Other auth/reset/seed strategies need adapters, not core conditionals |
| Multiple test types | C | API execution demonstrated; manual/UI designs are HOLD. Browser/mobile/performance/security test profiles are not execution-qualified |
| Multiple provider policy | A, offline only | Two different controlled wire/response protocols exercise eligibility, privacy, grants, bounds, failover and replay in V2 |
| Genuine multiple providers | C | One Groq integration/consumed real attempts exist; no second real provider/tokenizer/disclosure/account qualification or live failover |
| Human/model-authored workflow | A, scoped | Operator design and preserved/rejected model proposals use the same existing review stores; no automatic approval |
| Application source unavailable | B | Requirements and scoped-observation inputs do not require source. No unrelated black-box full lifecycle is demonstrated |
| Failure diagnosis/safe repair | A, tiny corpus | Three seeded primary causes and one unchanged-oracle repair; general/mixed/held-out mechanisms remain unqualified |
| Versioned application changes | B | Versioned baseline/plan/package/build identities exist; changed-build impact selection and retest workflow remain unproven |
| CI-driven execution | C | Local SQLite/graph restart is demonstrated; clean install, CI secrets/runner/target isolation and CI execution are unqualified |
| LiteLLM/learned selector/knowledge graph | D | No current need for a new orchestration/retrieval system. A library still requires exact ATS per-attempt authority/accounting integration |

## Critical security and release blockers

Rechecked source: generated legacy execution inherits host environment
([evaluator](../app/core/evaluator_engine.py#L106),F02); generated filenames reach
filesystem writes without containment (F03); legacy feedback has wildcard CORS and
unsafe HTML rendering ([HITL](../app/hitl/hitl_manager.py#L44),F11); legacy repair can
weaken oracles (F01). These remain open and outside the supported console/routing
entry points. Source inspection does not establish remote exploitability.

The current console is loopback/read-only with origin/session/path/method/CSP checks;
it is not authenticated hosting or a hostile same-user isolation boundary. The new
routing path has no native transport, credential lookup or SDK retry. A timeout,
post-dispatch429, malformed/unknown accounting or invalid scenario never triggers
another provider. [Canonical findings](AUDIT_FINDINGS.md).

[F18](AUDIT_FINDINGS.md#f18---legacy-model-routing-bypasses-per-attempt-authority-and-can-reach-paid-fallback) additionally records legacy router retries/paid fallback outside V2 authority.

F12 also persists: `google.genai`/SQLite-checkpointer imports do not match complete
direct dependency declarations, lower bounds are not a lock, and clean install/CI
is unverified. No dependency-CVE scan or penetration test is claimed. FIT-03,
production trusted ingestion, historical640/two failures, portability, general model
quality, full accessibility and representative human usability remain open.

## Recovery and repository hygiene

HEAD `9cc814ac9d5c57def0a106934c0de924e47c3ece`; index empty. All75original project
files, four provider ledgers/holds, original reviews1/1/2, package/oracle bytes and
actual execution evidence remain. Source changes intentionally supersede their old
qualification fingerprints; original identities/evidence are retained, not rewritten
or reused as fresh execution authority.

The965-file pre-reset recovery ZIP is verified locally at
`tmp/engineering-reset-20261112/recovery-before.zip`; SHA256
`d9e7c5da1d988ceffa994bfdb556d567a5479aa2366ea146aae5218fbb9d9bc2`.
Removed86UI artifact files, including66screenshots/8,023,125bytes, from the source
tree after exact archive verification. The runtime custody catalog stays in place.
Replaced repeated active handoffs with this page and short navigation pointers.
[Cleanup/provenance](history/DOCUMENTATION_CONSOLIDATION_2026-11-07.md#2026-11-12-recoverable-consolidation).

## Single next product acceptance

Onboard a SECOND unrelated application through existing requirement/scope/evidence,
scenario generation, human review, execution and diagnosis interfaces **without
editing application-independent core modules**. Define the target/profile/auth/data
adapter contract first; stop and record any core coupling that prevents it. Do not
implement that application in this session. Source-aware analysis, browser/manual
profiles, full provider selection and all19owner obligations retain their existing
review triggers in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).

Minimum existing interfaces: onboarding/context plus `ApplicationAPIScopeV1` or
`DiscoveryScopeV1` and a session resolver; source-backed M0 criteria; scenario policy
and M1 review; reviewed package/profile; qualified execution target/data lifecycle;
M3 exact test/criterion IDs and `FailureObservationV1` for diagnosis. Current
RealWorld-specific target/envelope/reset code needs a qualified adapter seam before
this acceptance can pass. No second-app implementation is begun here.

For a second real provider, first qualify the deployment-specific adapter, tokenizer/
framing, privacy/account/free-tier evidence and one explicit per-attempt operation.
Controlled failover does not authorize or demonstrate that live integration.
