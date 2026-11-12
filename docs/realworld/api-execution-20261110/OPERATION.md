# One bounded RealWorld API execution

**PROPOSED; authority not issued; RealWorld not started.**

Packet: `sha256:47c9ba4672f2dc9118f3a80736ba07d3fea66aa83953990ba4e696e77a080d7e`

Package: `sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd` — unchanged10files/six API tests.
M0 project/approval1, M1 approval1, M2-R approval2; all existing decisions remain.

| Exact new resource | Identity |
| --- | --- |
| Target | `ats-api-022f8ec1-34f-target` |
| Worker | `ats-api-022f8ec1-34f-worker` |
| Dataset volume | `ats-api-022f8ec1-34f-data` |
| Run / fixture | `022f8ec1-34f1-448a-9dde-6c786aa4defa` / `c2f8d3eb-1032-4258-9cf1-e4a9ab54941f` |
| Immutable image, both containers | `sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b` |
| API origin | `http://realworld-api:3000` inside the worker only |

Assigned Docker IDs will be checked and bound after these exact named resources
are created. Existing names/volumes cause refusal; old resources are never reused.
No ports, bridge network, Docker socket, host secrets or general egress are exposed.
Both containers use network-none; a fixed local proxy and private Docker-exec pipe
forward only the exact approved operations to target-container loopback3000.

One attempt permits **13 target HTTP requests**: two fresh synthetic account
registrations; A/B login and current-user checks; A article create; B delete-denial
and survival read; B update-denial and original-body read; A delete and404 read.
The worker makes11 local proxy requests. Readiness uses at most20 target-local TCP
connections without HTTP. No retries, fallback, reseeding or second run.

Actor usernames and article values derive from the run identity. Private synthetic
emails/passwords are generated only after permission, supplied through private IPC,
and never enter arguments, environment, logs, reports or Git. Returned tokens remain
private. Credentials from Models_Apis or old sessions are not accessed.

Each container is limited to1CPU,1GiB including swap and128 processes; root and
code/dependency mounts are read-only, capabilities dropped, no-new-privileges and
logging disabled. Admission window240seconds plus bounded safe-stop time; worker
watchdog160seconds and target watchdog240seconds independently bound processes.
The pinned bootstrap is reused with a small signal watchdog, not a rebuilt app.

Failure, interruption, stale authority, changed bytes, excess requests or wrong
actor/path/body stops admission. No implicit article DELETE occurs after failure.
Processes stop; the new volume and immutable receipts remain for investigation.
A consumed claim without results is uncertain and cannot resend. Explicit cancel
and recovery commands can stop only this exact run; recovery sends no application HTTP.

Native results feed the selected M3 adapter and durable JSON/Markdown reports with
all six test IDs, all nine criteria, original expectations, sanitized responses,
actor/resource checks, build/approval identity, timing and resource samples. Two
manual scenarios stay HOLD; two criteria stay deferred. A failure is not automatically
a confirmed application defect. Fresh-process replay performs no sends.

Qualification: eight network-disabled fixture cases passed; full TypeScript checking
passed; 69 targeted Python checks passed in28.849seconds.
These are controlled fixture results, not genuine application test results.
Docker is a scoped process/network boundary, not a complete security sandbox.
FIT-03 independent review remains OPEN; no independent/human code-audit attestation
or production qualification is claimed. The request is one synthetic-owned trial.

[Exact packet](operation.proposed.json), [qualification](qualification.json),
[targeted checks](focused-verification.json). Docker controls follow the
[official run reference](https://docs.docker.com/reference/cli/docker/run/) and
[none-network behavior](https://docs.docker.com/engine/network/drivers/none/).

One operator decision is required: approve this exact packet for one actual setup,
test execution, bounded state observation, stop/recovery and durable reconciliation.
This does not authorize inference, browser/SPA work, deployment, commit or push.
