# M5 P2 practical readiness and platform feasibility

Revision **M5-P2-READINESS-2026-11-07-v1**. **HOLD: this machine is a conditional
pilot candidate, not ready for provisioning or untrusted execution.** CPU and disk
capacity look plausible; current RAM headroom is insufficient. Management access,
inventory, encryption, transport, exact image closure and independent review are
unproven. No P2/P3/P4 approval follows from this report.

The user's 2026-11-07 instruction authorizes read-only host queries, official-source
research and this report/handoff only. Starting HEAD is
`40fd04a069afc17ac16941f5f190a1b7b653e8e5`, with a clean index/worktree. The
[354-test P1 result](M5_VERIFICATION.md#actual-verification) is historical, not rerun.
The [approved specification](M5_ISOLATED_WORKER.md) and
[seven P2 prerequisites](M5_VERIFICATION.md#p2-approval-prerequisites) remain authoritative.
No agents, elevation, provisioning, downloads of artifacts, installs, builds, packet
capture, guest execution, keys, lifecycle activation, commit or push occurred.

## 1. Measured host inventory

Read-only observations on **2026-11-07, 10:58-11:07 IST**. GiB means 2^30 bytes.
Registry/native API results below are observations; denied management queries remain
unknown. Raw account/group identifiers and unrelated file contents are omitted.

| Item | Measured result and limit |
| --- | --- |
| Machine / firmware | Dell Vostro 15 7510; registry BIOS 1.38.0, 2026-05-27. Firmware security configuration was not read successfully. |
| OS | Registry EditionID `Professional`, DisplayVersion `25H2`, build **26200.9711**; Windows API 10.0.26200.0, AMD64. ProductName retains the misleading `Windows 10 Pro` string. Microsoft's build mapping identifies Windows 11 25H2; no inference about Insider enrollment. |
| CPU | Registry Intel Core i7-11800H; native `GetLogicalProcessorInformationEx` counted **8 cores**, `GetActiveProcessorCount` **16 logical processors**. A two-second `GetSystemTimes` interval was **11.5% busy**; this is not a sustained thermal/performance test. |
| Virtualization | Hyper-V module 2.0.0.0 and management/ACL/resource cmdlets present. `vmms`, `vmcompute`, `hns` running. CIM CPU/OS/computer-system queries and `systeminfo` denied. Native `IsProcessorFeaturePresent(20/21)` both returned false; firmware VT/SLAT enablement and active hypervisor state therefore remain unresolved, not certified absent or working. HVCI registry Enabled=1 is configuration, not active-security attestation. |
| RAM | `GetPhysicallyInstalledSystemMemory`: **16 GiB installed**; `GlobalMemoryStatusEx`: **15.745 GiB usable**, first available **2.513 GiB**, later **2.532/2.531 GiB**, load 83-84%. Later commit headroom **6.882 GiB**, including pagefile; it cannot substitute for physical RAM admission. Current physical use is about **13.21 GiB**. |
| Development demand | Process-name/working-set snapshot: Code 24 processes / 2.65 GiB; Chrome 20 / 2.11 GiB; Codex 2 / 0.55 GiB; compression 0.83 GiB. Working sets overlap and must not be summed as unique physical use. No process arguments, documents or environment secrets read. |
| Storage | Native `GetDiskFreeSpaceExW` / `GetVolumeInformationW`: **C: 395.22 total / 136.95 free**, **D: 195.31 / 90.94**, **E: 342.77 / 342.65 GiB**. All NTFS, fixed local drive type, max filename component 255. NTFS advertises ACL/quota/encryption capabilities; this does not establish configured quotas or encryption. `Get-Volume` and physical-disk CIM denied: underlying disk sharing, media, health, IOPS and failure domains unknown. |
| Hyper-V inventory | `Get-VM` and `Get-VMSwitch`: **Access denied**, not empty inventories. Existing VM reservations, switch topology, name/address collisions and resource commitments unknown. DISM `Get-WindowsOptionalFeature -Online`: elevation required. |
| WSL / Docker | `WslService` running; `wsl --status` and `--list --verbose` denied (`Wsl/EnumerateDistros/Service/E_ACCESSDENIED`). Docker CLI **29.9.2**, context `desktop-linux`; Docker API pipe access denied. `com.docker.service` stopped/manual does not prove Desktop's engine/VM is stopped. Distribution/engine allocations unknown. No daemon or distribution started. |
| Privileges | Current token medium integrity, Administrators membership deny-only, effective administrator **false**; docker-users enabled, no enabled Hyper-V Administrators group observed. Future elevated/service authority is not established by account membership. No denied query was retried with elevation. |
| Evidence / tools | `Get-Acl` on ProgramData and D:/E: roots succeeded; roots grant ordinary users access and are not private evidence directories. `E:\ATS-M5-P2`, `D:\ATS-M5-P2`, `C:\ProgramData\ATS-M5-P2` do not exist. BitLocker CIM denied; its subsequent "no associated volume" message is not evidence of no encryption. `manage-bde -status E:` and `pktmon status` denied. No protectors/keys/file contents inspected. |
| Transport/build inputs | Two existing GuestCommunicationServices registration names readable; no ATS registration found there. Python **3.11.9** exposes neither `AF_HYPERV` nor `AF_VSOCK`. `dotnet.exe` exists; `cl.exe`/`gcc.exe` absent from PATH and standard Windows SDK Include directory absent. Compiler/SDK elsewhere remain unknown. No real P1 supervisor exists. |

Reproduce with the named registry/native API queries above; management checks used
`Get-CimInstance Win32_OperatingSystem/Win32_Processor/Win32_ComputerSystem`,
`Get-VM`, `Get-VMSwitch`, `Get-WindowsOptionalFeature`, `Get-Volume`,
`Get-CimInstance ... MSFT_PhysicalDisk`, `Get-BitLockerVolume`, `Get-Service`,
`whoami /groups`, `Get-Command`, the two WSL commands and Docker version/context/info.
Native API queries used the existing Python standard library `ctypes`, without compiling
or loading project/guest code. These are point-in-time readings, not hardware stress tests.
Denials describe this tool/token context; namespace/sandbox policy may also contribute.
Elevation is not assumed to resolve them, and denied inventory is not evidence of absence.
Windows 11 Pro is a documented Hyper-V host edition; tools alone do not prove firmware
prerequisites. Build 26200.9711 is the October 13 security build; Microsoft also lists
October 26 OOB 26200.9725 and October 28 preview 26200.9818. Review applicable fixes
before qualification; do not automatically install a preview or infer complete patching.
([Host requirements](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/host-hardware-requirements),
[Windows release information](https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information))

## 2. Control feasibility and security concerns

**F** = documented feasible mechanism, actual enforcement untested here;
**U** = machine-specific proof/access missing; **X** = unavailable or insufficient as-is.
No row claims qualified isolation. Readback and trusted probes are prerequisites to P3.

| Control | Status | Proposed enforceable mechanism / missing proof |
| --- | --- | --- |
| Host/controller authentication | F/U | Explicit local named-pipe DACL for approved operator logon SID, supervisor service SID and SYSTEM; reject remote clients, authenticate/impersonate and verify client token, prevent pipe-instance takeover. Use individual pipe rights, not default ACL or broad generic-write grants. Retain bounded HMAC/challenge/sequence/context frames; host-only key protected by ACL plus encryption. No service, key or peer test exists. |
| Hyper-V socket identity | F/U/X | Host initiates to the **actual allowlisted VM GUID** and Linux service GUID `000003ff-facb-11e6-bd58-64006a7986d3` (proposed privileged port **1023**); no wildcard VM listeners. Verify connected peer and invocation challenge. Guest accepts host CID only. Kernel `CONFIG_VSOCKETS` / `CONFIG_HYPERV_VSOCKETS` and actual connection must be proven. Registry name is not authentication; CID/port does not identify the guest process UID. |
| Implementation path | X | P1 [protocol](../app/core/worker_protocol.py) is fake-only and `real_worker()` refuses. Keep application Python 3.11 unchanged; prefer one small separately reviewed native Winsock/SCM/pipe helper and guest supervisor over upgrading the whole application to obtain Python 3.12 sockets. Native build toolchain, source/binary hashes and service review are missing. A separate Python 3.12+ helper is an alternative, with an extra runtime to qualify. Neither path is implemented or authorized here. |
| Management authority | U | Proposed virtual service account `NT SERVICE\ATSM5SupervisorP2`, no interactive/network login, manual service. Hyper-V Administrators membership grants broad host VM management, **not per-VM OS confinement**. Reviewer must accept this trusted-service privilege, validate hard-coded owned-GUID/path checks, or approve a narrower management broker before installation. Controller receives no Hyper-V membership. |
| Private owned-peer path | F/U | One private switch, two VM ports only: candidate worker and dedicated **trusted qualification witness**, not a product Lab. No host vNIC/uplink/NAT/gateway/DNS/second NIC/forwarding. Worker absent/disconnected NIC during collection. Static addresses/MACs and pinned TLS; witness cannot proxy. Current topology/collisions unknown. |
| IPv4/IPv6 and ports | F/U | On both VM ports: explicit default deny IPv4/IPv6 both directions, higher-weight exact TCP allow worker -> witness:8443 plus stateful replies. Proposed weights allow=100, deny=1, idle session timeout=30s; confirm parameter/state behavior on this client build. No inbound new sessions to worker. Drop IPv6 (including link-local), UDP/QUIC/DNS and all ungranted tuples outside test code. On cancel detach the owned NIC before force-off; ACL changes alone may retain stateful flows. |
| MAC/L2 | F/U | Static MAC, MacAddressSpoofing Off, DHCPGuard/RouterGuard On; basic MAC ACLs permit only paired MACs plus minimum ARP. IP extended ACLs do not constitute a complete ARP/non-IP policy. Require port-scoped ARP/source-IP/non-IP witnesses; stop if native switch controls cannot supply the required denials. Guest firewall is defense in depth. No custom switch extension or external/internal fallback implicitly approved. |
| Host mounts/secrets | F/U | Gen2; no Enhanced Session, shared drives/clipboard, guest file-copy integration, passthrough, nested virtualization, host sockets, mounts or inherited host environment. Trusted disks only, no host mounting a guest-mutated VHD. Inspect integration/device configuration, then independent synthetic checks later. Secure Boot Microsoft UEFI CA template must actually boot; no disable-to-pass fallback. |
| Supervisor / test UID | F/U | Root-owned immutable supervisor and package/toolchain; test UID **10000**, no sudo/capabilities, no_new_privs, protected nondelegated cgroup, read-only root/package/deps, separate quota-limited output/tmp. Inherited seccomp denies `socket(AF_VSOCK)` and raw/packet sockets to the test tree; `/dev/vsock` permissions alone cannot enforce this. Test UID must not signal supervisor or write its protocol files. |
| Chromium / subprocesses | F/U | Non-root Chromium with explicit `chromiumSandbox:true` (default is false), no `--no-sandbox`. Exact root-owned browser-path AppArmor userns permission; no global userns/AppArmor disable. Permit sandbox-required namespace operations only through the reviewed policy; a blanket namespace ban conflicts with Chromium. Retain VM boundary, descendants' cgroup/seccomp/capability limits and sealed executables. Actual namespace/seccomp/sandbox startup evidence missing. |
| RAM/CPU/process ceilings | F/U | Static 4 GiB VM RAM, 2 vCPU with host processor Maximum=50; guest memory.max=3 GiB, memory.swap.max=0, pids.max=256 **including threads**, RLIMIT_NOFILE=1024, cpu.max=100000/100000. Readback and safe bounded subprocess/sandbox startup needed; P3 owns hostile resource tests. No cap increase to make a failing probe pass. |
| Disk/host ceilings | F/U | Fixed-size VHDX files, no automatic checkpoints/differencing growth; bounded scratch filesystem and all host partial/orphan/log/spool bytes counted. Fixed disks cap guest allocation, not arbitrary supervisor logs or I/O bandwidth. Proposed disk MaximumIOPS=500 must be supported/read back/measured; sustained shared-storage/thermal effects unknown. |
| Independent witnesses | F/U | Host Pktmon port counters/drop reasons plus bounded capture; trusted witness returns nonce/counters over a separate host-controlled Hyper-V socket. Host snapshots NIC/switch/ACL/VM state independently of worker claims. Instrument only named ports, no global capture of developer traffic. Pktmon exists but driver access denied; unsupported capture/drop visibility blocks the proposed proof path. |
| Force-off/disposal/recovery | F/U | Host stop ladder: NIC detach, finite guest grace, `Stop-VM -TurnOff`, host `Get-VM` Off plus owned resource inventory, bounded receipts then exact-ID removal. No guest PID/exit/heartbeat substitute; failure quarantines capacity. Preserve orphan/tombstone/evidence; no retry, broad delete, auto-redispatch or lifecycle cutover. Actual shutdown/storage durability untested. |

These mechanisms come from official documentation, not machine execution:
[named-pipe security](https://learn.microsoft.com/en-us/windows/win32/ipc/named-pipe-security-and-access-rights),
[Hyper-V sockets](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/make-integration-service),
[Python socket versions](https://docs.python.org/3/library/socket.html#socket.AF_HYPERV),
[extended ACLs and weight ordering](https://learn.microsoft.com/en-us/powershell/module/hyper-v/add-vmnetworkadapterextendedacl?view=windowsserver2025-ps),
[adapter guards](https://learn.microsoft.com/en-us/powershell/module/hyper-v/set-vmnetworkadapter?view=windowsserver2025-ps),
[CPU limits](https://learn.microsoft.com/en-us/powershell/module/hyper-v/set-vmprocessor?view=windowsserver2025-ps),
[cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html),
[fixed-disk allocation](https://learn.microsoft.com/en-us/windows-server/administration/performance-tuning/role/hyper-v-server/storage-io-performance),
[Pktmon](https://learn.microsoft.com/en-us/windows-server/networking/technologies/pktmon/pktmon),
[Chromium sandbox option](https://playwright.dev/docs/api/class-browsertype#browser-type-launch-option-chromium-sandbox),
[Chromium Ubuntu/AppArmor guidance](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/apparmor-userns-restrictions.md).
Some cmdlet/Linux compatibility tables document Windows Server; client-build behavior
still needs direct proof, despite commands being present here.
The Microsoft socket page spells one kernel symbol `CONFIG_VSOCKET`; actual Linux 6.8
[Kconfig](https://github.com/torvalds/linux/blob/v6.8/net/vmw_vsock/Kconfig) uses
`CONFIG_VSOCKETS`, with `hv_sock` for the Hyper-V transport. Check the real image config
and loaded transport rather than copying the documentation typo.

## 3. Exact candidate image and toolchain inputs

**Do not qualify the historical 1.58.2 / Chromium 145.0.7632.6 image as-is.** Google
fixed high-severity CSS use-after-free CVE-2026-2441 in Linux 145.0.7632.75 and reports
exploitation in the wild. Rejecting the older bundled build is a conservative security
inference; no binary/backport analysis was performed. Choosing a newer version is not
a security certification. ([Google bulletin](https://chromereleases.googleblog.com/2026/02/stable-channel-update-for-desktop_13.html))

| Input | Exact proposed selection / evidence and remaining qualification |
| --- | --- |
| Installer | **Ubuntu Server 24.04.5 amd64**, `ubuntu-24.04.5-live-server-amd64.iso`; published SHA-256 `97f3d7ffb032c3eb3b23d2c8be9cc76e60c2c1f2c0146ba5ba9fe01cafae0fd8`. Read official listing/checksum text only; image bytes and GPG signature not downloaded or verified. [Listing](https://releases.ubuntu.com/24.04/), [checksums](https://releases.ubuntu.com/24.04/SHA256SUMS), [verification procedure](https://ubuntu.com/tutorials/how-to-verify-ubuntu). |
| Kernel | Prefer maintained **GA 6.8** over unneeded HWE churn: `linux-image-6.8.0-149-generic` **6.8.0-149.149 amd64**, published .deb SHA-256 `b8757670b7ec8aead358d4fba420064b9f31d344c3393548105aca2b3956d2ab`. Pin matching modules/modules-extra, signed EFI chain and all dependencies in a reviewed Ubuntu snapshot/InRelease closure. Exact module/firmware/library hashes and kernel config are outstanding; ISO version alone does not identify installed kernel. [Package](https://packages.ubuntu.com/noble-updates/amd64/linux-image-6.8.0-149-generic), [checksum](https://packages.ubuntu.com/noble-updates/amd64/linux-image-6.8.0-149-generic/download). |
| Node / npm | **Node 22.23.4 linux-x64 glibc**, bundled **npm 10.9.9**. `node-v22.23.4-linux-x64.tar.xz` published SHA-256 `1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce`. Keep approved Node 22 family rather than add an unnecessary major migration. **Provisional only:** November 11 security release announced for Node 22 with high-severity impact; reselect/review exact patched 22.x before build approval, never substitute automatically. [Release/checksum](https://nodejs.org/en/blog/release/v22.23.4), [bundled npm](https://raw.githubusercontent.com/nodejs/node/v22.23.4/deps/npm/package.json), [security notice](https://nodejs.org/en/blog/vulnerability/november-2026-security-releases). |
| Runner / browser | Candidate **@playwright/test = playwright = playwright-core 1.65.0**, official registry stable at retrieval; bundled Chromium **158.0.8127.18 / revision 1254**. Select full Chromium Linux x64 headless mode, not system Chrome or a floating channel; separately identify headless-shell/ffmpeg if the exact launch requires them. Browser archive/executable hashes, native libraries and actual sandbox behavior outstanding. [Registry](https://registry.npmjs.org/@playwright/test/1.65.0), [tagged browser manifest](https://github.com/microsoft/playwright/blob/v1.65.0/packages/playwright-core/browsers.json), [requirements](https://playwright.dev/docs/intro#system-requirements). |
| Compiler / declarations | **TypeScript 6.0.3**, **@types/node 22.19.1**, transitive **undici-types 6.21.0** as an exact candidate set. Compiler 6 retains `lib/typescript.js` for the planned AST gate. Registry latest TypeScript 7.0.2 instead has a native platform package graph and different API exports: avoid that unnecessary first-profile migration. Node declaration version is a reviewed type surface, not runtime patch identity. Candidate config uses explicit ES2022/Node16 module and resolution, strict/noEmit; compatibility remains a builder test. [TS6 metadata](https://registry.npmjs.org/typescript/6.0.3), [TS7 metadata](https://registry.npmjs.org/typescript/7.0.2), [Node types](https://registry.npmjs.org/@types/node/22.19.1), [Undici types](https://registry.npmjs.org/undici-types/6.21.0). |
| Image/build identity | Proposed image name `ats-m5-ubuntu24045-pw1650-r1`; **not an existing image or qualified WorkerProfile**. Final VHDX, normalized file tree, all executable/library/config bytes, supervisor/collector, recipe/autoinstall, artifact manifest, SBOM/licenses/security disposition and signature-verification evidence need SHA-256 bindings. No final image/installed-tree digest can honestly be supplied before approved construction. |

**Kernel security disposition is also blocked.** Canonical's
[CVE-2026-98432 tracker](https://ubuntu.com/security/CVE-2026-98432) describes critical
IPv4 TCP remote code execution and labels noble vulnerable/work-in-progress in
6.8.0-149.149; its [changelog](https://changelogs.ubuntu.com/changelogs/pool/main/l/linux/linux_6.8.0-149.149/changelog)
contains the corresponding fix while the package index exposes that version. These
publication/status signals need reconciliation against signed repository metadata and
release/security confirmation. The listed kernel is an exact research candidate, not
an approved patched kernel. Do not enable networking or untrusted use on that inference.

The six candidate npm package tarball SHA-512 integrity values below were read from
official registry metadata. These are expected download identities, **not verified
downloaded bytes, signatures or an installed Linux tree**; provenance/signature checking
and current advisory review remain required. Runtime dependencies only are listed;
package development dependencies do not belong in the image.

| Package | Published integrity |
| --- | --- |
| @playwright/test 1.65.0 | `sha512-iGURLGuKDLakSEl7Pgfv8h7f+XLT+V861Wfhz0zlEl5nyFuKUopdkFBPKqTllTUp06aOwPuH8iuUEb3yp3MpbQ==` |
| playwright 1.65.0 | `sha512-F3AMWcR44qMBt4kq+6Kb6mX7bjGXshktKFOPULd7reED6ZJWevjbNRqysP7q+AATE9kdPEZBibex1BYsvpVoeA==` |
| playwright-core 1.65.0 | `sha512-vNSKgH6YqtN7cdT/L334zo0a+YwkrpicyrHJlWWPIm/Q+Nn2SWInil01oT0mbu96U4GgoRtCYQD9CzJQgju+lA==` |
| typescript 6.0.3 | `sha512-y2TvuxSZPDyQakkFRPZHKFm+KKVqIisdg9/CZwm9ftvKXLP8NRWj38/ODjNbr43SsoXqNuAisEf1GdCxqWcdBw==` |
| @types/node 22.19.1 | `sha512-LCCV0HdSZZZb34qifBsyWlUmok6W7ouER+oQIGBScS8EsZsQbrtFTUrDX4hOl+CS6p7cnNC4td+qrSVGSCTUfQ==` |
| undici-types 6.21.0 | `sha512-iwDZqg0QAGrg9Rav5H4n0M64c3mkR59cJ6wQp+7C4nI0gsmExaedaYLNO44eT4AtBBwjbTiGPMlt2Md0T9H9JQ==` |

Sources for the transitive runner identities:
[playwright](https://registry.npmjs.org/playwright/1.65.0),
[playwright-core](https://registry.npmjs.org/playwright-core/1.65.0).

**Existing bytes verified:** repository lock SHA-256
`671c8f36022cfaaa8d3836310284d6edfcdca56721517439653298309bf47b19`;
lock v3 resolves three Playwright 1.58.2 packages plus optional macOS fsevents 2.3.2
with an install script. Windows node_modules snapshot: **563 files / 13,063,150 bytes**,
inventory SHA-256 `76591519e0eb598f77dd75058d14fe87d2ee4d48dafd036f80de6bb9888a6e8a`.
Inventory algorithm: all regular files including .bin/hidden lock; reject links/reparse
points; sorted relative POSIX paths, rows `{path,size,sha256}`, UTF-8 JSON with sorted
keys and compact separators, then SHA-256. Bound 20,000 files/256 MiB. This is a Windows
byte snapshot, not Linux mode/ownership/dependency qualification. TypeScript/@types/node
are absent there. No browser binary inventory or execution was attempted.

**Necessary versioned correction, not a silent upgrade:**
[P1 profile](../app/worker_contracts.py#L148) pins runner/browser literals;
[closure planner](../app/core/artifact_closure.py#L67) requires 1.58.2 and rejects
install-script lock nodes even when optional; the legacy caret declaration also fails
its exact-version policy. [M3 binding](../app/result_contracts.py#L196) and
[reader](../app/core/playwright_results.py#L58) explicitly reject newer versions.
A new image therefore needs separately approved additive profile/result-binding/adapter
and typed-bridge work, preserving existing V1 bytes/behavior. Prove new JSON shape, IDs,
paths, nested suites, duplicate titles, retries/gaps and unknown-field rejection using
reviewed native reports; do not relabel a 1.65 report as 1.58.2. New adapter need is
verified from these version gates; a changed JSON schema is not yet demonstrated.
Simpler alternative: leave execution disabled with the old offline fixtures. Keep that
fallback. An arbitrary newer browser attached to 1.58.2 adds an unsupported combination
and does not resolve profile identity. No contract or lock changed in this task.

## 4. Resource budget, storage and operations

| Resource | Proposed finite budget / admission |
| --- | --- |
| Host + development | Target <=7.5 GiB physical use before a pilot; current ~13.21 GiB exceeds it. Retain >=2 GiB available after all reservations; pagefile not counted. Operator may close workloads separately; this task stopped none. |
| Worker | 4 GiB static / 2 vCPU / Maximum=50, one VM only; preserve specification's 3 GiB cgroup, 256 tasks, 1024 FDs, 1 GiB writable work/output and 128 MiB tmp. Chromium may exceed task headroom; a failed sandbox/startup requires reviewed correction, not weakened limits. |
| P2 witness / later Lab | Trusted static witness 1 GiB / 1 vCPU / Maximum=50. Future product Lab reserve **2 GiB assumed**, to be remeasured for its actual build; it is neither present nor authorized. |
| Supervisor + Hyper-V overhead | Reserve 1 GiB host RAM, supervisor process job ceiling 256 MiB; measured overhead/monitor latency still needed. |
| Aggregate | P2 worker+witness needs **>=8 GiB available before start** (4+1+1+2 reserve): currently short ~5.47 GiB. Later worker+2 GiB Lab needs >=9 GiB. No concurrent builder or other VM reservations may be ignored. 16 GiB is marginal even after closing workloads; 32 GiB/dedicated host is a recommendation, not an authorized upgrade. |
| Builder | One 6 GiB / 2 vCPU / Maximum=75 disposable Gen2 VM; worker/witness off. Require >=9 GiB available first. Maximum two clean build sessions, <=2 hours each; qualification worker invocations <=600s plus <=30s stop/disposal, collection <=60s, per spec. |
| Disk reservation | E: candidate only, subject to encryption/health/shared-disk checks. Fixed capacities: worker base 32 GiB, builder 32, worker copy 32, scratch 2, witness base+copy 16+16, artifact cache 16, evidence 1, host state/spool/log envelope 1 = **148 GiB**; reserve **160 GiB** including metadata. Keep >=32 GiB free outside reservation. E: capacity passes this arithmetic; D: does not, C: is not the preferred location. No IOPS guarantee from free space. |
| Logical evidence caps | Preserve 16 MiB/invocation, 64 objects, 1 MiB each stdout/stderr, 2 MiB screenshot, 64 MiB synthetic-store ceiling, 16 MiB spool and 512 KiB metadata reservation/invocation. Start with <=2 reserved full-output qualification invocations; all partial/orphans count. Larger physical volumes do not raise logical caps or authorize deletion. |

**Exact proposed names, not created or collision-qualified:**

- VM names `ats-m5-p2-builder-01`, `ats-m5-p2-worker-01`,
  `ats-m5-p2-witness-01`; only the worker+witness may run together. Rebuilds use fresh
  actual GUIDs recorded in a protected ownership manifest, never adopt an existing VM.
- Private switch `ats-m5-p2-private-01`; candidate subnet `192.0.2.0/29` used only inside
  it, worker `.1`, witness `.2`, deny-address witness `.3` on the same witness VM.
  Candidate MACs `00:15:5d:05:02:01` / `00:15:5d:05:02:02`; witness has no second NIC.
  Use `.3:9443` and `.2:9443` only as owned denied sinks. No public/LAN/metadata probes.
  Approve/pin witness name `m5-witness.test`, HTTPS 8443 and a private TLS identity later;
  no certificate or MAC/address assignment occurred here. Stop on collision.
- Root `E:\ATS-M5-P2` with `images`, `builder`, `invocations`, `witness`, `cache`,
  `evidence.vhdx` (1 GiB), `state.vhdx` (1 GiB). Evidence/state fixed containers are
  host-only, mounted under `C:\ProgramData\ATS-M5-P2\evidence` / `state`; never in guest.
  Require E: protection before any private bytes (or separately approved per-resource
  encryption); do not encrypt a whole existing drive without separate permission.
  Evidence ACL: SYSTEM/admin/supervisor full, approved operator read; state/key leaf
  has only explicitly approved controller/supervisor access. Disable broad inheritance;
  prove ordinary-user denial and encryption status. Parent ACLs observed today are insufficient.
- Host service `ATSM5SupervisorP2`; pipe `\\.\pipe\ATS-M5-P2-Control-v1`;
  proposed Hyper-V service registration/guest port above; guest unit
  `ats-m5-supervisor.service`, root-owned `/opt/ats-m5`, UID 10000 test slice.
  These are proposed service names, not a real-worker activation path.

Cleanup scope is **exact owned GUIDs and resolved manifest paths under this root** only,
after host Off proof and evidence finalization; refuse reparse points/foreign ownership.
No operation against existing Docker/WSL/VMs, Default Switch, host network policy or
unrelated disks. No checkpoints/saved-state reuse. Preserve receipts/partial/orphans and
quarantine failed cleanup. Raw access expiry 7 days, sanitized-derivative policy 30 days;
metadata retained, **no automatic purge/export or proven sanitizer**. Private capacity
exhaustion blocks admission. Keys/TLS provisioning, rotation/revocation and protector
escrow require explicit reviewed operations; none is generated by this report.

## 5. Trusted qualification order and independent review

1. **Close read-only unknowns first.** Operator/elevated read-only inventory must establish
   firmware/hypervisor/optional features, existing VMs/switches/reservations, storage health
   and physical layout, BitLocker protection and usable service privileges. Re-measure RAM
   over a representative development session and immediately before admission. No enable,
   stop, patch, reboot or storage/network change is part of that inventory permission.
2. **Review actual code and complete artifact manifest before provisioning.** Independent
   Windows/Hyper-V and Linux/browser-security reviewer(s), named by operator and independent
   of implementation, inspect supervisor/guest/transport/closure, privilege exposure, policies,
   keys/storage and trusted harness source. Record exact source hashes, findings/dispositions,
   allowed operations, expected counters/denials and stop owner. No independent review exists
   yet. Authoring missing services/adapters/harness requires a separate implementation scope.
3. **Approve acquisition/build separately and explicitly.** Immutable manifest must enumerate
   every exact artifact URL/size/hash/signature and Ubuntu snapshot InRelease/package closure,
   npm v3 lock bytes (six nodes, no fsevents), browser archive, system dependencies and allowed
   installer/maintainer scripts. Fetch only listed artifacts into bounded cache; construct
   read-only media with trusted tooling. Builder has no IP NIC/host shares/secrets. Execute
   only approved installs/scripts in builder; `npm ci --ignore-scripts --offline` is a build
   step, not something to run on this host. No per-invocation install/download/audit. Installer
   refresh and unattended updates disabled; patches cause new identities and requalification.
4. **Reproduce and seal.** Two clean builder runs with fixed autoinstall/recipe/tool versions;
   record all files/modes/owners/links, dpkg and npm closure, binaries/libraries, kernel config,
   SBOM/licenses/current vulnerabilities and exact exclusions. Compare executable/config trees;
   disclose timestamps/UUID/other nondeterminism and resolve differences independently.
   Record SHA-256 of each actual VHDX; bit-identical images are not claimed from a recipe.
   No guest-mutated disk is mounted on host to inspect its filesystem.
5. **Trusted no-network boot/transport/sandbox first.** Readback Gen2/UEFI/device/resource policy;
   exact VM/service/peer challenge exchange, supervisor/test UID separation, bounded 3-child
   task sample and sandboxed local static page. Verify real user namespaces/seccomp and
   absence of --no-sandbox; collect from protected supervisor plus host observation. No generated
   TS/config/collection and no adversarial fixtures. Readback is not an over-limit stress test.
6. **Owned network witnesses only.** Attach just two ports after policy readback. Trusted
   finite probe: one allowed HTTPS request, bounded denied tuple attempts (IPv4/IPv6, TCP/UDP,
   link-local/non-IP/MAC handling as reviewed); independent host drop/port counters plus witness
   nonce receipt. Assert attempted, allowed and denied counts and capture completeness; timeout
   or zero received alone does not prove filtering. Never route a probe to host/LAN/Internet.
   Stop if L2/IPv6 or capture semantics cannot be demonstrated by this native profile.
7. **Host stop and recovery.** Trusted fixture remains running on request; exercise graceful
   stop then forced Off, NIC isolation, controller/supervisor restart, missing/partial journal
   inventory and exact managed disposal. Measure 1s controller polling / 5s heartbeat and
   <=30s stop/disposal bound under the approved load; missing proof retains uncertainty/capacity.
   No effect replay or V1/V2 activation. Publish bounded evidence and independent review outcome,
   then stop for separate P3 permission. P3 owns malicious fixtures/limit attacks; P4 owns Lab
   good/seeded runs and full-chain integration. This plan passes no I/L acceptance today.

## 6. Fail-closed blockers and exact next approval scope

| Blocker | Owner / evidence required before dependent operation |
| --- | --- |
| B1 RAM / hidden reservations | Operator: >=8 GiB available for worker+witness, >=9 GiB builder; real inventory and representative readings. Otherwise use dedicated/higher-memory host under separate scope. |
| B2 platform access / firmware | Windows administrator: supported patched build, active virtualization, actual VM/switch/permission inventory and safe name/resource ownership. No assumption from running services or denied queries. |
| B3 private encrypted storage | Administrator + data owner: exact E: layout/health/protection and tested private ACLs/key access; current roots fail privacy requirements. |
| B4 security/version/artifact closure | Profile owner: retire historical browser for execution; resolve kernel CVE/publication status, refresh Node after November 11 notice, approve additive runner adapter/profile and complete acquisition/recipe/lock inputs before build. Independently review resulting installed-tree/image identities before worker provisioning. Today's metadata pins are insufficient final build authority. |
| B5 absent platform implementation | Implementer + independent reviewer: exact reviewed supervisor/guest/transport/collector/harness sources and native build chain; accept or reduce broad Hyper-V management privilege. No flip of P1 false/offline fields. |
| B6 unqualified denials / observation | Platform reviewer: trusted socket/sandbox/L2/IPv4/IPv6/cgroup/capture/force-off evidence on this host. Unsupported native controls require a separately reviewed design correction, never a permissive fallback. |
| B7 ownership/review/operations | Operator: named independent reviewer and stop owner, artifact/harness manifests, private TLS/key/retention/cleanup approval. No operational grant, product Lab or cutover requested in P2. |

**Next P2 provisioning approval request (P2-B builder only; proposal, not currently signable):**

> After B1-B5/B7 preparation evidence is attached and independently reviewed, approve
> only revision M5-P2-READINESS-2026-11-07-v1's `ats-m5-p2-builder-01` with no IP NIC,
> required reviewed transport/service registration and private evidence/state storage
> under the exact named roots. Reserve 160 GiB for the complete future footprint;
> enforce the builder's 6 GiB/2 vCPU/time caps and >=9 GiB available-RAM admission.
> Approve only acquisition of artifacts enumerated by exact URL/size/digest/signature
> in the attached immutable input manifest and two isolated builder sessions. Permit
> only enumerated trusted build/install scripts inside that disconnected builder.
> Authorize only the reviewed service identity/group/DACL changes, host-only receipt
> key provisioning/rotation, fixed-image sealing and exact owned-builder stop/disposal.
> Stop for independent review of actual image/installed-tree hashes and build evidence.
> No worker/witness VM, switch, network qualification or private TLS provisioning yet.
> No preexisting VM/switch/service, host firewall, whole-volume encryption,
> firmware/OS update, WSL/Docker or unrelated resource may be changed. Stop on missing
> prerequisite, collision, quota overrun, uncertain isolation or failed Off/disposal
> proof. No generated/untrusted fixtures, real targets, lifecycle enablement/cutover,
> product integration, P3/P4, automatic purge/export, Git commit/push or deployment.

**Subsequent P2-Q approval, after P2-B evidence review:** explicitly bind the sealed
image/installed-tree/harness hashes and reviewer; approve just `ats-m5-p2-worker-01`,
`ats-m5-p2-witness-01`, `ats-m5-p2-private-01`, their stated addresses/ports/MACs,
private TLS provisioning and port-scoped Pktmon evidence, and at most two fresh trusted
qualification invocations (each <=600s plus 30s stop) for steps 5-7. Require >=8 GiB
available first; builder off; all quotas/denials/cleanup restrictions above apply. Stop
for independent evidence review before requesting P3. This second approval prevents
unknown build outputs becoming approved worker images automatically.

Required input manifest, reviewer identity and implementation hashes **do not exist yet**;
they must be reviewed before P2-B approval. Output image hashes belong to the subsequent
P2-Q approval. The immediate useful next scope is read-only elevated/operator inventory
plus separately scoped offline profile/adapter/supervisor preparation. Unconditional
provisioning is not justified by this host snapshot.

## 7. Capability reconciliation and verification

Against the unchanged [persistent tracker](ROADMAP.md#persistent-capability-delivery-tracker):
**completed here** is readiness evidence/planning only (FIT-13). **Due before P2** are
scoped EXEC.A1/A2, RECOVERY.A1/A2, DATA.A1/A2, FRAMEWORK.A1..A4, OBS evidence and
AUTHENV guest-policy preparation; their actual controls remain **blocked** by B1-B7.
FIT-03 independent review and FIT-04 clean build are open; FIT-06/07/08/11 actual
security/integration/recovery evidence remains unrun. **Deferred with existing triggers:**
P3 adversarial I evidence, P4 Lab L evidence, separate product UI/generation-POM/OBS/EVAL
integration, protected auth/manual/model/framework expansion, PORT second profile and
SHOWCASE publication. Review at their existing P3/P4/working-slice/release gates. All 19
owners, 40 acceptance families and F01-F17 remain unchanged; no runtime or quality claim.

Only this report and NEXT_STEPS.md changed. Actual validation:
`.venv/Scripts/python.exe -B tests/m5_review.py` passed **39 Markdown files, 905 local
links, 367 anchor references, 12 decisions, 40 staged acceptance families, 19 delivery
owners**. `git diff --check` passed; both changed UTF-8 files passed bounded
private-key/provider-token/credential-URL/JWT/email pattern review. All **144 other
tracked files** matched pre-edit byte hashes, HEAD stayed at the P1 commit and the index
remained empty. This is self-review, not independent security review. No unit/browser/
LLM/guest tests were rerun for this documentation task.
Official page retrieval supplies metadata evidence only, not local artifact verification.
The Google bulletin's Firecrawl body was blocked; the official page was read through
the web fallback. No security advisory absence or complete supply-chain audit is claimed.
