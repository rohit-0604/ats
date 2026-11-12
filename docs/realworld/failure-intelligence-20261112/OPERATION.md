# One consolidated failure-intelligence trial packet

**PROPOSED. No trial authority issued. No actual controlled-fault run has occurred.**

Packet `sha256:a1ebf24ce4593d42c3737b29990c1c9270125563ad9ad041484d8936b2921b90`; batch `13b526fc-e20e-464e-b23f-1969c9d9674e`.
Source assets `sha256:b14fd903f8ee1ba3ee260f729e93994759751a843b1b9d139658383876d798a8`.
Historical good run `d55a1a1f-38fa-4ef1-932c-3213149b6bbe`; original package `sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd`.
Existing M0/M1/M2-R decisions remain1/1/2. Their consumed execution grants are not reused.

| Arm | Target / fresh dataset | Worker(s) | HTTP ceiling |
| --- | --- | --- | --- |
| control (original) | `ats-diag-a37af96d-097-target` / `ats-diag-a37af96d-097-data` |  | 7 |
| application (ownership_guard_disabled) | `ats-diag-9f6679c7-c46-target` / `ats-diag-9f6679c7-c46-data` | `ats-diag-9f6679c7-c46-worker-1` | 7 |
| automation (original) | `ats-diag-c3587117-e7f-target` / `ats-diag-c3587117-e7f-data` | `ats-diag-c3587117-e7f-worker-1`, `ats-diag-c3587117-e7f-worker-2` | 12 |
| repair_sensitivity (ownership_guard_disabled) | `ats-diag-15cce36d-579-target` / `ats-diag-15cce36d-579-data` | `ats-diag-15cce36d-579-worker-1` | 7 |
| environment (stopped) | `ats-diag-a2932dfd-8c9-target` / `ats-diag-a2932dfd-8c9-data` | `ats-diag-a2932dfd-8c9-worker-1` | 0 |

Five new target containers/five fresh volumes and five worker containers are named above.
Four targets start, sequentially. The environment target is created but deliberately never started.
At most one target and one worker run concurrently. Existing resources/data are never reused or deleted.
All containers use existing pinned image `sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b`; no pull, build or installation.

The application and sensitivity targets receive exactly one read-only compiled-module overlay:
`/app/.output/server/chunks/routes/api/articles/index.delete.mjs`. Its single ownership guard is disabled.
This intentionally allows B to delete A's disposable article; a204response is an observed assertion failure.
The controller verifies the loaded file hash before provisioning. Other target source/runtime bytes remain pinned.
The original good image, stopped targets and completed good-run reports are unchanged.

The automation arm uses the correct image but an explicitly faulty resource suffix `-ats-missing`.
A prior404check establishes that resource is absent. An independent fixed control uses the correct returned slug.
The broken probe keeps403/contains-forbidden/200-survival assertions and records the actual404failure.
A justified repair removes only that suffix. No expectation, test ID, criterion, error predicate or assertion is changed.
If independently supported automation evidence is absent, the repaired probe is not executed.
The reviewed repaired probe runs once on the correct target and once on a fresh seeded bad target;
the latter must still fail against the unchanged business oracle. No repair is applied to application-defect tests.

**The single decision also reviews these complete experimental probe packages:**
- Correct/repaired package `sha256:9ce03492ae5345e126b915166383c21f3bbb7957ce71b6c33c780ebccc28cf9d`: [complete bundle](good-package.json).
- Deliberately broken package `sha256:62b112e2e22441b107a6b54c0b5ed451dc03dd28796b8873e74204a37758f093`: [complete bundle](broken-package.json).
- Fixed worker source `sha256:dcdbeaf50f5d046c04c5f12f310cc330d890d360c2f57bc454a5d2a3abcd8de3`: [complete driver](../../../app/core/api_worker/diagnostic.mjs).
The bundles bind the complete driver/configuration and [original oracle definition](oracle.json).
This is exact experimental-package review for the batch, not an M2-R promotion or an approval of edited historical artifacts.
The original approved10-file Playwright package remains byte-identical and is not re-executed by these single-criterion probes.

At most33target HTTP requests:7original-build control,7seeded application case,12automation/control/conditional repair,
7repaired-probe defect-sensitivity checks and0environment-case application requests. There are8new synthetic members
across four independent datasets. Registration sessions are verified separately with current-user checks.
Creation is by A; DELETE attempts and authorized read-only survival witnesses are by B. No owner-cleanup DELETE is planned.
A denied/failed deletion may be followed only by the planned read-only witness; no automatic retry, reseed or fallback.
All new volumes remain for inspection, including surviving articles. Unknown sends remain unknown and stop further admission.

Transport is the existing fixed private Docker-exec pipe to target loopback3000. Each container uses network-none,
no published ports, read-only root/code, no capabilities, no-new-privileges, disabled logs,1CPU/1GiB including swap/128processes.
Only public source/probe code is mounted; no host credentials, home, workspace, Docker socket or provider keys enter workers.
Private synthetic credentials/tokens remain in ephemeral IPC/memory and are rejected from evidence exports.
Batch admission600seconds plus bounded stop; target watchdog240seconds, worker response/startup deadlines and60second host bound.
Cancellation/stop-only recovery is scoped to exact run/batch labels, image, mounts and container IDs; it sends no application HTTP.
A consumed batch claim can never retry/resend, including after interruption.

The [ground-truth manifest](ground-truth.json) is sealed before any execution claim. Expected labels go only to the post-diagnosis evaluator.
Classifier inputs retain actual assertions, source deltas, independent controls and host/transport witnesses; LLM confidence is not evidence.
Reports preserve failed assertions, uncertainty, alternatives, exact package/build/actor/dataset identities and immutable evidence.
New diagnostic origin is explicit; original M3 untrusted_import remains unchanged. Local host custody is verified,
but remote attestation/production trusted-ingestion and FIT-03 independent review remain open.
Manual/UI2HOLD, unselected2deferred, original good coverage and all19 product owners survive.

Qualification so far:102focused checks passed in32.255seconds,0failures/errors/skips, frozen source; four fixed-worker fake IPC cases
and a fake-daemon33request rehearsal passed. The genuine historical six-pass run was ingested with no false application finding
and0new requests. These do not establish real application/automation/environment detection accuracy.

[Prepared repair](repair-proposal.prepared.json), [minimal repair diff](repair-proposal.patch),
[application fault diff](application-mutant.patch), [focused evidence](focused-verification.json),
[qualification](qualification.json), [baseline intake](recorded-baseline-intake.json), [preservation](preservation.json).

One explicit operator decision is needed for the exact experimental package review, source overlay, setup,
planned probes/controls, conditional repair validation, stop/recovery and reports. No further batch, model call,
browser/SPA, new dependencies, CI activation, commit, push or deployment is authorized by this proposal.
