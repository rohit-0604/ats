# Durable scenario model-effect admission and offline qualification

2026-11-08, C36; parent `ed884cfdc8fec61f0e5c9ae6b309b7d5d9752142`.
The user approved bounded implementation, offline verification and one reviewed local
commit. Real provider sends, real credential resolution, disclosure, generated-code
execution, infrastructure, deployment and publication are not authorized.

## Delivered boundary and simpler alternative

One model-only `model-effect-v1` record family and one identified SQLite ledger are
attached to the existing operator workspace. The existing LangGraph `ai_proposal` node
registers its scenario candidate through the existing M1/M2-R services. Project,
thread, baseline and human plan-review authority stay in their original stores.

A direct `post()` in the C35 adapter would omit atomic project budgets, grant freshness,
uncertain-send recovery and independently reachable cancellation. Extending the M4 V1
dispatcher would violate its exact synthetic type/contract restrictions. This bounded
alternative directly imports M4 `sum_usage`, `reserve_vector`, `checked_path`, safe SQL
error mapping and `authority_guards`, with a separate explicitly versioned model record
family. No M0-M5 schema, dispatcher, worker, legacy provider or dependency is changed.

The ledger domain is **synthetic_http_qualification**. It has no operational authority,
no live billing balance and no migration of synthetic M4/M5 or C35 usage. This is the
sole model-effect ledger for the workspace; a second initialization is refused, including
an orphaned partial initialization. A future operational admission change must explicitly
define its domain, binding and accounting transition; qualification balances/grants must
not silently become real spending authority. There is no operational enable switch.

## Exact source and versioned records

| Source | Responsibility |
| --- | --- |
| [model_effect_contracts.py](../app/model_effect_contracts.py) | Strict additive V1 budget, request, grant, state, usage and allowlisted event schemas |
| [model_effects.py](../app/core/model_effects.py) | Identified SQLite custody, local operator contexts, atomic commands/audit, grant/reservation/launch/recovery/settlement and M1 registration |
| [groq_proposal_transport.py](../app/core/groq_proposal_transport.py) | One-shot bounded httpx mock-only HTTP; operational send always denies |
| [product_workflow.py](../app/core/product_workflow.py), [product_cli.py](../app/product_cli.py) | Same graph/thread, explicit prepare/grant/simulate/inspect/cancel/revoke/recover commands |
| [test_model_effects.py](../tests/test_model_effects.py), [process helper](../tests/model_effect_process_helper.py) | Separate expected outcomes, actual SQLite/process barriers, crash exits, fake HTTP bounds and denials |
| [model_effect_demo.py](../tests/model_effect_demo.py) | Separate-process continuation from exact C35 product modules/checkpoints |

`model-effects.json` pins the ledger store UUID, filesystem identity and digest of the
complete existing ProductBindingV1 (workspace/project/thread/review-store and original
store-file identities). Each open rechecks the binding and SQLite application ID,
version and rollback-journal mode. The database metadata is immutable and carries the
finite project budget, expiry and qualification domain. Initialization uses exclusive
file creation; no reset/replenishment, relocation, operational cutover or restore exists.

Each ModelRequestV1 binds one request/run UUID, the exact approved baseline digest and
approval sequence, previous selected plan input, provider/model/environment/deployment,
policy/price references, immutable prepared-wire digest, disclosure digest and one-run
reservation. A run is deliberately one request; no general job scheduler is added.
ModelGrantV1 is issued by an explicit local operator command, bound to that exact
request and disclosure, and has a unique grant UUID and expiry. A supplied grant JSON,
opaque disclosure UUID, environment variable or raw context dictionary cannot issue
authority. Local context seals are trusted-process attribution, not OS authentication.

All mutable ledger commands serialize with BEGIN IMMEDIATE and synchronous=FULL.
Command ID + exact command bytes replay the original result; changed content conflicts.
State, command result and ordered allowlisted audit event commit together. Requests,
grant content/identity, receipts, commands and events cannot be updated/deleted through
ordinary SQL. Denied mutations roll back to a savepoint before their denial is audited.
M0/M2-R rollback read guards remain held through reserve/launch commit. A baseline
revocation already committed before admission denies; a concurrent writer waits through
the launch linearization point. This is not a promise to undo a send after launch.
Backward wall-clock observations deny new admission; cancel/revoke/recover/receipt and
settlement can retain the previous audit timestamp to stop/reconcile existing work.

Project budgets bound model calls, input/output tokens, runtime and integer micro-USD;
tool, execution, generation and retry attempts are zero in this scenario-only profile.
The run cap is its immutable request reservation. `consumed + held + requested` must fit
both project and run caps. At launch the one model-call attempt becomes consumed; token,
runtime and cost reservations remain held. A cancelled reserved request is demonstrably
unsent and may release its holds. Cancellation/revocation after launch does not prove
provider stop, free billing, or permission to repeat.

## HTTP, custody and recovery semantics

Only the acknowledged original launch command can enter fake HTTP. Launch intent is
committed before transport; an ambiguous commit acknowledgment never sends. A replay
cannot obtain original-send permission. Recovery fences a committed launch with a new
owner epoch, exposes `uncertain` and retains holds. Stale-owner observations cannot
settle/release its balance. There is no automatic retry, fallback or escalation.

The fixed endpoint is `https://api.groq.com/openai/v1/chat/completions`. The prepared C35
wire binds its exact model and output cap. The mock transport client configures TLS
verification, trust_env=false, follow_redirects=false, finite connect/read/write/pool
timeouts and a separate asyncio overall deadline. HTTP streaming bounds the response
envelope to 256 KiB while the model request remains stream=false. Redirects, compression,
unsupported statuses and HTTP failures map to safe allowlisted codes without exception
text/headers. No Authorization header, key lookup, provider SDK or exporter is used.

`GroqOneShotTransport.send()` always raises LIVE_OPERATION_NOT_AUTHORIZED. Qualification
accepts exactly httpx.MockTransport, not an arbitrary transport/subclass/config document.
This proves local mock dispatch/configuration and parsing behavior, not actual TLS,
DNS, provider deadlines, provider availability, tokenizer/context/reasoning compatibility,
current prices, cancellation acknowledgment, invoice reconciliation or network isolation.
Trusted Python mock handlers/test seams are executable fixture code; they are not an
interface for untrusted models/plugins. Windows asyncio creates an internal loopback
socket pair; network-denial fixtures initialize it before denying all connects during
the fake HTTP request. No HTTP request is sent over that loopback pair.

The bounded HTTP body/code/local elapsed observation commits to `receipts` before any
model parsing or M1 registration. Validated candidate bytes and known/unknown usage
then persist before registration. A crash with a durable receipt can finish from those
same bytes without HTTP. A crash after candidate registration replays the existing
graph node; registration and checkpoint selection remain separate idempotent steps.
A crash after settlement but before graph input is recovered by explicitly repeating
`simulate-scenario-effect` with the original UUID; the transport is never repeated.

Usage is labeled synthetic_http_claim or unknown with individually nullable tokens,
total, estimate, provider correlation and response digest. A price-derived estimate is
never an invoice: billed cost stays unknown and the full cost hold remains. Missing
usage retains unknown token holds; timeout/oversize/unknown results retain conservative
holds and produce no approved plan. A valid candidate still requires explicit human
plan review. Structurally valid incorrect scenario prose may reach that review; no
general model-quality or semantic correctness claim is made.

An explicit `settle-model-effect-cost` operator command can additionally exercise known
cost settlement with ModelCostReceiptV1 **synthetic_settlement_receipt** evidence. It
must bind the exact request and a durable HTTP response digest, currency USD and an
integer cumulative cost. The receipt commits immutably with the usage update/audit;
replay is idempotent and decreasing/conflicting cost is refused. Known synthetic cost
becomes consumed and may release that cost hold. Unknown sends without a durable
response cannot use this seam to release holds. An overrun remains visible as failed
accounting and prevents additional admission. `provider_invoice` provenance is rejected;
actual billed cost remains unknown. This qualification seam cannot verify real invoices
or promote synthetic balances into operational spending authority.

Cancel/revoke/recover commands open the identified ledger directly, without the graph's
operator.lock. An in-flight fake response can still arrive and contribute usage after
cancellation; it cannot become the selected candidate. Cancellation does not revoke an
already existing human review or erase evidence.

## Reproducible operator qualification

The exact automated same-project demonstration is:

```powershell
.venv/Scripts/python.exe -B tests/model_effect_demo.py
```

It creates the fixture project using the exact parent checkpoint's product modules in
separate CLI processes, approves its baseline, then uses these new explicit commands:

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project init-model-effects --budget $syntheticBudget
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project prepare-scenario-effect --policy $syntheticPolicy --request-id $request --command-id $prepareCommand
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project grant-model-effect --request-id $request --grant-id $grant --expires-at $expiry --disclosure-digest $displayedDisclosure --command-id $grantCommand
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project simulate-scenario-effect --request-id $request --response $explicitFakeResponse
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project inspect-model-effect --request-id $request
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project resume
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project cancel-model-effect --request-id $request --command-id $cancelCommand
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project revoke-model-effect --request-id $request --command-id $revokeCommand
.venv/Scripts/python.exe -B -m app.product_cli --workspace $project settle-model-effect-cost --request-id $request --receipt $explicitSyntheticCostReceipt --command-id $settlementCommand
```

These variables describe synthetic fixture files and explicit UUIDs, never real keys.
The synthetic budget is ModelBudgetV1; policy uses the unchanged ProposalProviderPolicyV1.
Inspect displays the exact prepared wire and disclosure digest before grant issuance.
Command IDs must be reused unchanged for replay. `recover-model-effect` takes request
and command IDs; `inspect-model-effect` takes a request ID. Failed simulation returns
exit 2; valid pending-review candidate returns 0. Neither means live dispatch is enabled.

Observed final demonstration: 14 separate CLI invocations, all successful; all 11 prior
checkpoints and the exact project.json bytes preserved. Final stage plan_review_required;
one synthetic HTTP attempt, claimed 140 input/54 output tokens, billed cost unknown,
initial 1,000,000 micro-USD cost hold retained. A separate explicit synthetic receipt
then settles 6 micro-USD in the qualification balance and releases that cost hold;
actual provider billing stays unknown. Execution/live dispatch disabled, external calls 0.
Observed local HTTP elapsed time is fixture/process evidence, not provider latency.

## Acceptance and execution evidence

Focused command:
`.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_effects.py -v`.
An intermediate 29-test run passed in 45.245 seconds. Final focused/full results are
recorded below. No existing test/assertion is weakened.

An earlier focused run passed **32 tests in 157.766 seconds**, zero failures/errors/skips.
The preceding 31-test run passed in 150.300 seconds; the final addition checks unsafe
wall-clock admission denial while cancellation remains available. Only the new
model-effect modules, two product entry modules and authored tests changed; existing
M0-M5/C35 contracts and all preexisting test files are untouched.

The completed 36-test settlement run passed in 173.554 seconds; the expanded focused
run passed **37 tests in 183.811 seconds**, zero failures/errors/skips. An
isolated check of `cost_overrun_also_fences_previously_reserved_request` passed **1 test
in 4.149 seconds** after ensuring cancellation cannot hide an accounting overrun.

Full command: `.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v`.
The full run freezes all 126 app/test source/fixture files before execution and verifies
their hashes afterward. The first full run was intentionally interrupted during M4
after review identified the missing known-cost settlement path; it establishes no
passing gate. The completed final run passed **479 tests in 2848.566 seconds**, zero
failures/errors/skips: all 442 prior cases plus 37 model-effect cases. The outer process
elapsed time was 2856.023 seconds. All **126 frozen source/test/fixture hashes remained
unchanged** across this run. This is offline evidence in the existing environment,
not a clean-install, model-quality, provider-latency or operational qualification claim.

| Acceptance | Test evidence in test_model_effects.py |
| --- | --- |
| ME-01 Exact binding, singleton authority, operator seal | singleton_ledger_and_foreign_operator; no_operational_document_flag_key_or_http_transport_can_send |
| ME-02 Exact grants, expiry, disclosure, revocation | missing_forged_changed_expired_and_revoked_grants; grant_expiry_between_reservation_and_launch; request_policy_change_and_reused_grant_id |
| ME-03 Atomic project/run budgets | two_processes_race_for_last_project_budget |
| ME-04 Fresh M0 authority through launch commit | actual_m0_revocation_waits_through_launch_commit; revocation_before_launch_denies_without_send; revoked_baseline_cannot_be_reapproved |
| ME-05 Original-send-only/crash/ambiguous commit | process_crash_before_launch; process_crash_after_launch; unknown_launch_commit_acknowledgement |
| ME-06 Receipt/outcome/registration custody | response_persists_before_outcome; process_crash_after_outcome; graph_process_exit_after_registration |
| ME-07 Cancellation and fencing | inflight_cancel_and_revoke_reach_ledger_without_operator_lock; cancel_before_reservation; cancel_reserved; stale_owner_receipt |
| ME-08 Unknown usage and safe failures | timeout_and_missing_usage; missing_usage_remains_unknown; malformed_response; malformed_scenario_oracle; oversized_http_reply |
| ME-09 Idempotency and audit | replay_command_conflict; duplicate_request_after_success; ordered immutable event assertions |
| ME-10 HTTP bounds/security | GroqTransportTests plus no_operational_document_flag_key_or_http_transport_can_send |
| ME-11 Existing graph/review/compatibility | same_project_fake_http_pending_review_and_restart; exact-parent demo; unchanged complete offline suite |
| ME-12 Known cost settlement | known_synthetic_cost_settles_monotonically_and_replays; changed_or_operational_cost_receipt; unknown_send_cost_receipt; cost_overrun; cost_overrun_also_fences_previously_reserved_request |

The initial focused run executed 25 tests in 33.190 seconds: three failures and three
errors, zero skips. New fixture issues were Windows asyncio socket-pair setup under an
overbroad connect patch, two SQLite readers not closed before Windows cleanup, and a test
attempting an M0-forbidden reapproval. Fixtures were corrected to initialize the loop
before the same connect denial, explicitly close readers, and assert the original M0
INVALID_TRANSITION. Production initialization also explicitly closes its connection;
grant revocation now reports its specific denial before the accompanying cancellation.
The next 25-test run passed in 33.032 seconds. Later tests add real M0 writer/launch
ordering, grant/request conflicts, malformed oracle, oversize and additional crash cases.

## Capability, assurance and first-live-call gate

Reviewed inventory: the eight source/test paths in the source table, plus AGENTS.md
and docs/ARCHITECTURE.md, CAPABILITY_REQUIREMENTS.md, CURRENT_STATE.md, DECISIONS.md,
NEXT_STEPS.md, PRODUCT_AI_PROPOSAL_VERIFICATION.md, this guide, README.md and ROADMAP.md:
18 paths total. Dependency manifests, original contracts/ADRs, all preexisting tests,
legacy runtime/providers/prompts and P2 readiness bytes remain unchanged. Runtime
ledgers, receipts, inputs, checkpoints and verification logs are not commit inventory.

Document/security review checked 479 links, preserved all 128 prior anchors in the ten
affected Markdown files and confirmed 90 protected files byte-for-byte unchanged and
all 19 tracker owners. No new broken links, removed scoped identifiers, secret-pattern
matches or Python syntax errors were found. This is a scoped scan, not a proof against
all sensitive free text. The first whitespace check identified CRLF introduced by a
normalization step; matching the existing Git LF bytes corrected it. Final diff and
staged inventory/secret checks are required before the local checkpoint; the reviewed
checkpoint consumes the single C36 commit grant, with no subsequent task authorized.

Completed scoped portions: MODEL/EXT versioned single-provider admission and mock HTTP;
RECOVERY atomic reservations, uncertainty, process crash/replay/fencing and reachable
cancellation; DATA exact binding/disclosure subjects and secret-free records;
OBS/EFFICIENCY ordered audit and bounded known/unknown synthetic usage;
WORKFLOW/HITL existing-project M1 proposal with separate human review. No full CAP closes.

Due next: FIT-03 independent review; exact provider/model/deployment/API/tokenizer and
context/output/reasoning qualification; current conservative price evidence; explicit
data/retention/access and secret-handle/deployment authorization; a reviewed operational
domain/accounting transition and exact first-request grant. The proposed first real call
remains one attempt, <=60s, <=16,384 input + 8,192 output tokens and <=USD 1.00, conditional
on proven conservative bounds. No supplied grant/config/environment can authorize it.

Blocked: every real provider send, credential resolution and disclosure; live POM
generation, generated-code execution, M3 result/DIAG evidence, and worker/Lab gates.
Hyper-V P2 remains HOLD. Deferred: full manual workflows, adaptive routing, other
frameworks, source-aware diagnosis, professional UI and operational governance, reviewed
at the next separately approved generation/UI increment and before release. PORT and
SHOWCASE retain deployment/release/publication triggers. All 19 [tracker owners](ROADMAP.md#persistent-capability-delivery-tracker)
and working-product/release gates remain required.

ATS-FIT 01/02/06/07/08/11/13/14 receive scoped traceability, negative, process/custody and
CLI evidence. FIT-03 remains OPEN: author verification is not independent review.
FIT-04/05 clean install/CI/lint/types, FIT-09/10 model/defect quality, FIT-12 portability
and professional UX remain unqualified. No legacy F01-F17 finding is closed.

Limits: trusted single local operator; no hostile same-user/DB tamper resistance,
authenticated multiuser service, rollback/restore/copy-resistant account-wide spending,
disk/power-loss/retention qualification, real provider billing or actual TLS/egress proof.
Ledger bounds are 64 requests and 4096 events; opens refuse a database already over
64 MiB (this is not a filesystem quota). Audit/store exhaustion
fails closed; it does not establish remote cancellation. Offline contract success does
not qualify an operational deployment. Stop after the one verified local checkpoint;
no push or subsequent task is authorized.
