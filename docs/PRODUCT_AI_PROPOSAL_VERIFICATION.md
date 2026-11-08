# Scenario and POM provider proposals in the existing product

2026-11-07, C35; parent checkpoint `9345ea4c0826acdceb5be3d2b3de587554dd9be2`.
**Implemented offline provider request preparation/response processing and integrated
dry-runs, not live AI generation.** No external model call, credential resolution,
disclosure, generated TypeScript/config execution, provisioning or CI activation.
The user's fallback applies: a durable **live-effect admission contract is absent**.
All provider sends remain unconditionally disabled. M4/M5 simulations are unchanged.

## Scope, alternatives and exact source

Reuse the actual M0/M1/M2/M2-R stores and existing product graph/thread. A bare CLI
stub would not exercise registration/recovery; the implemented alternative uses one
Groq wire adapter and immutable offline request/outcome files under the existing
operator lock. There is no provider registry, second orchestration framework, live
billing ledger, new M0-M5 schema or automatic approval. These records must never be
converted into live permits. All preexisting product cursor/checkpoint versions remain.

| Module | Change |
| --- | --- |
| [generation_contracts.py](../app/generation_contracts.py) | New versioned proposal/provider policy, scenario/POM wire, correlation, usage, outcome and cancellation records; strict unknown-field/identity/bounds validation |
| [generation_proposal.py](../app/core/generation_proposal.py) | Existing disabled API retained; Groq request preparation, bounded duplicate/depth/size-aware JSON decoding, response/usage handling and conversion to existing M1/M2 candidates |
| [product_proposals.py](../app/core/product_proposals.py) | Immutable same-project request/outcome/cancel custody, parent review tokens, replay/selection fencing, deadline and conservative simulated holds; no network/key resolver |
| [product_workflow.py](../app/core/product_workflow.py) | One additional fixed ai_proposal node; optional reference state preserves old checkpoints; registration/review still uses existing workspace/services |
| [product_cli.py](../app/product_cli.py) | Proposal, inspect and cancellation commands with explicit dry-run input; live block exit 3, failed/unknown simulation exit 2, valid pending-review candidate exit 0 |
| [test_product_ai_proposals.py](../tests/test_product_ai_proposals.py), [fixture support](../tests/provider_proposal_support.py) | Independent expectations, fake provider cases, real stores/checkpoints, actual child exit/restart and network/process/tracing-export denials |
| [provider_proposal_demo.py](../tests/provider_proposal_demo.py) | Repeatable separate-process CLI demonstration extending a project created by the exact previous checkpoint's trusted Python modules |

The Groq adapter prepares the fixed endpoint
`https://api.groq.com/openai/v1/chat/completions`, one named model, system/user messages,
JSON object output, max_completion_tokens, temperature=0, n=1 and stream=false. No
tools, SDK import, environment-key lookup, redirects, tracing exporter, retry or fallback.
Public documentation was consulted read-only: [Groq API reference](https://console.groq.com/docs/api-reference),
[OpenAI compatibility](https://console.groq.com/docs/openai), and
[JSON/structured output limitations](https://console.groq.com/docs/structured-outputs).
JSON mode does not establish schema/semantic correctness; model-specific compatibility
is not qualified by this implementation. No current model/pricing recommendation is made.
The active legacy codegen/repair prompt files and embedded defaults were inspected:
they target the old inline JSON-array/repair path and are not reused or modified here.
This new typed protocol has one canonical prompt/schema construction, with the complete
prepared wire digest retained; no legacy fallback or competing prompt override exists.
Installed metadata: Python 3.11 environment; Pydantic 2.12.5, LangGraph 1.1.1,
langgraph-checkpoint-sqlite 3.0.3, OpenAI 2.26.0, httpx 0.28.1. No installation occurred.

## Operator behavior and wire identity

Continue an existing workspace after explicit baseline approval:

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project propose-scenarios-ai --policy $policy --request-id $scenarioRequest --dry-run-response $fakeScenarioResponse
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project inspect-scenario-proposal --request-id $scenarioRequest
# review-plan uses the displayed exact digest/sequences and an explicit human decision.
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project propose-generation-ai --policy $policy --request-id $generationRequest --dry-run-response $fakePomResponse
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project inspect-file --path specs/cart.spec.ts
# review-package uses the displayed exact digest/sequences and an explicit human decision.
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project inspect-ai-proposal --request-id $generationRequest
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project cancel-ai-proposal --request-id $generationRequest
```

`$project` is the operator-selected private workspace; other variables identify explicit
files/UUIDs, not credentials. Omit --dry-run-response to exercise the **durable blocked
state**, never a live send or fixture fallback. Fake responses are explicitly labeled
offline_simulation. The policy requires provider/model/environment/deployment, opaque
secret/disclosure refs, price-record digest and integer rates/caps. A filled policy
does not prove approval, disclosure, price correctness, tokenizer bounds or availability.

Scenario wire proposes criterion IDs, keys, steps, preconditions, dispositions and an
exact copy of the criterion outcome; trusted code derives M1 scenario UUIDs. The exact
baseline is not rewritten. Automation wire proposes UTF-8 files, configurations and
scenario-bound tests/assertion spans identified by unique exact source text. Trusted
code derives UUIDs, UTF-8 byte spans, sizes/base64/digests and the unchanged M2 candidate.
The initial bounded provider profile uses one `main` test per scenario, with literal
ats.test_id annotations and helper/fixture/spec roles. Additional tests per scenario
remain possible in existing M2; provider-wire expansion is a future compatibility review,
not a restriction or removal of the product's multiple-scenario/test obligations.
No file is materialized as executable TypeScript, compiled, imported, discovered or run.

M0 effective approval is required for scenarios; fresh effective whole-plan M2-R review
is required for automation. Parent approval sequences and exact subjects are checked
again before registration. Reapproval cannot revive an old request. Requests cannot
replace a newer selected proposal through replay. A model never sends a review command.
Registration and checkpoint selection remain separate idempotent steps, not one atomic
transaction. Optional ai_request_id/last_proposal_id state is not review authority.

## Custody, budgets and recovery limits

- Fixed ai-request/outcome/cancel-UUID.json files bind project/workspace/thread/store,
  subject/approval tokens, policy, wire/response/candidate digests and UTC deadline.
  Publication uses the existing exclusive fsync/export helper under the product lock.
  At most 64 requests per workspace; cancelled/failed requests still count. Per-request
  prompt <=128 KiB, response envelope <=256 KiB, content <=128 KiB; <=64 files, <=16 KiB
  text/file, <=500 scenarios/tests, one attempt. Original M0/M2 decoders are unchanged.
- Terminal outcomes replay without parsing another provider response. A crash before
  an outcome can reprocess the same immutable fake bytes, never redispatch a live effect.
  A request saved before graph input is recovered by explicitly retrying the same UUID
  and exact files. Failed checkpoint recovery can cancel the proposal intent; it does
  not revoke human reviews or delete outcomes/evidence. Existing reviewed subjects remain.
- Fake usage retains individually known and unknown token fields; every success/failure/
  timeout has correlation. Integer price-derived costs are **estimates**; billed cost
  remains unknown. Simulated responses retain the full proposed cost hold. No-dispatch
  outcomes carry no usage/hold. This is not provider billing, resource release proof,
  project-wide spending admission, actual latency measurement or SDK enforcement.
- One attempt means **no automatic retry**, including timeout, rate limit, invalid output
  or unknown usage; no paid/free fallback or escalation. Deadline survives restart and is
  checked before/after response processing. Wall-clock/local cooperative-operator trust
  remains; live monotonic timing and cancellation/usage reconciliation are not qualified.
- Local status shows LIVE_EFFECT_ADMISSION_UNAVAILABLE, PROVIDER_DEPLOYMENT_UNQUALIFIED,
  DATA_DISCLOSURE_NOT_AUTHORIZED, LIVE_BUDGET_NOT_AUTHORIZED and LIVE_OPERATION_NOT_AUTHORIZED.
  A field, key, config flag or caller callback cannot enable dispatch. M4's executor remains
  synthetic-v1 and no synthetic grant is reused as live authority.

## Acceptance and actual verification

Scoped acceptance covers the two exact-subject tasks, review separation, strict wire
validation and negative provider/content/mapping cases; conservative known/unknown usage;
same-ID replay, cancellation, stale/reapproved parents, deadlines and old checkpoints;
explicit CLI blocked states; no external/code effects; and preservation of old contracts.

Focused command: `.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_product_ai_proposals.py' -v`.
The final focused run passed **27 tests in 61.484 s**, zero failures/errors/skips.
Earlier incremental runs passed 18 in 36.933 s and 24 in 58.728 s. No expected assertion
was weakened. The first full run executed **442 tests in 606.706 s, with one failure,
zero errors/skips**: the preexisting M4 AC-12 strict timestamp comparison received equal
parent/child stamps (37286468000000 ns). All new proposal tests passed. An isolated five-
repeat run reproduced one failure in 22.521 s, confirming it was not a clean passing gate.

A read-only clock probe measured monotonic_ns using GetTickCount64 with **0.015625 s**
resolution: 99,998/100,000 adjacent reads repeated, smallest observed positive delta
16,000,000 ns. perf_counter_ns used QueryPerformanceCounter with reported **1e-7 s**
resolution and a 200 ns minimum observed delta, no repeated adjacent reads in this probe.
[Python 3.11 time documentation](https://docs.python.org/3.11/library/time.html#time.perf_counter)
confirms this counter is system-wide on Windows since 3.10. The correction replaces only
nine cross-process witness timestamp calls in six existing test/helper files with
perf_counter_ns, keeping every strict assertGreater, process barrier, store operation and
application clock unchanged. No sleeps or assertion relaxations were added. The related
witness suite passed **25 tests in 185.074 s**, zero failures/errors/skips, including
five strict repeats of the failed M4 case plus all test_m4_authority_guards,
test_m5_feasibility and test_m5_recovery_authority methods. It used the existing unittest
loader/TestSuite/TextTestRunner with tests on sys.path; no test selection filter or
assertion was changed for the full-suite command. The initial failure remains recorded. The full command is
`.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v`;
the final rerun passed **442 tests in 1569.827 s**, zero failures/errors/skips:
all 415 prior cases plus 27 new proposal methods. This is a scoped offline regression
result in the existing environment, not a latency/performance benchmark. The earlier
415-test checkpoint remains historical; its tests are included in this current rerun. Source/test hashes were frozen for each full
run; the second freeze includes the six witness-clock corrections. Only documentation
is finalized while the final full run proceeds.

Independent fixture labels require quantities 1/2/5 -> 1999/3998/9995 cents; 0/6 retain
quantity 2 and subtotal 3998 with nonempty visible validation. Negative cases alter these
assertions, invent checkout/payment, omit criteria/mappings, forge IDs/approval fields,
malform/truncate responses, exceed caps and inject instructions into requirement content.
Auth/rate/unavailable failures, absent/partial/inconsistent usage, timeouts and crash/replay
have explicit outcomes. Independent here means separately authored expected fixtures,
not an independent reviewer attestation or model-generated test oracle.

**Important limit demonstrated by tests:** structurally valid wrong assertions or invented
scenario prose can reach pending human review. Copying an oracle and hashing bytes cannot
prove semantic fidelity. Fixture labels detect their known bad variants when separately
scored; production does not generally adjudicate arbitrary test semantics. No model
quality, prompt-injection resistance of a real model, POM runtime correctness, maintained
held-out quality score, real defect sensitivity or portability result is claimed.

Demo: `.venv/Scripts/python.exe -B tests/provider_proposal_demo.py`. The original demo
harness initially could not import app when run by filename; adding the explicit trusted
repository import path fixed the harness. No assertion or product behavior was weakened.
The successful demo created the project using the exact four product CLI/workflow/
workspace/contract modules from parent 9345ea4, then ran each new command in a fresh
current Python process. No new init/project/store/thread was created at the extension step.
It retained **all 9 original checkpoints**, original project.json and M0 database bytes.
The temporary workspace was removed; no TS files were materialized.

| Command / event | Observed result |
| --- | --- |
| Parent init/import/review-baseline | Existing project stopped at scenarios_required |
| propose-scenarios-ai with explicit fake response | plan_review_required; no inherited review |
| inspect-scenario-proposal; explicit review-plan | Five mapped scenarios inspected, then plan_reviewed |
| propose-generation-ai with explicit fake response | package_review_required, eight files/five tests |
| inspect-file; explicit review-package; fresh resume/inspect | Original 3998-cent oracle visible; package_reviewed / execution disabled |
| execute | Exit 3, disabled |
| propose-generation-ai without a fake response | Exit 3, LIVE_EFFECT_ADMISSION_UNAVAILABLE; reviewed package unchanged |

Observed project `346b212a-b9e1-4582-9ae2-989fc4296a4a`, thread
`451ff192-62e0-4a32-9666-b3a6566b3972`. Baseline
`sha256:26c8b14dc0570039a85586a60851e11ec68a4f24c7bca14b141b8d040df48e07`;
plan `sha256:85324dc4e614ba2f26838745d674e34fb205deec5f6822cdbb3d48157c61a440`;
package `sha256:31e3cda0af5602e7a4bc3d8799131a428066f23c5fe42641ebf99ddb40300cef`.
Scenario request `70663c53-5ca8-4781-ba2d-ff5b1316d2fe`; automation request
`7a0ab977-1153-4fa2-a15a-7b8aed32f472`. Model identity fixture-model-2026-11-07 and
price/disclosure/secret refs were synthetic inputs, not qualified operational records.
Each fake receipt claimed 140 input/54 output tokens; at synthetic fixture rates the
estimate is 6 micro-USD, billed cost unknown and full 1,000,000-micro-USD simulated hold
retained. **Actual external calls: zero; no real provider cost was incurred.**

## Reviewed inventory and preservation

The proposed checkpoint has **24 paths**: three changed existing Python modules,
two new proposal modules/contracts, three new trusted test/support/demo files, six
existing test/helper timestamp corrections, nine updated current Markdown authorities
and this new evidence/operator guide. Exact paths:

- app/core/generation_proposal.py
- app/core/product_workflow.py
- app/product_cli.py
- app/generation_contracts.py
- app/core/product_proposals.py
- tests/test_product_ai_proposals.py
- tests/provider_proposal_support.py
- tests/provider_proposal_demo.py
- tests/m4_process_helper.py
- tests/m5_process_helper.py
- tests/test_m4_authority_guards.py
- tests/test_m4_recovery.py
- tests/test_m5_feasibility.py
- tests/test_m5_recovery_authority.py
- AGENTS.md
- README.md
- docs/ARCHITECTURE.md
- docs/CAPABILITY_REQUIREMENTS.md
- docs/CURRENT_STATE.md
- docs/DECISIONS.md
- docs/NEXT_STEPS.md
- docs/README.md
- docs/ROADMAP.md
- docs/PRODUCT_AI_PROPOSAL_VERIFICATION.md

All **153 other prior tracked paths** remain byte-identical, including **106 unchanged
existing app/test files**, all prior goldens, M0-M5 application contracts/services,
legacy providers/prompts, dependencies, ADRs/findings and the P2 readiness report. The six
existing test/helper edits are exactly reversible clock-call substitutions; all original
415 test cases/assertions and process protocols remain, with no skipped or relaxed gate.
CAP normative requirements/acceptance, all 19 minimum/mature/dependency/deferral rows,
SC-01 and working/release gates are preserved. Only tracker evidence cells are updated.
All **669 prior document anchors** and **414 identifier tokens** remain available;
C01-C34 are retained and C35 adds only this user's bounded authorization. Scoped pattern
review finds no private keys/provider tokens/credential URLs/JWTs or runtime artifacts;
this is author review, not independent assurance or a general proof about arbitrary text.
Final checks passed: **44 Markdown files, 1,112 local links, 419 anchor references,
12 M5 decisions, 40 staged AC families, 29 O portions and 19 delivery owners**.
Source/test hashes from the final run's 14-file freeze match before staging. Staged
inventory/content hashes, normative preservation and sensitive-pattern/whitespace checks
must match these reviewed bytes before the single local checkpoint; no push. External
reference availability is not a clean-install/transport/worker qualification claim.

## Exact boundary before the first real model call

Current follow-up: [C36 model-effect verification and first-live-call gate](PRODUCT_MODEL_EFFECT_VERIFICATION.md#capability-assurance-and-first-live-call-gate)
implements additive admission/settlement mechanics and mock-only HTTP. The list below
preserves C35's original prerequisites; it is not a claim that C36 is absent or that
synthetic qualification grants authorize spending. Real sends remain disabled.

The next required implementation/approval is **not a dispatch flag**:

1. Review and approve a versioned durable live model-effect admission/settlement contract.
   Define exact project/run grants, policy identity, atomic pre-call reservation of all
   attempts/tokens/reasoning/cost, fresh M0/M2-R guards through launch commit, owner fencing,
   expiry/revocation/cancellation and durable request/recovery states. Preserve outstanding
   holds on uncertain send/usage; prove no redispatch after ambiguous completion. Decide
   compatible reuse/successor semantics explicitly; neither M4 V1 nor this offline journal
   is an operational budget authority. No parallel authority or implicit migration.
2. Qualify the one-shot transport for the exact Groq model/environment/deployment/API
   capabilities and fixed endpoint. Implement explicit zero SDK retries, bounded streaming
   reads, finite connect/read/overall deadlines, no redirect/proxy/fallback widening, safe
   failures/receipt lookup, no export/tracing and independently reviewed tests. Verify the
   actual tokenizer/context/output/reasoning limits and current conservative pricing.
3. Obtain separate operator authorization for exactly disclosed baseline/plan/prompt/schema
   bytes and provider retention/access policy, the named deployment and price record,
   opaque secret-handle resolver and credentials outside persisted state. No credential
   is provisioned or resolved here. A self-supplied disclosure UUID is not approval.
4. Approve the exact first real proposal request/input/prompt/policy identities and budget.
   Proposed starting scope: one request, one attempt, <=60 s, <=16,384 input + 8,192 output
   tokens (24,576 total), <=USD 1.00 and the byte caps above, only if reviewed token/price
   evidence makes the reservation conservative. No retry/fallback; retain unknown holds.
   Return a candidate for separate human plan/package review, with generated execution disabled.
5. Independently review live safety/admission code and the [existing proposed held-out
   quality gate](PRODUCT_PACKAGE_VERIFICATION.md#immediate-next-authorization-boundary)
   before any quality/promotion claim. Actual good/seeded-defect and type/runtime evidence
   still require the separately qualified worker and owned Lab. Hyper-V P2 remains HOLD.

## Capability and assurance reconciliation

Completed scoped portions: MODEL/EXT typed single-provider protocol and failures;
WORKFLOW/HITL same-project proposal/inspection with separate review; POM/COVERAGE inert
identity/mappings; OBS/EFFICIENCY explicit simulated known/unknown usage/cost; DATA/RECOVERY
contained immutable custody and crash/replay/cancellation. No full CAP is complete.
Due next: reviewed live admission/transport/disclosure and real proposal/quality evidence.
Blocked: live calls by the five explicit gates; EXEC/AUTHENV/LAB/M3/DIAG real result proof
by worker/Lab gates. Deferred with review at next live-generation/UI scope and before
release: complete manual workflows, adaptive routing, other frameworks, source-aware
diagnosis, professional UI and operational telemetry/evaluations. PORT/SHOWCASE retain
their deployment/release/publication triggers. All [19 owners](ROADMAP.md#persistent-capability-delivery-tracker),
working-product/release gates and original acceptance remain required.

ATS-FIT 01/02/06/07/08/11/13/14 have scoped offline traceability, negative, custody/replay
and operator evidence. FIT-03 independent review remains OPEN (author review only; no
agents). FIT-04/05 clean install/maintained CI/lint/types, FIT-09/10 real quality/defect,
FIT-12 portability and full FIT-14 professional UX remain unqualified. No previously open
legacy F01-F17 finding is closed. Stop after the one verified local C35 checkpoint; no push.
