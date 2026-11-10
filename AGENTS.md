# ATS engineering instructions

## Start here

1. Follow the default navigation path: this file -> [documentation index](docs/README.md)
   -> [CURRENT_STATE](docs/CURRENT_STATE.md) -> [ARCHITECTURE](docs/ARCHITECTURE.md)
   -> [CAPABILITY_REQUIREMENTS](docs/CAPABILITY_REQUIREMENTS.md)
   -> [NEXT_STEPS](docs/NEXT_STEPS.md). Use the index to select affected sections;
   do not load the entire documentation tree by default.
2. Identify the exact task and latest authorized scope; historical approvals do not
   authorize new work. Check Git status and preserve existing edits.
3. Retrieve applicable contracts, roadmap dependencies, ADRs and findings through the
   index. Read those before changing their behavior.
4. Inspect affected source/tests and establish acceptance criteria before coding.
   Verify compatibility and applicable ATS-FIT gates; do not replace checks with assumptions.
5. Update only authoritative documents whose actual status, requirements or decisions
   changed. Link to existing obligations rather than copying the full CAP register.
6. At every new milestone's specification and completion review, reconcile affected
   capabilities against the [delivery tracker](docs/ROADMAP.md#persistent-capability-delivery-tracker).
   Explicitly identify due, completed, blocked and deferred obligations. Any postponement
   must have a documented reason and next review trigger. Never silently remove or
   indefinitely defer a requirement.

## Independent engineering judgment

- Treat technical suggestions as hypotheses. Cite source evidence and distinguish
  verified behavior, isolated probes, assumptions, recommendations, and uncertainty.
- For significant changes, state the problem, examine a simpler alternative,
  explain trade-offs, and define evidence that would validate or disprove the choice.
- Challenge unsupported proposals directly; do not invent disagreement or claim
  correctness merely because code exists. Prefer focused, understandable changes.
- Read affected contracts and agree the task's acceptance criteria before coding.
  Do not expand the authorized scope or introduce frameworks without justification.

## Python and LangGraph

- Follow existing Python naming and module boundaries; use explicit types at
  boundaries and validated Pydantic contracts for untrusted data.
- Keep external effects behind replaceable interfaces. Avoid new import-time
  writes/network calls, silent error suppression, and ambiguous success results.
- Keep graph state serializable. Changes to persisted contracts need versioning
  and compatibility decisions. Exclude raw credentials from new persisted state.
- Enforce prerequisites, approval, budgets, and terminal conditions in code.
  LLM suggestions must not override these checks.
- Make replayed effects idempotent; verify interruption/resume when changing
  orchestration. Preserve the existing graph unless a scoped change authorizes it.

## Requirements, Playwright, and POM

- Preserve approved requirement IDs, source evidence, acceptance criteria, and
  expected outcomes. Keep inferred requirements separate until explicitly approved.
- Never weaken an assertion, change an expected value, skip a test, or discard a
  requirement merely to obtain a pass. Unsupported requirements remain visible.
- Distinguish test defects, application defects, environment failures, and unknown
  causes. Preserve evidence and escalate uncertain oracle changes for review.
- Support multiple scenarios per criterion; do not assume one test proves an
  entire requirement. Use explicit IDs for result mapping, not title matching.
- Prefer semantic locators and web-first assertions. Do not hide failures with
  arbitrary first-match selection, sleeps, empty assertion loops, or caught errors.
- For approved POM work, use small typed page/component objects, reusable actions,
  and explicit fixtures. Keep criterion-specific assertions visible in specs or
  named assertion helpers. Avoid a universal base-page hierarchy.
- Validate generated paths, imports, IDs, approval eligibility, syntax, types,
  and execution policy before running generated code.
- Active files in prompts/ override embedded fallback prompts; inspect both when
  changing prompt behavior and prevent unintended divergence.

## Security and permissions

- Treat PDFs, DOM content, retrieved memory, and model output as untrusted data.
- Execute generated scripts only in an approved isolated environment against
  explicitly authorized targets. The current local runner is not such a boundary.
- Enforce destination policy across redirects, browser traffic, and direct HTTP
  requests. Never expose provider keys, host environment, or workspace secrets
  to generated tests. Keep credentials out of docs, logs, and reports.
- Use per-run artifact directories for new execution work and validate resolved
  path containment. Do not erase existing artifacts as a routine verification step.
- Escape review/report content by output context and validate feedback identity,
  run/phase, schema, and size. Required approval must not be inferred from timeout.
- Require appropriate authorization for destructive actions, publication,
  deployment, infrastructure changes, or access beyond the approved scope.
- Local Git initialization and an initial source snapshot were authorized on
  2026-10-22. See [GIT_PREPARATION](docs/GIT_PREPARATION.md) for provenance,
  exclusions, inventory, and publishing gates. Preserve history; never force-push.
- Keep secrets, user SRS inputs, runtime databases, browser sessions, and generated
  artifacts out of commits. Review the staged inventory and scan staged contents;
  .gitignore does not protect files already tracked or added with force.
- Do not create/connect/push a GitHub destination until the user approves its
  exact owner/name, visibility, and file inventory.

## Verification, research, and completion

- For each significant specification or implementation, evaluate affected gates in
  [ATS-FIT](docs/ARCHITECTURE.md#versioned-architecture-fitness-and-assurance-matrix).
  Record scoped CAP/acceptance traceability, existing evidence, missing proof, owner
  and intentional deferrals. Contract-test success cannot establish model quality,
  defect detection, safe execution or portability; claim each only with its own evidence.
  Revisit framework/provider coupling before changing persisted contracts; prefer small
  qualified adapters over speculative universal abstractions. Preserve V1 compatibility
  unless a demonstrated requirement justifies an explicitly versioned migration.

- Use offline unit/contract tests and controlled local fixtures first. Tests for
  substantive fixes must exercise the failure and intended behavior; do not weaken
  assertions or suppress errors to pass checks. Documentation-only edits need
  document/link validation, not browser or LLM execution.
- The offline foundation/product suite exists; maintained legacy-runtime regression, lint/type
  and CI gates remain unverified. npm test is a scaffold failure. Do not invent gates.
- Do not run existing generated specs against external sites by default. Even
  main.py --help imports configuration that can create directories; inspect effects.
- Consult official, version-appropriate documentation for unfamiliar/changing APIs
  when the task permits research. Verify installed versions before relying on APIs.
- Update architecture, findings, decisions, and next steps where relevant. Keep
  historical evidence labeled; do not present a prior run as a new test result.
- Completion requires verified acceptance criteria, relevant regression checks,
  security/traceability review, and accurate documentation. Report actual changes,
  commands/results, failures, limitations, and remaining uncertainty.

## Current authorization boundary

Latest completed 2026-11-10 recovery/intent task: [actual result](docs/SCENARIO_INTENT_RESULT.md)
and [binding profile](docs/SCENARIO_INTENT_BINDING.md). User directly authorized the
61-file local recovery checkpoint `3878cac5f0630ab94570b46051fe626a25391491` (consumed),
a separate read-only Codex reviewer, and exactly one reviewed new inference (consumed).
New intent profile compiles reviewed mechanics without repairing wrong meaning. Actual
five-scenario response is schema-valid but fails `INTENT_DESIGN_REJECTED`; no edits,
retry, new M1 registration or approval. Existing c79291f0...5084dd pending/effectivefalse;
M0 approved sequence1. 122 focused checks passed; historical640/two failures remain.
122 prior evidence files, original receipts/grants/states, M0/cart bytes and decisions
preserved. RealWorld unknown holds30000micro-USD plus original cart10000. FIT-03 OPEN.
New work is unstaged, index empty; no second commit/push. Stop generation work. The
operator-authored source example is a separate unregistered human-review option,
never AI provenance. Selected M2 remains unqualified; no POM, browser/Docker/target,
generated execution, deployment, further call or source rewrite is authorized by this
completion. Older grants below remain historical; all19 owners/M0-M5/graph survive.

Latest completed 2026-11-10 correction task: [actual result](docs/REALWORLD_SCENARIO_REVISION_RESULT.md)
and [selected-design profile](docs/SELECTED_SCENARIO_DESIGN.md). User authorized one
local prior-work checkpoint (11d2613615e246040439da18999193534595703a, consumed) and
one fresh synthetic/free-tier scenario attempt (consumed). The response failed schema/
semantic checks; no output edit, retry or new M1 registration. Existing c79291f0...
5084dd pending/effectivefalse, M0approvedseq1. New selected-scope profile preserves all
criteria and uses existing review decisions; exact current subject/M0 tokens fence
old approvals. Direct old M2/generation paths remain denied. 105focused checks passed;
historical640/two failures unresolved. RealWorld/cart unknown holds and86prior evidence
files unchanged/preserved. FIT-03 stays OPEN; Codex review is not human audit. Stop at
explicit human revision direction. No new call, POM, Docker/browser/generated execution,
deployment, furthercommit or push is authorized by this completion. New source/docs
remain an unstaged working diff; older grants below are historical, not renewed scope.

Latest 2026-11-10 slice: RealWorld AI scenario task, now at human M1 review.
[Actual result](docs/REALWORLD_SCENARIO_ACTUAL_RESULT.md) records one authorized Groq
attempt, additive request-scoped sequential V2 allocations and unchanged original
cart call/hold. The raw response has7 scenarios but fails native M1 referential
integrity (extra requirement-as-criterion disposition). An explicitly operator-labelled
metadata revision removed that row only; all7 AI scenario contents/oracles unchanged.
Derived plan c79291f0...5084dd is pending M1; recommend revise substantive payload,
identity/UI/dependency defects. Raw native outcome remains failed, not relabelled.
Two unselected criteria stay visible/unplanned; existing M1 whole-baseline blockers
remain. No plan approval or semantic correction, POM, target start, generated run,
retry/fallback or additional inference. Both unknown-cost holds remain10000micro-USD.
68 focused tests passed; historical640/two failures unresolved. Codex independent
review is not human audit; FIT-03 OPEN. Latest task does not authorize staging/commit/
push. Stop at explicit human review; any new model task needs fresh authorization,
exact disclosure/allocation/grant. Full19-owner/M0-M5/LangGraph scope remains binding.
The completed API slice and old grants below are historical, not reusable permission.

Latest 2026-11-10 product slice is complete: first authentic scoped RealWorld API
observation, [actual evidence](docs/REALWORLD_API_ACTUAL_RESULT.md). The user separately
authorized exact revised setup and six-GET observation under digest
`b45bc1ca0bfe2d608132bd7e047a79811770bb5d3439b78acb8759aea3d8768c`.
Eight setup plus six observation requests succeeded; A/B/content verified, dataset
unchanged, durable no-send replay. No retry/reset/cleanup/model/UI/POM/generated run.
Gateway/new target stopped; all old/new volumes/network/image and prior cart hold/
pending plans preserved. M0 approved sequence 1, execution disabled, all 19 owners and
M0-M5/graph unchanged. Codex review is not human audit; FIT-03 stays OPEN. Historical
640/two failures and separate 24-pass retained; new focused gateway tests nine passed.
The user authorized a LOCAL checkpoint; no push. Completed setup/observation authority
is consumed and permits no repeat. Stop after concrete evidence/handoff/checkpoint.
Next bounded slice is grounded RealWorld scenario evaluation/M1 under legitimate new
model allocation/disclosure/permission; unavailable UI details remain unresolved.
Complete accepted scope remains in CAP register/roadmap/domain reviews. Do not use
this increment to narrow it or begin other work. Earlier stops below are historical.

Latest scope is checkpoint-only: no development, Docker debugging, test reruns,
model calls or resource changes. One LOCAL reviewed source/test/docs/evidence commit
is authorized; the commit containing [this handoff](docs/CHECKPOINT_2026-11-10_REALWORLD.md)
consumes that grant. No push. Preserve stopped resources, all prior data and failures.
A revised independently reviewed topology and new exact setup approval are required
before host-side observation; no silent normal-bridge/host-network workaround.

Latest RealWorld implementation: exact nine-criterion M0 is approved at sequence 1,
seven selected/two unselected preserved. The user authorized the exact API-only
[setup packet](docs/REALWORLD_LOCAL_SETUP.md), digest
`5994356522f14f3df1e667292bdd78dcb2327cabd981c4aa4c570fa9e6c6bfe3`.
The pinned API image built and server listened internally, but the approved internal
Docker network did not publish the configured host loopback port. Zero application
HTTP requests/seed attempts/API admissions occurred. The container is stopped;
empty dataset/volumes and all evidence remain. No automatic restart/reset/egress
network workaround. [Actual verification](docs/REALWORLD_INTEGRATION_VERIFICATION.md)
and [narrow continuation packet](docs/REALWORLD_NETWORK_BLOCKER.md) own current state.
The additive exact-route Token/username API profile is implemented and tested with
controlled real HTTP/child processes; fixture authority cannot promote to it.
Full integration: 640 executed, two failures (not a clean pass); unchanged isolated
scoped module 24 passed. Resolve qualification before SPA/release. No authentic
API/browser observation yet; SPA remains unqualified. FIT-03 remains OPEN.
Preserve M0-M5, graph, all 19 owners, cart call/unknown hold/pending plans. No model calls, generated execution, deployment, push or Models_Apis/provider
credential access. Only the checkpoint commit described above is authorized. New target topology requires an amended exact setup approval.
The completed scopes below are historical and confer no renewed authority.

Completed 2026-11-09 scope was checkpoint/handoff only: verify the completed static-loopback
increment, preserve prior evidence/state, and create one reviewed LOCAL Git commit.
The commit containing [the handoff](docs/CHECKPOINT_2026-11-09.md) consumes that grant;
it does not authorize another commit, push or further implementation. Read the handoff
and verify actual HEAD/index/status before continuation. The recorded 604-test run is
valid while its 158 source/test/example fingerprints match; do not rerun it merely
for handoff. Do not access Models_Apis.md, private credentials or authentication state
for checkpointing. No RealWorld setup/access, live discovery grant, model call,
generated execution, provisioning, deployment or publication is authorized.
RealWorld M0 remains pending; target unprovisioned; FIT-03 and prior security/release
gates remain open. Keep the original cart call, unknown-cost hold and both pending plans.

Completed 2026-11-09 scope: implement/demonstrate scoped authenticated discovery using
controlled local HTTP/browser fixtures, then prepare a narrow RealWorld operation
packet. [Qualification](docs/SCOPED_DISCOVERY_VERIFICATION.md) owns the static-loopback
profile, exact fixture review, private sessions, guarded GETs, immutable original
claim/evidence and replay stop. No live authority, app-JS, arbitrary transports or
OS-isolation qualification. The [RealWorld packet](docs/REALWORLD_DISCOVERY_OPERATION.md)
is HOLD; its nine-criterion M0 stays pending and original seven/two selection survives.
Do not provision/contact RealWorld/public demos, mint live grants, execute generated
tests, run inference, deploy, stage, commit or push without corresponding explicit
permission. Preserve existing native/cart holds, credentials and prior evidence.
Existing M0-M5, graph/cursor, authority/custody and all 19 owners remain unchanged.

Earlier 2026-11-09 scope: assess enterprise application fit, finalize minimal A/B/C
onboarding/scope input, select source-backed self-hosted RealWorld article ownership,
and implement/demonstrate the smallest safe product gap. [Current assessment](docs/ENTERPRISE_READINESS.md)
records offline `inspect-application` and existing M0 ingestion, with proposed scope
and pending baseline. No target setup/access, auth/session resolution, browser run,
new model call, POM generation, generated execution, infrastructure or Git publication.
Existing M0-M5/cursor/graph/ledger contracts and all 19 owners remain. The actual M5
guest/full-surface subset cannot authorize this multi-user scoped execution; do not
relax it or fabricate qualification. No cart plan decision is implied. Credentials
and original cart proposals/evidence/consumed call/unknown hold remain untouched.

Earlier 2026-11-09 scope: improve source-grounded scenario planning, explicit coverage
checking and M1 review. A new live call is permitted only with a legitimate fresh
allocation preserving spent authority/unknown holds. The actual singleton cannot do
that; use the authorized operator-authored fallback, with no native ledger change.
[Current revision/comparison](docs/SCENARIO_QUALITY_VERIFICATION.md) records the five-case
operator-authored candidate pending human M1 review; the original real model proposal
remains unchanged and pending. No approval or rejection on the user's behalf. Stop at
the explicit human decision. Do not claim a new AI-quality result or begin POM/model
calls, generated execution, infrastructure, deployment, staging, commit or push.
Preserve original evidence, M0-M5 contracts, graph, 19 owners and secret boundaries.

The latest 2026-11-08 request explicitly authorized local-only programmatic parsing
of Models_Apis.md by a trusted helper, ephemeral ATS_GROQ_FIRST_CALL_KEY injection,
and exactly one existing Groq openai/gpt-oss-20b synthetic-cart operation. Dedicated
Free/no-paid account attestation, disclosure acceptance and a narrow experimental
human-review exception were confirmed. FIT-03 remains OPEN; no human audit is claimed.
[Actual result](docs/first-call/ACTUAL_RESULT.md): that one call is consumed, with
one durable receipt and an M1 plan pending human review. The actual proposal covers
2/5 authored behaviors and needs revision before plan approval or POM generation.
No retry, additional model call, paid escalation, provider fallback or automatic
plan approval is authorized. Next POM work is prepared only as a bounded task.

Credential values must never enter model context, stdout/stderr, logs, reports,
source, arguments, Git or persistent user/system environment/.env configuration.
The original Models_Apis.md must remain unmodified, ignored and untracked. Only
local programmatic access through the secret-free trusted helper is authorized;
do not open/print its contents. Ambiguous parsing fails closed. Only the current
approved provider's existing handle is injected into the fixed trusted child.

Reuse the existing LangGraph/services, M0-M5 contracts and V1/V2 evidence. Preserve
all 19 capability owners and the A-E working-product sequence. No generated host
execution, unqualified worker/target operation, dependency installation, CI activation,
infrastructure/deployment, staging, commit or push. Earlier stopped-preflight and
C38 working-diff permissions below are historical; this latest exact scope governs.

Historical C38 follow-up authorized correction of only four reproduced findings:
nested credential containment, ambient TLS key logging, late custody after recovery
quota exhaustion, and malformed HTTP-200 error accounting. Add permanent regressions,
run focused checks, one frozen full regression and the existing process demonstration,
then update affected verification/status documents and stop. Preserve the existing
V2 design, V1 records, graph and all prior contracts. This does not authorize C39,
another architecture/review cycle, actual credentials/model calls, staging, commit or push.

C38 authorized a bounded implementation and offline-verification working diff from
`558ced62cb76e462cda456f6e1aadbe316ec70f9`: correct blocking deadline observation
and pre-custody credential echo, complete the one-call native issuer/resolver/accounting
path in the existing V2 ledger and graph, and verify with fake HTTP/keys, local fixtures,
real-process races, the frozen full suite and an exact-parent continuation demonstration.
Preserve V1/V2 qualification records and M0-M5. Synthetic grants/budgets never authorize
live sends. Live admission requires separately reviewed genuine tokenizer/framing assets,
explicit live deployment authority and an exact single-use grant; none is issued here.
Do not read ATS_GROQ_FIRST_CALL_KEY or Models_Apis.md. No real inference, credential
provisioning/resolution, disclosure, live POM, generated execution, installs, CI activation,
infrastructure, deployment, staging, commit or push is authorized. Stop at the reviewed
working diff and the separate independent-review/first-operation gate in
[C38 verification](docs/PRODUCT_MODEL_EFFECT_VERIFICATION.md#c38-one-call-native-boundary-offline-qualification).

C37 is complete at `558ced62cb76e462cda456f6e1aadbe316ec70f9`; its one local
commit permission is exhausted. Its offline-only V2 grants/records remain qualification
evidence. The C36 authorization and results below are historical, not a renewed grant.

C36 is complete at `008c5a71f51b0639a3b0b3178bd5d16cd09de52d`; its one local
commit permission is exhausted. It authorized model-effect-v1 scenario admission,
settlement and offline verification only.
[Model-effect verification](docs/PRODUCT_MODEL_EFFECT_VERIFICATION.md) owns the additive
contract, commands, actual evidence and first-operation gate. C36's synthetic domain
remains qualification evidence, never live metering or operational authority. Its reviewed
checkpoint consumed its one-commit grant; a new conversation does not renew it. Current
C38 scope above governs this working diff and leaves M4/M5 dispatchers unchanged.

C35 is complete at `ed884cfdc8fec61f0e5c9ae6b309b7d5d9752142`; its one-commit
permission is exhausted. [C35 evidence](docs/PRODUCT_AI_PROPOSAL_VERIFICATION.md) and
all old dry-run/checkpoint formats remain binding for that offline path.

C34 consolidation/finalization is complete at
`9345ea4c0826acdceb5be3d2b3de587554dd9be2`; its one-commit permission is exhausted.
C31-C33 are also complete. [DECISIONS](docs/DECISIONS.md#accepted-constraints) preserves
past grants; dated instructions never authorize new work. Explicit latest user scope
governs this C38 increment and subsequent approval boundaries.

M0-M5 contracts remain binding within their approved subsets. M4 V1 is synthetic-only;
M5 P1 uses a fake supervisor and synthetic worker evidence, with no operational cutover
or real-worker qualification. [P2 readiness](docs/M5_P2_READINESS.md) remains a dated
HOLD; [M5 verification](docs/M5_VERIFICATION.md#p2-approval-prerequisites) owns the phase
gates. P2 provisioning, P3 adversarial fixtures and P4 owned-Lab execution each need
separately enumerated permission and evidence. All F01-F17 remain open on the separate
legacy runtime. Preserve all 19 capability owners and working-product/release gates.
Explicit new user instructions govern future scope; completed approvals grant no new
implementation, publication or infrastructure authority.
