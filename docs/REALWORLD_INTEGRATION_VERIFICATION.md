# RealWorld API integration: implemented, target ingress blocked

2026-11-10 local continuation from `0e247ce4c90aa68d80281daa6f1a94224f0c63b9`.
The [local checkpoint](CHECKPOINT_2026-11-10_REALWORLD.md) preserves this implementation;
its verification record captures pre-commit HEAD/empty index. No push. The pinned API image built and its
server listened inside the authorized disposable container. **No application HTTP
request, seed attempt, authentic identity/article observation or API admission occurred.**
Docker did not materialize the configured localhost port on the approved internal
network. The exact container is stopped; both volumes and all evidence survive.

## Human authority and actual target result

The user approved [all nine exact M0 criteria](REALWORLD_M0_REVIEW.md), including the
inferred retained-body/article-survival expectations. Existing `review-baseline`
recorded `sha256:ad98870b238cdd2975550e66ca5c28803ca3112245a0ce327f6b4ed6543ad2c6`
at sequence 1; seven selected/two unselected criteria are unchanged. The same project
reports `scenarios_required`, execution disabled. No RealWorld M1 plan exists.
[M0 receipt](realworld/20261109/m0-approval.json).

The reply ?do the best possible implementation? answered the exact API-only setup
question bound to `sha256:5994356522f14f3df1e667292bdd78dcb2327cabd981c4aa4c570fa9e6c6bfe3`.
[Authorization](realworld/20261109/setup-authorization.json) preserves its limited
context. The original [11-file setup packet](REALWORLD_LOCAL_SETUP.md) is unchanged;
its prepared/not-run text describes the proposal at review time, not current status.

- Verified the pinned API archive against all 62 Git blobs; no source substitution.
- Built locked Nitro/Prisma/Zod with immutable Bun 1.4.4 and Node 22.23.4 images in
  168.578 s. Image `sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b`.
- Started exact container `0cd51adc9427bd84852df561aa8636cbbf9d85e498bee5953b7268064223d40e`.
  The internal server accepted TCP at port 3000. No HTTP was sent.
- Configured `127.0.0.1:43000 -> 3000`, but actual ports were `{"3000/tcp":[]}` and
  host TCP timed out. Network remained internal/IPv6 disabled/no default IPv4 route.
- Observed uid 1000, read-only root (`EROFS`), zero effective capabilities,
  `NoNewPrivs=1`, SQLite uid 1000/mode 0600, private directory uid 2000/mode 0700
  inaccessible to the server uid. SQLite integrity was `ok`; all four table counts
  were zero. No seed claim/session file existed.
- Stopped only this container. Volumes/network/image and Docker Desktop remain.
  This is not complete host isolation or operational M5 qualification.

[Build](realworld/20261109/api-build.json), [actual containment/empty-state evidence](realworld/20261109/runtime-network-stop.json),
[stop receipt](realworld/20261109/target-stopped.json), [narrow recovery packet](REALWORLD_NETWORK_BLOCKER.md).
No accounts/article/tokens, dataset reset, cleanup request or network expansion occurred.
The eight-request setup allowance was not exercised.

## Implemented product capability

Additive `owned-loopback-realworld-api-v1` consumes exact prepared onboarding/scope,
original source-pinned onboarding, independent setup receipt and approved M0 sequence.
Product commands `prepare-application-api` and `review-application-api` bind the digest;
existing workflow `discover_application_api` accepts a trusted lazy private resolver.
Fixture review cannot become owned-target authority. No new provider/ledger/storage
subsystem or M0-M5/graph/cursor migration was introduced.

It permits two distinct Token actors, exact `/api/user` identity reads and one
receipted article path, at most six GETs/30 s/64 KiB per response/256 KiB total.
Identity uses source-backed username, not an invented role. Numeric loopback
socket/peer/Host, redirect/method/status/content/size/deadline and M0 guards reuse the
existing HTTP boundary. No browser/JS/resource/frame/WebSocket/service-worker path exists.

A durable exclusive claim precedes resolution. The fixed child uses private stdin,
minimal environment and original deadline; immutable results bind actors/rules/requests.
Fresh-workflow replay uses no resolver/process/network; a missing result stays unknown,
never retried. Returned tokens remain private, are never adopted for requests, and
later echoes are denied. No email/token/raw response export. Article mismatches retain
actual and independent expected values; no hidden oracle correction or criterion/UI/
ownership-denial pass. This works against controlled real local HTTP/child processes,
**not yet the authentic target**. Legacy crawler and static-browser authority are unchanged.

## Verification and independent review

| Check | Actual final result |
| --- | --- |
| `test_realworld_api.py` | 14 passed, 0.290 s |
| `test_realworld_setup.py` | 9 passed, 0.796 s; synthetic module/fetch/files only |
| `test_application_onboarding.py` | 14 passed, 9.246 s |
| `test_application_api_discovery.py` | 13 passed, 37.828 s; controlled real HTTP/children |
| `test_scoped_discovery.py`, focused | 24 passed, 100.483 s |
| Frozen integration regression | 640 executed once; 2 failures, 0 errors/skips; 1696.672 s wall; 172 unchanged source hashes, all original 604 test IDs preserved |
| Same scoped module, after concurrent workers stopped | 24 passed, 106.766 s test time; same 172 hashes |

Focused commands use `.venv/Scripts/python.exe -B -m unittest discover -s tests -p
<module> -v`. Full run uses two disjoint inventoried groups with external connects/
provider-file opens denied. **No clean full regression or release GO is claimed.**
Failures: old out-of-scope browser case returned unknown rather than denied/failed;
old slow-header case returned `DISCOVERY_DEADLINE` rather than
`DISCOVERY_DEADLINE_UNKNOWN`. Concurrent timing/phase interference is a hypothesis,
not a confirmed cause. No budgets/assertions were weakened. The isolated pass does
not erase the failed full run. Resolve qualification before SPA/release; do not
blindly repeat a 28-minute suite. [Durable inventories/logs](realworld/20261109/regression/README.md).

An earlier full attempt was interrupted, not passed, when a focused version-fixture
error was found; `tmp/realworld-integration-20261109/full-regression/interruption.json`
is preserved. Other corrected failures: private-binding shape validation, numeric
fixture origin, internally consistent negative-test receipt digests, and an old test
reading the real pending-M0 workspace. That test now builds an isolated pending
fixture with the same `BASELINE_NOT_ACTIVE` assertion plus sequence-zero/no-effect
checks. Windows Playwright pipe denial was separately reproduced before process
access. No old evidence or real approval was reversed to satisfy a test.

A separate read-only Codex reviewer found no reproduced operational blocker in the
new API path and independently probed fresh-token privacy. It found boolean receipt
version acceptance; explicit integer validation and a permanent regression fix it.
[Review](realworld/20261109/api-security-review.json). No independent human audit or
operational grant is implied; FIT-03 remains OPEN.

## Preservation, limits and next operation

[Preparation-only record](realworld/20261109/verification.json) is historical;
[final preservation record](realworld/20261109/final-verification.json) owns current checks.
Original cart call is consumed with 10000 micro-USD unknown-cost hold; both cart plans
remain pending M1. Provider credentials/Models_Apis were not accessed. No inference,
generated execution, Angular build/rendering, deployment, push or live
API admission occurred. Pinned Angular still has public-API hardcoding, external
font/icon resources and a token-returning debug interface; unchanged SPA is unsuitable.

CAP reconciliation: WORKFLOW/HITL completed explicit M0 and additive API preparation/
review; AUTHENV/EXT gained Token/username observation with real local transport tests;
DATA/OBS/RECOVERY gained private projections, attributable custody and no-send replay.
API build compatibility is demonstrated; authentic response behavior is not. All 19
owner rows/requirements remain; no full CAP/release gate closes.

Blocked: approved target host ingress; no setup receipt means no legitimate API
admission. Due: qualify fixed ingress, amend the exact setup packet, obtain setup
approval, then seed and perform the bounded identity/article observation. Cart M1
review remains due. SPA waits for authentic API success and its asset/transport/M5
qualification. FIT-03/04/05/09/10/12/14, broader FIT-06, legacy F01-F17 and M5/P2 remain
open. No POM/generated execution begins here.
