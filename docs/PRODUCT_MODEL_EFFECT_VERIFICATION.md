# Durable scenario model-effect admission and offline qualification

Current 2026-11-13: [native multi-model routing and actual experiments](#native-multi-model-routing-and-actual-experiments)
add Groq/Gemini native inference under a separately delegated, bounded V2 experiment.
Six actual calls: five model responses, one post-send HTTP 503; no accepted proposal.
The experiment is closed, all holds retained. Earlier entries below are historical.

2026-11-13 domain readiness: additive native-domain request identity reuses this V2
boundary for exact task/evidence/policy custody and assessment, with no M1 registration.
Six new native/packet tests and eight selected existing native regressions pass in
the 65-test focused run (two unrelated historical failures remain). No actual domain
provider call is qualified. The exact public draft fails input admission at 4,261 >
4,096 tokens; zero native requests/grants/states/receipts, no credential lookup.
[Actual evidence, public model research and conditional gate](CONTEXT_ENGINEERING.md#first-real-domain-trial-readiness).
All earlier experiments/results below retain their historical scope and consumed grants.

Latest2026-11-10 [intent experiment](SCENARIO_INTENT_RESULT.md): one fresh reviewed and
directly approved V2 task used existing issuer/grant/credential helper; normal provider
response, durable `INTENT_DESIGN_REJECTED`, original M1 unchanged. No retry/edits/new
approval; no-send replay verified. Prior two RealWorld holds remain plus new10000
(30000total); cart10000 unchanged. 122focused checks, no full rerun. FIT-03 OPEN.

2026-11-10 correction task: [actual second RealWorld attempt](REALWORLD_SCENARIO_REVISION_RESULT.md)
used the same sequential V2 ledger/issuer with fresh task/request/disclosure/grant.
Exactlyone response,2107input+1626completion,2936msHTTP; failed INVALID_PROPOSAL_INPUT,
no new candidate/approval/operator correction. Prior records/holds intact, fresh process
replay sends/looks up nothing; RealWorld holds20000micro-USD plus cart10000preserved.
New structured input/profile still uses exact ground/wire/token digests and original
finite caps. Token/policy/provider/ledger contracts were not changed in this slice.
105unique focused checks, no full-suite claim. Independent Codex review not human audit;
FIT-03 OPEN. Final packet fe3b4b5e...52762d consumed; no retry/anothermodeltask permission.

2026-11-10 additive task qualification/current outcome:
[RealWorld scenario result](REALWORLD_SCENARIO_ACTUAL_RESULT.md) and
[exact pre-send packet](realworld/scenarios-20261110/review-packet.json).
The original singleton native issuer/records and2048 completion cap remain unchanged.
Explicit `grounded_scenarios_v1` task records add per-request allocation/budget/review/
policy/disclosure/token/authority/grant binding with3500 completion cap. Atomic
sequential admission permits one outstanding native task, at most64allocations;
aggregate consumed/held usage persists, including prior unknown-cost holds. Unknown
sends/resource overruns fence new task allocation. Native receipt lookups now resolve
by request, including late custody. Existing command ledger/schema retained; new
variants are explicit and older readers fail closed. No new router/orchestrator.
CLI `prepare-native-scenario --grounding`, `authorize-live-model-task` and existing
one-use grant/send chain demonstrated. Automation cannot borrow the scenario grant.
68focused checks passed (10task+27native+27legacyV2+4grounding/evaluation); no new full
suite claim. Original cart call/hold preserved; existing approved RealWorld workspace
received its own explicit native task, not a replacement workspace/budget reset.
One real response was durably recorded/accounted but raw candidate failed referential
integrity. A separate operator metadata-only revision, not a native-success relabel,
is pending M1 with unchanged AI content and substantive revision required. Both holds
remain; no invoice evidence/paid fallback. FIT-03 stays OPEN. Dated evidence below
keeps its original bounds and does not authorize another task.


Latest operation, 2026-11-08: [the first real Groq scenario response](first-call/ACTUAL_RESULT.md)
was admitted through this existing V2 service and graph after explicit operator
credential-setup/one-call authorization and a narrow human-review exception. FIT-03
remains OPEN. One native attempt/receipt produced two scenarios pending M1 review;
semantic assessment covers 2/5 authored behaviors, recommending revision. No automatic
approval or additional call occurred. The secret-free launcher adds no issuer/transport
bypass or persisted-contract change. Earlier preparation/stop records below are
historical; actual call/usage/replay evidence lives with the linked result.

Current first-operation status, 2026-11-08: actual C38 HEAD is
`6a12a3e3ca559fe51b61d27be4636b917b1aa1f1`. The user's product-delivery direction
authorizes the [exact one-call packet](FIRST_REAL_SCENARIO.md), with genuine public
tokenizer data, scoped conservative framing, a separately delegated Codex security
review and pre-inference evaluation labels. These are current preparation/review
records; the C38 implementation/run narratives below are historical, including their
then-uncommitted Git state and absent assets/review. No application/contract changed
in this preparation. No actual call, baseline approval, credential configuration or
live grant was issued. The packet owns the remaining consolidated operator decision;
the first-operation invariants below remain binding. Independent agent review is not
a human audit, universal provider qualification or full FIT-03 acceptance.

## C38 one-call native boundary offline qualification

### C38 review-finding closure

2026-11-08; same unstaged C38 working diff on `558ced62cb76e462cda456f6e1aadbe316ec70f9`.
The latest user scope authorizes correction of **only four reproduced findings**, with
permanent tests and bounded offline verification. No C39, architecture phase or further
self-review cycle is initiated. No staging/commit/push, actual credential resolution,
external inference/disclosure, install, infrastructure or generated-code execution.
The original C38 implementation evidence below is historical where superseded here.

Before changes, the six external review assertions reproduced **four failures / two
passes in 6.853 s**: nested JSON credential persistence, ambient TLS key logging, lost
late receipts after recovery quota exhaustion, and lost HTTP-200 error accounting.
The passing controls covered revocation-before-launch and reasoning-overrun replay.
The generic HTTPX constructor in the original TLS probe demonstrates the dependency
behavior; the permanent regression below tests ATS's corrected native factory using
the actual HTTPX constructor and checks its verified SSLContext.

| Finding | Minimal correction | Permanent test_c38_review_fixes.py coverage |
| --- | --- | --- |
| Credential containment | Decode JSON string tokens through bounded envelope/content layers before custody, including malformed surrounding JSON, Unicode and URL representations. Raw substring matching remains an initial check. Limit depth to 8, 20000 distinct strings and 512 KiB total inspected UTF-8 bytes; unsupported work fails closed. Contamination retains only safe validated usage/status/correlation, never the raw body or its hash. | Nested scenario title cannot persist/register; malformed/nested/error/correlation variants; safe accounting retained; clean Unicode and bounded unsupported representations. |
| TLS key logging | Reject nonempty SSLKEYLOGFILE before SSL initialization/credential lookup. Build an explicit certificate/hostname-verifying CA context, require keylog_filename=None, and pass that context to the actual native HTTPX transport. Unsafe initialization has a fixed safe code and never resolves a credential. | Actual native constructor/context, no ambient key-log file, unsafe environment and unsafe context deny before lookup/HTTP. No TLS handshake/network qualification is claimed. |
| Late custody | Remove the prerequisite recovery command. The existing late receipt transaction atomically fences a launch_committed/received owner, quarantines bounded evidence and persists observed accounting using the existing receipt quota/command identity. Recovery quotas, audit limits and unknown-cost holds remain unchanged. | Exhausted recovery quota still permits late custody; receipt replay is idempotent; active owner epoch is fenced; no redispatch or candidate selection. |
| Malformed errors | Type-check error.code before lookup. Unknown/list/dict/numeric/null values map to a fixed safe code while independently validated usage and correlation survive; invalid body correlation may fall back to a valid safe header. | Malformed and unknown HTTP-200 error codes retain 321/123/444 counts and header identity; arbitrary messages are absent from custody. |

Only **seven paths** change in this follow-up: app/core/groq_proposal_transport.py,
app/core/model_effects.py, tests/test_c38_review_fixes.py, AGENTS.md,
docs/PRODUCT_MODEL_EFFECT_VERIFICATION.md, docs/CURRENT_STATE.md and docs/NEXT_STEPS.md.
The rest of the existing C38 diff is retained. Complete C38 inventory is **21 paths**
(six source, six fixture/test, nine documents); the original 20-path table below plus
the new permanent test file. All prior tests, contracts, graph/CLI integration, dependency
manifests, synthetic V1/V2 records and all 19 capability owners retain their scope.

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_c38_review_fixes.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_native_model_effect.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
.venv/Scripts/python.exe -B tests/native_model_demo.py
```

Focused results: **10 new tests in 22.173 s**, and **27 unchanged C38 tests in 77.095 s**,
zero failures/errors/skips. The initial new-test run had one harness error: the test
expected a null plan_digest, but the no-plan response omits that field. The corrected
assertions require scenarios_required, no plan_digest, and no selected plan in the
persisted cursor/workspace. No existing assertion or product bound was weakened.
The complete offline regression passed **543 tests in 805.530 s**, zero failures,
errors or skips: all 533 previous cases plus 10 permanent review-fix methods. Outer
runner elapsed **807.343 s**, exit 0. All **138 frozen source/test/fixture SHA-256
hashes remained unchanged**; exactly one complete frozen full run was performed.
The unchanged **18-process** exact-C37 demonstration passed in **31.797 s**,
exit 0 and empty stderr: all 11 prior checkpoints, exact V1 bytes and V2 qualification
rows/identity survive; the proposal remains pending M1 human review, cost hold 10000
micro-USD, and real provider requests/key lookups remain zero. Local ignored evidence
is under `tmp/c38-review-fixes-20261108T115938Z/`.

The exact working-diff audit passes for 21 paths, nine Markdown files, 499 links,
132 preserved prior anchors, 153 unchanged protected files, 14 unchanged original V1/V2
model definitions and all 19 capability owners. SHA comparison against this follow-up's
starting snapshot limits new changes to the seven paths above. The staged inventory is
empty (zero staged files to scan); the exact working inventory passes the bounded secret
pattern and Python AST checks. Original newline style and git diff --check pass.
Models_Apis.md is excluded without opening it. The audit is repeated after recording
the completed full-suite result; no staging is required or authorized. All four
findings have permanent passing regressions. **GO for this bounded code correction;
HOLD for a real request** under the existing first-operation prerequisites below.

The author correction and regression results do not satisfy FIT-03 independent review.
**HOLD for a real request:** genuine Groq tokenizer/framing and clean dependency/profile
qualification, independent human/security review, exact account/quota/pricing/data approval,
credential provisioning and explicit live deployment/grant/send authorization remain open.
The local USD 0.01 hold is not an external provider invoice cap. P2 stays HOLD; M0-M5,
legacy F01-F17 and the 19-owner tracker/release obligations are unchanged. Existing C38
CAP/FIT traceability below applies; no full capability/gate is newly closed here.

### C38 original implementation evidence

2026-11-08; uncommitted working diff on C37
`558ced62cb76e462cda456f6e1aadbe316ec70f9`. C38 authorizes implementation and
offline verification only, with **no staging, commit or push**. No real provider
request, key access/provisioning, disclosure, generated execution, install, CI activation,
infrastructure or deployment occurs. **GO for separate review of this diff; HOLD for
the first live operation.** The C37/C36 sections below retain historical evidence and
anchors; their missing-issuer/always-denied descriptions are superseded here.

### Corrections and additive native authority

Before implementation, disposable C37 fixtures reproduced a 1000 ms HTTP deadline
returning after **1672 ms** while a SQLite writer blocked cancellation observation,
and an HTTP-200 error envelope retaining a fake credential marker at the receipt
boundary. The C37 issuer, real resolver and provider-reported usage path were absent.
These are reproduced defects/gaps, separate from untested real provider behavior.

Final self-review also reproduced HTTPcore DEBUG recording an echoed fake credential
in response-header trace output before ATS filtering. Native dispatch now refuses
unsafe client logging **before lookup** (HTTPX INFO or HTTPcore DEBUG, including child
loggers), with PROVIDER_CLIENT_LOGGING_UNSAFE and full unknown-cost holds. It does
not mute/reconfigure host logging. Keep client logging configuration fixed and quiet
during the one operation; dynamic hostile host instrumentation is outside this local
process trust boundary. The initial full run was interrupted for this correction and
is not passing evidence; final qualification uses the corrected frozen source.

| Item | Implemented C38 behavior and evidence |
| --- | --- |
| Deadline/cancellation | HTTP worker, cancellation observer and reporting wait are separate. Ledger observation uses SQLite timeout=0; the HTTP event loop does no ledger work. The caller uses a monotonic deadline and at most 100 ms cleanup wait, without joining cancellation-resistant cleanup or the poller. Late sanitized evidence is quarantined by the ledger. |
| Pre-custody secret filtering | Bounded body and correlation are checked against the resolved fake/live credential before hashing or custody, including HTTP 200, errors, malformed JSON, content and Unicode/URL escaped echoes. Contamination retains only safe status/byte count/category. Exception text and arbitrary provider messages never enter evidence. |
| Native issuance | Typed native request/input proof, singleton authority/allocation, grant, usage and state variants extend V2. Explicit trusted operator issuance binds the complete subject; fixture_native_once and live_native_once remain distinct. |
| Original launch only | Existing atomic reservation/launch COMMIT consumes the attempt. Only its acknowledged original caller obtains an opaque, one-use registered process capability. Consumption precedes lookup; unknown acknowledgments/restart/replay cannot issue another capability. |
| Accounting/selection | Native mock/provider/unknown provenance is explicit. Accounting precedes eligibility; overruns persist, unknown billing remains fully held, stale/late output cannot select a candidate. Existing registration claim COMMIT and M1 human review remain binding. |

This extends **the same model-effects-v2.sqlite3 file and command/event log**, with no
new orchestrator, database, schema reset or metadata rewrite. Original V1 and V2
qualification records/types retain their bytes/meaning. Native variants are explicitly
discriminated (`admission=native_once`, native authority domain and grant permission).
One fresh ModelNativeBudgetV2 allocation is issued per store, once, for its exact
request. Qualification balances/receipts/grants never fund it. A fixture allocation
cannot be promoted, replenished or replaced by live authority. Use a separately
identified approved operational workspace for eventual live use; never reset this
fixture workspace to manufacture budget. Old C37 binaries do not understand native
variants and fail closed; no downgrade writer compatibility is claimed.

Authority binds workspace/project/thread binding, store/deployment digest, exact
request/baseline approval sequence, wire/disclosure/policy/input-proof digests,
secret reference, fixed handle, epoch 0, finite budget/expiry and review/account/data
evidence digests. The deployment digest fixes Groq/model/endpoint. Native grants bind
that authority, request/disclosure, epoch and expiry; revocation uses the existing
ledger independently of operator.lock. Assets/parent/grant are rechecked through
launch commit. Recovery fences the owner and never retries an uncertain launch.
Grant JSON, a key, graph resume or a config flag cannot issue a process capability.

A direct post or a new ledger would omit/repeat existing admission and recovery;
changing synthetic qualification metadata would misrepresent historical authority.
The additive specialization reuses those mechanisms, at the cost of explicit native
variants and one additional budget namespace inside V2. Fresh independent allocations
require their own trusted issuance, never automatic renewal. The local operator seal
is cooperative process authority, not OS authentication or hostile-database rollback
protection. Review digests record a trusted operator decision; they cannot prove a
human performed the review. FIT-03 remains open.

### Token qualification, transport and disclosure

[Pinned input qualification](../app/core/groq_input_bound.py) reads only the identified
workspace's groq-tokenizer.json (<=32 MiB) and groq-framing.json (<=16 KiB). Pins bind
the exact hashes, 40-hex revision, model and fixture/reviewed provenance. The installed
tokenizers BPE loader reads data, with padding/truncation disabled and lossless
content round-trip checks; no hub/download, auth-cache lookup, remote code or template
execution occurs. Exact two-message system/user content counts plus the reviewed
fixed/per-message framing bound are recomputed, not accepted as supplied counts.
The proof binds exact wire and framing evidence and is checked again at issuance,
reservation and launch. Fixture assets cannot qualify live issuance. The fixture
count **1214** is synthetic BPE evidence, **not a Groq token estimate**. Genuine model
assets/revision and conservative Groq framing remain unqualified and were not obtained.
If an approved genuine implementation cannot bound this payload at <=4096, admission
must fail; do not widen caps. Independent review must establish provider compatibility
and framing conservatism rather than trusting the provenance label.

The fixed future request uses openai/gpt-oss-20b and exactly
`https://api.groq.com/openai/v1/chat/completions`: one attempt, <=4096 input tokens,
<=2048 completion tokens including reasoning, <=16 KiB request, <=64 KiB envelope,
<=32 KiB content, <=30 s HTTP deadline and <=10000 micro-USD reservation. Temperature
0, n=1, stream=false, reasoning_effort=low, include_reasoning=false and JSON object mode
with local strict scenario schema/criterion validation are unchanged. No tools, model
fallback, retry, redirect, ambient proxy, compression or tracing export is enabled.
TLS verification is explicit; connect/write/pool <=5 s and read inactivity <=10 s
also respect remaining HTTP time. Fake tests verify settings, including socket denial.

HTTP elapsed time is observed truthfully, including cleanup; no overrun is clamped.
The deadline bounds the HTTP reporting wait subject to scheduling plus 100 ms cleanup,
not the whole CLI admission/accounting operation or remote computation. Pinned asset
loading precedes HTTP timing; durable reconciliation may wait for SQLite afterwards.
Native TLS/DNS/egress, OS scheduling, disk-full/power-loss behavior, provider cancellation
and external stop acknowledgment remain unqualified. Late persistence failure emits
only MODEL_LATE_RECEIPT_UNAVAILABLE; unknown holds remain conservative.

The fixed resolver handle is ATS_GROQ_FIRST_CALL_KEY. Its sole real process-environment
lookup is reachable only through a consumed live capability and one-use resolver nonce;
there is no raw-key argument, dotenv scanning or caller-selected path. No actual lookup
or live authority/grant occurred here. Fixture resolution uses fake credentials only.
Provider counts have `provider_reported` provenance, not verified billing. The declared
completion accounting includes reasoning once; a reasoning breakdown is not added again.
Missing/inconsistent usage stays unknown/overrun as appropriate; the full unknown-cost
hold cannot be released by a synthetic invoice.

Official sources were rechecked read-only on 2026-11-08:
[Groq model](https://console.groq.com/docs/model/openai/gpt-oss-20b) lists 131072 context,
65536 maximum completion and USD 0.075/0.30 per million input/output tokens;
[Groq usage type](https://github.com/groq/groq-python/blob/main/src/groq/types/completion_usage.py)
places reasoning in the completion breakdown. The bounded paid-rate estimate remains
USD 0.0009216, rounded upward to 922 micro-USD, with 10000 micro-USD held. That local
reservation is **not an external invoice cap**. [HTTPX timeout documentation](https://www.python-httpx.org/advanced/timeouts/)
distinguishes inactivity timeouts from the overall deadline. The C37 official
[rate-limit/data-handling review](#http-profile-usage-and-exact-proposed-disclosure)
remains dated public evidence, not account eligibility/quota/settings confirmation;
reconfirm all of it for the eventual operation. Free is finite, with no paid fallback.
[HTTPX logging documentation](https://www.python-httpx.org/logging/) also confirms raw
response-header DEBUG traces; the installed HTTPcore Trace fixture reproduced this
without networking or real credentials.

The [exact synthetic cart disclosure and byte table](#http-profile-usage-and-exact-proposed-disclosure)
are unchanged: unit price 1999 cents; quantities 1..5; quantity 2 subtotal 3998;
invalid 0/6 validates and retains last valid quantity/subtotal. Only the approved
synthetic baseline/IDs/source evidence/oracles, prompt, scenario schema and task data
are body inputs. Complete canonical UTF-8 wire is **5185 bytes**, SHA-256
`95b8b6bf63b888e9821b5964f2498c3764eb339b83218759b82d4df585e760ab`.
Prompt 887 bytes, user message 3615 bytes and schema 1729 bytes retain the C37 digests.
These are proposed fixture bytes, not approved live disclosure. Recompute the actual
subject and native disclosure digest with qualified pins before approval; different
project/IDs/assets/policy/prompt/schema require a fresh exact grant. No private source,
host path, thread/store identity, key or secret reference is added to the body.

### Source inventory and offline acceptance

The exact C38 inventory is 20 paths (six source, five new fixture/test, nine documents):

| Purpose | Paths |
| --- | --- |
| Source | app/core/groq_input_bound.py; app/core/groq_proposal_transport.py; app/core/model_effects.py; app/core/product_workflow.py; app/model_effect_contracts.py; app/product_cli.py |
| New verification | tests/native_model_support.py; tests/native_model_process.py; tests/native_cli_process.py; tests/native_model_demo.py; tests/test_native_model_effect.py |
| Authoritative documentation | AGENTS.md; docs/ARCHITECTURE.md; docs/CAPABILITY_REQUIREMENTS.md; docs/CURRENT_STATE.md; docs/DECISIONS.md; docs/NEXT_STEPS.md; docs/PRODUCT_MODEL_EFFECT_VERIFICATION.md; docs/README.md; docs/ROADMAP.md |

All preexisting tests/fixtures, dependency manifests, prompts, legacy provider/runtime,
M0-M5 services/contracts remain unchanged. The unrelated untracked Models_Apis.md is
excluded without opening it. No generated TypeScript is materialized/executed.

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_effects.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_effect_boundary.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_native_model_effect.py -v
.venv/Scripts/python.exe -B tests/native_model_demo.py
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
```

The unchanged C36 suite passed **37 tests in 43.561 s** and the unchanged C37 suite
**27 in 55.837 s**, zero failures/errors/skips. Final focused C38 coverage passed
**27 tests in 85.240 s**, zero failures/errors/skips. The corrected final full suite
passed **533 tests in 808.414 s**, zero failures/errors/skips: all 506 previous cases
plus 27 C38 methods. Outer runner elapsed **810.203 s**, exit 0. All **137 frozen
source/test/fixture SHA-256 hashes were unchanged**. The interrupted pre-logging-fix
run is not a passing gate. Local ignored evidence is retained in
`tmp/c38-native-20261108T064641Z/`: full-suite.log, result.json, source-hashes.json,
focused-result.json, demo.json, client-logging-probe.json and document-security-audit.json.

Observed environment: Python 3.11.9, httpx 0.28.1, httpcore 1.0.9, Pydantic 2.12.5,
tokenizers 0.22.2, LangGraph 1.1.1, SQLite checkpointer 3.0.3 and LangSmith 0.7.16.
No dependency was installed or manifest changed. tokenizers is present in this existing
environment, not a newly established direct lock/clean-install guarantee; missing assets
or loader fail closed. FIT-04 remains open before operational qualification.

The scoped final-diff audit passes: **20 paths / nine Markdown files / 499 links**,
all **132** prior anchors retained, **153** protected source/test/specification files
unchanged, all **14** original V1/V2 model class definitions unchanged and all **19**
capability owners retained. Python AST, bounded secret-pattern and whitespace checks
pass. This scan is not proof about arbitrary secret-like free text. HEAD remains the
C37 checkpoint; the index is empty. Models_Apis.md was never opened or staged.

| Acceptance | test_native_model_effect.py / process evidence |
| --- | --- |
| C38-01 Deadline and bounded cleanup | SQLite writer: HTTP observation 93 ms, end-to-end operation 1828 ms with 1.6 s contention; the blocked observer cannot stall HTTP. Resistant cleanup: original HTTP wait <=1200 ms for 1000 ms deadline, end-to-end 1313 ms; late elapsed 1406 ms retained as overrun with unknown holds, no selection. |
| C38-02 Pre-custody redaction | HTTP 200/non-200, content, correlation, malformed/escaped echoes and timeout/local/GenerationError text/code fake secret cases; contaminated bytes/digests absent from custody. |
| C38-03 Authority/lookup | Forged context/JSON, fixture-to-live, old qualification commands, singleton replacement, expiry, cancellation, replay, stale epoch and wire mismatch deny; no real-key lookup. |
| C38-04 Tokens and usage | Exact 4096 passes and 4097 fails within request-byte cap; asset mutation and tokenizer truncation fail safely; completion/reasoning overruns, revoked-baseline accounting and missing usage retain truthful holds. |
| C38-05 Transport | TLS/proxy/tracing settings, 200/500 envelope cap, content cap, partial response, redirect, timeout and safe error correlation; no retry. Unsafe HTTPcore DEBUG/HTTPX INFO configuration denies before credential lookup/HTTP without muting host logging. |
| C38-06 Actual processes | Two callers compete for one grant/reservation; M0 writer waits through launch COMMIT; both registration/revocation orders; independent inflight cancel; crashes before/after launch/capability/receipt/claim/registration. |
| C38-07 Compatibility/product | Old V2 qualification spent balance and rows stay distinct; exact-parent process demo preserves V1/V2 identity/checkpoints and pending human review. |

Early new-test runs failed on an overbroad environment mock intercepting Pydantic's
unrelated plugin setting, an end-to-end timing assertion that included admission/custody,
and a token-overflow fixture that first exceeded the byte cap. The fixtures were corrected
to guard only the fixed credential name, measure HTTP separately while asserting actual
overrun/holds, and test exact 4096/4097 tokens within 16 KiB. No preexisting assertion,
production bound or error was weakened/suppressed. Expanded 25-case verification passed
in 79.210 s, then 26 cases in 81.346 s before the logging correction and final 27-case
run. Final source/test hashes are checked around
the full regression, and documentation/inventory/security checks run on the final diff.
The documentation checker initially assumed CRLF; the actual HEAD files use LF.
Original newline style was restored and the scoped link/security/whitespace audit rerun.

The 18-process demo extracts exact C37 modules to a temporary overlay, creates an
approved synthetic cart project, then continues that same workspace/thread with native
fixture authority, exact grant, one fake credential/HTTP exchange, durable usage and M1
registration pending human review. It restarts/replays without another attempt and
denies send-native-scenario. It preserves all **11** old checkpoints, exact V1 bytes,
V2 sidecar/metadata identity and every previous qualification row. It retains **10000
micro-USD** unknown billing hold. Every CLI child rejects socket.connect and the real
credential lookup. Real provider calls, real key lookups and real grants: **zero**.
The final rerun passed in **30.531 s**, exit 0, empty stderr. This is a controlled
exact-parent continuation, not access to a user's live workspace.

### C38 independent review and first-operation gate

The implementer's review and fixtures are **not independent FIT-03 review**. A separate
human/security reviewer must inspect the exact final diff and evidence, especially:

- Native authority singleton/domain separation, complete subject/expiry/epoch binding,
  original-launch capability issuance/consumption, no bypass through old commands.
- Project/run reservations, overrun fences, unknown-cost holds, both revocation orders,
  crash/replay and late-receipt custody/registration semantics.
- Credential lookup reachability and pre-custody echo/exception filtering; fixed endpoint,
  TLS/proxy/retry/tracing settings, client logging denial and cancellation/deadline
  scope/cleanup limitations. Client logging stays quiet/fixed throughout the operation.
- Genuine tokenizer revision/hashes, exact content encoding, conservative provider framing,
  completion/reasoning interpretation and the <=4096 bound for actual approved bytes.
- Same-project continuation, unchanged oracle/requirements, M1 pending review, V1/V2/M0-M5
  preservation and truthful limitations. Reject synthetic review digests as review proof.

Before exactly one real operation, the operator must separately approve all of:

1. The reviewed C38 diff and real operational workspace/project/store/deployment/baseline
   approval subject; no fixture allocation/grant promotion or budget reset.
2. Genuine local tokenizer/framing assets and evidence, exact policy/request/prompt/schema/
   wire/native disclosure digests and the synthetic cart data; input <=4096 verified.
3. The exact Groq organization/key permissions, Free eligibility/remaining finite quota,
   openai/gpt-oss-20b availability, current rates/usage interpretation, no paid fallback,
   data retention/ZDR/location/metadata handling and USD 0.01 unknown-cost hold semantics.
4. Dedicated private credential provisioning to ATS_GROQ_FIRST_CALL_KEY under the existing
   opaque secret UUID, never pasted into source, args, JSON, logs, docs or Git. No such
   provisioning/read is authorized by C38.
5. One explicit authorize-live-model-deployment action with genuine review/account/data
   evidence and fresh finite native allocation, then grant-native-model-effect for that
   exact request/disclosure/expiry, then **one** explicit send-native-scenario action.
   Replay cannot resend; uncertain completion stays fenced/held for investigation.
6. Human M1 plan review after validation. This is not approval for live POM generation,
   generated-code execution, worker/Lab operations, publication or later calls.

Scoped CAP/FIT reconciliation is recorded in the [delivery tracker](ROADMAP.md#first-controlled-working-product-gate).
FIT-01 traceability and FIT-02 contract invariants have the scoped acceptance matrix,
preserved definitions and regression evidence above. FIT-06/07 security/adversarial and
FIT-08/11 integration/recovery have fake/process evidence only. FIT-13 uses the final
document/link/inventory audit. FIT-03 remains open; FIT-04/05 clean install/lint/types/CI,
FIT-09/10 quality/defect detection and FIT-12/14 portability/UX gain no qualification.
All 19 owners and release gates remain required; P2 is HOLD and legacy
F01-F17 remain open. No live quality, real metering, worker qualification or full CAP
completion follows from the offline tests. Stop with the working diff ready for review.

## C37 first-live-boundary offline qualification

2026-11-08; parent `008c5a71f51b0639a3b0b3178bd5d16cd09de52d`.
The latest user grant authorizes this bounded patch, offline verification and one
reviewed local commit. **HOLD for real requests.** No key access/resolution/provisioning,
external inference/disclosure, install, generated execution, CI activation, infrastructure,
deployment or push is authorized. The C36 sections below are historical implementation
evidence; this section supersedes their next-call ceilings and the five corrected behaviors.

### Scope, version transition and authority

The existing `ModelEffects` controller now supplies shared custody, arithmetic,
M0/M2-R guards and lifecycle behavior to `OperationalModelEffects` in the **same source
module**, workspace and LangGraph `ai_proposal` node. No second orchestrator or general
provider framework was added. A direct adapter post would still omit durable admission;
promoting V1's domain would turn synthetic grants/usage into real spending authority.
The small V2 specialization avoids both, at the cost of explicit record types and a
separate identified operational file. M0-M5/C35 contracts and original tests are unchanged.

| Family | Files | Authority/accounting |
| --- | --- | --- |
| V1 model-effect-v1 | model-effects.sqlite3, model-effects.json | Original synthetic_http_qualification; old records/schema retained |
| V2 model-effect-v2 | model-effects-v2.sqlite3, model-effects-v2.json | operational_model_effect_v2; fresh operator-initialized budget, exact deployment and **offline_http_only** grants |

V2 initialization uses the existing workspace lock, exclusive creation and immutable
metadata. One known V2 file/sidecar pair binds the complete workspace/project/thread/store
identity, deployment UUID/digest, exact Groq model/endpoint and opaque secret reference.
Every open checks file identity, application ID 0x41544D32, SQLite version 2 and rollback
journal mode. An existing or orphaned pair cannot be reset/replenished/rotated. V2 never
opens V1 for writing or imports its grants, receipts or balance. V1 is not live authority;
there is only one operational model-budget ledger. Deletion/copy/rollback by a hostile
same-user administrator remains outside this trusted local-process boundary.

ModelBudgetV2 caps the whole project at one call, <=4096 input/2048 completion tokens,
<=30000 ms and <=10000 micro-USD. Every run is one immutable request, with <=1 attempt
and zero tool/execution/generation/retry counts. ModelRequestV2 binds the active approved
M0 revision/approval sequence, prior selection, policy, deployment, exact wire and disclosure
digests. ModelGrantV2 is issued only through a trusted local context/explicit command;
its immutable request/disclosure identities and expiry are checked through launch commit.
Atomic BEGIN IMMEDIATE reservations use the existing M4 arithmetic/authority guards.

Launch consumes one attempt durably before the original acknowledged path reaches
mock HTTP. Replays, unknown commit acknowledgments and restart cannot obtain send
permission. A committed launch without a receipt is fenced uncertain; no automatic
redispatch, retry, fallback, balance reset or escalation exists. Cancellation/revocation
uses the ledger directly without operator.lock. V2 polls it during mocked HTTP, cancels
local waiting and retains unknown input/completion/cost holds. This is not provider stop
acknowledgment. Runtime is observed **local HTTP elapsed time**, not remote compute time.

No reviewed live-deployment issuer exists. ModelDeploymentV2 accepts only
offline_http_only / token_qualification=unqualified. Editing a flag, supplying a grant
JSON or claiming a review cannot create live permission. `send()` always denies.
The private native transport seam checks a single-use process capability in a registry
with **no issuer**, before any resolver/client construction. The resolver itself denies
CREDENTIAL_RESOLUTION_NOT_AUTHORIZED without reading environment/files. Even a forged
private capability object is refused. These are trusted-process seals, not OS authentication.

### Reproduced defects, corrections and linearization

Before source changes, `tests/model_effect_defect_probe.py` observed all five defects
against disposable C36 stores. It can repeat that historical proof by extracting the
exact parent modules into a temporary import overlay; it never runs generated code.

| Defect | Actual C36 observation | Correction and focused acceptance |
| --- | --- | --- |
| A Audit headroom | Launch consumed event 4096; cancellation then raised MODEL_LEDGER_LIMIT | Ordinary commands stop at event 3072. Up to 64 requests each have 16 dedicated successful closing-operation slots: cancel 2, revoke 2, recover 2, receipt 3, settlement 5, registration 2. Invalid/denied closing commands cannot consume this reserve; replay uses its original command ID. Tests exhaust admission and repeated cancellation, then persist receipt/usage. |
| B Registration race | Grant revocation committed; candidate still selected | An immutable `registration` command claims the exact candidate. **Its SQLite COMMIT is the selection linearization point.** Fresh M0 guards and model cancellation/revocation observations precede commit. Separate-process barriers prove both orders and post-claim crash recovery. |
| C Accounting coupled to authority | Valid 140/54 token usage and correlation became unknown after M0 revocation | Bounded envelope accounting is extracted before M0/content eligibility. Revocation blocks registration but retains available validated counts, provider correlation and response digest. |
| D Late evidence/runtime | Stale owner raised with zero stored receipts; 60001 ms became 60000 | Bounded late body goes into immutable workspace custody; an immutable receipt command quarantines its digest, owner, usage and explicit overrun. No candidate/hold release follows. Actual elapsed/token overruns persist and fence further admission. |
| E HTTP error evidence | 429 mapped to a code with no envelope/correlation evidence | Non-200 envelopes are bounded, hashed and reduced to status, strict correlation, allowlisted provider error code, byte count and completeness. Arbitrary messages/headers/exception text are discarded. Oversize errors retain only bounded sanitized evidence. |

The final sanitizer also retains validated numeric usage/reasoning fields from error
envelopes and safe alphanumeric req_ correlation IDs. A fake 429 probe showed that the
initial sanitizer dropped both; the added regression proves their custody while
arbitrary nested strings and secret sentinels remain absent from workspace bytes.

After a registration claim, a later model cancel/revoke cannot erase it: the same local
M1 registration may finish idempotently, including after a crash. A prior committed
cancel/revoke prevents the claim. Registration rechecks selection and baseline, and the
existing M1 service still enforces parent authority. The claim is never human approval;
the plan remains pending explicit review. Model ledger locks are released before M1
mutation, avoiding a new cross-store lock order. No V1 schema/table migration is needed:
claims/quarantine use existing immutable commands/events and contained byte custody.

The closing quota is finite; repeat the original command ID for replay. Already-exhausted
historical stores cannot retroactively acquire capacity and require investigation, never
a fresh balance. Disk-full/power-loss behavior is not qualified by event headroom tests.

### HTTP profile, usage and exact proposed disclosure

The closed native seam prepares httpx AsyncHTTPTransport with retries=0, TLS verification,
trust_env=false, no redirects and no ambient proxy. It shares the fake exchange/parser
with connect/write/pool 5 s, read 10 s and overall <=30 s. The exact POST endpoint is
`https://api.groq.com/openai/v1/chat/completions`. Request <=16 KiB, response envelope
<=64 KiB, content <=32 KiB, no compression, no streaming model output, tools or fallback.
No SDK, tracing/export hook, Authorization header or credential lookup is used in any
qualification request. Fake tests verify client settings and deny socket connects even
with proxy/tracing/export environment settings present. Native TLS/DNS/egress, real
credentials, provider cancellation and real deadlines remain unqualified.

The fixed candidate is **openai/gpt-oss-20b**, JSON object mode with local strict schema
and criterion/oracle checks, temperature 0, n=1, stream=false, max_completion_tokens=2048,
reasoning_effort=low and include_reasoning=false. Excluding returned reasoning does not
prove that reasoning computation/tokens are absent. Completion reservation includes any
applicable reasoning; separately reported reasoning counts are observations within that
completion count, never added twice. Their provider interpretation is **unqualified**.

Official Groq pages were rechecked read-only on 2026-11-08:

- [Model page](https://console.groq.com/docs/model/openai/gpt-oss-20b): 131072 context,
  65536 maximum output, JSON modes, published paid rates USD 0.075 input / 0.30 output
  per million tokens. The proposed 4096/2048 bounds estimate <=USD 0.0009216 before
  upward micro-USD rounding (922 micro-USD). The ledger holds the full USD 0.01 ceiling.
- [API reference](https://console.groq.com/docs/api-reference),
  [reasoning](https://console.groq.com/docs/reasoning) and
  [structured outputs](https://console.groq.com/docs/structured-outputs): JSON object
  mode requires local schema validation; GPT-OSS supports low reasoning and
  include_reasoning=false, not reasoning_format. Exact input framing and the chat
  completion/reasoning usage interpretation still need evidence before admission.
- [Rate limits](https://console.groq.com/docs/rate-limits): the public Free Plan lists
  this model at 30 RPM, 1000 RPD, 8000 TPM and 200000 TPD. Actual organization limits,
  model permission, plan and remaining quota were not inspected. Prefer a confirmed
  Free account with no paid fallback; free is finite, not guaranteed availability.
  [Provider spend limits](https://console.groq.com/docs/spend-limits) apply to paid plans.
- [Data handling](https://console.groq.com/docs/your-data): inference content is not
  retained by default, with reliability/abuse exceptions up to 30 days unless legally
  required longer. All customers may enable ZDR. Account settings were not inspected;
  usage metadata retention remains distinct from content. Operator approval must cover
  the chosen settings and provider handling before disclosure.

No tokenizer asset was installed/downloaded or invoked against Groq. A model name,
character count, arbitrary supplied token JSON or local estimate cannot establish
provider billing/context bounds. Real admission must reject this unqualified input;
separate approval must cover pinned tokenizer/framing evidence or another demonstrably
conservative bound, including reasoning. Caps must not be silently enlarged to fit.

The proposed disclosure is the existing **synthetic cart** baseline: item unit price
1999 US cents; valid integer quantities 1..5; quantity 2 subtotal 3998; invalid 0/6 shows
validation and retains the last valid quantity/subtotal. It includes synthetic project,
requirement and criterion IDs, source reference/excerpt/digest, exact expected outcomes,
the unchanged system prompt, ScenarioProposalV1 JSON schema, task=scenarios,
untrusted_plan=null and test_ids={}. It sends no real PDF, user source file, target URL,
host path, thread/store identity, secret reference or key in the HTTP body. The source
file is not separately uploaded. Exact body IDs come from the fixture baseline:
project 346b212a-b9e1-4582-9ae2-989fc4296a4a; criteria
1b9502b5-23f7-5b70-a5a3-be2e50747f9c and b46f9a8e-d81c-560b-9376-00a963ad95c5.

| Canonical UTF-8 bytes | Count | SHA-256 (without sha256: prefix) |
| --- | --- | --- |
| System prompt | 887 | df9cbe6da2f3da4a261f66b464fa050b215d2e7ca90b9a32551050fdf0aa510c |
| User message | 3615 | 4adf8091fe1093b350c2a77c3f79684052c7e1d6192756b0e0c3016f28604407 |
| Scenario schema | 1729 | a7c59aac352a6ca53b25b358a14dee4349b419865856e6716c6bd36f364a8ed7 |
| Complete wire body | 5185 | 95b8b6bf63b888e9821b5964f2498c3764eb339b83218759b82d4df585e760ab |

These are **proposed fixture bytes, not approved live disclosure**. The actual existing
project binding/active M0 digest/approval sequence must match its eventual request.
Different baseline/IDs/prompt/schema/profile require a new disclosure subject/grant.
Credential provisioning, separately authorized later, should map the approved opaque
secret UUID to a dedicated private process variable `ATS_GROQ_FIRST_CALL_KEY`; never
put the value in CLI arguments, grant JSON, Markdown, graph state, logs or commits.
No such variable was read/provisioned here; the resolver remains a hard denial.

ModelUsageV2 labels mock claims explicitly; unknown fields remain null. Raw eligible
response custody precedes accounting/outcome, which precedes registration. Available
input/completion/correlation survives invalid content, refusal, partial output, wrong
model and revoked baseline. Actual observations above bounds persist as overruns and
block more admission. Unknown billing is always held; V1 synthetic cost receipts are
rejected by V2. No real invoice verification/release capability is claimed.

### Reproduction, acceptance and results

```powershell
.venv/Scripts/python.exe -B tests/model_effect_defect_probe.py
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_effects.py -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_model_effect_boundary.py -v
.venv/Scripts/python.exe -B tests/model_effect_boundary_demo.py
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
```

The unchanged 37-case model-effect suite passed in **40.208 s**. Initial V2 coverage
passed **20 tests in 34.908 s**; expanded coverage passed **24 tests in 39.634 s**, zero
failures/errors/skips. The total/reasoning overrun-fence addition passed **25 tests in
41.460 s**. Self-review found that an inconsistent total/reasoning overrun could fit the
vector fields and lose its displayed code after cancellation; immutable settlement
results now retain an overrun fence. The first full run was deliberately interrupted
for that correction and is not passing evidence. The final expanded regression,
including unknown error-code/correlation redaction, was also interrupted for the
non-200 numeric-usage/request-ID correction above. Both partial full runs establish no
passing gate. The completed final regression passed **506 tests in 851.635 s**,
zero failures/errors/skips: all 479 prior cases plus 27 new boundary methods. The
outer runner elapsed time was 853.422 s. All **131 frozen app/test/fixture file hashes
were unchanged** across execution. The historical 479 baseline
is not a new C37 result. The historical reproduction overlay initially omitted the old
product_workflow module, causing an ImportError; extracting that exact parent module
fixed the harness and reproduced all original observations. No production assertion
or preexisting test was changed to accommodate that harness failure.

The final focused boundary run passed **27 tests in 54.191 s**, zero failures/errors/skips.
Installed versions observed for this verification: httpx 0.28.1, Pydantic 2.12.5,
LangGraph 1.1.1 and langgraph-checkpoint-sqlite 3.0.3. No dependency was installed.

| Acceptance | New test_model_effect_boundary.py evidence |
| --- | --- |
| MB-01 Headroom and finite closing quotas | headroom_denies_new_launch; cancel_quota_cannot_consume_receipt_or_settlement_headroom |
| MB-02 Both registration orders and replay | process_revocation_before/after_registration_claim; process_crashes_around_launch_receipt_and_registration |
| MB-03 Independent accounting | usage_and_correlation_survive_baseline_revocation; oversized_content_retains_usage |
| MB-04 Late custody and overruns | late_receipt_quarantine; actual_elapsed_and_token_overrun |
| MB-05 Error security/limits | sanitized_http_error_evidence; oversized_success_and_error_envelopes |
| MB-06 Budget/authority races | two_real_processes_race_for_one_v2_budget; actual_m0_revocation_waits_through_v2_launch_commit |
| MB-07 Version/identity separation | v1_v2_requests_and_grant_documents; existing_v1_grants_receipts_and_balance_survive; singleton_v2 |
| MB-08 Closed transport and credential boundary | live_sends_forged_permits; v2_fake_http_ignores_proxy_and_tracing; underpriced_or_wider_policy |
| MB-09 Conservative cancellation/cost | process_cancellation_during_mock_http; missing_usage_never_becomes_zero; no_synthetic_grant_or_cost_receipt |
| MB-10 Existing graph and human review | same_project_v2_pending_review_restart; exact-parent process demo; full regression |

The demonstration uses **16 separate CLI processes** and an exact-C36 temporary project;
it is a controlled continuation, not a claim to have accessed a user's operational
workspace. It retains all 11 previous checkpoints and exact project.json/V1 files,
then freezes V2 wire, issues an offline-only grant, reserves, commits one launch,
processes one fake response, registers M1 pending human review and restarts/replays
without another HTTP attempt. Claimed usage 140 input/54 completion tokens; billing
unknown; 10000 micro-USD held. Separate denial checks record zero resolver invocations
and no real sends. All execution remains disabled; no .ts files are executed/materialized.

The new files are [V2 tests](../tests/test_model_effect_boundary.py),
[process barriers](../tests/model_effect_boundary_process.py),
[synthetic profile](../tests/model_effect_boundary_support.py),
[demo](../tests/model_effect_boundary_demo.py) and
[historical probe](../tests/model_effect_defect_probe.py). Implementation changes stay
in [contracts](../app/model_effect_contracts.py), [existing model service](../app/core/model_effects.py),
[existing transport](../app/core/groq_proposal_transport.py),
[existing workflow](../app/core/product_workflow.py) and [CLI](../app/product_cli.py).
No original test, fixture, dependency manifest, M0-M5 service/contract or legacy
runtime/provider/prompt source was edited.

The scoped document/security audit passed for the exact 19-path inventory: nine
Markdown files, 486 links, all 125 prior anchors retained, 103 protected files unchanged,
unchanged V1 model class definitions and all 19 capability owners. Secret-pattern and
Python syntax checks passed; the untracked user Models_Apis.md was excluded without
opening it. The audit harness initially used Windows cp1252 for the Unicode roadmap;
explicit UTF-8 corrected that local checker error. The final staged inventory/hash,
secret and whitespace checks are required again immediately before the local commit.

The exact demo executes these explicit V2 CLI actions in the existing project:
init-operational-model-effects --budget/--deployment; prepare-operational-scenario
--policy/--request-id/--command-id; grant-operational-model-effect
--request-id/--grant-id/--expires-at/--disclosure-digest/--command-id;
simulate-operational-scenario --request-id/--response; inspect-operational-model-effect
--request-id; resume. cancel/revoke/recover-operational-model-effect each take the
same request and an explicit command ID. Input files use the exact V2 budget/deployment
and unchanged ProposalProviderPolicyV1 types from the synthetic profile; they contain
no key and cannot enable a real send. CLI has no live-send or real-settlement action.

### Independent review and separate first-request authorization

This patch and tests were written/reviewed by the same implementation agent. No
independent reviewer attestation exists; **FIT-03 remains OPEN**. A separate engineer
or security reviewer must inspect this exact diff, grant/credential/native transport
boundary, audit arithmetic, registration interleavings and recovery, with recorded
resolved/unresolved findings. Passing author tests cannot substitute for that review.

Before one real call, all of these remain separate explicit gates:

1. Independent review of the final checkpoint and any later live-deployment patch.
2. Exact active existing project/baseline/approval sequence and prepared wire/schema/
   policy/price digests; explicit synthetic-data disclosure and retention/ZDR approval.
3. Verified account plan, model permission, quotas, current prices and <=USD 0.01
   project/run cap; one request/attempt, no retries/fallback and expiry. No assumed free billing.
4. Conservative exact provider input/context/completion/reasoning bounds. Current
   token_qualification=unqualified must continue to deny real admission.
5. Separately authorized implementation/review of the live-deployment capability issuer
   and opaque-handle resolver, tied to the original durable launch/grant/epoch; no
   caller-provided JSON/flag unlock. This must use the same identified V2 ledger and
   conservation checks, with an explicit additive reviewed authorization record; never
   flip immutable metadata, replace/reset the budget, or promote offline-only grants.
   Provision a fresh private key only after that approval.
6. Explicit operator authorization for that one exact request and credential/data/cost
   scope. A model response never approves M1 or permits generated-code execution.

Scoped CAP portions: MODEL/EXT V2 single-provider structure; RECOVERY claim/quota/crash
custody; OBS/EFFICIENCY observed usage/overruns and retained unknown holds; DATA exact
disclosure/handle binding; WORKFLOW/HITL same-project pending review. No full capability
closes. FIT-01/02/06/07/08/11/13 receive scoped offline evidence; FIT-03 independent review,
FIT-04/05 clean install/CI/types, FIT-09/10 quality, FIT-12 portability and FIT-14 professional
UX remain open/unqualified. All 19 tracker owners, M0-M5, legacy F01-F17 and P2 HOLD remain.
Other profiles/adaptive/manual/source-aware/UI/governance stay deferred for the next approved
generation/UI increment and before release; PORT/SHOWCASE retain deployment/publication gates.

Stop after one reviewed local checkpoint/hash/status. No push or real call is authorized.

## C36 historical implementation and evidence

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

## Provider-neutral routing offline qualification

2026-11-12. New [policy records](../app/routing_contracts.py),
[V2 composition](../app/core/model_routing.py), [controlled protocols](../app/core/routing_adapters.py)
and [data-only fixture scripts](../app/core/routing_fixtures.py) implement a minimum
reusable scenario-routing path. Existing ledger transactions, review/binding guards,
usage/unknown holds, raw-response custody, cancellation/recovery and LangGraph M1
registration remain authoritative. No new database/orchestration engine.

The versioned catalog binds provider/model/deployment/protocol, task/JSON/context
capability, data class/region/no-training requirements, free-tier allowance and
finite attempt token/time/cost/byte caps. Catalog entries do not grant permission.
Each selected attempt has its own request, disclosure, review/authority digest,
unique grant ID, reservation, launch claim and original provider-output receipt.
Old metadata/rows are preserved; a provider-neutral fixture header is available for
new offline workspaces. It cannot prepare native Groq calls or become live authority.

Two distinct controlled adapters use chat `messages/choices` and messages
`system/input/content` formats with different usage fields. Both normalize accounting
without replacing original response bytes. They accept only exact MockTransport,
use fixed `.invalid` destinations and have no SDK/key/native transport. This is
**offline qualification**, not two genuine provider integrations or model quality.

Fallback advances only for known controlled pre-send unavailability/rate limits
or an ineligible catalog entry. A missing/revoked grant does not permit bypass to
another provider. Any dispatched response is terminal: successful candidate,
invalid scenario, non200/429, timeout, overrun or unknown accounting. Timeouts never
prove no-send. Unknown usage denies candidate registration; unknown billing retains
the worst-case hold. There is no quality-until-pass loop or automatic approval.

Existing exact criterion/oracle/reference validation is shared across providers.
The candidate enters the same pending M1 review through the existing graph; schema
success still does not prove semantic quality. Actual Groq/cart and RealWorld intent
responses remain preserved/rejected under their original evaluations; different
tasks/prompts prevent a fair cross-provider ranking. No fresh quality call occurred.

### Commands and exact evidence

```powershell
.venv/Scripts/python.exe -B scripts/qualify_model_routing.py --output tmp/model-routing-qualification/new-run
```

Use a new output directory. The developer harness creates only temporary synthetic
workspaces and records test log, matrix and source fingerprints under ignored tmp.
It opens no existing project/credential and starts no target/Docker operation.
[Compact retained verification/cleanup record](checkpoints/engineering-reset-20261112.json).

Product CLI adds `init-routing-qualification`, `prepare-scenario-route`,
`authorize-fixture-route`, `grant-routed-attempt`, `simulate-scenario-route`,
`inspect-scenario-route` and `cancel-scenario-route`; `--help` lists exact arguments.
Prepare/inspect never issue grants or sends. Authorize the exact fixture route budget,
then grant each eligible attempt's displayed disclosure independently. Simulation
requires an explicit bounded fixture script; it never silently switches to real HTTP.

Final qualification:27routing tests/ten controlled cases passed,0failures/errors/skips,
53.151s; frozen source unchanged. Covers primary success, two preflight failure modes,
eligible fallback, paid/privacy/capability/context/unauthorized denial, exhausted free
budget, ambiguous send,429, invalid/unknown-usage output, oracle/tool rejection,
revocation/inflight cancellation, old native hold preservation, CLI pending-M1 handoff,
real two-process race, crash/restart and no-send replay. Zero real provider/key/paid/
target/Docker effects. Original provider bytes and cost holds remain inspectable.

One affected-regression run executed176checks:175passed,0assertion failures,1error,
0skips; elapsed21105.749s. The error was `MODEL_AUTHORITY_EXPIRED` during an
unexpectedly long elapsed interval, not an assertion changed to pass. The unchanged
expiry case reran with a fresh fixture and passed in0.728s (2.069s including harness
loading). The broad run is not relabelled a clean pass and was not repeated. Historical
640/two failures remain separately open. Final27routing checks revalidated the small
subsequent routed-inspection/grant-conflict changes; existing V1/V2 core source stayed
at its recorded regression fingerprint. Logs and original results remain in ignored
local recovery artifacts, with digests in the compact record.

### Reconciliation and remaining gates

CAP-MODEL partialA1/A3 and CAP-EXT/OBS/DATA/RECOVERY receive scoped policy/denial/
custody/replay evidence. All19owners/requirements/dependencies/deferral triggers
remain; no full A1..A5 or FIT-03 closure. Controlled counters/privacy/quota are fixture
facts, not real account evidence. Callback elapsed/cap handling is not a qualified
hard native deadline; genuine adapter/tokenizer/framing, late receipt, privacy/account/
quota and exact live authority remain due before a real second-provider operation.
Held-out equal-budget scenario quality remains due at MODEL/EVAL acceptance. No
M0-M5/oracle/approval migration or original hold settlement/reset is performed.

The next product acceptance is a second unrelated application without changing
application-independent core. [Active engineering state](CURRENT_STATE.md) owns the
minimum interface list, concrete RealWorld coupling and security/release blockers.

## Product delivery native-intent integration

2026-11-13. [Current product attempt and scoped corrections](API_VERTICAL_SLICE.md#product-delivery-reset-real-ai-attempts):
`run-native-route --grounding` and `register-native-scenarios` now connect exact model
intent to the existing compiler and pending M1 graph. Domain/generic advisories remain
ineligible for scenario registration. Original native experiments below remain dated,
closed and unmodified; their no-registration result describes those tasks.

`record-native-quota` records an evidenced conservative combined-request ceiling.
`acknowledge-native-rejection` requires an exact new human decision for a complete413
rate_limit_exceeded refusal and exact distinct successor; `continue-native-rejection`
sends only that successor under fresh V2 grant/budget checks. Timeout/503/uncertainty
cannot use the exception; no hold is released. Human M1/package review and exact
target authority remain independent. The new task exhausted both attempts with413
and timeout; the12-call/80,000-token allocation is now closed, no qualifying proposal.

## Native multi-model routing and actual experiments

2026-11-13; started clean at `cf358f8c307b921018fb8b172e4200007470c333`.
The latest user request explicitly delegates configured-key resolution and genuine
public/synthetic inference: **16 requests maximum, two distinct model attempts per
reviewed task, 120,000 combined tokens, zero paid spend**. It accepts the owner's
no-billing-access assertion unless concrete evidence contradicts it. This supersedes
the previous no-send instruction for this bounded development experiment, not for
production or unrelated data. User-request digest:
`sha256:0753b2395e56dcd9cbcd02a477642338e22fdbdd45e51aeec4e888444a91f477`.
Local reviewed nonsecret commits are authorized; no push/deployment.

### Implementation and authority

[NativeRoutedEffects](../app/core/native_routing.py) reuses the existing V2 SQLite
tables, ModelOperator seal, immutable commands/events, exact grants, reserve/launch,
receipt/settlement, cancellation, closing quotas and recovery. The additive
`native_routing_v2` metadata/request/grant profile does not flip old qualification
metadata into live authority. Existing readers reject this new profile; old records,
M0-M5 contracts, native singleton/task budgets and ledgers remain unchanged. There is
one new experiment workspace using one existing-format V2 ledger across all tasks,
not a new database engine or approval/orchestration framework.

The genuine local operator records the delegated authorization, then fresh exact
request/disclosure/task-review grants. Only an acknowledged original launch issues
the existing in-process single-use transport permit. Fixture authority cannot send
live or resolve real credentials. Registration into M1 is denied. The LangGraph
stores only an optional route-digest bookmark; receipts own actual effects.

The smaller alternative, two direct SDK scripts with a model list, would duplicate
or omit authority, replay, custody and uncertain-send accounting. Small provider
adapters plus deterministic selection over the existing ledger meet the observed
requirement; a learned selector/framework/DB has no supporting evidence. Reconsider
selection weights only on independently assessed, representative per-task data.

[Provider adapters](../app/core/native_providers.py) share the existing bounded
one-shot HTTP engine through endpoint/header/credential/validation hooks. Retained
old Groq policy checks are unchanged in meaning. TLS/environment/logging checks,
fixed destinations, no redirects/proxies/SDK retries, bounded output, independent
deadline/cancellation and pre-custody credential-echo filtering remain. API keys
are loaded by a [fixed-source runtime resolver](../app/core/provider_credentials.py),
never legacy config, prompts, arguments, persistent environment writes or receipts.
Groq's two conflicting local sources require an explicit source selection; this
experiment selects `Models_Apis.md`. Gemini selects `.env`. Values were never printed.

[Public registry](../examples/model-routing/registry.public.json) separates declared
task/strength priors, official references, fresh model-discovery evidence, local
protocol/token checks and actual quality records. Expiry makes stale profiles
ineligible. The registry contains model IDs; application business logic does not.
Endpoints and protocols are fixed per qualified provider adapter. OpenRouter support
is preliminary; its tokenizer is unqualified and it made no inference calls.

### Discovery, billing and disclosure

| Provider/model | Evidence and actual eligibility |
| --- | --- |
| Groq `openai/gpt-oss-20b` | Authenticated models discovery returned active; [official model](https://console.groq.com/docs/model/openai/gpt-oss-20b) documents JSON and 131,072 context/65,536 completion limits. Free-account eligibility relies on the explicit owner assertion plus [free/developer policy](https://console.groq.com/docs/billing-faqs); no plan/billing write or contradictory evidence |
| Gemini `gemini-3.8-flash` | Authenticated discovery lists generateContent/countTokens, 1,048,576 input/65,536 output. [Official pricing](https://aistudio.google.com/docs/pricing) lists free input/output; [reasoning guide](https://aistudio.google.com/docs/whats-new-gemini-3.8?generate-content=true) supports low thinking and rejects minimal. Low was used; no paid tools |
| OpenRouter | Key metadata reports `is_free_tier=true`, zero reported prior usage; no billing mutation. Large authenticated catalog hit the conservative disclosure inspection guard, not proof of an actual key echo. No qualified native counter or inference. [Free variants](https://openrouter.ai/docs/guides/routing/model-variants/free) and [provider restrictions](https://openrouter.ai/docs/guides/routing/provider-selection) prohibit relying on paid fallback |
| Mistral/NVIDIA | Credential format available; non-billable deployment not qualified, therefore ineligible |
| Cerebras/local | No unambiguous supported credential; no Ollama/llama-server runtime found. GPU tooling alone does not qualify a local model; no install/start |

Public discovery: four metadata requests (including the guarded catalog response).
Gemini native counting: three separate, non-generating public-data preflights.
Inference: six requests. Public documents are not account quota/plan attestations.
Groq [data policy](https://console.groq.com/docs/your-data) retains exceptions; Gemini
free-tier content may improve Google products. Only explicitly reviewed public or
synthetic data was disclosed, never employer/client inputs or runtime sessions.
No billing-enabled/paid-only endpoint, upgrade or contradictory account evidence
was observed. **$0 paid spend was authorized; no invoice/actual bill is verified.**

### Task policy, fallback and efficiency

Seven task policies select deterministic work first: classification/extraction,
domain understanding, requirements/ambiguity, scenarios, code generation,
diagnosis/repair and model evaluation. Existing schema/mechanism/known-diagnosis
checks retain their roles. Models supply advisory proposals where those checks are
insufficient; generated files are inert proposals, never host execution/packages.
Only classification/domain/scenario tasks have live observations in this experiment.
The other policies/typed source-witness advisory interface are implementation scope,
not measured task quality or qualified repair/code generation.

Eligibility precedes ranking: task/JSON/privacy/free policy, fresh evidence, context,
credential availability, quota/cooldown; then operator preference, measured task
quality, documented strength prior, measured latency and stable identity. Every
candidate receives explicit rejection/selection reasons. Priors are not measured
quality. Health and quality use immutable existing ledger commands. Actual 429/auth
denials create cooldown/review holds; local six-second spacing is conservative,
not a claim about remaining account quota. No remaining-quota attestation exists.

Fault injection demonstrates a confirmed **pre-send** unavailable preferred
deployment selecting one eligible alternative. No real outage is claimed for that
fixture. Completed known-usage semantic failures may receive one explicitly enabled
distinct comparison with a new grant. Unknown sends/usage never silently retry or
hop provider. Replay, including a crash after outcome but before route publication,
reuses existing exact request IDs and performs zero new sends/key/count requests.

Groq uses the pinned data-only BPE and unchanged conservative 2,048 framing reserve
with a new experimental 12,288 input/4,096 output cap, within documented context.
This does not edit the old 4,096-token packet. Its three actual prompt counts exceed
local content counts by 102 tokens, below the reserve; three observations do not
prove universal framing. Gemini's [countTokens](https://ai.google.dev/api/rest/v1/models/countTokens)
binds the exact generation request including system instruction, with a 32-token
reserve. Counts exactly matched both successful Gemini prompt receipts. Reasoning
tokens are included once in output accounting; totals are checked independently.

The trial's quote-to-hash projection saved 21 BPE tokens on Snipe-IT but added 59 on
Vikunja. The final projection removes duplicate quote fields while retaining full
mandatory source text, atoms, selectors and observation/witness identities in host
custody. Local counts improve 2,500 -> 2,434 and 2,798 -> 2,730 respectively. This
post-trial overhead correction has contract/local-token evidence, **no live quality
claim**. Old wires/receipts remain unchanged. Deterministic-domain caching keys exact
manifest/evidence/policy/code hashes and revalidates current review/evidence before
reuse; it never caches model output as trusted memory or bypasses revocation.

### Actual results and assessment limits

[Public per-task comparison](../examples/model-routing/actual-comparison.public.json)
retains complete metrics, bounds, response digests and separately labelled review
notes. Original normal envelopes, exact wires, assessments, route decisions and
the V2 ledger remain under `tmp/multimodel-20261113/experiment`; they are not staged.

| Task | Provider | Input/output tokens (reasoning included) | HTTP ms | Original outcome |
| --- | --- | --- | --- | --- |
| Simple public classification | Groq | 2,031 / 288 | 1,312 | `ADVISORY_WITNESS_INVALID` |
| Snipe-IT permission/domain | Gemini | 2,995 / 977 | 9,030 | Domain schema/abstention rejection |
| Same Snipe-IT task | Groq | 2,581 / 382 | 1,406 | Unsupported/incomplete domain proposal |
| Vikunja rights/workflow | Gemini | 3,555 / 791 | 9,109 | Finite atom/obligation mismatch |
| Same Vikunja task | Groq | 2,959 / 554 | 1,717 | Finite atom/obligation mismatch |
| RealWorld scenario design | Gemini | Unknown; counted preflight 7,362 | 2,594 | Actual post-send HTTP 503; no alternative |

Six requests in 83.755 seconds; five model envelopes, one credential-safe HTTP error
receipt. The latter retains status, original 198-byte envelope digest/size and empty
usage, not original error text. Known usage is **17,113 tokens**; unresolved token
reservation **11,490**. All six **10,000 micro-USD cost holds** survive (60,000 total),
with no synthetic settlement into a purported real invoice. No approved candidate,
M1 registration, oracle edit, package execution or target mutation occurred.

Strict validator quality scores are zero; tokens per accepted result are undefined.
This is not evidence that all model statements are false. Same-author source review
finds source-consistent Gemini paraphrases and Groq extractive Vikunja statements,
which do not match the finite atom vocabulary; required unknowns remain missing.
Gemini's Snipe-IT uncertainty violates explicit abstention schema constraints.
Groq invents a permission name absent from the excerpt. The classification quote
matches decoded PHP, while its validator expects serialized JSON source bytes.
These representation/schema/unsupported-content causes remain separate. No model
output, labels, validator or original outcome was repaired to manufacture acceptance.
Human-independent semantic assessment/FIT-03 is still absent; latency comparisons
are exploratory matched-case observations, not a statistically significant ranking.

The genuine `close-native-experiment` CLI closed future admission at
`2026-11-13T15:58:46.921363Z`, preserving every hold. Unused budget does not authorize
another future increment. First fresh replay took 3.354 seconds with sends, key
lookups and count requests explicitly patched to fail if invoked; all stayed zero.

### Reproduction, assurance and owner reconciliation

```powershell
.venv/Scripts/python.exe -B scripts/qualify_domain_understanding.py --output tmp/multimodel-20261113/preflight-qualification
.venv/Scripts/python.exe -B scripts/run_native_benchmark.py --benchmark tmp/multimodel-20261113/experiment/benchmark.json --execute
.venv/Scripts/python.exe -B scripts/run_native_benchmark.py --benchmark tmp/multimodel-20261113/experiment/benchmark.json --replay-only
.venv/Scripts/python.exe -B scripts/qualify_domain_understanding.py --output tmp/multimodel-20261113/final-qualification
```

Preflight: 79 tests, **77 pass/two unchanged historical failures/zero errors or skips**,
147.009 seconds, unchanged fingerprints. The 15-case synthetic calibration rerun
remains development evidence. Subsequent focused checks cover CLI initialization/
authorization/closure, deterministic caching, crash recovery and final compaction.
Final frozen verification: **84 tests in 683.750 seconds, 82 passed, the same two
historical failures, zero errors/skips, all 156 source hashes unchanged**. All 19
new routing tests pass. The unchanged failures are the pre-M2 `.gitignore` byte
policy and `SELECTED_DESIGN_M2_UNQUALIFIED` vs `SELECTED_API_PACKAGE_REQUIRED`.
Calibration is 15/15 expected development dispositions, 63.747 seconds.
Final result/log SHA256:
`4a19f9577577bb10430a52b39f47a8ef3466e94703b3c5cff8c932dadaa21afe` /
`4d1d5584f06dd2d91103adb07bd5600abf3b7d31ea6bde16ad8793ac1069dd16`.
Final review then found fixture assessments using the live origin label despite
correct `mock_native` usage. The branch now derives assessment origin from the
actual fixture/live authority. Two targeted native protocol/alternative/replay
checks pass in 7.784 seconds, zero errors/skips; four original live domain receipts
retain `native_model_response`. The two changed source/test files are fingerprinted
by that follow-up; 153 other frozen hashes remain current. Staged whitespace review
also removed one extra contract EOF blank line with identical Python AST. No real call, model
input/output, original receipt or strict assessment was changed by this correction.
Verification also preserves all 23 pre-existing contract files, 75 original project
files, four historical provider ledgers/holds, 499 public artifacts and the old
packet/wire byte-for-byte. Fresh closed replay inspects all four tasks/six attempts
in 3.075 seconds with zero sends/key/count calls and the model ledger hash unchanged.
The public comparison's `source_commit` identifies the starting Git baseline;
actual inference code is pinned by the preflight source hashes. Subsequent closure,
cache/CLI corrections and compaction have final test evidence; no new live send.
Initial development failures exposed cursor identity, nested Pydantic serialization,
dict-versus-validated evidence and a shared validator's envelope-limit parameter;
all were corrected without changing assertions or model outputs. The CLI workspace
binding was also corrected and tested through genuine init/authorize/close actions.
An initial token asset inspection used the Windows default encoding; UTF-8 reading
corrected that reporting helper without changing token assets or measurements.
No repeated full multi-hour regression, dependency install or new CI/lint/type claim.

The existing import path now accepts an explicitly tagged public evidence bundle,
checking every document digest and rejecting extra/mismatched materials. This permits
one M0 review and shared V2 budget without cross-application prompt contamination.
The old single-document check and original M0 schemas/oracles are preserved. All
task/M0 reviews are genuine delegated local qualification actions, not independent
human attestations or approvals of production business requirements.

Due/completed slice: MODEL/EXT/WORKFLOW native protocols/selection and integration;
EVAL actual matched-case observations with failed outcomes; EFFICIENCY local/native
counts and deterministic cache; DATA/AUTHENV public disclosure/secret checks;
OBS/RECOVERY grants, holds, crash/replay and closure. Broader acceptance stays partial.
Blocked: the RealWorld comparison after 503, independent semantics/source-witness
representation, account quota/invoice and production trust. Next review is a fresh,
separately scoped held-out task after independent source/obligation review, not a retry
of these rejected responses. FIT-01/02/06/07/08/09/11/13 gain scoped evidence; FIT-03
remains open. FIT-04/05/10/12/14 keep clean install/CI/defect/portability/UX owners and
existing review triggers. N02/N03 and all original security findings remain open.
DIAG/COVERAGE preserve oracles and seeded-defect gates; EXEC/POM/FRAMEWORK preserve
package/worker/target gates; MANUAL/HITL preserve human adjudication/usability;
PORT/LAB/SHOWCASE preserve environment/independent ground truth/release/SC-01 triggers.
All 19 capability owners and full acceptance obligations remain; none is silently
removed, indefinitely postponed or completed by one exploratory provider response.
