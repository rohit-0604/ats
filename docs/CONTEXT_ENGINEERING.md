# Context engineering and reviewed task binding

2026-11-13. Implementation and offline evaluation only. No model/target execution,
credential lookup, install, Docker mutation, paid service, UI change or publication.
[CURRENT_STATE](CURRENT_STATE.md) owns the handoff.

## Contract and operating boundary

[TaskContextBindingV1, ContextRequestV2 and ContextManifestV2](../app/task_context_contracts.py)
are the additive task-admission contract. Every supported context assembly and
context-bound V2 route now requires an exact, finite local review. The older
contracts below remain readable; an unbound V1 request cannot admit or seal a new
task. Completed historical routes still replay their recorded result with no send.
Unfinished V1 context routes fail closed; continued work needs a newly reviewed
task, route and separate grants. Existing holds are never released by that denial.

[ContextRequestV1 / ContextManifestV1](../app/context_contracts.py) add a standalone
evidence contract. Existing M0-M5, cursor, V2 request/grant/state schemas and the
LangGraph are unchanged. Context cannot approve a plan, issue a grant or change an
oracle. Only an effective approved snapshot read from the existing M0 store supplies
business authority; imported approval flags are not accepted.

[assemble_context](../app/core/context_engineering.py) accepts the workspace and store, task/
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

## Exact task admission: N01 correction

The fresh pre-change reproduction at starting HEAD
`7123ea8bb7c93eaea6fc24326b6af4870203e40f` used a temporary approved RealWorld create
criterion with the Vikunja projection and no mandatory inventory. It returned
`ready`, selected only `op_register`, and preserved the RealWorld oracle. The
[retained before fixture](../tests/fixtures/context/n01-before.json) records that
observed error and assembler fingerprint. No actual project or target was used.

The same unreviewed input now fails `CONTEXT_TASK_BINDING_REQUIRED`; attempting to
prepare that exact cross-application binding fails `TASK_CRITERION_PROFILE_MISMATCH`.
A reviewed RealWorld task cannot switch its application, source set or scope.
Missing mandatory documents produce `partial` context; a partial manifest cannot
prepare a model route. Empty required-source metadata cannot be admitted as ready.

[TaskContextService](../app/core/task_context.py) is the common validator used by
the public assembler, product workflow and context route. Its binding freezes:

- Project/task, approved baseline digest and selected criteria; exact unchanged
  criterion semantics and their approved baseline source witnesses.
- One or more registered profile revisions/digests, explicit criterion-to-profile
  mapping, dependency-closed eligible sources, document pins and source-set digest.
- Environment, optional build digest, tenant/actor/resource aliases, intended task,
  disclosure classes, source clock/age and model budgets from the full request.
- Review identity/digest, workspace/store identity, current M0 decision/project
  sequences, local reviewer and actual review/expiry timestamps (maximum 24 hours).

The implementation follows the existing immutable local fixture-review pattern:
content-addressed binding/review bytes and a fixed per-task review record in the
existing workspace, plus a terminal revocation marker. M0 and M2-R cannot represent
this subject without changing their historical schemas. Reusing their approval
rows would misstate authority; a new database/review framework would add migration
and operational costs. Neither is introduced. Context review grants only evidence
use; M0 business approval, M1 review and V2 effect grants remain separate.

Preparation produces reviewable data and never issues approval. Review requires
the exact binding digest, expected current M0 sequence and existing trusted local
operator context. A task ID has one finite review; revoke or expire it and prepare
a new task ID rather than resurrecting authority. Admission reconstructs current
profile/source/grounding/disclosure data and compares full document digests. It
rechecks after retrieval before sealing and before route authorization, reservation,
launch and result intake. Existing supported workflow locking is retained. This is
local operator custody, not authenticated tenancy or hostile same-user isolation;
revocation cannot recall a request already in flight. Existing billing holds and
raw receipts survive task revocation, and completed route replay returns the stored
result without consulting a key or transport.

Multi-application tasks explicitly partition the selected criteria among profiles;
sources/dependencies are namespaced by profile. There is no one-app-per-baseline
rule. Current adapters support the exact public RealWorld/Vikunja criterion IDs,
semantics and source witnesses, actor aliases `a`/`b` and resource alias
`owned-resource`. Different aliases, renamed criteria or changed semantics need
explicit adapter qualification. These aliases are authoring scope, not proof of
runtime identity/permissions. Generic core contains no application conditional.

A legitimate source-free task instead supplies `SourceFreeEvidenceV1`: an explicit
reason and approved baseline evidence IDs witnessing every selected criterion.
The operator reviews that exception with the complete binding; it has no profile,
domain sources or grounding rows. The test uses an independent synthetic manual
note policy, not a mislabeled application operation. An accidentally empty source
list is never that exception.

N02 remains open: exact reviewed pins/classes and recognized-content denials are
rechecked, but opaque secrets, semantic injection and poisoned curated content are
not solved by regex filters. No retrieved text can issue model/tool/run authority.
N03 independent obligation validity, general AI quality and production trust are
also unqualified.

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
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> prepare-context-task --request <v1-template.json> --applications <profile-to-criteria.json> --output <binding.json>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> review-context-task --binding <binding.json> --expected-digest <binding-digest> --expected-m0-sequence <sequence> --review-id <UUID> --expires-at <UTC-timestamp> --reason <review-reason> --output <bound-v2-request.json>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> assemble-scenario-context --request <request.json> --output <manifest.json>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> prepare-context-scenario-route --request <request.json> --policy <routing-policy.json> --route-id <UUID>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <fixture-project> revoke-context-task --request <bound-v2-request.json> --reason <revocation-reason>
.venv/Scripts/python.exe -B scripts/qualify_context_engineering.py --output tmp/context-qualification/new-run
```

Use the bound V2 request for both assembly and routing. Omit `--applications` only
for a single registered profile matching the subject; use `--source-free-evidence`
instead for the explicitly reviewed exception. `--build-digest` is optional during
preparation. Review/output files use existing bounded reads and no-overwrite exports.

Initialization, exact route authority, per-attempt grants and explicit simulation
remain separate existing commands. A manifest grants none of them. Tests use
temporary reviewed copies; the real Vikunja baseline remains pending.

## Independent evaluation and acceptance

The following recorded retrieval numbers are historical algorithm evidence.
The frozen evaluator and its original assertions now explicitly call the private
V1 retrieval kernel; its `ready` denotes retrieval completeness only and cannot
authorize/seal a supported task. Their labels and historical checkpoint remain
unchanged. Reviewed V2 admission is exercised separately by the task and product
workflow tests; the old benchmark is not N01 security qualification.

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

## Task binding verification

[Independent task fixtures](../tests/test_task_context_binding.py) exercise the
retained N01 before record and corrected denials, both valid applications, a mixed
task through pending M1, explicit source-free evidence, absent mandatory sources,
profile/revision/source/classification/criterion/actor/resource/build changes,
exact-review integrity and freshness, M0 revocation, expiry during wire packing,
revocation at sealing, fresh-process CLI/replay and witnessed-reference integrity.
All new fixture reviews are temporary local approvals, never approval of the real
Vikunja project. Controlled callback counts are test sends, not provider calls.

| Scoped acceptance | Contract / behavioral evidence |
| --- | --- |
| TB-01 reproduce and reject N01 | Before fixture fingerprint; unbound assembly and wrong-profile preparation denial |
| TB-02 legitimate task binding | Both pinned domains retain exact original oracles; explicit mixed task reaches pending M1 |
| TB-03 evidence sufficiency | Missing inventory denied; absent mandatory document remains partial and cannot route; source-free exception explicitly reviewed |
| TB-04 exact identity/source/disclosure | Negative task/build/environment/tenant/actor/resource/criterion, source bytes/revision/set/class and profile fixtures |
| TB-05 effective authority | Exact local digest/sequence/identity review; expiry, terminal task revocation and unchanged M0 revocation rules |
| TB-06 seal/dispatch revalidation | Revocation during retrieval, expiry during wire packing, tampered review/bundle and changed current profile deny |
| TB-07 restart/replay/accounting | Fresh-process CLI/graph replay; no new sends after terminal replay/revocation; raw response and unknown-cost hold retained |
| TB-08 compatibility/next seam | Existing product/M0/M1/V2 checks, original artifacts/contracts unchanged; exact witness resolution, no automatic M0 promotion |

The focused runner includes unchanged M0/M1 product tests, context/workflow, native
V2 and routing, intent/grounding, secure-foundation and M5 handoff checks. It retains
both historical failure assertions and records source fingerprints before/after;
no multi-hour/full-suite qualification is claimed.

Final command, 2026-11-13:

```powershell
.venv/Scripts/python.exe -B scripts/qualify_context_engineering.py --output tmp/task-binding-20261113/final-qualification-v2
```

**146 tests, 144 passed, two retained failures, zero errors/skips, 953.295 seconds.**
Exit 1 is expected from those actual failures, not relabeled success. Source
fingerprints were unchanged throughout and still match the reviewed implementation.

| Focused group | Actual result |
| --- | --- |
| V1 retrieval kernel / supported context workflow / new task binding | 17 / 9 / 21 passed |
| Existing M0/M1 product / model routing / native V2 | 31 / 27 / 10 passed |
| Existing intent / grounding / secure foundation / M5 handoff | 20 passed + 1 known failure / 4 / 4 / 1 passed |
| Historical pre-M2 source-byte assertion | 1 known failure, first difference `.gitignore` |

The intent failure remains exactly `SELECTED_DESIGN_M2_UNQUALIFIED` expected versus
`SELECTED_API_PACKAGE_REQUIRED` observed. The source-byte assertion conflicts with
authorized later source changes. Both original assertions remain intact and their
prior evidence is preserved. This is a focused compatibility result, not a green
full suite. No provider/target calls, credential access or Docker mutations occurred.

The ignored local `result.json` and `tests.log` under that output directory have
SHA256 `0e46d286bc0217d976d76f98709ff77c61e7d64fe5d46b092f099ca249e6f9eb`
and `0cf368cc35ba205b27ebc1cb9f7104ff63c88e2d81bd94ff277917a334359873`.
They retain test identities and source fingerprints locally; clean checkouts can
rerun the tracked qualifier with a new output path. The frozen 12-case kernel
comparison reran in 5.983 seconds with the historical metrics unchanged and all
manifests deterministic. This is algorithm evidence, not task-admission or AI-quality
evidence. No old checkpoint or label was rewritten.

Development runs exposed tuple serialization and inherited V1 version/projection
errors; typed comparisons and explicit V2 boundary/conversion fixed them. The first
complete binding run had 19 passes and one fixture error in 227.652 seconds: the
fixture attempted to reapprove a revoked M0 revision, which existing M0 forbids.
It now checks that exact `INVALID_TRANSITION` and continued context denial; M0
behavior was not changed. A preliminary focused run was interrupted to add the
wire-packing expiry/publication check, and is not qualification evidence. Historical
regression assertions and their expected business behavior remain unchanged.

Local preservation commands `tmp/verify-foundation-preservation.py` and
`tmp/verify-guard-deltas.py` confirmed 75 original project files, four provider
ledgers/holds, 499 historical public artifacts and 18 existing M0-M5 contracts
unchanged. All seven quarantined legacy bodies still differ only by their denial
guards. These pre-existing local audit helpers and private originals are ignored,
not supplied as clean-checkout fixtures. The context V1 contract and frozen label
file are unchanged. Touched-document validation checked 483 local links/anchors
in nine active documents, preserving their tracked newline styles.

## Capability and assurance reconciliation

All 19 owners/acceptance obligations remain in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).
These are scoped dispositions, not completion of entire capabilities.

N01 increment: due MODEL/EVAL/EFFICIENCY/WORKFLOW/EXT/DATA/AUTHENV/RECOVERY/OBS
task-binding, evidence sufficiency, revocation/custody and no-send replay obligations
receive focused offline evidence. The table below retains all 19 owner dispositions
and triggers. This does not complete their broader acceptance. FIT-01/02/06/07/08/11/13
receive scoped contract/identity/privacy/budget/replay evidence; FIT-03 stays open.
Existing runtime/portability/CI/UX/security blockers remain for the stated reasons.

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

## Next witnessed domain-understanding interface

`TaskContextService.witnesses(ContextManifestV2)` revalidates a ready task, retains
its manifest in existing custody and returns `TaskWitnessReferenceV1` values.
Each binds task/binding/review/manifest digests to source/document/criterion identity,
selector, exact byte offsets and text digest. `verify_witness(reference)` resolves
the retained manifest and reconstructs current admission/spans; forged, expired,
revoked or changed references fail. A source-free task returns no domain witnesses.
These are references only, with no inference or business/model/execution authority.

The next proposed contract is a typed non-authorizing domain proposal containing
these verified witnesses for source facts. It must separately label observed facts,
inferred relationships, unknowns and contradictions, and distinguish actors and
permissions, entities/states, workflows/transitions, invariants/business constraints
and testing risks. Record confidence, reviewer/adjudication and provenance separately.
Inferences need explicit evidence/reasoning and independent
adjudication; unknowns cannot masquerade as witnessed facts. Compare against the
simpler operator-authored source inventory on held-out labels before model trials.
No such proposal system or M0 promotion is implemented here. Any proposed rule
requires a separate M0 revision/review. N03 evaluation follows that seam rather than
duplicating existing actor/resource/capture mechanics. Retrieval/RAG, verified memory,
reasoning, orchestration, drift and controlled improvement remain required work;
knowledge graphs remain conditional on measured retrieval need.
