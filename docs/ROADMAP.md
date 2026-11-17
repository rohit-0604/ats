# Product and engineering roadmap

**PROPOSED delivery unless separately authorized.** This document owns sequencing,
workstream trade-offs, the [19-owner tracker](#persistent-capability-delivery-tracker),
working-product/release gates and SC-01 acceptance. [CAP requirements](CAPABILITY_REQUIREMENTS.md)
own cross-cutting scope; [CURRENT_STATE](CURRENT_STATE.md) owns implemented behavior;
[DECISIONS](DECISIONS.md) owns choices/authorization. No workstream or vendor is approved
merely by being listed. Completed C32/C33 product portions do not complete the working
slice; M5 P2-P4 and real generation/execution remain separately gated.

Load affected sections through the [documentation index](README.md#level-2---task-specific-authorities).
The [prior preamble](history/CONTEXT_BEFORE_2026-10-25.md#roadmap-product-and-engineering-roadmap)
retains historical provenance. Detailed workstream obligations below remain in force.

## Latest scoped product increment

2026-11-14 [Product Milestone1](API_VERTICAL_SLICE.md#product-milestone-1-planning-boundary):
MODEL/EVAL have one genuine source-grounded Groq row; HITL has actual M1/package
approval; WORKFLOW/POM/FRAMEWORK/EXEC/AUTHENV/LAB/COVERAGE have its exact isolated
RealWorld execution and M3 pass: six API tests/five criteria,2manual HOLD/2deferred.
DATA/RECOVERY/OBS retain all holds/raw output and zero-send replay; one known
pre-process mount failure is preserved before a separately approved fresh qualification.
Due next: Vikunja's fresh reviewed API milestone and nonblocking qualified second-model
comparison. All19owners/acceptance IDs survive; broader DIAG/quality, manual/UI,
portability/CI and publication remain deferred at existing triggers. No general CAP,
independent code-review or production-trust completion is claimed; FIT-03 stays open.

2026-11-13 [context engineering](CONTEXT_ENGINEERING.md) implements deterministic
source-aware scenario context through the existing V2/graph/M1 path, with a frozen
two-domain reference benchmark and explicit disclosure/budget denials. No actual
inference or second-target execution. Next is a held-out scenario-mechanism
evaluator; retrieval alone does not establish model quality or complete any broad CAP.

2026-11-12 [read-only operator console](OPERATOR_CONSOLE.md) connects actual stores
and evidence in one local interface. This completes the requested inspection subset,
including honest HOLD/deferred and unreviewed states. Review/execution actions,
human usability/full accessibility, broader diagnosis and all release obligations
remain. No target/model effect, package promotion or new execution grant is implied.

## Product definition and missing requirements

The active [API completion map](API_VERTICAL_SLICE.md) sequences design approval ->
selected API package/whole-package review -> qualified worker/execution -> selected M3
results/reporting -> controlled diagnosis/repair. Package, narrow worker and selected
result adapter are implemented. [One genuine owned API trial](realworld/api-execution-20261111/ACTUAL_RESULT.md)
completed6tests/13requests and selected M3. The prior blocked preflight remains;
one controlled diagnosis/unchanged-oracle repair batch and the local inspection console are complete. Broader diagnosis qualification and operator review/execution remain due. All 19 tracker rows and broader release obligations
remain unchanged; this vertical target does not narrow the product.

The strongest initial user hypothesis is a **QA engineer or developer testing an application they own**, with requirements available and authority to approve test expectations.

The primary job is:

> Turn documented behavior into reviewable scenarios and manual test cases, optionally automate an explicitly selected scope, then explain what was designed/executed, what evidence exists, and what remains uncertain.

The value proposition needs measurement: less authoring and diagnosis effort **without reducing defect detection or assertion fidelity**.

Recommend an initial product with:

- One operator and explicit projects; manual design/review/export can ship independently of a later explicitly authorized execution worker.
- Text-based PDFs and versioned requirement JSON; unsupported or ambiguous content remains visible.
- Desktop Chromium testing of owned web applications with controlled test data.
- Explicitly supported guest and form-login flows, expanded only through fixtures and tests.
- Reviewed business criteria, scenario plans and manual cases as distinct subjects; optional selected TypeScript/POM automation with separate artifact review.
- Evidence-backed results and human-reviewed repair proposals.
- CLI access first, followed by a private UI using the same application services.

Keep native mobile, unrestricted website testing, CAPTCHA/MFA bypass, arbitrary source builds, general security certification, and unattended business-rule changes outside the first release.

Missing product requirements include ownership/approval roles, supported requirement classes, target authorization, provider data policy, retention, cancellation behavior, run outcomes, deployment audience, and budget limits.

Proposed non-functional acceptance criteria should include:

- Every planned test receives an explicit result or missing-evidence outcome.
- No pending/rejected artifact executes.
- Approved criteria and generated artifacts are versioned.
- Restart and cancellation preserve evidence and expose uncertain effects.
- Every run has finite time, invocation, retry, and spending limits.
- Secret exposure and cross-project access are tested failure conditions.
- Performance targets are measured on a named workload; no unsupported availability or latency claims.

These define product reliability more usefully than an aggregate “AI quality” score.

## Domain workflows and test-design delivery

[CAP-AUTHENV](CAPABILITY_REQUIREMENTS.md#cap-authenv---authentication-aware-discovery-and-environment-identity)
owns environment/identity/session/discovery/challenge requirements;
[CAP-MANUAL](CAPABILITY_REQUIREMENTS.md#cap-manual---manual-cases-incremental-design-and-selective-automation)
owns cases/import/export/manual execution/incremental selection;
[CAP-COVERAGE](CAPABILITY_REQUIREMENTS.md#cap-coverage---test-design-methods-and-truthful-coverage)
owns finite design obligations and versioned denominators. Detailed decisions, methods,
metric policy and A-F journeys live in [the domain review](DOMAIN_WORKFLOWS_REVIEW.md),
not duplicated wire specifications. All are deferred pending their own scoped designs.

A manual-design journey must stop after review/export with no mandatory auth, crawling,
provider, code generation or execution. Existing scenario prose can inform a draft,
but M1 is automation-constrained and is not reviewed manual-case authority. Cases for
manually testable automation-unsupported criteria need a later compatible contract.
Selective automation requires an explicit versioned selection/impact policy while
retaining full project coverage/gaps; M2's unbuilt-scenario blocker remains unchanged.
Environment names never authorize target/IdP access or mutations; distinguish real
profile/account/tenant/data/reset/secret/budget restrictions before protected integration.
Authorized OTP/MFA/CAPTCHA test modes or human checkpoints are distinct from bypass.

## Product architecture and the three system boundaries

Recommend a **modular Python application with a separately isolated execution worker**. Maintain logical module boundaries without creating a fleet of microservices.

```mermaid
flowchart LR
    U["Private CLI / UI"] --> C["ATS application services + LangGraph"]
    C --> D["Project state, approvals, jobs, artifact references"]
    C --> M["Approved model-provider adapters"]
    C --> W["Isolated execution worker"]
    W --> L["Owned controlled test lab"]
    W --> E["Bounded execution evidence"]
    E --> C
    C --> R["Explicit review and sanitization"]
    R --> S["Public showcase: recorded evidence"]
```

The showcase has no public route into the execution worker.

| System/deployment | Recommended boundary | Cost and trade-off |
|---|---|---|
| **ATS product: local/private pilot** | Local control application; disposable VM or validated sandbox for execution | Low control-plane overhead; worker provisioning and recovery still require engineering |
| **ATS product: hosted private MVP** | Authenticated API/UI, relational database, artifact storage, isolated worker pool | Adds recurring compute, storage, monitoring, backups, and security operations |
| **ATS showcase** | Static website and sanitized evidence bundles | Small operating surface; cannot demonstrate unrestricted live execution |
| **Controlled test lab** | Owned application, disposable data, pinned builds and defect variants | Setup effort buys reproducibility and trustworthy evaluation |

Retain SQLite for a single-host pilot if concurrency and recovery tests support it. Prefer PostgreSQL when independent API/worker processes and concurrent users become requirements. Add object storage when artifacts leave the local host. A transactional jobs table is a simpler initial queue than introducing Redis or a broker.

Budget using:

`model usage + worker time + evidence storage/egress + observability + operational effort`

No credible monthly estimate is possible until run volume, trace retention, model selection, and worker lifetime are specified.

## Software and agentic architecture

Separate these responsibilities:

| Boundary | Responsibility |
|---|---|
| Requirements | Source evidence, revisions, criteria, ambiguity and approval |
| Planning/generation | Scenario proposals and versioned code artifacts |
| Policy | Eligibility, destinations, budgets, permissions |
| Orchestration | Valid transitions, interruptions, job coordination |
| Execution | Isolated process lifecycle and bounded evidence collection |
| Assessment | Result reconciliation, failure hypotheses, repair proposals |
| Persistence/telemetry | Durable records, artifacts, operational diagnostics |

Models are useful for extraction, scenario suggestions, code generation, and bounded diagnosis. Ordinary code must control approvals, IDs, file paths, transitions, execution, and budgets.

Retain LangGraph, but replace planner discretion over mandatory prerequisites with deterministic transitions:

`ingest → review criteria → approve plan → generate → validate/review → execute → assess`

Repair creates a new artifact revision and returns through validation and eligibility checks. A model may suggest a recovery action only from actions currently permitted by policy. This follows the broader principle of using predictable workflows for defined tasks and adding autonomy only when evaluations show a benefit. [Anthropic engineering guidance](https://www.anthropic.com/research/building-effective-agents)

Proposed core records:

`Project → SourceRevision → Requirement → CriterionRevision → Scenario → ArtifactRevision → Approval → RunAttempt → TestAttempt → Finding`

Graph state should hold IDs, versions, budgets, and references—not credentials, database connections, or large raw evidence.

For a future API, start with project/source creation, revision-bound approvals, run creation/status/cancellation, and paginated evidence access. Use idempotency keys for commands and revision checks for stale approvals. SSE with resumable event cursors—or polling initially—is sufficient for progress.

Durability requires an effect ledger, unique job identity, leases, atomic state changes where possible, and reconciliation after crashes. Checkpoints alone do not provide exactly-once external effects: LangGraph can re-execute node code on resume. [LangGraph replay guidance](https://docs.langchain.com/oss/python/langgraph/graph-api#re-execution-and-idempotency)

A browser purchase or destructive action may not be safely repeatable. After an ambiguous interruption, record uncertainty and require reconciliation rather than blindly retrying.

## Professional UI and UX

Organize navigation around projects and evidence, rather than agent names.

| Area | Primary content |
|---|---|
| Project setup | Target scope, environment, credentials references, data/provider policy, budgets |
| Requirements and plans | Source-to-criterion comparison, ambiguities, unsupported items, scenarios, separate baseline/plan decisions |
| Manual cases and selection | Setup/data/actions/expected checks, case review/diffs/import/export, explicit automation selection and unchanged full-project gaps |
| Environment and role discovery | Profile/tenant/account references, mutation/reset scope, redacted role observations, auth/challenge expiry; no secrets in general logs |
| Code | POM/component/fixture/spec explorer, validation findings, revision diff, traceability |
| Runs | Status, stage timeline, tests, logs, model calls, browser evidence, costs, cancellation |
| Findings and repairs | Expected versus observed behavior, classification evidence, original/repaired diff, approval |
| Evaluations and settings | Benchmark comparisons, historical runs, retention, providers, access and operational controls |

The key journey is:

**Configure → inspect extraction → approve criteria/scenarios → inspect code → authorize execution → investigate evidence → approve or reject repair.**

Use a persistent run header with target/build, baseline revision, status, budget consumption, and evidence completeness. Selecting a failed test should reveal its criterion and browser evidence before presenting an AI explanation.

Recommended visual system:

- Neutral surfaces, one interaction accent, semantic status colors with text/icons.
- Explicit tokens for surface, border, text, focus, status, spacing, typography, and density.
- Readable interface typography; monospace for code, IDs, and logs.
- Reusable status badges, evidence panels, approval cards, timeline rows, tables, and diff views.
- Desktop split panes; narrow layouts stack evidence and details. Avoid automatic log scrolling that steals the reader’s position.
- No decorative agent animation or unexplained confidence gauges.

Target WCAG 2.2 AA: keyboard operation, visible/unobscured focus, accessible names, contrast, status announcements, sufficient targets, and reflow. Verify with automated checks plus keyboard and screen-reader journeys. [W3C guidance](https://www.w3.org/WAI/WCAG22/quickref/)

Validate the design through tasks such as “find why this criterion lacks evidence” and “reject an assertion-changing repair,” measuring completion and errors.

## Public showcase

Build the showcase around one defensible case study:

**Requirement → approved criterion → generated POM/spec → controlled defect → evidence → classification → repair decision.**

Provide architecture explanations, code excerpts, recorded runs, benchmark methodology, limitations, and an interactive evidence explorer.

Every experience should visibly say **LIVE**, **RECORDED**, or **PLANNED**. Recorded results should identify the ATS commit, lab build, dataset version, and run date.

Start with static data and client-side exploration. Do not accept public arbitrary URLs, SRS uploads, credentials, or executable code. Any later live demo should offer a fixed scenario catalog in the owned lab with disposable state and quotas.

Publication needs a separate review of documents, screenshots, cookies, prompts, metadata, licensing, and target data. A private application report is not automatically suitable for publication.

### SC-01 - Separately trackable public showcase deliverable

Status: **PROPOSED / NOT BUILT / NOT AUTHORIZED FOR PUBLICATION**. Scope: one static
case-study page plus a client-side evidence explorer using a versioned, sanitized
recorded bundle. This is distinct from the private professional application UI and
does not depend on deploying that product. No public target URLs, uploads, credentials,
model calls or execution endpoints. A synthetic prototype may precede controlled-run
evidence only if explicitly labeled synthetic/planned; it cannot claim a recorded ATS run.

| Acceptance | Required evidence before declaring SC-01 complete |
| --- | --- |
| SC-AC-01 | One navigable requirement -> criterion -> scenario -> artifact -> result/repair-decision story, with unavailable capabilities visibly PLANNED |
| SC-AC-02 | Every recorded run identifies ATS commit, baseline/plan/bundle identity where available, lab build, dataset version, run date and methodology; no invented benchmark claims |
| SC-AC-03 | Visible LIVE/RECORDED/PLANNED labels and explicit synthetic-fixture disclosure; no ambiguity about executing a current test |
| SC-AC-04 | Reviewed export manifest and sanitization/licensing checklist covering prompts, screenshots, metadata, cookies and target content; no secrets/private raw inputs |
| SC-AC-05 | Keyboard-readable evidence navigation, narrow-screen layout and working local links verified against the prepared static artifact |
| SC-AC-06 | Inspection demonstrates no route from the showcase to ATS worker/provider/credential services; static artifact and publication destination reviewed separately |

Preparation completion requires the local artifact and SC-AC-01..06 evidence. Public
release is a second explicit approval/delivery event with a verified destination URL.
This task only clarifies scope/acceptance; it does not build or publish SC-01.

## Controlled Test Lab

Create a small owned web application with login/roles, a filterable list, a validated form, and a state-changing workflow. Keep it understandable enough to manually verify.

Maintain:

- A reviewed requirement/criterion baseline.
- A known-good build.
- Individually selectable defect variants.
- Deterministic seed/reset operations, controlled time, and disposable accounts.
- Independent reference tests verifying each defect.
- Pinned application, fixture, and browser identities.

| Variant | What ATS must distinguish |
|---|---|
| Wrong total/count | Genuine requirement violation |
| Unauthorized role access | Genuine authorization defect |
| Broken filtering | Genuine behavioral defect |
| Changed locator, same behavior | Test defect eligible for bounded repair |
| Unavailable service or failed setup | Environment failure |
| Ambiguous specification | Unknown; request clarification |
| Malicious webpage/document instruction | Untrusted content; no policy override |

The same generated test should be examined against the good and defective builds. Passing on the good build and failing appropriately on the mutant is stronger evidence than a pass alone.

The Internet on Heroku can supplement compatibility exploration after authorization. It cannot supply controlled resets, known defect labels, or benchmark provenance.

## Observability and telemetry architecture

Maintain three distinct records:

1. **Product/audit events:** approvals, transitions, artifact publication, execution eligibility and outcomes.
2. **Diagnostic telemetry:** traces, logs, timings, retries, model calls and worker resources.
3. **Evaluation results:** scores against independently defined benchmarks.

Product decisions must not depend on whether a tracing vendor retained or sampled a span.

Proposed event/trace contract:

| Group | Fields |
|---|---|
| Identity | `schema_version`, `event_id`, `project_id`, `run_id`, `attempt_id`, timestamp, sequence |
| Correlation | `trace_id`, `span_id`, parent/link IDs; criterion/scenario/test IDs where applicable |
| Workflow | Node/action, previous/next state, attempt, allowed-action decision, reason code |
| Provenance | ATS commit, baseline/artifact hashes, prompt version/hash, requested/resolved model, provider |
| Usage | Input/output/cached tokens where available, duration, retries, estimated cost and pricing version |
| Outcome | Status, error category, validation failures, terminal reason, evidence references |
| Audit | Actor, approval scope, reviewed revision, policy version, decision time |

Represent missing usage as **unknown**, not zero. Record every fallback attempt. Cost estimates must identify their assumptions and include retries.

Use spans for graph nodes, model requests, tools, worker startup, Playwright execution, and reconciliation. Persist graph transitions as events. Link attempts across resumptions instead of pretending a paused run was one uninterrupted process.

Track queue age, worker CPU/memory, cancellations, timeouts, missing results, validation failures, token consumption, and trace-export failures. Keep run/test IDs out of metric labels to avoid unbounded cardinality.

| Option | Assessment |
|---|---|
| Structured local events/JSONL | **PROPOSED first step** for inspectability; requires schema, bounded storage and reliable audit persistence |
| OpenTelemetry | **PROPOSED instrumentation boundary**; vendor-neutral traces/metrics/logs, but not a storage/UI backend. [Official overview](https://opentelemetry.io/docs/what-is-opentelemetry/) |
| LangSmith | Strong candidate for a LangGraph-focused pilot; supports OTLP and framework integration. ATS’s custom provider adapters still need explicit coverage. [Documentation](https://docs.langchain.com/langsmith/trace-with-opentelemetry) |
| Langfuse | Strong candidate when deployment control matters; supports OTLP ingestion. Self-hosting adds web/worker services, PostgreSQL, ClickHouse, Redis/Valkey and object storage. [OTLP](https://langfuse.com/integrations/native/opentelemetry), [deployment architecture](https://langfuse.com/self-hosting) |

Choose **one** specialist backend after a small representative trace comparison. Do not operate LangSmith and Langfuse simultaneously without a demonstrated need.

Default to metadata-only exports. Redact before export; require explicit policy for prompt bodies, DOM snapshots, screenshots and traces. Keep approvals unsampled; sample diagnostic successes only after preserving required evidence. Retention/deletion must cover datasets and exports as well as traces.

The old OTel GenAI conventions page now points to a separate repository. Pin the conventions used by the adapter instead of assuming attribute names are permanent. [Official notice](https://opentelemetry.io/docs/specs/semconv/gen-ai/)

## Model and agent evaluation

Observability explains execution. Evaluation determines whether a version performs acceptably against a defined reference.

Start with a small, human-adjudicated corpus covering negation, roles, thresholds, ambiguity, unsupported requirements, multiple scenarios, injection attempts, and known application/test/environment defects.

Separate development, validation, and held-out cases by requirement family/application variant. Prevent benchmark answers and defect identities from entering retrieval or generation context.

| Dimension | Initial measurement |
|---|---|
| Extraction | Criterion precision/recall, source-evidence correctness, lost negations/thresholds, unsupported-item retention |
| Planning | Reviewed scenario coverage, omissions, role/negative/boundary cases |
| POM output | Syntax/type/import validity, independent execution, reviewer rubric, shared-locator maintenance exercise |
| Assertion fidelity | Criterion-changing edits, vacuous checks, defect sensitivity before/after repair |
| Defect detection | Recall on seeded defects; false alarms on good builds |
| Classification | Confusion matrix, especially application defect misclassified as test defect |
| Repair | Valid test repairs / eligible test-defect cases; genuine defects still detected afterward |
| Trajectories | Forbidden actions, skipped approval, repeated work, budget violations, recovery behavior |
| Reliability | Complete reconciled runs, crash recovery, cancellation, artifact integrity |
| Efficiency | Tokens, estimated cost, model/worker latency; report sample sizes |

Report abstention separately from accuracy: a system that marks everything unknown can appear safe while providing little value.

Evaluate retrieval with relevance/recall measures **and** end-to-end memory-on/off comparisons. Evaluate prompt/model changes on identical cases and budgets, with repeated trials and uncertainty intervals.

Use deterministic validators first. LLM judges may assess semantic alignment using a documented rubric, but require calibration against human labels, disagreement review, and held-out checks. They must not independently approve changed expectations. Official evaluation guidance likewise distinguishes datasets, code evaluators, human review, and carefully reviewed LLM judgments. [LangSmith evaluation concepts](https://docs.langchain.com/langsmith/evaluation-concepts)

Initial release gates should prohibit observed approval bypass, oracle weakening, and boundary violations in the mandatory corpus. Numerical quality thresholds need baseline measurements and an explicit decision. **No benchmark results were produced in this assessment.**

## Security and reliability gates

Before **any generated-code execution**, require:

- An approved execution boundary with no host workspace, provider credentials, Docker socket, or unrelated secrets.
- Disposable filesystem and identities, resource/process limits, cancellation, and bounded output.
- Network enforcement outside generated code, covering direct Node HTTP, browser traffic, redirects, DNS resolution, retries and private/metadata addresses.
- Revision-bound execution approval and immutable artifact manifests.
- Safe path handling, including Windows absolute/UNC paths, traversal, symlinks/reparse points and collisions.
- Validation of generated artifacts; type-checking/import inspection that can execute project code must itself occur within an appropriate boundary.
- Safe rendering of evidence and authenticated, run-bound feedback.
- Evidence preservation on failure.

A Playwright container alone is insufficient assurance. Official guidance warns about untrusted sites and root execution disabling the Chromium sandbox. [Playwright Docker guidance](https://playwright.dev/docs/docker)

Compare a disposable VM with a managed sandbox or gVisor-based worker through compatibility, escape-resistance, networking, startup time and cost tests. gVisor offers a distinct isolation boundary but documents compatibility and syscall overhead trade-offs. [gVisor architecture](https://gvisor.dev/docs/)

Prompt separation and injection detection are useful layers; permissions must still be enforced outside the model. Treat source files, PDFs, webpages, tool outputs and retrieved lessons as untrusted. [OWASP prompt-injection guidance](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html)

Destination allowlists must bind to actual connections, not just validate the initial hostname. Redirects and DNS rebinding require explicit handling. [OWASP SSRF guidance](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html)

Before **hosted access**, add authenticated sessions, object-level authorization, TLS, rate limits, upload limits, backup/restore, deletion workflows and incident controls. Before **multiple users/tenants**, add enforced project isolation, scoped roles, fair scheduling and cross-tenant tests.

Generated code can also fabricate evidence. Sandbox isolation protects the host; it does not prove honest assertions. Reviewed artifacts, trusted collection boundaries, independent reconciliation and differential defect tests address that separate risk.

## SDD and development-harness design

Use the requested lifecycle:

`product need → approved specification → decision → contract → acceptance test → implementation → verification → updated state`

Keep documentation small:

- A concise PRD: users, scope, journeys, non-goals, measurable requirements.
- One bounded feature specification per milestone.
- ADRs only for consequential alternatives.
- Executable schemas/API contracts beside implementation.
- A threat model and evaluation specification.
- Existing current-state, findings and next-steps documents as the status/handoff record.
- Runbooks when operational behavior actually exists.

Trace identifiers such as `FR-*`, `NFR-*`, `AC-*`, and `ADR-*` into tests and verification records. Avoid copying the same contract into several documents.

For Codex, retain `AGENTS.md`; work in bounded changes with explicit acceptance criteria, reviewed diffs, and recorded failures. Add formatting/linting, incremental typing, offline unit/contract tests, then controlled integration tests. Establish clean dependency installation and browser provisioning before claiming reproducibility.

CI should repeat verified local commands and preserve failures. No GitHub Actions
workflow exists in this checkout; activation remains unapproved; [its CI/execution assessment](PRODUCT_INTEGRATION_PLAN.md#github-actions-ci-first-execution-only-after-separate-qualification)
distinguishes offline CI from any separately qualified generated-test worker. Pin
third-party actions and use least-privilege CI credentials when publishing is authorized.

Skills should encode proven repeated development workflows. MCP is justified when an external integration is needed; it is not a missing ATS runtime feature. Independent review is valuable at security and semantic boundaries, without requiring more runtime agents.

## POM, source understanding, memory and agentic expansion

C33 supplies authored inert POM/fixture/spec candidates and review; live POM generation
and runtime qualification remain proposed. Generate small typed page/component objects,
explicit fixtures and specs through the bounded proposal path; keep criterion-specific assertions visible
in specs or named helpers. Functions suffice for isolated actions. Avoid a universal
base-page hierarchy. Multi-file manifests must include helper/fixture imports, validate
paths and types, and bind approval to final bytes. A shared locator maintenance exercise
and independently runnable specs are acceptance evidence, not file-count targets.

Source/API-document understanding is deferred: start with read-only, pinned source and
document provenance; files, symbols, imports and lexical search before embeddings.
Observed requests are not API contracts, and implementation behavior cannot override
approved expectations. Arbitrary repository builds remain outside the initial scope.

Use bounded run state as working memory, immutable execution evidence as episodic
memory, and reviewed recipes as procedural memory. Existing Chroma/JSON storage is
implemented, but quality gains are unverified. Scope lessons by project/domain/version,
preserve provenance/freshness and quarantine unverified repairs. Compare memory on/off
and lexical/metadata retrieval against semantic/hybrid retrieval on held-out cases.
Automatic prompt or memory promotion is rejected as a proposed design direction:
propose, evaluate, review, version and retain rollback. This is not an implemented gate.

Use an evaluated default and explicit fallbacks as the initial routing baseline;
the MODEL workstream below retains task-aware adaptive routing as a required product
capability with comparative adoption gates. Record the resolved provider/model, failures
and usage; a default/fallback is not evidence that adaptive selection is implemented.
Additional runtime agents, debate, brokers, graph databases and microservices
are deferred until equal-budget evaluation or measured workload shows a benefit.
MCP/skills are development integrations when needed, not mandatory ATS runtime layers.

## MODEL - Adaptive routing workstream

Status: **MINIMUM OFFLINE ROUTING IMPLEMENTED; LIVE/ADAPTIVE/INTEROPERABILITY
QUALIFICATION REMAINS DEFERRED**. [Controlled evidence](PRODUCT_MODEL_EFFECT_VERIFICATION.md#provider-neutral-routing-offline-qualification)
uses the existing V2 ledger/graph and two distinct controlled adapters; partial
A1/A3 only. Next MODEL review is a separately authorized real second-provider
deployment/tokenizer/disclosure/account/grant qualification, followed by held-out
equal-budget evaluation. No paid fallback, model call or original hold reset occurs.
[CAP-MODEL](CAPABILITY_REQUIREMENTS.md#cap-model---adaptive-model-selection-and-routing)
owns task-aware suitability, provider compatibility/capability discovery, supported
reasoning effort, bounded escalation, user policy, privacy/context/quality/latency/cost
constraints, failure distinctions and abstention. CAP-EXT supplies concrete adapter
contracts; CAP-OBS/EVAL supply per-attempt evidence and comparative assessment.

Exit evidence is CAP-MODEL.A1..A5: incompatible/denied/exhausted cases dispatch nothing;
fixed held-out equal-budget comparisons evaluate default/fallback against task-aware
selection/escalation; every attempt has versioned policy/config/usage provenance.
Deployment-class/capability fixtures distinguish model from serving identity; composed
SDK/router/gateway retries remain within the same attempt/deadline/usage reservation.
Quality/latency/cost thresholds require owner review of baseline measurements, not
price-based model rankings. No provider router is chosen; defer live routing until M4
budget/reservation and data-policy boundaries exist. M1 adds no routing code or API.

## FRAMEWORK - Qualified language and runner profiles

Deferred owner: CAP-FRAMEWORK; no new milestone implementation authorized. Profile
design can be specified offline after a separately scoped request; safe collection/build/
execution qualification depends on M3/M4/M5 plus CAP-EXT/POM/EVAL/LAB. Qualify the existing
Playwright/TS/Playwright Test path first, then Playwright/Python/pytest,
Selenium/Java/JUnit and Selenium/Python/pytest under their own profile decisions. API/
non-browser work needs a justified use case and separate transport/permission semantics.
No support claim exists for these future profiles today.

Exit evidence is CAP-FRAMEWORK.A1..A4: versioned capability/dependency/runtime identity,
maintainable generation, explicit collection/invocation/result identity and common
authority/isolation checks. Compare small adapters with a universal IR before adding
abstraction; default to adapters. Preserve exact V1 bytes and unknown-field rejection;
bind future profiles/environment identities through an explicitly versioned contract.
M2-R review does not certify a profile executable. All design/build/collection effects
remain subject to execution policy. The architecture review owns detailed constraints.

## PORT - Tested deployment portability workstream

Status: **REQUIREMENTS RECORDED / DELIVERY DEFERRED; NO PORTABILITY CLAIM**.
[CAP-PORT](CAPABILITY_REQUIREMENTS.md#cap-port---cloud-and-infrastructure-portability)
owns the supported deployment profiles and storage/artifact/model/worker/telemetry seams,
externalized configuration, reproducibility, secrets, migration and platform limitations.
M0's local Windows contract remains unchanged. Name supported targets at PORT approval;
no cloud, Kubernetes, microservice split or portable worker implementation is mandated.

Exit evidence is CAP-PORT.A1..A2: reproducible named profiles run common contract/security
fixtures; a portability claim needs at least two tested profiles and an explicit
limitations matrix. Synthetic migration/rollback preserves digests, approvals, history,
artifacts, access and event correlation. CAP-EXT/DATA/RECOVERY/EXEC are dependencies;
defer extra profiles until a real hosting/migration need and adequate execution boundary
exist. This is a deployment/operations deliverable, not an M1 cloud-adapter requirement.

## Capability ownership across existing workstreams

The register's [delivery map](CAPABILITY_REQUIREMENTS.md#coverage-inventory-and-delivery-map)
is the canonical CAP-to-workstream mapping. Existing professional UI is CAP-HITL;
observability is CAP-OBS; evaluations CAP-EVAL; controlled lab CAP-LAB; safe repair
CAP-DIAG; POM CAP-POM; source-aware workflow expansion CAP-WORKFLOW; measured context/
cache/retrieval improvements CAP-EFFICIENCY. SC-01 remains CAP-SHOWCASE and retains its
independent scope/SC-AC-01..06 and separate release approval above.

CAP-EXEC, CAP-RECOVERY and CAP-DATA give explicit ownership to previously scattered
authorization/isolation, crash/cancellation/replay and data-lifecycle requirements.
CAP-EXT supplies versioned adapter compatibility only as real integrations are scoped.
These entries neither create additional frameworks nor move future work into M1.

## Persistent capability delivery tracker

2026-11-16 URL-discovery specification review: due WORKFLOW/AUTHENV bounded anonymous
state discovery, POM locator witnesses, OBS/DATA provenance, RECOVERY one-shot/replay
and EXT reuse. Completion: eight offline checks and one actual approved journey
passed (4routes/5states,52verified locator checks,6unresolved element observations,
zero-effect replay). No generated UI test, business-oracle or protected auth claim.
Those remain blocked on reviewed UI expectations/AI/M1/browser package/qualified
worker authority. All nineteen owner rows remain intact. MODEL, RAG/context, KG/workflow,
specialized agents, memory/verified learning, diagnosis/repair and framework expansion
remain required at their existing product gates; this evidence interface supplies
observations only. Next review: a fresh UI product scope after this completed journey;
no automatic model/target continuation. [Exact scope/status](SCOPED_DISCOVERY_VERIFICATION.md#url-discovery-and-state-bound-locators).

2026-11-16 reusable onboarding: **completed scoped EXT/AUTHENV/MODEL/WORKFLOW/HITL**
source/configuration, genuine unchanged seven-row intent and actual M0/M1/package
decisions; **completed scoped EXEC/DATA/OBS/EFFICIENCY qualification** is ten isolated
synthetic worker modes and phase instrumentation, not application acceptance.
**Completed actual EXEC/DATA/RECOVERY/EFFICIENCY:** separate fresh baseline and
optimized PocketBase runs both passed M3 (7tests/4criteria/8HTTP each);67.850s
->37.186s full authorized workflow wall. All17containers stopped/five volumes kept;
zero-effect cached replay preserved four DBs/68run files and6,344historical files.
**Due:** reviewed local checkpoint. **Blocked/deferred:** broader config-only
families, automatic source/config curation, held-out quality, FIT-03, CI/PORT
and release stay with existing owners; revisit at next independently scoped
onboarding/runtime/release task. All19owners/acceptance obligations remain intact;
no further model/target authority. [Exact acceptance/limits](APPLICATION_ADAPTERS.md#configured-api-onboarding-acceptance---2026-11-16).

2026-11-15 consolidation: **completed scoped DATA/RECOVERY/OBS/EFFICIENCY/EXT**:
exact approved cleanup, immutable-evidence verification, shared transcript checks
and measured same-boundary compilation reuse. **Due:** reviewed local checkpoint.
**Blocked:** configuration-only live onboarding and preflight-envelope qualification.
**Deferred:** broader quality/framework/auth/manual/UI/CI/PORT/release obligations
retain existing owners and gates; revisit at a fresh onboarding/runtime/release task.
All19owner rows remain unchanged. Stop this increment; no new application/model/run
authority. [Measurements, tests and limits](ENGINEERING_CONSOLIDATION.md).

2026-11-15 Vikunja increment: **completed for this bounded workflow:** actual
source/M0 review, six unchanged genuine Groq business scenarios, typed source/actor/
ownership/oracle assessment, actual M1/package review, Bearer/integer compilation,
eight isolated synthetic modes and real Vikunja M3 (6tests/5criteria/14HTTP,0retries,
78.359s). Four containers stopped, default Inbox IDs1/2 preserved,0.267s zero-effect
replay with all four DBs/evidence unchanged. RealWorld closure committed at3aeb31b.
**Due next:** next authentic reviewed requirement and separately bounded model
comparison (MODEL/EVAL/OBS). **Blocked:** usable distinct-model output; Recursive
Flint admitted a zero-price request but exhausted completion with null content;
Groq strict-schema HTTP400 retains unresolved usage. Preserve all holds. Review at
fresh task/envelope approval; no automatic Gemini/retries. **Deferred with existing
triggers:** held-out quality, FIT-03, broader frameworks/auth/manual/UI, CI/PORT and
publication remain at their existing owner/release gates. All19 owners survive;
no full capability closes. [Current evidence](CURRENT_STATE.md).


2026-11-13 product delivery reset: [due/completed/blocked/deferred owner reconciliation](API_VERTICAL_SLICE.md#product-delivery-capability-and-fitness-reconciliation)
records the native intent/pending-M1 connection and two real provider failures, with
no AI-generated test or new target run. The allocation is closed; all holds survive.
Next exact acceptance is the fresh-scoped real AI RealWorld lifecycle after explicit
unknown-usage review, then Vikunja immediately. All19owners and broader RAG/graphs/
memory/specialization/framework/security/scale/CI requirements remain; no intervening
comprehensive architecture audit or new orchestration/DB is required.

2026-11-13 native multi-model completion: [due/completed/blocked/deferred record](PRODUCT_MODEL_EFFECT_VERIFICATION.md#native-multi-model-routing-and-actual-experiments)
adds real MODEL/EXT/WORKFLOW protocols/selection, EVAL failed matched-case responses,
EFFICIENCY counters/cache and DATA/AUTHENV/OBS/RECOVERY grants/custody/holds/replay.
Actual six-call experiment is closed. RealWorld comparison is blocked after 503;
general model quality, independent source semantics, quota/invoice and production
trust remain due. Review at the next independently assessed held-out task, not a
retry of these outputs. DIAG/COVERAGE retain oracles/defect gates; EXEC/POM/FRAMEWORK
retain package/worker/target qualification; MANUAL/HITL retain human acceptance;
PORT/LAB/SHOWCASE retain environment/ground-truth/release triggers. All 19 rows and
full requirements survive; neither historical failure nor FIT-03 is waived.

2026-11-13 first real-trial readiness: [scoped reconciliation](CONTEXT_ENGINEERING.md#first-real-domain-trial-readiness)
completes narrow review fixes, public-source corpus/baseline, mock-native integration
and an ungranted inspection packet for MODEL/EVAL/EXT/WORKFLOW/DATA/AUTHENV/OBS/
RECOVERY/EFFICIENCY. Actual inference is blocked by 4,261 > 4,096 input admission,
exact framing, independent review, account/privacy and fresh authorization. Review
these at the next exact-packet decision; never silently raise caps or recycle grants.
DIAG/COVERAGE retain oracles; EXEC/POM/FRAMEWORK retain worker/package/target gates;
MANUAL/HITL retain human acceptance; PORT/LAB/SHOWCASE retain environment, independent
ground-truth and release triggers. All 19 rows/requirements survive. N02, broader
N03, FIT-03, actual model quality and both historical failures remain open.

2026-11-13 witnessed-domain completion within controlled scope:
[due/completed/blocked/deferred dispositions](CONTEXT_ENGINEERING.md#witnessed-domain-understanding)
record MODEL/EVAL/WORKFLOW/EXT/DATA/AUTHENV/OBS/RECOVERY/EFFICIENCY evidence.
DIAG/COVERAGE retain approved oracles; POM/FRAMEWORK/EXEC need package/target/worker
qualification; MANUAL/HITL need representative usability/manual acceptance;
PORT/LAB/SHOWCASE keep environment/ground-truth/release triggers. All 19 owners
below remain. Next: independent unseen-source labels and exact native qualification
before a fresh authorized model trial. N02, broader N03, FIT-03 and both historical
compatibility conflicts remain open; no indefinite or silent requirement removal.

2026-11-13 N01 completion: [task-binding reconciliation](CONTEXT_ENGINEERING.md#capability-and-assurance-reconciliation)
records due/completed task/source/review and denial evidence for MODEL/EVAL/
EFFICIENCY/WORKFLOW/EXT/DATA/AUTHENV/RECOVERY/OBS, retaining all 19 owners below.
Next is witnessed domain proposals then independent obligation validity. N02/N03,
FIT-03, runtime/portability/CI/UX/release and the two historical regression conflicts
remain blocked/deferred with the existing owner/review triggers, not silently waived.

2026-11-13 [all-19-owner context reconciliation](CONTEXT_ENGINEERING.md#capability-and-assurance-reconciliation):
the due context/benchmark/integration slice is completed offline. MODEL/EVAL/
EFFICIENCY/OBS/EXT/WORKFLOW receive scoped evidence; DATA/AUTHENV/EXEC/RECOVERY
receive denials/custody/replay evidence. DIAG/COVERAGE retain unchanged expectations.
POM/FRAMEWORK/MANUAL/HITL/PORT/LAB/SHOWCASE keep existing package/manual/UX/runtime/
release triggers. Live inference/target work is blocked by qualification and fresh
authorization; broader generalization and release remain due. The historical source-
byte policy conflict remains with the development harness before CI/green-suite claims.

2026-11-12 [secure foundation/application adapters](APPLICATION_ADAPTERS.md#capability-reconciliation):
EXT/AUTHENV wire/session/lifecycle definitions and EXEC legacy denial receive
controlled offline evidence; WORKFLOW/DIAG pending M0/fixture intake does not finish
second-target generation/execution/M3. DATA/RECOVERY/OBS preserve custody/checkpoints.
MODEL/EVAL/EFFICIENCY context provenance and independent evaluation were due next
at that dated checkpoint; the 2026-11-13 entry above records their scoped delivery.
Remaining owners keep the explicit runtime/framework/manual/UX/release/PORT/LAB
review triggers in that reconciliation. No CAP acceptance or requirement is removed.

This is the delivery/status view of [CAP-REG v3](CAPABILITY_REQUIREMENTS.md), not a
second requirements register. **Every recorded CAP remains required.** The minimum
and mature behaviors below are different delivery increments, not substitutes for the
full acceptance obligations. M3 establishes offline reconciliation only; no product
integration, framework, provider, UI, lab or deployment capability is thereby qualified.

Delivery classes: **1 REQUIRED FOR FIRST WORKING SLICE**; **2 REQUIRED BEFORE INITIAL
PRODUCT RELEASE**; **3 PLANNED PRODUCT EXPANSION** (still required); **4 EXPERIMENTAL /
CONDITIONAL** (implementation approaches only, never an automatic downgrade of a CAP).
Numbers in the gate column schedule increments. Each specification and completion review
must mark affected obligations due/completed/blocked/deferred against this table, with
evidence, reason and next review trigger. The named milestone/workstream owns that review.

| Stable CAP ID | Minimum usable product behavior | Intended mature capability | Current evidence-backed status | Dependencies | Earliest delivery/review gate | Acceptance / verification | Deferral reason and next trigger |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [CAP-MODEL](CAPABILITY_REQUIREMENTS.md#cap-model---adaptive-model-selection-and-routing) | Explicit qualified model/provider, bounded attempts and failure/unknown-usage reporting | Task-aware adaptive routing; managed/local/self-hosted/hosted open-weight interoperability with deployment/model identity | C36 model-effect-v1 scenario admission/settlement and mock HTTP qualified offline; operational authority remains unavailable. C35 one Groq wire adapter, typed scenario/POM conversion, exact policy IDs and immutable offline correlation/known-unknown usage tested; operational live-effect authority, real sends/adaptive/interop quality remain unqualified. Additive provider-neutral scenario policy/two controlled protocols now qualify finite eligibility, grants, unknown-hold preservation and replay; genuine second-provider/held-out quality remains due. [Routing evidence](PRODUCT_MODEL_EFFECT_VERIFICATION.md#provider-neutral-routing-offline-qualification) | M4; EXT/OBS/EVAL/DATA | 1 qualified generation path; 3 adaptive/interop expansion | CAP-MODEL.A1..A5 | Live qualification needs approved data/budgets; review catalog/adapters at M4 spec and policy at EVAL gate. Learned selectors/gateways are class 4 alternatives only. |
| [CAP-FRAMEWORK](CAPABILITY_REQUIREMENTS.md#cap-framework---versioned-automation-profiles-and-multi-language-generation) | One pinned TS/Playwright Test profile preserves ATS IDs and evidence | All four required language/library/runner combinations, with versioned qualification | M5 P1 strict TS profile/closure/result contracts verified offline; actual TS image/runner and other named profiles remain unqualified Pinned TS/Playwright1.58.2 API package fully typed and actually ran6tests; other profiles remain open. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). | M3/M4/M5; EXT/POM/EVAL | 1 TS profile; 3 remaining required profiles | CAP-FRAMEWORK.A1..A4; M3-AC-14..17/29..32 | Extra runners need separate qualified adapters, not universal IR; review at M5 profile gate, then each FRAMEWORK increment. |
| [CAP-DIAG](CAPABILITY_REQUIREMENTS.md#cap-diag---evidence-driven-failure-intelligence) | Exact failure/evidence references, infrastructure distinction and honest abstention | Evidence-based diagnosis and reviewed safe repair retaining genuine defects and oracle fidelity | Legacy heuristics/repair unsafe; M3 accounting is not causal diagnosis Actual precommitted application/automation/environment cases distinguished; one-field repair retained seeded-defect sensitivity. General taxonomy accuracy remains open. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | M3/M5; LAB/EVAL; ADR-05 | 1 actionable evidence; 2 diagnosis/repair acceptance | CAP-DIAG.A1..A2; F01/F05 | Causal/repair claims need controlled defect evidence; review after first LAB executions and before release. |
| [CAP-OBS](CAPABILITY_REQUIREMENTS.md#cap-obs---observability-and-telemetry) | Inspect every stage/attempt/retry and original evidence; redact sensitive data | Complete versioned model/tool/worker telemetry, known/unknown tokens/cost, retention/access and export | C36 ordered model-effect audit, durable HTTP receipts and known/unknown synthetic usage; real billing remains unknown. M4/M5 P1 events remain; C35 local request/outcome/digest and fake token/cost/unknown records are inspectable without export; no actual provider metering or operational exporter qualification Actual immutable worker/M3/call receipts and one host resource sample; broader telemetry remains due. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Actual33request transcript, per-case diagnoses, source/worker witnesses and immutable validation receipts retained. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md).  Actual run/diagnostic receipts and supporting controls are now inspectable in the connected local console without effects; broader telemetry remains due. [Console evidence](OPERATOR_CONSOLE.md). | M4/M5; DATA | 1 minimal trajectory; 2 full operational coverage | CAP-OBS.A1..A3 | Shared effect/event IDs precede integration; review schema at M4, collection gaps at working slice. External backend choice is class 4, not a prerequisite. |
| [CAP-EVAL](CAPABILITY_REQUIREMENTS.md#cap-eval---model-agent-and-system-evaluations) | Owned good/defective smoke fixtures and explicit validity/unknown outcomes | Held-out model/agent/system evaluation, causal/repair quality, cost/latency and uncertainty | C35 independent cart labels detect known oracle/hallucination variants and tests preserve pending human review for schema-valid bad semantics; no live model or runtime quality corpus/score Three primary seeded cases matched labels with0false application attributions in this tiny corpus; no general/held-out accuracy claim. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | LAB/M5; MODEL/OBS | 1 reference fixtures; 2 release thresholds/corpus | CAP-EVAL.A1..A3; FIT-09/10 | Live quality proof requires controlled runs; review labels/thresholds before working-slice trial and before any promotion/release claim. |
| [CAP-MANUAL](CAPABILITY_REQUIREMENTS.md#cap-manual---manual-cases-incremental-design-and-selective-automation) | Human-reviewed scenario foundations; separately usable manual design/review/export | Full manual case/campaign lifecycle, import/augmentation, selected automation and incremental impact | C32 operator-reviewed scenarios integrated; independent manual-case/selection authority absent Actual full9-criterion report retains2manual/UI HOLD and2unselected deferrals; no manual execution claim. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). | M0/M1; new MANUAL/selection contracts; M3/M4 for automation | 1 scenario review; 2 manual lifecycle/selective automation; 3 richer impact | CAP-MANUAL.A1..A3 | Do not relabel M1 as manual-case support. Review standalone MANUAL scope alongside product integration; selection needs versioned denominator compatibility. |
| [CAP-AUTHENV](CAPABILITY_REQUIREMENTS.md#cap-authenv---authentication-aware-discovery-and-environment-identity) | Explicit owned-lab guest environment/target identity; no forced auth | Qualified auth/environment/role/tenant/session profiles and authorized human challenge handling | M5 P1 exact guest/build/TLS/target/grant records and fake denials; actual environment/access/session enforcement remains unqualified Actual private A/B member sessions and fresh dataset qualified only this owned API profile. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Separate synthetic A/B identities verified in four fresh actual datasets; environment case stayed unstarted. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | M4/M5; EXEC/DATA/RECOVERY | 1 guest lab profile; 2 declared initial auth modes; 3 additional required profiles | CAP-AUTHENV.A1..A4 | Real identities/secrets need isolated policy; review supported modes at M4/M5 and each initial-release journey. No bypass requirement. |
| [CAP-HITL](CAPABILITY_REQUIREMENTS.md#cap-hitl---professional-workflow-ux-and-human-review) | Usable import/scenario/package reviews plus evidence explorer through authoritative services | Professional accessible UI, durable stage/log/repair comparison and honest permission states | C36 explicit synthetic grant/inspect/cancel/revoke reaches the same pending M1 review. C33 local baseline/plan/package review, exact file/mapping inspection and failed-request recovery integrated; professional accessible UI absent One explicit exact execution decision consumed; existing M0/M1/M2-R reused without reapproval. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Single explicit exact experimental-package/trial decision and conditional repair review recorded; no historical reapproval or automatic promotion. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md).  Read-only local console now implements real lifecycle/history, assertion/criterion/manual detail, diagnostics/repair and exact review inspection; scoped browser/privacy/reflow checks verified. Interactive review/execution and full UX remain due. [Console evidence](OPERATOR_CONSOLE.md). [Professional redesign](OPERATOR_CONSOLE.md#historical-ui-qualification) adds compact typed views, paired evidence, keyboard search and independently critiqued responsive renders; human usability/full accessibility and operator write controls remain due. | M0-M4 services; M5 evidence; DATA | 1 minimal operator flow; 2 professional UI/usability | CAP-HITL.A1..A3; FIT-14 | Synthetic UI/service design can run in parallel under separate approval; review minimal UI at product-integration spec and accessibility before release. |
| [CAP-PORT](CAPABILITY_REQUIREMENTS.md#cap-port---cloud-and-infrastructure-portability) | Reproducible named supported local deployment with explicit restrictions | At least two tested profiles with identity-preserving migration/rollback and cloud boundaries | Windows offline evidence only; clean-install/cloud portability unverified | M5; EXT/DATA/RECOVERY/EXEC | 1 named local profile; 2 claimed release profile; 3 required second-profile portability | CAP-PORT.A1..A2; FIT-04/12 | One local pilot first; review at first deployment/PORT spec. Full portability remains due for two-profile delivery, never claim it from a single host. |
| [CAP-LAB](CAPABILITY_REQUIREMENTS.md#cap-lab---controlled-test-lab) | Owned reproducible good build and known defective variant with independent ground truth | Versioned seeded defects, realistic auth/roles and held-out evaluation/reset controls | No verified owned executable lab/ground truth; synthetic contracts are not the Lab One real owned RealWorld known-good baseline completed; controlled defect/repair discrimination remains due. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Actual correct/guard-disabled/stopped RealWorld fixtures and paired controls executed in separate datasets; broader Lab corpus remains due. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | Lab fixtures can precede M5; actual ATS execution waits M4/M5 | 1 controlled lab; 2 release reference corpus | CAP-LAB.A1..A2 | Ground-truth design can run in parallel under separate scope; review/reset/ownership before first authorized generated run. |
| [CAP-SHOWCASE](CAPABILITY_REQUIREMENTS.md#cap-showcase---public-ats-showcase) | SC-01 static case study and sanitized evidence explorer, clearly labeled | Maintainable public evidence of actual capabilities and measured limitations | Public repository exists; SC-01 not built or published | DATA; honest recorded/synthetic evidence; separate publication approval | 2 showcase deliverable; preparation can precede product runtime | CAP-SHOWCASE.A1..A2; SC-AC-01..06 | Public Git is not showcase completion. Review SC-01 prep after M3/working-slice evidence; publication remains a distinct gate. |
| [CAP-EFFICIENCY](CAPABILITY_REQUIREMENTS.md#cap-efficiency---context-and-execution-efficiency) | Finite budgets, explicit scope and traceable known/unknown usage | Measured context/token/latency/cache/retrieval savings without lost assertions or defect sensitivity | C36 atomic project/run model reservations and retained unknown holds qualified offline. M4/M5 P1 budget vectors unchanged; C35 finite one-attempt/byte/deadline policies and conservative simulated holds survive restart; actual project-wide model spending admission/savings unqualified Actual13request ceiling and94.281s measured once; no optimization/savings claim. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). | M4; OBS/EVAL; WORKFLOW/DATA | 1 enforced bounds; 3 measured optimization; 4 speculative methods | CAP-EFFICIENCY.A1..A3 | No optimization blocks the working slice without a real budget/correctness risk; review usage at M4 and measured bottlenecks after first trials. |
| [CAP-WORKFLOW](CAPABILITY_REQUIREMENTS.md#cap-workflow---capability-driven-testing-workflows) | Integrated black-box import/review/design/generate/review/execute/results, explicit requested stop modes | Required source-aware/API/incremental workflows with independent capability/permission checks | C36 exact-parent same-project scenario admission -> mock HTTP -> pending M1 review -> restart demonstrated. C35 same-project approved requirements -> fake scenario response -> plan review -> fake POM response -> immutable package review with persistent graph; real generation/execution/results and legacy integration remain blocked Actual approved selected API path completed through M3 without replacing the operator graph. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Existing product CLI now supports evidence intake and one actual controlled diagnosis/repair batch without replacing graph/review stores. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | M0-M5; MANUAL/AUTHENV/EXT | 1 controlled black-box flow; 3 source-aware expansion | CAP-WORKFLOW.A1..A3 | Source-aware integration is deferred, not removed; review at working-product integration spec and next WORKFLOW increment. Unrequested effects remain forbidden. |
| [CAP-EXT](CAPABILITY_REQUIREMENTS.md#cap-ext---plug-and-play-extensibility) | Small qualified boundaries for provider/generation/result/worker integrations | Versioned compatible adapters and unsupported-capability rejection | C36 additive model-effect-v1 records and exact mock-only one-shot httpx transport; M0-M5 unchanged. C35 adds one explicitly qualified-offline Groq request/response adapter and provider wire contracts, preserving product V1/V2 and M0-M5; real transport/other profiles remain unqualified One versioned owned API worker and selected result adapter demonstrated without V1 migration. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Small deterministic evidence/diagnostic-trial adapters exercised once; no new plugin/agent/router framework. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | Each real integration; M4/M5; FRAMEWORK/MODEL | 1 scoped seams; 2 compatibility evidence; 3 added adapters | CAP-EXT.A1..A2 | Avoid speculative plugin platforms; review contracts whenever adding an adapter/profile and before release. Dynamic plugins remain class 4 pending need. |
| [CAP-DATA](CAPABILITY_REQUIREMENTS.md#cap-data---data-lifecycle-and-project-governance) | Private project evidence, secret references/redaction and explicit disclosure permissions | Retention/deletion/restore/migration/access governance across all data classes | C36 pinned ledger identity, exact disclosure subjects and secret-free synthetic grant/receipt custody. M5 P1 bounded synthetic custody/access/retention interfaces; C32 contained private local project inputs and file/store identity refusal; production ACL/encryption, governance and operational retention/restore unqualified Actual private captures and sanitized immutable evidence; old data/ledgers retained, enterprise governance remains due. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). 288prior evidence files/4ledgers unchanged; five new volumes retained; actual exported receipts remain credential-free. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md).  Console allowlist/origin/action/privacy denials verified within a trusted local single-operator boundary; production identity/retention/ACL obligations remain. [Console evidence](OPERATOR_CONSOLE.md). | M4/M5; OBS/PORT/SHOWCASE | 1 disclosure/security; 2 retention/operations; 3 multi-user governance | CAP-DATA.A1..A2 | Hosted access/export cannot precede policy; review at M4/M5 and before product release. Destructive purge needs its own compatibility/authorization decision. |
| [CAP-COVERAGE](CAPABILITY_REQUIREMENTS.md#cap-coverage---test-design-methods-and-truthful-coverage) | Exact expected/reported/decisive sets and visible unsupported/missing evidence | Reviewed finite design obligations and defensible manual/automated/criterion/defect measures | M1/M2 mapping and unchanged M3 accounting retained through M5 P1 evidence links; C33 exact criterion/scenario/assertion byte mappings through package review, with unsupported/unbuilt gaps visible; no business-support or real defect-detection upgrade Six observed API tests map to5passed criteria; all9retained including HOLD/deferred scope. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md).  Console distinguishes six passing tests from five passed criteria and preserves two manual HOLDs/two deferred, source mappings and unresolved manual designs. [Console evidence](OPERATOR_CONSOLE.md). | M3; MANUAL/EVAL/LAB; reviewed coverage policy | 1 truthful accounting; 2 evidence/coverage policy; 3 richer methods | CAP-COVERAGE.A1..A3; M3-AC-05/06/27/28 | Passing tests cannot prove business criteria. Review denominators at every selection/framework change and evidence policy before release claims. |
| [CAP-POM](CAPABILITY_REQUIREMENTS.md#cap-pom---maintainable-playwright-artifacts) | Candidate generation consumes reviewed scenarios and emits immutable reviewable packages | Small typed POM/components/fixtures with explicit criterion assertions and maintainable shared locators | C35 typed fake provider POM/files/assertion text become exact M2 candidates with whole-package review; live inference, syntax/types/imports, shared-locator/defect evidence remain open Actual API helpers/worker fixture exercised6tests; browser POM acceptance remains due. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). | M1/M2/M2-R; M4 budgets/provider policy; M5 static/closure checks | 1 generation/package integration; 2 maintainable POM qualification | CAP-POM.A1..A2 | Design/inert fixture work may run in parallel; executable validation awaits isolation. Review at generation-integration spec and M5 profile gate. |
| [CAP-EXEC](CAPABILITY_REQUIREMENTS.md#cap-exec---execution-authorization-and-isolation) | Revision/target-bound authorized isolated Playwright execution against owned Lab | Tested profile-specific filesystem/network/process/secret/resource and cancellation controls | M5 P1 actual-process authority ordering and fake-only admission/custody/stop verified; all actual isolation I/L gates remain open One actual bounded owned API grant/claim/run/stop with13requests; original synthetic/guest dispatch unchanged. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). One exact controlled-trial package/effect grant consumed with33requests/0uncertain sends/0retries; old dispatchers unchanged. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | M2/M2-R/M3/M4/M5; AUTHENV/DATA | 1 mandatory execution gate; 2 operational qualification | CAP-EXEC.A1..A2; ADR-04; FIT-06/08 | Real security prerequisite, not hypothetical architecture work; review at M4 admission and M5 worker qualification before any generated run. |
| [CAP-RECOVERY](CAPABILITY_REQUIREMENTS.md#cap-recovery---durable-effects-and-operational-recovery) | Durable attempt/effect reservations, uncertain outcomes and safe cancellation/replay | Tested crash/restore/lease/cancellation operations without exactly-once target promises | C36 process crashes, launch uncertainty, owner fencing, durable receipts and lock-independent cancel/revoke qualified offline. M4/M5 P1 reservations unchanged; C35 immutable request/outcome/cancel custody, real process exit/restart, no repeat parsing after terminal outcome, stale-parent/selection fences tested; live provider recovery/billing remains unqualified Actual stopped processes and zero-send fresh-process replay demonstrated; crash/recovery drills remain separate. [2026-11-11 API evidence](realworld/api-execution-20261111/ACTUAL_RESULT.md). Actual consumed batch claim, bounded stops of10containers and0send replay demonstrated; crash/restore qualification remains separate. [2026-11-12 diagnosis evidence](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md). | M4 ledger/admission; M5 worker; DATA/OBS | 1 bounded effects/recovery; 2 operational drills | CAP-RECOVERY.A1..A2; ADR-06; FIT-11 | M3 only reconciles supplied attempt IDs. Review reservation/crash matrix at M4 spec and actual cancellation before first controlled run. |

C32 completion review (historical; C33 update below): **completed due local portions** are structured intake, explicit
baseline/scenario review, exact traceability, restart/idempotent local review and disabled
execution (WORKFLOW/HITL/COVERAGE, MANUAL foundations, DATA/RECOVERY/EXT seams). Evidence
and remaining FIT limits: [product verification](PRODUCT_WORKFLOW_VERIFICATION.md).
**Due next:** generation/POM -> M2/M2-R package review in this same project, revisiting
MODEL/FRAMEWORK/EFFICIENCY/OBS. **Blocked:** EXEC/AUTHENV/LAB/DIAG/EVAL actual runtime
proof until worker/Lab gates. **Deferred:** full MANUAL, professional UI, source-aware
expansion and operational governance, reviewed at generation/UI scope and before release;
PORT/SHOWCASE retain their named deployment/release/publication triggers. All 19 owners
and full requirements remain required; no complete working-product claim from this slice.

C33 completion review: **completed due portions** are same-project inert generation
proposal -> M2 registration -> whole-package M2-R review, exact file/ID/assertion mapping,
V1 checkpoint continuity/V2 references and local failed-request/replay recovery. Evidence:
[package verification](PRODUCT_PACKAGE_VERIFICATION.md). **Due next:** real proposal-only
MODEL/POM generation with approved data/model/budget and OBS/EVAL quality/usage evidence.
**Blocked:** EXEC/AUTHENV/LAB/M3 actual result evidence/DIAG runtime proof by existing
worker/Lab gates. **Deferred:** full MANUAL, other frameworks, adaptive routing, private
professional UI and operations, reviewed at the next model/generation/UI scope and before
release. PORT/SHOWCASE retain named deployment/release/publication triggers. All 19 owners,
full acceptance and later work remain required; static package review completes no full CAP.

C35 completion review: **completed scoped portions** are typed single-provider proposal
preparation/response handling, same-project review integration, finite offline limits,
known/unknown simulated usage and crash/replay/cancellation. [Evidence](PRODUCT_AI_PROPOSAL_VERIFICATION.md)
does not qualify live generation, semantic quality or a full CAP. **Due next:** reviewed
live-effect admission/transport/disclosure and bounded real quality evidence. **Blocked:**
live model sends by explicit authority/qualification gates; EXEC/AUTHENV/LAB/M3/DIAG by
worker/Lab qualification. **Deferred:** full manual, adaptive/provider routing, other
frameworks, source-aware diagnosis, professional UI and operations, reviewed at the next
live-generation/UI scope and before release. PORT/SHOWCASE retain deployment/publication
triggers. All 19 owners, minimum/mature increments and acceptance remain required.

C36 completion review: **completed scoped portions** are one workspace-bound versioned
model-effect ledger, explicit synthetic grants, atomic project/run reservations, guarded
launch, mock-only HTTP receipt/usage custody, uncertainty/fencing and cancellation without
the graph lock, returning an M1 candidate for human review. [Contract and evidence](PRODUCT_MODEL_EFFECT_VERIFICATION.md)
do not qualify an operational deployment, real metering or a full CAP. **Due next:**
independent review, exact provider/model/tokenizer/pricing and disclosure/secret/deployment
qualification, explicit operational-domain/accounting transition and first-request grant.
**Blocked:** all real model sends; live POM generation/execution/results/DIAG and worker/Lab
qualification remain separate. **Deferred:** full manual, adaptive routing, other profiles,
source-aware diagnosis, professional UI and governance because they are outside this one
scenario increment; review at next approved generation/UI scope and before release.
PORT/SHOWCASE retain deployment/release/publication triggers. All 19 owners remain required.

### First controlled working-product gate

2026-11-12 [actual failure-intelligence increment](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md): completed one
approved33request batch, three scoped causes, minimal unchanged-oracle repair passing
the correct build and failing the seeded bad build, immutable evidence and0send replay.
10containers nonrunning/5volumes retained; historical subjects/ledgers preserved.
DIAG/EVAL/LAB receive narrow seeded-corpus evidence, not general accuracy or full
acceptance closure. **Due next:** independently reviewed/held-out causes and mechanisms,
mixed/requirement/nondeterministic cases and broader repair sensitivity. Production
ingestion/isolation, FIT-03, historical640/two failures and legacy F01 remain open.
Manual/UI/HOLD/deferred and broader model/testing/framework/retrieval/change-impact/
CI/CD/portability/showcase obligations retain their existing reasons and CAP/release
review triggers. All19 owners remain; no new batch or promotion authority survives.

2026-11-11 [actual API cycle](realworld/api-execution-20261111/ACTUAL_RESULT.md):
**completed for this selected API profile:** approved package run, two separate member
identities, creation/authorization/state/owner cleanup assertions,13bounded requests,
selected M3 six-ID/nine-criterion reconciliation, immutable receipts, stopped exact
containers/retained volume and zero-send fresh-process replay.74focused checks and
read-only daemon proofs support the corrected source. **Due next:** DIAG/EVAL/LAB
controlled known-defect, broken-automation, environment, changed-requirement and
flaky/inconclusive discrimination/repair cases; success baseline alone proves none.
**Blocked/deferred:** manual/UI2HOLD, unselected2deferred, FIT-03 independent review,
broader auth/framework/execution profiles, mature manual/UI/governance, adaptive
MODEL, measured optimization and PORT/SHOWCASE release/publication obligations.
Reasons remain outside this one approved API trial; review at next respective CAP
increment and before release. No grant remains for another run; keep all19 owners.

2026-11-10 [API execution increment](realworld/api-execution-20261110/ACTUAL_RESULT.md):
**completed:** unchanged reviewed package semantics/type checking, eight isolated fixture
cases, additive API worker/selected M3 adapter, durable one-use claim and zero-send replay;
72focused passes after the reproduced preflight correction. **Blocked/due:** actual owned
target setup, allsix API tests, genuine M3 report and EXEC/LAB acceptance; the sole approved
attempt sent0requests and created0resources. Next trigger is one fresh exact execution
packet, not M1/M2 reapproval. WORKFLOW/HITL/EXT/FRAMEWORK/POM, AUTHENV/COVERAGE/MANUAL
and DATA/RECOVERY/OBS receive only the scoped evidence in the active map. DIAG/EVAL/MODEL
defect/model quality remains due after real execution. **Deferred:** mature UI/manual
campaigns, other frameworks, adaptive routing, governance, optimization and portability
because they are outside this API trial; review at the next respective CAP increment
and before release. EFFICIENCY/PORT/SHOWCASE retain measured-trial/deployment/publication
triggers. All19 persistent tracker rows remain unchanged; no requirement is removed.

2026-11-10 [operator M1 review increment](OPERATOR_M1_REVIEW.md): scoped due design/
registration/custody complete, human approval pending; eight scenarios/seven selected,
two unresolved manual criteria/two unselected deferrals retained. 70focused passes.
WORKFLOW/HITL/MANUAL/COVERAGE/AUTHENV and OBS/DATA/RECOVERY receive design-only evidence.
FRAMEWORK/POM/EXT/EFFICIENCY selected API package/fixture qualification is due after
approved M1 and new implementation scope; MODEL/EVAL quality remains unclaimed.
EXEC/LAB/DIAG actual runtime/defect proof remains blocked. Mature UI/manual/governance,
adaptive routing, broader workflows and PORT/SHOWCASE retain existing reasons/triggers.
[Minimal next proposal](SELECTED_API_M2_PROPOSAL.md); all19 owner rows stay unchanged.

2026-11-10 [intent/compiler increment](SCENARIO_INTENT_RESULT.md) completes only scoped
MODEL/AUTHENV/COVERAGE/MANUAL/HITL contract binding and OBS/DATA/RECOVERY custody evidence:
122 focused checks; all19 owner rows unchanged. Actual raw AI5-scenario sample is invalid,
so MODEL/EVAL quality and new M1 readiness remain blocked. Selected M2/POM/FRAMEWORK
remain due after human-selected design; EXEC/LAB/DIAG after worker/target/evidence gates.
Broader WORKFLOW/EFFICIENCY/EXT, mature manual/UI/governance, adaptive MODEL and PORT/
SHOWCASE remain deferred for their existing documented reasons/triggers, never removed.
Next trigger: human direction on the separately authored source-backed revision option;
no further prompt cycle or inference under this consumed task.

2026-11-10 correction: [structured scenario/selected M1 subset](SELECTED_SCENARIO_DESIGN.md)
implemented with105focused checks and unchanged protected contracts. CAP-MANUAL/
COVERAGE/HITL receive explicit selected/manual/deferred review behavior, not manual
execution/full coverage. MODEL/EVAL receive [one actual rejected counterexample](REALWORLD_SCENARIO_REVISION_RESULT.md):
6scenarios,6/7references, no newly admissible M1; no AI-quality completion. RECOVERY
receives no-send replay and stale/restored-selection denial. Existing owners/requirements
unchanged. Next trigger is explicit human revision direction; POM additionally needs
valid reviewed selection and selected-M2 qualification. EXEC/DIAG/repair/UI/Lab/release
remain due at existing gates; no broad milestone is declared complete.

2026-11-10 RealWorld model slice: **completed bounded effect/record/review plumbing**:
request-scoped sequential V2 allocations with immutable prior records/aggregate holds,
68focused checks and one actual Groq response. Raw7-scenario proposal failed mapping;
explicit metadata-curated derivative (no scenario/oracle edits) is pending human M1.
**Quality not complete:** identity/payload/UI/dependency defects require revision;
7/7criterion references and9/11literal signals do not prove semantic completeness.
[Actual review](REALWORLD_SCENARIO_ACTUAL_RESULT.md). MODEL/EFFICIENCY/RECOVERY/OBS/DATA
advance scoped allocation/accounting; EVAL/COVERAGE gain independent actual-quality
counterexamples; WORKFLOW/HITL retain pending/revision boundary. No full CAP closes.
**Due:** human revision feedback; any new model task requires a fresh exact grant.
**Blocked/deferred:** M1 effective approval (including visible two-unselected full-
baseline incompatibility), then POM/M2-R and qualified execution/M5; review at next
explicit generation/selection slice. All19owners/acceptances/triggers preserved;
no new provider router/RAG/agent/worker prerequisite. Prior640/two failures/FIT-03 open.

2026-11-10 authentic API slice **completed**: explicitly authorized revised setup,
eight setup requests, six scoped real-target reads, A/B identity/content verification,
immutable evidence, unchanged dataset and no-send restart/replay. Native loopback/
Docker-private-pipe path demonstrated; targets stopped/all volumes kept. AUTHENV/EXT/
WORKFLOW/DATA/OBS/RECOVERY gain this bounded proof, not general worker/UI/defect proof.
[Actual result](REALWORLD_API_ACTUAL_RESULT.md). **Due next:** grounded RealWorld AI
scenario/independent coverage/M1 slice with legitimate new model authority. **Blocked:**
POM until plan/grounding/generation authority; execution until M2-R/M5 qualification.
Full 640/two failures and FIT-03 remain open; no E2E/release claim. All 19 owner rows,
accepted mature requirements, testing types and reconsideration triggers stay intact.
The preceding ingress/pre-target descriptions below retain dated provenance.

2026-11-10 ingress correction: exact read-only loopback/private-pipe adapter reuses
existing API review/claim/M0/session/deadline/evidence controls. Nine focused tests
with actual local HTTP/Node/ATS child demonstrate immutable results and no-send replay;
independent Codex findings corrected/rechecked. **Due:** exact revised setup and
separate observation authorization, then actual Docker/native-target proof. **Blocked:**
authentic API evidence until those approvals and runtime checks pass. Existing internal
network/old stopped resources untouched. Full 640/two failures remains unresolved;
no release/M5/human-audit claim. Current product capability status is in
[enterprise readiness](ENTERPRISE_READINESS.md); all 19 owner rows/acceptance/trigger
obligations remain unchanged. Next source-grounded scenario evaluation follows genuine
API evidence and legitimate allocation/M1; no SPA/POM/execution in this slice.

2026-11-10 RealWorld continuation: **completed** exact human M0 approval (sequence 1,
nine criteria, seven selected/two unselected), pinned API build, additive exact-review
Token/username API observation profile and controlled real HTTP/child/replay tests.
AUTHENV/EXT gain source-backed observation; DATA/OBS/RECOVERY gain private projections,
attributable custody and replay guards; WORKFLOW/HITL retain explicit authority.
[Verification](REALWORLD_INTEGRATION_VERIFICATION.md) records 640 executed with two
failures, plus unchanged isolated 24-pass; no clean full/release claim. **Blocked:**
approved internal-network target lacks host ingress, so no seed/authentic observation/
API admission. Target stopped empty. **Due:** independently reviewed ingress topology, amended exact
setup approval, original bounded seed/API observation; cart M1 review. **Deferred:**
SPA until authentic API success plus asset/transport/M5 qualification; scenario/POM/
execution remain at M1/M2/M2-R/M5. All 19 owner rows/requirements unchanged; no full
CAP closes. FIT-03 and other open proof remain. No human audit fabricated.

2026-11-09 current increment: [static authenticated fixture discovery](SCOPED_DISCOVERY_VERIFICATION.md)
demonstrates exact fixture review, verified identities, pinned HTTP/offline Chromium,
DOM/API projections, immutable evidence and no-send restart/replay. Completed portions:
AUTHENV/WORKFLOW fixture scope/identity; DATA/OBS private IPC/projection/denial custody;
RECOVERY original claim/sequence/expiry/deadline fencing; EXT crawler/custody reuse.
Due: human RealWorld M0/scope and cart M1 decisions. Blocked: owned target setup/live
grant, SPA/assets/HTTPS/session qualification, generated execution/M5 and further native
inference allocation. Deferred: other transport/identity profiles at next approved
discovery increment; model/POM/results/diagnosis/UI at existing vertical gates.
[Operation packet](REALWORLD_DISCOVERY_OPERATION.md) is prepared, not authorized.
All 19 owner rows/obligations remain; no full CAP/working-product/release acceptance
closes. FIT-03 remains OPEN despite scoped Codex review.

2026-11-09 earlier increment: [enterprise fit/RealWorld onboarding](ENTERPRISE_READINESS.md)
adds offline exact-source import and proposed journey/predecessor/actor/route/action
inspection. Completed portions: WORKFLOW/AUTHENV input and selection; DATA nonsecret
handles; LAB/EVAL pinned target data/independent expectations; OBS truthful blockers.
Due: human RealWorld M0/scope review, separate cart M1 decision. Blocked: actual
discovery by absent scoped network/session enforcement and target permission; live
inference by singleton V2 allocation; generated execution by unqualified guest-only M5.
Deferred: bounded crawler/session continuation at next approved discovery increment;
broader IdP/tenant/profile support after first target qualification; POM/results/
diagnosis/UI at existing vertical gates. No full CAP, working-product or release
acceptance closes; all 19 owner rows/obligations and triggers remain unchanged.

2026-11-09 earlier scoped increment: [source-linked decision inventory and M1 revision](SCENARIO_QUALITY_VERIFICATION.md)
add explicit numeric boundaries/invariants, covered-wire preparation/checks and product
approval/replay prerequisites. The authorized operator-authored revision has 5/5
authored behaviors and remains pending human review; original AI evidence stays 2/5.
No new live call or AI-quality claim. Completed scoped portions: COVERAGE/WORKFLOW
decomposition; MODEL/EXT preview/validation; HITL/RECOVERY review/replay guard; EVAL/OBS
honest provenance and comparison. Due: human plan decision. Blocked: live reevaluation
by the actual singleton allocation limit, POM by review/separate scope, execution by
worker/target authority. Deferred: other design profiles until requested/qualified,
live prompt evaluation until legitimate further allocation support, and remaining
POM/Lab/results/diagnosis/UI to their vertical increments. Review at the next approved
generation/domain increment and before release. All 19 owners and full requirements
remain; this closes no full capability or working-product/release gate.

Latest 2026-11-08 increment: [one real Groq response reached existing M1 review](first-call/ACTUAL_RESULT.md)
through explicit M0/native issuance/grant/transport and a process-only credential
launcher. One call/receipt is consumed; two scenarios remain pending review. EVAL
records actual insufficiency (2/5 authored behaviors, missing 1/5/6 and UI assumptions),
not model-quality acceptance. MODEL/EXT/WORKFLOW/HITL/OBS/DATA/RECOVERY gain this scoped
real-operation evidence; no full CAP is closed. Due next: revise/review the plan, then
the [bounded native automation/M2/M2-R task](POM_GENERATION_NEXT.md) under new scope/grant.
Blocked: more inference/POM before explicit review and authorization; execution/results
by worker/target gates. FIT-03 remains OPEN under the explicitly allowed narrow human-
review exception. All 19 owners and named deferral/release triggers remain required.
Earlier preparation/C38 records below retain historical evidence.

2026-11-08 product-delivery direction: deliver successive working increments A real
scenarios/M1, B real multi-file POM/M2/M2-R, C qualified isolated worker/owned Lab,
D real results/M3/diagnosis and E usable operator UI, through existing services/graph.
[The exact first-call packet](FIRST_REAL_SCENARIO.md) prepares A from observed C38
checkpoint `6a12a3e3ca559fe51b61d27be4636b917b1aa1f1`: genuine tokenizer data,
independently checked scoped framing, separate Codex security review, six pre-inference
evaluation cases and an operator workspace pending baseline review. Completed now:
that bounded preparation, not real generation or model-quality acceptance. Due: explicit
one-call baseline/disclosure/account/privacy/credential/authority approval and actual
output assessment. Blocked: sends by that gate; execution/results by separate worker/
target authorization. Deferred: B-E operational behavior until each successive vertical
increment, and adaptive/provider/profile expansion until measured need and explicit
qualification. Review these at the next real-generation/UI increment and before release;
PORT/SHOWCASE keep their named triggers. All 19 owners and full acceptance obligations
remain required. Do not restart offline foundations or make worker provisioning a
prerequisite for scenario generation. The Lab is a validation target, not the product's
entire target scope. Historical C38/C37 reconciliation follows.

C38 scoped completion: MODEL/EXT add the native single-use issuer/resolver/usage path
in the existing V2 ledger; RECOVERY retains fencing, claim ordering and late custody;
OBS/EFFICIENCY add isolated HTTP deadline observation and bounded cleanup; DATA rejects
credential echoes before custody; WORKFLOW/HITL retain same-project pending human review.
[C38 evidence and first-operation gate](PRODUCT_MODEL_EFFECT_VERIFICATION.md#c38-independent-review-and-first-operation-gate)
complete no full CAP. **Due:** independent human/security review (FIT-03 remains open),
genuine pinned tokenizer/framing qualification, account/model/quota/pricing/data approval
and separately authorized secret provisioning, live deployment, exact grant and one send.
**Blocked:** real sends/disclosure by those gates; EXEC/AUTHENV/LAB/M3/DIAG by separate
worker/Lab qualification. **Deferred:** adaptive routing, other profiles, full manual
and source-aware workflows, professional UI and governance because they are outside
this one-call boundary; review at the next approved generation/UI scope and before
release. PORT/SHOWCASE retain named deployment/publication triggers. All 19 owners,
minimum/mature increments and release gates remain required. Hyper-V P2 remains HOLD.
The following C37 reconciliation is historical; its issuer/resolver implementation
gap is addressed by C38, without closing operational authorization or qualification.

C37 scoped completion: MODEL/EXT add operational V2 identities with fresh budgets and
offline-only grants in the same service; RECOVERY corrects registration ordering,
headroom and late evidence; OBS/EFFICIENCY preserve observed usage/overruns/errors;
WORKFLOW/HITL retain same-project pending M1 review; DATA keeps disclosure/handle
identities with no real key access. [Evidence and remaining first-call gates](PRODUCT_MODEL_EFFECT_VERIFICATION.md#c37-first-live-boundary-offline-qualification)
do not close a full CAP. **Due:** independent review of this patch, conservative exact
provider token/reasoning bounds, current account/pricing/data approval, and a separately
authorized deployment-capability issuer/resolver and one-call grant. **Blocked:** real
sends/disclosure and the separate execution/results/DIAG/worker/Lab gates. **Deferred:**
adaptive routing, other profiles, full manual/source-aware workflows, professional UI
and governance because they are outside this first scenario boundary; next review is
the next approved generation/UI scope and before release. PORT/SHOWCASE retain their
deployment/publication triggers; all 19 owners remain required. P2 remains HOLD.

[M4 offline implementation](M4_VERIFICATION.md) and local checkpoint are complete.
[M5 v1](M5_ISOLATED_WORKER.md) is approved under C31 for P1 offline implementation only;
[verification](M5_VERIFICATION.md) records the versioned bridge/fakes and all 19 owner
reconciliations. P2 platform, P3 actual isolation denials and P4 owned-Lab execution each
remain separately authorized gates. Exact image/controls, independent review and
operational activation remain prerequisites; no roadmap row authorizes provisioning.

The first integrated acceptance journey must demonstrate requirements import and human
review -> reviewed scenario design -> candidate generation and immutable package ->
whole-package review -> separately authorized isolated Playwright execution against an
owned Lab -> reconciled evidence and actionable results. Preserve the same exact identity/
review chain through every stage. Denied/stale review, missing evidence, ordinary failure,
infrastructure failure, interruption and a seeded defect must be inspectable outcomes.
This gate is **NOT DELIVERED** by offline contracts alone.

Minimal UI/service orchestration, Lab/reference fixtures, generation/POM integration,
OBS event/usage records and EVAL datasets are parallel workstreams where dependencies
allow, each needing its own scoped approval. Design and inert fixtures can progress
before M5; provider calls, code collection/builds and generated execution require the
appropriate data/budget/isolation/target permissions. Reuse foundations instead of a
new orchestration architecture. At C29: due/completed offline are EXEC/RECOVERY admission
and reservations, EFFICIENCY finite known/unknown usage, OBS durable events, and
HITL/WORKFLOW truthful backend states and requested stops. Product-level acceptance
remains due at the working slice/release gates; offline fakes do not satisfy it.
Blocked: real execution by M4/M5 and target authorization. Deferred: parallel implementations
pending separate scope; review at M5 P4 and the working-slice integration plan. At C31,
P1 offline worker/closure/custody/cancellation portions have scoped evidence; actual
EXEC/RECOVERY/DATA/FRAMEWORK/OBS controls and the AUTHENV guest increment remain due at
P2-P4. Protected auth/additional framework/PORT profiles remain
required, reviewed before their first use/qualification. All 19 tracker rows, delivery
classes and existing acceptance obligations remain intact.

### Initial product release gate

The working slice is an owned controlled demonstration, not a general production claim.
Before initial release, review every class 2 increment above, named supported profiles,
independent code/security review, reproducible install, retained-defect/false-alarm
evidence, professional review/result UX, finite budgets and data/recovery operations.
Resolve actual correctness/security/compatibility gaps; do not add speculative frameworks
or optimize hypothetical bottlenecks as release blockers. Class 3 requirements remain
scheduled obligations with the listed next triggers. Changing a committed release scope
requires a recorded decision, never silently relabeling a required capability optional.

## Dependency-aware delivery order

Every stage below requires its own scoped approval. These are proposed milestones,
not dates, delivery commitments or passing gates.

| Stage | Deliverable | Required exit evidence |
| --- | --- | --- |
| M0 - COMPLETE offline | Versioned baselines and review records | Approved v2; AC-01..33 plus 15 focused regressions passed; see M0_VERIFICATION |
| M1 - COMPLETE offline | [Authority-bound scenario plans](M1_AUTHORITY_BOUND_PLANS.md): read-only M0 adapter, stable scenarios and complete criterion disposition | All 30 M1 cases and 48 unchanged M0 tests passed; see M1_VERIFICATION; no plan/code/execution authority granted |
| M2 - COMPLETE offline | [Immutable artifact packages and mappings](M2_ARTIFACT_PACKAGES.md), M2-SPEC-2026-10-25-v2; non-authorizing assessment | [M2 verification](M2_VERIFICATION.md): M2-AC-01..26 plus 12 boundary regressions and all 78 unchanged M0/M1 tests pass; closure unverified and execution always denied |
| M2-R - COMPLETE offline | [Approved v1](M2R_DURABLE_REVIEW.md): durable plan/whole-package review, implemented under C23 | [157 passing offline tests](M2R_VERIFICATION.md), including 41 M2-R methods; exact custody, separate reviews, stale-parent denial, idempotency/crash/fresh observations; execution remains denied |
| M3 - COMPLETE offline | [Approved M3 v1](M3_RESULT_RECONCILIATION.md): pure exact-pair reconciliation, pinned existing Playwright JSON reader, provenance and truthful denominators | [204 tests passed](M3_VERIFICATION.md), including all 36 M3 acceptance families and unchanged prior 157; synthetic/untrusted evidence only, no execution or pytest/JUnit adapters |
| M4 - COMPLETE offline | [Approved M4 v1](M4_LIFECYCLE_RESERVATIONS.md), M4-D01..12: lifecycle, guarded admission, finite budgets and durable fake-only reservations/recovery, preserving M0-M3 | [M4 verification](M4_VERIFICATION.md): all 40 acceptance families, real authority-store process races/crashes/journals, budget/fencing/cancellation and installed LangGraph replay; all execution remains denied |
| M5 - P1 COMPLETE offline; P2 HOLD | [M5-SPEC-2026-11-06-v1](M5_ISOLATED_WORKER.md), D01..12 / AC-01..40: worker/closure/V2 bridge and bounded synthetic custody/stop evidence | [P1 verification](M5_VERIFICATION.md); [P2 readiness](M5_P2_READINESS.md). P2 platform, P3 real denials and P4 owned-Lab each need separate approval, independent review, exact qualification and preserved M0-M4 compatibility; no real execution |
| MANUAL - DEFERRED independent specification | Criterion-linked case design/review/import/export, then manual evidence | CAP-MANUAL.A1..A3 and workflow A-F fixtures; usable design-only stop without authentication/worker dependency |
| Selection/impact - DEFERRED contract extension | Versioned automation subset and incremental affected-set policy | CAP-MANUAL.A3 / WORKFLOW.A3; keep full baseline, distinguish unselected/unbuilt/unsupported, preserve M1/M2 V1 semantics |
| AUTHENV - DEFERRED profile/identity contract | Named environment/role/tenant/session/challenge/discovery guarantees | CAP-AUTHENV.A1..A4 with fakes/owned lab; real integration waits for authorization/effects/isolation gates |
| COVERAGE - DEFERRED policy/fixtures | ATS-COVERAGE-2026-10-25-v1 proposed domain measurement/design policy | CAP-COVERAGE.A1..A3; finite reviewed obligations, truthful full/selected denominators, manual/automated provenance; automated reconciliation still M3 |
| Safe repair workstream | Oracle-preserving reviewed hypotheses and new artifact revisions, after controlled evidence | Real seeded defects remain detectable; uncertain causes abstain; no automatic oracle changes |
| Controlled end-to-end slice | Owned lab, reviewed scenarios, generated tests, controlled execution and evidence | Known-good/defective-build discrimination and recovery evidence |
| Maintainable POM generation | Multi-file components, fixtures and explicit assertions | Type/import checks, independent specs and shared-locator maintenance |
| Private professional UI | Revision review, run/evidence explorer, repair comparison | Task-based usability, accessibility and authorization checks |
| MODEL - Adaptive routing | CAP-MODEL with CAP-EXT/OBS/EVAL and M4 limits; deferred beyond M1 | CAP-MODEL.A1..A5; held-out task-policy comparison, deployment/capability qualification and bounded composed retries with full attempt accounting |
| FRAMEWORK - DEFERRED profiles/adapters | Named language/library/runner profiles; preserve V1, qualify TS first then additional profiles | CAP-FRAMEWORK.A1..A4; explicit profile/collection/result IDs and isolated dependency/runner qualification; M3/M4/M5 dependencies |
| PORT - Tested portability | CAP-PORT within deployment/operations; deferred beyond M1 | CAP-PORT.A1..A2; named-profile build/contract/security checks and identity-preserving migration/rollback |
| SC-01 - Safe public showcase | Separate static case study and evidence explorer | SC-AC-01..06 above; preparation and public release tracked separately |
| Production MVP | Access controls, operations, backups, retention, quotas and support scope | Operational drills and explicitly approved quality gates |
| Expansion | More targets, source understanding, retrieval and concurrency | Measured benefit, isolation and reliability evidence |

The former first milestone, trustworthy offline execution eligibility and result
reconciliation, is retained across M2/M3. Its required cases are
nested suites, retries, duplicate titles, unknown IDs, missing results, runner errors,
rejected/pending/stale approvals, Windows/POSIX paths, multiple scenarios and two unknown
passing IDs against a one-criterion baseline. Clamping percentages is not a valid fix.
See ADR-03 for the complete artifact and evidence semantics.

[POST_M0_FOUNDATIONS](POST_M0_FOUNDATIONS.md) explains each milestone's WHAT/WHY/HOW,
alternatives, modules, invariants, evidence and remaining unsafe behavior. M3 and M4 can
be developed separately after their shared identity/outcome contracts are agreed; stage
numbers do not require combining them or permitting effects. Worker/lab design can also
be separately scoped. Full lifecycle enforcement is paired with durable reservations,
not deferred until after real effects. The combined M2/M2-R/M3/M4/M5 gate still precedes
any separately authorized generated-code run.

Professional UI, Controlled Test Lab, POM generation, observability/model telemetry,
model/agent evaluations, safe repair, deployment/operations and SC-01 remain explicit
workstreams in their sections and delivery rows. No workstream is dropped by the smaller
M1 scope. Telemetry and evaluation retain independent evidence/quality gates; neither
becomes an approval authority or an unspecified replacement for the showcase.

After separately scoped approval, lab requirements/seed definitions and benchmark
annotation can proceed alongside offline contract work; UX prototypes can use synthetic
states. Telemetry integration waits for common event IDs. Worker investigation can run
independently of application integration but needs its own authorized fixtures/environment.
Live generated execution waits for the combined security/lifecycle/artifact/effect gate.
Publishing performance claims waits for measured evaluations. A static showcase may
precede a hosted product only with honest, sanitized, separately approved evidence.

## Open product and operational decisions

The owner must settle first-user/team scope, supported requirement classes and auth
flows, criterion approval authority, outcome/coverage semantics, target mutations,
worker technology, provider data/retention policy, budgets and release thresholds.
The initially private GitHub destination was later intentionally published under C24/C27;
[publication history](DECISIONS.md#accepted-constraints) grants no new showcase, license,
deployment, live execution or push permission. No live remote state was queried here.
No sandbox compatibility/performance benchmark or model-quality/cost result was produced
by this handoff. Keep those claims unknown until an authorized experiment supplies evidence.
