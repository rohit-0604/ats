# ATS documentation index

## Level 1 - always-read context

Default navigation:
[AGENTS](../AGENTS.md) -> **this index** -> [CURRENT_STATE](CURRENT_STATE.md) ->
[ARCHITECTURE](ARCHITECTURE.md) -> [CAPABILITY_REQUIREMENTS](CAPABILITY_REQUIREMENTS.md) ->
[NEXT_STEPS](NEXT_STEPS.md). Follow this order for orientation, then load only affected
sections and references. Check Git status and the latest user scope before acting.

| Question | Source of truth |
| --- | --- |
| Standing engineering/safety rules and latest scope | [AGENTS](../AGENTS.md); explicit current user instructions govern |
| Supported implementation and limits | [CURRENT_STATE](CURRENT_STATE.md), verified against source/tests; operator commands in [package guide](PRODUCT_PACKAGE_VERIFICATION.md) |
| Component boundaries and assurance | [ARCHITECTURE](ARCHITECTURE.md); its dated C21 assessment is historical, not the current product summary |
| Product scope and acceptance | [CAPABILITY_REQUIREMENTS](CAPABILITY_REQUIREMENTS.md); milestone contracts below own exact schemas/ACs; [ROADMAP](ROADMAP.md) owns sequencing, delivery/release gates and SC-01 |
| Decisions, permissions and security findings | [DECISIONS](DECISIONS.md) and [AUDIT_FINDINGS](AUDIT_FINDINGS.md); full ADRs remain PROPOSED beyond approved milestone subsets |
| Active handoff and next proposed implementation | [NEXT_STEPS](NEXT_STEPS.md); a proposal is not implementation permission |
| Historical results, plans and provenance | Level 3 below; dated claims/stop instructions apply to their original runs, never grant current authority |

Implemented milestone specifications remain **binding references**, not obsolete plans.
Verification records prove only the behavior/environment actually checked at their dates.
Source/tests establish implementation; a failed safety gate cannot be overridden by a
summary. [Every-document inventory and dependency map](history/DOCUMENTATION_CONSOLIDATION_2026-11-07.md)
includes retained legacy documents and unresolved status/parity questions.

## Level 2 - task-specific authorities

| Task / question | Authoritative material to load |
| --- | --- |
| Latest recovered scenario work / intent compiler | [Actual one-call failure and stop](SCENARIO_INTENT_RESULT.md), [reference-only intent and deterministic binding](SCENARIO_INTENT_BINDING.md). Local checkpoint3878cac; new work unstaged, original M1 pending; no retry/POM |
| Current scenario correction and partial M1 | [Actual rejected six-scenario result](REALWORLD_SCENARIO_REVISION_RESULT.md), [structured inputs/selected review semantics](SELECTED_SCENARIO_DESIGN.md). One consumed call; existing M1 pending, no retry/POM |
| Current RealWorld AI scenario/M1 review | [Actual seven scenarios, rejected raw mapping and explicit metadata-curated pending draft](REALWORLD_SCENARIO_ACTUAL_RESULT.md). Recommend revise; one consumed call, no automatic approval or retry |
| Current authentic RealWorld API result | [Actual setup, six-read observation, immutable evidence and no-send replay](REALWORLD_API_ACTUAL_RESULT.md); [reviewed exact operation](REALWORLD_INGRESS_OPERATION.md); [current capability matrix](ENTERPRISE_READINESS.md). Targets stopped/volumes preserved; no UI/POM/E2E claim |
| RealWorld integration / prior setup gate | [Exact nine-criterion review, now approved](REALWORLD_M0_REVIEW.md); [pinned API-only local setup/compatibility](REALWORLD_LOCAL_SETUP.md); [current verification and restrictions](REALWORLD_INTEGRATION_VERIFICATION.md). Pinned API built; internal-network host ingress blocked, target stopped empty; [narrow continuation](REALWORLD_NETWORK_BLOCKER.md). No admitted API/SPA observation |
| Scoped authenticated discovery runtime | [Static-loopback implementation, actual browser/HTTP evidence and independent findings](SCOPED_DISCOVERY_VERIFICATION.md); [first RealWorld operation packet, HOLD](REALWORLD_DISCOVERY_OPERATION.md). Fixture-only exact review; no live authority, app-JS or OS-isolation claim |
| Enterprise operating model / application onboarding / scoped discovery | [Current fit/gap, actual RealWorld import/selection and next browser action](ENTERPRISE_READINESS.md); [minimal A/B/C onboarding contract](APPLICATION_ONBOARDING.md); [pinned self-hosted article-ownership package](../examples/realworld/article-ownership/README.md). Offline inspection only; no target/session/worker permission |
| Current scenario-quality revision / M1 review | [Diagnosis, explicit coverage planning and original/operator comparison](SCENARIO_QUALITY_VERIFICATION.md); [exact pending operator revision](scenario-quality/operator-revision-20261109.json). No new model evaluation; consumed-singleton limitation preserved |
| Scenario/POM provider proposals | [Actual first real response, semantic assessment and pending M1 review](first-call/ACTUAL_RESULT.md); [exact packet](FIRST_REAL_SCENARIO.md); [next bounded POM task](POM_GENERATION_NEXT.md); [C35 dry-run evidence](PRODUCT_AI_PROPOSAL_VERIFICATION.md); [C38 one-call contract](PRODUCT_MODEL_EFFECT_VERIFICATION.md#c38-one-call-native-boundary-offline-qualification). One real operation completed; further calls unauthorized; M0-M5 contracts unchanged |
| Integrated local operator workflow | [Current package-review commands/evidence](PRODUCT_PACKAGE_VERIFICATION.md), [C32 first-flow evidence](PRODUCT_WORKFLOW_VERIFICATION.md); [assessment and delivery plan](PRODUCT_INTEGRATION_PLAN.md); actual M0/M1/M2/M2-R stores and LangGraph; inert candidate import and one separately authorized native scenario experiment; execution disabled |
| Requirements and future acceptance | [CAP inventory/delivery map](CAPABILITY_REQUIREMENTS.md#coverage-inventory-and-delivery-map), then affected CAP sections and their domain-specific additions; do not copy the register into a milestone |
| Milestone order / deferrals | [ROADMAP delivery order](ROADMAP.md#dependency-aware-delivery-order); read only relevant workstreams |
| Baseline/oracle authority | [M0 specification](M0_VERSIONED_BASELINES.md), [exact V1 contracts](M0_CONTRACTS_V1.md), [M0 decisions/trade-offs](M0_DECISION_RATIONALE.md) |
| Scenario planning | [M1 specification/contracts](M1_AUTHORITY_BOUND_PLANS.md); M0 interfaces it consumes |
| Artifact bytes/mapping | [M2 specification/contracts](M2_ARTIFACT_PACKAGES.md); relevant M0/M1 subjects |
| M2-R implemented review subsystem | [M2-R v1 contracts and acceptance](M2R_DURABLE_REVIEW.md), relevant M0/M1/M2 contracts, CAP-HITL/EXEC/RECOVERY and ADR-03/06; [M2-R verification](M2R_VERIFICATION.md) records 157 passing offline tests; no runtime execution integration |
| M3 offline result reconciliation | [Approved M3 v1 specification](M3_RESULT_RECONCILIATION.md), [actual verification](M3_VERIFICATION.md), M2 exact inventory/M2-R trust limits, CAP-COVERAGE/FRAMEWORK/EXEC/OBS/RECOVERY, F05 and ATS-FIT. No trusted execution or legacy integration claim |
| M4 offline lifecycle/admission/reservations | [Approved M4 v1](M4_LIFECYCLE_RESERVATIONS.md), [actual verification](M4_VERIFICATION.md), M0/M2-R authority and M3 identity, ADR-02/04/06 and affected CAP/tracker sections. Synthetic-only; no real execution, worker qualification or legacy integration |
| M5 offline P1 worker/closure/evidence; P2 HOLD | [Approved M5 v1](M5_ISOLATED_WORKER.md), M5-D01..12 / AC-01..40; [P1 verification and P2 prerequisites](M5_VERIFICATION.md). Additive V2 ledger, data-only closure, fake supervisor/receipt/evidence/cancellation/checkpoint checks; [dated P2 feasibility/HOLD](M5_P2_READINESS.md); actual platform/adversarial/Lab I/L evidence and execution enablement remain open. Hyper-V is the conditional pilot, not a mandatory product backend |
| Capability delivery and working-product gates | [Persistent tracker](ROADMAP.md#persistent-capability-delivery-tracker) owns minimum/mature increments, evidence, dependencies and deferral triggers; link through its CAP IDs to full obligations. [Working slice](ROADMAP.md#first-controlled-working-product-gate) and [initial release](ROADMAP.md#initial-product-release-gate) remain separate gates |
| Runtime architecture / source boundaries | [Integrated operator graph](ARCHITECTURE.md#integrated-local-product-review-workflow), [separate legacy runtime](ARCHITECTURE.md#runtime-boundary) and [legacy graph](ARCHITECTURE.md#graph-and-state); relevant offline subsystem sections and affected source/tests |
| Compatibility / fitness gates | [Framework constraints](ARCHITECTURE.md#framework-and-language-compatibility), [provider constraints](ARCHITECTURE.md#model-and-provider-interoperability), [coherence](ARCHITECTURE.md#integration-coherence-blockers-and-reconsideration), [ATS-FIT matrix](ARCHITECTURE.md#versioned-architecture-fitness-and-assurance-matrix) |
| Findings and remedies | [F01-F17](AUDIT_FINDINGS.md); read relevant finding details and evidence labels, not just severity summaries |
| Decisions / permissions | [Accepted constraints C01 onward](DECISIONS.md#accepted-constraints), [ADR status register](DECISIONS.md#foundational-adr-register-and-implementation-status), relevant recommendations/unresolved choices |
| ADR alternatives/invariants | [ADR index](adr/README.md); load applicable ADRs only: [01 authority](adr/01-versioned-baselines.md), [02 lifecycle](adr/02-deterministic-lifecycle.md), [03 artifacts/results](adr/03-artifact-identity.md), [04 isolation](adr/04-isolated-execution.md), [05 repair](adr/05-safe-repair.md), [06 replay](adr/06-persistence-replay.md) |

| Product workstream / CAP IDs | Required sections and additional evidence |
| --- | --- |
| MODEL | [CAP-MODEL](CAPABILITY_REQUIREMENTS.md#cap-model---adaptive-model-selection-and-routing), including A4/A5 interoperability; [MODEL roadmap](ROADMAP.md#model---adaptive-routing-workstream) |
| FRAMEWORK / POM / EXT | [FRAMEWORK](CAPABILITY_REQUIREMENTS.md#cap-framework---versioned-automation-profiles-and-multi-language-generation), [POM](CAPABILITY_REQUIREMENTS.md#cap-pom---maintainable-playwright-artifacts), [EXT](CAPABILITY_REQUIREMENTS.md#cap-ext---plug-and-play-extensibility); [FRAMEWORK roadmap](ROADMAP.md#framework---qualified-language-and-runner-profiles) |
| MANUAL / AUTHENV / COVERAGE | [MANUAL](CAPABILITY_REQUIREMENTS.md#cap-manual---manual-cases-incremental-design-and-selective-automation), [AUTHENV](CAPABILITY_REQUIREMENTS.md#cap-authenv---authentication-aware-discovery-and-environment-identity), [COVERAGE](CAPABILITY_REQUIREMENTS.md#cap-coverage---test-design-methods-and-truthful-coverage); relevant [domain review](DOMAIN_WORKFLOWS_REVIEW.md) methodology/journeys/constraints |
| WORKFLOW / EFFICIENCY | [WORKFLOW](CAPABILITY_REQUIREMENTS.md#cap-workflow---capability-driven-testing-workflows), [EFFICIENCY](CAPABILITY_REQUIREMENTS.md#cap-efficiency---context-and-execution-efficiency); source-aware/selection/context requirements remain deferred |
| HITL / professional UI | [HITL](CAPABILITY_REQUIREMENTS.md#cap-hitl---professional-workflow-ux-and-human-review), [UI roadmap](ROADMAP.md#professional-ui-and-ux) |
| DIAG / EVAL / OBS / LAB | [DIAG](CAPABILITY_REQUIREMENTS.md#cap-diag---evidence-driven-failure-intelligence), [EVAL](CAPABILITY_REQUIREMENTS.md#cap-eval---model-agent-and-system-evaluations), [OBS](CAPABILITY_REQUIREMENTS.md#cap-obs---observability-and-telemetry), [LAB](CAPABILITY_REQUIREMENTS.md#cap-lab---controlled-test-lab); [defect/evaluation gates](ROADMAP.md#model-and-agent-evaluation) |
| EXEC / RECOVERY / DATA | [EXEC](CAPABILITY_REQUIREMENTS.md#cap-exec---execution-authorization-and-isolation), [RECOVERY](CAPABILITY_REQUIREMENTS.md#cap-recovery---durable-effects-and-operational-recovery), [DATA](CAPABILITY_REQUIREMENTS.md#cap-data---data-lifecycle-and-project-governance) |
| PORT | [PORT](CAPABILITY_REQUIREMENTS.md#cap-port---cloud-and-infrastructure-portability), [portability roadmap](ROADMAP.md#port---tested-deployment-portability-workstream) |
| SHOWCASE / SC-01 | [SHOWCASE](CAPABILITY_REQUIREMENTS.md#cap-showcase---public-ats-showcase), [SC-01 and SC-AC-01..06](ROADMAP.md#sc-01---separately-trackable-public-showcase-deliverable); preparation is not publication permission |

CAP-REG-2026-10-25-v3 remains the single cross-cutting requirements authority.
Also retrieve [domain-specific acceptance additions](CAPABILITY_REQUIREMENTS.md#domain-specific-additions-to-existing-capability-owners)
when an affected CAP has A3 obligations there. Milestone specifications own exact contracts
and acceptance matrices; the roadmap owns sequencing and SC-01; decisions own alternatives,
status and authorization. Source/tests establish implementation; verification records
establish only the behavior and environment actually checked.

## Level 3 - historical evidence

- Milestone verification records: [M0](M0_VERIFICATION.md), [M1](M1_VERIFICATION.md),
  [M2](M2_VERIFICATION.md), [M2-R](M2R_VERIFICATION.md), [M3](M3_VERIFICATION.md),
  [M4](M4_VERIFICATION.md), [M5 P1](M5_VERIFICATION.md). Exact commands, results,
  failures and limits remain intact. M5's unmet P2-P4 gates remain binding staged obligations.
- Product evidence: [C32 first workflow](PRODUCT_WORKFLOW_VERIFICATION.md) is the older
  checkpoint; [C33 package guide/verification](PRODUCT_PACKAGE_VERIFICATION.md) serves
  package commands and dated 415-test evidence. [C35 proposal guide](PRODUCT_AI_PROPOSAL_VERIFICATION.md)
  extends that same project with typed/fake provider processing; real dispatch remains blocked.
- [Original integration-gap assessment](PRODUCT_INTEGRATION_PLAN.md): source snapshot at
  P1; C32/C33 completed its intake/review and inert-package portions. Remaining journey
  requirements stay in the tracker. [GitHub Actions analysis](PRODUCT_INTEGRATION_PLAN.md#github-actions-ci-first-execution-only-after-separate-qualification)
  separates proposed offline CI from unqualified generated-test execution; no workflow is activated.
- [Foundation sequencing assessment](POST_M0_FOUNDATIONS.md), [domain review](DOMAIN_WORKFLOWS_REVIEW.md),
  [C21 assurance](ARCHITECTURE.md#consolidated-assurance-review---2026-10-25),
  [Git provenance/publication record](GIT_PREPARATION.md) and [research references](DECISIONS.md#existing-research-references)
  preserve evidence and alternatives. Referenced acceptance/requirements continue through
  their authoritative owners; historical classification does not retire obligations.
- Archives: [pre-2026-10-25 context](history/CONTEXT_BEFORE_2026-10-25.md),
  [2026-10-25 refactor verification](history/DOCUMENTATION_REFACTOR_2026-10-25.md),
  [2026-11-07 consolidation inventory](history/DOCUMENTATION_CONSOLIDATION_2026-11-07.md).
- Legacy references retained in place: [root README pipeline](../README.md#table-of-contents),
  [v8 architecture DOCX](../ATS_v8_README_Architecture.docx),
  [v8 setup DOCX](../ATS_v8_Setup_Guide%20%281%29.docx) and
  [reset instructions](../RESET_INSTRUCTIONS.txt). The standalone legacy files have uncertain
  parity with current source; they are not supported setup/reset procedures for the product
  workspace. Reset commands can erase evidence; consult current rules, not those commands.

Keep current behavior in CURRENT_STATE, active scope/next action in NEXT_STEPS, standing
rules in AGENTS and dated evidence in its verification/history record. Do not append
milestone/session narratives to the entry points or copy contract obligations into them.
