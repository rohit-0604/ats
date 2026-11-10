# First authentic RealWorld API observation

2026-11-10. **Completed against the pinned self-hosted application. ATS is not end-to-end.**
Starting HEAD `90980cf4bb323bfe8645acba093001e90d785812`, initially clean worktree/index.
The local checkpoint containing this result preserves the reviewed source/tests and
nonsecret evidence; runtime databases/sessions/volumes remain excluded. No push.

## Actual product result

The user separately authorized exact revised setup and bounded observation at
`sha256:b45bc1ca0bfe2d608132bd7e047a79811770bb5d3439b78acb8759aea3d8768c`.
[Authorization](realworld/20261110/operation-authorization.json),
[independent topology review](realworld/20261110/topology-independent-review.json).
The immutable [reviewed proposal](REALWORLD_INGRESS_OPERATION.md) retains its original
pending status; these new receipts record its actual authorization/execution.

**14 authentic HTTP requests:** eight one-attempt setup requests (A register/login/
current-user, B register/login/current-user, A article creation and returned-slug read),
then **six admitted ATS GETs** (four current-user checks and two same-article reads).
No retries, unapproved paths, mutation tests, cleanup DELETEs, browser or model call.

| Verified observation | Actual result |
| --- | --- |
| Member A username | `ats_author_rw20261109a` |
| Member B username | `ats_other_rw20261109a` |
| Captured returned article slug | `ATS-article-rw20261109a-0a68c595` |
| Title | `ATS article rw20261109a` |
| Description | `Synthetic ownership evaluation` |
| Body | `Synthetic article body` |
| Author | Member A |
| A/B article projection comparisons | Both match the independently supplied expected fields |
| ATS observation duration | 3.207 s wall, including child/pipe work; not an isolated API-latency metric |
| Observed response bodies | 1,940 bytes across six GETs |
| Dataset | 2 users, 1 article, 1 tag, 0 comments; serialized digest/counts unchanged by observation |

[Public setup receipt](realworld/20261110/setup-public.json),
[actual response projections](realworld/20261110/actual-observation.json),
[dataset comparison](realworld/20261110/observation-dataset.json).
There is no invented role, oracle correction, UI/ownership-denial assertion or criterion
pass. RealWorld M0 remains approved sequence 1, seven selected/two unselected unchanged.
No RealWorld M1 plan exists; existing cart plans remain pending; execution stays disabled.

## Authority, evidence and real network path

Existing product `prepare_application_api` -> exact `review_application_api` -> original
claim -> lazy private resolver -> fixed child -> real loopback/private-pipe reads ->
immutable outcome was exercised in the existing project/store/thread. The delegated
operator review is explicit authorization, not a fabricated human audit or M1 decision.
Review ID `b6a1ed72-3a11-484d-8e79-ad61e6b71675`, API packet
`sha256:c64882b56097f29512cd219644e4047509d71915bbaa167fc2d873e038869f98`.
[Exact actual review/scope](realworld/20261110/actual-api-review.json).

The new target uses the existing pinned image and unchanged internal-only network,
with no published container ports. A host gateway bound only `127.0.0.1:43000`;
uid 3000's fixed `docker exec` helper reached only container `127.0.0.1:3000`, GET-only
and exact reviewed paths. It carried credentials/responses through private IPC, never
arguments/logs/raw custody. Before actual sends, existing authority guards rechecked
M0/review, original claim/launch/deadline, terminal state and bound session/expiry.
Returned tokens were not adopted. No provider key or Models_Apis access occurred.

Actual checks observed no default IPv4 route, read-only root, zero capabilities,
no-new-privileges, exact CPU/memory/PID limits, private uid-2000 directory unreadable
by server uid 1000 or pipe uid 3000, and database unreadable by uid 3000.
[Running containment/empty-state evidence](realworld/20261110/actual-readiness.json),
[actual gateway counters](realworld/20261110/gateway-actual.json).
This establishes this fixed native Docker-pipe operation, not unrestricted Docker
network safety, per-user host isolation, service-worker/browser transport or M5.
Local interference remains possible; an already dispatched read cannot be rolled back.

Fresh ProductWorkflow/Workspace reopening returned the identical durable result with
process and resolver calls explicitly denied, after gateway shutdown: **zero additional
requests**. [Replay evidence](realworld/20261110/actual-replay.json). The result reference
and original claim/launch are retained in the existing ignored operator workspace.
No deliberate live crash or exactly-once target-write guarantee is claimed.

The gateway is closed and new container
`e7a2f14e21b7090aa3cdef4abb79352ab248df1fd51deafc6089ddc48dcf0887` is stopped.
New volumes `ats-rw20261110-gw-data` / `ats-rw20261110-gw-private` retain the dataset
and private session material. All old resources remain untouched/stopped.
[Final containment](realworld/20261110/final-containment.json),
[stop receipt](realworld/20261110/target-final-state.json). Stop exit code 2 is recorded;
the fixed bootstrap maps signal/nonzero child termination to 2, so it is not evidence
of an application defect. No restart, reset, volume removal or article cleanup occurred.

## Verification and limits

Nine focused gateway tests passed in 8.723 s using actual controlled HTTP, Node and
ATS child processes. Independent Codex review found/rechecked fixes for IPC sizing,
stdout lifetime, metadata preservation and late dispatch after close. It independently
accepted a 103,817-byte maximum envelope and reproduced zero dispatch after close.
[Focused verification](realworld/20261110/gateway-verification.json),
[review](realworld/20261110/independent-gateway-review.json). FIT-03 remains OPEN;
this is not an independent human audit or operational worker qualification.

During setup, Docker's trailing empty environment-name formatting line initially
stopped pre-start metadata validation. No seed had occurred. The parser correction
continued the same `created` container, without resource recreation/reset or write
retry. Both [initial stop](realworld/20261110/setup-failure.json) and
[exact-parent continuation](realworld/20261110/created-parent-continuation.json) survive.
A new test initially compared ProductError display text to its symbolic code; the
assertion was corrected to check `.code` exactly, without changing production guards.

The historical full result remains **640 executed, two unresolved failures**, zero
errors/skips, followed by separate unchanged scoped-module 24-pass. No full rerun or
clean regression claim. Original 172 source/test/example hashes and old 11-file
setup closure remain unchanged; new gateway files are separately fingerprinted.
The two old browser/slow-header status-classification failures still block broader
SPA/release qualification; no unproven causal explanation was substituted.

## Exact next product slice

The [current capability table](ENTERPRISE_READINESS.md) and existing 19-owner register/
tracker preserve the complete product scope. Native cart call remains consumed with
10000 micro-USD unknown-cost hold, original AI coverage 2/5; its operator revision is
separate and both plans remain pending. No further model authority was allocated.

Next single slice: source-grounded RealWorld scenario design and independent coverage
evaluation through M1, using these approved requirements and genuine API evidence.
A real model call needs a legitimate fresh finite allocation/disclosure/authorization
that preserves consumed authority and unknown holds. No fabricated grant or automatic
call. UI details stay unresolved until separately qualified. Stop at human M1 review.
Real multi-file POM/M2/M2-R, isolated execution/M5, evidence-based diagnosis, preserving
repair/oracle change review, operator UI and a second unrelated target remain required.
No SPA/POM generation/execution/UI/agent framework was begun in this session.
