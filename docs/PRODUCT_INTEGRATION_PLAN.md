# ATS product continuity: integration gaps and delivery plan

**Historical P1 source snapshot and delivery proposal.** C32/C33 have since completed
its intake/review and inert-package portions. Read [CURRENT_STATE](CURRENT_STATE.md)
and [NEXT_STEPS](NEXT_STEPS.md) for supported behavior and the next proposed task.
The original gap matrix, acceptance and evidence below are preserved at their original
scope/date; completed recommendations are not instructions to repeat implementation.

**ATS-INTEGRATION-2026-11-07-v1 — assessment/proposal only.** The next useful increment
is one local operator journey through **requirements review and scenario approval**,
followed by generation/package review on that same journey. Worker qualification is a
separate prerequisite to its execution stage, not a prerequisite to building this flow.
No implementation, provider calls, workflow activation, provisioning or execution is
authorized by this assessment.

Evidence: current source inspection at HEAD `40fd04a069afc17ac16941f5f190a1b7b653e8e5`;
the existing NEXT_STEPS edits and P2 readiness report were preserved. **354 passing
tests are historical P1 evidence**, not a new run or an integrated-product demonstration.
M0/M1/M2/M2-R implement real local validation, persistence and review services; M3
implements real deterministic reconciliation. M4/M5 effect dispatch remains synthetic.
The [working-product gate](ROADMAP.md#first-controlled-working-product-gate) is undelivered.
All [F01-F17](AUDIT_FINDINGS.md) remain open on the legacy path. Claims below distinguish
source behavior, recorded offline evidence and proposed acceptance; no legacy runtime ran.

C32 subsequently delivered the first operator path; C33 now connects that same project
through inert generation candidates and package review. [Current evidence and next boundary](PRODUCT_PACKAGE_VERIFICATION.md)
supersede completed portions of this historical assessment. Live models/execution and
remaining capability obligations are still outstanding.

## Concrete journey and integration-gap matrix

**Proposed owned Lab fixture, not an existing verified application:** `shop-cart-v1`,
guest-only catalog/cart, one SKU at USD **1999 cents**, quantity **1..5**, no payments,
real accounts or external services. Two explicit criteria: valid quantity updates subtotal;
invalid quantity leaves the last valid cart unchanged and displays validation. Scenarios
cover 1, 2, 5 and rejected 0, 6; quantity 2 must total **3998 cents**. A separately owned
seeded build deliberately returns 1999 for quantity 2. Both builds need exact identities,
reset data and independent reference checks before use. These expectations are proposed
synthetic fixtures, not an approval of actual business requirements or targets.

| Stage | Actual implementation / status | Exact reusable boundary | Missing integration and safety risk | Minimum demonstrable acceptance (proposed) |
| --- | --- | --- | --- | --- |
| Requirements import / extraction | Legacy [run_extraction](../app/agents/extraction_agent.py#L469) runs five passes; validation filters requirements and dedup drops records. PDF/chunk utilities exist. No source-to-M0 integration or measured extraction quality. | [import_legacy_bundle / validate_draft / freeze_baseline](../app/core/baseline_review.py#L11), [read_bounded](../app/core/baseline_files.py#L55). | First accept bounded structured input. Later adapt extraction to draft proposals with source/page/chunk provenance; retain negation, gaps and unsupported requirements. Do not reuse auto-rejection/dedup/cache policy (F06/F15) or fetch a homepage just to import requirements. | Original source identity and both criteria survive import; legacy approved=true grants nothing; missing expectations/provenance visibly block approval. No HTTP/provider/OCR call. |
| Acceptance criteria / baseline review | Legacy Requirement has no structured criterion authority and graph auto-approves saved/noninteractive input. M0 has implemented immutable criteria and durable local review, historically tested offline. | [ReviewStore](../app/core/review_store.py#L226): create_project, store_snapshot, inspect, local_context, record_review, history; M0 ReviewCommandV1. | Operator must explicitly provide/confirm preconditions, action, expected outcome and source evidence. Freeze a new revision for edits; never promote confidence or imported flags. | Approve exact digest/sequence; EOF/timeout remains pending; unsupported/unresolved criteria remain visible. Revision/revocation makes downstream authority ineffective. |
| Scenario design -> human approval | M1 [prepare_plan](../app/core/plan_service.py#L17) validates/freezes proposals; it does **not design them**. No scenario agent in legacy graph. M2-R implements actual plan review. | ScenarioPlanDraftV1, [scenario_id](../app/plan_contracts.py#L117), prepare_plan; M2-R [register_plan](../app/core/package_review_service.py#L61), assess_plan_review, record_review. | Add one bounded proposal adapter consuming approved criteria, then deterministic reference/disposition validation. Keep multiple scenarios per criterion and whole-plan review. M1 readiness alone is not plan approval. | All five quantity scenarios map to the two criteria; duplicate titles keep distinct IDs. Foreign criterion/partial disposition rejected; generation waits for effective M0 + M2-R reviews. |
| Maintainable automation generation | [run_codegen](../app/agents/codegen_agent.py#L423) and active prompt emit inline TS per requirement; parser makes TEST-{req_id}; suite dedup removes additional tests for that requirement. No POM generator or M2 output integration. | [prepare_artifact](../app/core/artifact_service.py#L20), ArtifactCandidateV1; reuse approved M0/M1 bytes and M2 roles/mappings, not legacy TestSuite authority. | Replace generator output boundary with multi-file candidate: small CartPage/component actions, fixture and specs with visible criterion assertions/native test IDs. Include config/lock/helpers. No shared spec writer, silent code rewrite or host collection/type checking. | Inert fixture yields all expected scenario mappings and immutable bytes; unknown IDs/path escapes/missing helper rejected. Later isolated syntax/type and shared-locator-change tests establish POM behavior. |
| Package human review | Legacy feedback defaults to approve and evaluator writes rejected tests. M2-R has whole-package review and parent-token freshness. | M2-R [register_package](../app/core/package_review_service.py#L75), assess_package_review, record_review; PackageReviewStore.export_subject. | Present exact files/digests/mappings/diff and explicit accept/reject/revoke, using trusted local context. Do not reuse legacy HTML/feedback endpoint (F04/F11). | Reject/pending cannot execute; changing CartPage bytes creates a new package/review. Baseline or plan reapproval invalidates dependent package eligibility as existing policy specifies. |
| Controlled execution | Legacy [evaluate](../app/core/evaluator_engine.py#L448) writes shared files and invokes host npx with os.environ. M4/M5 P1 have substantive ledger/guard/recovery code, but only concrete fakes; no qualified worker. | [LifecycleService.command/checkpoint](../app/core/lifecycle_service.py#L117); [ExecutionLifecycleService](../app/core/execution_lifecycle_service.py#L57) command/monitor/stop/checkpoint after a separately approved real bridge; [plan_closure](../app/core/artifact_closure.py). | Current product must display execution disabled. Never wrap legacy evaluator as a worker or flip fake/offline fields. Actual profile, closure, grant, budgets, receipts, stop and target ownership remain P2/P3/P4 gates. | Initially Execute returns WORKER_UNQUALIFIED without materializing TS or launching any tool. Later approved Lab run blocks stale/revoked/expired inputs, survives cancellation and proves host-observed stop. |
| Results / evidence | Legacy parser skips nested suites and maps titles; coverage admits unknown IDs. M3 reconciliation and M5 synthetic custody are implemented offline, disconnected from product UI. | [reconcile_results](../app/core/result_reconciliation.py#L269); M3 binding/issued attempt IDs; [ExecutionLifecycleService.reconcile](../app/core/execution_lifecycle_service.py#L591) and SyntheticEvidenceStore for explicitly synthetic tests only. | Add a bounded evidence view for exact expected pairs, gaps, runner errors and raw digest references. Imported reports remain untrusted_import; M3's false/unverified fields stay literal. Custody is separate from assertion truth. | Missing pair/extra ID/nested duplicate title/retry/runner error retain exact accounting. No completion or criterion-support claim from pass count or a signed receipt alone. |
| Evidence-based diagnosis / repair | Legacy regex classification, [repair_batch](../app/agents/repair_agent.py#L196) and active repair prompt mutate code/expected values; no defensible defect adjudication. | M3 discrepancies/runner_issues/gaps, M0 oracle and M2 assertion references, original package and M5 evidence link; **no current safe diagnosis service to reuse**. | Start with evidence-linked application/test/environment/unknown hypotheses and abstention; do not infer root cause from timeout/selector text. Disable automatic repair. A later repair is a newly reviewed package; oracle changes require separate baseline authority. | Same approved test distinguishes good/seeded Lab build. Missing evidence yields unknown. A genuine subtotal defect stays failed at expected 3998; observed 1999 never becomes its new oracle. |

## Orchestration decisions and reuse

**Keep LangGraph; change the product entry and node responsibilities.**
[build_graph](../app/core/react_controller.py#L651) always infers domain/auth/crawls
before planning; its LLM-selected reviews and run_tests/repair edges do not call M0-M5.
Its AgentState embeds mutable requirements/tests/auth/resource dictionaries. Reusing
that graph unchanged would preserve the discontinuity, not integrate the foundations.

Use one small fixed ATS flow with thin nodes calling the services above. A separate
safe product entry preserves the legacy implementation/history and never imports its
runtime/config; the old command is not an execution fallback. Reuse StateGraph,
SqliteSaver and the actual [M4](../tests/test_m4_recovery.py#L148)/
[M5](../tests/test_m5_lifecycle.py#L194) interruption/replay patterns. Reuse pure PDF
chunking or provider SDK transport only after isolating configuration/I/O and fixing
their boundary; do not reuse extraction filtering, router policy, unsafe HITL, evaluator,
dedup, repair, learner or rendered reports as trusted product components.

The simpler alternative is a synchronous CLI composing existing services without a
graph. It would reduce initial code, but another coordinator would later need restart
and human-wait semantics. Prefer a **fixed application graph**, not another orchestration
framework, planner service, universal tool registry or new approval/effect database.
If restart/review tests show no benefit, collapse the graph glue without changing services.

- **Context:** bounded approved criteria, exact source/plan/package identities and
  requested capability/stop. Keep complete criterion dispositions even if context is
  shortened. Retrieved DOM/source/prompts remain untrusted evidence; model output is a
  candidate, never authority or a shell command.
- **Memory:** first slice uses explicit source/decision records only. Legacy
  [agent_memory](../app/memory/agent_memory.py#L122) queries Chroma/embeddings and injects
  global/domain lessons; [embedding initialization](../app/llm/huggingface.py#L18) can
  download a model. Later memory must be project/build/prompt scoped with provenance,
  bounded retrieval and measured benefit; no automatic lesson promotion from a repaired pass.
- **Models/tools:** one narrow proposal adapter per actual task; agent may suggest
  scenarios, code or diagnosis. Deterministic code validates schemas, IDs, permissions,
  reviews, budgets, state, paths, destinations and terminal conditions. The legacy
  [router](../app/llm/router.py#L153) retries/falls back across providers; transport
  [call](../app/llm/groq.py#L21) returns text and only logs usage. Real calls need explicit
  model/data/budget approval, durable call IDs and conservative unknown-usage accounting;
  no silent paid fallback. M4 fake model effects are not that implemented adapter.
- **Approvals/checkpoints:** M0/M2-R own review truth; lifecycle owns charged/external
  effects; graph checkpoint owns only progress/references. Store stable command IDs
  before mutations, use existing idempotent review commands and re-observe on resume.
  Never store review-context objects, permits or secrets, or read checkpoint tables by
  guessed SQL as legacy list_runs does. Resume input cannot manufacture approval.
  Installed versions are LangGraph **1.1.1**, checkpoint **4.0.1**, SQLite saver **3.0.3**,
  Pydantic **2.12.5** (metadata verified here). Use their public invoke/interrupt/Command
  and saver APIs; no upgrade or newer streaming API is required. Interrupt resumes
  re-run the node, so effects cannot rely on graph position alone.
  ([Tagged LangGraph source](https://github.com/langchain-ai/langgraph/blob/1.1.1/libs/langgraph/langgraph/types.py),
  [interrupt documentation](https://docs.langchain.com/oss/python/langgraph/interrupts))

**M5 backend choice:** Hyper-V was a conditional pilot choice, not a qualified universal
backend. Its [WorkerProfileV1](../app/worker_contracts.py#L148) and P1
[exact FakeSupervisor type check](../app/core/execution_lifecycle_service.py#L58) are
concrete coupling. The [P2 report](M5_P2_READINESS.md) records practical/security blockers;
do not put the operator/generation flow behind resolving all of them. Preserve tested
contracts, keep execution unavailable, and reconsider the first deployable backend at
the qualification gate. A different backend needs a small separately versioned profile,
transport/adapter and its own witnesses; broad genericization is unjustified now.

## GitHub Actions: CI first, execution only after separate qualification

No local `.github/workflows` directory exists; live repository settings were not queried.
After separate publication/activation approval, add an offline CI job for the existing
suite plus product integration tests and docs checks. Use a named Windows/Python 3.11
environment initially, intentional locked dependencies (F12 remains open), full-SHA
action pins, minimal token permissions, no provider secrets/generated specs/browser
downloads and bounded synthetic artifacts. Add Linux as a separately evidenced portability
check, not an assumed pass. Avoid privileged PR triggers processing untrusted code.
([GitHub secure use](https://docs.github.com/en/actions/reference/security/secure-use))

GitHub-hosted runners are a **candidate for trusted Lab CI** or a later worker profile,
not an automatic ATS isolation boundary. Most use fresh VMs; single-CPU runners use a
shared-VM container. Untrusted code can steal a job token/referenced secrets and exfiltrate
data. Therefore generated execution must be separated from repository credentials and
trusted controller, with qualified egress/resource/cancellation/evidence controls. Remote
job dispatch/uncertain start/stop also needs an authenticated idempotent handoff: current
local SQLite guards cannot span a remote job. Do not install a developer-host self-hosted
runner as a shortcut. No workflow or remote job is created/activated here.
([Hosted runners](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners),
[compromised runners](https://docs.github.com/en/actions/concepts/security/compromised-runners))

## Prioritized vertical slices

1. **One operator path: import -> criterion review -> scenario proposal/review.**
   A usable local terminal interface over real M0/M1/M2-R stores, with fixed-fixture
   proposals first, restart/resume and explicit blocked reasons. End at an approved plan
   and generation handoff; no claim of agent quality or execution. This connects existing
   services while immediately giving an operator useful persistent work.
2. **Continue that path through maintainable generation and package review.**
   Start with inert CartPage/fixture/spec proposals, then a separately authorized bounded
   provider adapter consuming actual approved criteria/scenarios. Record prompt/model/input
   and usage identities; give all files and assertion mappings to M2/M2-R. Add M3 evidence
   inspection with clearly imported/synthetic fixtures; show generation failure, review
   wait and execution disabled. Reuse lifecycle policy/reservation logic, but real model
   calls require explicitly scoped versioned support; do not relabel M4 simulation as
   live metering. This slice is not complete agentic generation until authorized calls
   and their review/quality acceptance actually pass.
3. **Join the same path to a qualified worker and owned Lab.**
   In parallel prepare the small good/seeded Lab and independent reference expectations.
   Close the existing backend/profile/security issues, P2/P3 gates and exact P4 ownership/
   dataset/reset/grant permissions. Then use the real lifecycle bridge for closure and
   execution, M3 reconciliation and private evidence. No new execution ledger alongside
   an active predecessor; separately approve fresh authority or conserved quiescent cutover.
4. **Complete the demonstration with defensible diagnosis.**
   Run the same reviewed package on good and seeded builds; retain genuine defect failure,
   runner error, missing evidence and interruption outcomes. Show evidence-linked diagnoses/
   unknowns and actual attempt/budget trajectory in the operator interface. Add a minimal
   accessible private browser interface as the journey demands; full professional UX and
   release accessibility remain required. Repair stays disabled until separate oracle-
   preserving proposal/review and retained-defect tests pass. This completes the scoped
   working journey, not held-out model evaluation or production readiness.

These are increments of the existing roadmap, not replacement milestones. CI preparation
can accompany slices 1-2; host provisioning cannot block their offline integration.

## First implementation task: local intake-to-approved-plan journey

**C32 subsequently approved this first task; it is now implemented locally.**
[Operator commands and actual verification](PRODUCT_WORKFLOW_VERIFICATION.md) supersede
this section's original proposed/unrun status for this first task only. Remaining slices
stay proposed and unauthorized. M0's approved head controls revision parenting;
corrected unapproved candidates retain their original scope and history. Structured JSON
import and synthetic owned-cart fixtures only; no PDF/OCR/provider/crawl/browser/Node,
M4/M5 ledger activation, dependency installation or changes to existing V1 contracts.
A terminal interface is the smallest functioning operator surface; it does not satisfy
the full professional browser/accessibility requirement.

| Exact proposed modules | Responsibility |
| --- | --- |
| `app/product_cli.py` (new) | One entry: init/import, inspect, submit criterion revision, explicit baseline/plan review, propose-from-file, status/list/resume; render evidence/sequence/reasons safely as terminal text/JSON. Execute always denied. No import of legacy main/config/controller. |
| `app/product_contracts.py` (new) | Strict versioned ProductCursorV1 containing project/thread/source/subject digests and stable pending request IDs only. Reuse M0/M1 models; no copied approval flags or new business/lifecycle authority. |
| `app/core/product_workspace.py` (new) | Explicit contained workspace/store/checkpoint paths, bounded immutable input reads and thin public-service calls. M0/M2-R remain the only approval stores; no ad hoc SQL or second review ledger. |
| `app/core/product_workflow.py` (new) | Fixed StateGraph: import candidate -> await effective baseline review -> validate bounded scenario proposal -> await effective plan review -> generation handoff. Public saver APIs, fresh store assessments and side-effect-free wait nodes. No LLM planner or fake dispatch required. |
| `tests/test_product_workflow.py`, `tests/test_product_cli.py` (new) | Real temporary M0/M2-R stores, actual LangGraph interruption/reopen, CLI and source-preservation/no-effect tests. Never import/run generated code. |
| `tests/fixtures/product/cart_source.json`, `cart_baseline_draft.json`, `cart_plan_proposal.json`, `legacy_approval_claim.json` (new inert inputs) | Independent source/criterion expectations and five exact-ID scenarios; legacy flags/provenance-negative case. Derive project-specific digest/IDs deterministically in fixture builders; no existing runtime inputs or DBs copied. |

Acceptance for that task:

1. From a fresh temporary project, import the cart source, inspect both criteria/source
   references, explicitly approve the frozen baseline, validate all five proposed
   scenarios, explicitly approve the whole plan, reopen and display **plan reviewed /
   generation pending / execution disabled**. Every displayed subject resolves to the
   exact stored bytes; no automatic approval or fabricated completion percentage.
2. Missing expectation/provenance, imported approval, unsupported-only plan, duplicate/
   foreign IDs and incomplete dispositions fail with existing typed reasons. Preserve
   all originals/unresolved/unsupported scope. Criterion edits are child baseline
   revisions; no mutation of approved snapshots or conversion of M1 into manual cases.
3. Persist/reuse an explicit request ID before each review write. Replay after a crash
   yields one decision, including commit-before-checkpoint interruption. Two stale
   reviewer processes cannot both approve; stale input fails rather than silently
   replacing expected sequences. EOF, cancellation and no response remain unapproved.
4. A changed/revoked baseline or changed plan invalidates effective downstream readiness
   on status and resume. Neither Command(resume=...) nor an edited cursor can approve
   or rebind history; wrong project/store/thread/version is rejected. Use the existing
   M0/M2-R freshness policies, not caller booleans.
5. Verify zero provider/HTTP/embedding/download/subprocess/browser calls, no imports of
   legacy runtime/config, no writes outside explicit temporary workspace and no TS
   materialization. Execute always denies, even after all reviews. M0-M5 source,
   golden bytes, safeguards and acceptance expectations stay unchanged.

Future implementation verification commands (not executed in this assessment):

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_product_*.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
.venv/Scripts/python.exe -B tests/m5_review.py
git diff --check
```

The focused tests must exercise failure/restart/concurrency behavior, not mirror glue.
Report actual counts/time/errors/skips and remaining gaps; do not promise a future test
count. Approval should authorize exactly these local source/fixture/document changes
and offline tests in the existing environment, preserving prior edits. It must continue
to exclude provider/target/generated execution, installation, provisioning, workflow
activation, publication/deployment and Git commit/push unless separately granted.

## Capability continuity and assessment validation

All 19 [delivery owners](ROADMAP.md#persistent-capability-delivery-tracker) remain required:
WORKFLOW/HITL/COVERAGE/MANUAL foundations/DATA/RECOVERY/EXT are due in the first local
integration; MODEL/EFFICIENCY/POM/FRAMEWORK/OBS increments join generation; EXEC/AUTHENV/
LAB/DIAG/EVAL runtime evidence is blocked until worker/Lab approvals. PORT's second
deployment and SHOWCASE retain their deployment/release/publication triggers. None is
complete from this plan. Full MANUAL, protected auth, additional model/framework/source-
aware workflows, professional UI and operational governance remain at the tracker's
existing review/release/expansion gates, with scope revisited at each affected slice.
No requirement is removed or indefinitely deferred by choosing a narrow first journey.

Applicable ATS-FIT: 01/02 trace/compatibility, 03 independent review, 04 clean environment,
05 real CI, 06/07 policy negatives, 08 actual cross-service journey, 11 restart/data,
13 documentation and 14 operator usability. FIT-09/10 quality/defect evidence needs its
own good/seeded and held-out tests; FIT-12 portability is not proven by one local flow.
**Completed here:** source-based integration assessment only. Implementation and all
new journey acceptance remain unrun; current safety findings and I/L gates stay open.

Assessment checks: `.venv/Scripts/python.exe -B tests/m5_review.py` passed **40 Markdown
files, 937 local links, 395 anchors, 12 decisions, 40 staged acceptance families and
19 delivery owners**; `git diff --check` passed. All 144 other tracked files and the
preexisting P2 readiness report match their starting byte hashes. HEAD/index unchanged.
Only this report and the current-scope/next-action text in NEXT_STEPS changed in this
task. No unit/legacy/browser/provider/worker tests ran; no CI/security/quality pass is
inferred from document validation.
