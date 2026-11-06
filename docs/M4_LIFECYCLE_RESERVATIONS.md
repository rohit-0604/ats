# M4 - Lifecycle, admission and durable effect reservations

Revision **M4-SPEC-2026-11-06-v1**. Status: **APPROVED under C29; implemented offline**.
M4-D01..12 and M4-AC-01..40 were explicitly approved, including the first mandatory
real-process guard gate, which passed. [M4 verification](M4_VERIFICATION.md) owns actual
results/interfaces/limits. The original C28 scope was specification/source inspection only. No executable permit, worker or runtime migration
is delivered by this document. Full ADRs remain PROPOSED beyond approved milestone subsets.

## Starting evidence, scope and non-goals

Read [AGENTS](../AGENTS.md) and [handoff](NEXT_STEPS.md) first. On 2026-11-06, main,
origin/main and live origin/main all identify `bf0011ac9587fedb82f8df214206a76e84c4f3cf`;
the starting worktree/index were clean. Origin is `https://github.com/rohit-0604/ats.git`.
The public-repository publication was separately authorized and completed (C27).
Prior [M2-R verification](M2R_VERIFICATION.md) records 157 passing tests;
[M3 verification](M3_VERIFICATION.md) records **204 passed in 110.565 s**, zero
failures/errors/skips. These are existing evidence, not reruns in this specification task.

M4 proposes additive offline contracts, pure policy, one local operational ledger and
trusted synthetic dispatch/recovery fixtures. It establishes enforceable bookkeeping
before any external adapters are enabled. Exact M0-M3 bytes, schemas, authority rules
and literal-false fields remain unchanged. No demonstrated compatibility defect requires
reopening them. M4 can issue durable synthetic attempt correlations; that is distinct
from M5-authenticated execution evidence or execution authority.

Non-goals: generated execution/collection/builds, host-runner integration, providers,
target access/authentication/crawling, real credential resolution, new framework adapters,
UI/cloud infrastructure, dependency installation, full manual-case/selection contracts,
repair implementation, a universal workflow engine, and automatic checkpoint migration.
No existing CLI/graph/node is rerouted. C28 authorized no implementation, commit, push or deployment. C29 later authorized the
exact offline scope and one reviewed local checkpoint; no push or real execution.

| Authoritative boundary inspected | Source and consequence for M4 |
| --- | --- |
| [M0 authority](M0_CONTRACTS_V1.md#5-review-lifecycle-and-lineage) | [ReviewStore.inspect/record_review](../app/core/review_store.py) derive active approval from append-only history; superseded/revoked baselines cannot be reactivated. M0 has a project identity, not a unique store UUID. |
| [M1 plans](M1_AUTHORITY_BOUND_PLANS.md#approved-v1-records) / [M2 packages](M2_ARTIFACT_PACKAGES.md) | Frozen digests and explicit test/configuration mappings; M1/M2 assessments cannot grant approval or validate executable closure. |
| [M2-R review/races](M2R_DURABLE_REVIEW.md#fresh-effective-review-and-race-limits) | [Package review service](../app/core/package_review_service.py) recomputes structural readiness and exact baseline/parent-plan approval tokens. Its separate reads are observations, not dispatch transactions. |
| [M3 identity](M3_RESULT_RECONCILIATION.md#identity-and-attempt-correlation) | [AttemptContextV1](../app/result_contracts.py) is a supplied correlation, not issuance. Reconciliation retains synthetic/untrusted provenance and never verifies business-criterion satisfaction. |
| [Legacy lifecycle](../app/core/react_controller.py) | planner_node counts evaluation loops rather than all effects; build_graph unconditionally infers/authenticates/crawls, routes done directly to END, and owns SqliteSaver; resume_pipeline invokes saved state. None becomes the M4 control path. |
| Checkpoint replay | Installed metadata: LangGraph 1.1.1, checkpoint 4.0.1, checkpoint-sqlite 3.0.3. Installed types.py interrupt contract says resuming restarts the node. This is local source evidence, not clean-install qualification. |

Apply [ADR-02](adr/02-deterministic-lifecycle.md), [ADR-04](adr/04-isolated-execution.md),
[ADR-06](adr/06-persistence-replay.md) and findings
[F02-F04](AUDIT_FINDINGS.md#f02---generated-tests-execute-with-host-privileges-and-inherited-environment),
[F07/F08](AUDIT_FINDINGS.md#f07---lifecycle-and-budget-guards-are-incomplete),
[F13-F17](AUDIT_FINDINGS.md#f13---completion-status-can-report-success-despite-unmet-targets).
M4's disconnected subsystem does not close legacy findings.

## Consequential decisions

Each HOW below is the approved offline behavior; the alternatives expose the cost of the choice.

| ID / WHAT | WHY / HOW | Simpler alternative, trade-off and disproof trigger |
| --- | --- | --- |
| M4-D01 Separate deterministic policy from suggestions | Pure allowed_actions/transition checks select mandatory prerequisites and finalization; a model can only rank already permitted actions. Validate again at admission/launch. | Prompt-only guards are smaller but cannot enforce authority/budgets. A fixed procedural function is acceptable inside this policy; no second orchestration framework. Prove every forbidden edge denied. |
| M4-D02 One per-project lifecycle SQLite ledger | Atomically store commands, lifecycle, grants, attempts, reservations, usage and audit events, separate from frozen authority schemas and checkpoints. No ORM, queue service or new database server. | Extending M2-R would avoid a file but violates its exact schema/ownership; unifying stores requires migration without a current need. Read-only guards add contention; reconsider only after measured limits or a demonstrated lock incompatibility. |
| M4-D03 Guard authority through the launch commit | Hold real rollback-mode read transactions on both authority files, then re-read through public interfaces; commit only the lifecycle store while guards remain held. Define the exact linearization point below. | Unlocked double-reads leave a revocation race; a mutex is bypassed by existing CLIs. ATTACH/write-locking all stores adds recovery/migration coupling. Guard mechanism must pass actual-process race tests or stop implementation for a revised decision. |
| M4-D04 Issue identity from the trusted service | Persist run/attempt/effect IDs and immutable input digests with uniqueness/CAS; an imported UUID or copied checkpoint cannot create issued status. | Caller-generated IDs remain useful request IDs but are not attempt authority. IDs and local context are not cryptographic authentication; hosted/multi-user issuance needs a new boundary. |
| M4-D05 Reserve every bounded resource before launch | Atomic vector reservation against run and project caps, including composed retries/fallbacks. Unknown usage remains held; no post-call-only spending gate. | Counting completed calls misses failures and parallel overspend. Conservative upper bounds reduce utilization; a provider without a credible finite upper bound stays unavailable. |
| M4-D06 Distinguish reservation, launch intent and outcome | Persist launch_committed before calling a fake; after that boundary a crash is uncertain unless independent evidence settles it. Exact request replay never calls again. | A single started boolean is smaller but hides crash windows. No exactly-once claim: even a committed launch may never reach the effect. |
| M4-D07 Serialize simulated dispatch per project | One active dispatch slot, transactional uniqueness and monotonic owner epochs; no time-based reassignment of a launched effect. Concurrent command safety is required; throughput concurrency is deferred. | A lease scheduler adds complexity and cannot prove a target stopped. Expand only for measured independent workloads with shared-budget tests. |
| M4-D08 Make cancellation/revocation explicit races | Before launch, void safely; after launch, request stop, fence active publication, preserve observations and wait for stop/settlement evidence. Lease/deadline expiry proves nothing stopped. | Immediate cancelled/success labels conceal live work. Longer blocked/cancelling states are intentional; M5 must qualify actual process termination. |
| M4-D09 Audit is transactional, telemetry is optional | Commit minimal allowlisted event metadata with the transition; paginated cursors drive truthful progress. Never use sampled traces as authority. | Existing best-effort JSONL cannot be the ledger. No exporter/backend is needed for M4; export outage must not erase decisions. |
| M4-D10 Checkpoints carry references, not permission | New versioned envelope references ledger IDs/cursors; replay reloads ledger state and re-enters deterministic admission. Keep checkpoint files independent. | Reusing AgentState/legacy saved objects risks secrets and replayed effects. No legacy automatic resume or checkpointer-table dependency. |
| M4-D11 Keep authorization and observation separate | All M4 admissions expose execution_authorized=false and synthetic_only=true. Immutable environment/grant records exercise future checks without enabling a transport. M3 results retain their original provenance/false fields. | A ready boolean would be easy to misuse as a permit. M5 needs its own approved worker gate and explicitly versioned integration, not flipping a V1 field. |
| M4-D12 Verify offline before integration | Independent fixture expectations, real M0/M2-R stores, fake clock/usage/dispatcher, real crash and race fixtures; additive modules only. | Wiring the old graph first creates external-effect risk and obscures failures. Offline proof does not establish real cost limits, safe execution or product effectiveness. |

## Contract and identity model

New records are strict/frozen V1, unknown fields rejected, explicit nullable fields,
canonical UTF-8 JSON/digest rules consistent with existing contracts. Revalidate copies;
strict integers exclude booleans/floats. Reuse existing UUID/digest/source-key types.
Command identities are caller request UUIDs; issued identities are service-generated
UUID4s with durable unique constraints. Store identity is a distinct UUID and
policy_version is `m4-lifecycle-v1`; import cannot mint a trusted local context.

| Proposed record | Fields / invariants |
| --- | --- |
| LifecycleStoreV1 | schema_version, store_id, exact M0 ProjectRecordV1, authority_binding_id, M2-R store_id, policy_version, created_at. Deployment binding resolves explicitly selected local files; never persist secret paths or a caller SQLite URI. One authoritative lifecycle store per project/deployment. |
| RunRequestV1 | project_id, request_id, workflow, requested_stop, input_refs, budgets, environment_policy_digest/grant_id (nullable when no target-shaped action). Inputs name exact digest-bearing subjects, not mutable latest pointers. Creation returns issued run_id. |
| RunStateV1 | run_id, state_revision, phase, status, requested_stop, immutable input_refs, bound baseline/plan/package digests as available, cancel_requested, reason_codes, result_refs, resource totals, finalized_event_sequence. No editable approved flag. |
| AuthorityObservationV1 | binding/store/project identities, observed M0 project_sequence, active baseline digest and approval decision_sequence; M2-R review_sequence, exact plan and package approval sequences and stored baseline/parent tokens as applicable. Construct only from live service reads under guards; retain observed tokens in admission history. |
| EnvironmentPolicyV1 | Immutable digest-bearing project/environment/build/data-fixture identities; exact destination tuples (scheme, normalized host, port), permitted action/mutation categories, reset-policy reference, identity/tenant/role references or explicit guest, optional opaque secret-reference IDs, resource/profile policy refs. No credentials, query strings, network access or secret resolution. M4 fixtures use synthetic destinations only. |
| TargetGrantV1 / GrantDecisionV1 | Issued grant_id; exact project, environment_policy_digest, run/action scope and finite UTC expiry; append-only issue/revoke decisions with local operator attribution, request_id and expected ledger revision. Every M4 grant is offline_simulation_only=true. Imported files and M0/package approvals cannot issue grants. Missing scope/expiry denies admission. |
| BudgetPolicyV1 | Immutable local-operator-issued project cap/currency/basis revision and per-run caps, with expiry/deadline. Installation/replacement is a separate attributed CAS command; replacing a policy cannot erase consumed amounts or outstanding holds. No model-initiated increase. |
| IssuedAttemptV1 | store_id, issued run_id/attempt_id, ordinal, input_digest, exact unchanged M3 AttemptContextV1 when all three subjects exist, environment/profile/policy digests, previous_attempt_id or null. Persist before use. Pre-package model/tool effects have effect IDs, not fabricated M3 execution contexts. |
| EffectReservationV1 | effect_id, semantic_key, run_id, optional attempt_id, action, effect_class/repeat_safety, exact input_digest, retry_ordinal, owner_epoch, state, reservation vector, admission observation, launch_request_id/time, outcome/evidence refs, settlement. At most one reservation for each semantic key. |
| UsageSettlementV1 | effect_id, known usage vector, unknown dimensions, held remainder, cost basis/version and bounded receipt digest refs. Append-only refinements; cannot turn unknown into zero or release consumed capacity by editing an old row. |
| LifecycleEventV1 | store/project IDs, nullable run_id/run revision for project-wide grant/budget events, monotonic event_sequence, event kind/reason code, phase/status, effect/attempt/command correlation, authority/policy refs, budget deltas and evidence digests. UTC timestamp is descriptive, not ordering authority. |
| CheckpointEnvelopeV1 | schema_version, graph_contract_version=m4-offline-v1, store_id, project_id, run_id, observed_run_revision, last_event_sequence, pending command request_id/ref. No raw prompts, reports, credentials, assessment booleans or executable objects. |

A run may fill a previously null plan/package binding exactly once after registration
and chain validation. It cannot replace a nonnull subject, target/build or policy;
changed content needs a new run linked by predecessor_run_id. Retries keep identical
inputs; repair/regeneration is a new immutable revision/run, not a retry. An attempt is
one whole-package invocation; runner test retries remain M3 retry_index values 0..9,
never new issued attempts. New invocation gets a new attempt_id with explicit linkage.
Same input bytes do not merge independent runs or historical results.
LocalLifecycleContext is an in-process trusted operator/service context resolved from
the identified store/project, analogous to existing local review contexts; no actor flag
or JSON payload can supply it. Operator grant/budget commands and controller effect
commands are distinct APIs. This is trusted-user attribution, not hostile-caller authentication.

M3 correlation is projected byte-for-byte into existing AttemptContextV1, with its
existing canonical digest. The ledger verifies issuance separately before associating a
reconciliation with an attempt. Synthetic and untrusted imports may be reconciled, but
unissued/foreign correlations are quarantined and cannot complete an issued attempt.
Even issued synthetic evidence is still synthetic. Future trusted worker receipts must
be a separate M5 contract; do not extend M3's provenance enum implicitly.

## Lifecycle and requested-stop policy

Phase and status are separate. Phases: requirements, scenarios, package, execution,
results, finalization. Statuses: ready, running, waiting_review, blocked, cancelling,
completed, partial, failed, cancelled. The last four are terminal. Blocked/waiting are
inspectable and resumable only by a valid explicit command, never by a timeout.

M4 supports offline rehearsals of requirements_review, scenarios_review, package_review,
execution_rehearsal and historical_reconcile. Each has a fixed stop at its named boundary;
it cannot silently expand to a later stage. These are not claimed manual-case workflows
or replacements for legacy CLI modes. Pure capability/permission fixtures also exercise
source/API/log-present/absent and denied-tool cases without implementing those tools.

| Edge / action | Required conditions and result |
| --- | --- |
| create -> ready/waiting_review | Validate exact available subjects and requested boundary. Pending reviews enter waiting_review; nothing auto-approves. Historical reconciliation bypasses current execution eligibility, retaining original revisions. |
| ready -> running: reserve fake model/tool action | Action in requested workflow, explicit input/data/capability policy, finite budget; baseline approval required for scenario design and effective exact plan review for package generation. New extraction drafts need no existing baseline approval and may only reach requirements review. No target access is implied. |
| running -> waiting_review | Fake draft returned, frozen/registered exact subject exists and is linked; expose review requirement. Human reviews use existing M0/M2-R commands, never a model decision or general feedback payload. |
| waiting_review/blocked -> ready | Explicit refresh/resume CAS, re-read effective exact approval and capabilities. Rejection/revocation remains visible; changed subject requires new run. No stale admission reuse. |
| ready -> running: execution rehearsal | Full frozen triple, effective M0/M2-R reviews, exact offline grant/environment/profile, nonempty full-package inventory, budget and dispatch slot. Issue attempt, reserve, then independently revalidate at launch. M5_WORKER_REQUIRED permanently denies any real executor. |
| running -> results | Outcome/termination evidence committed for current issued attempt; accounting uses existing M3. Missing/unknown/contradictory evidence stays explicit. Evidence from another run/epoch is never promoted. |
| any nonterminal -> cancelling/blocked | Cancellation, stale authority, exhausted budget/deadline or unavailable evidence. Cancel unlaunched work; launched work requires settlement/stop acknowledgment. Blocked includes reason and next permitted operator action. |
| boundary reached -> finalization -> terminal | Atomically record one final summary/event from durable state. completed means requested deliverable exists with stated gaps, not passing tests or satisfied business assertions; partial means usable requested output has missing execution/accounting evidence; failed means no usable requested deliverable due to deterministic/infrastructure failure; cancelled requires no active or uncertain work. |

Invalid transitions are errors, including done with unmet obligations, execution before
review, automatic repair of an oracle, learned approval, or unrequested auth/crawl/build.
Terminal states cannot resume or launch; late evidence is appended separately without
rewriting the summary. A crash before finalization is recovered by re-deriving the same
summary, once; a crash is never converted to completed merely because a graph reached END.

## Admission, transaction boundaries and revocation

Storage profile: one trusted OS user, one supported local Windows filesystem, cooperating
SQLite clients and intact file identities. Existing authority stores remain read-only
to M4. Operational store uses a distinct application_id `0x41545334`, user_version=1,
exact schema validation, foreign_keys=ON, DELETE journal, synchronous=FULL,
busy_timeout=5000 ms, explicit BEGIN IMMEDIATE and parameterized SQL. Reject WAL,
unknown schemas/versions, authority/checkpoint files, aliases/hardlinks and unsafe paths.
No network/synchronized filesystem support, pooling, background retry daemon or automatic migration.

An additional file is justified by preserving existing exact store contracts while
making reservation/budget/event mutation atomic in one place. No transaction spans
network calls, stdout, checkpoint saves or artifact publication. No authority table is
copied into a new approval source. The coordinator is a small helper, not another service.

Before acquiring authority guards, a validated read-only lifecycle lookup may return an
exact existing request's historical result, even if authority has since been revoked;
it never returns a new dispatch receipt. Conflicting reuse is an error. New requests
follow the sequence below; repeat that lookup first inside the write transaction to
handle concurrent identical commands before evaluating fresh eligibility or CAS.

For both prepare/reserve and launch:

1. Validate bounded input and selected distinct file identities. Open authority files
   read-only, never immutable/nolock. Acquire actual read transactions in fixed order:
   M0, then M2-R (`BEGIN` plus a real schema read, not BEGIN alone). Verify rollback
   mode/header and identities under those guards. Hot journals return RECOVERY_REQUIRED;
   only the existing explicit authority write path may recover its own store.
2. With both guards held, call public M0 inspect and M2-R assess interfaces; compare
   exact project/subjects, active baseline and all approval/dependency tokens. Public
   readers use separate connections; if a pending writer prevents those reads, abort
   closed rather than drop a guard. No private table reinterpretation or unlocked fallback.
3. Open the lifecycle write transaction last. Check stored identity/high-water sequences,
   expected run revision, idempotent request, grant/expiry, cancellation, capabilities,
   deadline, budgets and slot. Recheck time after lock waits. Prepare records the complete
   observation; launch requires it still matches, including observed review sequences.
   An unrelated review can conservatively stale a reservation; explicit refresh may
   prepare anew without requiring unchanged approvals to be reissued.
4. Atomically persist reservation/state/budget/event, or launch_committed/event. At
   **T = successful launch transaction commit**, dispatch ownership is linearized.
   Keep authority guards through T, release them in reverse order, then invoke only the
   trusted fake. Never hold SQLite locks while calling any external effect.
5. Failure before T cannot launch. Ambiguous commit acknowledgment cannot launch either;
   query/replay the exact request to inspect history, without resending. Failure after
   T is conservatively uncertain until settled, even if the fake may never have started.

This is a proposed application of SQLite rollback locking: shared readers prevent a
writer from acquiring the exclusive lock needed to commit; BEGIN alone acquires no
read lock. [SQLite locking](https://www.sqlite.org/lockingv3.html),
[transaction rules](https://www.sqlite.org/lang_transaction.html). Multiple authority
reads are coherent for this decision only while both guards remain held. A pending
review commit may wait/fail busy; locks must be brief, each wait bounded and no automatic
retry while holding locks. Actual-process tests on the named environment must establish
this behavior before claiming M4 acceptance. WAL or broken filesystem locking invalidates
the design; it is not silently supported.

Revocation committed **before T** denies launch. Revocation after T is an in-flight
race: the already committed launch intent may proceed, including the gap before the
first external request. No claim of instantaneous revocation, or a check that makes
an external send atomic, is permitted. Future M5 dispatch must use a fresh gate at its
launch point and propagate later revocation as stop/cancel; cannot undo target effects.
M4 simulates this race only. Grants/cancellation reside in the lifecycle store and race
with T through its single write transaction. Replayed historical grants/approvals or
prepared tickets never bypass fresh admission.

Pin authority binding plus project identity and M2-R store UUID; persist observed
sequence high-water marks to reject detected rollbacks. M0 has no store UUID, and
whole-deployment cloning/rollback can evade those checks. A path, digest or UUID is not
authentication. Hostile same-user/admin replacement, multiple lifecycle stores for the
same project and restore under an old controller are outside this local trust profile;
they block real operation until separately addressed. New stores cannot inherit old
in-flight work by importing checkpoints.

## Budgets, effects, recovery and cancellation

Budget policy is explicit and finite: run and project caps for model_calls, tool_calls,
generation_attempts, execution_attempts, retry_attempts, input_tokens, output_tokens,
runtime_ms and cost_microunits, plus absolute run deadline and cost currency/basis version.
Zero prohibits that dimension; omitted/unlimited/negative/NaN/overflow values reject.
All amounts are integers 0..2^53-1. Runtime reservation is the action's maximum duration;
elapsed wall time separately enforces the run deadline. Waiting consumes deadline but
no model-call allowance. Restart never resets caps or deadline.
Within a controller use a monotonic clock for elapsed duration, with persisted UTC
observations/deadlines for restart. A backwards UTC observation or unestablished clock
continuity blocks launch pending explicit operator recovery; a forward jump may expire
work, never extend it. Do not persist/compare raw process-monotonic values across boots.

For each dimension, available = cap - consumed - held; reserve the complete maximum
vector atomically against both scopes. Nested SDK/gateway retries/fallbacks are disabled
unless included in an enforceable upper bound; every actual subattempt has a ledger
correlation and counts against the parent bound. Runner retries consume the invocation's
declared runtime/call budget; they do not mint new execution attempts. Test 0/1/exact/over
limits and concurrent last-slot admission. No live cost guarantee is asserted by fakes.

Usage known so far is consumed; the unused possible remainder stays held while unknown.
Counts for a launched invocation are consumed even on failure/unknown outcome. Release
only amounts proven unused, or the entire unlaunched reservation after a durable void.
Unknown cost is null with a retained cost hold, never zero. Over-reported usage records
an overrun and blocks further admission; no negative balances or silent cap increase.
Human reconciliation may document uncertainty but cannot refund it without evidence.
New budgets require a separately attributed policy revision/new run; outstanding project
holds survive. No budget increase can resolve whether an old mutation occurred.

Effect states: reserved -> launch_committed -> succeeded / failed / cancelled / uncertain;
reserved -> voided is the only no-launch release path. A definite launch receipt may be
recorded, but does not remove the unknown-outcome window. Cancellation_requested is an
event/flag, not proof of cancelled. Semantic key is the canonical tuple
`(run_id, action, logical_step_key, input_digest, retry_ordinal)`; conflicting reuse is
an error. Retry requires a new explicit command, incremented ordinal and new reservation;
never retry uncertain effects. Query/idempotency lookup is read-only recovery, not retry.
Action policy classifies pure_local, external_read/charged_call and external_mutation
semantics, exercised only by fakes here. Even a definite failed outcome does not prove
that no mutation occurred. A mutation retry additionally needs verified_no_effect,
an independently qualified target idempotency protocol, or a verified disposable-data
reset plus explicit permission. An ATS semantic key alone cannot deduplicate a target.
Effect succeeded means its requested operation produced its defined output, not that
tests passed. Uncertain is closed to further dispatch but open to append-only evidence
settlement into succeeded/failed/cancelled; resolution requires a correlated trusted
fixture receipt or explicit operator evidence decision. That decision cannot assert
unused budget, stopped work or an undone mutation without supporting evidence.
Succeeded/failed/cancelled require evidence that the invocation stopped; a report of a
test failure alone is insufficient. Confirmed stop may release the dispatch slot while
unknown usage remains held. A terminal run summary retains those outstanding usage gaps.

| Failure / recovery point | Required durable interpretation |
| --- | --- |
| Before reservation commit | No effect/hold/event; retry exact command if commit is definitely absent. |
| Reservation committed, no launch | No effect was allowed to start. Explicit resume may revalidate and launch same reservation; cancel/expiry may void it once. |
| Launch commit ambiguous or process dies around T | Inspect exact request. If launch_committed exists, mark uncertain on recovery; never issue a replacement send. If absent, re-enter prepare/launch checks. |
| Effect happened, receipt/evidence absent | uncertain, retain possible usage and original identities; provider receipt lookup/verified reset/human evidence would be later reconciliation inputs. No automatic charged call or target mutation. |
| Evidence committed, state update interrupted | Bounded synthetic evidence bytes/digests stored with the outcome transaction, or explicit pending reference. A complete record can settle once; missing/corrupt reference cannot prove success. |
| Duplicate completion / stale owner | Identical completion replay returns original; conflicting evidence errors/quarantines. Old owner_epoch cannot settle active state, spend/release holds or acquire a slot; preserve its late observation. |
| Cancellation before/after T | Before T void atomically. After T fence publication and request stop; only correlated stopped/outcome proof settles. Stop does not prove a mutation was undone. No acknowledgment leaves cancelling/blocked with uncertainty. |
| Timeout, crash or owner disappearance | No lease-based redispatch. New controller epoch may recover metadata but not steal launched work. Slot remains held until stopped/settled; operator escalation is visible. |
| Disk full / corruption / hot journal / restore | No fake invoked without durable launch. Explicit recovery only for identified lifecycle store. Restore requires quiescent controllers plus coordinated authority/ledger/evidence copies and a fresh recovery epoch before any command; offline drills fence old handles and mark any launched work uncertain. Multiple active cloned files are outside this profile; no automatic live restore. |

One in-flight fake dispatch per project is enforced in the ledger; uniqueness/CAS handles
multiple controller processes. Every mutating command includes request_id and expected
run/ledger revision; identical canonical command replay returns its original result
before stale-version checks, with no new event or dispatch. Changed request reuse fails.
This returns history, not current eligibility. launch returns a one-use in-process
dispatch receipt only on that command's original acknowledged commit path; reconstructed
rows/replays cannot invoke the fake. This deliberately sacrifices automatic liveness
after a crash for observable uncertainty. No persistent bearer ticket or callback import.

## Events, evidence and LangGraph boundary

Minimum durable event kinds: run_created, subject_bound, review_waiting,
admission_denied, effect_reserved, launch_committed, effect_outcome, usage_settled,
cancel_requested, cancellation_observed, recovery_required, reconciliation_recorded,
run_finalized and grant_issued/revoked. Represent lease/owner changes as recovery events.
Budget policy issuance also has a project-wide audit event. Event, owner, attempt and
state-revision counters are strictly increasing integers <=2^53-1; exhaustion denies
new work, never wraps. A controller session is durably registered before effect commands.
Events and state/holds commit together; no success if required audit persistence fails.
Malformed/pre-store failures return safe typed errors and need not create an event.
For a valid refused command, persist its bounded denial/result once if storage is usable;
an audit write failure returns non-success and cannot allow dispatch.

Ordered paginated queries (limit 1..1000, after_sequence cursor) reconstruct actual stage,
waiting/block reasons, attempts, usage known/unknown, evidence gaps and cancellation.
No fabricated overall percentage/ETA. Reserved/launch counts are not passed-test counts;
M3 accounting and business-criterion support remain distinct. Telemetry may fail/export
later without altering audit authority. Free-form model/DOM/provider/exception text,
URLs with credentials, tokens and user documents are excluded from general events.
Only explicit immutable refs go into the ledger; sensitive raw evidence requires the
later DATA/worker retention/access boundary.

Bounds: commands/envelopes <=256 KiB each; depth <=16, nodes <=10000, identifiers/refs
<=256 characters, reason codes from fixed enums, policy destinations <=64. Events <=16 KiB;
synthetic outcome document <=1 MiB, accumulated synthetic outcome bytes <=16 MiB/run;
<=1000 effects and <=10000 events/run. Reserve event/byte headroom for every outstanding
effect's settlement/cancel/finalizer before admission; deny new work before exhausting
that reserve: at least 12 event slots per admitted effect and two for run finalization,
plus its declared maximum outcome bytes. Mandatory remaining transitions must fit that
reserve; diagnostic/denial events cannot consume it. Repeated identical signals add no
event; unsolicited conflicting observations may be refused once bounded quarantine is
full. Aggregate headroom can lower the effective individual collection limits. A
store-wide storage limit/disk failure blocks writes safely; no automatic
history deletion/compaction. Apply bounds before large parsing/hashing/allocation.
Safe errors expose catalog/code/validated IDs only, never raw SQLite paths or contents.

M4 adds no production graph integration. A separate trusted synthetic replay harness may
use installed LangGraph/SqliteSaver public APIs with temporary stores and no legacy
imports. Checkpoint saving is never in the ledger transaction. If checkpoint lags, reload
ledger and reuse completed results/return uncertainty; if it leads or names a foreign
store, refuse/refresh explicitly. Version mismatch, old AgentState, imported serialized
objects or arbitrary pickle data are rejected, not migrated/deserialized automatically.
Every replayed node re-enters ledger policy. Framework recursion limits remain a backstop,
not admission or budget. Cancellation authority remains the ledger even while graph is paused.

## Offline acceptance and failure matrix

These are **proposed test families**, not passing claims or a promised test-method count.
Independent expected transitions/vectors must precede implementation, not be generated
from the function under test. Use real temporary M0/M2-R stores and frozen M3 fixtures,
trusted stdlib child-process fault helpers only; never launch generated or target code.

| ID | Required evidence before M4 completion |
| --- | --- |
| M4-AC-01 | Strict V1/canonical independent golden vectors, unknown fields/versions, bool/int/null/copy invariants and overflow rejection. |
| M4-AC-02 | Exact baseline/plan/package/project/digest chain; shared payload with a different manifest cannot reuse admission. |
| M4-AC-03 | Pending/rejected/revoked/superseded M0 denies; historical reconcile still preserves original outcomes. |
| M4-AC-04 | M2-R pending/reject/revoke/reapprove, changed baseline and parent-plan tokens deny stale package admission. |
| M4-AC-05 | Imported assessment, UUID, receipt or copied checkpoint cannot mint issuance/grant/approval; all execution fields false. |
| M4-AC-06 | Unique issued run/attempt/ordinal with unchanged M3 context bytes; invocation retry distinct from test retry_index. |
| M4-AC-07 | Complete permitted/forbidden phase/status/stop matrix; no done bypass or implicit stage expansion. |
| M4-AC-08 | Human-review wait/reject/stale/timeout behavior; model suggestion cannot approve, alter oracle or extend budget. |
| M4-AC-09 | Capability-present/missing/denied source/API/log/tool matrix; no unrequested auth/crawl/build/execution. |
| M4-AC-10 | Subject binding once; changed revision/environment/profile requires new linked run, no stale result carryover. |
| M4-AC-11 | Grant project/environment/build/action/mutation/expiry/guest identity checks; missing or imported grant denied. |
| M4-AC-12 | Authority rollback-mode guards demonstrably block real M0 and M2-R revocation commits through T, with independent-process barriers. |
| M4-AC-13 | Revocation committed before T denies; after T yields in-flight cancellation/uncertainty without an instant-stop claim. |
| M4-AC-14 | Pending writer/read timeout, fixed lock order, busy/clock expiry and failure releasing every guard; no unlocked retry. |
| M4-AC-15 | Foreign/schema/version/WAL/hardlink/store alias and authority hot-journal refusal; authority file/journal bytes unchanged by M4. |
| M4-AC-16 | Run and project budget 0/1/exact/over for every dimension; whole-vector atomicity, no partial reservation. |
| M4-AC-17 | Concurrent last-budget/slot races admit at most one; aggregate caps preserved across different runs/controllers. |
| M4-AC-18 | Nested retries/fallbacks and runner retries charged within declared bounds; unbounded adapter denied. |
| M4-AC-19 | Known/unknown/overrun usage, currency/basis mismatch and settlement replay; unknown holds never refunded by timeout. |
| M4-AC-20 | Fake clock deadline before/after waits, restart and clock regression; reject unsafe clock state, caps never reset. |
| M4-AC-21 | Exact command replay/conflicting request ID and semantic-key duplicate with different request IDs; one durable result/hold/event. Definite failed mutation without repeat-safety proof cannot retry. |
| M4-AC-22 | Crash before/after reserve commit; no fake on absent reservation, safe single void/revalidated resume before launch. |
| M4-AC-23 | Crash before/after launch commit, failed acknowledgment and Ctrl+C: launch once at most through supported code; uncertain never automatically replayed. |
| M4-AC-24 | Fake target mutation before acknowledgment; restart records uncertainty, retained holds/slot, no repeat despite expired owner. |
| M4-AC-25 | Outcome/evidence transaction crash, missing/corrupt digest/reference, identical/conflicting completion replay. |
| M4-AC-26 | Stale epoch/foreign attempt publication quarantined; cannot settle, release budget or mutate active result. |
| M4-AC-27 | Cancellation before T voids once; cancel races T through ledger; no later launch from the voided reservation. |
| M4-AC-28 | Cancellation after T, delayed/no stop acknowledgment, late result and timeout retain evidence and truthful cancelling/blocked states. |
| M4-AC-29 | Interrupted finalizer replay creates one summary; completed/partial/failed/cancelled differ from test passing or business satisfaction. |
| M4-AC-30 | Disk-full/write/commit/outcome-unknown and owned hot-journal recovery; no dispatch on missing durable audit. |
| M4-AC-31 | Coordinated synthetic backup/restore, detected high-water rollback and orphaned attempts; no old-controller redispatch. Document whole-deployment rollback limitation. |
| M4-AC-32 | Reconstruct trajectory from ordered paginated events; exact correlations and usage unknowns; duplicate cursors produce no missing records. |
| M4-AC-33 | Synthetic secret/path/prompt/DOM-bearing input never leaks through events/errors/checkpoints; optional telemetry outage cannot erase authority. |
| M4-AC-34 | Every command/event/outcome/depth/node/count bound exact/over; reserved recovery/finalization headroom and storage exhaustion fail closed. |
| M4-AC-35 | Checkpoint-behind/ahead/foreign/version/legacy replay cases; no bypass from saved approved/running booleans. |
| M4-AC-36 | Trusted synthetic node restart with installed LangGraph public checkpoint APIs; no repeated fake effect across interrupt/crash/replay. Record actual package versions. |
| M4-AC-37 | M3 missing/unknown/foreign/retry/infrastructure results retain exact identity and provenance; reconciliation success grants no authority or business proof. |
| M4-AC-38 | Guarded imports/services/help produce no config/provider/browser/network/process effects; static fake allowlist rejects real executors. Only explicit trusted test helpers may spawn crash processes. |
| M4-AC-39 | All existing M0-M3 source/golden contracts preserved, all 204 prior tests plus new full offline suite run, exact failures/skips/limits recorded. |
| M4-AC-40 | FIT/CAP trace, capability due/completed/blocked/deferred review, document links/IDs, sensitive-content/diff inventory and exact approval boundary; no unauthorized runtime/integration changes. |

## Proposed modules and incremental implementation

| Additive path | Responsibility |
| --- | --- |
| app/lifecycle_contracts.py | Strict V1 records/canonical bytes, finite bounds, safe catalog/errors and no-execution invariants. |
| app/core/lifecycle_policy.py | Pure workflow/transition/admission/budget decisions and finalization derivation. |
| app/core/lifecycle_store.py | One operational schema, CAS/idempotent commands, atomic reservations/usage/events and explicit recovery. |
| app/core/lifecycle_service.py | Public authority composition, read-guard coordination, trusted issuance, fake-only dispatch/cancel/settle/reconcile. |
| tests/test_m4_contracts.py; test_m4_policy.py; test_m4_reservations.py; test_m4_recovery.py | Independent vectors, matrices, real-store/process races and fault tests; trusted checkpoint replay fixtures in tests, not production graph. |
| docs/M4_VERIFICATION.md | Only after implementation: actual family-to-test results, commands/counts/versions, failures/corrections and limits. |

1. If this revision is approved, verify Git/spec/acceptance inventory and frozen chain
   before coding. Establish independent fixtures and guard/real-writer proof first. If
   guard locking cannot preserve T on this profile, stop for a concrete contract revision.
2. Add contracts and pure phase/stop/budget matrices. Prove real adapters remain denied.
3. Add identified ledger, command replay and single-transaction event/reservation holds.
4. Compose live public authority reads under guards, issuance, exact grants and launch CAS;
   use only an explicit trusted fake allowlist. No generic callable/plugin deserialization.
5. Add outcome/settlement/fencing/cancellation, all crash windows and coordinated restore
   fixtures. Add bounded M3 association and synthetic checkpoint replay harness.
6. Run all families and complete existing offline suite; record exact results/corrections,
   compatibility/security/changed inventory, tracker reconciliation and actual limits.
   Stop at verified offline M4. A local checkpoint still needs explicit commit permission.

## Capability review, fitness, risks and approval

The [persistent tracker](ROADMAP.md#persistent-capability-delivery-tracker) retains all
19 CAP owners and all four delivery classes. **Due in this specification:** lifecycle/
admission reservations (EXEC/RECOVERY), finite accounting (EFFICIENCY), minimal durable
events (OBS), truthful review/cancellation state (HITL), requested-stop/capability policy
(WORKFLOW). Their contract review and scoped offline implementation/verification are complete under
C29; full product obligations remain at their tracker gates. M4 completion covers: the corresponding offline portions of
CAP-EXEC.A1, CAP-RECOVERY.A1/A2, CAP-EFFICIENCY.A1, CAP-OBS.A1/A2/A3,
CAP-HITL.A1 and CAP-WORKFLOW.A1/A2/A3, mapped to AC-02..38 above.

Blocked: real execution/secret resolution/trusted evidence/cancellation by M5 and explicit
target authorization. Deferred with next triggers: full AUTHENV at named profile design;
MODEL catalog/live qualification at generation integration with approved data/cost bounds;
context/cache/retrieval measurements at EFFICIENCY/EVAL trials; UI, telemetry export and
operations/retention at working-slice/release reviews. No entire CAP is completed or
downgraded. Source/API/manual-case/selection expansions keep their existing tracker gates.

The [first working-product gate](ROADMAP.md#first-controlled-working-product-gate)
still requires owned good/defective Lab builds and independent reference fixtures,
requirements-to-automation generation/POM, integrated M0-M5 services, isolated execution,
trustworthy evidence/M3 results, minimal professional UI/HITL, OBS and EVAL fixtures.
Separately scoped Lab requirements/seed/reset/reference design, synthetic UI review/
timeline prototypes and inert generation/POM/evidence fixtures may proceed alongside M4.
Real service integration waits for stable M4 contracts; generated collection/execution
waits for M5 qualification and explicit permission. No parallel work is authorized here.

| ATS-FIT gate / owner | M4 evidence required / boundary retained |
| --- | --- |
| FIT-01/02/08, M4 | Exact M0-M3 authority/identity integration, canonical preservation and AC-02..06/10..15/37/39. |
| FIT-06/07/11, M4 then M5/DATA/OBS | Authority/lock/race/budget/crash/cancel/restore/threat denials, AC-11..38. Offline bookkeeping does not establish actual sandbox/provider enforcement or operational power-loss guarantees. |
| FIT-13, specification/implementation owner | IDs/links/diff/source preservation and truthful evidence; AC-40. |
| FIT-03/04/05, review/harness owners | Independent review, clean installation/maintained types/lint/CI remain open; required runtime/release qualification is not replaced by author tests. |
| FIT-09/10/12/14, MODEL/EVAL/LAB/PORT/HITL | Measured quality/defect sensitivity, portability and professional UX remain deferred to their recorded gates; no model-quality claim from lifecycle tests. |

No source-demonstrated blocker prevents **offline** M4 implementation after approval.
The authority-guard proof is its first mandatory feasibility test, not an excuse to
rewrite M0-M3 now. Runtime blockers remain real: no qualified worker, authenticated
receipts, target/secret/data policy or verified cancellation; the unsafe legacy runner
is never an alternative. Local same-user trust and whole-deployment rollback limitations
must remain visible. SQLite durability depends on the filesystem/hardware assumptions
in [SQLite atomic commit](https://www.sqlite.org/atomiccommit.html); process-crash tests
cannot certify all storage or power-loss behavior. No unexplored architecture is a
product blocker without a demonstrated correctness/security/compatibility need.

Specification checks on 2026-11-06: 35 Markdown files, 798 local links and 179 Markdown
anchor references resolved; no lost preexisting stable IDs. All 77 tracked
non-documentation files and 21 M0-M3/CAP/ADR/finding authority files remain byte-identical
to the starting commit. All 19 delivery-tracker rows are unchanged. The changed inventory
is seven documentation paths; added-content credential/personal-path/email checks found
no matches. No source tests were run; no implementation or new milestone result is claimed.

Approval checklist (explicitly satisfied by C29; retained as the exact scope agreement):

- Explicitly approve **M4-SPEC-2026-11-06-v1**, M4-D01..12 and M4-AC-01..40 for
  additive offline implementation/testing only, including the separate per-project
  ledger, single dispatch slot and authority-guard feasibility stop.
- Accept T semantics, possible post-T revocation race, conservative uncertain holds,
  no exactly-once external effects and no automatic redispatch/legacy migration.
- Accept local single-user trust, explicit offline grants/budgets, synthetic evidence
  only and unchanged M0-M3 contracts. M5 remains mandatory; no real executor is enabled.
- Confirm exclusions: no providers/targets/generated execution/installs/UI/cloud,
  no legacy runtime changes, no commit/push/deploy unless separately authorized.

**STOP: C29 ends after verified offline M4 and its one reviewed local checkpoint.
No push, real execution, M5 or parallel product implementation is authorized.**
