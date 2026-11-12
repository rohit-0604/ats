# Documentation consolidation - 2026-11-07

C34 documentation maintenance only. Starting HEAD was
`fbf74bcf5e2eb1d0e5cc30e479be2b4408806928`; the worktree and index were clean.
No source/test/config/dependency change, infrastructure, external service, commit or
push is authorized or performed. This report owns the inventory and maintenance
evidence, not product scope or a new architecture.

## Classification and scope

**Before: 45 documents = 42 Markdown + 2 DOCX + 1 legacy reset text file.
After: 46 = 43 Markdown + the same 3 standalone legacy files.**
Before/after classes: **19/19 active, 9/9 binding reference, 14/15 historical,
0/0 wholly redundant, 3/3 uncertain.** Only this maintenance record is new.
These are the tracked documentation files plus this new report; dependency manifests,
prompts and test-source templates are executable/configuration inputs, not documentation
to reorganize. Their filenames and all other tracked paths were also inventoried.

Classification describes use, not retirement: implemented specifications remain binding;
active PROPOSED ADRs are not approved full designs; historical evidence proves only its
original scope/date. Older implementation claims in retained documents do not describe
the current product. No whole file was demonstrably disposable: duplication was mainly
successive status/handoff prose. Keep paths and add routing/labels is simpler than moving
records and maintaining redirects across contracts, tests and historical references.

The table records **every original document**, authority, unique material and action.
Dependents are the pre-edit local Markdown links and explicit tracked source/test path
mentions; filenames outside ambiguous README paths omit the `docs/` prefix.
In addition, `tests/m5_review.py` dynamically traverses **every Markdown file**, exercised
by `tests/test_m5_handoff.py`. Mention-based dependencies include deliberate exclusion
guards in M2 boundary tests; they are not all runtime readers.

| Filename | Purpose | Authority; before -> after class | Explicit dependents before edits | Unique material | Action |
| --- | --- | --- | --- | --- | --- |
| [AGENTS.md](../../AGENTS.md) | Standing engineering, safety and scope instructions | Rules; latest user scope governs; **active -> active** | `GIT_PREPARATION.md`, `M2R_DURABLE_REVIEW.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `docs/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md`, `tests/m5_review.py`, `tests/test_m2_artifact_boundaries.py` | Safety/permission rules | Keep; consolidate current routing/status where duplicated |
| [ATS_v8_README_Architecture.docx](../../ATS_v8_README_Architecture.docx) | Legacy v8 architecture and model reference | Legacy claims; exact parity unverified; **uncertain -> uncertain** | No explicit inbound reference found | Potentially unique narrative/diagrams; retain | Retain; index as unsupported legacy, parity uncertain |
| [ATS_v8_Setup_Guide (1).docx](../../ATS_v8_Setup_Guide%20%281%29.docx) | Legacy v8 installation/CLI troubleshooting | Legacy setup; exact parity unverified; **uncertain -> uncertain** | No explicit inbound reference found | Potentially unique setup advice; retain | Retain; index as unsupported legacy, parity uncertain |
| [README.md](../../README.md) | Repository entry; extensive retained v8 runtime reference | Navigation; legacy body has no current qualification authority; **active -> active** | `tests/m5_review.py` | Legacy source/model/CLI explanations | Keep; consolidate current routing/status where duplicated |
| [RESET_INSTRUCTIONS.txt](../../RESET_INSTRUCTIONS.txt) | Legacy destructive reset/re-run commands | No current product reset authority; **uncertain -> uncertain** | No explicit inbound reference found | Unique legacy cleanup instructions; retain | Retain; index as unsupported legacy, parity uncertain |
| [docs/ARCHITECTURE.md](../ARCHITECTURE.md) | Component boundaries, dated C21 assessment, ATS-FIT | Architecture/assurance summary; exact contracts take precedence; **active -> active** | `AGENTS.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M3_RESULT_RECONCILIATION.md`, `M5_ISOLATED_WORKER.md`, `docs/README.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | FIT gates, boundary analysis and historical review | Keep; consolidate current routing/status where duplicated |
| [docs/AUDIT_FINDINGS.md](../AUDIT_FINDINGS.md) | Canonical F01-F17 security/correctness register | Finding authority; all legacy findings remain open; **active -> active** | `README.md`, `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `DOMAIN_WORKFLOWS_REVIEW.md`, `GIT_PREPARATION.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `PRODUCT_INTEGRATION_PLAN.md`, `docs/README.md`, `adr/01-versioned-baselines.md`, `adr/02-deterministic-lifecycle.md`, `adr/03-artifact-identity.md`, `adr/04-isolated-execution.md`, `adr/05-safe-repair.md`, `adr/06-persistence-replay.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique findings/evidence/severity/remedies | Keep unchanged |
| [docs/CAPABILITY_REQUIREMENTS.md](../CAPABILITY_REQUIREMENTS.md) | CAP-REG v3 product scope and acceptance | Requirements/acceptance authority; **active -> active** | `ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `DOMAIN_WORKFLOWS_REVIEW.md`, `M1_AUTHORITY_BOUND_PLANS.md`, `M1_VERIFICATION.md`, `M2R_DURABLE_REVIEW.md`, `M2_ARTIFACT_PACKAGES.md`, `M2_VERIFICATION.md`, `M3_RESULT_RECONCILIATION.md`, `POST_M0_FOUNDATIONS.md`, `docs/README.md`, `ROADMAP.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | 19 owners, acceptance and domain additions | Keep; consolidate current routing/status where duplicated |
| [docs/CURRENT_STATE.md](../CURRENT_STATE.md) | Supported behavior, checkpoint and present limits | Current implementation summary; source/test corroboration; **active -> active** | `AGENTS.md`, `ARCHITECTURE.md`, `AUDIT_FINDINGS.md`, `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `GIT_PREPARATION.md`, `NEXT_STEPS.md`, `docs/README.md`, `ROADMAP.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Current status; links to dated verification | Keep; consolidate current routing/status where duplicated |
| [docs/DECISIONS.md](../DECISIONS.md) | Accepted constraints, proposals and ADR status | Decision/authorization register; completed grants are spent; **active -> active** | `AGENTS.md`, `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `M0_VERSIONED_BASELINES.md`, `M1_VERIFICATION.md`, `M2_VERIFICATION.md`, `docs/README.md`, `ROADMAP.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | C01-C34, D/AA choices and unresolved decisions | Keep; consolidate current routing/status where duplicated |
| [docs/DOMAIN_WORKFLOWS_REVIEW.md](../DOMAIN_WORKFLOWS_REVIEW.md) | Dated domain/auth/manual/coverage assessment | Assessment/proposals; requirements owned by CAP register; **historical -> historical** | `ARCHITECTURE.md`, `AUDIT_FINDINGS.md`, `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `M3_RESULT_RECONCILIATION.md`, `docs/README.md`, `ROADMAP.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | DW decisions, measurement definitions, source evidence | Keep evidence; label dated assessments in place |
| [docs/GIT_PREPARATION.md](../GIT_PREPARATION.md) | Git provenance, exclusions and publication evidence | Dated Git record; no reusable publication permission; **historical -> historical** | `AGENTS.md`, `DECISIONS.md`, `docs/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique inventory/history/security gate evidence | Keep evidence; label dated assessments in place |
| [docs/M0_CONTRACTS_V1.md](../M0_CONTRACTS_V1.md) | Exact M0 wire/API/CLI contracts | Approved normative M0 V1 reference; **binding reference -> binding reference** | `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `M0_DECISION_RATIONALE.md`, `M0_VERSIONED_BASELINES.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `docs/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique schemas/canonicalization/command semantics | Keep unchanged |
| [docs/M0_DECISION_RATIONALE.md](../M0_DECISION_RATIONALE.md) | M0-D01..11 alternatives and rationale | Accepted M0 subset; full ADRs remain proposed; **binding reference -> binding reference** | `DECISIONS.md`, `M0_CONTRACTS_V1.md`, `M0_VERIFICATION.md`, `M0_VERSIONED_BASELINES.md`, `docs/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique trade-offs and trust limits | Keep unchanged |
| [docs/M0_VERIFICATION.md](../M0_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DOMAIN_WORKFLOWS_REVIEW.md`, `M0_CONTRACTS_V1.md`, `M0_DECISION_RATIONALE.md`, `M0_VERSIONED_BASELINES.md`, `M2_ARTIFACT_PACKAGES.md`, `POST_M0_FOUNDATIONS.md`, `docs/README.md`, `adr/01-versioned-baselines.md`, `adr/06-persistence-replay.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/M0_VERSIONED_BASELINES.md](../M0_VERSIONED_BASELINES.md) | M0 scope and acceptance | Approved M0 specification; **binding reference -> binding reference** | `ARCHITECTURE.md`, `DECISIONS.md`, `M0_CONTRACTS_V1.md`, `M0_DECISION_RATIONALE.md`, `docs/README.md`, `adr/01-versioned-baselines.md`, `adr/02-deterministic-lifecycle.md`, `adr/03-artifact-identity.md`, `adr/04-isolated-execution.md`, `adr/05-safe-repair.md`, `adr/06-persistence-replay.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | M0 acceptance/decision scope | Keep unchanged |
| [docs/M1_AUTHORITY_BOUND_PLANS.md](../M1_AUTHORITY_BOUND_PLANS.md) | Immutable authority-bound scenario plans | Approved M1 v2 specification; **binding reference -> binding reference** | `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `M1_VERIFICATION.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `POST_M0_FOUNDATIONS.md`, `docs/README.md`, `ROADMAP.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | M1 contracts, decisions, 30 AC families | Keep unchanged |
| [docs/M1_VERIFICATION.md](../M1_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `DOMAIN_WORKFLOWS_REVIEW.md`, `M1_AUTHORITY_BOUND_PLANS.md`, `M2_ARTIFACT_PACKAGES.md`, `POST_M0_FOUNDATIONS.md`, `docs/README.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/M2R_DURABLE_REVIEW.md](../M2R_DURABLE_REVIEW.md) | Durable plan/whole-package review and custody | Approved M2-R v1 specification; **binding reference -> binding reference** | `ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M2R_VERIFICATION.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `NEXT_STEPS.md`, `docs/README.md`, `ROADMAP.md` | M2R contracts, decisions and 30 AC families | Keep unchanged |
| [docs/M2R_VERIFICATION.md](../M2R_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M2R_DURABLE_REVIEW.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `docs/README.md`, `ROADMAP.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/M2_ARTIFACT_PACKAGES.md](../M2_ARTIFACT_PACKAGES.md) | Inert exact-byte packages and assertion mappings | Approved M2 v2 specification; **binding reference -> binding reference** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `POST_M0_FOUNDATIONS.md`, `docs/README.md`, `ROADMAP.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | M2 contracts/decoder limits/26 AC families | Keep unchanged |
| [docs/M2_VERIFICATION.md](../M2_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `DOMAIN_WORKFLOWS_REVIEW.md`, `M2_ARTIFACT_PACKAGES.md`, `M3_RESULT_RECONCILIATION.md`, `POST_M0_FOUNDATIONS.md`, `docs/README.md`, `ROADMAP.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/M3_RESULT_RECONCILIATION.md](../M3_RESULT_RECONCILIATION.md) | Exact deterministic result reconciliation | Approved M3 v1 specification; **binding reference -> binding reference** | `ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M3_VERIFICATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `docs/README.md`, `ROADMAP.md` | M3 contracts, 10 decisions and 36 AC families | Keep unchanged |
| [docs/M3_VERIFICATION.md](../M3_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `docs/README.md`, `ROADMAP.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/M4_LIFECYCLE_RESERVATIONS.md](../M4_LIFECYCLE_RESERVATIONS.md) | Synthetic lifecycle/admission/budgets/recovery | Approved M4 v1 specification; **binding reference -> binding reference** | `ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M4_VERIFICATION.md`, `docs/README.md`, `ROADMAP.md`, `tests/test_m4_recovery.py` | M4 contracts, 12 decisions and 40 AC families | Keep unchanged |
| [docs/M4_VERIFICATION.md](../M4_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `AGENTS.md`, `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `docs/README.md`, `ROADMAP.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/M5_ISOLATED_WORKER.md](../M5_ISOLATED_WORKER.md) | Worker/closure/V2 staged obligations | Approved staged M5 v1; only P1 implemented; **binding reference -> binding reference** | `ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M5_P2_READINESS.md`, `M5_VERIFICATION.md`, `docs/README.md`, `ROADMAP.md`, `tests/m5_review.py` | M5-D01..12, AC-01..40 and O/I/L gates | Keep unchanged |
| [docs/M5_P2_READINESS.md](../M5_P2_READINESS.md) | Dated measured host/platform feasibility and HOLD | Readiness evidence and blockers; not provisioning approval; **active -> active** | `AGENTS.md`, `NEXT_STEPS.md`, `PRODUCT_INTEGRATION_PLAN.md`, `PRODUCT_PACKAGE_VERIFICATION.md`, `PRODUCT_WORKFLOW_VERIFICATION.md`, `ROADMAP.md` | Host measurements, denied queries, pins, B1-B7 and exact proposed scope | Keep unchanged |
| [docs/M5_VERIFICATION.md](../M5_VERIFICATION.md) | Dated milestone implementation/verification | Historical verification; exact scope/date only; **historical -> historical** | `AGENTS.md`, `ARCHITECTURE.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `M5_ISOLATED_WORKER.md`, `M5_P2_READINESS.md`, `NEXT_STEPS.md`, `docs/README.md`, `ROADMAP.md` | Unique commands, counts, failures, limits and acceptance evidence | Keep evidence; label dated assessments in place |
| [docs/NEXT_STEPS.md](../NEXT_STEPS.md) | Current bounded handoff and next proposal | Active scope/next task; proposal is not approval; **active -> active** | `AGENTS.md`, `ARCHITECTURE.md`, `AUDIT_FINDINGS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `GIT_PREPARATION.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `docs/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Current stop; links to exact next authorization | Keep; consolidate current routing/status where duplicated |
| [docs/POST_M0_FOUNDATIONS.md](../POST_M0_FOUNDATIONS.md) | Historical dependency/sequencing assessment | Dated rationale, not current work queue; **historical -> historical** | `DECISIONS.md`, `M1_AUTHORITY_BOUND_PLANS.md`, `M2_ARTIFACT_PACKAGES.md`, `docs/README.md`, `ROADMAP.md`, `history/CONTEXT_BEFORE_2026-10-25.md` | Unique simpler alternatives and sequencing reasoning | Keep evidence; label dated assessments in place |
| [docs/PRODUCT_INTEGRATION_PLAN.md](../PRODUCT_INTEGRATION_PLAN.md) | P1 source snapshot, gap matrix and vertical slices | Historical assessment/proposal; later deliveries linked; **historical -> historical** | `PRODUCT_WORKFLOW_VERIFICATION.md`, `docs/README.md` | Journey ACs, source evidence, backend/Actions alternatives | Keep evidence; label dated assessments in place |
| [docs/PRODUCT_PACKAGE_VERIFICATION.md](../PRODUCT_PACKAGE_VERIFICATION.md) | Current operator commands plus C33 evidence | Operator guide; dated verification and unapproved next model scope; **active -> active** | `AGENTS.md`, `README.md`, `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `NEXT_STEPS.md`, `PRODUCT_INTEGRATION_PLAN.md`, `PRODUCT_WORKFLOW_VERIFICATION.md`, `docs/README.md`, `ROADMAP.md` | 415-test/compatibility/replay/demo evidence; future quality gates | Keep; consolidate current routing/status where duplicated |
| [docs/PRODUCT_WORKFLOW_VERIFICATION.md](../PRODUCT_WORKFLOW_VERIFICATION.md) | Original C32 intake-to-plan commands and evidence | Historical C32 verification; C33 owns current continuation; **historical -> historical** | `AGENTS.md`, `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `NEXT_STEPS.md`, `PRODUCT_INTEGRATION_PLAN.md`, `PRODUCT_PACKAGE_VERIFICATION.md`, `docs/README.md`, `ROADMAP.md` | 392-test results, original checkpoints/negative cases | Keep evidence; label dated assessments in place |
| [docs/README.md](../README.md) | Default navigation and authorities by task | Routing only; does not create requirements; **active -> active** | `AGENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `NEXT_STEPS.md`, `ROADMAP.md`, `history/CONTEXT_BEFORE_2026-10-25.md`, `history/DOCUMENTATION_REFACTOR_2026-10-25.md`, `tests/m5_review.py` | Authority map and direct links | Keep; consolidate current routing/status where duplicated |
| [docs/ROADMAP.md](../ROADMAP.md) | Sequencing, 19-owner tracker, working/release gates and SC-01 | Delivery obligations; proposed work needs separate approval; **active -> active** | `AGENTS.md`, `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `DOMAIN_WORKFLOWS_REVIEW.md`, `M0_VERSIONED_BASELINES.md`, `M1_AUTHORITY_BOUND_PLANS.md`, `M3_VERIFICATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M4_VERIFICATION.md`, `M5_ISOLATED_WORKER.md`, `M5_P2_READINESS.md`, `M5_VERIFICATION.md`, `NEXT_STEPS.md`, `POST_M0_FOUNDATIONS.md`, `PRODUCT_INTEGRATION_PLAN.md`, `PRODUCT_PACKAGE_VERIFICATION.md`, `PRODUCT_WORKFLOW_VERIFICATION.md`, `docs/README.md`, `docs/adr/README.md`, `history/CONTEXT_BEFORE_2026-10-25.md`, `tests/m5_review.py` | Tracker rows, deferral triggers and SC acceptance | Keep; consolidate current routing/status where duplicated |
| [docs/adr/01-versioned-baselines.md](../adr/01-versioned-baselines.md) | Foundational design alternatives and invariants | Full ADR PROPOSED; approved milestone subsets only binding; **active -> active** | `DECISIONS.md`, `M0_VERSIONED_BASELINES.md`, `docs/README.md`, `docs/adr/README.md` | Unique rationale, failure scenarios and reconsideration triggers | Keep unchanged |
| [docs/adr/02-deterministic-lifecycle.md](../adr/02-deterministic-lifecycle.md) | Foundational design alternatives and invariants | Full ADR PROPOSED; approved milestone subsets only binding; **active -> active** | `DECISIONS.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `docs/README.md`, `docs/adr/README.md` | Unique rationale, failure scenarios and reconsideration triggers | Keep unchanged |
| [docs/adr/03-artifact-identity.md](../adr/03-artifact-identity.md) | Foundational design alternatives and invariants | Full ADR PROPOSED; approved milestone subsets only binding; **active -> active** | `DECISIONS.md`, `M3_RESULT_RECONCILIATION.md`, `docs/README.md`, `docs/adr/README.md` | Unique rationale, failure scenarios and reconsideration triggers | Keep unchanged |
| [docs/adr/04-isolated-execution.md](../adr/04-isolated-execution.md) | Foundational design alternatives and invariants | Full ADR PROPOSED; approved milestone subsets only binding; **active -> active** | `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `docs/README.md`, `docs/adr/README.md` | Unique rationale, failure scenarios and reconsideration triggers | Keep unchanged |
| [docs/adr/05-safe-repair.md](../adr/05-safe-repair.md) | Foundational design alternatives and invariants | Full ADR PROPOSED; approved milestone subsets only binding; **active -> active** | `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `docs/README.md`, `docs/adr/README.md` | Unique rationale, failure scenarios and reconsideration triggers | Keep unchanged |
| [docs/adr/06-persistence-replay.md](../adr/06-persistence-replay.md) | Foundational design alternatives and invariants | Full ADR PROPOSED; approved milestone subsets only binding; **active -> active** | `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `M0_VERSIONED_BASELINES.md`, `M3_RESULT_RECONCILIATION.md`, `M4_LIFECYCLE_RESERVATIONS.md`, `M5_ISOLATED_WORKER.md`, `docs/README.md`, `docs/adr/README.md` | Unique rationale, failure scenarios and reconsideration triggers | Keep unchanged |
| [docs/adr/README.md](../adr/README.md) | Index and critique of foundational ADR proposals | Proposal navigation; accepted subsets recorded in DECISIONS; **active -> active** | `ARCHITECTURE.md`, `CAPABILITY_REQUIREMENTS.md`, `DECISIONS.md`, `docs/README.md`, `adr/01-versioned-baselines.md`, `adr/02-deterministic-lifecycle.md`, `adr/03-artifact-identity.md`, `adr/04-isolated-execution.md`, `adr/05-safe-repair.md`, `adr/06-persistence-replay.md`, `history/CONTEXT_BEFORE_2026-10-25.md`, `tests/m5_review.py` | Unique assessment/trade-offs and dependencies | Keep; consolidate current routing/status where duplicated |
| [docs/history/CONTEXT_BEFORE_2026-10-25.md](../history/CONTEXT_BEFORE_2026-10-25.md) | Preserved entry-point snapshots | Historical evidence; instructions never current; **historical -> historical** | `AGENTS.md`, `CURRENT_STATE.md`, `DECISIONS.md`, `NEXT_STEPS.md`, `docs/README.md`, `ROADMAP.md`, `history/DOCUMENTATION_REFACTOR_2026-10-25.md` | Original status, negative evidence and compatibility anchors | Keep evidence; label dated assessments in place |
| [docs/history/DOCUMENTATION_REFACTOR_2026-10-25.md](../history/DOCUMENTATION_REFACTOR_2026-10-25.md) | Prior consolidation inventory/preservation verification | Historical maintenance evidence; **historical -> historical** | `docs/README.md` | Dated counts, original inventory and preservation limits | Keep evidence; label dated assessments in place |
| `docs/history/DOCUMENTATION_CONSOLIDATION_2026-11-07.md` | This inventory and preservation evidence | Historical maintenance record; absent -> historical | New links from docs/README.md, NEXT_STEPS.md and DECISIONS.md | This run's classification/checks and unresolved parity | Add; no new requirements |

## Consolidation and contradiction resolution

Default navigation is now **AGENTS -> docs/README -> CURRENT_STATE -> ARCHITECTURE ->
CAPABILITY_REQUIREMENTS -> NEXT_STEPS**, using affected sections rather than loading the
whole tree. The index assigns implementation, scope/acceptance, architecture,
decisions/findings, active handoff, binding contracts and dated evidence to their owners.

- CURRENT_STATE replaces repeated milestone test tables and Git/approval chronology
  with the actual product boundary and pointers to original evidence.
- NEXT_STEPS drops C29-C33 narratives, historical suite counts, remote-tracking state
  and implementation recap; it retains active scope, one next proposed product task and
  links to exact resource/quality/security gates.
- AGENTS replaces spent implementation/commit instructions with the current docs-only
  boundary. DECISIONS retains every C01-C33 row and adds C34; no prior grant is renewed.
- ROADMAP drops its repeated milestone preamble. CAPABILITY_REQUIREMENTS drops three
  delivery recap paragraphs before the v3 revision history. Their original verification
  records and delivery evidence remain; requirement/acceptance text is untouched.
- Root README and dated assessment/index banners distinguish legacy commands and old
  source snapshots from today's operator workflow. No historical finding, specification,
  verification count, failed case or acceptance outcome is rewritten.

The three operational entry files AGENTS/CURRENT_STATE/NEXT_STEPS fall from **333 lines /
2,795 words to 259 lines / 2,064 words**. This measures entry-point prose, not total stored
history or model/runtime performance; the index and this inventory add deliberate routing.

| Confusing summary before | Resolution and verified basis |
| --- | --- |
| Hyper-V tools/candidate treated as a product dependency | M5 retains its approved conditional pilot design; [M5 platform choice](../M5_ISOLATED_WORKER.md#threat-model-and-platform-choice) and [P2 HOLD](../M5_P2_READINESS.md) establish no qualified worker. Current summaries explicitly separate backend qualification from proposal/review work |
| C21 disconnected graph description read as the entire current product | [product_workflow.py](../../app/core/product_workflow.py) is the current fixed local operator graph over actual M0/M1/M2/M2-R; [react_controller.py](../../app/core/react_controller.py) remains separate. ARCHITECTURE points to its integrated section before the retained C21 snapshot and labels legacy graph sections |
| M5 P1 offline success read as real isolation/authority | [execution_lifecycle_service.py](../../app/core/execution_lifecycle_service.py) and [worker_protocol.py](../../app/core/worker_protocol.py) use synthetic evidence/concrete fake supervisor only; real-process guard proof is not platform proof. All O/I/L and P2-P4 gates remain unchanged |
| “POM remains proposed” omits C33 package review | [product_workspace.py](../../app/core/product_workspace.py) registers immutable inert proposals, rechecks whole-package review and reports closure unverified. ROADMAP now distinguishes authored POM candidates/review from unqualified live generation/runtime correctness |
| Prepared provider policy mistaken for live generation | [PreparedProviderAdapter](../../app/core/generation_proposal.py) unconditionally raises PROVIDER_GENERATION_DISABLED. Typed settings are neither permission nor real usage metering; NEXT_STEPS links the unapproved proposal-only scope |
| GitHub Actions CI equated with generated-test execution | No .github/workflows directory exists locally. [Original Actions assessment](../PRODUCT_INTEGRATION_PLAN.md#github-actions-ci-first-execution-only-after-separate-qualification) already separates offline CI from a separately qualified worker; index/roadmap now surface that distinction. Remote settings were not queried |
| 415 tests/package review treated as working-product or release acceptance | [C33 evidence](../PRODUCT_PACKAGE_VERIFICATION.md) is offline custody/review/recovery proof. [Working-product](../ROADMAP.md#first-controlled-working-product-gate) still requires owned-Lab isolated execution, reconciled evidence/results and diagnosis; [initial release](../ROADMAP.md#initial-product-release-gate) adds quality/operational obligations. Both remain open |
| Old stop/commit instructions or private-Git status read as current directives | Dated records retain their original text. AGENTS/NEXT_STEPS own this docs-only stop; DECISIONS records spent grants and C24/C27 publication. ROADMAP's current Git summary is corrected without a new remote-state claim |

## Retention, archives and ambiguity

All **9 binding M0-M5 specification/contract/rationale documents** remain at their exact
paths and bytes, including M5's staged acceptance and controls. All **6 individual ADRs**,
**7 milestone verification records**, C32 verification, AUDIT_FINDINGS, DOMAIN_WORKFLOWS_REVIEW,
M5_P2_READINESS and both prior history files remain unchanged. C33 verification gains
only a scope banner; its entire original record/guide remains intact. No ADR decision
or security finding is changed. The CAP normative body, every 19-owner tracker row,
SC-01 acceptance and working/release gate text retain their original content.

**No document moved, deleted or newly relocated to an archive.** Existing history stays
in place. POST_M0_FOUNDATIONS, PRODUCT_INTEGRATION_PLAN and GIT_PREPARATION gain dated
historical-context labels; the ADR index and root README distinguish old descriptions
without rewriting those records. Old heading/compatibility anchors are retained.

**Three uncertain standalone legacy documents are retained:** both root DOCX files and
RESET_INSTRUCTIONS.txt. DOCX paragraph text was inspected read-only using ZIP/XML.
They describe v8 design/setup/reset, but byte/content parity with README/current source,
authorship/provenance and supported procedure status are not established. They may
contain unique material; no replacement equivalence is claimed. The index explicitly
excludes their install/reset commands from current product instructions. Revisit only
if an authorized supported-setup/runbook task needs to reconcile them.

## Exact change inventory

Fourteen existing Markdown files modified:

- [AGENTS.md](../../AGENTS.md)
- [README.md](../../README.md)
- [docs/README.md](../README.md)
- [docs/CURRENT_STATE.md](../CURRENT_STATE.md)
- [docs/NEXT_STEPS.md](../NEXT_STEPS.md)
- [docs/ARCHITECTURE.md](../ARCHITECTURE.md)
- [docs/CAPABILITY_REQUIREMENTS.md](../CAPABILITY_REQUIREMENTS.md)
- [docs/DECISIONS.md](../DECISIONS.md)
- [docs/ROADMAP.md](../ROADMAP.md)
- [docs/GIT_PREPARATION.md](../GIT_PREPARATION.md)
- [docs/POST_M0_FOUNDATIONS.md](../POST_M0_FOUNDATIONS.md)
- [docs/PRODUCT_INTEGRATION_PLAN.md](../PRODUCT_INTEGRATION_PLAN.md)
- [docs/PRODUCT_PACKAGE_VERIFICATION.md](../PRODUCT_PACKAGE_VERIFICATION.md)
- [docs/adr/README.md](../adr/README.md)

One new Markdown file: this report. No moves/deletions/staged files.

## Verification boundary and results

Passed local checks:

- `.venv/Scripts/python.exe -B tests/m5_review.py`: **43 Markdown files, 1,097 local
  links, 418 anchor references**, 12 M5 decisions, 40 staged AC families, 29 O portions
  and all 19 delivery owners. Before: 42 files / 988 links / 397 anchor references.
- Two actual documentation-reference tests passed in **1.133 s**, zero failures/errors/
  skips: `test_m5_handoff.Handoff.test_m5_ac_40_preserved_decisions_staged_gates_owners_and_links`
  and `test_m4_recovery.Recovery.test_m4_ac_40_approved_decisions_and_acceptance_inventory`.
  Run with the existing `.venv` Python, `-B`, `tests` on `sys.path`, and
  `unittest.defaultTestLoader.loadTestsFromNames` / `TextTestRunner(verbosity=2)`.
- Read-only standard-library/Git snapshot comparison: **all 660 original heading/explicit
  anchors and 414 distinct stable identifier tokens retained**; 19 tracker rows,
  all 33 prior C rows, ADR decision rows, CAP normative body, SC-01 acceptance and both
  product/release gates preserved. All **28 protected original Markdown files** and
  **128 original non-Markdown files** match HEAD byte for byte. The C33 record remains
  intact after its added banner; every old path exists.
- All **201 source-line links** are within the referenced files' bounds; local Markdown
  targets/anchors resolve. Explicit reference-definition/HTML href scan found no extra
  link forms to validate. **110 external URLs** pass syntax checks only; no live HTTP
  availability, version/security research or remote Git state verification was performed.
- `git diff --check`, exact 14-modified/1-new Markdown inventory, empty index, unchanged
  HEAD and bounded private-key/provider-token/credential-URL/JWT pattern scan pass.
  No secret-pattern matches, runtime artifacts or unintended behavior/config changes.
  This is scoped author review, not an independent security attestation.

The first whitespace check caught an accidental line-ending conversion in DECISIONS;
its original LF format was restored and the rerun passed. A preliminary token pattern
matched public task/stop anchor substrings; the corrected pattern requires a token
boundary. Existing file newline styles are retained. The **415-test C33 suite is historical and was not rerun**: only Markdown
changed, contract/source/test/dependency bytes are unchanged, no paths moved, and the
actual document-reference consumers above were checked. No product demonstration,
provider/browser/generated-code execution or worker qualification is claimed.

## Next product task

The next actionable implementation proposal remains **bounded proposal-only provider
scenario/test generation in the existing project**, using the existing typed proposal,
workflow, workspace and CLI modules, separate human reviews and execution disabled.
[The C33 next-authorization section](../PRODUCT_PACKAGE_VERIFICATION.md#immediate-next-authorization-boundary)
owns exact proposed provider/deployment/disclosure, durable usage accounting, caps and
held-out acceptance. No implementation permission is granted here. Worker P2 remains
a separate HOLD; no gate or capability obligation is postponed by this consolidation.

## 2026-11-12 recoverable consolidation

The engineering-reset directive authorizes removal of generated UI artifact bulk and
consolidation of repeated status/handoff narratives while preserving original decisions
and evidence. The pre-reset965-file source/docs/tests tree was archived and every ZIP
entry rehashed before removal. Archive: `tmp/engineering-reset-20261112/recovery-before.zip`,
SHA256 `d9e7c5da1d988ceffa994bfdb556d567a5479aa2366ea146aae5218fbb9d9bc2`.
It is a local recovery archive, excluded from Git/publication, not an off-machine backup.

Removed86UI artifact files/8,023,125bytes, including66screenshots, four duplicative
UI Markdown records and their generated JSON/log artifacts. Original names/bytes/hashes
are retained in the ZIP; [machine inventory](../checkpoints/engineering-reset-20261112.json)
records each removed path. `docs/operator-console/sources.json`, original API/batch
manifests/receipts, packages, model outputs and approval records remain in place.

Replaced the1675-line root README,360-line CURRENT_STATE,271-line NEXT_STEPS,
402-line AGENTS and repeated console/index context with concise current navigation.
Original bytes are recoverable by their ZIP paths; standing engineering rules and all19
capability owners/contract obligations remain. Updated source links resolve to the
consolidated console guide. Historical claims are not relabelled as new verification.

To recover, verify the archive hash, then extract to a NEW ignored directory and inspect
the requested original paths. Never overlay an active workspace or restore old approvals
as fresh authority. A source-only local checkpoint is prepared separately after review;
no staging/commit/push is implied. Normative M0-M5/CAP/ADR records are retained because
they still own accepted obligations, even when their implementations are incomplete.
