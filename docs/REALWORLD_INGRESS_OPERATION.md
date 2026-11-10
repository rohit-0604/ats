# Exact revised RealWorld ingress and setup operation

2026-11-10. **Prepared and independently reviewed; awaiting explicit operator approval.**
No new Docker resources/start, seed, model call or authentic observation occurred.
Starting HEAD `90980cf4bb323bfe8645acba093001e90d785812`, clean tree/index before this diff.
[Machine packet](../examples/realworld/article-ownership/local-setup/ingress.proposed.json),
[exact file/digest review](realworld/20261110/ingress-review.json),
[starting-state verification](realworld/20261110/starting-state.json).

## Chosen change and alternatives

Preserve the existing stopped container, its two empty volumes, image and internal
network. Create only `ats-rw20261110-gw-api`, `ats-rw20261110-gw-data` and
`ats-rw20261110-gw-private`, using the already-built exact image and existing internal
network. No pulls, rebuilds or installs. Fresh explicitly reviewed resources avoid
restarting an exclusive-create bootstrap on its already-created database. This is
not deletion, reset, replay or replacement of any prior resources.

Publish **no container ports**. For the separately admitted observation, a fixed host
gateway binds only `127.0.0.1:43000`; each allowed GET enters the exact container via
one private `docker exec -i --user 3000:3000` pipe. The trusted helper contacts only
container `127.0.0.1:3000`. It cannot accept arbitrary destinations, redirects, methods
or paths. The container gains no new network attachment/default route or Docker
socket/host mount. Server uid 1000, private setup uid 2000 and pipe uid 3000 stay distinct.
Original read-only/cap-drop/no-new-privileges/CPU/memory/PID/tmpfs/lifetime controls remain.

Ordinary/host networking would widen the boundary. A dual-homed network gateway
would add egress/firewall qualification. The fixed private-pipe ingress reuses the
existing HTTP scope and target image without either expansion. Docker documents
[default bridge egress/port behavior](https://docs.docker.com/engine/network/drivers/bridge/)
and [exec private stdin/user/lifecycle semantics](https://docs.docker.com/reference/cli/docker/container/exec/).
These docs do not prove this host's behavior; actual native-pipe proof is still due.

## Two distinct approvals and bounded effects

1. **Revised setup approval:** exact new container/two volumes above; reuse existing
   internal network and image `sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b`.
   Verify actual configuration, original container still stopped, no published ports,
   no default route, private volume inaccessible to server/pipe uids, empty/integrity-ok
   SQLite, and M0 approved sequence 1. Name/port/state mismatch stops; no replacement.
   Existing seed helper is unchanged, including `rw20261109a` synthetic identities/data;
   its original seed was never attempted. Run exactly the existing eight setup requests
   once as uid 2000: A register/login/current-user, B register/login/current-user,
   A creates the fixed article, GET the returned slug. Capture that slug; never guess.
   Preserve original one-attempt markers and all uncertain effects. No automatic retry.
2. **Separate observation authorization:** only after successful setup and independent
   receipt, use existing `prepare-application-api` and exact `review-application-api`.
   Scope binds actual source/image/data/reset/receipt, actor/session handles and captured
   slug. Four current-user verifications and two same-article reads, at most six GETs,
   original 30-second deadline/64-KiB body/256-KiB aggregate. No UI or mutation tests.
   A trusted resolver reads private sessions into process memory only after the durable
   original ATS claim; gateway uses that same resolved cache, never fresh credentials.
   At actual pipe dispatch, existing authority guards recheck M0/review, original
   claim/launch/deadline, terminal status, path and session audience/expiry.

No raw key/token, email, password, HTTP body or session file enters source, arguments,
logs, reports or evidence. Responses travel privately; only existing validated ATS
projections/receipts enter immutable custody. Header/status metadata is preserved;
non-200/download/encoded responses use an empty relayed body and stop without following.
Non-ASCII/malformed headers and helper/runtime faults fail closed. No new model grant.

After observation, compare dataset evidence before/after, export authentic projections,
restart/replay with resolver/process/network denied, stop only new gateway/container,
and retain all volumes/results. Do not run owner cleanup/delete without separate approval.
If runtime/identity/transport/budget/authority fails, stop and record actual uncertainty.
A dispatched read cannot be rolled back. Local interference remains possible; loopback
is not user/OS isolation or operational M5 qualification.

## Actual verification and remaining gates

[Focused evidence](realworld/20261110/gateway-verification.json): nine tests passed in
8.723 s with actual controlled loopback HTTP, actual Node helper and existing ATS child.
Exact review -> four identity checks -> two article projections -> immutable result ->
fresh-workflow replay with zero new effects. Includes wrong routes/methods/framing,
redirect, oversize, IPC body sizing, request cap, timeouts, terminal guard and cleanup.
[Separate review](realworld/20261110/independent-gateway-review.json) found/fixed concrete
IPC/lifetime/metadata/cleanup issues and independently rechecked maximum envelope and
no-late-dispatch. Scoped GO, not a human audit; FIT-03 remains OPEN.

The original 172 tested source hashes and original 11-file setup closure remain
unchanged. Historical full result is **640 executed, two unresolved failures**, followed
by unchanged isolated scoped-module 24-pass. No new full suite, no clean-full claim.
Native Docker-exec, actual target identity/article behavior and new topology remain
NOT DEMONSTRATED until authorized. Genuine new target requests so far: **zero**.

The [current capability table](ENTERPRISE_READINESS.md) preserves all 19 owners,
M0-M5, domain workflows, F01-F17 and standing product scope. No POM/SPA/UI/agent work,
new provider/orchestration/storage subsystem, generated execution or push is included.
After authentic API evidence, the single next slice is grounded RealWorld scenario
planning/evaluation under legitimate model allocation and M1 review. Reviewed POM,
qualified execution, causal diagnosis/repair, evolution/UI and generalization remain
required later; API reads do not establish them.
