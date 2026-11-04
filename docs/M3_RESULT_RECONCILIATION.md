# M3 - Deterministic Result Reconciliation

Revision **M3-SPEC-2026-11-04-v1**. **APPROVED AND IMPLEMENTED OFFLINE under C26.**
The user approved all M3-D01..10, M3-AC-01..36 and the documented scope, conditional on
contract compatibility preflight; that preflight passed without existing contract changes.
The approved specification's SHA-256 before status updates was
`4fc6ac33e946491ddd4ad8213e397c2652ff9b5e9ebfc058ab7d5b78b7766858`.
See [actual implementation/verification](M3_VERIFICATION.md). No execution permission
is created. C25's original specification-only inspection is historical evidence below.

## Starting evidence and scope

On 2026-11-04, local `main` was clean and local HEAD, tracking `origin/main` and live
`git ls-remote` all matched `8a6c5ab674223b6eec72b94512611a420218122b`.
Origin is `https://github.com/rohit-0604/ats.git`; public visibility is user-confirmed
and intentional. Publication is completed history, not permission for another push.
[M2 verification](M2_VERIFICATION.md) and [M2-R verification](M2R_VERIFICATION.md)
record 116 and 157 passing offline tests respectively. **Neither suite was rerun here.**

Implement, only after approval, a separate pure offline subsystem that validates frozen
M0 baseline/M1 plan/M2 package inputs, derives their expected inventory, decodes the
existing Playwright Test JSON format as bounded data, and reconciles observations.
Include a small framework-neutral observation contract and synthetic compatibility
fixtures; implement no pytest/JUnit adapter. This is result accounting, not test design,
an assertion interpreter, a universal test IR or a replacement runner.

Non-goals: changes to M0-M2-R schemas/digests/authority or legacy runtime integration;
new framework generation/discovery/collection; executable validation, imports, compilation,
installation, browsers, targets, providers or authentication; database/result persistence,
CLI/UI integration, execution approval, attempt issuance, reservations, dispatch, budgets,
cancellation or external-effect recovery. M4 owns durable lifecycle/admission/effects;
M5 owns safe collection/execution and authenticated worker evidence with M4. Full ADRs
remain PROPOSED. [F05](AUDIT_FINDINGS.md#f05---result-mapping-and-coverage-are-unsound)
and all other legacy findings stay open until separately integrated and verified.

Source-confirmed problem: [parse_results](../app/core/evaluator_engine.py#L260)
visits direct specs only, uses title/code substring matching, takes the last array item,
and invents failures for absent output. [build_report](../app/core/evaluator_engine.py#L417)
admits foreign requirement IDs and labels pass rate as execution percentage. This
specification supersedes none of that source; it defines an independent future consumer.

Authorities: [M2 exact contracts](M2_ARTIFACT_PACKAGES.md#package-and-identity),
[M2 correlation seam](M2_ARTIFACT_PACKAGES.md#future-interfaces-not-m2-implementation),
[M2-R trust/race limits](M2R_DURABLE_REVIEW.md#fresh-effective-review-and-race-limits),
[M0 V1](M0_CONTRACTS_V1.md), [M1](M1_AUTHORITY_BOUND_PLANS.md),
[ADR-03](adr/03-artifact-identity.md), [ADR-06](adr/06-persistence-replay.md) and
[ADR-02 lifecycle separation](adr/02-deterministic-lifecycle.md).

## Consequential decisions

All ten decisions are accepted for the exact offline M3 scope under C26. Their original
rows and numbered acceptance obligations below are retained without semantic changes.

| ID / WHAT | WHY / HOW | Alternatives, trade-offs and failure boundary | Verification / compatibility |
| --- | --- | --- | --- |
| M3-D01 Exact immutable input chain | Derive expected pairs from validated package tests and their configuration keys; join through M1 to exact M0 criteria. No observed ID creates inventory. | Counting reported rows is simpler but hides missing work and admits foreign passes. Valid blocked/empty packages remain inspectable with explicit gaps. | AC-01..06; unchanged M0/M1/M2 canonical bytes and golden vectors. |
| M3-D02 Correlation without issuance | Accept caller-supplied run/attempt UUIDs and exact subject digests in an inert context; bind raw report bytes by digest. | A new attempt ledger now would overlap M4 and prematurely settle dispatch. A caller assertion cannot authenticate where a report ran. | AC-07..09/33; additive M3 records only, no authority-store writes. |
| M3-D03 Small result vocabulary | Preserve raw status, expectation, phase, retry and evidence; derive pair outcomes separately. | One passed boolean loses xfail/skip/timeout/setup semantics; a universal runner model is unnecessary. Native semantics require versioned adapters. | AC-10..13/29..31; no automatic format/profile fallback. |
| M3-D04 Pinned existing Playwright reader | Recursive data-only reader for JSON emitted by 1.58.2; ATS annotation plus exact config binding, never display titles. | Reusing the legacy parser retains F05. A custom reporter could carry stronger metadata but adds executable maintenance before necessary. | AC-14..17/32; other versions/features fail unsupported; future reporter separately approved. |
| M3-D05 Explicit discrepancy inventory | Keep unknown/foreign/unattributed observations and contradictions as evidence-linked anomalies; taint affected pairs and withhold positive rollups. | Silently deduplicating or clamping percentages masks invalid evidence. Exact whole-input replay is idempotent; repeated records inside it are still discrepancies. | AC-18..22/34; no last-write-wins or replacement of older results. |
| M3-D06 Retry chain and closure | Sort by explicit retry index; retain every attempt, require contiguous indices and a closed process claim before deriving a final outcome. | Last array element is easy but order-dependent. Timeout or a partial JSON file cannot establish finality or cancellation. | AC-23..26; run attempt differs from in-process retry; M4/M5 later validate closure. |
| M3-D07 Truthful sets and denominators | Separate reported inventory, decisive execution and raw pass fraction; preserve full-baseline gaps and provenance. | One coverage score is concise but confuses bookkeeping, execution and assertion adequacy. No verified business coverage from synthetic/imported reports. | AC-27..28/35; implements only the M3 slice of existing COVERAGE policy. |
| M3-D08 No trust upgrade | Synthetic or untrusted-import evidence only; execution false, closure unverified, verified criterion support empty. | Treating an annotation, passed test or hash as trusted worker proof is unsafe. Future authenticated evidence needs a new scoped protocol/version. | AC-09/33/36; existing review contracts and race limits unchanged. |
| M3-D09 Bounded deterministic data | Strict versioned records, exact byte references, finite resource limits and static error codes; no automatic evidence access. | A streaming general ingestion service is premature; bounded JSON is simpler but holds wire/tree concurrently and restricts large packages. | AC-02/32/34; reject larger workloads explicitly, never truncate M2 inventory. |
| M3-D10 Historical attribution | A report is immutable evidence about its exact revisions and policy; current eligibility is a separate future operation. | Rewriting old passes after reapproval/revocation loses provenance. Keeping history costs storage outside M3. | AC-08/35/36; no legacy-report migration by inferred IDs, no automatic review refresh. |

## Identity and attempt correlation

M3 validates existing frozen exports using their public parsers and pure cross-reference
checks, including payload sizes/hashes, deterministic test/scenario UUIDs and assertion
criterion membership. It accepts `BaselineSnapshotV1`, `ScenarioPlanV1` and
`ArtifactPackageV1`, never drafts. M0 `InspectionV1` and M2-R service assessments remain
the authority interfaces for their owners; M3 neither imports approval booleans as trust
nor reads/writes authority databases. Historical reconciliation needs exact snapshots,
not a currently active approval. All subjects must share the same project/baseline/plan.

Define `E = {(test.test_id, key) for test in manifest.tests for key in
test.configuration_keys}`. This is **not** tests multiplied by every configuration.
Configurations, spec paths, scenario and criterion joins come only from the package/plan.
Declared unbuilt scenarios, unused configurations and unplanned/unsupported/unresolved
criteria remain explicit gaps; do not remove them to make E look complete.

Proposed records are strict/frozen, `schema_version` literal integer 1, unknown fields
forbidden, explicit nulls for nullable fields, with existing M0 UUID/digest/key types.
No credential, environment capture, executable callback or arbitrary native object field.

| Record | Required fields and invariants |
| --- | --- |
| `AttemptContextV1` | `schema_version, project_id, run_id, attempt_id, baseline_digest, plan_digest, package_digest`; all UUIDs/digests validated. `run_id` groups attempts only; it never merges their evidence. These are supplied correlations, not durable allocations or permits. |
| `ResultBindingV1` | `schema_version, context, context_digest, adapter_id, runner_version, raw_report_digest, configuration_bindings, execution_shape`. Context digest is SHA-256 of canonical context. Each config binding is `(configuration_key, runner_project_id, runner_project_name)`; unique key and unique runner ID, exact complete manifest config set. `execution_shape` is the strict record `(repeat_each=1, shard=null, selection=full_package, dependency_projects=false)`; incompatible declarations reject. These are caller claims; compare native fields wherever available. No name-only lookup. |
| `TerminationClaimV1` | `schema_version, status: completed/interrupted/infrastructure_failed/unknown, exit_code: strict integer -255..255 or null, evidence: EvidenceRefV1 or null`. Unknown requires null exit/evidence; other claims require evidence; completed also requires a nonnull exit code. Missing termination is explicitly unknown. It is a claim at this trust level, not process authentication. |
| `ObservationBatchV1` | `schema_version, binding, provenance: synthetic/untrusted_import, termination, observations, runner_issues`. M3 accepts only adapter IDs `synthetic-observations-v1` and `playwright-test-json-1.58.2-v1`; corresponding versions are `fixture-v1` and `1.58.2`. No `trusted_worker` input mode. |
| `TestObservationV1` | `schema_version, test_id: UUID or null, configuration_key: SourceKey or null, retry_index: strict integer 0..9, phase: test/setup/teardown/collection/runner, outcome, expectation, native_status: bounded nonblank text, runner_test_id: bounded text or null, evidence`. Null ATS identity is retained as unattributed, never invented from a title. Valid foreign UUIDs remain discrepancies. |
| `EvidenceRefV1` | `schema_version, document_digest, pointer`. Digest identifies exact supplied bytes; pointer is RFC 6901 into that JSON document (empty root allowed). Pointer must resolve. Referenced termination/runner evidence may be an explicitly supplied separate bounded JSON document. No path/URL is dereferenced. |
| `RunnerIssueV1` | `schema_version, code, phase, test_id, configuration_key, evidence`. Phase and nullable IDs use observation types. Code is `RUNNER_ERROR/COLLECTION_ERROR/SETUP_ERROR/TEARDOWN_ERROR/UNSUPPORTED_PHASE_COMPOSITION/INTERRUPTED_RUN/INFRASTRUCTURE_FAILURE`. No diagnostic text field; source details stay behind the evidence pointer. |
| `DiscrepancyV1` | `schema_version, code, test_id, configuration_key, evidence`. Nullable IDs use observation types; codes are exactly those in reconciliation rules below, including `NO_ATTEMPT_RESULT/RETRY_GAP/INVALID_RETRY_CHAIN`. Each source occurrence has its own record/reference; a conflict preserves both occurrences. |
| `ReconciliationV1` | `schema_version, policy_version=m3-reconciliation-v1, input_digest, binding, provenance, termination, attempt_accounting, pairs, discrepancies, runner_issues, metrics, criterion_rollups, gaps, execution_authorized=false, closure_status=unverified, verified_support_criterion_ids=()`. All derived collections are sorted/unique as defined below; no wall-clock-generated fields. |

A result key is `(project_id, run_id, attempt_id, baseline_digest, plan_digest,
package_digest, test_id, configuration_key, retry_index)`; native phase is subordinate
evidence, not another test or retry. Different run attempts are reconciled separately.
Reusing an attempt ID with different inputs yields a different input digest and is a
detectable conflict when compared, never an instruction to overwrite; M4 must enforce
global durable uniqueness. No synthetic ID can stand in for an issued M4 attempt.

The Playwright report contains no ATS attempt/package proof. Its binding is explicitly
caller-declared and untrusted. Compare any explicit supplied correlation claims exactly;
reject mismatches. A different package can reuse the same logical test ID, so a report
without revision claims cannot prove it came from those bytes. M3 cannot detect a
deliberately relabeled report by hashing it. Future acceptance must require an M4-issued
attempt, fenced worker receipt, exact package/profile/environment and evidence digest
chain, validated by M4/M5; this v1 must not silently start accepting such receipts.
M0 baseline approval and M2-R store/decision/parent-approval tokens remain separate
authority records, never synthesized from result context or cached review booleans.

## Status taxonomy and deterministic reconciliation

Native status/expectation/phase and exact source pointers survive normalization.
The common observation outcome is `passed | failed | timed_out | skipped |
interrupted | aborted | error | unknown`; expectation is
`normal | expected_failure | expected_skip | unknown`.
`error` means execution/fixture/runner error, not a diagnosed application defect.
Collection/container failures are runner issues unless exact attributable test evidence
exists. `unknown` is a recognized lack of outcome, not a fallback for an unknown enum.

For each E member emit exactly one pair row with `state=missing|incomplete|conflicted|resolved`,
`test_id, configuration_key, scenario_id, criterion_id`, all observation references,
ordered retry records, `final_outcome` (common outcome or
null), `expectation_result=met|unmet|unknown`, and `retry_class=none|consistent|flaky|unknown`.
Null final outcome means no justified final outcome. A resolved skip still is not
decisive execution. Retries remain visible after a later pass.

Apply in this order:

1. Validate limits, schema/version, exact subject chain, raw report digest, pointers and
   adapter/config bindings. Envelope corruption or incompatible schema returns a typed
   error, **no successful empty report**. Preserve original bytes with the caller; errors
   expose static codes, not input values or excerpts.
2. Recursively walk suites/specs/tests within bounds. Preserve every result and runner
   error before accounting. Display title/path hierarchy is diagnostic only. Resolve each
   ATS ID through the annotation and each config through its declared runner binding;
   verify normalized spec path equals that test's manifest path. One ATS pair represents
   one logical invocation, with in-process retries only; no dynamic expansion/repeats/shards.
3. Quarantine records outside E: `UNKNOWN_TEST`, `UNKNOWN_CONFIGURATION`, `FOREIGN_PAIR`,
   `MISSING_IDENTITY`, `SPEC_PATH_MISMATCH` or `RUNNER_ID_CONFLICT`, with exact evidence
   references. Invalid UUID/type/schema is an input error, not an unknown-ID row.
   Report unknown records without adding to any metric numerator or denominator.
4. A duplicate native test node, repeated pair/retry/phase record, repeated ATS annotation
   or two native tests claiming one pair is a discrepancy even if values agree. Exact
   duplicates get `DUPLICATE_OBSERVATION`; incompatible statuses/identities/expectations
   get `CONTRADICTORY_OBSERVATION`. Mark identifiable affected pairs conflicted; no
   winner by array order, timestamp, title or success. Preserve both references.
   A native passed result with nonempty native errors is contradictory too; ordinary
   stdout/stderr alone is not failure evidence and is never searched for a verdict.
5. For each uncontested pair, sort retry indices; require contiguous 0..n, with n<=9.
   A missing predecessor is `RETRY_GAP`, state incomplete. Multiple framework phases
   may compose one retry only through a separately qualified adapter; M3 synthetic
   contract fixtures retain phases, but v1's implemented reconciliation accepts only
   one `test` observation per retry. Other phases are retained runner issues with
   `UNSUPPORTED_PHASE_COMPOSITION`, never silently treated as passing tests.
6. No observations means missing, even on a completed/zero-exit claim. An empty results
   list is incomplete (`NO_ATTEMPT_RESULT`), not failed or skipped. For a closed process
   claim, final outcome is the last contiguous retry's actual outcome; for unknown
   termination it remains null and the pair incomplete, retaining individual outcomes.
   Interrupted/infra-failed claims can retain earlier decisive pairs, but cannot make the
   whole attempt complete. Missing work stays missing; never invent failure/skip for it.
7. Retry after passed/skipped/interrupted/aborted/error/unknown is unsupported in this
   profile (`INVALID_RETRY_CHAIN`, conflicted). A retry after failed/timed_out is allowed;
   if followed by passed, label flaky even though the final raw outcome is passed.
   Multiple identical fail outcomes are consistent; no retries is none. An expected
   failure followed by another retry is unsupported. Expectation must agree throughout
   a pair's chain; changing it is contradictory, never an oracle update.
8. Normal expectation is met only by passed; expected_failure is met only by failed;
   expected_skip only by skipped. Other recognized outcomes are unmet, except unknown
   actual/expectation gives unknown. An unexpected pass is `(passed, expected_failure
   or expected_skip, unmet)`; an expected failure is `(failed, expected_failure, met)`.
   Neither runner acceptance nor xfail becomes positive criterion evidence.
9. Keep runner issues independent of pair outcomes. Setup/teardown/collection errors,
   process failure, truncation/incompatible features and contradictory exit information
   prevent an attempt-wide completeness claim. Nonzero exit alone is not infrastructure
   failure: ordinary failing tests can cause it. Completed + exit 0 alongside unexpected
   failures, or a nonzero exit with all normal passes and no explanation, is
   `TERMINATION_CONFLICT`; preserve the claim and observations, withhold completion.
   Native summary counters never override records; disagreement is `SUMMARY_MISMATCH`.
   For the pinned JSON shape, expected/unexpected/flaky/skipped counters must equal
   counts of native test entries bearing each corresponding aggregate `status`;
   malformed/unknown aggregates reject. These counters never decide actual outcomes.
10. Report `attempt_accounting=empty_inventory|invalid_evidence|partial|complete` in that
    priority: empty E first; then identity/duplicate/contradiction/termination/summary
    discrepancies imply invalid_evidence; otherwise incomplete/nondecisive pairs or
    runner issues/noncompleted termination imply partial; complete requires every E pair
    decisive and a consistent completed termination. Complete can contain test failures.
    All dispositions retain provenance and `execution_authorized=false`.

Unknown observations, duplicate rows, errors or skips must never disappear behind a
clamped percentage. A structurally valid empty package produces empty_inventory, N/A
fractions and visible gaps. A syntactically empty/truncated report fails parsing; an
explicit valid batch with no observations yields all E missing. These are different cases.

## Accounting, criterion rollups and history

Apply the [existing measurement policy](DOMAIN_WORKFLOWS_REVIEW.md#proposed-measurement-policy-ats-coverage-2026-10-25-v1)
and [CAP-COVERAGE](CAPABILITY_REQUIREMENTS.md#cap-coverage---test-design-methods-and-truthful-coverage)
only within this structural slice. Every fraction carries policy/input identity, exact
numerator/denominator sets and gaps; render zero denominators as null/N/A with reason.

| Measure | Exact set definition / limitation |
| --- | --- |
| Expected | E from the immutable package, never reduced by a skip, missing result, filter, shard or runner error. Emit one accounted row for every E member; this bookkeeping alone proves no execution. |
| Reported fraction | E members with at least one attributable observation / E; show conflicted pairs separately. A record is not necessarily decisive or trustworthy. |
| Execution completeness | Resolved E members with final actual passed or failed / E. Timeout/error/skip/aborted/interrupted/unknown/missing/conflicted are not decisive. Expected failures can be decisive raw failures, but cannot support criteria. Label provenance on this fraction. |
| Raw final pass fraction | Resolved final passed pairs / decisive pairs above. Explicitly a raw pass fraction, never execution completeness or coverage; unexpected/flaky passes remain labeled and can never inflate support. A single pass plus nine missing pairs gives 1/10 completeness and 1/1 raw pass fraction. |
| Candidate normal-pass criterion rollup | For each exact baseline criterion, show required pairs obtained through its M1 scenarios/M2 tests; all must be resolved normal-expectation passed without flakiness or runner issues/discrepancies. Require at least one mapped scenario/pair, no unbuilt/unplanned/unsupported/unresolved gap for that criterion. Report the pair sets and unmet reasons, not a business-coverage percentage. |
| Verified criterion support | Always empty in M3 v1. Candidate rollups are structural observations about declared assertions, not proof the business assertion is correct, adequate or executed honestly. Assertion byte ranges are locations, not runtime assertion evidence. |

All baseline criteria and requirements with no criteria remain visible. No finite design
obligation inventory or assertion-validation policy is manufactured from test counts.
No criterion is promoted because one of several scenarios/configurations passed.
Full-baseline scope is retained; selected subsets/manual campaigns are deferred contracts,
not a permission to reinterpret M1/M2's unbuilt blockers. Global discrepancies suppress
candidate positive rollups conservatively while leaving uncontested raw pair outcomes visible.
Results are keyed to their original digests and `m3-reconciliation-v1`; later package,
baseline, policy or approval revisions cannot relabel old evidence. Revoked historical
subjects remain inspectable, not eligible for new dispatch; M4 must separately revalidate.

## Framework-specific observation boundary

This assessment establishes representability and limitations, **not qualified support**.
Only the existing Playwright JSON reader is proposed for M3 implementation. pytest 8.4.x
and JUnit Jupiter 5.13.4 / Platform 1.13.4 below are documentation reference versions,
not installed/qualified ATS profiles. Playwright lock and inspected local reporter are
1.58.2; the package range `^1.58.2` alone is insufficient to pin future ingestion.

| Framework | Common mapping and native information retained | Versioned obligation / exact limitation |
| --- | --- | --- |
| Playwright Test 1.58.2 | Recursive suites/specs; test-level exactly one `ats.test_id` annotation description contains the canonical ATS UUID. Map `projectId` through binding, check `projectName` against manifest declaration and report config; check report root-relative spec path. Preserve native `expectedStatus`, test `status` aggregate, each `retry`, actual result status, errors and evidence pointers. `timedOut` -> timed_out; other actual statuses map directly. Aggregate expected/unexpected/flaky/skipped is not an actual result. | `spec.id` is only a native session identity, never an ATS ID. An annotation is an untrusted assertion; runtime result annotations cannot replace it and conflicting ATS annotations taint the pair. Bind exact config/lock/runtime bytes through package identity; JSON names do not prove execution used them. Require report `config.version=1.58.2`, `repeatEach=1`, configured retries<=9, no shard/filter/dependency-project execution or extra invocations. Config project set must match the complete binding. Unknown options affecting inventory are unsupported until qualified. JSON omits explicit repeat invocation indices and full process termination status; external termination claim remains necessary. |
| pytest 8.4.x (future Playwright/Python or Selenium/Python profile) | Preserve `nodeid`, full parameter invocation, `when=setup/call/teardown`, actual outcome and explicit xfail/xpass metadata/strictness; setup/teardown failures cannot be overwritten by a passing call. Collection/deselection errors remain run issues or missing E. | No native ATS identity, standard retry protocol or guaranteed unique cross-revision identity. A future versioned plugin/sidecar must bind explicit ATS IDs/config/parameter cases and every lifecycle report/retry plugin version. Nodeid/display text or JUnit XML alone is insufficient. No pytest adapter/plugin is implemented or authorized by M3. |
| JUnit Jupiter 5.13.4 / Platform 1.13.4 (future Selenium/Java profile) | Preserve engine `UniqueId`, container/test distinction, invocation identity and listener order. SUCCESSFUL -> passed; FAILED -> failed or error with retained phase; ABORTED -> aborted (not assertion failure); executionSkipped -> skipped. Container failure cannot fabricate child failures. | Display names and generic JUnit XML do not provide trusted ATS identity/retries. Dynamic/parameterized children need a finite predeclared ATS invocation mapping and qualified listener/profile; undeclared children stay foreign. Legacy XML and Open Test Reporting have different fidelity. Future adapter must pin engine/JDK/build/retry/listener versions; no Java adapter, XML parser or build invocation in M3. |

Native source fields not projected into the small vocabulary remain in the exact raw
document referenced by digest/pointer. Do not flatten away phases, container failures,
expectation strictness or dynamic invocation identity to claim interoperability.
The JSON serializer does not expose every CLI selection/dependency option. The required
execution-shape declaration cannot prove omitted options were unused; missing pairs and
foreign observations expose accounting gaps, while only future trusted worker/profile
validation can establish the actual invocation shape. M3 must report this limitation,
not claim detection of a deliberately hidden unsupported option.
Unsupported native statuses/schema/features return `UNSUPPORTED_PROFILE` or
`UNSUPPORTED_VERSION`; do not silently map them to unknown or use another adapter.
The synthetic contract can express the shared statuses; it does not prove adapters.

Evidence consulted 2026-11-04: official [Playwright TestCase](https://playwright.dev/docs/api/class-testcase)
distinguishes session IDs, expected status and flaky aggregate outcomes;
[TestResult](https://playwright.dev/docs/api/class-testresult) defines retry/actual statuses.
The exact [1.58.2 JSON reporter source](https://github.com/microsoft/playwright/blob/v1.58.2/packages/playwright/src/reporters/json.ts)
and local installed copy confirm nested suites, annotations, projects, retry arrays,
top-level errors and summary counts; neither exports an ATS attempt/package identity
or the full process termination status. [pytest 8.4 TestReport/hooks](https://docs.pytest.org/en/8.4.x/reference/reference.html#pytest.TestReport)
retain phase/outcome/nodeid. [JUnit status API](https://docs.junit.org/5.13.4/api/org.junit.platform.engine/org/junit/platform/engine/TestExecutionResult.Status.html)
and [reporting guide](https://docs.junit.org/5.13.4/user-guide/#junit-platform-reporting)
distinguish aborted/container outcomes and report formats. These are source/documentation
facts, not newly executed runner fixtures; future adapters need isolated verification.

## Bounds, provenance and deterministic errors

Each raw report, auxiliary evidence JSON, frozen subject and complete canonical output
is <=8 MiB; total auxiliary documents <=8 and aggregate raw report+auxiliary <=16 MiB.
M3 supports <=5,000 expected pairs, <=20,000 observations including rejected/duplicate
records, <=1,000 runner issues and <=20,000 discrepancies; retry index 0..9. Apply
depth<=32, nodes<=100000, ordinary text/key<=16384 characters, IDs/native IDs<=512,
pointer<=2048 and existing UUID/digest/key restrictions. Precheck bytes/depth before
JSON allocation; reject duplicate keys, BOM, invalid UTF-8/surrogates, nonfinite values,
coercions and extra M3 fields. Revalidate Python callers and all derived output bounds.
The aggregate raw-byte cap excludes the separately bounded M0/M1/M2 subject exports.

M2 can describe up to 320,000 pairs. M3 v1 intentionally rejects >5,000 with LIMIT_EXCEEDED
before result processing, without truncating or declaring the package invalid under M2.
Some otherwise valid inputs may exceed output/node/observation limits; fail explicitly.
No fixed peak-memory or performance claim follows from wire limits. Larger workloads,
streaming, sharding, multiple raw reports or phase composition need a scoped revision.

Input errors: `INVALID_INPUT, UNKNOWN_FIELD, UNSUPPORTED_VERSION, UNSUPPORTED_PROFILE,
LIMIT_EXCEEDED, INTEGRITY_ERROR, INVALID_REFERENCE, AUTHORITY_MISMATCH` with static
message and empty pointer (no credential-bearing exception strings). Existing M0/M1/M2
errors keep source/catalog identity through explicit translation; do not alter catalogs.
Well-formed but incomplete/conflicting evidence returns a reconciliation with discrepancies,
not a parser exception. A size violation cannot masquerade as an incomplete successful report.

Evidence is caller-owned exact bytes; M3 retains references, never opens attachment paths,
fetches URLs, extracts archives, prints errors/stdout/DOM, or embeds raw evidence in public
output. Resolve source pointers against supplied documents only. Verify attachment bodies
only if bounded schema permits their presence as inert raw JSON; no decoding/materialization
or trust claim. Evidence disappearance/tampering is an explicit integrity error. Digests
are integrity references, not redaction or source authentication; keep real evidence private.

Canonical M3 JSON: UTF-8, sorted keys, compact separators, no trailing newline/NaN.
Sort pair rows by `(test_id, configuration_key)`, retries numerically, discrepancies by
`(code, test_id or empty, configuration_key or empty, document_digest, pointer)` and ID
sets lexically. Preserve distinct duplicate evidence references. Define `input_digest`
as `sha256:` plus SHA-256 of canonical JSON with exactly these keys:
`schema_version:1, policy_version:"m3-reconciliation-v1", baseline_digest,
plan_digest, package_digest, batch, auxiliary_document_digests`.
`batch` is the validated ingress ObservationBatchV1 (before native-derived observations);
it already binds adapter/context/raw report/termination/provenance. Auxiliary documents
are supplied as a digest-to-exact-bytes map; verify every key and reject duplicate keys;
their digest list is sorted. This hash excludes the derived output and itself.
Exact replay gives identical bytes;
reordering native records changes raw digest/pointers, so only the semantic projection,
not the entire evidence-bearing export, must be invariant to such reordering.

## Offline acceptance matrix

Each row is a required family with boundary variants, not a promised test-method count.
All fixtures synthetic; independent expected sets/golden bytes must not be computed by
calling the implementation under test. No generated code, runner collection or browser.

| ID | Required evidence |
| --- | --- |
| M3-AC-01 | Real frozen M0/M1/M2 synthetic chain; exact noncartesian E and scenario/criterion joins; all M2 payload/identity invariants retained. |
| M3-AC-02 | Independent M3 canonical/context/input vectors; exact replay identical; native reorder preserves semantic outcome sets while changing evidence references. |
| M3-AC-03 | Changed helper/config/lock/spec byte changes package and correlation; logical test ID can stay same; old observations do not migrate. |
| M3-AC-04 | Foreign baseline/plan/project, tampered digests/payloads and invalid assertion/scenario links reject; typed original error provenance retained. |
| M3-AC-05 | Empty E is empty_inventory with N/A metrics; unbuilt/unused/unplanned/unsupported/unresolved/no-criterion gaps remain visible. |
| M3-AC-06 | Multiple tests/scenarios/configs per criterion require all exact pairs; no one-pass promotion or implicit config cross-product. |
| M3-AC-07 | Same test/config under different run/attempt/package remains separate; UUID types/bounds strict; comparison exposes reused-attempt different-input conflict. |
| M3-AC-08 | Historical revoked/superseded subject reconciles only its original revisions, without altering current eligibility or contacting authority stores. |
| M3-AC-09 | Synthetic/untrusted labels persist through export; forged trusted-worker/approval/permission fields reject; valid all-pass never grants execution. |
| M3-AC-10 | Every common outcome and unknown expectation preserved; unknown native enum rejects instead of coerced unknown. |
| M3-AC-11 | Expected failure, expected skip and unexpected pass retain raw/expectation distinction and contribute zero verified support. |
| M3-AC-12 | Setup/teardown/collection/container issues retained; passing test observation cannot erase them; unsupported phase composition explicit. |
| M3-AC-13 | Normal raw pass/fail versus timeout/error/aborted/interrupted/unknown receive distinct final/count treatment. |
| M3-AC-14 | Deep nested suite fixtures and duplicate display titles reconcile by ATS UUID/config; titles/code substrings never used to join. |
| M3-AC-15 | Exactly one ATS annotation; missing/repeated/conflicting/runtime replacement annotations and incorrect spec path remain explicit. |
| M3-AC-16 | Native project IDs bind one-to-one to exact configurations; duplicate names alone cannot match; foreign/ambiguous project bindings reject. |
| M3-AC-17 | Native session IDs/summary outcomes do not become ATS identity or test pass; report errors/aggregate mismatches preserved. |
| M3-AC-18 | Unknown valid test UUID and config keys never enter E/numerators; bounded source references remain inspectable. |
| M3-AC-19 | Known test with undeclared config is FOREIGN_PAIR; cross-package/cross-attempt explicit mismatches reject. |
| M3-AC-20 | Same pair/retry duplicated identically is flagged, not silently deduplicated; semantic outcome does not depend on row order. |
| M3-AC-21 | Contradictory pair/retry/expectation and native ID collisions taint affected pairs, preserve both references, suppress positive rollups. |
| M3-AC-22 | Empty results array, completely missing pair, explicit skipped and absent/truncated document are four distinct outcomes. |
| M3-AC-23 | Retry 0 failed then 1 passed -> flaky final pass, two retained attempts, one pair; never two numerator increments. |
| M3-AC-24 | Retry gaps, duplicate indices, negative/bool/oversized indices and invalid retry-after-pass/xfail chains handled as specified. |
| M3-AC-25 | Unknown termination retains individual observations but no final; explicit completed/interrupted/infra-failed claims remain distinguishable. |
| M3-AC-26 | Exit-zero contradictions, ordinary failed-test nonzero exit, top-level runner failure and all-pass unexplained nonzero exit handled distinctly. |
| M3-AC-27 | One pass/nine missing -> completeness 1/10 and raw pass fraction 1/1, never 100% executed; all N/A denominators explicit. |
| M3-AC-28 | Full-baseline unsupported/no-criterion gaps visible beside candidates; foreign/duplicate/xfail/skip/flaky observations cannot inflate support. |
| M3-AC-29 | pytest-shaped synthetic semantic vectors retain phases/parameter/xfail/xpass/strictness limitations without claiming a working pytest adapter. |
| M3-AC-30 | JUnit-shaped synthetic vectors preserve container/test, aborted/skip and dynamic-child limitations; XML/display names cannot establish identity. |
| M3-AC-31 | Unsupported pytest/JUnit/raw XML inputs do not fall back to Playwright; no plugin/collection/build/import effects. |
| M3-AC-32 | Pinned 1.58.2 shapes only; other versions, repeatEach>1, shard/filter/dependency/extra invocations and unsupported schema/features fail closed. |
| M3-AC-33 | Forged caller binding demonstrates hashes/annotations cannot authenticate origin; output explicitly untrusted, closure unverified and verified support empty. |
| M3-AC-34 | Every exact/one-over byte/node/depth/text/pair/record/output bound, duplicate JSON key, malformed UTF-8, NaN, bool coercion and unknown field; malicious attachments never opened/executed. |
| M3-AC-35 | Pointer/hash tampering/missing auxiliary bytes reject; exact provenance and historical policy retained; no raw secret/error/DOM contents in safe output. |
| M3-AC-36 | Unchanged full 157-test M0-M2-R baseline plus new families pass offline; approved golden bytes/false fields/decision statuses unchanged; no legacy source effects or authority writes. |

## Proposed modules and implementation sequence

Proposed new files only: `app/result_contracts.py` (strict records/canonical/errors),
`app/core/playwright_results.py` (pinned data-only reader),
`app/core/result_reconciliation.py` (pure validation, sets/statuses/metrics),
`tests/test_m3_results.py`, `tests/test_m3_result_boundaries.py`, and synthetic
`tests/fixtures/results/` JSON. No new dependencies, abstract adapter framework, CLI,
database, registration plugin or changes to existing source/tests are required.

Proposed public seam: `reconcile_results(baseline_bytes, plan_bytes, package_bytes,
batch_bytes, raw_report_bytes, auxiliary_documents) -> ReconciliationV1`; it revalidates
all inputs, never reads files/network/stores, and exposes a separate canonical export
function. The synthetic adapter validates declared observations against source pointers;
the Playwright adapter derives observations from raw report, rejecting caller overrides
of parsed statuses/identity: ingress batch observations/runner_issues must be empty for
the Playwright adapter. Synthetic ingress instead supplies observations that must exactly
match the pointed-to fixture fields. Both compare the raw digest to the binding. Synthetic raw
JSON carries explicit fixture observations, not forged native Playwright claims.

After explicit approval: (1) independent identity/golden/error fixtures; (2) strict records
and E derivation; (3) pinned recursive reader and discrepancies; (4) retry/finality/metric
rules and synthetic framework limitations; (5) full offline regressions, security/diff
review and a dated M3 verification record with actual commands/failures/limits. Stop
after that approved scope; local commits and publication need their own authorization.

## Architecture fitness, risks and approval gate

Traceability uses existing [ATS-FIT v1](ARCHITECTURE.md#versioned-architecture-fitness-and-assurance-matrix)
and CAP IDs; it does not declare whole CAP workstreams satisfied.

| Gates / owner | M3 scoped evidence / missing proof / deliberate deferral |
| --- | --- |
| FIT-01/02/07, M3 | AC-01..08/14..24/32..36 -> exact chain, unchanged V1 and negative parsing/set tests. CAP-COVERAGE.A1 structural subset and CAP-FRAMEWORK.A3 shared accounting only; full adequacy/design/profile acceptance deferred. |
| FIT-06/08, M3 then M4/M5 | AC-09/12/25..26/31/33..36 -> forged evidence, pure real-contract integration and no effects. CAP-EXEC.A1/A2 actual isolation/authorization and trusted collection still unproved. |
| FIT-11, M4/M5/OBS/RECOVERY | AC-07..09/23..26/35 retain attempt/gap/retry/provenance vocabulary for CAP-OBS.A1/A2/A3 and RECOVERY.A1/A2; no durable reservations, usage/cost accounting, cancellation or external recovery claim. |
| FIT-13, documentation owner | Current source/reference/link/ID/scope review below; implementation must add dated evidence and actual AC traceability rather than relabel this proposal verified. |
| FIT-03/04/05, independent reviewer / harness | Independent code review, clean install and maintained lint/type/CI remain open; self-review/offline prior tests cannot satisfy them. |
| FIT-09/10/12/14, existing workstream owners | Model quality, defect detection, portability and professional UX are out of M3; CAP-EVAL/LAB/PORT/HITL and SC-01 obligations preserved, no claims made. |

Principal blockers to real execution remain M4 durable issued attempts/admission/revocation
linearization, M5 isolation and authenticated bounded worker evidence, exact qualified
profile/environment and reviewed assertion/coverage policy. A JSON parser cannot prove
honest assertion execution. Partial/retried setup errors may remain causal unknowns.
The 5,000-pair bound, single-report/no-shard/no-phase-composition profile is deliberately
limited; expanding it needs evidence and an additive/versioned decision. A custom reporter
is reconsidered only if the existing JSON cannot carry necessary identity/finality safely.

Implementation approval checklist (agreed under C26; verification is a separate gate):

- [x] Agree M3-SPEC-2026-11-04-v1, M3-D01..10 and M3-AC-01..36, including conservative finality/support rules and the 5,000-pair limit.
- [x] Approve only the proposed offline modules/tests and pinned existing Playwright reader; no pytest/JUnit adapters, runner integration, CLI or database.
- [x] Accept caller-declared provenance limitations, closure unverified, execution false and no verified criterion support; M0-M2-R unchanged.
- [x] Authorize offline implementation/regressions explicitly; C26 also permits a reviewed local M3 commit after verification. No provider/target/generated execution, install, push or deployment implied.

## Public repository safety inventory and specification verification

This section records the preceding **C25 specification-only** review. Its old stop
point was satisfied by C26 approval; it is not the current handoff. Implementation and
current verification evidence belong to [M3_VERIFICATION](M3_VERIFICATION.md).

Read-only inventory at the starting commit: 103 tracked paths, 11 commits reachable from
all local refs, 161 distinct reachable blobs, all regular file modes. Every reachable
tree's paths and every blob's bytes were inspected within a 32 MiB/blob bound; no blob
was skipped. The two tracked historical Word documents' XML was inspected with bounded
ZIP expansion, without execution or extraction to disk. No runtime databases, user-input
directories, browser sessions, generated execution artifacts, private keys, recognized
provider/GitHub/AWS/Google tokens, JWTs or credential-bearing URLs were found by the
path/signature checks. No confirmed live secret was identified.

Eight assignment-pattern candidates across historical blobs were triaged: README example
password/API-key entries (lines 1097/1101 in two revisions), resource.example.json's demo
password, API-key placeholder and explanatory `_comment_api_key` (12/21/22), and a synthetic
rejection sentinel in tests/test_m0_acceptance.py (135). Values were not printed. Example
credentials are publicly visible; whether anybody reused them is unknown. If any example
has been used as a real credential, revoke/rotate it at its authority before cleanup.
No live credential validation was attempted. Historical tracked docs remain public.

This is a heuristic scan of locally reachable Git objects with live main hash comparison,
not a guarantee over deleted/unreachable objects, remote-only refs, PRs, forks, caches,
LFS servers or arbitrary encoded secrets. It makes no claim that untracked local runtime
data are safe to publish. If a real exposure is later confirmed, contain/revoke first,
then separately approve repository/provider cleanup; no visibility/history changes here.

Specification verification: targeted source/contract inspection and official references
only; no M3 implementation, application/test changes, suite run, generated execution,
install, provider call, commit, push or deployment. Final document/link/ID/diff checks
validated 33 Markdown files, 713 local links and 313 anchors without errors. All prior
stable IDs are retained repository-wide; 20 protected authority documents (M0-M2-R,
CAP, ADR, architecture and findings) and 71 tracked non-documentation files remain
byte-identical. Diff whitespace and changed-document secret-signature checks passed.
The original stop point was the implementation approval gate; C26 subsequently supplied
that approval. [NEXT_STEPS](NEXT_STEPS.md) owns the current scope and stop point.
