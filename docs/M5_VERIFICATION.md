# M5 P1 offline verification

Date: 2026-11-07. Authority: C31, approving
[M5-SPEC-2026-11-06-v1](M5_ISOLATED_WORKER.md), M5-D01..12 and M5-AC-01..40 as staged
obligations. Scope is **P1 only**, including one reviewed local checkpoint from parent
`d56859f2e4ff7ce6bd71a2662d65b8cfbd5deb5c`. Existing C30 documentation is retained.
P2/P3/P4, actual cutover, external access, image builds, provisioning, generated/config/
collection execution, real targets/providers, product integration and publication are
not authorized. No agents or dependency installations were used.

## Actual verification

Initial mandatory gate, before substantive bridge implementation:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m5_feasibility.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m5_conservation.py' -v
```

The initial actual-process guard gate passed **2 methods in 3.912 s**: independent M0
and M2-R writers, before/after an acknowledged V2 transaction commit, with real rollback
read locks and fresh public assessments. Initial read-only conservation/version tests
passed **4 methods in 2.391 s** after a fixture cleanup fix. Later expanded conservation
passed **5 methods in 3.494 s**, including an actual persisted, non-authorizing V2 seed
carrying nonzero V1 counters, policy, consumption, holds and predecessor/history refs.
Old V1 bytes remain unchanged; that seed refuses operator/controller authority.

Focused commands also used `test_m5_lifecycle.py`, `test_m5_contracts_closure.py`,
`test_m5_protocol_evidence.py`, `test_m5_recovery_authority.py` and
`test_m5_accounting_regressions.py`. The expanded pre-handoff M5 run passed **68 methods
in 140.556 s**, zero failures/errors/skips. The final complete result belongs below;
these focused counts are not the final suite count.

The first complete run passed **349 tests in 348.405 s**, zero failures/errors/skips.
Final review then added failure-driven regressions for persisted semantic/input identity,
future qualification/insufficient deadline admission and event trajectory detail. Both
identity mutations and both timing cases initially failed their denial assertions;
the event regression initially exposed missing event fields. The corrected accounting
group passed **13 methods in 33.332 s**. The final full run below includes these changes.
The next complete run passed **353 tests in 310.462 s**, zero failures/errors/skips.
A final quota-boundary regression then exposed recovery/cancel events failing to spend
their reserved effect headroom. Those events now retain the affected effect correlation;
the required recovery, launch, cancel, stop and finalization sequence passed at the exact
quota in **1 method / 2.291 s**. The final full run includes that additional regression.

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
.venv/Scripts/python.exe -B tests/m5_review.py
git diff --check
git diff --cached --check
```

**Final complete M0-M5 result: 354 tests passed in 302.536 s; zero failures, errors or
skips.** This includes all 279 unchanged M0-M4 tests and 75 new M5 methods. No application
or test source changed after this run began. Final document/staged inventory/security
review precedes the one authorized local checkpoint.

Installed environment verified locally: Python **3.11.9**, SQLite **3.45.1**, Pydantic
**2.12.5**, LangGraph **1.1.1**, checkpoint **4.0.1**, checkpoint-sqlite **3.0.3**.
These are existing local installations, not clean-install, CI or portability evidence.
All stores/spools/evidence/checkpoints used by tests are temporary synthetic fixtures.
No browser, VM, compiler, installer, generated TS/config loader or external endpoint runs.

## Implemented boundary and inventory

| Additive path | Responsibility |
| --- | --- |
| [worker_contracts.py](../app/worker_contracts.py) | Strict versioned profile/qualification/environment/grant/closure/invocation/receipt/evidence records; family-separated identities |
| [execution_lifecycle_contracts.py](../app/execution_lifecycle_contracts.py) | V2 state, commands, permits, predecessor binding, accounting/events and checkpoint boundary |
| [execution_lifecycle_store.py](../app/core/execution_lifecycle_store.py) | Exact `0x41545335`/user_version=2 schema, DELETE/FULL transactions, CAS, replay, audit and bounded quarantine |
| [execution_lifecycle_service.py](../app/core/execution_lifecycle_service.py) | Actual M0/M2-R composition and guarded T, finite reservations, original-send-only fake delivery, stop/recovery, M3 association |
| [execution_conservation.py](../app/core/execution_conservation.py) | Read-only V1 feasibility/history/balance inspection and inert successor seed; activation always refused |
| [artifact_closure.py](../app/core/artifact_closure.py) | Data-only exact-byte/path/declaration/lock planning; no executable validation or materialization |
| [worker_protocol.py](../app/core/worker_protocol.py) | Bounded MAC frames and concrete synthetic supervisor; durable tombstones/receipt chain, fake stop/heartbeat/runtime/reset |
| [worker_evidence.py](../app/core/worker_evidence.py) | Bounded opaque synthetic object/manifest publication, gaps/access/retention interfaces and unchanged M3 digest linkage |
| [m5_support.py](../tests/m5_support.py), [m5_process_helper.py](../tests/m5_process_helper.py) | Independently stated synthetic profile/package/native-report expectations and trusted local process barriers/crashes |
| [M5 tests](../tests/test_m5_lifecycle.py), [review utility](../tests/m5_review.py) | Separate conservation/contract/closure/authority/recovery/protocol/evidence/accounting/handoff acceptance; no qualification fixture discovery |

The eight test modules are [accounting](../tests/test_m5_accounting_regressions.py),
[conservation](../tests/test_m5_conservation.py), [contracts/closure](../tests/test_m5_contracts_closure.py),
[feasibility](../tests/test_m5_feasibility.py), [handoff](../tests/test_m5_handoff.py),
[lifecycle](../tests/test_m5_lifecycle.py), [protocol/evidence](../tests/test_m5_protocol_evidence.py)
and [recovery/authority](../tests/test_m5_recovery_authority.py). Together with the three
listed helpers/review utility and eight application modules, these are **19 new Python
paths**. The **nine documentation paths** are AGENTS.md and docs/ARCHITECTURE.md,
CURRENT_STATE.md, DECISIONS.md, M5_ISOLATED_WORKER.md, M5_VERIFICATION.md, NEXT_STEPS.md,
README.md and ROADMAP.md; their directory remains docs/ except root AGENTS.md.

Public entry points are explicit `initialize_offline`, store `operator_context`, service
`controller`/`command`, `monitor`, `stop`, `synchronize`, `synthetic_reset`, `reconcile`,
`checkpoint` and `validate_checkpoint`. Service construction accepts only the concrete
FakeSupervisor, never an adapter/callback. `enable_worker`, `real_worker` and operational
successor activation refuse all calls. Imported dictionaries cannot supply local contexts,
reset proofs, qualification authority or a usable permit. There is no CLI/legacy graph
integration or implicit resume/conversion. P1 grants/permits/results remain explicitly
offline and execution_authorized=false where that field exists.

One identified project ledger owns atomic usage, holds, commands and ordered events.
The supervisor spool stores invocation tombstones/receipts, not approval/budget authority.
Fresh observations use actual M0 then M2-R read transactions before V2 writes, held
through T; locks release before the fake transport. A post-T recheck narrows revocation
races without promising instant revocation. Ambiguous acknowledgment never delivers;
replay returns history. Recovery fences controllers and preserves uncertain invocation
IDs, unknown usage and original permit ownership; it never launches a replacement.
Orphan supervisor tombstones refuse service construction after an inconsistent restore.
Events retain actual kind, phase/status/revision, authority observation, owner epoch,
known usage delta and project consumed/held vectors. Admission denials expose waiting
or blocked state without relabeling a receipt authentication failure as project review.
Persisted effect/input identities are recomputed rather than accepted as arbitrary hashes;
admission requires qualification validity and enough deadline for the bounded invocation.

The predecessor rehearsal records V1 store/snapshot/history/tombstone digests, counters,
high-water marks and original policy/balances. V2 sequence offsets preserve those counters.
Unresolved reservations/effects/unknown holds refuse rehearsal. No active V1 authority
is converted and no operational V2 authority is available; dual operational activation
is refused rather than simulated as a successful cutover. Actual quiescence, OS read-only
custody, coordinated restore and exclusive activation remain separate approval work.

## O evidence and remaining I/L families

**29 O portions** are exercised; this does not complete their I/L portions. The nine
O-only families are **01, 02, 03, 11, 12, 13, 14, 35, 36**. The nineteen O+I families
are **04-10, 15-17, 25, 27, 29-34, 37**. AC-40 has O+I+L obligations; only its O
review/full-regression portion is within P1. Exact unchanged gate labels are checked by
[the review utility](../tests/m5_review.py) and [handoff test](../tests/test_m5_handoff.py).

| O families | Actual scoped evidence and limit |
| --- | --- |
| 01/02 | Independent canonical/domain vector, strict field/type/version/size/depth/node cases; V1/V2 schema refusal, full unchanged prior suite and import audit denying write/process/network/SQLite effects |
| 03 | Real V1 history/usage inspection, persisted V2 predecessor rehearsal with nonzero counters/consumption, unknown-hold denial, schema/version checks, rollback/high-water and orphan-tombstone refusal; no operational cutover |
| 04-07 | Exact M2 bytes and complete input tuple, portable path rejection, bounded declaration/lock checks and pinned profile identities; actual installed Linux tree/materialization/image remain I |
| 08-10 | Missing static-check results, wrong toolchain/source, unknown/duplicate/missing discovery pairs and cold/repeat mismatch deny; all successful check records are synthetic claims, not host compiler/collection execution |
| 11-13 | Real approved chain/grants and parent tokens; independent M0/package/parent-plan revokers; actual V2 T ordering, busy wait, WAL/hot-journal refusal and lock release; no authority-store recovery by V2 |
| 14 | Run/project finite vectors, concurrent threads and independent fenced controller processes, CAS/epoch, reserved audit/finalizer/evidence/spool maxima; consumed usage cannot reset through policy/new run |
| 15-17/27 | Actual abrupt subprocess deaths before reserve commit, after T and after supervisor accept/start-intent/start publication; same tombstone/status, missing/corrupt spool, no automatic redispatch; framed length/MAC and local seal checks |
| 25/37 | Before-T void, after-T cancel/monitor, explicit fake heartbeat/runtime tick, trusted host-stop source, unmetered usage holds, overrun, failed disposal quarantine and mutation retry requiring an issued synthetic reset proof |
| 29/30 | Forged MAC/key/context/challenge/VM/epoch/sequence/source refused; exact duplicates add no event; signed conflicts retained separately. Signed custody never proves runner/assertion honesty |
| 31-33 | Bounded partial streams and opaque names, escaped control/HTML preview, object/digest/size tamper and disk failure, missing blobs, synthetic sentinel quarantine, local context/expiry, no export/purge; no production ACL/encryption claim |
| 34/35 | Exact raw/binding/batch/reconciliation/manifest/receipt/context chain through unchanged 1.58.2 M3; nested suites/duplicate titles, missing/duplicate evidence and historical association; completeness/pass/business support remain distinct |
| 36 | Actual installed SqliteSaver interrupt/replay plus ahead/foreign/V1 checkpoint denials; only IDs/cursors, no permit/key, one original fake delivery |
| 40 | Complete offline suite, exact decision/AC gates, all CAP owners, link/inventory/security/compatibility review and one local checkpoint; I/L enablement remains open |

**All 30 I portions and both L portions remain unrun/open.** I-only families are
18-24, 26, 28 and 39; L-only is 38. AC-40 also remains open for I/L. There are **31
families with an outstanding I or L portion**. No unit test, synthetic host_observed
label or signed fake receipt qualifies Hyper-V/Linux isolation, real network/secret/
filesystem/process limits, real stop/disposal, image reproducibility or Lab defect detection.

## Corrections and deliberate limits

Observed fixture failures: a SQLite connection context did not close its Windows handle
(fixed with explicit closing); a test helper shadowed unittest.TestCase.run (renamed);
a checkpoint assertion used a dictionary serializer on a model (correct serializer);
and an invalid M0 revoke/reapprove hypothesis was rejected by unchanged V1 transitions
(the rollback vector now uses the actual M2-R parent reapproval interface). A partial
native report's independently authored summary was corrected to count its actual nodes.
No original assertion/source or approved oracle was weakened. A Pydantic deprecated
instance field lookup was replaced with the class lookup.

Additional regression review corrected unmetered stop releasing unknown usage, stopped
but undisposed capacity admission, receipt duplicate audit growth, missing conflict
custody, post-T revoke checks, overrun admission, audit headroom and restore tombstone
loss, persisted identity reconstruction, timing eligibility and event trajectory gaps.
The fake spool now serializes cooperating writers with a local OS file lock and counts
partial/orphan files against its physical quota; a racing writer gets a safe busy refusal.
Their negative assertions remain in the new suite. Resource/accounting success
and synthetic runner pass do not establish business correctness.

The simpler alternative was to retain only M4's disabled rehearsal. C31 explicitly
approves the additive V2 seam because changing M4's dispatcher/false fields/schema
would violate completed V1 invariants. This implementation reuses M4 guards/vectors
and M0-M3 public interfaces, with fixed functions rather than a new framework/registry.
One dispatch slot and conservative unknown holds favor auditability over liveness.
Failed ordering, unrepresentable balances/history or contradictory receipt custody
would disprove readiness for activation and require correction before P2-P4.

Bounds: commands 256 KiB/depth 16/10000 nodes; receipts/invocations/events 16 KiB;
state 32 MiB and ledger 128 MiB. At least **64 event slots/effect** plus two/run are
reserved; successful transitions spend their own reserve and denials cannot consume it.
Per-run limits remain <=1000 effects/10000 events and 16 MiB reserved raw evidence.
The 16 MiB fake spool reserves 1 MiB/tombstone, so its conservative lifetime ceiling
is **16 effects/deployment**, possibly lower under other bounds. No pruning/reset
removes history. Synthetic evidence has a 64 MiB total cap; admission also reserves
512 KiB metadata headroom/invocation. Smaller aggregate limits can constrain larger
individual limits; no throughput/peak-memory qualification is claimed.

Closure uses a conservative ASCII portable path subset, exact pinned root dependency
versions and lock v3, no scripts, and a bounded data-only tsconfig subset. JSON control
documents use the 256 KiB/depth/node bound. Installed transitive/optional/native-addon
bytes, AST/import/config semantics, cold collection and guest handle/symlink races
remain required I proof. P1 never seals/materializes or executes package files.

Raw synthetic evidence uses controller-issued UUID names, counted streams, digest checks
and exclusive flushed publication. Partial/orphan files consume quota and are retained;
absence never proves no effect. Metadata is retained, raw availability expires after
7 days; 30-day derivative policy is a contract, not a sanitizer/export service. No
actual purge, ACL service, encrypted-volume qualification, key provisioning/rotation,
independent security review, clean install, CI/lint/types, model quality, real browser
honesty, controlled Lab or production/deployment portability is established.

## Capability and fitness reconciliation

All 19 [delivery owners](ROADMAP.md#persistent-capability-delivery-tracker) remain required.
The table records the review outcome, not a replacement requirements register.

| Owner | Due/completed P1 portion | Blocked/deferred obligation and next review trigger |
| --- | --- | --- |
| CAP-MODEL | No provider changes | Required routing/interoperability remains separately scoped; review MODEL spec before provider integration and initial release |
| CAP-FRAMEWORK | TS profile identity and unchanged M3/O contracts | Actual TS image/runner qualification P2/P3; other named profiles at their next adapter spec, before support claims |
| CAP-DIAG | Honest unknown/infrastructure/result references | Real triage/repair and defect sensitivity need Lab/EVAL; review P4/working-slice and held-out evaluation |
| CAP-OBS | Correlated V2 audit/receipt/evidence references | Basic runtime trajectory/export integration remains separate; review P4/working slice and release operations |
| CAP-EVAL | Synthetic accounting expectations only | Owned reference/held-out quality corpus and thresholds still due; review before P4 trial and any quality/release claim |
| CAP-MANUAL | Existing M0/M1 foundations preserved | Independent manual case/campaign/import/export/selection lifecycle not implemented; review MANUAL spec alongside product integration |
| CAP-AUTHENV | Exact guest/environment/grant fields and fake denials | Actual guest identity/TLS/target P2-P4; protected role/tenant/session profiles before first credential use and initial-release journeys |
| CAP-HITL | Truthful backend cancel/blocked/evidence state | Minimal professional accessible review/results UI remains separately scoped; review working-slice integration and release usability |
| CAP-PORT | Local offline compatibility only | Reproducible named deployment and required two-profile portability unproven; review P2 build and PORT spec/first deployment |
| CAP-LAB | No executable Lab implemented | Owned good/seeded build, ground truth/reset fixtures and permission due before P4; fixture design requires separate scope |
| CAP-SHOWCASE | No publication or showcase change | SC-01 remains required; review sanitized evidence/preparation after working-slice evidence and obtain separate publication permission |
| CAP-EFFICIENCY | Finite reserved/consumed/unknown vectors and headroom | Actual resource metering and measured optimization remain open; review P2/P3 limits and P4 usage, then measured bottlenecks |
| CAP-WORKFLOW | Versioned execution/checkpoint/M3 seam only | Full import-review-design-generate-review-execute-result journey and source-aware modes separate; review P4/working-slice integration |
| CAP-EXT | Small fixed typed boundaries and unsupported-mode refusal | Real adapter qualification remains due for every added provider/framework/worker; no generic plugin platform implied |
| CAP-DATA | Bounded synthetic custody/access/retention interfaces | Actual encryption/ACL/retention/restore/delete/export policy due P2/P3 and release; any purge/export needs separate permission |
| CAP-COVERAGE | Exact unchanged M3 sets/denominators; no business-support upgrade | Manual/design coverage policy and Lab defect measures remain required; review selection/profile changes and before evidence/release claims |
| CAP-POM | Inert immutable package integration boundary only | Requirements-to-generation and maintainable POM/components/fixtures remain separately scoped; review generation spec and P2/P4 profile/integration |
| CAP-EXEC | Guarded O denials and fake-only worker path | Actual isolation/target controls, independent review and explicit enablement blocked on P2-P4 |
| CAP-RECOVERY | V2 fencing, conservation, crash/unknown/stop/reset simulations | Real worker restart/stop/disposal and operational cutover/restore drills require separate approval; review P2/P3 and initial release |

FIT-01/02/07/08/11/13 have scoped O trace/contract/integration/recovery/document evidence.
FIT-05 has the recorded local offline suite only, not CI/lint/types. FIT-06's actual
containment controls remain I. FIT-03 independent reviewer and FIT-04 image/clean install
remain open. FIT-09/10 remain MODEL/EVAL/DIAG/LAB quality obligations (P4 is not held-out
model evaluation); FIT-12 second deployment and FIT-14 professional UX retain their
PORT/UI release triggers. No mandatory working-product/release gate is silently deferred
or completed here. F01-F17 remain open on the unchanged legacy runtime.

## P2 approval prerequisites

P2 is not authorized or ready to execute. Each item requires concrete reviewed values
and explicit approval, not an inferred permission from the P1 checkpoint:

1. **Host and managed resources:** exact supported host build/hardware, measured CPU/RAM/
   disk/control headroom, administrator/service privileges and invocation-owned VM/switch/
   storage naming/ownership. Prior CIM denial remains unresolved; cmdlet presence is not proof.
2. **Image and builder:** exact Linux/kernel/Node 22 patch/npm/compiler/Playwright/browser
   artifacts and SHA-256s, resolved installed tree/optional exclusions, scripts/native addons,
   SBOM/licenses/security review and reproducible build recipe. Select a separately isolated
   disposable builder and enumerate permitted build/install operations. Historical 1.58.2/
   Chromium identities need security review; incompatibility requires a versioned adapter/
   profile correction. No image/download/build is approved by P1.
3. **Transport and identities:** exact controller/supervisor service identity, local pipe ACL,
   Hyper-V socket service/VM peer binding, Linux AF_VSOCK permissions, framed protocol and
   host-only receipt key provisioning/rotation/revocation. The fake is not a deployable service.
4. **Isolation and target policy:** reviewed Gen2 guest features/mount/device restrictions,
   restricted UID/protected guest supervisor, cgroup/syscall/process limits, Chromium sandbox,
   private switch/L2 MAC/IPv4/IPv6/route/ACL policy and pinned Lab TLS/address/port. Name owned
   safe allow/deny witnesses and expected host observations; no public probes or host fallback.
5. **Evidence and operations:** exact private external-to-workspace storage, verified OS access/
   encrypted volume, quotas/headroom, capture policy and seven/thirty-day retention decisions.
   Approve no automatic purge/export. Review journal/object partial/orphan/missing recovery,
   actual host force-off/disposal, restart and measured monitoring/heartbeat/stop latency.
6. **Independent review and trusted harness:** identify the independent code/security reviewer,
   resolve findings and review exact safe-probe inputs/hashes/operations/resource caps. P2
   trusted probes precede untrusted fixtures; all mandatory I witnesses must eventually pass.
7. **Operational authority:** explicitly scope any fresh operational binding or quiescent
   V1 cutover, with unchanged read-only predecessor custody, balance/history/high-water proof,
   exclusive authority and coordinated restore/tombstone inventory. P1 successor rehearsal
   refuses activation. No operational enablement may be obtained by changing a flag/fake.

P3 additionally needs separately approved adversarial payload hashes, synthetic canaries,
owned witnesses, bounds and stop/disposal plan after P2 proof. P4 additionally needs exact
owned Lab/build/dataset/reset/whole-surface grant, independent good/seeded expectations,
reviewed immutable package and finite attempt limits. Generation/POM/UI/basic OBS/EVAL
integration and public showcase retain separate product scope/publication gates.

## Final checkpoint review

Worktree review has verified the exact **28-path allowlist** above, UTF-8 text-only
payloads, all 19 Python files parsing, all **88 preexisting non-document files unchanged**
and all 19 CAP rows' minimum/mature/dependency/acceptance/trigger cells preserved. Only
12 current-evidence cells changed; C30's prior specification edits remain included. All
29 authorization rows in HEAD plus C30's uncommitted row are retained.

Bounded private-key/provider-token/JWT/credential-URL/email/absolute-home-path scans of
the complete changed inventory found no likely sensitive values. Three initial broad
home-path flags were existing slash-separated prose; boundary-aware path matching kept
absolute-path detection without those false positives. Git output reads explicitly use
UTF-8 after a Windows default-code-page decoding error in the review harness. This is
self-review and pattern checking, not independent review or exhaustive secret detection.
No actual inputs, credentials, runtime databases, VM images, sessions, binaries or
generated execution outputs are in the allowlist. Known public synthetic MAC fixtures
are test bytes, never provisioned keys.

Final document validation resolves **895 local links and 359 anchor references across
38 Markdown files**, with 12 unique decisions, 40 unchanged staged AC gate labels and
19 delivery owners. The one local checkpoint subject is
`feat: implement offline M5 P1 worker lifecycle and evidence`, with the parent stated
above. Verify and report its actual hash/parent/status after creation; stop there.

Staged review passed the exact 28-path inventory, matching staged/worktree bytes and
the tested 19-Python-file aggregate SHA-256
`78e2b4d75c77e9050f2276d308b6315c966818113d574211c2cd8890efc0d818`.
Staged secret/sensitive-artifact and whitespace checks pass. Initial ordinary staging
was refused by the sandbox's read-only Git metadata permission; no index lock or staged
changes were left. Scoped filesystem approval for the already-authorized checkpoint
allowed staging. No custom/default active hook or signing override was introduced.
The final check after recording this evidence revalidates all staged bytes before commit.
