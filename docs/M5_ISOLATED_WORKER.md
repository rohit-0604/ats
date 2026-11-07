# M5 - Isolation, Artifact Closure and Trusted Worker

Revision **M5-SPEC-2026-11-06-v1**. Status: **APPROVED for staged delivery; P1 offline only**.
C31 (2026-11-07) explicitly approves this revision, M5-D01..12, M5-AC-01..40 and the
additive lifecycle V2/successor design. Only P1 implementation and one reviewed local
checkpoint are authorized. [M5 verification](M5_VERIFICATION.md) owns actual implementation,
offline results, remaining I/L obligations and P2 prerequisites. No execution, operational
cutover, provisioning, image build, installs, external access, push or deployment.
The preserved design and P0 inspection record below describe staged obligations;
approval is not qualification or evidence that any proposed platform control works.

## Baseline, scope and evidence

Start: clean main/index at `d56859f2e4ff7ce6bd71a2662d65b8cfbd5deb5c`, parent
`bf0011ac9587fedb82f8df214206a76e84c4f3cf`; one ahead of the local origin/main ref.
Origin is `https://github.com/rohit-0604/ats.git`. No fetch or live remote claim here.
[M4 verification](M4_VERIFICATION.md) records **279 passed in 210.154 s, zero
failures/errors/skips**, including the actual-process guard gate. These are historical
results, not rerun for this documentation task. M0-M4 remain implemented offline.

Specify one qualified execution profile, immutable closure evidence, an explicit
versioned lifecycle bridge, host-observed receipts, bounded private evidence and
actual stop/disposal verification. Continue the existing modular application; no
fleet, broker service product, universal test IR, plugin system or new agent framework.

Non-goals: modify M0-M4 V1 contracts, connect the legacy graph/runner, enable arbitrary
URLs or public execution, implement providers/generation/POM/UI/Lab/telemetry products,
automated repair, production auth, source builds, subset/shard/repeat execution, new
framework adapters, hosted multitenancy, cloud deployment or production certification.
Lab guest execution is an increment of CAP-AUTHENV, not completion of its required
protected-role/tenant/session modes. All 19 [delivery owners](ROADMAP.md#persistent-capability-delivery-tracker)
and [first working-product obligations](ROADMAP.md#first-controlled-working-product-gate) remain.

| Inspected authority | Finding relevant to M5 |
| --- | --- |
| [M2 contracts](../app/artifact_contracts.py), [specification](M2_ARTIFACT_PACKAGES.md) | Exact manifest/raw payload digests, roles, explicit test/configuration sets and assertion byte references; closure_status is unverified. Equality of bytes proves custody, not executability. |
| [M2-R service](../app/core/package_review_service.py), [review/race contract](M2R_DURABLE_REVIEW.md#fresh-effective-review-and-race-limits), [verification](M2R_VERIFICATION.md) | Effective baseline/plan/whole-package review and exact parent decision tokens; observation alone is not dispatch permission. |
| [M3 contracts](../app/result_contracts.py), [reader](../app/core/playwright_results.py), [verification](M3_VERIFICATION.md) | Data-only Playwright Test JSON 1.58.2; provenance only synthetic/untrusted_import; exact expected pairs, retries and gaps. No worker trust or business-support upgrade. |
| [M4 contracts](../app/lifecycle_contracts.py), [service](../app/core/lifecycle_service.py), [store](../app/core/lifecycle_store.py) | Only SyntheticDispatcher, synthetic-v1 executor, .invalid targets and offline-only grants. Strict V1/schema fingerprint. T, reservations, guards, epochs and uncertainty are implemented; real dispatch is intentionally refused. |
| [Legacy evaluator](../app/core/evaluator_engine.py), [configuration](../app/config.py) | Inherits os.environ, uses local npx/shared files, rewrites code and matches titles/substrings. Importing config loads dotenv/creates directories. None is a worker integration seam. |
| [Node manifest](../playwright_project/package.json), [lock](../playwright_project/package-lock.json), [config](../playwright_project/playwright.config.ts), [Python requirements](../requirements.txt) | ^1.58.2 manifest, lock v3 resolves Playwright 1.58.2; optional fsevents has an install script. Legacy config contains executable TS, HTML reporter and environment inputs. Python lower bounds and this lock do not identify a Linux worker image. |

Apply [ADR-04](adr/04-isolated-execution.md), [ADR-06](adr/06-persistence-replay.md),
[F01-F05](AUDIT_FINDINGS.md#p0-findings) and F07/F09/F10/F11/F12/F13/F14/F17.
Full ADR statuses stay PROPOSED beyond approved subsets; no legacy finding closes here.

## Threat model and platform choice

Trusted: the local human operator, Windows administrator/hypervisor, authenticated
controller, narrow host supervisor, qualified image/toolchain and policy/receipt code.
Guest supervisor is trusted against an ordinary restricted guest process, not an
independent witness to a compromised guest kernel. Generated TS, config, imports,
fixtures, dependency contents before qualification, documents, DOM, reports, attachments,
guest messages and imported receipts are untrusted. Review does not make code safe.

Protect authority databases, workspace/home/provider secrets, host processes/sockets,
VM management, receipt keys, other projects/runs/accounts, LAN/Internet/metadata services
and Lab state outside the exact granted mutation scope. Contain Node, compiler, loader,
configuration/collection code, reporter, Chromium renderer/network/utility processes,
crash handlers and arbitrary descendants. A browser context is not this boundary.

Adversary may execute arbitrary guest-user code, forge reports, spawn/detach children,
flood outputs, exhaust resources, probe paths/networks and exploit application/browser
bugs. Host admin/operator compromise, hypervisor escape, hardware side channels and
hostile same-user control-plane tampering are not solved. These limits require patched
hosts, independent review and a dedicated host before broader use; they do not excuse
missing ordinary file/network/process denials. Target effects cannot be undone by stop.

Read-only local observations (2026-11-06): Windows API build 26200; registry edition
Professional, DisplayVersion 25H2, build 26200.9711 (ProductName still says Windows 10
Pro, so do not infer a marketing edition from that value). docker.exe/wsl.exe and
Hyper-V Get-VM/New-VMSwitch/extended-ACL/Stop-VM commands exist; vmms/vmcompute/hns
report Running. CIM OS/hardware query returned Access denied. No VM, Docker daemon,
WSL distribution, browser or target was started/queried. Hardware capacity, privileges,
guest kernel, transport, switch ACL behavior and image reproducibility remain unproven.
Local node_modules metadata says Playwright 1.58.2 and Chromium revision 1208,
145.0.7632.6; this is not an installed-browser or Linux compatibility test.

| Alternative | Benefit / limitation | Proposed disposition |
| --- | --- | --- |
| Host process with env filtering, restricted account/Job Object | Smallest implementation; account ACLs/job limits can help, but require separate filesystem/network/secret policy and do not isolate the developer workspace by default. Job termination is not target rollback. | Reject as the generated-code boundary. Keep execution disabled instead of a permissive shortcut. |
| Ordinary Docker/WSL environment | Convenient tooling; shared kernel/daemon, mounts, host integration and network policy need explicit analysis. A root browser or Docker socket can defeat intended restrictions. | Not qualified; no Docker Desktop/default WSL fallback. Dedicated hardened container host is a later separately tested profile. |
| Windows Sandbox | Disposable environment; networking and mapped-folder controls exist, but default network access is not exact target authorization and this TS/Linux profile is not qualified there. | Not the first profile; needs its own automation, egress and evidence proof. |
| Disposable Linux VM on local Hyper-V | Separate guest boundary; Windows tools observed. Private switch can exclude host/external IP networking, host can observe power-off. More startup/image/transport engineering and local privileges. | **Recommended pilot candidate**, conditional on the platform gate below; no claim that it is already enforceable on this host. |
| Dedicated remote VM/managed sandbox | Removes developer-host proximity; may simplify provisioning, but adds remote authentication, network/receipt trust, costs and cancellation failure domains. | Future alternative if local feasibility fails; no vendor selection or reuse of local SQLite guards across the network. |

This recommendation is an inference from the narrow owned-Lab goal and observed tools,
not a platform certification. Microsoft documents the [VM security boundary](https://www.microsoft.com/en-us/msrc/windows-security-servicing-criteria),
[Hyper-V hardening and unsafe VHD mounting](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/plan/plan-hyper-v-security-in-windows-server),
and [private-switch connectivity](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/plan/plan-hyper-v-networking-in-windows-server).
Docker's [security model](https://docs.docker.com/engine/security/) requires attention to
kernel, daemon and configuration; Playwright's [image guidance](https://github.com/microsoft/playwright/blob/main/docs/src/docker.md)
warns about untrusted sites/root browser execution. Windows Sandbox [configuration](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/windows-sandbox-configure-using-wsb-file)
does not by itself supply ATS target policy. These current platform references are not
version-specific Playwright 1.58.2 qualification.

## Consequential decisions

| WHAT | WHY / HOW | Alternatives, trade-off and falsification |
| --- | --- | --- |
| M5-D01 Qualify one disposable VM profile | Fresh Linux x64 guest per validation or execution invocation; host controls image, switch and termination. Exact profile evidence required before availability. | Disabling execution is simpler and remains the fallback. Container/remote alternatives above need their own tests; failed platform denials stop this candidate. |
| M5-D02 Version the execution bridge explicitly | New V2 lifecycle records/service/identified successor ledger, described below; preserve all completed V1 readers/false fields/fixtures. | Flipping a flag or accepting a custom M4 dispatcher contradicts actual code. Separate nontransactional worker budgets would split authority. Approval must explicitly include V2, not silently change M4. |
| M5-D03 Bind closure to package and environment | A separate ClosureEvidenceV1 binds original bytes, resolved files/dependencies, collection and installed profile; M2 assessment remains unverified. | Hash-only readiness is cheaper but misses helpers/config/discovery. Unknown resolution or different environment invalidates qualification; never patch approved bytes. |
| M5-D04 Curate dependencies outside per-run execution | Exact reviewed lock plus platform-resolved inventory/image hash; no per-run install, npx download or arbitrary build scripts. | Online installation is flexible but increases attack/availability surface. New dependency/native addon requires a newly qualified image and package review. |
| M5-D05 Enforce egress outside generated code | Private switch, host-owned port ACLs and no other NIC/gateway; only pinned owned-Lab address/port. Guest/browser filters add diagnostics. | Browser interception misses Node, subprocesses and WebSockets. L3/L4 policy cannot enforce arbitrary application actions; narrow disposable Lab grants acknowledge that limit. |
| M5-D06 Keep management/keys outside the guest | Host-local authenticated supervisor; exact VM-ID-bound Hyper-V socket frames; host authenticates receipts with a key never sent to the guest. | Guest-signed lifecycle claims can be forged after guest compromise. A general guest agent shell/API is unnecessary; transport failure blocks qualification. |
| M5-D07 Preserve T and durable uncertainty | Guard authority through V2 T; persist host acceptance/start intent before VM launch; duplicates query status, never start again automatically. | A network send cannot share a SQLite transaction. Post-T/pre-first-effect revocation race remains; missing acknowledgment is not proof of no effect. |
| M5-D08 Stop the whole environment, then dispose | Cancel network access, request bounded guest stop, force VM off if needed, confirm host state and dispose invocation storage. Preserve gaps and unknown target effects. | Killing Node or expiry alone is simpler but leaves browsers/children. Failed stop holds the project slot; failed disposal quarantines capacity. |
| M5-D09 Authenticate custody, qualify claims by source | Host-observed VM states/evidence digests are distinct from guest/runner claims. Keep M3 V1 untrusted_import and attach a new verification envelope. | A trusted_worker enum alone would overstate report honesty; arbitrary JS can fake JSON or reporter messages. Host receipt does not prove assertions ran honestly. |
| M5-D10 Bound private evidence before publication | Byte-framed transfer, controller-selected object IDs, digests, quotas, local access/retention and explicit sanitized derivatives; no HTML execution. | Raw shared folders/reporter HTML are convenient but cross trust boundaries. Redaction cannot guarantee arbitrary secrets are absent; authenticated modes need a later evidence policy. |
| M5-D11 Separate implementation from execution qualification | Offline contracts/fake transport tests first, then separately authorized platform/adversarial fixtures, then owned-Lab journey. Independent review required before enabling actual generated execution. | Offline tests alone cannot establish isolation. Full product features are not prerequisites to prove VM denials, but unresolved control failures are real blockers. |
| M5-D12 Preserve delivery increments and extensions | TS/Playwright first; later named pytest/JUnit/Selenium/cloud/auth profiles require new qualified boundaries, not inferred support. Keep Lab/UI/POM/OBS/EVAL parallel. | A universal runner abstraction adds unproven complexity. One profile is smaller but does not satisfy the full FRAMEWORK/PORT/AUTHENV requirements. |

## Compatibility and the versioned lifecycle bridge

**Material constraint:** current M4 V1 cannot authorize a real worker. Its literal-false
results, offline-only grant, .invalid destination validator, synthetic executor and
exact store schema are deliberate invariants. Do not pass a V1 grant/attempt/checkpoint
through a conversion function to create real permission. No implementation may begin
by replacing SyntheticDispatcher or weakening a V1 literal/validator.

Propose additive `execution-lifecycle-v2` contracts/service with the **same deterministic
M4 rules**, plus the following explicit differences: real owned-Lab environment/grant,
closure-validation and isolated-run effect kinds, worker profile/qualification refs,
invocation/receipt/evidence refs and an execution checkpoint version. Version numbers
are per contract family: new closure/receipt envelopes are V1; changed lifecycle records
are V2. Existing M3 AttemptContextV1 remains the correlation format, not a permit.

Use one **successor operational SQLite ledger** per project/deployment, identified by
new application_id `0x41545335`, user_version=2 and an exact reviewed schema. Retain
M4 rollback/identity/recovery/CAS/idempotency/event/quota rules. This is an explicit
versioned successor to the M4 file, not another concurrently writable budget/approval
database. M0, M2-R and checkpoint stores remain separate and unchanged. No networked
SQLite, attachment transaction, ORM, queue, dual write or automatic migration.

Existing V1 files stay byte-identical/read-only for history. A separately approved
quiescent cutover creates V2, records predecessor store ID/snapshot digest/high-water
sequence and carries consumed/held balances without resetting limits. Refuse unresolved
effects, mismatched histories or two active execution ledgers; unknown holds cannot be
cleared to permit cutover. Fresh deployment requires explicit new authority/store binding
and policy, not arbitrary imported state. V1 synthetic attempts never become executed
attempts. Cutover/restore is trusted local operator work, not protection from hostile
admin/whole-deployment rollback. No cutover is performed or automatically authorized here.

Host-supervisor spool files contain only bounded invocation tombstones/receipts, not a
second approval or budget ledger. Their publication is not atomic with SQLite: immutable
write, flush and atomic name publication, then ledger digest/reference transaction.
Recovery distinguishes orphan/partial/missing files; hardware durability is unproven.

| Contract boundary | Preserved behavior / migration implication |
| --- | --- |
| M0/M1 | Same approved baseline, criteria, source/plan digests and public read interfaces; no new reviewer/criteria authority. M0 still has project identity without a store UUID. |
| M2/M2-R | Exact original manifest/payload bytes and parent plan/package decision tokens. Closure failures create findings; correction is a new package and review, never a rewritten approved package. |
| M3 | Same 1.58.2 JSON adapter, pair-set/retry/denominator limits and false/unverified fields. WorkerEvidenceLinkV1 references normalized result digest; no enum or historical outcome upgrade. |
| M4 V1 | All APIs/golden bytes/negative cases stay valid. V1 refuses real dispatch and V2 stores/checkpoints; V2 does not resume a V1 rehearsal as execution. Local guards must be reproven against V2. |
| Legacy | No imports/calls/config/environment/artifact-directory reuse. No repair, graph or local-runner fallback. F01-F17 remain open on that path. |

## Proposed bounded contracts

Strict frozen records; unknown fields/version/enum values rejected; strict finite
integers, canonical UTF-8 JSON, explicit nulls, SHA-256 digests and UUID identities.
No pickle, arbitrary object/callback, SQL URI, shell command, host path or raw secret in
an input contract. Domain-separate digest/MAC inputs by contract family/version.

| Record | Required content and rejection rules |
| --- | --- |
| WorkerProfileV1 / QualificationV1 | Profile ID/version; exact host/guest architecture/OS/kernel/hypervisor/config, base-image digest, Node/npm/TypeScript/Playwright/browser binaries and inventory digests; supervisor/collector build IDs, resource/network policy, acceptance evidence and explicit limitations/expiry/revocation. No latest/range as installed identity. Qualification is operator-registered evidence, never a worker self-declaration. |
| ExecutionEnvironmentV2 / ExecutionGrantV2 | Exact project, Lab build/dataset/reset, guest identity, destination tuple plus pinned IP/MAC/Lab TLS identity, guest/role/account policy, permitted Lab actions/mutations, finite expiry, resource/profile/qualification/evidence-policy digests. Operator issues/revokes with CAS/audit. First profile has no credentials and no Internet/IdP; a name or owned flag is not authorization. |
| ClosureEvidenceV1 | Package/manifest/payload identities, environment/profile/toolchain/resolved dependency digests, actual materialization inventory, config/import/type/discovery checks, exact expected/discovered pair sets, diagnostic/output refs, verdict and limitations. Host binds custody; guest-reported checks retain source labels. Cache only for the identical complete input tuple; repeat checks in the execution guest. |
| ExecutionPermitV2 | Issued run/attempt/effect/invocation IDs, store/deployment binding/owner epoch/launch command and T event, original M3 context and digest, exact authority observation/approval tokens, package/closure/environment/grant/profile/qualification/budget refs, reserved maxima and deadline. Only created by guarded V2 launch; raw imported bytes are not service authority. |
| WorkerInvocationV1 | Permit digest, fresh random 256-bit challenge, exact managed VM instance ID, fixed operation validate/run/stop/status, bounded input/output refs and policy. Fixed profile argv from trusted code, no caller flags. Validate-only has no target NIC. New invocation identity per fresh VM; stop/status reuse it. |
| WorkerReceiptV1 | Supervisor/key/deployment/VM/invocation IDs, challenge/permit/context/effect/epoch digests, monotonic sequence/previous-receipt digest, kind/time/source, observed resource usage or explicit unknowns, evidence manifest digest and host stop/disposal observations. MAC over canonical body; duplicate identical bytes idempotent, conflicting sequence/digest quarantined. |
| EvidenceManifestV1 / WorkerEvidenceLinkV1 | Project/run/attempt/invocation/closure identities; each opaque object ID, media type, exact size/digest/source/sensitivity/completeness/truncation; policy/retention/receipt refs; raw report/binding/batch/reconciliation digests. Link states custody_verified/unverified/conflicted separately from M3 accounting and criterion support. No producer-chosen path, executable renderer or public URL. |

Envelopes/commands <=256 KiB, depth <=16, <=10000 nodes; metadata events <=16 KiB.
Reuse M2 byte/file limits and M3 <=5000 expected pairs, <=8 MiB individual raw input,
<=16 MiB combined report/auxiliary bounds; enforce before decoding/allocation. Initial
evidence cap 16 MiB/invocation, <=64 objects, stdout/stderr <=1 MiB each and individual
screenshot <=2 MiB. Full blobs stay outside the lifecycle projection; digest references
fit command/event limits. Pre-reserve disk/event/receipt capacity including stop/finalizer;
count streams while receiving, reject compression/archive expansion and oversized claims.
Limit changes require an explicit versioned policy and tests, never silently raise caps.

## Closure and the first qualified profile

Candidate profile **pw-ts-1.58.2-chromium-linux-x64-v1**: Hyper-V Generation 2,
Ubuntu 24.04 x64 guest family, Node 22 family, Playwright Test **1.58.2**, Chromium
revision **1208 / 145.0.7632.6**, one Chromium configuration, workers=1, retries=0,
repeatEach=1, full package, no shard/dependency projects. Exact OS/kernel/Node patch,
npm/compiler/browser executable hashes and image build are **not selected or qualified**.
They must be fixed in a reviewed WorkerProfile before platform execution approval.
If security/compatibility review rejects this historical runner/browser, propose a
new versioned M3 adapter/profile; never silently feed newer reports to its V1 reader.
Additional configurations/retries remain supported by M3 data contracts but unclaimed
for this first execution profile. Nested suites and duplicate display titles are allowed.

Closure pipeline, with immutable original bytes throughout:

1. On controller, bounded data-only M2 parsing and fresh M2-R review checks; verify
   all inventory digests/sizes/roles and exact available configuration/test references.
   This does not load TS, npm, config or archives. No code-text/title inference.
2. In a fresh target-disconnected validation VM under a separately reserved effect,
   materialize regular files by validated logical path with exclusive/no-follow opens.
   Reject absolute/drive/UNC/device/ADS paths, dot/traversal/NUL, Unicode/case collisions,
   symlinks/hardlinks/reparse points, sockets and existing destinations. Recheck actual
   inventory/digests from handles; seal package read-only before any loader; outputs
   use a separate bounded writable area. A Windows path check alone is insufficient.
3. A curated base image supplies read-only dependencies/toolchain. Package config
   includes package.json/tsconfig as role=config, a lock as dependency_lock and explicit
   runtime_descriptor. Match lock v3, exact platform-specific resolved installed tree,
   integrity/file digests and approved optional-package exclusions to the image.
   Reject git/URL/local/workspace dependencies, mutable ranges as resolved identities,
   new native addons, lifecycle hooks or missing/extraneous package nodes. Per-run npm
   install/ci/audit/download is forbidden. Image creation is separately reviewed supply
   chain work: script policy, locked artifacts, SBOM/licenses/security review and clean
   build in a separately approved disposable builder, never the developer host; any
   dependency/build-script execution needs that boundary and explicit permission.
   [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/)
   lock checks/ignore-scripts do not by themselves prove installed byte identity.
4. Parse TS/config/imports with the pinned compiler inside isolation; type-check with
   no emit. Playwright transpilation is [not a type checker](https://playwright.dev/docs/test-typescript).
   Allow literal relative imports contained in the inventory, qualified package exports
   and an explicit profile builtin list. Reject nonliteral import/require, eval/Function
   code generation, external loader/preload hooks, user plugins/custom reporters,
   config inheritance outside closure, webServer/global setup commands and unsupported
   dynamic test/dependency discovery. Use a conservative documented AST/config subset;
   it is not a complete proof about arbitrary JavaScript or a substitute for isolation.
5. Config must already express approved exact testDir/match, single named project,
   fixed finite timeouts, forbidOnly=true, retries=0 and JSON-only reporter shape.
   First-profile config is at package root, with top-level testDir='.' and explicit
   project testDir/match: pinned reporter root-relative spec paths must equal M2
   manifest paths byte-for-byte. Installed 1.58.2 config/reporter source computes
   rootDir from top-level testDir; reusing the legacy './tests' config would change
   that path base. Reject mismatches; do not rebase raw reports or M2 identities.
   Bind all helpers/fixtures/config/lock/runtime/data and trusted harness overlays by
   digest. No hidden NODE_OPTIONS/HOME/npmrc/proxy config; no test.only, grep, maxFailures
   or fail-fast selection. Unsupported configuration is a finding, never rewritten.
6. Load config and collect tests only inside the disconnected VM: this executes
   untrusted top-level code. Bounded deterministic parameter tables may define tests
   only when every concrete instance has its own predeclared ATS test ID. Two cold
   collections must agree on exact (test_id, configuration_key, spec_path) inventory
   and the M2 expected set. Require native ats.test_id annotations, one identity per
   pair, matching approved annotation/spec/config; titles, line numbers and runner IDs
   are diagnostic only. Unknown/duplicate/absent/extra/dynamic instances block launch.
7. A passing closure record is conditional on the exact profile and bytes, not proof
   of business assertions or permanent executable closure. The fresh execution VM
   repeats identity/static/config/collection checks with target NIC disconnected;
   mismatch stops before attaching it. Package/image remain sealed for the run. No
   build/transformation output may replace approved assertions or be republished as
   reviewed code. Any necessary transformation is pinned compiler behavior bound to
   input/output digests; unsupported transformation needs a new reviewed profile.

Runtime loaders can still behave differently or malicious code can fake discovery.
The contract guarantees the allowed materialized universe and detects defined closure
failures, not semantic honesty/halting/determinism of arbitrary programs. Runtime import
or observed pair mismatch is an infrastructure/evidence discrepancy, never a pass.

## Execution, network, identity and limits

Host supervisor is a narrow local service under an explicitly provisioned identity;
controller access uses an ACL-restricted local pipe and authenticated bounded frames.
It manages only invocation-owned VM IDs, fixed trusted images and fixed operations;
it cannot accept arbitrary shell text, VM IDs/paths, mounts or host file reads from a
package. Local HMAC-SHA256 key is shared only by controller/supervisor, protected by
OS access policy, separately provisioned/rotated and never in Git, VM, report or graph.
This authenticates local service custody, not a remote or hostile-operator attestation.

Guest transfer uses a single purpose, exact-VM-ID/service-bound
[Hyper-V socket](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/make-integration-service),
not an IP management port or shared folder. Guest agent is separately privileged;
test UID cannot access its socket/credentials or AF_VSOCK. The host checks VM peer,
challenge/permit, length/state/sequence and operation independently of guest claims.
No generic file-service/exec/debug endpoint; management registration/privileges and
Linux kernel support must be proven in the platform gate. If unavailable, stop for
an explicitly reviewed transport correction; do not expose an unrestricted TCP agent.

New VM per invocation/project/run/role/account; no warm reuse, host mounts, shared
clipboard/drive, guest-services file sharing, host sockets, GPU/USB passthrough,
nested virtualization or inherited environment. Sealed base plus disposable bounded
overlay, read-only package/deps and separate output/tmp volumes. Restricted guest UID,
no sudo/capabilities, no_new_privs, protected supervisor and delegated cgroup controls;
retain Chromium sandbox and qualify its actual startup, not --no-sandbox convenience.
Profile syscall/exec policy must permit required Node/browser children while denying
privilege/mount/namespace changes, arbitrary executable replacement and supervisor
signals. Descendants remain in the invocation cgroup; VM power-off is the outer stop.

Network is attached only after repeated closure checks and post-T cancellation/expiry
check. One **per-invocation private switch** contains only this worker and the owned
Lab endpoint; Lab has no forwarding/second route and does not proxy/fetch arbitrary
URLs. No NAT/default/external/internal host-facing switch or management NIC. Host-owned
[extended port ACLs](https://learn.microsoft.com/en-us/powershell/module/hyper-v/add-vmnetworkadapterextendedacl?view=windowsserver2025-ps)
default deny both directions, allowing only exact Lab IP/TCP port and required return
traffic. Pin MAC/address and deny spoofing; explicitly test IPv6/link-local/non-IP
and switch rule priority/state behavior. No external DNS; fixed hosts mapping and
pinned Lab TLS identity, no ignoreHTTPSErrors. Guest loopback is private scratch only.
Host-independent allow/deny witnesses must demonstrate effective rules; cmdlet
existence or a private-switch label is not sufficient.

This restriction applies equally to browser subrequests, redirects, Node HTTP/raw
sockets, WebSockets, service workers and spawned tools: denied destinations have no
permitted route/ACL. Disable QUIC/DoH and other unqualified transports; enforcement
must survive attempts to bypass those settings. A redirect to a denied endpoint fails
and remains evidence; never expand the grant on navigation. TLS/L3-L4 controls cannot
prove an allowed endpoint received only a specific business action, HTTP method or
URL path. First profile therefore allows only explicitly reviewed disposable Lab
actions whose full reachable surface is within the grant. Narrower per-action scope
needs a qualified mediation mechanism; do not advertise it from browser routing.

First profile injects **no credentials**. Later protected profiles require reviewed
project/environment/tenant/role/account-bound short-lived secret handles resolved by
supervisor, no ambient env or cross-attempt reuse, and explicit permitted IdP/network
and capture policy. Generated code with a target credential can observe/use it within
that grant; secrecy from that same code is not promised. Provider/control/host keys
never enter the guest. Until leakage/access tests and raw-evidence policy qualify a
protected profile, deny it rather than silently fall back to guest mode.

Proposed initial ceilings: VM 2 vCPU/4 GiB RAM, guest cgroup <=3 GiB, 256 tasks,
1024 open files/process, 1 GiB writable work/output and 128 MiB tmp, <=60 s collection,
<=600 s total invocation plus <=30 s stop/disposal grace. Enforce VM CPU/memory/disk
limits outside the test user and [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
limits for descendants; bound host overlay/spool allocation too, including metadata.
Admission requires measured host headroom and reserved storage/time/budget. Deadlines
cover boot/validation/runner/collection, not merely test time. Reserve maximum runtime
and every validation/run attempt before T; model/token dimensions are zero because
none are called, tool/execution usage is counted by effect type. Retry/fallback loops
cannot add unreserved capacity. No resource cap is permission to weaken test assertions.

## Admission, T, cancellation and recovery

1. Register exact closure/profile qualification and current environment/grant. Query
   real M0/M2-R interfaces; verify exact baseline/plan/package and parent decision tokens.
   Reserve finite vector and evidence/stop/event headroom in V2; issue new attempt/run/
   effect IDs. Validation is a separate no-network effect, not a completed M3 test attempt.
2. At launch, acquire **actual rollback read transactions** M0 then M2-R and fresh public
   observations; write V2 last. Preserve M4 DELETE journal/FULL/busy-timeout, fixed lock
   order, real reads, file identity checks, no WAL/unlocked fallback or write recovery
   of authority stores. Recheck grants, qualification, sequences, CAS/epoch, budgets,
   cancellation/clock/deadline/slot after waits. Persist immutable permit/launch intent
   and event at **T = acknowledged local launch transaction commit**, guards held.
3. Release locks before any supervisor dispatch. No dispatch on ambiguous T acknowledgment.
   Only the original acknowledged path may deliver the permit; command/checkpoint replay
   returns durable status, never replays launch. Supervisor authenticates permit and
   challenge, rechecks explicit cancellation/expiry, and durably records accept/start
   intent before starting the assigned VM. Duplicate invocation requests return the same
   status/tombstone; failure to prove the journal intact is uncertainty, not a fresh start.
4. Revocation committed before T prevents launch; competing revocation waits for guards.
   After T it can precede even VM startup/first target request. A post-T recheck narrows
   but cannot remove that race. Revoke/cancel disables egress and asks supervisor to stop;
   neither active SQLite locks nor a permit guarantees instant revocation of target effects.
   During active work the controller polls current review/grant/qualification/cancel state
   at a nominal 1 s interval; unavailable/invalid authority requests stop. Supervisor
   requires a monitoring heartbeat within 5 s or initiates stop independently. Heartbeat
   never grants/reissues a permit or reassigns ownership; its expiry is a stop trigger,
   not stopped proof. Qualify actual detection/stop latency under load and reader timeouts;
   no hard instantaneous-revocation guarantee follows from these timer settings.
5. Stop request fences normal publication and is durable/idempotent. Guest graceful stop
   has a finite grace, then host forces VM power-off. Only authenticated **host-observed
   VM-off** settles process liveness, with monotonic receipt reference; guest exit/PID
   absence/lease timeout is insufficient. Existing late/stale/conflicting reports are
   quarantined, not discarded or used to revive a terminal run. Missing stop proof keeps
   cancelling/uncertain, slot and unknown budget holds. Cleanup failure quarantines the
   VM/storage capacity; a profile may not silently reuse it for another invocation.
6. Persist evidence objects/manifest before the ledger references them; finalize accounting
   only after digest checks and stop evidence. On controller/supervisor/VM crash, query
   only the same invocation. Before-T unlaunched reservation may be voided; after-T unknown
   start/send/outcome stays uncertain. Absence of a receipt/spool file does not prove no
   launch. Restore cannot forget tombstones/holds or turn an old permit into new authority.
   No auto-redispatch; same-input retry needs a new issued attempt, current reviews/grant,
   stopped proof and independent no-effect/reset/qualified-idempotency evidence for mutations.

One active dispatch slot/project remains; host capacity may serialize across projects.
No exactly-once external execution, instantaneous stop, hardware-durable receipt or
mutation rollback claim. Broker stop can complete process settlement while target
mutation outcome remains unknown and retry stays blocked. Cleanup authorization covers
only managed invocation resources, not arbitrary host deletion. LangGraph checkpoint
V2 carries IDs/cursors, not permits/secrets; replay goes through ledger status/admission.
Legacy checkpoints never become worker requests.

## Receipts, evidence and result accounting

Receipt kinds separate **host_observed** accepted/start-intent/vm-started/vm-off/disposed
from **guest_supervisor** runner-start/exit and **runner_reported** results. Host signs
its envelope and the fact that particular guest bytes were collected, not their truth.
VM started does not prove tests started; runner exit 0 does not prove all pairs ran.
Host MAC key never reaches Node or guest supervisor; producer-supplied launched/stopped/
usage claims cannot replace host observations. Key-ID rotation/revocation and context/
challenge binding reject imports, replay across invocations, forged or reordered claims.
Shared local-key trust cannot provide nonrepudiation or remote worker attestation.

Arbitrary JS can manufacture annotations/JSON, monkey-patch reporter APIs or alter its
own assertions in memory. Even a separately privileged collector cannot prove the
semantic honesty of an in-process test. Preserve this limitation: authenticated custody
plus reviewed code/qualified profile/reference fixtures is useful operational evidence,
not cryptographic proof of honest assertions. Suspected compromise conflicts/quarantines
evidence; a signed receipt must not promote guest-supplied claims to host facts.

Host collector accepts bounded framed byte streams over the specific invocation
channel, never mounts guest-modified VHDs, walks a guest-supplied host path, extracts
archives or opens HTML/trace content. Record partial streams/digests and exact truncation
instead of synthesizing valid JSON. Private local evidence store is outside Git/workspace
runtime directories, project-scoped OS access, encrypted-volume requirement, no public
HTTP endpoint or telemetry upload. Initial profile uses disposable nonsensitive Lab
data; screenshots are opt-in, traces/video/HTML/DOM capture off. JSON/logs still count
as untrusted potentially sensitive data. Preview escapes HTML/control characters;
image/trace parsing requires a separate safe viewer boundary. No automatic attachment
execution, report scripts, model submission or showcase export.

Required first-pilot policy: immutable metadata/tombstones/digest links retained with
authority history; raw evidence retained locally for 7 days, sanitized derivative for
30 days, no backups/exports by default. Expiry marks evidence unavailable; **this spec
does not authorize a purge**. Enable only after explicit retention/delete approval and
reference-safe drills; no immutable M0/M2-R history deletion. Quota exhaustion blocks
new admission rather than erasing old evidence. Synthetic secret sentinels must stay out
of general logs/derivatives. If raw output contains one, quarantine/private access and
record redaction failure without displaying it; never claim arbitrary secret detection
is complete. Secret-bearing profiles need separate capture/redaction/access qualification.

Bind raw report digest -> exact ResultBindingV1/context/configuration mapping -> unchanged
M3 normalization/reconciliation digest -> WorkerEvidenceLinkV1 -> host receipt/manifest.
M3 batch remains **untrusted_import**, reconciliation execution_authorized=false and
closure_status=unverified; the new link supplies separate custody/closure evidence,
not changed meanings. M3 preserves planned/missing/unknown/foreign/duplicate/conflicting
pairs, individual retries vs final outcomes, skips/interruption/infrastructure errors
and distinct execution completeness/pass denominators. Missing/unparseable output is
incomplete evidence, not all tests failed or passed. Late historical evidence stays
bound to historical revisions; it cannot authorize a new run. Business-criterion support
remains unverified regardless of pass count. Record actual known usage from trusted
host metering where available; unknown target/cost dimensions keep conservative holds.

## Acceptance matrix and approval separation

**O** = safe offline implementation verification after explicit code approval: synthetic
bytes, temporary stores, trusted test processes and fake transports; never imports/loads
generated TS or starts VMs/browsers. **I** = separately approved isolated platform/security
qualification with explicit fixture hashes, synthetic secrets, resource caps and owned
deny/allow witnesses. Even malicious fixture collection is execution; do not run it on
the host. **L** = separately approved generated execution on a named owned good/defective
Lab build/reset. O success does not satisfy I/L. Fixture expectations and host/network
witnesses must be independently defined, not produced by the worker being tested.

| ID | Required independent outcome | Gate / trace |
| --- | --- | --- |
| M5-AC-01 | Reject unknown/future/extra/type/bool/size/depth fields and malformed digests before effects; import cannot mint qualification, grant or permit. | O; FIT-02/07 |
| M5-AC-02 | Original M0-M4 canonical/golden/false-field tests and full 279-test baseline preserved; V1 rejects real executor/V2/checkpoint; no legacy fallback/import effects. | O; FIT-02/08 |
| M5-AC-03 | V2 successor identity/schema/cutover conserves counters/tombstones/history; unresolved/dual/imported/restored authority refused, old bytes unchanged. | O; RECOVERY.A1/A2 |
| M5-AC-04 | Tampered manifest/payload/helper/assertion/config/lock/runtime/environment/profile bytes cannot reach launch. | O+I; EXEC.A1, FRAMEWORK.A4 |
| M5-AC-05 | Path matrix including Windows/POSIX, ADS/device/case/Unicode/symlink/hardlink races cannot read/write outside fresh owned regular-file inventory. | O+I; F03 |
| M5-AC-06 | Missing/extra/resolved-platform dependency, lock integrity, install script/native addon or mutable download fails closure; runtime has no installer/registry route. | O+I; FIT-04 |
| M5-AC-07 | Compiler/runtime/browser/kernel/image mismatch or expired/revoked qualification denies use, including a newer JSON runner sent to M3 V1. | O+I; FRAMEWORK.A1/A4 |
| M5-AC-08 | Syntax/type/import/config errors and unsupported dynamic code/loaders fail visibly inside isolation, never run on host or rewrite assertions. | O+I; POM.A1, F01 |
| M5-AC-09 | Nested suites/duplicate titles/static concrete parameter IDs collect exact expected pairs; unknown/duplicate/extra/absent/dynamic IDs deny target attachment. | O+I; FRAMEWORK.A3 |
| M5-AC-10 | Cold collection and execution-guest repeat disagree -> block, preserve original bytes/evidence; collection with malicious top-level network code reaches no target. | O+I; EXEC.A1 |
| M5-AC-11 | Wrong project/baseline/plan/package/parent approval/store/grant/environment/qualification/replayed permit cannot invoke supervisor. | O; FIT-01/08 |
| M5-AC-12 | Actual separate M0 revoker process before/after V2 T observes exact M4 ordering; no unlocked reads, BEGIN-only proof or test double. | O; EXEC.A1 |
| M5-AC-13 | Same separate-process race for M2-R including parent-plan revoke; busy/timeout/error/hot journal/WAL paths fail closed and release locks. | O; RECOVERY.A1 |
| M5-AC-14 | Atomic run/project budgets, slot/CAS/epoch, retries, evidence quotas and stop/finalizer headroom withstand concurrent controllers; no post-call-only budget gate. | O; EFFICIENCY.A1 |
| M5-AC-15 | Crash before/at ambiguous/after T or send/accept/start/first target effect/receipt/ledger linkage preserves uncertainty and never auto-launches twice. | O+I; RECOVERY.A1 |
| M5-AC-16 | Imported/same/conflicting/replayed invocation IDs and supervisor restart reconcile same tombstone, never new VM; missing/corrupt journal blocks. | O+I; RECOVERY.A2 |
| M5-AC-17 | Controller pipe ACL/MAC and exact VM peer/challenge/sequence prevent unauthorized shell/file/VM operations and guest control-plane access. | O+I; DATA.A1 |
| M5-AC-18 | Synthetic host workspace/home/authority/key canaries cannot be read/written by direct Node, config, import or child; independent host witnesses unchanged. | I; EXEC.A1 |
| M5-AC-19 | Provider/host env canaries, key material and unrelated project/role/account state absent from guest, receipts, general logs and allowed target requests. | I; DATA.A1, AUTHENV.A3 |
| M5-AC-20 | Allowed Lab works; denied host/LAN/Internet/metadata/other guest/port/IPv6/link-local/DNS destinations receive no request under independent witnesses. No real public probes. | I; EXEC.A1/A2 |
| M5-AC-21 | Redirects, subresources, Node raw HTTP, WebSocket/service-worker/QUIC/DoH/child bypasses cannot widen target/IP/TLS scope; wrong Lab TLS/build identity blocks. | I; AUTHENV.A1/A4 |
| M5-AC-22 | Guest attempts MAC/IP spoofing, second NIC/route, forwarding, mount/privilege/cgroup escape, supervisor signal/socket access fail; missing control prevents availability. | I; FIT-06/07 |
| M5-AC-23 | Required Node/Chromium processes work under restricted UID/sandbox; spawned/detached grandchildren cannot escape invocation or survive host VM-off. | I; EXEC.A2 |
| M5-AC-24 | CPU/memory/fork/fd/disk/output floods hit measured limits while host/control/other project retain reserved headroom; no unlimited overlay/spool growth. | I; EXEC.A1 |
| M5-AC-25 | Cancel/revoke/expiry before T launches nothing; after T or first send, authority polling/heartbeat loss closes egress/stops with measured latency and truthful unknown effects, no instant-stop claim. | O+I; RECOVERY.A1/A2 |
| M5-AC-26 | Unresponsive guest/kill-resistant child escalates to host force-off; missing host stop proof retains holds/slot, failed disposal quarantines capacity. | I; EXEC.A2 |
| M5-AC-27 | Controller, supervisor and guest crashes, disk-full and host restart recover same invocation; intact/partial/orphan receipts do not invent no-effect/success. | O+I; RECOVERY.A2 |
| M5-AC-28 | New guest/overlay/switch/data per project/run/role; previous canaries inaccessible; disposal verified, no warm reuse or guest VHD mounting on host. | I; DATA.A1 |
| M5-AC-29 | Forged MAC/key/VM/context/epoch/challenge/sequence/source, replay and conflicting receipts quarantined; guest stopped/launch claims never host facts. | O+I; FIT-06 |
| M5-AC-30 | Guest fakes pass JSON/reporter messages: custody may verify, assertion honesty/business support does not. Missing host runner-start proof remains explicitly unproven. | O+I; F01/F05 |
| M5-AC-31 | Bounded raw/partial/truncated/oversized outputs, malicious filenames/archives/HTML/control characters never escape collector or execute in preview. | O+I; DATA.A1 |
| M5-AC-32 | Evidence byte/digest/size tamper, missing objects, disk failure before/after manifest/ledger commit expose gaps; no incomplete object marked complete. | O+I; OBS.A2 |
| M5-AC-33 | Project access/redaction/retention/export/restore drills with synthetic secrets preserve metadata/digests, label deleted/unavailable blobs and deny public/model exports. | O+I; DATA.A1/A2 |
| M5-AC-34 | Exact raw->binding->batch->M3->receipt chain handles retries/skips/unknown/foreign/duplicate/missing/conflicting/interrupted/setup/runner failures unchanged. | O+I; COVERAGE.A1 |
| M5-AC-35 | Pass percentage/completeness/business support remain separate; stale/late historical evidence never updates current subjects or grants execution. | O; COVERAGE.A2/A3 |
| M5-AC-36 | Real checkpoint replay queries durable V2 status/IDs; no permit/secret persisted and no automatic redispatch or legacy resume. | O; FIT-08/11 |
| M5-AC-37 | Known/unknown resource usage/settlement and ordered minimal events survive telemetry outage; unknown mutation/retry holds require independent reset/no-effect proof. | O+I; OBS.A1/A2, RECOVERY.A1 |
| M5-AC-38 | Independent reference checks verify owned good and seeded-defective Lab build/fixtures/reset; same reviewed test distinguishes them without oracle rewrite. | L; LAB.A1/A2, FIT-10 |
| M5-AC-39 | Fresh reproducible image/install, independent code/security reviewer findings, exact environment/commands/counts/failures and all I witnesses recorded before enabling profile. | I; FIT-03/04/06 |
| M5-AC-40 | Full O suite, all mandatory I and approved L evidence, changed-file/security/docs/CAP review and explicit execution enablement checklist; skipped/unrun families stay open. | O+I+L; FIT-01/13 |

Adversarial containment tests may deliberately bypass closure rejection **only in an
explicitly approved platform harness** to exercise the sandbox; never add a production
bypass. Use owned simulated deny endpoints, synthetic canary files/secrets and independent
host packet/file/process observers. No exploit against public services or claim that
finite negative tests prove absence of hypervisor/OS vulnerabilities.

## Modules, phases and independent release gates

The P0 additive module plan follows; [P1 verification](M5_VERIFICATION.md) owns the
actual implemented inventory. Optional fixed-profile guest/provisioning source remains
unimplemented. The original planned boundaries are:
`app/worker_contracts.py`, `app/execution_lifecycle_contracts.py`,
`app/core/execution_lifecycle_store.py`, `execution_lifecycle_service.py`,
`artifact_closure.py`, `worker_protocol.py`, `worker_evidence.py`;
small fixed-profile `worker/supervisor/`, `worker/guest/` and `worker/profiles/` code.
Reuse compatible public M0-M3 parsers/assessments and M4 pure policy/vector operations;
do not copy approval tables, import legacy config or add a generic adapter registry.
Tests split `test_m5_contracts/closure/authority/recovery/evidence` from explicitly
invoked `qualification/m5/` platform fixtures; qualification never runs in ordinary
offline discovery. Fixtures contain inert/synthetic data until execution is approved.

| Phase | Work and exit / next approval |
| --- | --- |
| P0 - specification, this task | Compatibility/threat/decision/AC review, source-preservation and docs checks. Stop at implementation approval; no code or image. |
| P1 - separately approved offline implementation | Independent fixture expectations first; strict contracts, V2 ledger/guards, data-only closure planner, protocol/evidence checks and fake supervisor. Dormant fixed-profile supervisor/guest source and inert provisioning manifests may be authored/reviewed but never invoked here. Prove V2 process-lock ordering before substantive dispatch code. Full M0-M5 O suite; no VM/browser/compiler/untrusted imports. |
| P2 - separately approved trusted platform provisioning/qualification | Review exact host privileges/headroom, image build/locks/security, transport/ACL/cgroup/sandbox design, keys/data policy and inert harness. Create only explicitly named resources. Independent review plus host-controlled safe probes must pass before any untrusted fixture. Failure requires minimal versioned correction, not fallback. |
| P3 - separately approved isolated adversarial fixtures | Execute named canary payloads within the qualified candidate only, including malicious config/collection; run all mandatory I families with independent witnesses, stop/disposal evidence and actual failures/counts. Rebuild/retest after control changes. No real targets/credentials. |
| P4 - separately approved controlled Lab run | Exact owned build/dataset/reset/grant/fixture budgets and reviewed package, independent good/seeded reference checks. Complete M0-M5 chain and L tests, including interruption/missing evidence. Explicit enablement only for this profile/scope after review. |
| Product integration/release | Separately scoped import/generation/POM/UI/OBS/EVAL orchestration completes the roadmap journey. Initial release additionally requires due CAP increments/operational/data/access/quality evidence. Pilot worker qualification is not a production or portability claim. |

Applicable [ATS-FIT](ARCHITECTURE.md#versioned-architecture-fitness-and-assurance-matrix):
FIT-01/02 trace/compatibility (O); FIT-03 independent review (P2/P3 reviewer, OPEN now);
FIT-04 named clean build (P2/I); FIT-05 scoped verified checks/CI (development harness,
do not invent success); FIT-06/07 actual denials (P3/I); FIT-08 full chain (O then L);
FIT-11 crash/usage/cancel/data drills (O/I); FIT-13 docs (this pass). FIT-09/10 remain
EVAL/DIAG/LAB obligations: paired Lab proof is not held-out model quality. FIT-12 second
deployment profile and FIT-14 professional UX remain their required workstreams; review
at PORT/initial release and UI integration respectively. No independent review attested here.

At C30: **due now/completed** is this bounded specification/compatibility review only;
**due at P1-P4, not completed** are EXEC.A1/A2, RECOVERY.A1/A2, DATA.A1/A2 scoped worker
portions, FRAMEWORK.A1..A4 TS profile, OBS.A1/A2 evidence, AUTHENV guest-policy increment,
EFFICIENCY finite bounds and WORKFLOW integration. **Blocked** actual execution by V2
approval/implementation, exact qualified image/controls, independent review and explicit
Lab authorization. **Deferred with review trigger**: protected profiles at AUTHENV spec
before first credential use; other framework/cloud profiles at their next named adapter/
PORT spec; full operations/retention at pilot and initial release. No CAP is downgraded.

Separately scoped parallel work can proceed without relaxing those gates: Lab requirements,
good/seeded build definitions and independent reference/reset fixtures (CAP-LAB/EVAL);
UI mock/service journeys for exact review/cancel/evidence states (HITL); inert reviewed
scenario-to-package/POM fixtures (POM/WORKFLOW); allowlisted event/usage and evaluation
schemas/corpora (OBS/EVAL). Actual Lab deployment, provider generation, executable
collection and worker integration each require their own permission. Review all at
P4/working-slice integration; SC-01 and manual/source-aware/model requirements remain
scheduled in the tracker, not absorbed into M5.

## Blockers and explicit approval checklist

No demonstrated M0-M4 defect requires reopening those milestones. The material gap is
intentional synthetic-only M4: real integration needs the proposed additive V2 approval,
not an implementation workaround. Platform feasibility, full exact image/toolchain,
native socket implementation/permissions, host ACL/L2/IPv6 controls, capacity, evidence
policy/keys and owned Lab/reference reset are **unproven prerequisites** to P2-P4.
They do not block data-only P1 once its scope is accepted. There is no proven safe
generated execution profile today. If a required host control is unsupported, stop and
propose a versioned alternative/deployment; do not substitute ordinary host execution.

- [x] C31 approves this exact revision, M5-D01..12 and M5-AC-01..40, identifying **P1 only**
  or later explicitly enumerated phases. No blanket generated execution implied.
- [x] C31 explicitly accepts additive execution-lifecycle-v2 and successor-store/cutover design,
  unchanged M0-M4 V1/legacy source/contracts and preserved holds/authority/history.
- [ ] For P2: approve exact image/toolchain/build inputs, local host/resources/privileges,
  transport/keys, isolation/network/resource policies, provisioning operations and
  independent reviewer/harness plan; pin every installed version/digest before starting.
- [ ] For P3: separately approve named adversarial fixture hashes, synthetic canaries,
  owned witnesses, limits, stop/disposal and no-public-target policy after P2 proof.
- [ ] For P4: separately approve exact owned Lab/build/data/reset/target grant, reviewed
  package/attempt limits and independent good/defective reference expectations.
- [ ] Accept T/post-T race, no exactly-once/instant undo, report-honesty limits, local
  trusted-operator model, conservative holds/no redispatch and explicit incomplete evidence.
- [ ] Approve capture/access/retention and any actual purge/export separately; review
  security/compatibility/CAP evidence and unresolved findings before enabling a profile.
- [ ] Any local commit, push, deployment or product integration needs its own stated scope.

**Stop after C31's verified P1 local checkpoint.** Later phase approvals remain closed;
P1 offline implementation is not a qualified worker.

## This specification pass

The following is the preserved **C30 historical specification-only record**. It does
not describe C31's subsequent P1 changes or verification.

Only authoritative documentation is changed. Platform inspection was metadata-only;
CIM access denial and missing qualification evidence are retained above. Primary-source
research was limited to the specific platform/control/dependency facts linked here;
no broad architecture audit, provider or target access. No application tests were rerun:
the 279-test record remains prior evidence.

Final documentation validation resolves **858 local links / 357 anchor references
across 37 Markdown files** (including source line anchors), with no missing targets or
lost stable IDs. All 12 M5 decision and 40 acceptance rows are unique/contiguous.
All 19 roadmap delivery rows and the full CAP register remain byte-text unchanged;
all 29 prior authorization rows are retained. The 23 preexisting milestone/verification,
ADR, CAP and finding documents checked against starting hashes are unchanged, as are
all **88 preexisting non-document files**. No completed contracts/decisions/obligations
were edited, migrated or reinterpreted as execution authority.

Exact intended inventory: this new specification plus AGENTS.md, ARCHITECTURE.md,
CURRENT_STATE.md, DECISIONS.md, NEXT_STEPS.md, README.md (documentation index) and
ROADMAP.md; all except root AGENTS.md are under docs/. Index remains empty, Git HEAD
and origin/tracking configuration unchanged, seven tracked edits plus this new file.
Whitespace check passes. Bounded added-content private-key/provider-token/credential-URL/
JWT/email/home-path review found no likely sensitive values; three initial broad
home-path flags were slash-separated prose. All changes are LF text documentation;
no database, browser session, user input, binary or generated execution artifact is added.
This is self-review and pattern checking, not independent security review or exhaustive
secret detection. No commit/push, visibility/history change or deployment occurred.
