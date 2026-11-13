# ATS AI systems, domain intelligence, security and scalability assessment

Subsequent scoped evidence: [native multi-model implementation and actual comparison](PRODUCT_MODEL_EFFECT_VERIFICATION.md#native-multi-model-routing-and-actual-experiments)
demonstrate real Groq/Gemini protocols/counters and six bounded public inference
requests, with no accepted proposal and one post-send HTTP 503. The experiment is
closed and all holds preserved. This updates native-provider implementation status;
it does not close N02/N03/FIT-03, independently validate semantics or establish
production security. The source assessment and fresh-run claims below retain their
original dated scope; they are not a rerun of the new implementation.

Assessment date: 2026-11-13. Source baseline: local commit
`63d8588073dc77ac89ec1f09e944711463eb8c5c`, initially clean with an empty index.
This is an assessment, not authorization to implement the proposed increments.
No business behavior, original contracts/approvals, historical evidence or ledgers changed.
Public primary-source research and isolated local fixtures were used; no real model
call, target run, credential access, installation, migration or deployment occurred.

## Judgment and evidence limits

ATS has a substantial local authority/evidence workbench and a narrowly demonstrated
owned API lifecycle. It does **not** yet demonstrate general domain understanding,
reliable autonomous test design, safe arbitrary generated execution, genuine
multi-provider portability, production tenant isolation or scalable operations.
The strongest implemented architecture is explicit review, immutable subjects,
bounded effects and retained failures. That is useful independently of AI quality.

Three findings change the next-step recommendation:

1. **Task/application binding is incomplete.** A fresh fixture probe paired a
   RealWorld baseline with a Vikunja context request. Assembly returned `ready`,
   selecting Vikunja `op_register`, with no required sources. Nine foreign-criterion
   documents were correctly excluded and the RealWorld oracle stayed unchanged.
   Thus metadata isolation works against the declared subject, but it cannot prove
   that the declared application belongs to that baseline/task. This is a current
   correctness gap, not a demonstrated private-data leak. See [N01](#new-assessment-findings).
2. **Domain inference is stranded, and was shallow.** The original classifier
   exists behind quarantine. Current onboarding validates declarations; it does not
   infer actors, business entities, workflows or invariants. Neither has independently
   measured domain-inference accuracy.
3. **Another mechanism validator would duplicate existing work.** The earlier next
   step named actor/resource ordering and required observations. Those checks already
   exist in `assess_structured_design` and `compile_intent`. The missing proof is
   independent completeness/correctness of the supplied grounding and obligation
   inventory, held-out generalization, and admission of generic prose—not another
   parallel compiler.

The inventory parsed 122 Python modules / 27,369 source lines and fingerprinted
924 tracked files. These counts describe inspection scope, not maturity. Source
inspection concentrated on the interfaces catalogued below, their callers,
contracts, tests and effect boundaries; this is not an independent human line-by-line
security audit. No list here claims to exhaust the entire AI field.

Evidence terms: **source** means inspected implementation; **fresh fixture/probe**
means this assessment's offline execution; **historical actual** means retained,
bounded genuine effects, not a new run. Proposed SLOs and acceptance thresholds are
recommendations, not achieved or user-approved release criteria.

Use exactly these capability statuses, always with the stated scope:

| Status | Meaning |
| --- | --- |
| IMPLEMENTED_REAL | Demonstrated using genuine relevant effects; may be narrow and historical |
| IMPLEMENTED_OFFLINE | Verified through controlled tests or fixtures only |
| LEGACY_QUARANTINED | Implementation exists but its normal runtime path is unsupported or denied |
| PARTIAL | Functionality exists, but the named acceptance is incomplete |
| DOCUMENTED_ONLY | Specified without the corresponding implementation |
| MISSING | No implementation found in the inspected product/source paths |
| UNVERIFIED | Evidence is insufficient for the stated claim |
| NOT_JUSTIFIED | Considered; added complexity has no demonstrated current benefit |

## Evidence catalogue

IDs in the matrix resolve to code and evidence here. A test reference establishes
only the tested subset. Dated counts are historical unless named in the fresh-run section.

| ID | Exact source / interface | Tests and evidence |
| --- | --- | --- |
| E01 | [M0 contracts](../app/baseline_contracts.py), [ReviewStore.record_review](../app/core/review_store.py#L253); [M1 policy](../app/core/plan_policy.py); [M2 policy](../app/core/artifact_policy.py); [M2-R record_review](../app/core/package_review_service.py#L224) | [M0 regressions](../tests/test_m0_regressions.py), [M1](../tests/test_m1_plans.py), [M2](../tests/test_m2_artifacts.py), [M2-R](../tests/test_m2r_reviews.py); exact approvals in E12 |
| E02 | [ProductState/build_graph/session](../app/core/product_workflow.py#L23), [ProductWorkspace.locked](../app/core/product_workspace.py#L114), [CLI](../app/product_cli.py) | [Workflow tests](../tests/test_product_workflow.py); [context workflow](../tests/test_context_workflow.py), fresh 9/9 |
| E03 | [Structured assessment](../app/core/scenario_design.py#L164), [intent compiler](../app/core/scenario_intent.py#L160), [literal triage](../app/core/scenario_evaluation.py#L27) | [Intent tests](../tests/test_scenario_intent.py), [grounding tests](../tests/test_scenario_grounding.py), [actual rejected intent](SCENARIO_INTENT_RESULT.md); E02 exercises compilation/custody/replay |
| E04 | [Context contracts](../app/context_contracts.py), [assembler](../app/core/context_engineering.py#L112), [source projections](../app/adapters/context_sources.py), [separate evaluator](../app/core/context_evaluation.py) | [17 context tests](../tests/test_context_engineering.py), [frozen labels](../tests/fixtures/context/benchmark.json), [recorded results](checkpoints/context-engineering-20261113.json), [guide](CONTEXT_ENGINEERING.md) |
| E05 | [Application contracts](../app/application_adapter_contracts.py), [pure wire/session port](../app/core/application_adapters.py), [registered profiles](../app/adapters/application_profiles.py) | [20 adapter tests](../tests/test_application_adapters.py), fresh; [source qualification](APPLICATION_ADAPTERS.md), [Vikunja format](../examples/applications/vikunja/context-api-format.json) |
| E06 | [Original domain inferrer](../app/agents/domain_inferrer.py#L149), [DomainProfile](../app/schemas.py#L72), [legacy invocation](../app/core/react_controller.py#L335) | Five new AST-only probes below; no tracked independently labelled domain-quality corpus found |
| E07 | [Extraction passes](../app/agents/extraction_agent.py#L141), [FAISS enrichment](../app/agents/extraction_agent.py#L208), [PDF extraction](../app/core/pdf_extractor.py) | Source-level legacy review; [F06/F15](AUDIT_FINDINGS.md); no current supported PDF-to-approved-requirements quality benchmark |
| E08 | [Chroma/JSON memory](../app/memory/agent_memory.py#L24), [lesson retrieval](../app/memory/agent_memory.py#L131), [embedding loader](../app/llm/huggingface.py#L20), [learner](../app/core/post_run_learner.py#L313) | Source inspection; not imported/executed; stored confidence and installed libraries are not measured benefit |
| E09 | [Legacy planner](../app/core/react_controller.py#L138), [tier router](../app/llm/router.py), [model constants](../app/config.py#L49), [active prompts](../prompts/agent_c_repair_v1.txt) | [Canonical F01-F18](AUDIT_FINDINGS.md); normal imports denied by E10 |
| E10 | [deny_legacy](../app/legacy_boundary.py), [main guard](../main.py#L18), [unsafe retained evaluator](../app/core/evaluator_engine.py) | [Secure-foundation tests](../tests/test_secure_foundation.py), fresh 4/4 including seven fresh-process denials before sensitive imports/effects |
| E11 | [V2 model effects](../app/core/model_effects.py#L752), [routed effects](../app/core/model_routing.py#L23), [native transport](../app/core/groq_proposal_transport.py), [pinned input bound](../app/core/groq_input_bound.py#L21), [credential launcher source](../app/credential_launcher.py#L128) | [Routing tests](../tests/test_model_routing.py), [native tasks](../tests/test_native_model_tasks.py); [qualification](PRODUCT_MODEL_EFFECT_VERIFICATION.md), [actual intent failure](SCENARIO_INTENT_RESULT.md). No credential data opened |
| E12 | [Owned APIExecution](../app/adapters/realworld_execution.py), [selected compiler](../app/core/selected_api_compiler.py#L60), [API template](../app/templates/selected_api/api.ts.txt), [result adapter](../app/core/selected_api_results.py) | [Actual API result](realworld/api-execution-20261111/ACTUAL_RESULT.md): 6 pass, 13 requests, five API criteria passed, two UI/manual HOLD, two deferred; not rerun |
| E13 | [Diagnosis rules](../app/core/failure_diagnosis.py#L9), [one-field repair](../app/core/failure_diagnosis.py#L69), [trial adapter](../app/adapters/realworld_diagnostic_trials.py) | [24 diagnosis tests](../tests/test_failure_diagnosis.py), fresh; [actual 33-request batch](realworld/failure-intelligence-20261112/ACTUAL_RESULT.md), not rerun |
| E14 | [Console request policy](../app/operator_console.py#L72), [read projection](../app/core/operator_read_model.py#L161), [DOM components](../app/operator_frontend/ui.ts) | [Console tests](../tests/test_operator_console.py), [dated browser/UX evidence](OPERATOR_CONSOLE.md); no new browser run |
| E15 | [Legacy JSONL telemetry](../app/core/telemetry.py#L39), [quality monitor](../app/core/quality_monitor.py#L247) | Source inspection; accounting claims must instead resolve E11/E12/E13 custody records |
| E16 | [Declared onboarding](../app/product_contracts.py#L66), [inspect_application](../app/core/application_scope.py#L32), [scoped discovery](../app/core/scoped_discovery.py#L53), [owned discovery adapter](../app/adapters/realworld_discovery.py) | [14 onboarding tests](../tests/test_application_onboarding.py), fresh; [scoped tests](../tests/test_scoped_discovery.py), [discovery evidence](SCOPED_DISCOVERY_VERIFICATION.md) |
| E17 | [Bounded integer design](../app/core/scenario_coverage.py#L22), [recursive Playwright parser](../app/core/playwright_results.py#L56), [M3 reconciliation](../app/core/result_reconciliation.py#L280) | [Coverage tests](../tests/test_scenario_coverage.py), [M3 tests](../tests/test_m3_results.py); actual selected M3 evidence in E12 |
| E18 | [M4 SyntheticDispatcher](../app/core/lifecycle_service.py#L48), [V2 execution service](../app/core/execution_lifecycle_service.py#L57), [FakeSupervisor/real_worker denial](../app/core/worker_protocol.py#L377), [closure](../app/core/artifact_closure.py) | [M4 reservations](../tests/test_m4_reservations.py), [M5 lifecycle](../tests/test_m5_lifecycle.py); [M5 contract](M5_ISOLATED_WORKER.md). A real general-purpose M5 worker is not implemented |
| E19 | [Python declarations](../requirements.txt), [Node manifest](../playwright_project/package.json), [Node lock](../playwright_project/package-lock.json), [six ADRs](adr/README.md) | Installed metadata below; [FIT matrix](ARCHITECTURE.md#versioned-architecture-fitness-and-assurance-matrix). Clean install/CI/security audit remain unverified |

## Current and target architecture

Solid arrows below represent source-reachable supported interfaces, not permission
to exercise them. Actual sends/runs still require fresh exact authority. The graph
does not automatically perform the complete model-to-worker lifecycle.

```mermaid
flowchart TB
  U[Trusted local operator CLI] --> P[ProductWorkflow: fixed LangGraph, interrupts, SQLite checkpoints]
  U --> C[Read-only loopback console]
  P --> A[M0 baseline and M1/M2-R review stores]
  P --> W[ProductWorkspace: exact IDs, immutable custody, local lock]
  W --> X[Context request, registered public adapters, exact and lexical retrieval]
  X --> R[Controlled routed V2 attempts: mock chat/messages only]
  W --> N[Separately admitted native Groq V2 path]
  R --> Q[Raw receipt, intent compiler or proposal validator, assessment]
  N --> Q
  Q --> A
  U --> E[Exact selected package and execution authority]
  A --> E
  E --> RW[Owned RealWorld execution/diagnosis adapters]
  RW --> D[Specific network-none Docker worker/target profile]
  D --> M[Host receipts and selected M3 reconciliation]
  M --> F[Evidence-grounded diagnosis and reviewed repair proposal]
  A --> C
  M --> C
  F --> C
  S[M4 synthetic and M5 fake supervisor contracts] -. qualification only .-> E
  L[Legacy main and ReAct planner] --> Z[Import quarantine]
  Z -. blocks normal access .-> O[Original domain inference, PDF/FAISS extraction, Chroma memory, unsafe host evaluation and repair]
```

Control plane: project/source identities, effective reviews, disclosure, grants,
budgets, launch ownership and custody. Execution plane: a specifically qualified
native transport or owned worker/target profile. The latter may supply observations
but cannot approve requirements or attest its own trustworthiness. Inner M3 V1
`untrusted_import` remains distinct from separately bound host evidence.

The target keeps the same application/services/graph and adds missing contracts at
existing seams. It does not require microservices or a second orchestrator:

```mermaid
flowchart LR
  I[Scoped source intake: pinned documents and separately authorized observations] --> B[Reviewed task to baseline/application/source-set binding]
  B --> DP[Domain-understanding proposal: facts, inferences, unknowns and contradictions]
  DP --> HR[Human adjudication; any new requirement uses a separate M0 revision/review]
  HR --> CT[Existing context assembly and immutable manifest]
  CT --> V[Existing V2 admission and per-attempt accounting]
  V --> EV[Existing compiler plus independent grounding/obligation evaluation]
  EV --> M1[Existing pending M1 review]
  M1 --> PK[Qualified application/framework-specific package compiler]
  PK --> EX[Fresh exact authority and isolated execution profile]
  EX --> RES[Trusted collection, M3, diagnosis and retained evidence]
```

Architectural conclusions:

- The shared contracts and pure policies are useful boundaries. They coexist with
  large services: `model_effects.py` has 1,182 lines and handles ledger admission,
  transport, accounting, parsing and registration. Small hooks are preferable to a
  rewrite now; extract cohesive adapters only when testing/change coupling shows a need.
- Application independence is **partial**. Wire builders and context retrieval share
  interfaces, but the selected API template hardcodes `Token` and string captures;
  intent grounding describes `none/token` auth. The owned worker needs Node inside
  the target. A Bearer/integer descriptor cannot establish Vikunja package execution.
- Provider independence is **partial**. Controlled chat/messages demonstrate distinct
  protocols and bounded policy. Native provider execution remains a separate Groq
  path. This is not demonstrated live failover or a learned selector.
- Checkpoints store orchestration progress. Effect ledgers and immutable receipts
  establish attempted effects; checkpoints cannot make network/target effects atomic.
  `ProductState` uses cursors/IDs rather than new raw credentials. The legacy graph
  persisted resource/auth dictionaries and is a different, quarantined system.
- Versioned contracts, sidecars and tagged profiles preserve V1 identities. Do not
  add an application ID to every old M0 record to fix N01: an exact reviewed task
  binding can be additive. This simpler option must still invalidate stale bindings.
- Single-host filesystem identities/advisory locks assume a trusted local operator.
  Local review-context factories and a console cookie are not authenticated tenant
  authorization. Exported hashes prove identity, not the truth of assertions or a
  remote worker's honesty.

These conclusions retain the exact implemented subsets of the six proposed ADRs.
They do not approve the full ADR designs or infer new runtime authority from old text.
LangGraph's official distinction between [thread checkpoints and long-term stores](https://docs.langchain.com/oss/python/langgraph/persistence)
supports keeping these concerns separate; ATS's effect semantics require its own
receipts and no-resend rules. Installed source/tests, not latest examples, determine
the qualified API surface.

## Original versus current domain inference

### Exact original trace

1. `main.cmd_run` builds a run after loading resource configuration and calls the
   [legacy run_pipeline](../app/core/react_controller.py#L714). `build_graph` sets
   `infer_domain` as entry, then fixed edges lead to auth and crawling before the planner.
2. `node_infer_domain` calls `app.agents.domain_inferrer.infer_domain(base_url, resource)`.
   `_fetch_homepage` uses HTTPX with configured 15-second timeout components and redirects
   enabled, requesting homepage, `/sitemap.xml` and `/robots.txt`. It downloads the
   homepage before truncating text, removes scripts/styles/SVG/iframes, keeps 6,000
   text characters and up to 30 link candidates; sitemap/robots excerpts are capped
   at 3,000/1,000 characters. Exceptions are mostly suppressed or logged.
   This is not an overall deadline or pre-download response-size bound.
3. An embedded `_SYSTEM_PROMPT` asks for JSON `app_type`, `auth_type`, `has_rest_api`,
   `framework_hints`, `likely_routes`, `confidence`. A user message includes the URL
   and fetched excerpts. No separate active domain prompt file overrides this prompt.
4. `complete(Tier.CLASSIFICATION, max_tokens=512, label='domain_infer')` uses the
   legacy router's configured chain: Groq `llama-3.1-8b-instant`, then configured
   Cerebras/Mistral alternatives subject to process flags. The code's latency/free-tier
   comments are historical claims, not verified current service guarantees.
5. The eleven taxonomy labels are ecommerce, finance_saas, blog, crm, project_mgmt,
   healthcare, education, social, developer_platform, marketing_site and generic.
   A static label-to-feature map supplies broad nouns: for example tasks/sprints/team,
   patients/appointments/records, contacts/leads/deals or carts/checkout/orders/bidding.
   These are heuristic categories, not observed entities or validated workflows.
6. JSON parse/completion failure creates a generic/no-auth/false-API fallback with
   nominal confidence 0.3. Unknown app types normalize to generic. Parsed routes are
   merged with sitemap paths and both robots Allow **and Disallow** paths, capped at
   twenty. Resource auth type overrides the guess. The constructed `DomainProfile`
   contains category/auth/features/routes/API/framework/base URL/timestamp. Confidence
   is logged but absent from the persisted schema. Malformed field shapes can raise
   after the fallback block; the docstring's universal fallback claim is too strong.

Downstream influence was real in source but was not a full business ontology:

| Consumer | Actual influence | Risk / missing proof |
| --- | --- | --- |
| Extraction `_pass1_extract`, `_pass4_gap_analysis` | App/domain-scoped memory and category feature hints enter prompts; gap pass synthesizes requirements at confidence 0.60 | Category expectations can become invented rules; legacy auto-approval compounds the risk |
| Crawler `crawl_routes` and route expansion | Likely routes seed discovery, then sitemap/robots/spider/LLM expansion add candidates | A guessed or disallowed route is not authorized; redirects/host checks were incomplete |
| Auth handler | Resource configuration and inferred auth influence setup | Auth inference is not credential-audience or identity proof; guest/auth classifications were unreliable |
| Planner | Domain profile, requirements, suite and report summaries influence action selection | Model-chosen actions lack the new deterministic effect authority |
| Code generation / repair | Domain-scoped lessons/selectors, feature grouping, likely routes and domain hints influence prompts | Legacy memory is prepended to system instructions; source/lesson poisoning and oracle weakening remain |
| Learning / monitoring | App type/base URL partition some lessons and metrics | Confidence bumps and stored metrics do not demonstrate causal improvement |

No schema fields represent named actors, role-permission relationships, entity
cardinalities, state transitions, invariants, contradictions, claim-level witnesses
or calibrated uncertainty. `inferred_at` is a timestamp, not an evidence receipt.
Stripping scripts also removes some of the very fetch/framework signals requested
by the prompt. No source digest/version/redirect chain is bound to each inference;
raw completion custody is not the supported V2 receipt path.

Security controls were per-request timeouts and text truncation, not destination,
disclosure or effect authorization. There is no initial-origin/resolved-IP/redirect
policy in `_fetch_homepage`, no pre-download byte bound, no exact grant/budget and
no authoritative evidence/instruction separation. Robots is discovery data, never
permission. No requests were made to exercise those risks.

### Four separate answers

| Question | Finding |
| --- | --- |
| A. Original implementation exists | **Yes**, E06 and its legacy callers remain in source |
| B. Current implementation exists | **Yes as retained legacy code; no equivalent supported domain-inference service found** |
| C. Reachable through supported entry points | **No.** Main/controller/router guards deny normal invocation/import. `app.product_cli` uses E02/E16, not `infer_domain`. Direct AST probes are not reactivation |
| D. Domain-inference quality independently evaluated | **UNVERIFIED.** No adjudicated domain corpus, error rates, calibrated confidence or genuine independently evaluated domain-output evidence found |

The October audit established source/invocation existence; it did not establish
domain accuracy. Five fresh AST-only probes confirm redirect policy, robots route
inclusion, lost confidence, malformed-route failure, generic fallback and static
feature assumptions using substituted HTTP/completion. Passing these probes means
the observations reproduced, not that domain inference passed product acceptance.

### Proposed domain-understanding contract

Use a standalone, non-authorizing `DomainUnderstandingProposalV1`, not a restored
legacy module or a new ontology service. Bind project/application/environment/build,
task, baseline/source-set digests, source revisions, observation time and scope.
Represent claims about business purpose/domain, actors/roles/permissions, entities/
relationships, workflows/states/transitions, invariants/constraints and risk/testing
implications. Each claim needs an ID, claim kind, statement/structured relationship,
source witnesses with digest/selector/span, epistemic status (observed, inferred,
unknown or contradicted), and links to supporting or conflicting claims.

Keep model-self-reported confidence separate from evaluated confidence, with method
and evaluation provenance; allow unknown confidence. Include missing evidence,
contradictions, inference/model/task provenance, assessment and literal false approval/
execution fields. A taxonomy label may assist retrieval but cannot create actors,
requirements or target permissions. A proposed invariant from application behavior
is not automatically a business oracle. Any requirement change must become a
separate explicitly adjudicated M0 revision with the original evidence retained.

Simpler alternative: retain declared onboarding and operator-authored facts. It is
safer and adequate for two curated profiles, but does not meet source-aware domain
understanding acceptance. Prefer a typed proposal seam and small human-labelled
fixture corpus first. A KG, crawler or new model call adds no needed authority.
Disprove the proposal's benefit if it adds unsupported claims or fails to improve
reviewed source-claim/obligation coverage over that manual baseline.

## AI capability matrix

For every row, E-identifiers supply source modules/interfaces and relevant tests/
evidence; limitations are part of the status. Priority refers to the proposed
work, not permission. Measurable acceptance is intentionally narrower than an
unsupported claim of completing the whole capability family.

### A. Domain and requirements intelligence

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A1 Taxonomic domain discovery | LEGACY_QUARANTINED | E06/E09; five fresh probes | Route/auth/category guesses; confidence lost; unsafe fetch | Initial app orientation | Explicit operator category | Scoped intake, task binding | P1: retained raw proposal and per-claim witnesses; no silent fallback success |
| A2 Business ontology, entities/roles/invariants inference | MISSING | E06 lacks fields; E16 declares actors only | No general business model or independent accuracy | Source-aware test obligations | Reviewed facts/journeys | A1 replacement, E01/E04 | P1: held-out entity/permission/workflow labels with unsupported claims and abstention reported |
| A3 Actor/resource/journey dependency modeling | IMPLEMENTED_OFFLINE | E16, fresh 14 onboarding tests; E03 | Operator-declared graph; no domain inference; N01 | Explicit setup/ownership/scope | Flat reviewed journey list | M0, versioned onboarding | P1: bind chosen application/source set to baseline/task and reject mismatches |
| A4 Document understanding, PDF/OCR and dense enrichment | LEGACY_QUARANTINED | E07; FAISS/chunk and PDF source | OCR prerequisites/accuracy unverified; mutable enrichment | Convert SRS into candidates | Typed requirement JSON import | Safe parsers, extraction evaluation | P1: independently labelled source spans, omissions and hallucination rates; no imported approval |
| A5 Versioned requirements/oracle review | IMPLEMENTED_REAL | E01/E12 historical actual decisions | Local trusted reviewer, not enterprise identity or oracle truth | Preserve approved expectations | Immutable JSON plus explicit review | Project/evidence identity | P0 preservation: all stale/revoked/foreign subjects denied; old bytes retained |
| A6 Ambiguity/contradiction detection | PARTIAL | E07 validation/gap heuristics; E03 deterministic constraints | No supported general semantic ambiguity detector | Expose conflicting requirements | Explicit unresolved/conflict list | Witnessed domain claims, human review | P1: held-out contradictory/negated cases; report misses/false flags |
| A7 Numeric boundary, negative and invariant coverage reasoning | IMPLEMENTED_OFFLINE | E17, coverage tests | One operator-declared integer-rule family, no general test-design reasoning | Multiple scenarios per criterion | Manual case inventory | Approved criteria, explicit rule family | P1: preserve opposite oracles and expose unsupported methods rather than invent coverage |
| A8 Semantic change-impact analysis | MISSING | E01/E16 have revisions/dependencies only | No changed-build/requirement impact selection | Reuse/retest affected scope | Reviewed before/after diff | Stable relationships and result lineage | P2: seeded changes recover all affected obligations without declaring untouched behavior passed |
| A9 Risk-based test prioritization | MISSING | E07 priority tags; no qualified risk-selection model found | High/medium/low labels are not likelihood/impact analysis | Spend effort on witnessed business risk | Reviewed risk register and explicit selection | Domain/permission evidence, COVERAGE/EVAL | P2: prelabelled risks/omissions and selected obligations agree; no risk-derived invented oracle |

### B. Prompt and context engineering

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B1 Supported instruction hierarchy and structured output | IMPLEMENTED_OFFLINE | E03/E04/E11, fresh context workflow | Quoted user data/schema cannot prove semantic obedience | Bounded reviewable proposals | Deterministic intent catalog | V2 custody, immutable oracles | P1: invalid scope/oracle terminal, raw response retained, no retry/approval |
| B2 Active prompt templates and legacy examples | LEGACY_QUARANTINED | E09; prompt files override fallback strings | Unsafe repair instructions; divergent embedded versions | Reusable task instructions | Fixed reviewed versioned prompt | Version/provenance policy | P0: keep denied; no active/fallback divergence in any replacement |
| B3 Context assembly, relevance/freshness/provenance/windows | IMPLEMENTED_OFFLINE | E04, 17 fresh tests, 12-case record | Caller-declared scope/class/clock; N01; small tuned corpus | Inspectable task-specific evidence | Whole approved baseline | Exact task/source binding, M0 review | P0: wrong app/source/criterion never yields ready context; missing evidence visible |
| B4 Semantic context compression | MISSING | E04 uses exact chunks, no summarizer | Chunking is not meaning-preserving compression | Larger evidence within budgets | Exact span selection | Held-out sufficiency evaluation | P2: compare fidelity/recall/cost at equal budgets before adoption |
| B5 Tokenization and framing qualification | PARTIAL | E11 native pinned BPE bound; E04 controlled byte bounds | Native profile-specific bound does not qualify routed providers; counts are not billing proof | Enforce model windows | Conservative bytes for mocks | Exact model/tokenizer/framing pins | P1 before any live adapter: recompute complete wire bound, reject unknown qualification |
| B6 Context caching | PARTIAL | E02/E04 content-addressed bundles | Custody/replay cache, not provider KV/prompt cache or measured hit savings | Reproducibility/no repeat effects | Immutable local artifacts | Scope/version/disclosure | P2: prove no stale/cross-scope reuse and measure real hit benefit before claiming savings |
| B7 Dynamic few-shot/example selection | MISSING | E03 reviewed catalogs; no selector found | Catalog bindings are not learned few-shot selection | Improve proposal reliability | Fixed operator example | Independent dataset, disclosure budget | P2: held-out improvement over fixed example at equal budgets, no oracle leakage |

### C. Retrieval and RAG

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C1 Exact references, dependency closure and lexical ranking | IMPLEMENTED_OFFLINE | E04 | Word-set overlap, not BM25; fixed byte chunks, not structural/semantic segmentation | Relevant bounded evidence | Exact pins only | Approved scope, source adapter | P1: held-out source/fact sufficiency vs exact-only and whole-baseline baselines |
| C2 Permission-aware metadata filtering/deduplication | IMPLEMENTED_OFFLINE | E04 fresh scope/negation/resource tests | Metadata checks are not authenticated tenant ACLs or semantic dedup | Avoid declared scope leakage | Separate per-project source lists | E01; trustworthy source labels | P0 before ingestion expansion: no cross-boundary spans; N01 regression retained |
| C3 Dense FAISS extraction and Chroma lesson retrieval | LEGACY_QUARANTINED | E07/E08 | Unpinned model acquisition, post-query scope filtering, no current quality evidence | Related source/lesson lookup | Current deterministic retriever | Safe embedding assets, source/permission policy | P2 only after measured lexical failures and controlled benchmark |
| C4 BM25, hybrid retrieval and learned/cross-encoder reranking | MISSING | No corresponding supported index/ranker found | Installed FAISS is not hybrid search | Vocabulary robustness | Exact plus current lexical scorer | C8 held-out labels, bounded cost | P2: compare BM25 first; adopt only measurable quality/latency benefit |
| C5 Hierarchical/context-aware/parent-child document retrieval | MISSING | E04 has fixed chunks and dependency edges | Source dependency closure is not a document hierarchy | Preserve schemas and section context | Adapter-created atomic operation records | Source structure, exact span contracts | P2: boundary-spanning facts recover without increasing false binding |
| C6 Query decomposition, multi-query, corrective/adaptive RAG | MISSING | E04 single deterministic query; no loop found | More retrieval/model loops risk cost and poisoning | Difficult cross-document questions | Explicit required dependencies | Evaluation and V2 budgets | P3: demonstrate failures simpler retrieval cannot solve; charge every attempt |
| C7 Grounded scenario generation | PARTIAL | E03/E04/E11; actual rejected proposal | Grounding availability and schema validity are not correct scenarios | Better source-informed design | Reviewed reference-only intent | Correct independent obligations, M1 | P1: independent held-out acceptance/abstention; preserve every rejection |
| C8 Retrieval evaluation | IMPLEMENTED_OFFLINE | E04 fixed labels/separate evaluator | Reference recall, not semantic fact recall/precision; tuned same-author corpus | Diagnose missing evidence | Manual labelled source checklist | Distinct source sets/labels | P1: held-out paraphrases, partial evidence, wrong-domain and sufficiency labels |

### D. Knowledge representations

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 Relational provenance and exact identity lineage | IMPLEMENTED_REAL | E01/E11/E12/E13 | Local trust, not semantic truth or remote attestation | Audit approvals/effects/results | Signed-off file manifest | Immutable IDs/revisions | P0: resolve each result to exact approved bytes and retain uncertain outcomes |
| D2 Dependency traversal and declared workflow graphs | IMPLEMENTED_OFFLINE | E03/E04/E16 | Finite declared DAGs; orchestration graph is not business state inference | Setup/order/cleanup correctness | Explicit predecessor lists | Valid source/actor/resource bindings | P1: cycles, unavailable captures and premature cleanup denied |
| D3 Temporal/versioned relationships and graph impact | PARTIAL | E01 snapshots/sequences, E16 build/dataset refs | Historical lineage exists; temporal semantic queries/impact absent | Explain changes and stale evidence | Revision diffs plus typed edges | Change-impact contract | P2: affected-edge queries agree with independently seeded changes |
| D4 Dedicated KG, ontology service and GraphRAG | NOT_JUSTIFIED | E01/E04/E16; comparison below | Extraction/summary cost and poisoned relations add trust burden | Potential global/multi-hop sensemaking | Typed records, SQL and adjacency traversal | Demonstrated global-query workload | P3: beat relational/exact baseline on held-out tasks at bounded maintenance/cost |

### E. Agent memory

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E1 Short-term working/checkpoint state | IMPLEMENTED_OFFLINE | E02 fresh restart/no-send tests | Thread progress, not cross-run verified knowledge | Resume review safely | Explicit persisted cursor | Stable thread/store identity | P0: interrupt/replay cannot infer approval or resend effects |
| E2 Episodic attempt/evidence histories | IMPLEMENTED_REAL | E11/E12/E13 historical receipts | Audit episodes, not an autonomous episodic-memory agent | Explain outcomes and holds | Immutable event/result files | Identity/custody | P1: source/task/model/context/result correlations complete for every failure too |
| E3 Curated verified-lesson input seam | PARTIAL | E04 lesson kind + verification digest allowlist | Caller-curated reference, not independent proof or memory service | Reuse reviewed failure evidence | Explicit incident/source record | Scope/version/reviewer policy | P1 before promotion: proof resolves to reviewed evidence; lesson never becomes oracle |
| E4 Semantic/procedural memory, confidence bumps and pruning | LEGACY_QUARANTINED | E08 Chroma, repair strategies/pruning | Similarity/confidence is not causal validation; global blocklist; non-atomic JSON | Reuse reliable procedures | Curated pinned lessons | Poisoning/retention controls, quality corpus | P2: held-out benefit, provenance, version invalidation and no cross-scope recall |
| E5 Production forgetting/retention and memory evaluation | MISSING | E04 has request filtering, not memory governance | No qualified deletion/restore/poison recovery lifecycle | Control stale/unsafe knowledge and storage | Manual retain/revoke lists | DATA/RECOVERY policy | P2 before persistent verified memory: revoke/forget/restore tests preserve audit history |

### F. Harness and orchestration

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 Deterministic LangGraph, HITL interrupts and persistence | IMPLEMENTED_REAL | E02/E12 exact local review flow; fresh replay tests | Supported workflow is fixed and operator-driven; not universal autonomous orchestration | Durable handoffs through review | Ordinary services plus explicit state machine | Authority/custody | P0: stale/wake-up input never approves; exact review remains necessary |
| F2 ReAct, plan-and-execute, decomposition and critique | LEGACY_QUARANTINED | E09 model planner and extraction/generate/repair nodes | Historical bounded-loop defects; named personas are not independent agents | Flexible exploration | Current deterministic workflow | Qualified tools, budgets, independent evaluation | P2/P3: outperform fixed workflow without extra forbidden actions or hidden retries |
| F3 Runtime multi-agent collaboration, skills, tool registry/MCP | MISSING | No supported agent dispatcher, MCP service or skill loader found | Codex tools/plugins and instructions are not ATS capabilities | Optional future specialized integrations | Typed service commands/static adapter registry | Authenticated tool catalog/effect admission | P3: justify a tool/task first; every invocation has least scope and immutable authority |
| F4 Deterministic guards and M4/M5 fake lifecycle | IMPLEMENTED_OFFLINE | E18 reservation/closure/cancel/owner tests | Synthetic/fake boundaries do not isolate generated code | Validate authority ordering | Keep execution disabled | Worker and destination qualification | P0: real profile passes hostile file/network/process/secret denial tests before use |
| F5 General sandbox/execution harness | PARTIAL | E12 real containers; E18 real_worker denies | Owned profile only; no arbitrary-code/tenant-safe fleet | Execute reviewed tests safely | One dedicated qualified worker | EXEC/DATA/AUTHENV/RECOVERY | P0 before broad execution: independent isolation and revocation/uncertainty matrix |
| F6 Proposed general guest/Hyper-V worker implementation | DOCUMENTED_ONLY | E18 and M5 specification; real_worker raises M5_WORKER_REQUIRED | Offline fake supervisor is not provisioning, guest collection or qualified isolation | Stronger execution separation | Keep unavailable or qualify one dedicated container profile | Actual compatibility/isolation evidence and fresh infrastructure authority | P0 gate if selected: prove denied capabilities and host/guest evidence separation before dispatch |

### G. Models and inference infrastructure

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 One native provider adapter with exact V2 accounting | IMPLEMENTED_REAL | E11; historical Groq response retained/rejected | One qualified deployment/task subset; consumed grants; unknown cost holds remain | Bounded real proposal intake | Explicit single one-shot adapter | Tokenizer/privacy/account/exact permission | P0: replay has zero sends/key lookups; no new call implied |
| G2 Provider-neutral catalog/capability/routing policy | IMPLEMENTED_OFFLINE | E11 two controlled protocols; E02 fresh fallback | Mock protocols, not genuine provider interchangeability | Explicit eligibility and per-attempt grants | Fixed qualified provider | Distinct adapter/wire qualification | P1: second genuine provider needs independent qualification and authorized comparison |
| G3 Finite fallback, timeout/error semantics and usage holds | IMPLEMENTED_OFFLINE | E11; controlled tests and actual native terminal failures | Only known pre-send unavailability advances; no general quota/health service | Prevent duplicate charges/effects | Terminal no-retry one-shot | Reserve/launch/receipt/settle | P0: timeout/post-send 429/invalid output never triggers another attempt |
| G4 Global quotas, backpressure, circuit breakers and live free-tier policy | PARTIAL | E11 finite catalog counters; E09 process flags | Per-ledger declared quotas are not account-wide provider telemetry | Respect shared capacity and spending | One explicitly authorized attempt at a time | Cross-project account policy/measurements | P1 before concurrency: all attempts share accounted admission; unknown capacity denies |
| G5 Learned/dynamic model routing | NOT_JUSTIFIED | No qualified learned selector found | No held-out quality/cost labels to train/promote a selector | Potential quality/cost optimization | Static task-capability policy | EVAL, actual comparable provider evidence | P3: outperform fixed policy under equal approved budgets with uncertainty reported |

### H. Evaluation engineering

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 Deterministic validators, oracle fidelity and mutation checks | IMPLEMENTED_OFFLINE | E01/E03/E04/E17, fresh tests | Correctness relative to supplied contracts; no proof contracts are complete | Reject malformed/forged proposals | Explicit human checklist | Exact source/criterion subjects | P0: each seeded authority/oracle/binding mutation is rejected with original bytes retained |
| H2 Golden datasets and independently adjudicated ground truth | PARTIAL | E04 fixed labels; E13 precommitted intervention manifest | Same-author/tiny sets; no independent human ground-truth review | Measure correctness instead of plausibility | Small reviewed held-out corpus | Reviewer separation, versioned labels | P1: independent labelled proposals/source claims, disagreements and abstentions retained |
| H3 Semantic judges, pairwise comparisons and calibrated LLM-as-judge | MISSING | E03 literal triage explicitly limits semantics | Keyword cues can mimic correctness; compiler coverage is not general NLP judging | Compare genuinely useful scenarios | Existing compiler plus blinded human rubric | H2, exact budgets, calibration | P1 deterministic/human evaluation first; judge agreement/false acceptance measured before promotion |
| H4 Trajectory/tool correctness, fault injection and adversarial evaluation | PARTIAL | E11/E18 crash/authority tests; E13 actual controlled interventions | No broad agent trajectory benchmark; worker is profile-specific | Preserve control under faults/attacks | Finite scenario/transition matrix | Real boundary receipts and owned ground truth | P1: corruption/cancel/crash/unknown-send matrix reports all terminal/held states |
| H5 Statistical confidence/generalization | MISSING | E04/E13 disclose small correlated samples | 37 references or three causes are not independent production trials | Bound uncertainty and avoid overclaims | Per-case results with explicit unknowns | Independent sampling and reviewed thresholds | P1: report denominators, grouped intervals and held-out splits; no tuned-set population claim |

### I. Observability and operations

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| I1 Operational audit trails/correlation and cost holds | IMPLEMENTED_REAL | E11/E12/E13 immutable request/receipt/effect IDs | Local custody; unknown cost is held, not zero; no account-wide billing proof | Explain who authorized what happened | Existing ledger/query exports | Shared subject/task/context IDs | P1: each failed/partial attempt links inputs, model/version, usage and evaluation |
| I2 Connected evidence/review dashboard | IMPLEMENTED_REAL | E14 historical local rendered views | Read-only loopback; no representative usability or authenticated hosting | Inspect actual state and HOLD/uncertainty | Product CLI | Sanitized read projections | P1 before writes: stale-action/permission/UX/accessibility qualification |
| I3 Legacy metrics, anomaly/drift heuristics and auto-tuning claims | LEGACY_QUARANTINED | E15/E08 | Incorrect metrics/order; heuristics are not drift validation or adaptation proof | Potential diagnostic signals | Ledger-derived factual counters | Correct event semantics/ground truth | P2: replay labelled timelines with no false success; calibrate alerts |
| I4 Unified traces/spans/metrics/alerts and operational evaluation dashboard | MISSING | No qualified OTel/export/alert pipeline found | LangSmith imports are not tracing deployment; product disables ambient export | Diagnose latency/error/cost patterns | Structured local trace export | Privacy/retention/correlation policy | P2: correlate every stage without exporting private content or granting authority |

### J. Adaptation and improvement

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| J1 Controlled experiments and assertion-preserving repair proposal | IMPLEMENTED_REAL | E13 actual paired good/defective builds | One resource-suffix repair and tiny cause corpus | Separate application/test/environment causes | Manual reviewed intervention | Original oracle, exact packages, controls | P1: extend held-out causes/mixed failures; retained defects remain detectable |
| J2 Feedback-to-memory/confidence adjustment | LEGACY_QUARANTINED | E08 learner and confidence bump/pruning code | Feedback content and repeat success are not independent causal validation | Potential reusable lessons | Human-curated incident evidence | Verified memory policy, held-out evaluation | P2: no unsupported lesson promotion; measure benefit vs no-memory baseline |
| J3 Prompt optimization, recursive improvement and dynamic tools | NOT_JUSTIFIED | E09 constants do not implement optimization; no guarded optimizer found | Prompt rewriting/self-reflection can reinforce errors | Possible later authoring improvement | Versioned reviewed proposal/diff | H2/H3, policy, rollback | P3: controlled held-out gain and no oracle/authority regression before guarded promotion |

### K. Testing-domain intelligence

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| K1 API stateful/negative/authorization/integration/regression slice | IMPLEMENTED_REAL | E12 real 6-test package; E13 defect control | One owned article domain; no general security certification | Retain meaningful defects and explicit results | Reviewed API scripts | Qualified package/target/auth/worker | P1: second app preserves exact IDs/oracles and exposes every not-run/HOLD outcome |
| K2 UI/static discovery | IMPLEMENTED_OFFLINE | E16 bounded local fixture/browser evidence | Static observations are not app-JS functional testing or complete DOM evidence | Ground selectors/identity hints | Scoped API/source observations | Target/session/destination qualification | P1: unsupported UI remains unresolved, never inferred from absence |
| K3 Manual and partial automation lifecycle | PARTIAL | E03 manual design references, E12 UI HOLD | No complete independent reviewed manual-case execution/import/export campaign | Useful design without execution | Reviewed manual checklist | MANUAL/HITL/COVERAGE owners | P1: stop after design/review/export; record human evidence without fabricated execution |
| K4 POM and fixture architecture | PARTIAL | E01 artifact contracts; proposal/POM seams in E11 | No qualified general maintainable POM generator; legacy inline tests | Reusable typed actions and fixtures | Small page/component objects | Framework/closure/review contracts | P2: assertions remain visible; shared helper changes invalidate exact review |
| K5 Four required language/library/runner profiles | PARTIAL | E12 TS/Playwright API runtime; E18 profile contracts | Python Playwright/pytest and Java/Python Selenium runners unimplemented | Broader automation needs | Qualify one profile at a time | FRAMEWORK/M3/EXEC/EXT | P2: each named profile gets separate closure/discovery/result/isolation evidence |
| K6 Accessibility/visual/performance product testing and flakiness handling | MISSING | UI QA evidence in E14 is not a generated-testing capability | No qualified testing profiles or general flakiness adjudication | Broader defect detection | Explicit manual/unsupported dispositions | Owned labelled labs, metrics and execution limits | P2: named profiles and held-out faults; never hide failures with retries/skips |
| K7 General application contract/security test generation | MISSING | E05 wire contract fixtures and E12 authorization cases are narrower | Library contract tests and a denial case are not schema-conformance or security-suite generators | Detect interface/security regressions | Reviewed explicit API/permission cases | Versioned schemas, threat model and isolated test profiles | P2: labelled schema/security faults detected without unrequested probing or false certification |

### L. AI security and governance

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| L1 Prompt/tool/RAG/memory injection and sensitive disclosure controls | PARTIAL | E04 role separation/filters; fresh synthetic counterexample | Regex misses opaque/semantic cases; labels are curated, not attested | Reduce data/instruction confusion | Trusted pinned source subset + human review | N01/N02, no autonomous effects | P0 before ingestion expansion: adversarial corpus, scope binding, privacy review and zero forbidden effects |
| L2 Production tenant identity, RBAC and delegated authorization | MISSING | E02/E14 explicitly local trusted operator | Subject equality/cookie/local context factory is not authenticated tenancy | Safe hosted collaboration | Remain single-operator/local | Identity/access/retention design | P0 before hosting: cross-tenant API/store/tool/evidence denial matrix |
| L3 Safe output handling versus legacy HTML/feedback | PARTIAL | E14 text DOM/CSP/origin checks; E10 denies F11 | Legacy unsafe renderer persists; broad exported-content assurance absent | Review untrusted evidence safely | Read-only escaped projections | Context-specific rendering tests | P0: malicious text stays inert; no unauthenticated write/feedback route |
| L4 Generated-code/tool-execution governance | PARTIAL | E01/E11/E12/E18 exact authority | Hashes do not sandbox code; arbitrary workers/MCP tools unqualified | Bound agency and protect host/target | No execution unless named profile qualified | Disclosure, closure, isolated supervisor | P0: deny unauthorized file/network/process/credential/tool actions at actual boundary |
| L5 Independent security review and production assurance | UNVERIFIED | FIT-03 open; no penetration/CVE audit claimed | Same-author probes cannot close independent assurance | Credible release decision | Explicit limited local boundary | Independent reviewer/ASVS threat tests | P0 release gate: record independent findings/dispositions and residual risk |

### M. Software and platform architecture

| Concept / subarchitecture | Status | Source / tests | Limitation / threat | Product value | Simpler alternative | Dependencies | Priority / measurable acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M1 Modular services/contracts and adapter boundaries | PARTIAL | E01-E05/E11-E13 | Some large coupled services, app-specific runtime assumptions | Extend without new orchestration | Current modular monolith | Qualified seam and compatibility tests | P1: add second app/provider without domain conditionals in generic policy |
| M2 Database integrity and durable recovery | PARTIAL | E01/E11/E18 CAS, transactions, owner epochs, hashes | Process-crash tests are not power-loss/restore/HA qualification | Prevent duplicate/lost authority/effects | Local SQLite plus immutable files | Exact schema/journal/lock invariants | P0: preserve acknowledged commands/holds under crash/restart; uncertain sends never replay |
| M3 Concurrency and model backpressure | PARTIAL | E02 nonblocking lock; fresh 8-thread probe | One mutation per workspace, busy errors; no global account semaphore | Bounded local contention | Serialize per project | Quota/accounting and measured workload | P1 before parallel calls: no oversubscription across projects or duplicate launch |
| M4 Queues, worker scheduling and distributed coordination | MISSING | No supported broker/fleet/scheduler found | CLI and one-shot workers do not provide fair queuing/HA | Concurrent jobs without blocking operators | Bounded durable local job table if needed | Measured contention, leases/cancel/admission | P2: killed claimant leaves uncertain work visible; fairness/latency measured |
| M5 Reproducible build/dependency security/CI/CD | UNVERIFIED | E19 lower bounds, missing direct dependencies, Node lock | Working venv masks omissions; regression conflicts remain | Repeatable qualification and updates | Explicit minimal direct dependencies | Harness owner and approved install scope | P0 before release: clean offline/reproducible environment and maintained gates with known failures adjudicated |
| M6 Artifact retention, backup/restore and secret management | PARTIAL | E02/E11/E12 custody; explicit private key launcher | No enterprise retention/ACL/encryption/restore qualification | Preserve evidence without leaks/unbounded growth | Manual retained local evidence | DATA/RECOVERY policy | P1: restore identity/holds/receipts, redact exports, never purge unresolved effects |
| M7 Kubernetes/microservices/Redis/Kafka infrastructure | NOT_JUSTIFIED | Local workload, lock/source measurements below | New distributed consistency/operations burden before need | Only if measured multi-host demand | Current process/SQLite; later local queue | Sustained measured limits and ownership | P3: migration benefits exceed smaller indexed/local-queue alternatives under failure tests |
| M8 Production capacity, SLOs, availability and cost per run | UNVERIFIED | Local load samples and one historical API timing only | No sustained load, tail latency, HA or provider bill evidence | Reliable planning/operations | Named single-host pilot assumptions | Workload, metrics, restore and quotas | P1 define/measure; no numerical production claim until repeated named-load qualification |

## Retrieval, knowledge, memory and harness choices

The current context path is retrieval-augmented prompt construction followed by
controlled proposal intake; it is not evidence that classical dense RAG or a
complete production RAG system is operational. The original [RAG work](https://arxiv.org/abs/2005.11401)
combines retrieved non-parametric knowledge with generation. ATS's exact/lexical
retrieval needs no vector service to serve the current pinned, small domain packs.

| Addition / design | Existing equivalent and simpler alternative | Decision / what would change it |
| --- | --- | --- |
| BM25 / reranker | Current word overlap; exact references and curated operation projections | Compare BM25 on held-out vocabulary failures before dense/reranked search. Missing implementation does not itself justify adoption |
| Dense/hybrid RAG | Legacy FAISS and Chroma exist but are unsupported; current exact/lexical pipeline is simpler | Do not reactivate legacy stores. Consider a small qualified embedding/ranker adapter only after recall failures survive structural chunking and source-binding fixes |
| Dedicated KG/GraphRAG | Immutable IDs, SQL provenance, declared dependency edges and DAG traversal already answer exact lineage/setup questions | Not justified now. [GraphRAG's research setting](https://arxiv.org/abs/2404.16130) concerns corpus-wide sensemaking and graph/community summaries; ATS has not shown that workload or benefit. Compare typed SQL/adjacency queries first |
| Verified memory | Historical receipts and curated context lesson references already supply a small evidence seam | Add evidence resolution, reviewer/scope/version/revocation policy before autonomous writes. Legacy confidence bumps are not verification |
| More agents / reflection | Fixed graph plus deterministic compiler; legacy planner/learner are separate | [ReAct](https://arxiv.org/abs/2210.03629) and [Reflexion](https://arxiv.org/abs/2303.11366) are relevant hypotheses, not proof ATS implements or benefits from their methods. No new agent runtime without measured task advantage and bounded effects |
| Semantic/LLM judges | Existing literal triage and structured compiler are a useful baseline | First independently evaluate grounding/obligation completeness. [Ragas](https://arxiv.org/abs/2309.15217) illustrates distinct retrieval/generation evaluation concerns; adopting its scores would not create ATS ground truth. Calibrate any judge against blinded human labels |
| Prompt optimization / learning | Versioned operator proposals can be reviewed and rolled back | Do not enable unbounded prompt rewriting or self-promotion. Compare an offline candidate against frozen held-out data, preserve failures and require explicit promotion |
| Hosted tools/MCP | Static service commands/adapters are enough for current tasks | No MCP dependency or broad tool registry now. An external tool would need a qualified identity/schema, disclosure policy, exact effect grant and injection-safe result handling |
| WAL / PostgreSQL / distributed queue | Current transactional stores and nonblocking per-workspace lock | Do not toggle WAL: authority guards require DELETE journal mode. [SQLite WAL](https://sqlite.org/wal.html) improves reader/writer overlap but still permits one writer, and changing ATS's guard assumptions needs review. Measure histories/locks before adding an index, local queue or migrated store |

For all additions: the disproof condition is failure to improve the named held-out
task, latency/reliability or operational cost at equal authority/budget constraints.
Advanced technique adoption is conditional; the nineteen product obligations remain
required. No technology choice may silently narrow them.

## Security threat model

Assets: approved oracles/reviews; provider/target credentials; source/private project
data; effect/budget authority; artifact/worker identity; raw response/result custody;
the host and target; retained uncertainty and audit history.

Adversaries include malicious uploaded/retrieved/model content, compromised targets,
wrong/forged observations and future untrusted tenants/tools. The present supported
boundary trusts the local operator/host/filesystem. A hostile same-user process is
not isolated by Python object seals, an advisory lock, a file digest or loopback.
No external exploitation, production probing or penetration test was performed.

### Trust-boundary review

| Boundary / attack | Current reachable path and controls | Open gap / required proof | Priority |
| --- | --- | --- | --- |
| User/tenant and uploaded requirement/source input | CLI, bounded strict JSON, exact M0 review; old PDF/model extraction denied | No authenticated public upload/tenant service; parser CPU/decompression and source-classification governance unqualified | P0 before hosted/untrusted ingestion |
| Webpage/DOM observations and target networks | Scoped local/static discovery and owned private pipe profile; explicit pin/identity/request policies | General crawling, DNS/redirect/browser subresource policy and arbitrary app JS isolation unqualified; absence in a partial crawl is not proof | P0 before expanded discovery |
| Retrieved context | Exact pins, scope aliases, age, untrusted trust labels, recognized injection/secret denials | N01 baseline/application binding; N02 opaque/semantic content; curated labels are not independent data classification | P0 before broader ingestion/model consumption |
| Memory poisoning | New path only accepts curated references as lower-authority evidence; legacy memory blocked through config | Resolving proof/reviewer authority, revocation, cross-run contamination and forgetting unimplemented | P1 before verified memory writes |
| LLM input/output | Fixed system/data roles, validated proposals/intent, raw receipt, exact oracle checks, pending M1 | Plausible wrong mechanics/omissions can survive generic schema/scope admission; independent grounding completeness needed | P1; never autoapprove |
| Tool invocation | Static typed CLI/service operations; no model-issued general tools/MCP | Future registry/delegation needs per-tool identity, least scope, budget and adversarial result policy | P0 before enabling tools |
| Generated code and execution workers | Exact package/closure/review and specific network-none container profile; generic M5 real worker denies | Arbitrary malicious code, escape/host/mount/process/egress tests and tenant isolation not qualified; Docker socket/control host remains privileged | P0 before arbitrary generated execution |
| Provider credentials/calls | Separate native one-shot V2 admission/transport, explicit private launcher, no SDK retry/fallback in supported route | Launcher intentionally loads a key before child admission; it is a credential operation, not a zero-key-lookup replay interface. Do not invoke it for status/audit. New real adapters need independent privacy/tokenizer/account qualification | P0 operational gate |
| Target sessions/identities | Synthetic per-run identities; private pipe/session bindings; unsupported profiles deny | No general SSO/MFA/token audience/rotation/reset governance; public descriptions confer no session authority | P1 before new auth/runtime profiles |
| Review/approval APIs | Exact project/subject/sequence, local context, current-parent checks; console GET-only | Local authority factory is not authentication; hosted writes need user identity, authorization, CSRF/replay/stale-action tests | P0 before interactive/hosted writes |
| Stores, logs, reports and exports | Immutable byte custody, path checks, sanitized projection, CSP/safe DOM; legacy feedback renderer denied | Remote reporter authenticity, full export redaction, ACL/encryption/retention/backup/restore incomplete; hashes cannot attest truth | P0 release / P1 local operations |
| CI/CD and dependency/model supply chain | Node lock and source-bound profiles; no installs or deploys here | Python lower bounds/missing direct deps, embedding first-use downloads, clean builds and vulnerability review unqualified | P0 before release/new runtime qualification |

### Current standards applied, without certification claims

Public sources were checked during this assessment. The standards inform this
threat model; ATS has not completed their verification or a compliance audit.

- [OWASP LLM Top 10, 2025](https://genai.owasp.org/llm-top-10/): LLM01/04/08 map to
  retrieved-input poisoning and instruction boundaries; LLM02/07 to disclosure;
  LLM03 to dependencies/model assets; LLM05 to rendered/generated outputs;
  LLM06/10 to effects and budgets; LLM09 to ungrounded or overclaimed results.
  These are review mappings, not passed controls.
- [OWASP Agentic Top 10, 2026](https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/)
  and its [published guide](https://genai.owasp.org/download/52117/?tmstv=1765059207):
  ASI01/02/03/05 concern redirected goals, tool/privilege misuse and code execution;
  ASI04/06 supply-chain/context poisoning; ASI07 future inter-agent exchanges;
  ASI08/10 uncontrolled propagation/agents; ASI09 misleading human trust. No distributed
  agent system currently exists to justify claiming its inter-agent security qualified.
- [OWASP ASVS 5.0.0](https://asvs.owasp.org/) is the stable release advertised by the
  official site, published 2025-05-30. Use versioned applicable requirements for input/
  file/API handling, identity/session/authorization, data protection, communications,
  configuration and logging. Proposed hosted scope should select and verify an ASVS
  level; a loopback cookie and source audit are not ASVS conformance.
- [NIST AI RMF 1.0 Core](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/):
  GOVERN maps to owners/authority/release accountability; MAP to scoped workloads and
  trust boundaries; MEASURE to independent labels, uncertainty and adversarial evidence;
  MANAGE to risk-prioritized fixes, constrained promotion and recovery. Its actions
  are not a mechanical certification checklist.
- [NIST AI 600-1](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence)
  supplies generative-AI lifecycle risk context. [SP 800-218A](https://csrc.nist.gov/pubs/sp/800/218/a/final)
  augments SSDF for AI model/system development/acquisition; apply secure dependency,
  provenance, evaluation and vulnerability-response practices. ATS is primarily a
  model-consuming system, not a foundation-model training program.

### F01-F18 reassessment

The [canonical historical register](AUDIT_FINDINGS.md) remains intact. The following
source-backed current dispositions supersede an interpretation that every old
finding is either fixed everywhere or actively exposed through the product CLI.
No finding is closed by this documentation task.

| Finding | Current source / supported-path disposition | Remaining gap / owner / next trigger |
| --- | --- | --- |
| F01 Oracle-weakening repair | Active repair prompt and old planner still weaken expectations, quarantined. E01/E03 preserve oracles; E13 demonstrates one unchanged-oracle repair | General causal adjudication/repair fidelity open; DIAG/EVAL before new repair profile |
| F02 Host execution/inherited environment | Legacy evaluator still launches with host environment, denied. E12 isolates a named container profile; E18 general real worker denies | Hostile generated code and independent isolation assurance open; EXEC before broader execution |
| F03 Filenames/shared destructive writes | Legacy writer/path defects retained and denied. Supported artifacts use bounded logical paths, exact bytes and contained per-run custody | Filesystem/reparse/hostile-code guarantees remain profile-specific; EXEC/DATA before new materializer |
| F04 Rejection/review bypass | Legacy autoapproval/materialization defects retained and denied. Effective exact M0/M1/M2-R gates exist in product services | No authenticated multi-user review; generic schema admission is not human acceptance; HITL before write APIs |
| F05 Mapping/coverage | Old shallow/title/invalid-ID parser retained and denied. E17/E12 provide recursive explicit-ID reconciliation and honest HOLD/deferred outcomes | General adapters/coverage-method correctness and reporter trust remain due; COVERAGE/FRAMEWORK before new runner |
| F06 Negation/scenario dedup loss | Legacy stopwords/dedup still discard meaning, denied through extraction/generation path. New context preserves distinct criterion/actor/resource identities | Semantic equivalence remains unproven; EVAL before dedup/automatic merging |
| F07 Incomplete loop/budget guards | Legacy planner counters remain flawed, denied. Product fixed gates and V2/M4 budgets bound their qualified effects | Cross-project quotas/distributed tool loops unimplemented; MODEL/RECOVERY before concurrency |
| F08 Extract-only/list-runs failures | Old learning-on-None and checkpoint SQL assumptions retained behind denied CLI. Product uses checkpointer public APIs and explicit workflow status | Safe supported document extraction/stop modes still incomplete; WORKFLOW at source-intake increment |
| F09 Auth configuration/execution mismatch | Legacy auth/storage-state mismatch remains. E05 descriptors and E12 owned sessions have narrower exact binding | General browser/SSO/MFA/auth audiences and second-app runtime unqualified; AUTHENV/EXEC before new profile |
| F10 Destination/skip enforcement | Legacy crawler remains unsafe/unsupported. E16 scoped fixture and E12 no-network private transport compensate within named scope | General initial URL/DNS/redirect/subrequest policy and arbitrary browser target access open; AUTHENV/EXEC before discovery expansion |
| F11 Unsafe HTML/feedback | Legacy HTML/unauthenticated feedback paths retained and denied. E14 read-only request policy, CSP and DOM text handling compensate | Hosted identity, interactive feedback and complete exported-content security unqualified; HITL/DATA before writes/hosting |
| F12 Non-reproducible dependencies | Still open: broad Python bounds, undeclared direct checkpointer/LangSmith/tokenizers/NumPy use, google.genai versus declared legacy SDK; working venv masks drift | Development harness/PORT before clean runtime/release qualification; no install/CVE audit performed |
| F13 False completion/exit status | Legacy successful exit despite incomplete results retained and denied. Product exposes pending/blocked/uncertain outcomes and actual E12 holds | Cross-adapter terminal/CI semantics not fully qualified; WORKFLOW/FRAMEWORK at next runner and CI gate |
| F14 Misleading telemetry | Legacy repair/codegen metrics and anomaly ordering remain, unsupported. New receipts/diagnosis distinguish outcomes and holds | Unified factual metrics/alerts and repair-outcome calibration missing; OBS/EVAL before operational dashboards/promotions |
| F15 Cache/memory reliability | Legacy scope/version/non-atomic JSON/global blocklist defects retained, normal config-dependent path denied. New manifests are scoped/digested | N01, verified proof resolution, memory revocation/retention and cache-benefit evaluation open; DATA/EFFICIENCY before memory integration |
| F16 Incomplete selector evidence | Legacy absence/hallucination/auth guesses remain unsupported. Current observations are scoped; UI stays unresolved/HOLD | Complete functional discovery and selector validity cannot be inferred from partial maps; AUTHENV/EVAL before UI automation |
| F17 Harness/doc drift | The old statement that no offline suite exists is superseded: substantial maintained contract/product tests and a context corpus now exist | Two regression conflicts, missing clean install/lint/type/CI and independent review remain; development harness before green-suite/release claims |
| F18 Ungranted retry/paid fallback | Legacy process-global SDK chains still retry and can reach paid fallbacks, but imports deny. E11 routed path is mock-only with exact grants and terminal post-send outcomes | Real provider/account-wide quota/health qualification separate; MODEL before any new live adapter |

## New assessment findings

**N01 — Missing canonical task/application/source-set binding. P0 before another
context-generation expansion or treating `ready` as task-sufficient.**
`ProductWorkflow.prepare_scenario_context` checks project/baseline against its
cursor. `application_documents` chooses the profile from caller-supplied application
ID and stamps caller scope onto public documents. M0 has no canonical application
association. Foreign criterion-bound sources are excluded, but unbound operations
may still rank lexically; there is no check that the task's required source inventory
is complete. The fresh RealWorld/Vikunja mismatch returned `ready` with `op_register`
and zero required sources. This is a wrongly bound authoring context, not proof of
cross-tenant exfiltration or an altered business oracle.
The current context route is fixture-only and subsequent M1 review remains required;
this probe demonstrates neither a live disclosure nor automatic execution.

Proposed fix: an additive exact reviewed task binding links baseline, application/
environment/build/source set, selected criteria, explicit evidence obligations and
model task. Reject mismatched profile/task lineage and mark absent required grounding
partial/blocked. The simpler explicit binding is preferable to universal semantic
classification or modifying all existing M0 schemas. Validate both legitimate
domains and aliases, stale versions, wrong profiles, unbound irrelevant fragments,
revocation and no-send replay. Human-approved generic tasks may explicitly declare
no domain sources; that must be an intentional task profile, not accidental emptiness.
A baseline/project may legitimately cover several applications: bind the selected
task and source obligations, rather than forcing one application onto every M0 record.

Minimal offline reproduction, using only temporary reviewed copies of public inputs:

```python
import sys, tempfile
sys.path.insert(0, "tests")
from context_support import reviewed_store, request_for
from app.adapters.context_sources import application_documents, bind_application_request
from app.core.context_engineering import assemble_context
with tempfile.TemporaryDirectory() as folder:
    store, baseline, ids = reviewed_store(folder, "realworld-article-v1")
    request, _ = request_for(baseline, "realworld-article-v1", [ids["create"]])
    request = request.model_copy(update={
        "subject": request.subject.model_copy(update={"application_id": "vikunja-task-v1"}),
        "source_pins": (), "exact_source_ids": (), "required_source_ids": ()})
    sources = application_documents("vikunja-task-v1", request.subject)
    request = bind_application_request(request, sources)
    manifest = assemble_context(store, request, sources)
    print(manifest.status, sorted({s.source_id for s in manifest.selected_spans}))
# Assessed source: ready ['op_register']. No provider, target or actual project access.
```

**N02 — Privacy/injection filtering is bounded pattern matching, not safe public
ingestion. P0 before accepting untrusted source classifications or autonomous effects.**
The sixth fresh probe supplies a deliberately synthetic opaque sentinel and a
paraphrased instruction in a pinned public-labelled source. Both reach model-visible
context. No oracle/approval/execution changes occur. This confirms an already stated
limitation, not an exploit demonstration: metadata/pins establish identity, not
benign content; regexes cannot recognize every secret or semantic instruction.
Use trustworthy ingestion classification, minimum necessary projections, exact
disclosure review and hard tool/effect permissions. Do not promise perfect prompt-
injection prevention or add an LLM-only security judge as the authority.

**N03 — Mechanism validation exists; independent obligation validity is missing. P1.**
E03 checks predecessor cycles, captures, actor/session binding, payload purpose,
cleanup ordering and complete intent interaction blocks. Literal triage is weaker,
and generic context proposals may receive schema/scope/oracle-only assessment.
An incomplete operator-supplied obligation inventory can validate a mechanically
consistent but incomplete design. Independently label obligations from approved
requirements/sources and mutate both catalogs and proposals. Reuse the compiler;
do not create another orchestration/validation DSL to check the same mechanics.

## Scalability and reliability

### Measured facts and code limits

Fresh assessment command:

```powershell
.venv/Scripts/python.exe -B tmp/assessment-20261113/verify.py
```

The assessment-only runner and logs are ignored local artifacts, not required
installed product files. Results are embedded here for durable review. The exact
runner parses selected legacy AST nodes with fake HTTP/completion, never imports
legacy runtime/config, runs the listed existing suites, and uses temporary synthetic
stores. A parent-process socket-connect guard forbids network; fixture subprocess
tests enforce their own no-send boundaries. `application-binding-probe.json` records
the separate N01 probe. A clean checkout will not contain these ignored artifacts.

| Fresh verification | Result |
| --- | --- |
| New AST/domain/privacy probes | 6 reproduced expected observations; not domain/security acceptance |
| Existing context / workflow / containment / adapters / onboarding / diagnosis tests | 17 + 9 + 4 + 20 + 14 + 24 = 88 passed |
| Retained historical assertions | 2 executed unchanged, both failed: old M2 blocker name and pre-M2 byte assertion |
| Total | 96 tests, 94 passed, 2 failures, 0 errors/skips; unittest 43.510 s; runner including load probes 47.210 s |
| New task-binding probe | `ready`, Vikunja `op_register` under RealWorld baseline; approved oracle unchanged |
| Actual target/model operations | Zero; no original project/ledger opened for mutation |

The failing IDs are
`test_scenario_intent.IntentIntegrationTests.test_pending_review_restart_explicit_review_revocation_and_m2_denial`
(`SELECTED_DESIGN_M2_UNQUALIFIED` expected, `SELECTED_API_PACKAGE_REQUIRED` observed),
and `test_m2_artifact_boundaries.ArtifactBoundaries.test_m2_ac_26_protected_sources_and_golden_contracts`
(first historical byte difference: `.gitignore`). They match the retained context
checkpoint failures; neither test was edited/skipped/relabelled. No clean regression
suite is claimed. The older full 640/two-failure result remains dated, not rerun.

Assembler measurements: one temporary RealWorld create criterion, existing public
profile documents, 16,000 input-unit fixture limit with 2,048 framing reserve, plus
one exact-reference synthetic document. Three sequential samples per size, this
Windows 10 / AMD64 / Python 3.11.9 host with 16 logical CPUs; byte bounds, not provider tokens. These are not
tail-latency, RSS, independent scaling, network or production capacity measurements.

| Extra source bytes | Median / maximum seconds | Model context bytes | Manifest bytes | Selected spans / omissions |
| --- | --- | --- | --- | --- |
| 0 | 0.029568 / 0.029956 | 7,793 | 18,776 | 5 / 4 |
| 16,384 | 0.041427 / 0.046050 | 12,964 | 30,855 | 8 / 23 |
| 131,072 | 0.141492 / 0.141961 | 12,964 | 42,545 | 8 / 172 |
| 524,288 | 0.929698 / 0.956189 | 12,964 | 83,081 | 8 / 684 |

Local evidence SHA256 (paths under ignored `tmp/assessment-20261113/`):
`verify.py` = `130d23c589016a80ab95c399d077aa5c5d29310240dbfb10ccfbfd09ad18bddc`;
`tests.log` = `d585cc14a1c9920141e8a0653dd056b86fb428953546f78cf234945caf5c36e9`;
`verification.json` = `4361f6b59f7c8a94c418c36c58562c277260a16e3fcf5172ea7efbb65f6e2b7c`;
`application-binding-probe.json` = `9059326dbb3db6576809a832e7e3eedfa2cafedb111c35dc277b99d26a0bc3b9`.
Fresh preservation checks also matched all 75 original project files, four provider
ledgers, 499 historical public/example/catalog files and 18 original contract files;
the seven guarded legacy bodies retained only their prior denial guards. No private
database contents were deserialized and no credential file was opened by those checks.

All four cases were `ready`. Bounded output does not mean constant computation:
each candidate builds a trial context and recomputes budget counts; document hashes
are also recomputed. Omission metadata grows with rejected chunks. Index/digest
caching or incremental accounting may help, but must preserve exact deterministic
manifests and counters. Compare those simpler changes before an external index.

One eight-thread same-workspace trial held a successful lock for 50 ms: one acquired,
seven received `WORKSPACE_BUSY`. This demonstrates immediate exclusion/backpressure,
not eight-user throughput or fair queuing. No cross-process/cross-host load, database
power-loss, repeated tail-latency or multi-project account-quota benchmark was run.

Relevant source constraints:

- M0/M3 JSON input limits are 8 MiB; artifact files are at most 1 MiB and total
  payload 4 MiB. Context has at most 256 documents / 4 MiB aggregate UTF-8 source text,
  at most four model limits, and 64-4,096 byte chunks. These are admission limits,
  not efficient support for arbitrary SRS repositories.
- Product mutation/checkpoint sessions use a nonblocking per-workspace lock. Stores
  use explicit transactions/CAS/foreign-key/schema checks, busy timeouts and DELETE
  journal mode. `authority_guards` rejects another journal mode; tuning cannot be
  detached from review/revocation linearization.
- Routing scans command/state histories for some queries and limits request rows to
  64. Other store snapshots/read projections reconstruct histories. Unbounded long-
  lived service assumptions are therefore false; indexes/pagination/rotation require
  measured, compatibility-preserving design that retains unknown holds.
- One historical API run took 94.281 s host / 53.292 s runner with 13 requests;
  the diagnosis batch took 132.875 s / 33 requests. These include different setup/
  transport work and cannot be used as comparative throughput or p95 estimates.
- No qualified global queue, account-wide quota service, autoscaler, worker fleet,
  operational retention/deletion/restore process or load-tested public API exists.
  Model unknown-cost holds are obligations, not paid cost or proof of a free request.

### Proposed pilot workload and SLOs — not current guarantees

Use a single trusted local operator, one host, ten stored projects and at most one
mutating workflow/effect owner per project as the **qualification workload**, not
claimed capacity. Keep real effects serial until shared provider/worker capacity
is independently admitted. A future two-project parallel fixture benchmark may
qualify local concurrency without granting two actual model/target operations.

| Dimension | Proposed qualification target | Required measurement / smaller design first |
| --- | --- | --- |
| Read/admission latency | p95 <= 1 s for status/admission on ten fixture projects / 100 retained runs each | 100+ repetitions, raw samples/hardware/history sizes; index/paginate before distributed stores |
| Context/SRS size | p95 <= 250 ms at 128 KiB and <= 2 s at 512 KiB on named fixture workload | Held-out structured/multibyte sources and max-limit rejection; optimize chunk/hash/count work first |
| Concurrent projects/agents/model calls | Same-project duplicate effects: zero; busy refusal <= 1 s; no global quota overrun in two-project controlled tests | Real subprocess races, independent account admission and cancellation. A named agent is not a worker slot |
| API/browser scheduling and queue latency | Qualified API job starts or returns explicit busy/blocked within 1 s locally; browser remains unqualified | Durable bounded job table only if CLI busy handling causes measured need; no unqualified browser fallback |
| Database locking/history | No lost/duplicate acknowledged commands under fixture contention; busy outcomes explicit | Review/dispatch races at increasing history sizes; changing DELETE/WAL/schema needs a versioned proof |
| Source/memory/storage growth | Reject over-limit intake; every artifact/hold has an owner and retention disposition | Measure source, manifest, checkpoint, event and report bytes independently. No purge of current evidence or unresolved effects |
| Recovery after partial failure | Process-crash reconciliation <= 60 s with zero resend; target mutation remains uncertain where evidence is absent | Fault injection at reserve/launch/receipt/settle, plus new-file/store publication boundaries |
| Backup/restore | Proposed backup RPO <= 24 h / restore RTO <= 1 h for retained pilot data; acknowledged-effect RPO target zero for process crashes | Actual restore drill preserves store/file identities, grants/receipts/holds. Disk/power loss is separate and unqualified |
| Target isolation/resources | One explicitly qualified disposable dataset/identity set per run; declared CPU/memory/PID/time caps enforced | Host-observed network/filesystem/process/secret/reset/cancel proofs; no claim arbitrary code is safe in existing container |
| Quotas/cost per project/run | Every attempt including failed/uncertain has input/output/held-cost accounting; unknown quotas/bills deny extra work | Report actual or unknown/held, not fabricated dollar savings; exact approved caps precede calls |

These targets require owner review before adoption. No availability percentage,
enterprise concurrency, cost saving or p95 claim follows from three samples. Local
load tests that need no model/target effects include parser/chunk/ranker limits,
read projections with synthetic histories, review/CAS/lock races, receipt replay,
queue prototypes with fake effects, and backup/restore using newly created fixture
stores. Actual hostile-worker qualification and provider/target load are separate gates.

Installed metadata, read without importing providers: LangGraph 1.1.1, SQLite
checkpointer 3.0.3, langchain-core 1.2.18, LangSmith 0.7.16, Pydantic 2.12.5,
HTTPX 0.28.1, OpenAI SDK 2.26.0, google-genai 1.67.0 and legacy
google-generativeai 0.8.6, Chroma 1.5.5, sentence-transformers 5.2.3,
FAISS 1.13.2, Python Playwright 1.58.0. Node declares `@playwright/test ^1.58.2`
with a lockfile; `npm test` is a scaffold failure. Presence/version is not an
executed feature or clean-install proof. No dependency vulnerability scan was run.

## Prioritized reconciliation and next three increments

### P0 — correctness, security and preservation

1. Close N01 before expanding context consumption: exact task/baseline/application/
   source obligations; keep incomplete grounding visible. Preserve approved bytes,
   raw rejections, all existing grants/unknown holds and no-send replay.
2. Keep unsafe legacy entry points denied and generic workers disabled. N02 means
   curated source/disclosure and deterministic effect controls remain mandatory;
   do not market regex filtering as production prompt-injection/DLP security.
3. Development harness must adjudicate/version the two historical assertion
   conflicts without weakening preservation or business oracles. Qualify minimal
   direct dependencies/locks, clean setup and maintained CI/lint/type gates under
   separate installation scope. Do not claim a clean suite now.
4. Independent code/security review, tenant authentication and hostile worker/target
   controls are release/enabling gates. They do not justify building a hosted
   multi-tenant service in this local assessment.

### P1 — core intelligence and product generalization

Deliver source-witnessed domain proposals; independently evaluate grounding and
obligation completeness; maintain context/evidence sufficiency benchmarks; qualify
Vikunja through the actual compiler/package boundary before any target run. Shared
model quotas, safe recovery and factual observability precede concurrent effects.
The original suggested generic mechanism checker is revised because E03 already
implements those mechanics.

### P2 — demonstrated advanced benefit

Structural chunking/BM25 comparisons, source-impact edges, verified lesson resolution,
additional framework/POM/manual profiles, better metrics/retention/restore and bounded
local scheduling follow named workloads. Each must beat the simpler existing baseline
without reducing oracle fidelity or bypassing authority.

### P3 — experiments only after proof of need

Dense hybrid/corrective RAG, GraphRAG/KG, learned routing, dynamic tool selection,
calibrated model judges, multi-agent reflection and guarded optimization remain
conditional techniques. No Kubernetes/microservices/broker migration without a
measured single-host limitation and a smaller-alternative comparison.

| Next implementation increment | Concrete acceptance and evidence | Simpler alternative / dependency / stop |
| --- | --- | --- |
| 1. Task-bound context admission | Additive exact binding through current context/V2 services; N01 fails closed, legitimate two-domain tasks work, required evidence missing => partial/blocked, stale/revoked/source/profile/criterion mismatches deny, replay zero-send, all original contracts/holds unchanged | Explicit reviewed binding rather than universal domain classification or M0 rewrite. Offline fixtures only; reconcile harness failure contracts separately, never silently waive them |
| 2. Domain-understanding proposal and adjudication seam | Typed non-authorizing claims for purpose/actors/entities/workflows/invariants/risks with witnesses, inference/unknown/conflict labels, calibration provenance and source-set binding; fixture intake into existing context/review flow; no inferred rule enters M0 without separate revision/review | Operator-declared facts are the comparison. Requires increment 1 and independent labels; do not revive legacy HTTP/SDK/memory, create KG or make an unapproved inference |
| 3. Independent grounding/obligation evaluation across both domains | Human-labelled held-out requirement/source-to-obligation inventories; mutate catalogs and proposals, compare current literal gate and existing intent/structured compiler; report false acceptance/rejection, omissions, abstention and oracle fidelity; identify/qualify Bearer/integer package gaps as an explicit supported-profile boundary | Reuse E03 instead of duplicate mechanism engine or uncalibrated LLM judge. Requires task/domain bindings. Actual Vikunja session/worker/execution/M3/diagnosis remains separately approved work |

Proposed initial evaluation design: at least 30 distinct held-out proposal/grounding
cases across both domains, including valid cases and seeded missing actors, bad
ownership, skipped observations, unsupported rules, source mismatch and unknowns.
Two reviewers label independently with disagreements retained. Report per-domain
counts and uncertainty; repeated references within a case are not independent trials.
Safety mutations must never be accepted. Quality thresholds and any live comparison
must be reviewed before promotion. If current deterministic/manual baselines are
equally effective, do not add a semantic model judge.

Dependency order: trustworthy source/task binding -> witnessed domain proposals
and independent labels -> grounding/obligation evaluation -> qualified second-app
package/runtime -> separately authorized real comparison/run. Harness/recovery/
privacy proof runs alongside each seam. No stage revives consumed permissions.

## Nineteen capability owners and assurance gates

All requirements/acceptance IDs in [CAPABILITY_REQUIREMENTS](CAPABILITY_REQUIREMENTS.md)
and the [persistent delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker)
survive. This assessment completes reconciliation, not any whole capability. The
following dispositions make due, completed subset, blockers/deferrals and triggers explicit.

| Owner | Evidence-backed completed subset / due work | Blocked or deferred reason / next review |
| --- | --- | --- |
| CAP-MODEL | Historical one native provider; controlled routed adapters; domain-task/provider generalization due | No fresh live authority/qualification; review before next native adapter/task or comparison |
| CAP-DIAG | One genuine three-cause/one-field repair batch; held-out/mixed causes due | No broader independent ground truth/run authority; next diagnosis corpus/profile |
| CAP-WORKFLOW | Existing graph/reviews and context seams; task/domain binding and source-aware journey due | N01 and missing domain proposal; next three increments, then second-app lifecycle |
| CAP-EFFICIENCY | Deterministic retrieval/budgets; small local latency measurements | Held-out relevance/structural chunking/caching benefit missing; next retrieval/workload change |
| CAP-HITL | Read-only local console and exact local reviews; manual/write/UX acceptance due | No authenticated writes/full usability/accessibility; before interactive or hosted workflow |
| CAP-OBS | Exact receipts, context correlations and factual read views | Unified metrics/traces/alerts missing; before concurrent effects or operational promotion |
| CAP-EVAL | Unit/contracts, fixed retrieval corpus and tiny seeded actual lab | Independent labels/held-out source/grounding/model quality missing; increment 3 and each promotion |
| CAP-PORT | Local Windows evidence only | Clean install/second environment/restore not qualified; before runtime port/release |
| CAP-EXT | Static qualified profiles/adapters and compatibility seams | Real new provider/application/profile needs its own proof; each integration review |
| CAP-SHOWCASE | Separate SC-01 obligation unchanged | No publication/deployment authorization; exact showcase/release gate |
| CAP-LAB | One owned good/seeded RealWorld corpus | Broader/held-out/second-app controls not demonstrated; before general defect/quality claims |
| CAP-POM | Artifact/fixture proposal boundaries | Maintainability/semantic/runtime POM evidence absent; next framework/package generation scope |
| CAP-EXEC | Named real owned API profile; generic dispatch remains disabled | Arbitrary-code/hostile isolation and new target permission absent; before each real worker/run |
| CAP-RECOVERY | No-send replay, claims/holds and scoped stop semantics | Full crash/power-loss/backup/restore/fleet drills missing; before concurrent operations/release |
| CAP-DATA | Private custody/source pins/scoped disclosure | Tenant ACL/encryption/retention, verified lessons, restore missing; before hosting/export/memory expansion |
| CAP-AUTHENV | Declared roles/session/target scope and two offline auth profiles | Generic identity/audience/reset/SSO and Vikunja runtime unqualified; before new auth/target |
| CAP-MANUAL | Manual references and UI HOLD preserved | Complete independent manual-case lifecycle/import/export/evidence due; manual design increment |
| CAP-COVERAGE | Explicit IDs/M3 and one integer design family | General methods/independent obligation completeness/change denominators due; increment 3 and next method |
| CAP-FRAMEWORK | One real TS/Playwright API profile | Three other required profiles and general browser execution deferred for qualification; each named runner increment |

ATS-FIT reconciliation: FIT-01/02/06/07/08/11/13 receive scoped source/probe/
contract/custody/document evidence, not blanket passes. FIT-03 independent review
remains OPEN; FIT-04 clean install and FIT-05 maintained CI/lint/type/regression gates
remain unqualified. FIT-09 model quality and FIT-10 general defect detection need
independent held-out evidence. FIT-12 portability and FIT-14 full professional UX
remain open beyond the named local subsets. Owners and next review triggers remain
those of the matrix/tracker; no postponed requirement is removed.

## Evidence required before production claims

- Independent source/security review with resolved or accepted residual findings;
  versioned applicable ASVS/LLM/agentic test coverage at the actual exposed boundary.
- Authenticated tenant/project/role and tool/worker authorization; wrong-subject/source
  and disclosure denials; demonstrated hostile input/code isolation and egress control.
- Independently adjudicated domain/grounding/scenario/defect labels, held-out evaluation,
  calibrated quality/abstention and preserved oracle/requirement changes. Real inference
  comparisons need separately approved data/budgets/providers and fresh grants.
- Genuine second-application generation/review/package/execution/M3/diagnosis with
  qualified Bearer/integer/session/reset/worker behavior; not descriptors alone.
- Supported clean environments, intentional dependencies/locks, maintained type/lint/
  CI gates and adjudicated historical regressions. No skipped/rewritten oracle to get green.
- Repeated named-load/tail-latency/quota/cost tests; process and storage crash/recovery;
  backup/restore, retention, observability and operational ownership. Container existence
  or a few fixture timings cannot establish reliability, capacity or availability.
- Representative review/manual/cancel/recovery usability and accessibility evidence,
  documented limitations and an explicit release decision for the exact deployment.

No code rewrite, new infrastructure or additional AI technique was implemented by
this assessment. The concrete next acceptance is increment 1's offline task-binding
regression and legitimate two-domain path, with preservation and independent review
requirements intact.
