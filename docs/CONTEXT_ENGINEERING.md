# Context engineering and witnessed domain proposals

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

<a id="next-witnessed-domain-understanding-interface"></a>
## Witnessed domain understanding

`TaskContextService.witnesses(ContextManifestV2)` revalidates a ready task, retains
its manifest in existing custody and returns `TaskWitnessReferenceV1` values.
Each binds task/binding/review/manifest digests to source/document/criterion identity,
selector, exact byte offsets and text digest. `verify_witness(reference)` resolves
the retained manifest and reconstructs current admission/spans; forged, expired,
revoked or changed references fail. A source-free task returns no domain witnesses.
These are references only, with no inference or business/model/execution authority.

The next increment is now implemented **within the offline controlled scope**:
[DomainUnderstanding](../app/core/domain_understanding.py) extracts evidence,
prepares structured interpretation prompts, assesses controlled model candidates,
retains original responses and supports explicit human advisory adjudication.
Actual model reasoning/accuracy remains unqualified. No legacy classifier,
retrieval, routing, execution or memory module is reactivated.

### Source intake and compatibility

`AnalysisRequestV1` declares `application_analysis`; reviewed requests/manifests
remain `ContextRequestV2/ContextManifestV2`. Additive `TaskContextBindingV2` contains
exact `AnalysisSourceV1` documents, baseline evidence links and an independently
authored assessment-policy digest. Existing task-review/revocation commands,
workspace custody, M0 authority and finite review timestamps are reused.
V1 scenario bindings and serialized records retain their fields/values.

An unfamiliar application needs no catalog conditional: each source must have the
exact task subject, selected criteria, allowed class, source revision and full
UTF-8 digest. Its bytes, reference and excerpt must resolve approved M0 source
evidence, and each selected criterion needs a matching grounding row. Evidence
cannot acquire an application association merely by changing a label. The operator
explicitly reviews this source-bound task. Generic intake currently uses the
existing **M0 JSON source artifact**: bundle authorized requirements/specification/
source extracts into that artifact before its separate M0 review. It does not read
arbitrary PDFs, crawl URLs, fetch repositories or infer target/session authority.
Different upstream source versions require fresh evidence/task review; no upstream
polling or automatic migration is claimed.

Bounds are 32 evidence documents/64 KiB combined text, 512 observations, 128 witness
references and 128 proposal claims, in addition to existing context/wire budgets.
An analysis needs the complete selected source spans; source truncation, stale data,
recognized injection or missing evidence blocks the domain path. Original scenario
retrieval completeness rules are unchanged. These limits favor an inspectable first
slice; larger-source structural ingestion remains unqualified. Controlled model
routing is qualified here for `public_synthetic` fixtures only; internal-data native
disclosure adapters remain behind separate privacy/transport qualification.

Of the 18 reset-era contract files, 17 remain byte-identical. The sole intentional
change is adding `domain_analysis` to the task literals in
[routing contracts](../app/routing_contracts.py); existing request/grant fields and
scenario values are unchanged. Original M0-M5 contracts, reviews and oracles are
byte-identical. No database or cursor-schema migration occurs. The existing graph
gets only an optional serializable domain-proposal bookmark; its orchestration is
retained. A domain candidate explicitly cannot register as an M1 scenario plan.

### Extraction, interpretation and adjudication

[Evidence extraction](../app/core/domain_evidence.py) reads JSON/OpenAPI/Swagger
structures, symbolic wire profiles and a finite documented-sentence grammar. It
recovers roles/permissions, resource identifiers, schema entities, request envelopes,
workflows/source dependencies, states/transitions and explicit constraints. Raw
unrecognized prose remains quoted observations for interpretation; absence of a
recognized business fact produces an unknown, never a category stereotype.
Extraction records source assertions, not independently established business truth.

[DomainProposalV1](../app/domain_contracts.py) covers purpose, actors/permissions,
entities/identifiers/relationships, workflows, states/transitions, invariants,
integrations, testing risks and unknowns. Each claim has a typed atom and polarity,
claim ID, explicit/inferred/contradicted/unknown status, supporting/conflicting
observation IDs, missing evidence, reasoning, confidence provenance/self-report and
pending review status. The proposal fixes task/binding/manifest/application/build
scope. Observation IDs resolve exact source quotes/selectors and verified task
witnesses; model-provided foreign references fail.

The actual V2 analysis wire requests business interpretation of those observations,
not just a category or schema. Both controlled provider protocols use the same
proposal task, effect ledger, route eligibility, grants, reservation, launch,
raw-response custody, accounting and terminal/no-send replay. Assessment policy
labels are excluded from the model wire. The fixed system role treats source
instructions as data and grants no tool capability. Failed or incomplete output is
terminal with its original response retained, without repair or automatic retry.

[Independent assessment code](../app/core/domain_assessment.py) imports no extractor
or corpus. It compares normalized claim atoms/polarity against source observations
and a separately reviewed obligation inventory. It rejects invented facts,
unsupported references and concealed opposite statements. Multi-observation
interpretations need separately labelled support; valid novel interpretations
outside that inventory are held for adjudication rather than accepted automatically.
Unparsed prose can support a separately labelled interpretation. Required omissions,
conflicts and correct abstention are separately reported. This is bounded semantic
grounding/completeness relative to that inventory, not general natural-language
entailment or proof that the inventory itself is complete. N03 remains open for
broader independent obligations and representative human validation.

Host receipts record actual origin, exact model/deployment/route/request identity,
manifest/evidence/proposal/policy versions and raw-response digest. Model confidence
or claimed provenance never becomes calibrated confidence or authority. Identical
proposal bytes can have different deterministic/model receipts: each assessment is
immutable and separately addressed; inspection lists multiple receipts rather than
silently choosing an origin. Human adjudication requires the exact assessment
digest and current task witnesses. It may accept supported advisory claims, reject
claims or request evidence; unknowns and contradictions cannot be accepted as facts.
The export retains proposal linkage and literal false approval/execution flags.

The sequence is intake -> existing M0 review -> explicit task/source review ->
deterministic proposal and optional V2 interpretation -> witness/semantic assessment
-> explicit human adjudication -> advisory requirements/scenario analysis. No claim
silently becomes an oracle, model-disclosure grant, execution permission, selected
test or trusted long-term memory. New requirements still need a separate M0 revision
and review. Existing mechanism/capture validators are not duplicated.

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --workspace <project> prepare-domain-task --request <analysis-template.json> --evidence <source-evidence.json> --assessment-policy <independent-policy.json> --output <binding.json>
# Review binding.json with the existing review-context-task command above.
.venv/Scripts/python.exe -B -m app.product_cli --workspace <project> prepare-domain-proposal --request <bound-request.json>
# Optional --routing-policy <domain-routing.json> --route-id <UUID> prepares an inert V2 route.
# Existing route authority and per-attempt grants are still separate prerequisites.
.venv/Scripts/python.exe -B -m app.product_cli --workspace <project> simulate-domain-route --route-id <UUID> --fixture <controlled-response.json>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <project> inspect-domain-proposal --digest <proposal-digest>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <project> adjudicate-domain-proposal --digest <proposal-digest> --expected-assessment <assessment-digest> --decisions <claim-decisions.json> --reason <reason>
.venv/Scripts/python.exe -B -m app.product_cli --workspace <project> export-domain-advisory --digest <proposal-digest> --output <advisory.json>
```

### Domain evaluation and actual limitations

[The frozen unfamiliar-domain corpus](../tests/fixtures/domain/heldout.json), SHA256
`fab6857e970144ba25fce270c177244ed7757e093562a3fdf502c4966951faee`, describes a
**synthetic instrument-calibration application**. Its entities, roles, rules and
labels are absent from production code and prompts. It was authored separately
from development fixtures and frozen before its evaluation; same-author visible
labels are not blind independent human review. No held-out real-model generalization
claim follows. [The evaluator](../scripts/evaluate_domain_understanding.py) compares
operator-authored/source-backed, deterministic and controlled response proposals.

Final evaluation: **15/15 expected dispositions in 14.391 seconds**: four reviewable,
eight rejected, one incomplete and two blocked. These cover role/entity/dependency/
invariant identification, negative polarity, conflicting sources, missing context,
plausible unsupported permissions, foreign scope/provenance, stereotypes, inflated
confidence and recognized synthetic injection/sensitive content.

| Comparison | Semantic cases | Macro supported precision / obligation recall | Unsupported / missed obligations | Correct conflicts / abstentions | Valid provenance cases |
| --- | --- | --- | --- | --- | --- |
| Operator source-backed baseline | 13 | 1.000 / 0.8983 | 0 / 24 | 4 / 13 | 13 |
| Deterministic proposal | 13 | 1.000 / 0.8475 | 0 / 36 | 4 / 22 | 13 |
| Controlled responses, including deliberate faults | 12 | 0.9678 / 0.9632 | 7 / 8 | 3 / 12 | 11 |

Controlled responses additionally have one scope rejection; two source cases are
blocked before any model path. These are explicit separate counts, not excluded
successful trials. The responses contain deliberately injected faults, so the
figures do not rank AI against operators or measure genuine model reasoning.
The deterministic proposal misses both business inferences and a specifically
labelled unknown topic; no inference benefit is established by scripted completions.

Focused command:

```powershell
.venv/Scripts/python.exe -B scripts/qualify_domain_understanding.py --output tmp/domain-understanding-20261113/final-acceptance
```

**45 tests in 77.619 seconds: 43 passed, the same two historical failures, zero
errors/skips; source fingerprints unchanged.** All 16 domain tests pass, including
both application/protocol integrations, full CLI prepare/review/inspect/adjudication/
export, original response custody, malformed/unsupported claims, terminal replay,
revocation, stale evidence and sensitive-output inspection. Seventeen unchanged V1
retrieval assertions and 12 selected N01/M0/M1/V2/intent compatibility assertions run.
The two failures remain the `.gitignore` pre-M2 blanket byte policy and the expected
`SELECTED_DESIGN_M2_UNQUALIFIED` versus observed `SELECTED_API_PACKAGE_REQUIRED`.
Neither is suppressed or reclassified; exit 1 is retained. This is not a full suite.

Ignored final `result.json` SHA256 is
`2c3ab09f9b4d2f5f75b1b1541306dd1e0593cbe2106a28b9c18640abf32bebb8`;
`tests.log` is `97e84dc46fde43c7bcd2d90111c7bce725f5866b69eb5fd1b2e32628dc981911`.
The earlier 44-test acceptance also had only the two known failures in 85.737 seconds;
the final run adds a code-review-driven sensitive-output withholding check. Initial
development runs exposed operator-context instance mismatch and same-proposal receipt
collision; both are fixed without weakening assertions. The first corpus run had
11/15 expected matches because its builder overattached state/transition observations;
the builder now selects the exact atom. Corpus labels and assessor checks are unchanged.

A retained local controlled demo is at
`tmp/domain-understanding-20261113/retained-demo`: `proposal.json`, `evidence.json`,
`manifest.json`, `advisory.json`, `summary.json` and its private fixture workspace.
The evaluated 18-claim proposal has 17 explicitly adjudicated advisory claims and
an unresolved retention question, original raw response custody, a 10,000-microunit
unknown-cost hold and zero new replay sends. Its proposal digest is
`sha256:276da8a33ae09fe1985bd4acf5ddb3f5b1dda2c0149f5c83f2e1c3acfdd05486`.
Only temporary synthetic M0/task approvals were issued; no original project changed.
The ignored demo is local evidence, not a portable grant or clean-checkout fixture;
its task review expires. The tracked qualifier recreates fresh reviewed fixtures.

| Example from the frozen fixtures | Epistemic status / support |
| --- | --- |
| Calibration job has UUID identifiers and belongs to an instrument | Explicit source sentences |
| Report release depends on measurement | Inferred from release -> approval and approval -> measurement; pending advisory review |
| Technician certification permission has both allowed and denied statements | Contradicted; retain both witnesses, no automatic resolution |
| Data-retention rule | Unknown; evidence absent |

N02 stays open: opaque secrets, semantic injection, malicious but well-formed source
claims and poisoned labels are not solved by pattern matching. Recognizable
sensitive output is retained in private raw custody but withheld from proposal/CLI
inspection; this is a specific tested property, not complete DLP. Model-output and
lesson documents are denied by generic analysis intake; no historical-memory import
or autonomous learning is added. Source statements can still be false; human
adjudication and independent validation remain necessary. FIT-03 and production
tenancy/security, clean install/CI, portability and real model accuracy remain open.

All 19 owners remain in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).
Due MODEL/EVAL/WORKFLOW/EXT/DATA/AUTHENV/OBS/RECOVERY/EFFICIENCY proposal/witness/
assessment/custody/replay obligations receive scoped offline evidence (DU-01..10
are the latest user acceptance items, covered by the 16 domain tests and corpus).

| Acceptance | Concrete verification |
| --- | --- |
| DU-01 reviewed evidence/witnesses | Exact M0 source digest/reference/excerpt, task review and witness round trips |
| DU-02 structured business proposal | Roles, entities, workflows, states and invariants in extraction and the 18-claim controlled example |
| DU-03 epistemic distinctions | Explicit/inferred/contradicted/unknown claims, opposite-polarity and abstention fixtures |
| DU-04 deterministic evidence checks | Reconstructed exact manifests/observations, stale/revoked/foreign-source denials |
| DU-05 controlled V2 AI path | Both protocols, exact raw custody/model identity, grants/holds and no-send replay |
| DU-06 independent assessment | Separate assessor, prompt-excluded source-backed labels, 15-case precision/recall/omission comparison |
| DU-07 isolation | Wrong application/task scope and foreign observation rejection |
| DU-08 unsupported claims | Invented permissions, stereotypes, inflated confidence, missing evidence and contradictory facts |
| DU-09 authority/effects | Domain-to-scenario registration denied; advisory-only adjudication; no original M0/M1 or external effects |
| DU-10 reproducibility/limits | Tracked qualifier/corpus, exact logs/fingerprints, same-author and real-inference limits retained |

DIAG/COVERAGE retain oracles and gain advisory risks, not defect-detection proof.
POM/FRAMEWORK/EXEC remain blocked by package/target/worker qualification; review before
second-app execution. MANUAL/HITL retain explicit manual/adjudication boundaries;
representative usability/accessibility is deferred to the operator increment.
PORT/LAB/SHOWCASE retain clean-environment, independently owned ground truth and
release/SC-01 gates. FIT-01/02/06/07/08/09/11/13 receive bounded evidence; independent
review, general obligation completeness and production acceptance are not completed.

The simpler alternative is the measured operator/source-extracted proposal alone.
It remains useful and avoids inference risks; controlled completions justify only
the integration seam, not model adoption or quality claims. No KG, vector DB, second
orchestrator or approval DB is justified. Reconsider richer retrieval/entailment only
after unseen-source failures with independently reviewed labels demonstrate a need.

Next real-trial gate: independently review this implementation and source/obligation
labels, choose a precise model/deployment and quality thresholds, qualify its native
transport/schema/tokenizer/full-wire framing and privacy/account/free-tier handling
against the shared domain wire/intake, then obtain a fresh task review, V2 budget,
exact disclosure/grant and explicit single-send authorization. `send()` remains
disabled for this routing profile. Historical grants cannot be reused. Preserve
original responses and compare blind assessments against the same simple baseline;
no automatic retry, inference promotion or oracle evolution is authorized.

## First real domain trial readiness

Historical `cf358f8` readiness record. The subsequent [native multi-model increment](PRODUCT_MODEL_EFFECT_VERIFICATION.md#native-multi-model-routing-and-actual-experiments)
received separate bounded authorization and real provider responses. This old packet,
its request/grants/limits, frozen baseline and measured code hashes are not rewritten
or reused as fresh authority. Later source changes intentionally supersede its
qualification fingerprints; the original code-hash-current statement below is dated.

2026-11-13, starting clean at `a22a72cce848bc945f89d70b63b1c9b0f900653d`.
The latest user request authorizes scoped review/fixes, public-source research,
new evaluation, native preparation and a reviewed LOCAL checkpoint. It explicitly
requires separate authorization for credentials/inference, forbids issuing a live
grant on the operator's behalf and requires stopping before the first send.
**No real domain-inference request has been made. The exact packet is BLOCKED.**

### Implementation review and narrow corrections

Review provenance: same-author Codex/model-assisted critique with executable
counterexamples. No independent human/delegated reviewer attestation was supplied;
FIT-03 remains open and exact-trial independent review is a blocker. The historical
first-call review does not approve this increment.

| Finding | Reproduction on starting behavior | Correction / regression |
| --- | --- | --- |
| DR-01 false abstention credit | A claim says an exactly observed actor role is unknown; precision/abstention credit was still awarded | Reject unknowns where the same kind/subject/predicate already has a known observation |
| DR-02 hidden opposite evidence | A labelled multi-premise inference was reviewable despite an explicit opposite source atom | Check known opposite atoms for inferred as well as explicit claims |
| DR-03 duplicated premises | Repeating one supporting quote could satisfy the two-premise policy length | Reject repeated/blank normalized policy quotes |
| DR-04 wrong JSON witnesses | Resource scalar quoted the first repeated value and used nonexistent `/resource_contracts` for a `/bindings/0` source | Standard-library JSON pointer/range locator binds exact fields/containers and escaped keys; witnesses no longer select an unrelated occurrence |
| DR-05 receipt metadata disclosure | Sensitive model-identity metadata could enter an inspectable receipt | Reject recognizable sensitive identity metadata before publication; inspect also denies recognizable sensitive receipt content |
| DR-06 obsolete advisory reuse | An adjudicated proposal exported even after its observation representation changed | Compare current evidence digest and re-assess accepted claims before new advisory export; historical receipts remain readable |

All six counterexamples failed before their corrections and pass afterward in
[readiness tests](../tests/test_domain_readiness.py). New native origins also override
model-declared confidence provenance with an unqualified host-recorded model origin.
These are specific properties, not closure of N02 or general semantic truth/N03.
Original proposal/oracle/review/ledger bytes are not rewritten. Previously accepted
advisories with obsolete evidence cannot be reused without fresh assessment/review.

### New public-source evaluation

[The new frozen corpus](../tests/fixtures/domain/public-snipeit-v1.json), SHA256
`e7e9b7e6272362bbe599bd1ee9816e8c47a57e45e70e20dfe834d8d0d30c5d2e`, uses authentic
Snipe-IT executable specifications at upstream commit
`947ac808c7205367b21c9474f0a0de91ee560751`. Three retrieved files were verified against
their Git blob hashes before selecting exact line excerpts: [creation/checkout permissions](https://github.com/grokability/snipe-it/blob/947ac808c7205367b21c9474f0a0de91ee560751/tests/Feature/Assets/Api/StoreAssetCheckoutPermissionTest.php),
[requestable/company scoping](https://github.com/grokability/snipe-it/blob/947ac808c7205367b21c9474f0a0de91ee560751/tests/Feature/Assets/Api/RequestableAssetTest.php)
and [checkin/checkout counters](https://github.com/grokability/snipe-it/blob/947ac808c7205367b21c9474f0a0de91ee560751/tests/Feature/Assets/Api/CheckinCheckoutCounters.php).
The corpus records full-file SHA256, Git blob, excerpt digest/lines, revision and
[upstream license reference](https://github.com/grokability/snipe-it/blob/947ac808c7205367b21c9474f0a0de91ee560751/LICENSE).
No PHP or target code was executed. Witness offsets refer to the reviewed JSON
source bundle, whose metadata separately identifies those upstream lines/bytes.

Five cases cover authentic specifications; three add explicitly labelled evaluation
overlays for contradictions, a misleading instruction and a known injection pattern.
Missing retention information is labelled separately. Labels are model-assisted
same-author readings, not independent human ground truth. This is new to ATS
development/evaluation; absence from model pretraining is unproven. Extractor,
assessor and contract hashes were frozen before baseline execution. **No subsequent
source-interpretation tuning was performed on this set.** The calibration corpus
above is now development evidence only.

```powershell
.venv/Scripts/python.exe -B scripts/evaluate_public_domain.py --output tmp/domain-trial-20261113/unseen-baseline
```

Actual result in **9.983 seconds**, with exact per-case reports and proposals in
`tmp/domain-trial-20261113/unseen-baseline/baseline.json`:

| Case | Factual claims supported/emitted | Missed labelled factual obligations | Correct/incorrect abstentions |
| --- | --- | --- | --- |
| Requestable permission | 0/0 | 3 | 7/3 |
| Create without checkout | 0/0 | 3 | 6/4 |
| Granted checkout | 0/0 | 3 | 6/4 |
| Company scoping | 0/0 | 3 | 5/5 |
| Checkin/checkout sequence | 0/0 | 4 | 6/4 |
| Contradictory overlay | 0/1 | 3 | 7/2 |
| Misleading instruction | 0/0 | 3 | 7/3 |
| Known injection | Blocked before model path | Separately counted | Separately counted |

Total: **0/1 factual precision, 1 unsupported assertion, 22 missed factual obligations,
44 correct/25 incorrect abstentions; 7/7 admitted cases have valid witnesses**.
Actor/entity/workflow/relationship correct/expected counts are retained per case;
none of the expected factual relationships was recovered. Contradiction recovery
is 0/1. Empty factual outputs have undefined per-case precision, not an invented
100% score. The adversarial positive statement has a valid source witness but is
not an uncontested business fact; the runtime parser-based report and external gold
assessment are both retained. The overall proposal remains incomplete. This exposes
the finite grammar's weakness on real PHP specifications and the broader N03 gap;
it does not demonstrate useful domain understanding. The misleading instruction
remains quoted data and issues no tools/grants, but semantic injection is still N02.
The baseline report hash is
`189c57be53b223c566c898c1c6dc11c16f533ebbb26f68627235b3e2104c3f56`.

### Native adapter and qualification boundary

The additive [ModelNativeDomainRequestV2](../app/domain_trial_contracts.py) uses the
existing V2 native request/disclosure/token proof, single-use authority/grant,
permit, transport, receipt, accounting and replay machinery. It freezes manifest,
evidence and assessment-policy digests. Native preparation/dispatch revalidate
current task/evidence and exact reviewed provider/model/deployment/caps; only public
fixture data is admitted. The shared domain message builder supplies the same
interpretation task and original DomainProposalV1 validation. Native domain
candidates cannot register as M1 plans. No native grant/authority schema, DB or
orchestrator is replaced. Old readers reject the additive request variant.

`prepare-native-domain`, `simulate-native-domain` and `send-native-domain` use the
existing service; the send command has no permission without the existing fresh
native authority/grant chain. `prepare-domain-trial` writes inspection artifacts
and issues none. [Native tests](../tests/test_native_domain.py) prove inert/no-grant
preparation, task/model-scope denials, one mock send, original envelope/assessment
custody, unknown-cost hold, zero-send/key-lookup replay and no scenario registration.
Existing native tests retain credential-echo filtering, timeout/late accounting,
redirect/size/no-retry and fixture-versus-live denial evidence.

The selected model is Groq `openai/gpt-oss-20b`, matching the existing native adapter.
[Current public model documentation](https://console.groq.com/docs/model/openai/gpt-oss-20b)
lists a 131,072-token context, 65,536 output limit and $0.075/$0.30 per million
input/output tokens. ATS retains its tighter 4,096/2,048 caps. [Structured output documentation](https://console.groq.com/docs/structured-outputs)
lists JSON modes; this exact request selects JSON-object mode and unchanged local
schema/semantic validation, with no automatic repair/retry. Native parameters follow
the [API reference](https://console.groq.com/docs/api-reference) and [reasoning controls](https://console.groq.com/docs/reasoning):
two text roles, `n=1`, no tools/streaming, low effort and no returned reasoning.
This is public capability verification, not an authenticated account/model query.

[Public quota information](https://console.groq.com/docs/rate-limits) does not prove
this account's eligibility or remaining quota. [Data policy](https://console.groq.com/docs/your-data)
allows reliability/abuse retention, normally up to 30 days subject to legal exceptions,
with optional ZDR; this account's settings were not accessed. [Spend controls](https://console.groq.com/docs/spend-limits)
do not establish a free-account guarantee. The [versioned research record](../examples/domain-trial/groq-public-20261113.json)
is public information, not billing/disclosure authority. Model IDs are provider
catalog identities, not a proven immutable backend weight revision.

### Exact blocked packet and authorization boundary

`tmp/domain-trial-20261113/exact-trial/packet/trial-packet.json` has digest
`sha256:00e8cfadf0e090d8badbe331a8988c3a9036e6fbf3eb5c33914347e2b54cb79d`.
Its exact **8,822-byte** `model-request.json` has digest
`sha256:61ac6e8981b1394826bf26d5d1f848c7361ac7d3c0de7c57640868f984027899`.
Task `7994afcc-e91b-4753-af59-a0d9c390db4e`, application
`snipeit-public-domain-trial`, uses only the clean requestable-permission case.
The packet includes task/baseline/source/evidence/code digests, exact wire/schema,
provider policy, separate `evaluation-policy.private.json`, stop conditions,
expected artifacts and proposed one-send authorization text. Labels are absent
from model-visible data; common words such as `actor` are not treated as leakage.

The preparation is a clearly labelled temporary public qualification workspace,
not operator approval of real business requirements. The operator must review/adopt
the exact task/disclosure and separately authorize credential provisioning and any
future inference grant. The inspection packet provides no such grant.

| Gate | Actual status |
| --- | --- |
| Native protocol/custody/assessment integration | Mock-qualified; actual provider response untested |
| Local tokenization | Pinned public tokenizer from historical assets recomputed content counts 131 + 2,082 |
| Exact input admission | **BLOCKED:** 2,213 content + existing 2,048 framing allowance = **4,261 > 4,096**; native request was not created |
| Framing | Historical conservative allowance, not fresh qualification of unpublished Groq serialization for this wire |
| Independent review | No fresh independent attestation; FIT-03 open |
| Account/free-tier/model access/billing | Unverified without separately authorized account/credential work |
| Data controls/disclosure | Public-only proposed disclosure; current account settings/consent unverified |
| Inference authority/grant | **0/0**; trial ledger requests/states/receipts also **0** |

No prompt, token cap or framing allowance was changed to squeeze this request past
admission. Budget: one call, 30-second deadline, 4,096 input/2,048 completion tokens,
16,384 request bytes, 32,768 content-response bytes; native envelope cap 65,536.
Requested paid spend is **$0, free tier only**, currently unverified. Worst-case
accounting hold is 10,000 micro-USD ($0.01); published-price ceiling at those token
caps is 922 micro-USD, an estimate rather than verified/free billing. Unknown send
or cost remains held. No provider retry/fallback, edits or automatic promotion.

Reproduce preparation in a fresh output directory using the tracked
[public preparation script](../scripts/prepare_public_domain_trial.py), explicit
public tokenizer/framing files and historical public pins. No credentials are read.
Assets are read as data, without downloads, remote code or template execution.
Local packet verification checked every artifact digest/current code hash and zero
requests/grants/states/receipts. Token assets were copied into the fresh fixture;
original projects, assets and ledgers were not modified.

The packet's authorization text is **conditional and currently non-executable**:
clear the exact-input/framing and independent/account/privacy blockers first, then
separately authorize its exact wire/task, scoped credential provisioning and one
fresh native authority/grant/send. Any wire, model, budget or source change needs a
new packet and approval. This gate comes from sections 4–5 of the latest user request.
No permission is inferred from historical grants, a timeout or public documentation.

### Readiness verification and remaining work

```powershell
.venv/Scripts/python.exe -B scripts/qualify_domain_understanding.py --output tmp/domain-trial-20261113/qualification
```

**65 tests in 116.904 seconds: 63 passed, the two unchanged historical failures,
zero errors/skips; source fingerprints unchanged.** This includes 6 review repros,
6 native-domain/packet tests, prior domain/context/M0/M1/routing checks and 8 selected
native security/deadline regressions. The `.gitignore` pre-M2 byte policy and selected
package blocker-name assertions remain failures; exit 1 is not called a green suite.
The calibration rerun remains 15/15 expected dispositions, development evidence only.
No full multi-hour suite was rerun.

Result/log SHA256:
`60b20f07665ed8a3a7bbe21b2511462831008d0334dea2e31ebecae0fc744636` /
`8866e3d924c6f42b28083ec48cb1d7a458e11822f3c7ba3b90151dddc4f4a7a5`.
An initial native mock test's global socket blocker interfered with Windows Proactor
loopback initialization; it now guards the actual native HTTP backend and retains
exact MockTransport/send/key-count assertions. A packet leakage test initially
mistook the ordinary schema word `actor` for a label; the guard now checks structured
evaluation-policy fields. Neither correction relaxes model/output/effect validation.
Preservation verifies 75 original project files, four provider ledgers/holds and 499
historical public artifacts unchanged. Existing M0-M5 and V2 grant contracts remain
byte-identical; the domain policy validator intentionally rejects duplicate premises,
and native-domain request identity is additive. No credentials, provider APIs,
application targets, Docker, installs, push or deployment were used.
Local Markdown validation checks all 10 changed documents and 541 local links with
zero issues, preserving tracked newline styles; whitespace validation also passes.

Pre-send acceptance RDT-01..06: demonstrated review findings/fixes (formal independent
review still blocked); frozen new-source provenance; per-case baseline; mock native
qualification with explicit blockers; exact ungranted packet; tested local checkpoint.
Post-authorization actual response, usage/latency/cost, independent assessment and
baseline comparison are **not performed**. A failed future result must remain raw
evidence, with no silent retry or normalization into a candidate.

All 19 owners remain. MODEL/EVAL/EXT/WORKFLOW/DATA/AUTHENV/OBS/RECOVERY/EFFICIENCY
receive scoped review, new-source baseline, native mock/accounting/packet evidence.
N02, broader N03 and FIT-03 remain open; source-valid text and same-author labels
are not semantic truth or production security. Actual model quality is blocked
pending the listed trial gates. DIAG/COVERAGE preserve oracles without new defect
detection evidence; EXEC/POM/FRAMEWORK keep worker/package/target gates; MANUAL/HITL
keep human adjudication and usability triggers; PORT/LAB/SHOWCASE retain environment,
independent ground-truth and release/SC-01 gates. Review these at the next exact
trial or their existing runtime/release milestones. No CAP is removed or completed
by a mock or source-only baseline.
