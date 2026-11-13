# Context engineering V1

2026-11-13. Implementation and offline evaluation only. No model/target execution,
credential lookup, install, Docker mutation, paid service, UI change or publication.
[CURRENT_STATE](CURRENT_STATE.md) owns the handoff.

## Contract and operating boundary

[ContextRequestV1 / ContextManifestV1](../app/context_contracts.py) add a standalone
evidence contract. Existing M0-M5, cursor, V2 request/grant/state schemas and the
LangGraph are unchanged. Context cannot approve a plan, issue a grant or change an
oracle. Only an effective approved snapshot read from the existing M0 store supplies
business authority; imported approval flags are not accepted.

[assemble_context](../app/core/context_engineering.py) accepts the store, task/
project/application/environment/tenant/actor/resource scope, selected criterion IDs,
exact source pins/versions, disclosure classes, declared freshness clock and model
budgets. It returns full unchanged selected oracles, requirement dependencies,
selected spans, hashes/provenance/trust, ordering/budget decisions, omissions and
unresolved references. A missing dependency produces partial context; an impossible
mandatory budget emits no model context. Neither can enter the context-bound route.

Source access is explicit data-use scope, never permission to crawl a directory,
fetch a URL or operate a target. [Registered application projections](../app/adapters/context_sources.py)
read only pinned public profile/source artifacts. Source text, observations, model
claims and curated lessons are separate from approved M0 business rules. Model
output is excluded; lessons need a curated verification reference and still cannot
become oracles. Autonomous learning, prompt rewriting and a trusted memory authority
are not implemented.

## Retrieval, privacy and budgets

Retrieval uses exact references and explicit dependency closure, then lexical
ranking on requirement/criterion content. It covers each required source before
adding extra chunks, excludes explicitly unrelated criterion bindings and preserves
negation/actor/oracle identities. Chunk offsets/digests refer to the declared
adapter projection or source text, not falsely to raw upstream bytes.
`projection_inputs` binds every local profile/extraction/format input to its exact
file digest; `reference` can separately identify the pinned upstream source. The
primary `source_digest` hashes the local profile or extraction, not fetched upstream
bytes. The Vikunja format evidence separately records the verified raw Swagger hash.
Local input inventories stay in manifest custody; they are not repeated in each
model-visible chunk. Source/document/span references and trust labels remain visible.

Project/environment/tenant equality and actor/resource subsets are checked before
ranking, including exact-reference requests. Pins, versions and age at the declared
`as_of` reject stale/future/superseded material. There is no upstream polling.
Sensitive/runtime classifications, recognized secrets/private references and known
instruction-injection patterns are denied; unsafe source IDs are withheld. Model
messages keep retrieved text in quoted data and fixed system roles. These checks
are not complete DLP or a proof against every semantic injection. Curated input
classification/pins and exact disclosure review remain necessary.

The default counter is a conservative **UTF-8 byte upper bound**, not an actual
provider tokenizer count. Model/deployment-specific input/output/context caps and
framing reserves are explicit. A trusted supplied counter can report its own
measurement provenance/digest; a fixture word counter is not provider qualification.
Controlled routing independently counts complete serialized wires. At most four
local packing passes can increase framing reserves, without raising input caps,
changing oracles or making any model call. Missing evidence is never filled to fit.

## Two-domain integration

RealWorld retains Token headers, nested request envelopes, returned string slugs
and ownership expectations. Vikunja retains Bearer headers, flat project/task
bodies, integer resource IDs, project write rights and its handler-specific 403.
The saved pinned Swagger source was checked against its recorded digest:
**Swagger 2.0, `/api/v1`, `paths`/`definitions`/`securityDefinitions`**. The extracted
[format evidence](../examples/applications/vikunja/context-api-format.json) does not
translate it to OpenAPI 3 or assume a numeric error code for the denied update.

[Context route preparation](../app/core/model_routing.py) freezes a manifest bundle
as content-addressed custody and binds its digest through the existing route,
per-attempt wire/disclosure/grant, accounting and original-response receipts.
Sealed context and current M0 authority are rechecked before dispatch. Existing
controlled chat/messages protocols, finite fallback policy and no-send replay remain.
No live transport or key resolver is added.

The current product CLI/LangGraph handles assembly, preparation, controlled response
intake and pending M1 review. An optional reviewed intent catalog uses the existing
intent compiler; independent existing literal scenario triage stays separately
recorded. Raw response bytes and raw intent are retained. A failed oracle/scope or
compiler assessment is recorded and terminal, never repaired/retried automatically.
Evaluation labels are not included in model-visible messages. Generic scenario
admission without behavioral rules is explicitly only schema/scope/oracle accounting.

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> assemble-scenario-context --request <request.json> --output <manifest.json>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> prepare-context-scenario-route --request <request.json> --policy <routing-policy.json> --route-id <UUID>
.venv/Scripts/python.exe -B scripts/qualify_context_engineering.py --output tmp/context-qualification/new-run
```

Initialization, exact route authority, per-attempt grants and explicit simulation
remain separate existing commands. A manifest grants none of them. Tests use
temporary reviewed copies; the real Vikunja baseline remains pending.

## Independent evaluation and acceptance

The [12-case corpus](../tests/fixtures/context/benchmark.json) was frozen before
retrieval implementation/tuning at SHA256
`4d9420d9bd2c70c1941d89030644fcd450971af1d57c940f4d4b3da09563155b`.
[The evaluator](../app/core/context_evaluation.py) does not import the retriever.
It checks fixed required references, deliberate irrelevant/foreign/stale/private/
injected/model-output distractors, exact source spans/criterion binding, oracle text,
context units and determinism. Its mutation tests detect forged oracles and spans.
This is same-author frozen labeling and separate code, not independent human review.
Retrieval was tuned on these cases; this is not held-out generalization evidence.

The comparison baseline is the existing routed adapter's whole-M0-baseline/no-
retrieval information strategy, without inventing a truncation algorithm. Reference
recall measures provenance-bearing source references; old M0 excerpts may contain
overlapping facts. It is not semantic fact recall or LLM scenario-quality accuracy.
Byte counts omit no failures: blocked/partial cases retain missing-evidence penalties.
[Actual results and example provenance](checkpoints/context-engineering-20261113.json)
record the final measured values, source fingerprints and command limitations.

| Measured reference retrieval | Whole-baseline comparison | Context V1 |
| --- | --- | --- |
| All 12 cases, required references | 0/49 | 40/49 (macro recall 0.75) |
| Eight complete-input cases | 0/37 | 37/37 |
| Deliberate distractor inclusions / invalid bindings | 0 / 0 | 0 / 0 |
| Complete-input selected oracles preserved | 9/9 | 9/9 |
| Mean complete-input context bytes | 9,377 | 9,664.875 |

All 12 manifests were deterministic under source reversal. Two tiny-budget cases
emit no context; two missing-dependency cases are partial. All-case oracle presence
is 11/13 because of the empty contexts; no emitted oracle was altered. The overall
mean of 7,472.583 bytes includes empty/partial cases and is not a context-saving claim.
Benchmark runtime was 1.369 seconds. No actual model tokens or scenario quality were measured.

Focused compatibility: 94 tests in 124.970 seconds, 92 passed, two retained failures,
zero errors/skips. After the provenance refinement, all 27 affected context/workflow/
documentation checks passed in 31.662 seconds, zero failures/errors/skips, with
source fingerprints unchanged during the run. The two compatibility failures are
described below; no complete regression-suite claim follows.

| Acceptance | Evidence |
| --- | --- |
| CTX-01 versioned usable manifest/API | Strict contracts, assembler and CLI export test |
| CTX-02 source-backed two-domain retrieval | Registered adapters, fixed corpus and exact format evidence |
| CTX-03 authority/freshness/privacy | M0 revocation, sealed-cache corruption, scope/pin/secret/injection denials |
| CTX-04 independent benchmark | Frozen labels, separate evaluator and oracle/span mutation checks |
| CTX-05 measured retrieval/budgets | Before/after reference coverage, byte bounds and explicit overbudget cases |
| CTX-06 determinism/replay | Reordered inputs and fresh-process graph/route replay with zero sends |
| CTX-07 supported harness | Existing V2 grants/receipts, both controlled protocols, existing compiler/evaluator/M1 review |
| CTX-08 limitations | No real model comparison, provider tokenizer/native deadline or generalization claim |

## Capability and assurance reconciliation

All 19 owners/acceptance obligations remain in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).
These are scoped dispositions, not completion of entire capabilities.

| Owners | Due / completed in this increment | Blocked or deferred work / reason / next review trigger |
| --- | --- | --- |
| MODEL/EVAL/EFFICIENCY/OBS/EXT/WORKFLOW | Context contracts, source retrieval, frozen comparison, budget/trace and existing V2/graph integration completed offline | Held-out generalization/scenario mechanisms due at next MODEL/EVAL increment; real model comparison blocked by tokenizer/privacy/account qualification and fresh permission |
| DATA/AUTHENV/EXEC/RECOVERY | Scoped disclosure/identity, sealed custody, revocation and no-send replay denials completed | Production trust, actual session/target isolation and recovery remain blocked by qualification/authorization; review before any new effect or release |
| DIAG/COVERAGE | Original oracles/observations and complete criterion identities preserved | New causal/defect-detection or broad coverage evidence deferred because no target execution; review next diagnosis/coverage corpus increment |
| POM/FRAMEWORK | Existing contracts retained, no new execution claim | Bearer/integer runtime/package qualification deferred to second-app package scope; review before actual Vikunja generation/execution |
| MANUAL/HITL | Existing manual/HOLD and human review boundaries preserved | Manual-case acceptance, operator writes/usability/accessibility deferred because no UI/workflow redesign; review at respective product increment and release |
| PORT/LAB/SHOWCASE | No portability/lab/hosting status promoted | Clean install/multiple environments, broader owned ground truth and deployment deferred outside offline scope; review at runtime/release and exact SC-01 approval gates |

FIT-01/02/06/07/08/11/13 receive scoped evidence. FIT-03 remains open; so do clean
install/CI, real tokenizer/model quality, production trust and portability. The
historical pre-M2 source-byte assertion is executed unchanged and remains a tracked
policy conflict; no clean regression-suite claim is made. Its owner/review trigger
remain the development harness before CI/green-suite claims.
The focused run also reproduces a pre-existing intent integration assertion that
expects `SELECTED_DESIGN_M2_UNQUALIFIED` while status reports `SELECTED_API_PACKAGE_REQUIRED`.
The identical failure occurs on an isolated starting-commit snapshot. Neither this
assertion nor product eligibility was changed; the selected-package workflow owner
must reconcile the historical status expectation at its next compatibility review.

Next single harness enhancement: a held-out scenario-mechanism evaluator checking
actor/resource dependencies and required observations beyond literal wording, using
the same retained V2 outputs. Compare against the simple current gate before any
separately authorized model trial. Retrieval/RAG, memory, specialized reasoning,
tool orchestration, drift and controlled improvement remain required workstreams;
knowledge graphs/GraphRAG remain conditional on a measured retrieval need. Context
engineering alone does not establish their completion or authorize oracle evolution.
