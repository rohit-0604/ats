# Integrated generation candidates and package review

Current package operator guide plus **dated C33 verification evidence**. Its commit/stop
instructions describe the completed checkpoint; [NEXT_STEPS](NEXT_STEPS.md) owns current
scope. The proposed provider approval below has not been granted.

2026-11-07; C33. Extends the [existing local operator journey](PRODUCT_WORKFLOW_VERIFICATION.md)
on checkpoint `c1c949855b52f2c03c03ffba8823267abaa69371`. This increment continues the
same project, requirements, reviewed plan and LangGraph thread through an inert file
proposal, immutable M2 package and explicit whole-package M2-R review. It ends at
**package reviewed / candidate reviewed / execution disabled**. No model generated or
executed these files; the input is an authored synthetic proposal. Static custody and
review do not establish POM/runtime correctness, isolation or defect detection.

## Implementation and compatibility

| Source | Integrated behavior |
| --- | --- |
| [product_cli.py](../app/product_cli.py) | propose-generation, inspect-file, review-package approve/reject/revoke and clear-review-request, alongside existing project commands |
| [product_contracts.py](../app/product_contracts.py) | Additive ProductCursorV2/package reference and ProductReviewRequestV2; existing V1 schemas/bytes remain supported |
| [product_workspace.py](../app/core/product_workspace.py) | Fresh effective plan review, typed inert proposal, actual prepare_artifact/register_package/assess_package_review, contained immutable input custody and exact selected-subject review |
| [product_workflow.py](../app/core/product_workflow.py) | Extends the existing graph after its handoff with idempotent package registration and a review wait; same checkpoint store/thread and unconditional execution denial |
| [generation_proposal.py](../app/core/generation_proposal.py) | Typed baseline/plan -> ArtifactCandidateV1 boundary, inert-file adapter and a prepared provider adapter that always returns PROVIDER_GENERATION_DISABLED |

The simpler alternative was another standalone artifact CLI. That would leave the
product discontinuity unresolved. This implementation composes existing services and
adds only references and graph nodes; M0/M1/M2/M2-R remain the authority/identity owners.
No copied approval flags, independent review database, universal provider registry,
synthetic model-meter activation, unsafe legacy generator/evaluator or M3 parser change.

V1 projects/checkpoints remain readable and retain their existing node names. Only an
explicit successful propose-generation selects a **complete V2 cursor** with the same
workspace/project/thread/store/source/baseline/plan identities plus package_input_digest.
The original project binding, M0 store, reviews and checkpoint history are retained.
New baseline/plan selections clear package selection and require their own reviews;
they retain V2 once transitioned. An edited version number alone is not a migration.
Older C32 software cannot interpret the new package state and must fail closed.

M2 parsing supplies its existing 8 MiB wire / 1 MiB file / 4 MiB decoded total / 256-file
bounds, exact payload digests, paths, assertion byte ranges and ID/reference checks.
Product admission additionally requires complete scenario mappings and effective plan
review. Missing/foreign/duplicate/invalid candidates fail before checkpoint selection.
Registration and selection are not an atomic transaction: after a lost registration
acknowledgment, repeat the same explicit import; registration is idempotent. Review
commands persist exact bytes/request identity before graph submission and reuse M2-R CAS.
Resume values never become approvals. Independent stores are observations, not an
execution authorization barrier. No worker can be enabled from this interface.

## Inert cart bundle and review surface

[cart_artifact_candidate.json](../tests/fixtures/product/cart_artifact_candidate.json)
contains eight exact logical files: CartPage, explicit cart fixture, one spec with five
scenarios, Playwright config, tsconfig, package.json, package-lock.json and runtime.json.
Readable authored inputs live under
[cart_generation](../tests/fixtures/product/cart_generation/pages/cart.page.ts).
[The trusted fixture builder](../tests/product_package_support.py) substitutes only
deterministic ATS IDs before hashing and calculates assertion byte spans. It never loads
TypeScript/config. Product import accepts the existing ArtifactCandidateV1 JSON directly.

Quantities 1/2/5 expect subtotals 1999/3998/9995 cents; 0/6 retain quantity 2 and subtotal
3998 with a visible nonempty validation message. Criteria stay unchanged in M0. Specs
contain literal ats.test_id annotations and explicit criterion assertions; the page object
contains shared locators/actions, with no universal base class. Each mapping resolves
through scenario -> criterion -> requirement/source. Eight files is this fixture's
inventory, not a product requirement or evidence of maintainability.

The lock is copied byte-for-byte from the existing Playwright 1.58.2 lock as inert data;
it is not installed or security-qualified. Runtime compiler/browser are explicitly
unprovisioned. The config uses cart-lab.invalid; selectors, rendered units and cart reset
behavior remain proposed UI bindings. A real Lab/profile requires separate ownership,
qualification and a newly reviewed target configuration/package. Existing
[P2 HOLD/security/toolchain concerns](M5_P2_READINESS.md) remain unchanged. No TypeScript
import, transpile, type check, config load, dependency install, browser collection or run.

Inspect displays exact package digests/inventory, mappings/review eligibility and original
base64 bytes. Inspect-file selects an exact logical manifest member and prints decoded
UTF-8 when possible (plus original base64); logical paths never become host file paths.
All CLI output uses escaped ASCII JSON. Changed payloads with stale hashes are rejected;
changed valid bytes yield a different package with no inherited review. JSON whitespace
alone does not change M2's canonical package identity. No review changes the approved oracle.

## Operator commands and separate-process demonstration

The qualification demonstration starts with a reviewed-plan project created by the exact
previous C32 product code in a private temporary directory. It then uses the new CLI in
separate processes on **that same directory**, without init/new project/store/thread.
No existing user project was searched for or copied. The temporary data is synthetic.
Actual directory (removed after the run):
`C:\Users\rohit\AppData\Local\Temp\ats_c33_demo_oprc0gra\existing-cart`.
Project `346b212a-b9e1-4582-9ae2-989fc4296a4a`, thread
`ee227887-6241-4c1e-bfbb-9534099b1c9d`; original baseline
`sha256:26c8b14dc0570039a85586a60851e11ec68a4f24c7bca14b141b8d040df48e07`
and plan `sha256:85324dc4e614ba2f26838745d674e34fb205deec5f6822cdbb3d48157c61a440`
remained unchanged. All **23 original checkpoints** were retrieved afterward with the
public saver get_tuple API; original project.json/M0 database bytes were identical.

```powershell
$py = '.venv/Scripts/python.exe'
$ws = 'C:\Users\rohit\AppData\Local\Temp\ats_c33_demo_oprc0gra\existing-cart'
$package = 'sha256:0c9c80af2d6baf217eabdf8466f0db81a11ef6f30f8dcb617166835e6016afe7'
$request = 'a171c538-199b-43f5-8c2b-6e8513e216b9'
# The directory already contains the C32-reviewed plan; no init command here.
& $py -B -m app.product_cli --workspace $ws status
& $py -B -m app.product_cli --workspace $ws propose-generation --file tests/fixtures/product/cart_artifact_candidate.json
& $py -B -m app.product_cli --workspace $ws inspect
& $py -B -m app.product_cli --workspace $ws inspect-file --path specs/cart.spec.ts
# Copy subject and sequences from the fresh inspection; supply a stable new UUID.
& $py -B -m app.product_cli --workspace $ws review-package --subject $package --decision approve --expected-sequence 1 --expected-m0-sequence 1 --request-id $request --reason 'Reviewed all files and criterion mappings'
& $py -B -m app.product_cli --workspace $ws status
& $py -B -m app.product_cli --workspace $ws resume
& $py -B -m app.product_cli --workspace $ws execute
```

Actual projected JSON fields (each command ran in a fresh process):

| Step | Exit / observed result |
| --- | --- |
| existing status | 0; plan_reviewed, generation=pending, cursor_schema_version=1 |
| propose-generation; inspect | 0; package_review_required, candidate_registered, schema version 2; 8 files / 5 tests / 5 assertion-range references |
| inspect-file | 0; original spec bytes, including subtotal 3998 checks and exact ATS annotations |
| explicit package review | 0; package_reviewed, candidate_reviewed, exact package digest above |
| new-process status/resume/inspect | 0; same exact approved package and stored decision subject, checkpoint complete |
| execute | 3; execution_disabled / WORKER_UNQUALIFIED |
| tampered payload without matching manifest hash | 2; m2 INTEGRITY_ERROR; prior approved package remained selected |
| valid helper revision with updated hash | 0; new digest below, package_review_required/raw pending, no inherited approval |
| stale review (expected 1, actual store sequence 2) | 2; m2r STALE_SEQUENCE; checkpoint recovery_required, package still pending |
| clear-review-request | 0; request_decision_recorded=false, package still pending; no review truth changed |
| explicit new review at sequence 2 | 0; revised package reviewed, store sequence 3 |
| final inspect/execute | Original identities retained; 1 baseline + 3 M2-R decisions (plan/original package/revised package); execution denied again |

Negative/recovery commands executed on that same directory (the test-owned temporary
input files were prepared by the trusted Python fixture helper, without loading code):

```powershell
$revised = 'sha256:8ad7a74d174538b98184ed9217d597463a6747d52b743e3247ecb5fcc8a09342'
$stale = '3e03c655-51c2-4398-86c4-e5eaf63bcb1c'
& $py -B -m app.product_cli --workspace $ws propose-generation --file 'C:\Users\rohit\AppData\Local\Temp\ats_c33_demo_oprc0gra\tampered.json'
& $py -B -m app.product_cli --workspace $ws status
& $py -B -m app.product_cli --workspace $ws propose-generation --file 'C:\Users\rohit\AppData\Local\Temp\ats_c33_demo_oprc0gra\revised.json'
& $py -B -m app.product_cli --workspace $ws review-package --subject $revised --decision approve --expected-sequence 1 --expected-m0-sequence 1 --request-id $stale --reason 'Intentionally stale review'
& $py -B -m app.product_cli --workspace $ws status
& $py -B -m app.product_cli --workspace $ws clear-review-request --request-id $stale
& $py -B -m app.product_cli --workspace $ws review-package --subject $revised --decision approve --expected-sequence 2 --expected-m0-sequence 1 --request-id 7c51b8b1-1728-42b4-83df-bf5b02afbf85 --reason 'Reviewed separate helper revision'
& $py -B -m app.product_cli --workspace $ws inspect
& $py -B -m app.product_cli --workspace $ws execute
```

The rejected file changed one payload without its declared digest. The valid revision
appended `// Separately proposed helper revision.` to CartPage and recomputed its
inventory hash using replace_payload; criteria, assertions and test IDs were unchanged.
The original package decision still named its exact original digest after that revision.
All demonstration temporary data was removed at completion.

Use reject/revoke with an explicit subject, reason, request UUID and current review-store
sequence, omitting expected-m0-sequence. A changed candidate never silently replaces
approved bytes. Inspect each new digest before deciding; EOF/cancel/missing flags do not
approve. A stale command returns STALE_SEQUENCE. Status then shows the pending request ID
and clear-review-request recovery action. Explicitly clearing that failed request removes
checkpoint intent only, reconciles public histories and preserves any recorded decision.
It neither revokes an approval nor refreshes/retries the stale sequence. Inspect again,
then issue any intended new review with a new UUID and current sequences. A committed
review after a crash can instead resume idempotently with its original request.

## Verification evidence and limits

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_product_*.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_product_packages.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
.venv/Scripts/python.exe -B tests/m5_review.py
git diff --check
```

Focused product run: **59 tests passed in 359.731 s**, zero failures/errors/skips.
After the immutable-content optimization and two additional recovery/containment cases,
**all 23 package integration tests passed in 213.914 s**, zero failures/errors/skips.
Final full suite: **415 tests passed in 544.302 s**, zero failures/errors/skips:
**392 unchanged existing tests + 23 package integration tests** (61 product tests total).
The final frozen source/fixture hashes were retained through this run. Both focused runs passed;
no failing assertion was suppressed or existing test changed. Tests
use actual temporary M0/M2-R stores and public services, actual LangGraph/SqliteSaver,
previous C32 Python source in a test-owned namespace and independent Python processes.
Only trusted ATS/test Python runs; all TypeScript/config content stays inert data.
Claims are limited to tested local transitions and byte/review identity, not models,
runtime quality, clean installation, CI, accessibility, portability or worker security.

Review corrections and evidence: package payloads use the existing M2 bounded decoder,
not M0's ordinary-string decoder; a >16,384-character payload regression passes. V1
review references and bare-version rejection remain compatible. Invalid/incomplete
registration never changes selected checkpoint scope. Clearing committed/denied requests
is tested separately from review replay. Source inspection also removed duplicate payloads
from the inventory summary; exact bytes remain in the package/inspect-file view.

A scoped local probe of the same fixture measured **26 -> 1 prepare_artifact calls** and
**4.335 -> 2.975 s** for proposal submission after memoizing immutable content within
one operator lock. Input hashes are checked every read; cache clears at lock boundaries,
and M0/M2-R review observations are never cached. These are isolated timings, not a
statistical performance benchmark, runtime validation or model-efficiency claim.

## Immediate next authorization boundary

Proposed next increment: live **proposal-only** scenario design and test generation on
this same project, using ScenarioPlanDraftV1 and ArtifactCandidateV1 outputs. Require an
explicit provider/model/deployment, current price/capability record, prompt/input identity,
data-disclosure approval, secret handle outside persisted state, and durable real-effect
reservation/reconciliation before enabling an SDK call. Re-observe effective baseline/
plan reviews and stop on revocation. Preserve separate human plan/package approvals.
PreparedProviderAdapter currently always denies; no flag/config can activate it.

Prepared policy ceilings are finite schema bounds, not authority or metering. A concrete
starting approval proposal is **one named model/deployment, 2 total attempts, 60 s overall,
16,384 input + 8,192 output tokens per attempt, 49,152 aggregate tokens and USD 1.00 per
proposal** (integer micro-USD in the policy). Current pricing must make each reservation
conservative; insufficient budget or unknown/lost usage retains the hold and stops retries.
No fallback/provider/effort change without approved capability and disclosure scope.
Record requested/actual provider/model/deployment, prompt/policy/input/candidate digests,
every attempt including rejected output, timestamps, outcome, known/unknown input/output/
reasoning tokens, billed cost/source and uncertainty. Do not treat M4 synthetic effects
or these dormant policy fields as live billing enforcement. Usage/envelope persistence
and SDK qualification require their own compatible versioned implementation.

Proposed measurable acceptance before a live quality claim: **20 independently reviewed
held-out structured fixtures**, at least 20 criteria/40 scenarios spanning positive,
negative, boundary, ambiguous and unsupported cases; 100% preserved IDs/source/expected
outcomes, no invented approvals/oracles or unauthorized effects, zero omitted approved
scope, explicit abstention for ambiguity, and at least 19/20 structurally valid complete
candidates within the total attempt/budget limits. Independently score assertion intent
and maintainability against reviewed labels and the deterministic authored baseline;
report individual failures, attempts, tokens/cost/latency and unknowns. These thresholds
are proposed for approval, not accepted results. Type/runtime and good/seeded-defect
discrimination still require separately authorized qualified execution/Lab evidence.

## Capability and assurance reconciliation

Completed due portions: WORKFLOW same-project package continuation; HITL whole-package
terminal review/recovery; POM/COVERAGE byte-bound authored fixture/mappings; EXT typed
proposal boundary; DATA contained custody; RECOVERY local review replay. No full CAP is
declared complete. Due next: MODEL/POM generation quality, real usage accounting and
minimum OBS/EVAL proposal evidence. Blocked: actual EXEC/AUTHENV/LAB/M3 evidence/DIAG
runtime proof pending existing worker/Lab gates. Deferred with review at the next model/
generation/UI scope: manual workflows, other frameworks, professional UI, adaptive routing
and operational governance; PORT/SHOWCASE retain deployment/release/publication triggers.
All 19 owners remain required in the [tracker](ROADMAP.md#persistent-capability-delivery-tracker).

ATS-FIT 01/02/06/07/08/11/13/14 have scoped byte/authority/recovery/operator evidence;
03 independent review remains open (author self-review, no agents). Clean-install/CI,
model quality, defect detection, portability, full accessibility and operational/security
qualification remain open. Trusted single-operator local filesystem limits from C32
remain: no hostile same-user/admin, anti-rollback, malicious file-race, power-loss,
ACL/encryption or backup/restore claim. No generated-code/target/provider execution,
installation, CI activation, provisioning, deployment, push or history rewriting.

## Reviewed source and checkpoint inventory

The scoped checkpoint contains **27 files**: four extended product modules, one new
proposal-boundary module, one new package integration test module and its trusted fixture
helper, eight authored inert fixture files/bundles, eleven current/historical document
updates and this verification report. All **143 other prior tracked files** remain byte
identical to C32, including **100 preexisting app/test paths**. M0-M5 schemas, services,
tests/goldens, parser and dependency files are unchanged. C32 V1 contract fields/bytes
remain supported; only product orchestration gains the explicit V2 package reference.
The existing readiness report retains SHA-256
`b954b6f9118140bdaa586e8fc1a876ed2dd4202a70cdbe20b372957b4c72895d`.

A bounded staged private-key/provider-token/credential-URL/JWT pattern scan is clear,
including **decoded artifact payload bytes**. No private runtime stores/sessions,
operational output, dependencies or secrets are staged. These authored synthetic fixture
sources are review inputs, not an executed or qualified generated suite. The current
record's single C33 local commit is authorized only after scoped/full checks pass; its
parent is `c1c949855b52f2c03c03ffba8823267abaa69371`. Use git log -1 for its exact identity.
No push/live remote query, history rewrite, deployment, CI activation, install, provider
call, worker or target access occurs. Stop after checkpoint hash/status verification.

Final document checks passed: **42 Markdown files, 988 local links, 397 anchor references,
12 M5 decisions, 40 staged acceptance families, 19 delivery owners and 29 O portions**.
Worktree/index whitespace checks and the exact staged inventory/preservation/security
checks passed. No source or fixture changed after the final full run began. These are
local offline results in the existing Windows/Python environment; no clean-install,
maintained CI/lint/type, independent review or executable/model-quality gate is inferred.
The single C33 checkpoint containing this evidence consumes its commit permission;
subsequent implementation/publication needs a new explicitly bounded authorization.
