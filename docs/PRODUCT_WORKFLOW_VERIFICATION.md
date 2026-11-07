# First integrated product workflow - verification and operator guide

Historical C32 record. [C33 package continuation](PRODUCT_PACKAGE_VERIFICATION.md) owns
current package commands/results and supersedes this record's next-increment boundary.

2026-11-07; C32. Implements the approved first task in the
[integration plan](PRODUCT_INTEGRATION_PLAN.md#first-implementation-task-local-intake-to-approved-plan-journey).
This is a functioning local terminal journey across M0/M1/M2-R and LangGraph. It ends
at **plan reviewed / generation pending / execution disabled**. Scenario input is an
operator/fixture candidate; no autonomous design, generation or executable readiness claim.

## Implemented path and authority

| Module | Behavior |
| --- | --- |
| [product_cli.py](../app/product_cli.py) | Explicit workspace, project initialization, structured import/child revision, inspect, baseline/whole-plan review, scenario submission, status/resume/checkpoint list; execute returns exit 3 and WORKER_UNQUALIFIED |
| [product_contracts.py](../app/product_contracts.py) | Strict V1 local identity binding, reference-only cursor and persisted review-command reference; no copied approval state |
| [product_workspace.py](../app/core/product_workspace.py) | Bounded immutable JSON inputs, fixed contained paths, local file/store/project identity checks, OS-released single-writer lock and thin public M0/M1/M2-R calls |
| [product_workflow.py](../app/core/product_workflow.py) | Fixed StateGraph: intake -> idempotent explicit review command -> baseline wait -> scenario registration -> plan wait -> generation handoff; real public SqliteSaver/interrupt/Command APIs |

The simpler alternative was a CLI calling services with no graph. It would not meet
the approved restart/orchestration requirement. This flow retains LangGraph without a
planner, new effect ledger or second workflow framework. Existing M0/M1/M2-R contracts,
all M0-M5 source/tests/goldens and the unsafe legacy runtime are unchanged.

Only explicit review commands obtain local reviewer contexts. Source/imported flags,
proposal text, cursor contents and interrupt responses cannot grant approval. Each review
requires the displayed subject, expected sequence, reason and operator-supplied UUID.
Plan approval additionally requires the observed M0 sequence. Exact command bytes and a
request reference are persisted before graph submission; replay uses that same request
and the stores' original idempotency/CAS rules. It never refreshes expected sequences.

Immutable baseline/plan registration is validated before changing selected checkpoint
references and repeated idempotently inside graph nodes. A crash before first checkpoint
publication can leave an unselected registered candidate: repeat the exact explicit import
or submission. A crash after a review commit but before checkpoint acknowledgment resumes
the same request once. Wait nodes contain no approval effects; resume data is only a wake-up.
Status re-observes real reviews even after the graph has ended, so revocation/supersession
cannot inherit generation readiness. Changed selected plans require their own whole review.

## Actual CLI demonstration

Executed each command in a fresh Python process, using a fresh temporary directory
`C:\Users\rohit\AppData\Local\Temp\ats_operator_final_5wncm3nh\cart` (removed afterward).
The commands below use variables for the exact repeated executable/path/digests. The
four JSON files in [fixtures/product](../tests/fixtures/product/cart_source.json) are
inert synthetic owned-cart proposals, with no Lab, payment, account or target access.

```powershell
$py = '.venv/Scripts/python.exe'
$ws = 'C:\Users\rohit\AppData\Local\Temp\ats_operator_final_5wncm3nh\cart'
$baseline = 'sha256:26c8b14dc0570039a85586a60851e11ec68a4f24c7bca14b141b8d040df48e07'
$plan = 'sha256:85324dc4e614ba2f26838745d674e34fb205deec5f6822cdbb3d48157c61a440'
& $py -B -m app.product_cli --workspace $ws init --reviewer 'Cart demonstration operator' --project-id 346b212a-b9e1-4582-9ae2-989fc4296a4a
& $py -B -m app.product_cli --workspace $ws import-requirements --source tests/fixtures/product/cart_source.json --draft tests/fixtures/product/cart_baseline_draft.json
& $py -B -m app.product_cli --workspace $ws inspect
& $py -B -m app.product_cli --workspace $ws review-baseline --subject $baseline --decision approve --expected-sequence 0 --request-id af261695-ce56-4917-b08b-1578ce929137 --reason 'Reviewed exact source and both criteria'
& $py -B -m app.product_cli --workspace $ws submit-scenarios --file tests/fixtures/product/cart_plan_proposal.json
& $py -B -m app.product_cli --workspace $ws review-plan --subject $plan --decision approve --expected-sequence 0 --expected-m0-sequence 1 --request-id 5d36eb08-826e-4fda-b21d-90d87025176b --reason 'Reviewed all five scenario mappings'
& $py -B -m app.product_cli --workspace $ws status
& $py -B -m app.product_cli --workspace $ws resume
& $py -B -m app.product_cli --workspace $ws inspect
& $py -B -m app.product_cli --workspace $ws review-baseline --subject $baseline --decision approve --expected-sequence 0 --request-id 92826a10-fbe8-4918-a425-e27a2d8f488a --reason 'Intentionally stale review for denial demonstration'
& $py -B -m app.product_cli --workspace $ws execute
& $py -B -m app.product_cli --workspace $ws status
```

Actual output fields below are projections of the CLI's full JSON, not substituted
service mocks. Each successful command exited 0. Inspect also displayed original source,
both exact criteria/provenance, all five scenario mappings and public store histories.

| Command | Observed output |
| --- | --- |
| init | stage=requirements_pending, checkpoint_state=not_started |
| import; inspect | stage=baseline_review_required, inspect checkpoint_state=waiting |
| review-baseline | stage=scenarios_required |
| submit-scenarios | stage=plan_review_required |
| review-plan | stage=plan_reviewed, generation=pending, execution=disabled |
| new-process status; resume; inspect | Same exact baseline/plan digests; status checkpoint_state=complete |
| stored-record check | 1 baseline decision, 1 plan decision, 5 scenarios; both decision subjects equal displayed digests |
| intentionally stale baseline review | exit 2; `{"error":{"code":"STALE_SEQUENCE","message":"Stale sequence","pointer":""}}` |
| execute | exit 3; outcome=execution_disabled, code=WORKER_UNQUALIFIED |
| final status | Authority still plan_reviewed, generation pending; checkpoint_state=recovery_required for the denied stale command; execution disabled |

For a new real local project, choose an operator-controlled directory outside Git and
use `init --reviewer LABEL` (a UUID is generated unless supplied). Prepare exact
BaselineDraftV1/ScenarioPlanDraftV1 JSON with that project and displayed baseline digest;
the fixture project ID and scenario IDs are intentionally fixed demonstration inputs.
Every document evidence entry must hash the exact supplied structured source bytes.
No semantic extraction is inferred. Child criterion edits use import-requirements with
parent_digest equal to M0's displayed head_digest (the latest approved baseline),
retaining all selected candidate IDs/source records. Before any approval, a corrected
root has parent_digest=null; rejected roots/children remain immutable and inspectable.
A rejected candidate never becomes an approved parent merely by being selected.
This first surface supports one structured source document, not multi-document ingestion.

Inspect before review; choose a new request UUID for a new command and reuse it unchanged
for recovery. `reject` and `revoke` use the same explicit flags (`--expected-m0-sequence`
must be omitted for plan rejection/revocation). No prompt/default/timeout supplies approval.
EOF, missing arguments or cancellation before submission leave authority unchanged.
Cancellation after a commit cannot undo it: inspect/reconcile the durable decision.
After a stale command, inspect fresh authority and explicitly submit the intended next
candidate/review with its proper sequence/new UUID. Resume never repairs stale intent.
`list` shows up to 100 checkpoint records for this bound thread via the public saver API.

## Verification evidence

Environment: existing Windows Python **3.11.9 x64**, LangGraph **1.1.1**, checkpoint
**4.0.1**, checkpoint-sqlite **3.0.3**, Pydantic **2.12.5**, existing LangSmith
**0.7.16**; no installations. Its installed public tracing_context API is explicitly
disabled around the local graph, with empty callbacks, so ambient cloud-tracing flags
do not export product data. The positive ambient-flags test observes zero client calls.

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_product_*.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
.venv/Scripts/python.exe -B tests/m5_review.py
git diff --check
```

Focused run: **38 tests passed in 74.552 s**, zero failures/errors/skips. A final
strengthening of rejected-candidate ID retention also passed the targeted `-k rejected`
run: **4 tests in 4.675 s**. Final full suite: **392 tests passed in 431.811 s**,
zero failures/errors/skips: all **354 unchanged M0-M5 tests + 38 product integration
tests**. Earlier full runs passed 388/390 while later review added the final regressions;
the 392-test run used the frozen final source and fixtures. No further source changes.

| Independent test observations | Tests / scoped capability evidence |
| --- | --- |
| Exact source bytes/criteria/provenance, five scenarios (1,2,5,0,6), stored decision-subject equality and reopen | [workflow tests](../tests/test_product_workflow.py): WORKFLOW.A2, HITL.A1, COVERAGE.A1 foundations |
| Real M0/M2-R commit-before-checkpoint replay, actual child-process exit code 73 and restart; concurrent stale CLI processes cannot both approve | [workflow](../tests/test_product_workflow.py), [CLI](../tests/test_product_cli.py): RECOVERY.A1 local review subset; no target exactly-once claim |
| Revocation/external supersession, changed selection, stale M0/store sequences, wrong identity/thread/version and forged resume data | Same tests: WORKFLOW/HITL/EXT/DATA local boundaries |
| Foreign/duplicate/malformed/oversized candidates, missing expectations/provenance, unsupported/unplanned criteria remain visible | Same tests: COVERAGE/WORKFLOW; no semantic adequacy claim |
| Guarded fresh-process imports/help; full journey rejects network/process/shell effects, audits writes inside workspace and never imports legacy evaluator/provider/browser/config | Same tests: EXEC denial, EXT negative boundary, DATA containment |

The first 23-test development run exposed two errors plus one failing fault fixture:
initialization used a SQLite context manager without closing the connection, which held
the checkpoint file open on Windows; it now uses explicit closing. The review-crash
fixture fired on an earlier intake commit; it now targets a committed review, and a real
os._exit child verifies the stronger restart case. Review also found invalid child
selection could poison checkpoint progress; registration now fails before selection,
with assertions that the prior usable subject remains. Review also exposed selected-
candidate parenting conflicting with M0's approved-head rule: corrected/rejected drafts
now use the actual approved head and retain rejected-candidate scope as well. Root and
child correction tests cover this without changing M0. Final review also replaced
argparse's unescaped error echo with fixed JSON, safely translates checkpoint SQLite
failures, and disables ambient cloud tracing with a zero-client-call regression. Status
reports failed checkpoint tasks separately from effective store authority and uses M2-R's own M0 observation for
its composed review view. No assertion was weakened or existing contract changed.

## Limits, capability reconciliation and next increment

Completed here: the due local import/explicit baseline/scenario/whole-plan review,
traceability, restart/replay and disabled-execution portions of WORKFLOW/HITL/COVERAGE,
with narrow RECOVERY/DATA/EXT seams and MANUAL scenario foundations. No full CAP is
declared complete. All **19 owners** remain in the [tracker](ROADMAP.md#persistent-capability-delivery-tracker).
Due next: continue **this same project, baseline and plan** to reviewed generation/M2
package; preserve MODEL/EFFICIENCY/POM/FRAMEWORK/OBS obligations there. Blocked: real
EXEC/AUTHENV/LAB/DIAG/EVAL evidence pending explicit worker/Lab approvals and qualified
controls. Deferred with next review at generation/private-UI scope: full manual workflows,
source-aware expansion, professional accessible UI, model routing and operational governance.
PORT's second profile and SHOWCASE retain deployment/release/publication gates.

Minimum next implementation: add an explicit generation-candidate command/node to this
workflow, consume fresh effective plan review and exact criterion oracles, and accept
inert typed CartPage/fixture/spec files first. Use existing `prepare_artifact`,
`register_package`, `assess_package_review` and explicit whole-package `record_review`
with exact file/ID/assertion mappings. Then separately authorize a bounded provider
adapter producing that same candidate with prompt/model/input/usage identities, finite
attempts and disclosure policy. Real model effects need versioned admission/accounting;
do not activate the synthetic M4 ledger as live metering. No new project, generic agent
framework, legacy generator/evaluator fallback, parser migration or oracle rewrite.
Persisted cursor/package references require an explicit compatible/versioned transition
that retains this project and its checkpoints. Generation/package review, model calls
and all later work require new approval.

Applicable ATS-FIT: 01/02/06/07/08/11/13/14 have the scoped evidence above. FIT-03
independent human/security review remains **open** (this is author self-review; no agents).
FIT-04 clean environment, FIT-05 CI/lint/types, FIT-09 model quality, FIT-10 real defect
detection, FIT-12 portability and full FIT-14 accessibility remain unqualified. No
worker/image/target/provider/browser/generated-code execution, CI activation or deployment.
[P2 HOLD](M5_P2_READINESS.md) and every M5 P2/P3/P4 gate remain unchanged.

Local trust limits: operator-controlled filesystem; local labels/hashes are attribution,
not authentication. No hostile same-user/admin, malicious filesystem race, anti-rollback,
hardware power-loss, ACL/encryption, backup/restore or multi-user claim. The identity
binding intentionally refuses copied/replaced/moved stores; relocation needs a future
reviewed migration. Missing/corrupt inputs or hot journals fail closed through typed
store/input errors; automatic in-product hot-journal recovery is not qualified. OS byte-range locking was exercised on this Windows host; the POSIX
branch exists but is untested. Raw source/commands and checkpoints remain private local
data; no retention purge or secrets provisioning was added. A partial failed init is
left intact for inspection and cannot silently overwrite an existing workspace.

## Final document and checkpoint inventory checks

`tests/m5_review.py` passed: **41 Markdown files, 969 local links, 398 anchor references,
12 M5 decisions, 40 staged acceptance families, 19 delivery owners and 29 O portions**.
Both worktree/index whitespace checks passed. The exact reviewed checkpoint inventory is
**22 files**: four product modules, two integration test modules, four inert fixtures,
nine updated authoritative/entry documents and three new reports (including the two
preexisting readiness/integration documents). All **136 other prior tracked files**,
including **94 preexisting app/test paths**, match HEAD bytes. The P2 readiness report
retains SHA-256 `b954b6f9118140bdaa586e8fc1a876ed2dd4202a70cdbe20b372957b4c72895d`.
The integration assessment is retained with its first-task approval/status clarification.
No dependency, generated output, private runtime DB, session or operational secret is staged.
A bounded staged private-key/provider-token/credential-URL/JWT pattern scan is clear;
this is scoped author self-review, not independent security attestation.

Checkpoint parent: `40fd04a069afc17ac16941f5f190a1b7b653e8e5`. The C32 local checkpoint
containing this record consumes the single reviewed-commit permission; use `git log -1`
for its exact identity. No push/live remote query, history rewrite, deployment, CI
activation, installation, provider call or provisioning occurred. Stop after hash/status
verification; all subsequent work needs its own scope.
