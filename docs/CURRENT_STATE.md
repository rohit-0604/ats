# Active engineering state

Updated2026-11-13. This is the compact authoritative entry point for actual status,
current development and the next acceptance test. Contracts/approvals retain their
own authorities; a registered requirement is not an implemented capability.

## Current objective and boundary

The current product objective is an AI-generated, human-reviewed RealWorld API
lifecycle through the existing graph/compiler/isolated runner/M3/diagnosis path.
The latest attempt did **not** complete it: Groq returned complete HTTP413
rate_limit_exceeded; the exact separately human-approved Gemini successor timed
out without response/usage. Two model attempts, zero model proposals, zero target
requests. The fresh 12-call/80,000-token allocation is CLOSED with29,449token
reservations and20,000micro-USD cost holds preserved. No renamed task or timeout
retry follows from unused allowance. [Actual product result and corrections](API_VERTICAL_SLICE.md#product-delivery-reset-real-ai-attempts).

Native routing now connects the existing typed intent catalog to the unchanged
compiler and pending M1 registration. No automatic human approval or target effect.
Exact decoded JSON witnesses and opt-in finite actor/polarity-preserving term
normalization address representation errors; original raw output and V1 assessment
history remain. Source quota preflight and the existing full30s read window are
corrected for future use; no post-timeout send validates them live. Reviewed
nonsecret local commits are authorized; no push/deployment or target mutation.

## Implemented and demonstrated

| Capability | Verified scope / evidence |
| --- | --- |
| M0/M1/M2/M2-R | Immutable requirement/scenario/package identities and explicit subject/sequence reviews; [binding contracts](README.md#binding-contracts) |
| Real API lifecycle | One owned RealWorld package,6pass/0fail/0skip/0not-run,13historical requests;5API criteria passed,2manual/UI HOLD,2deferred. [Actual result](realworld/api-execution-20261111/ACTUAL_RESULT.md) |
| Diagnosis/repair | One33-request seeded batch; application/automation/environment causes distinguished; one-field repair passes correct build and still detects defective build. [Actual result](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md) |
| Operator console | Connected persistent inspection, search/filter/test/criterion/control/diff/review views; read-only loopback. [Guide](OPERATOR_CONSOLE.md) |
| Model effects and routing | Task-aware native Groq/Gemini adapters, exact per-attempt grants/custody/accounting, finite pre-send fallback and explicit distinct quality alternative. Six actual calls; no accepted proposal, one post-send 503. Closed shared experiment and no-send replay. Earlier controlled adapters remain separate qualification evidence |
| Two application adapters | Static source-checked profiles; Token/envelopes/string slug vs Bearer/flat payloads/integer task IDs; offline fixtures only. Vikunja M0 input is inferred/pending, not approved or executed |
| Scenario context | Reviewed V2 task/profile/source-set/grounding/disclosure binding, finite local review/revocation, exact/dependency/lexical retrieval; both domains and mixed task through controlled V2 to pending M1. [Admission, frozen benchmark and limits](CONTEXT_ENGINEERING.md) |
| Domain understanding proposals | Four actual matched-case Snipe-IT/Vikunja responses, all rejected under existing schema/atom/obligation policy; source-consistent paraphrases and unsupported permission invention distinguished. Finite vocabulary/abstention/witness gaps remain N03. Frozen baseline misses 22 obligations. No general model-quality or automatic M0/M1 promotion claim |
| Legacy containment | main/config/router/controller/evaluator/repair/HITL deny import before configuration, secrets or effects. Underlying findings remain open |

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
| Second unrelated application | A offline / C runtime | [Two profiles](APPLICATION_ADAPTERS.md) share pure request/session/capture functions; no second target/generation/review/execution/M3 cycle demonstrated |
| Different auth and test data | A offline / C runtime | Source-backed auth/envelopes/resource types and lifecycle definitions qualified with mocks; actual session/reset/isolation and new package runtime remain blocked |
| Multiple test types | C | API execution demonstrated; manual/UI designs are HOLD. Browser/mobile/performance/security test profiles are not execution-qualified |
| Multiple provider policy | A, offline only | Two different controlled wire/response protocols exercise eligibility, privacy, grants, bounds, failover and replay in V2 |
| Genuine multiple providers | A bounded native / C general quality | Groq GPT-OSS 20B and Gemini 3.8 Flash return genuine public responses through distinct native protocols/counters. Six-call exploratory comparison, no accepted output; account plan operator asserted, invoice/quota/general quality unverified |
| Human/model-authored workflow | A, scoped | Operator design and preserved/rejected model proposals use the same existing review stores; no automatic approval |
| Context engineering/retrieval | A offline / C quality | Source-reference retrieval, deterministic manifests and no-send replay verified on fixtures; semantic fact recall, real tokenizer/model quality and production trust remain unqualified |
| Application source unavailable | B | Requirements and scoped-observation inputs do not require source. No unrelated black-box full lifecycle is demonstrated |
| Failure diagnosis/safe repair | A, tiny corpus | Three seeded primary causes and one unchanged-oracle repair; general/mixed/held-out mechanisms remain unqualified |
| Versioned application changes | B | Versioned baseline/plan/package/build identities exist; changed-build impact selection and retest workflow remain unproven |
| CI-driven execution | C | Local SQLite/graph restart is demonstrated; clean install, CI secrets/runner/target isolation and CI execution are unqualified |
| LiteLLM/learned selector/knowledge graph | D | No measured need for those techniques; deterministic retrieval is implemented. A library still requires exact ATS per-attempt authority/accounting integration |

## Critical security and release blockers

Legacy entry points now fail closed through [quarantine](../app/legacy_boundary.py)
before configuration or effects. Retained source still contains oracle weakening,
host execution/inherited environment, unsafe writes, review bypass and unsafe HTML
handling (F01/F02/F03/F04/F11); F18's retry/paid routing is also retained and disabled.
Containment does not fix those implementations or establish hostile same-user security.

The current console is loopback/read-only with origin/session/path/method/CSP checks;
it is not authenticated hosting or a hostile same-user isolation boundary. Controlled
routing has no native transport or credential lookup. The additive native domain
path requires the existing separate authority/grant boundary and has no SDK retry. A timeout,
post-dispatch429, malformed/unknown accounting or invalid scenario never triggers
another provider. [Canonical findings](AUDIT_FINDINGS.md).

[F18](AUDIT_FINDINGS.md#f18---legacy-model-routing-bypasses-per-attempt-authority-and-can-reach-paid-fallback) additionally records legacy router retries/paid fallback outside V2 authority.

F12 also persists: `google.genai`/SQLite-checkpointer imports do not match complete
direct dependency declarations, lower bounds are not a lock, and clean install/CI
is unverified. No dependency-CVE scan or penetration test is claimed. FIT-03,
production trusted ingestion, historical640/two failures, portability, general model
quality, full accessibility and representative human usability remain open.

## Latest scoped verification

Product delivery checkpoint: **64 tests/571.607s:62passed, the same
two historical failures, zero errors/skips; source unchanged during that run**.
Final review retained both intent-catalog instructions, bounded policy/health input
errors and connected explicit continuation to the existing graph bookmark.
**Five targeted follow-up checks/89.704s including Python AST parsing
(81.131s unittest):0failures/errors/skips, source unchanged**. Those checks verify
the final projection/pending-M1 path, exact continuation/replay, effective30s HTTP
read budget, pre-send quota denial and invalid-policy boundaries. A final two-check quota-race/early-stop regression passed in24.265s,0failures/errors/
skips; it rechecks a lowered quota at grant/launch and a two-model chain that stops
after one qualified response. Final hashes match that latest receipt except one AST-equivalent EOF blank-line cleanup in `tests/test_product_delivery.py`; no assertion or behavior changed. The64-test
run predates these final assertions.
Closed actual-task replay:0sends/key/count requests, unchanged model-ledger hash,
0.919s. Original689files including the existing user comparison edit, historical
stores/holds and frozen corpus/extractor/assessor/contracts are unchanged. No generated
test was run on the host and no target was started or mutated.

Previous native multi-model checkpoint (dated):

Native multi-model final qualification: **84 tests in 683.750 seconds: 82 passed,
two unchanged historical failures, zero errors/skips; source fingerprints stayed
unchanged during that run**. All 19 new routing checks pass, including closure/CLI/caching/crash
recovery and compaction. Calibration remains 15/15 development outcomes (63.747 s).
Final review corrected fixture assessment origin; two targeted protocol/alternative
checks pass in 7.784 seconds, and four existing live domain receipts retain their
correct origin. Those two file hashes and the other 153 frozen files match current
source; one contract EOF formatting cleanup has an identical Python AST. No new
inference or changed model outcome follows.
Preflight was 79 tests/147.009 s with the same two failures. Actual inference: **six calls, five normal model
envelopes, one HTTP 503**, 83.755 seconds including local preparation/spacing.
Known tokens 17,113; unresolved reservation 11,490; unknown cost holds 60,000 micro-USD.
Paid spend authorized $0; provider invoice and remaining quota unverified. First
fresh no-send/key/count replay: 3.354 seconds. [Per-case metrics and assessments](../examples/model-routing/actual-comparison.public.json).
All original contracts, reviews/oracles and historical artifacts remain; original
model outputs and strict rejections are retained without repair or evaluator tuning.

Previous trial readiness: **65 tests in 116.904 seconds: 63 passed, the two unchanged
historical failures, zero errors/skips**. All six defect repros and six new native
tests pass; tested source fingerprints stayed unchanged. Frozen public-source
baseline: eight cases in 9.983 seconds, **0/1 factual claims supported, 22 missed
obligations, 44 correct/25 incorrect abstentions**, seven valid witnessed cases
and one known injection blocked. No tuning followed this measurement. Calibration
15/15 is development evidence only. [Commands, per-case metrics, hashes and limits](CONTEXT_ENGINEERING.md#first-real-domain-trial-readiness).
Packet verification records zero native requests/grants/states/receipts. Original
75 project files, four ledgers/holds and 499 historical public artifacts remain
unchanged. M0-M5/V2 grant contracts are preserved; the domain duplicate-premise
validator changes intentionally and the native-domain request type is additive.
Public documents/assets were read; no provider API, credentials or targets accessed.

Previous domain increment: **45 focused tests in 77.619 seconds: 43 passed, the two unchanged
historical failures, zero errors/skips**; all 16 new domain checks pass. Frozen
unfamiliar-domain evaluation: **15/15 expected outcomes in 14.391 seconds**, with
operator/extraction/controlled-response comparisons and no real-model claim.
Source fingerprints stayed unchanged during testing. [Exact commands, metrics,
failures, retained example and limitations](CONTEXT_ENGINEERING.md#domain-evaluation-and-actual-limitations).
Original 75 project files, four ledgers/holds and 499 historical public artifacts
are unchanged. Of 18 reset-era contract files, 17 are byte-identical; routing gains
only the additive `domain_analysis` task literal. Original M0-M5 schemas/oracles
remain unchanged. No provider/target/credential/Docker effects occurred.

Task binding: **146 focused tests in 953.295 seconds: 144 passed, the same two
historical failures, zero errors/skips**. New binding 21/21, context workflow 9/9,
M0/M1 product 31/31, routing 27/27 and native V2 10/10 passed. Source fingerprints
stayed unchanged; no actual provider/target/credential/Docker effects occurred.
[Exact command, per-group counts, failures and log fingerprints](CONTEXT_ENGINEERING.md#task-binding-verification).
No full-suite, production-security or general-model-quality claim follows.

[Dated assessment](AI_SYSTEMS_ASSESSMENT.md#measured-facts-and-code-limits): 96 focused
tests, 94 passed, the same two retained failures, zero errors/skips; 43.510 s tests /
47.210 s including bounded local load probes. No new actual model/target operations.
Its wrong-application fixture returned ready context with an unrelated source.
The fresh retained before fixture reproduces that result at `7123ea8`; current
supported admission rejects it. [Current N01 verification](CONTEXT_ENGINEERING.md#task-binding-verification)
owns the new counts, negative cases and focused compatibility limitations.

[Context qualification record](checkpoints/context-engineering-20261113.json) retains
that increment's focused command/counts, before/after retrieval metrics and provenance
example. Reference recall is not semantic fact recall or improved LLM quality;
byte bounds are not measured native tokens. No broad suite was rerun.
The unchanged pre-M2 blanket source-byte assertion conflicts with authorized later
source changes; the development harness must adjudicate/version its policy before
CI/green-suite claims. [Previous adapter counts](checkpoints/application-adapters-20261112.json)
remain dated evidence. At that checkpoint all 18 existing contracts were unchanged;
the latest domain-routing enum extension is recorded above. Original private
artifacts/ledgers remain unchanged; seven legacy bodies retain only denial guards.
The focused run also exposes an intent test expecting the former M2 blocker name;
the same failure was reproduced on the starting commit. Its assertion remains
unchanged, pending the selected-package workflow owner's compatibility review.

## Recovery and repository hygiene

The context increment started clean at `2d22b5126191eb6bc6ea64424fe660cd871a3125`;
this assessment started clean at `63d8588073dc77ac89ec1f09e944711463eb8c5c`.
The task-binding implementation started clean at `7123ea8bb7c93eaea6fc24326b6af4870203e40f`.
The domain increment started clean at `da03e674d1dc5c0b3bea5b941f8b7962996fedf4`.
This trial-readiness increment started clean at `a22a72cce848bc945f89d70b63b1c9b0f900653d`.
The native multi-model increment started clean at `cf358f8c307b921018fb8b172e4200007470c333`.
Reviewed reset baseline is LOCAL commit `e83bbe5f1fe3d30ee3df8ba321fa7cf6119c15d9`;
query `git log -2`/`git status` for the completion checkpoint. All75original project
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

## Next product acceptance and actual execution gate

The exact two-attempt task is terminal. Before another model experiment, explicitly
review its unresolved usage and fresh scope; preserve both holds and original wires.
Use current free/quota evidence, the combined request-token ceiling and the full
authorized30s read window. Do not discard criteria to fit quota. A qualified model
intent must pass unchanged actor/oracle/dependency assessment, actual human M1 and
whole-package review, exact target/runtime qualification/authorization, isolated
API execution, M3 and diagnosis. Then immediately extend the working lifecycle to
Vikunja; no intervening architecture audit. [Concrete product blockers](API_VERTICAL_SLICE.md#product-delivery-reset-real-ai-attempts).

Vikunja retains its existing scope/package/session/Bearer/integer-ID/isolation gates;
the RealWorld Node-in-target transport is not qualified for its scratch image.
Broader RAG/graphs/memory/specialization/framework/security/scale/CI requirements,
all19owners, FIT-03, N02/N03 and both historical regression conflicts remain due
at the existing delivery triggers. No new orchestration or database is justified.
