# One fresh API execution after preflight correction

**Proposed. No authority issued; no new RealWorld start or HTTP.**

Packet `sha256:fb1b1ef1fd84df62c81d2587f4eba73773299b9f7380c0f5b3cee8bfd921ac38`.
Run `d55a1a1f-38fa-4ef1-932c-3213149b6bbe`; attempt `4841bc5a-d71d-4ad8-9597-f65d9f625985`; fixture `72bfdb58-83c6-4ffe-a580-ca4b668a2ac3`.
Package `sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd` remains approved; M0/M1/M2-R sequences1/1/2.
Source assets `sha256:03d8e5f1a12bf4cec6887f6baa820ef687ce947ad0cafa8db4dd340967dffa6b`; HEAD9cc814ac with a reviewed working diff.
The original consumed packet47c9ba46 and blocked report are preserved.

| New resource | Exact identity |
| --- | --- |
| Target | `ats-api-d55a1a1f-38f-target` |
| Worker | `ats-api-d55a1a1f-38f-worker` |
| Fresh dataset volume | `ats-api-d55a1a1f-38f-data` |
| Image for both | `sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b` |
| Origin inside isolated worker | `http://realworld-api:3000` |

The one operation creates these new resources only, confirms an empty database,
registers two private synthetic members, runs the unchanged six-test package once,
observes final dataset state, stops the worker/target and preserves all artifacts/data.
No existing volume is modified or deleted. Assigned container IDs are checked/bound.

At most13 target HTTP requests: two registrations, A/B login/current-user checks,
A article creation, B delete denial and survival read, B update denial and original-body
read, then A owner deletion and404 read. There are11 worker-loopback proxy requests.
Readiness permits at most20 target-local TCP checks without HTTP. No retry/fallback.
Synthetic usernames and article data derive from this run; private emails/passwords
are generated after permission and remain in private IPC/tmpfs. No old/provider keys.

Each container uses network-none, no published ports, read-only root/code/dependencies,
no capabilities, no-new-privileges, no Docker socket, disabled logs,1CPU/1GiB including
swap/128processes. Only the fixed private host pipe can forward the exact actor,
method, path and payload to target loopback3000; no general internet. Admission240s
plus bounded stop; worker160s and target240s watchdogs. No pulls or installs.

Failure, uncertainty, interruption or stale/changed authority/bytes stops admission.
No implicit cleanup DELETE follows failure. New data/evidence are retained; stop-only
recovery sends no application HTTP. A claimed run never resends. Ownership is verified
before name-based cleanup; collisions stop before resource changes.

Native observations feed the selected M3 adapter, preserving six exact test IDs,
allnine criteria, sanitized expected/observed assertions and host containment/termination
receipts. Two manual/UI criteria remain HOLD and two unselected remain deferred.
Red assertions are unadjudicated; no application-defect conclusion is automatic.
Fresh-process replay verifies durable results without target requests.

Read-only Docker29.9.3 proof passed exact absence, foreign identity, unreachable daemon
and allthree collision cases with0resource changes/HTTP. 74 focused checks passed
in35.328s with0failures/errors/skips. The eight original controlled runtime
cases and full type check are reused only after matching package/worker/runtime bytes.
Docker proof is scoped containment, not complete sandbox or independent audit;
FIT-03 remains OPEN. This packet is one owned synthetic trial, not production approval.

[Exact JSON](operation.proposed.json), [qualification](qualification.json),
[daemon proof](daemon-preflight.json), [source correction](source-correction.patch),
[focused verification](focused-verification.json), [preservation](preservation-before.json).

One explicit decision approves this exact setup, functional test attempt, observations,
stop/recovery and durable report. No new M0/M1/M2-R decision is requested. No inference,
browser/SPA, installation, deployment, commit or push is authorized by this packet.
