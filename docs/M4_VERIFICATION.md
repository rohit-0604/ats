# M4 offline implementation and verification

2026-11-06, C29. The user explicitly approved
[M4-SPEC-2026-11-06-v1](M4_LIFECYCLE_RESERVATIONS.md), M4-D01..12 and
M4-AC-01..40, the mandatory real-process feasibility gate, bounded offline implementation
and one reviewed local checkpoint. No real execution, provider/target access, install,
legacy integration, M5 implementation, push or deployment was authorized or performed.

## Preflight and mandatory feasibility gate

Starting main/tracking ref: `bf0011ac9587fedb82f8df214206a76e84c4f3cf`. Six modified
entry/status documents and the untracked M4 specification were preserved. Approved
specification SHA-256 before status annotations:
`520ad5be3262b57aaed6eead6f0bd41d4b9a8fee2d000ce6622fa377f21f6cd1`.
All 12 decision rows and 40 acceptance rows remain unchanged. The 204-test M3 baseline
was historical evidence at preflight; it was subsequently rerun in the combined suite.
No M0-M3 compatibility defect or dependency change was required.

Before creating any M4 application module, independently authored tests used real
temporary M0/M2-R stores and trusted separate Python processes invoking their actual
review APIs. The process checkpoint seam supplies barriers, not mocked locks. A separate
SQLite marker transaction represents T. Tests establish that both M0 and M2-R revocation
commits wait behind actual read transactions until after T; a previously committed
revocation denies admission. BEGIN without an actual read does not protect authority.
Exception paths release locks; pending writers block new readers; WAL is rejected without
reader sidecar creation. **Six gate tests passed in 14.277 s before substantive M4 work.**

The first fixture incorrectly reused the M3 golden package's deliberately unbuilt
scenario, so existing M2-R correctly refused approval. A separate fully mapped synthetic
package was constructed; original golden files were unchanged. The first timeout fixture
assumed a 5 s reader must time out before an earlier-started 5 s writer. The writer could
roll back first, allowing that read. A real 15 s writer test isolates the public reader's
unchanged 5 s timeout; the assertion remains a required reader timeout. These fixture
corrections did not weaken revocation ordering or substitute unlocked reads.

## Actual commands and results

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m4_authority_guards.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m4_*.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
```

**Final complete M0-M4 suite: 279 tests passed in 210.154 s; zero failures, errors or skips.**
This includes all 204 unchanged prior tests and 75 new M4 methods. An earlier expanded
M4 run passed 67 methods in 90.506 s. Two failing integrity/privacy regressions were
then added and fixed, followed by four real crash/journal/reservation-adoption tests.
The first complete run passed 277 tests in 201.849 s, zero failures/errors/skips.

After the first full run, three existing test bodies were strengthened: the complete
100-edge status matrix, future-store-version refusal, and copying all three quiescent
stores for restore. Each focused rerun passed: **1 in 0.399 s, 1 in 0.483 s and
1 in 1.987 s**, respectively; zero failures/errors/skips. Two additional partial-outcome
and pending/rejected/superseded-authority tests passed in 1.143 s and 2.222 s. The final
279-test run above includes all these assertions. No application source changed between
the two full runs. Reproduce the focused checks with the policy pattern and
`-k phase_status_stop_matrix`, then the recovery pattern and `-k test_m4_ac_15` /
`-k test_m4_ac_31`.

Environment: `Windows-10-10.0.26200-SP0` as reported by Python; Python 3.11.9,
SQLite 3.45.1, Pydantic 2.12.5, LangGraph 1.1.1, checkpoint 4.0.1 and
checkpoint-sqlite 3.0.3. These are local tested versions, not a clean-install or
cross-platform qualification. Existing trusted process-fault helpers and synthetic
SQLite/checkpoint files live in temporary directories. No generated code was executed.

## Implemented interfaces and inventory

| New path | Responsibility |
| --- | --- |
| [lifecycle_contracts.py](../app/lifecycle_contracts.py) | Immutable V1 commands, identities, budgets, grants, states/events/checkpoints, safe errors and bounded canonical records |
| [lifecycle_policy.py](../app/core/lifecycle_policy.py) | Pure allowed actions, transition edges, required resource counts and whole-vector budget checks |
| [lifecycle_store.py](../app/core/lifecycle_store.py) | Identified SQLite ledger, atomic command/state/audit/evidence mutation, CAS, exact replay, paginated reads and explicit owned-store recovery |
| [lifecycle_service.py](../app/core/lifecycle_service.py) | Guarded public authority composition, issuance, fake-only launch, settlement/cancellation/recovery, M3 association and checkpoint envelope validation |
| [m4_support.py](../tests/m4_support.py), [m4_process_helper.py](../tests/m4_process_helper.py) | Separate complete synthetic subjects and trusted process barriers/crash helpers |
| [authority guard tests](../tests/test_m4_authority_guards.py) | Independent feasibility proof before application implementation |
| [contract tests](../tests/test_m4_contracts.py), [policy tests](../tests/test_m4_policy.py) | Independent vectors, phase/stop/capability/budget/resource limits and adversarial regressions |
| [reservation tests](../tests/test_m4_reservations.py), [recovery tests](../tests/test_m4_recovery.py) | Real authority/ledger integration, concurrency, crash/cancel/restore, M3 and installed LangGraph replay |

Public seams: explicit `LifecycleService.initialize`, `LifecycleStore.operator_context` /
`recovery_context`, `LifecycleService.controller`, `command`, `reconcile`, `checkpoint`
and `validate_checkpoint`; `snapshot`, `history` and bounded `evidence` queries expose
durable state. Imported context dictionaries and receipts are not trusted contexts.
There is no new production graph, CLI, provider registry or worker adapter.

One operational ledger stores immutable metadata, append-only commands/events/evidence
and a validated bounded current-state projection. Grants/budget policies have attributed
commands and events. Separate authority schemas and the checkpoint database remain
unchanged. Public authority reads occur under real M0-then-M2-R guards before the ledger
write transaction, held through its commit. A pending writer can cause a safe busy refusal;
no unlocked fallback exists. Only an original acknowledged launch path invokes the
built-in in-process fake. Replays return historical records without dispatch.

T commits launch intent, not proof that an effect started. Crash/lost acknowledgment
after T becomes uncertain on explicit recovery. A stopped synthetic receipt may settle
it; expiry, checkpoint state, a supplied UUID, failed test or retry-safety label cannot.
Mutation retry needs an actual trusted fixture reset receipt; other target strategies
remain unavailable until qualified. Stale/contradictory receipts are bounded quarantine
evidence and cannot release active holds. Unknown usage remains held, overrun blocks
admission, and terminal summary state is separate from runner/business outcomes.

Full M3 result bytes remain caller-owned. The ledger persists a strict text-free summary
containing exact context, input/result digests, provenance and accounting disposition;
native status/error/report text is not copied into operational storage. This preserves
references while avoiding an unapproved raw-evidence retention service. Future M5/DATA
integration must supply qualified storage/access/retention for original evidence.

## Acceptance evidence

Each M4-AC-01..40 has a named acceptance method; the independent guard and additional
policy/crash regressions cover further variants. AC-39/40 also require this source,
capability/documentation and final checkpoint review; unit methods alone do not prove them.

| Families | Executed evidence / additional boundaries |
| --- | --- |
| AC-01/02/05/06/10 | Strict independent wire/hash vector, exact frozen trace chain, rejected imports/false-field coercion, issued contexts, immutable binding and hold-copy invariants |
| AC-03/04/08 | Actual M0 revocation/supersession rules through unchanged baseline regressions; M2-R parent reapproval invalidates preparation; review waiting, no timeout/model approval; historical reconciliation survives revocation |
| AC-07/09 | Fixed requested stops, all 100 status edges, missing/denied source/API/log/model capabilities and synthetic design/package review journeys; no real source/API adapters claimed |
| AC-11/15 | Exact guest environment/build/grant identity, missing/revoked/mutation scope, synthetic destinations and supported profile checks; foreign/future/schema/WAL/hardlink refusals and actual M0/M2-R hot journals left unchanged |
| AC-12/13/14 | Independent real-process before/after-T ordering for both authorities, actual integrated service/ledger T race, reader busy wait and failure lock release; post-T cancellation retains original owner identity |
| AC-16..21 | Every resource dimension zero/exact/over, concurrent final-budget CAS, project holds across runs, required action caps, unknown/refined/overrun usage, fake-clock restart/deadline/runtime, exact command replay and semantic duplicate/retry denials |
| AC-22..26 | Real abrupt process death before reserve commit, after reservation commit, after T and after fake effect; explicit adoption only before launch, no uncertain redispatch, completion conflict, stale owner and quarantine evidence |
| AC-27..31 | Before-T void, post-T cancellation without assumed stop, late receipt, finalizer replay/failed/completed/partial vocabulary, write/commit acknowledgment interruption, owned hot-journal recovery, coordinated quiescent copies and fresh-controller restore; detected high-water rollback refusal |
| AC-32..36 | Continuous paginated event cursors, secret-field/import audit denials, native-text privacy regression, exact/over byte/depth/node/reference/destination bounds, reserved recovery space, envelope behind/ahead/foreign/legacy rejection and real installed SqliteSaver interrupt replay with one fake dispatch |
| AC-37..40 | Complete/partial/foreign synthetic M3 associations, unchanged missing/retry/infrastructure accounting regressions, no business-support upgrade, guarded imports, all unchanged prior tests/source, approved row/ID preservation and documented CAP/fitness/checkpoint review |

## Corrections, limits and engineering trade-offs

Test-first missing-module imports failed as expected. Early implementation runs exposed
operation-union payload selection, required-capability omission and a missing indexed
audit kind column used by quota queries. These were corrected; no old assertion or
source file was weakened. Fixture-only corrections included expected safe error catalog,
explicit retry budget, and replacing an import guard that broke stdlib class inheritance
with an audit hook that denies actual filesystem/process/socket/SQLite effects.

Substantive regressions also corrected post-T mutable-owner lookup, unproven mutation
retry labels, copied holds, cumulative settlement overcounting, late receipt loss,
overrun admission, and copying untrusted native result text into the ledger. Their
negative assertions remain in the suite. The simpler single slot and conservative
unknown holds deliberately favor auditability over automatic liveness.

The implementation reserves **24 event slots per outstanding effect** (above the
specified minimum 12) plus two finalizer slots; refinements/cancellation need that space.
Per-run limits remain 1000 effects, 10000 events and 16 MiB maximum outcome capacity;
aggregate headroom can constrain lower. Additional finite local-store bounds are
1000 runs/grants, 10000 total effects/attempts, 32 MiB state JSON and 128 MiB SQLite pages.
No auto-pruning, backup daemon, pooling, high availability or scale/peak-memory claim.
Tests lower effect/event/aggregate/output caps in isolated cases to exercise exact
boundary branches without expensive bulk operations; production constants are retained.

Runtime enforcement is simulation only. Fake cancellation/stop/reset receipts prove
fixture behavior, not worker termination or target reversal. No real receipt, idempotency
protocol, model quality, business oracle, isolation, clean install, CI/lint/types,
independent review, cloud portability or professional UX is qualified. Whole-deployment
rollback/cloning and hostile same-user/admin file replacement remain outside local trust.
No legacy F01-F17 finding is closed by this disconnected subsystem.

## Capability, fitness and checkpoint boundary

**Completed due offline portions:** EXEC authority denials; RECOVERY reservations,
idempotency/fencing/crash/restore; EFFICIENCY finite known/unknown usage; OBS minimal
durable correlated events; HITL truthful backend waiting/cancel/terminal state; WORKFLOW
fixed stops and capability policy. This is scoped evidence for CAP-EXEC.A1,
RECOVERY.A1/A2, EFFICIENCY.A1, OBS.A1/A2/A3, HITL.A1 and WORKFLOW.A1/A2/A3,
not completion of those entire product capabilities. FIT-01/02/06/07/08/11/13 have
scoped evidence above; FIT-03 independent review remains open.

All 19 owners remain in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).
Blocked: real execution/trusted evidence/cancellation by M5 and explicit target permission.
Deferred with next triggers: separately authorized owned Lab/reference fixtures, minimal
professional UI/HITL, generation/POM, basic OBS and EVAL integration; review at M5
specification and the first working-product gate. Remaining expansions/release obligations
are retained. The exact next bounded milestone is **M5 specification**, requiring a
separate request; no M5 work starts here.

Final document checks resolved 826 local links and 180 Markdown anchor references
across 36 Markdown files, with no lost stable IDs. All 11 new Python files parse; this
is not lint/type/CI evidence. The full CAP requirements body and all approved M4
decision/acceptance rows remain unchanged; only current-evidence cells changed in six
of the 19 delivery-tracker rows.

All 77 prior non-documentation files remain byte-identical to task start. Exact M0-M3
specifications, verifications, ADRs and all existing CAP/acceptance obligations are
preserved. Only four application modules and seven synthetic test/helper files are new.
The seven preexisting documentation edits are included in this authorized checkpoint.
The ten documentation paths are AGENTS.md and docs/ARCHITECTURE.md,
docs/CAPABILITY_REQUIREMENTS.md, docs/CURRENT_STATE.md, docs/DECISIONS.md,
docs/M4_LIFECYCLE_RESERVATIONS.md, docs/M4_VERIFICATION.md, docs/NEXT_STEPS.md,
docs/README.md and docs/ROADMAP.md; the eleven new Python paths are listed above.

Staged review verified the exact **21-path allowlist**, text-only payloads and matching
staged/worktree bytes. Credential/private-key/token/credential-URL/email/home-path scans
found no matches; no actual inputs, databases, sessions or generated execution artifacts
are included. `git diff --cached --check` passed. This is a bounded content review,
not independent security review or a guarantee against every possible secret format.
Final staged inventory/content/whitespace checks precede the single local commit,
subject `feat: implement offline M4 lifecycle and durable reservations`, parent
`bf0011ac9587fedb82f8df214206a76e84c4f3cf`. Its exact hash and clean Git state are
verified after creation. Stop there; no push or subsequent milestone is authorized.
