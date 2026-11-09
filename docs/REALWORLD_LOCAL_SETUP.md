# Exact proposed local RealWorld API setup

2026-11-09. **Prepared; not authorized, built or started.** No authentic target result
is claimed. The [nine-criterion review](REALWORLD_M0_REVIEW.md) received explicit user
approval; [existing M0](realworld/20261109/m0-approval.json) is approved at sequence 1,
with seven selected and two unselected criteria unchanged. Execution remains disabled.
The original [operation packet](REALWORLD_DISCOVERY_OPERATION.md) is historical;
its then-pending M0 is superseded by that decision, not by an edited evidence record.

## Source compatibility and real blockers

[Read-only source evidence](realworld/20261109/source-readiness.json) records exact
commits, Git blob identities and public image digests; [API tree metadata](realworld/20261109/api-source-tree.json)
binds all source files without fetching a checkout or executing upstream code.

| Component | Verified source / current limit |
| --- | --- |
| Angular `d426ec804f7d035c374aa4a1b48ecdb05a03eb02` | Angular 21.2.12, build/CLI 21.2.10, TypeScript 5.9.3, frozen Bun lock. Proposed Node 22.23.4 fits the [Angular 21 range](https://angular.dev/reference/versions). Requires pinned RealWorld submodule for theme/assets; no build attempted |
| API `428056b3bed0655c0c8bcd0d85739fe33a0748dd` | Locked Nitro 2.13.1, Prisma/client/libsql adapter 7.4.2, libsql client 0.17.0, Bun preset. Proposed Node 22.23.4 fits the [Prisma 7 range](https://www.prisma.io/docs/orm/v7/reference/system-requirements). Bun 1.4.4 is pinned independently; actual build/native compatibility remains unverified |
| SQLite | Both Prisma config and runtime use DATABASE_URL; set the same absolute `file:/data/realworld.db`. Generate Prisma client before Nitro build, and build an empty schema template before private setup. No remote DB or destructive schema push over existing data |
| Authentication | Source handler accepts Token/Bearer; this operation uses **Token only**. Current user returns username plus private email/token, with no role. JWT is signed for 60 days by upstream; local session references and target lifetime are capped to 30 minutes |
| Frontend blockers | API interceptor hardcodes a public API; index loads external icon/font CSS; debug interface returns tokens. Unchanged UI is unsuitable for this operation. No frontend is built or started. Later patch/asset/session/JS qualification must use observed build traffic and keep API tokens at the exact API origin |
| Actual host readiness | Node 22.17.0, npm 11.11.0, Docker CLI 29.9.2 available; Bun absent on host. Existing Docker Desktop executable exists, but Linux engine named pipe is unavailable. It was **not started**. Container-only Bun avoids host installation; actual engine startup/build are blocked on setup authorization |

The container uses the maintained Node 22 patch selected from the official image
definition, pinned by its immutable registry digest; installed host Node is used
only for offline syntax/helper checks. No runtime image has been downloaded.

No tested source incompatibility justifies changing pins. Build success, native
libsql/Prisma behavior, bind reachability and containment remain unknown until an
authorized run. A failed build stops with its actual cause; no host/Bun/public-demo
fallback, dependency upgrade or upstream `make run`/wholesale test suite is allowed.

## Reproducible proposed operation

[Exact machine packet](../examples/realworld/article-ownership/local-setup/setup.proposed.json),
[container recipe](../examples/realworld/article-ownership/local-setup/Containerfile.api),
[bootstrap](../examples/realworld/article-ownership/local-setup/entry.mjs),
[setup/owner-cleanup](../examples/realworld/article-ownership/local-setup/seed.mjs),
[read-only dataset receipt](../examples/realworld/article-ownership/local-setup/state.mjs).
These are trusted setup tools, not generated tests or a replacement for M5.
The [reviewed file hashes](realworld/20261109/setup-review.json) bind the exact packet.

After explicit authorization, Codex can perform these steps; no manual commands are
requested from the user:

1. Start the **existing** Docker Desktop in the background, if needed. No installation,
   WSL provisioning, daemon-policy changes or upgrade. Verify actual Linux engine,
   version >=28 and unused exact container/network/volume names and port 43000.
   Existing data/name/port collisions stop; never replace them or choose another port.
2. Fetch only the pinned public API source. Validate archive path containment, regular
   files and every Git blob against the recorded tree; no hooks/submodule scripts.
   Build a fresh ignored context containing that API and only reviewed tooling files.
   No ATS repository, .env, Models_Apis, private input or host session material enters
   the context. Pull only the two immutable linux/amd64 image digests in the packet;
   frozen dependency installation and explicit upstream prepare/generate/build steps
   occur before secrets exist. Record source/lock/context/recipe/image hashes and errors.
3. Create exactly network `ats-rw20261109a-net` with `--internal`, data volume
   `ats-rw20261109a-data`, private volume `ats-rw20261109a-private`, and container
   `ats-rw20261109a-api`. Publish **127.0.0.1:43000 -> 3000** only. Apply read-only root,
   no-new-privileges, all capabilities dropped, uid 1000, 1 GiB/2 CPU/128 PID ceilings,
   64 MiB tmpfs and no restart. Mount only those volumes; never workspace/Docker socket.
4. Verify actual bindings, permissions and network state before setup HTTP effects.
   API process uid 1000 owns private SQLite data. Setup helper runs as uid 2000, with
   separate mode-0700 `/ats-private`; session files are mode 0600 and unavailable to
   the API uid. Signing value is generated inside entry and passed only to server
   process memory; raw target logs are withheld, with fixed launch/exit diagnostics.
   Server stops after 1800 seconds with five seconds of termination grace.
5. `state.mjs` must report integrity OK and zero User/Article/Comment/Tag rows. Run
   `docker exec --user 2000:2000 ats-rw20261109a-api bun /app/ats/seed.mjs seed` once:
   two fixed synthetic registrations, logins and current-user checks, A's article
   creation, then A's exact returned-slug read. **Eight requests, 30 seconds, 64 KiB
   accepted body per response/256 KiB total; no retry.** Helper body limits are
   detected as stream chunks arrive; they are not a strict socket-byte/memory proof.
   Require two users/one article/one tag/zero comments in a second dataset receipt.
   Export only sanitized public receipts, hashes/counts/statuses and opaque actor refs.

Runtime internal networking blocks ordinary external routing but does not prove
host isolation: Docker [documents access to the bridge host on internal networks](https://docs.docker.com/engine/network/port-publishing/).
No container/host-compromise, all-system egress or M5 qualification is claimed.
Actual engine behavior and allowed origin must be checked; a mocked helper cannot
establish it. No browser, model request, generated code or production data is admitted.

The fixed title/body and fresh dataset make setup repeatable; upstream deliberately
randomizes the slug. Capture and verify that returned value rather than promising a
deterministic slug or identical database bytes. A claim or uncertain write is never
reset/retried. Preserve volumes and evidence; do not delete by title or overwrite data.
Reset requires a separately authorized fresh dataset, not an automatic destructive reset.

Owner cleanup is prepared as a separate explicit action: verify A, DELETE only the
receipted slug, confirm same-slug 404 (**three requests, 30 seconds, no retry**), then
stop the exact container. Keep evidence/volumes. Do not clean up before the intended
read-only observation, or run B mutation attempts under setup permission.

## ATS API and SPA continuation

[Pure response adapter](../app/core/realworld_api.py) now checks current username
without inventing a role, discards the protocol's exact `user.token` field, rejects
other private echoes, and compares fixed article projections to independent expected
values. Mismatches retain actual values and never correct the oracle or pass a
criterion. It performs no HTTP, browser, file, grant or approval operation.

It is **not yet an admitted RealWorld dispatch path**. After setup is authorized and
actual receipts exist, extend the existing scope-consuming numeric HTTP/claim/custody
path with that exact application profile and legitimate operator admission. Preserve
the original fixture profile, exact credential audience and six-GET/one-attempt
budget. Bind returned slug, build/data/reset and A/B identities to reviewed scope;
keep original functional steps visible and mark setup predecessors by their receipts.
No fixture review is promoted into live authority. API evidence must not claim UI,
creation coverage from a GET, ownership denial, cleanup or complete criterion coverage.

Only after that observation works, qualify rendered Angular with a source-reviewed
local API patch and asset inventory grounded in its actual build/traffic. The current
static browser remains unchanged; do not enable unrestricted JS/networking or bypass
M5. Real scenarios/POM follow their existing explicit M1/M2/M2-R and execution gates.
