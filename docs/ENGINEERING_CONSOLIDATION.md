# Engineering consolidation — 2026-11-15

Scope: local consolidation after RealWorld and Vikunja acceptance, starting at
`076aa875997782d696c9738d4cb577f63b644ccd`. No new inference, application run,
installation, provider access or publication. Historical evidence stays in place.

## Measured distribution and retention

The full scan counted **60,486 files, 2,369,469,491 logical bytes (2.207 GiB),
2,488,669,552 allocated file bytes (2.318 GiB)**. Git classified 1,001 tracked,
57,120 ignored, three newly untracked implementation/test files and 2,362 Git
metadata files. This is a point-in-time scan before the remaining consolidation
files were added; it includes the first inspection output. It is not a changed-file
count. No allocation errors or reparse points were found.

| Category | Files | Logical bytes | Allocated bytes | Retention |
| --- | ---: | ---: | ---: | --- |
| Tracked source, scripts, prompts | 232 | 2,038,152 | 2,437,656 | Active product source, including maintained legacy paths |
| Tests | 95 | 1,074,876 | 1,246,144 | Necessary regression checks |
| Curated test fixtures | 25 | 140,911 | 178,752 | Necessary controlled evidence |
| Curated examples | 35 | 219,575 | 295,688 | Reviewed examples, not current runtime authority |
| Documentation | 606 | 4,143,276 | 4,984,952 | Authorities and dated evidence; no bulk removal justified |
| Tracked configuration | 8 | 15,617 | 33,088 | Active configuration |
| Installed dependencies, excluding bytecode | 35,254 | 1,354,751,972 | 1,424,662,968 | Retain; clean reinstall and legacy dependency removal unqualified |
| Bytecode | 18,178 | 350,653,865 | 388,710,920 | See exact cleanup below |
| Ignored development files and evidence | 3,544 | 598,419,355 | 604,151,248 | Mixed; preserve referenced workspaces and original output |
| Runtime databases | 97 | 23,740,416 | 23,740,416 | Durable authority/accounting/replay evidence |
| Archives | 8 | 15,263,377 | 15,278,080 | Recoverable evidence; retain |
| Generated artifacts | 15 | 322,508 | 345,224 | Retain where receipts refer to them |
| Other ignored/untracked | 27 | 500,606 | 546,000 | Unknown or still referenced; no deletion inference |
| Git metadata | 2,362 | 18,184,985 | 22,058,416 | Preserve history |

`.venv/Lib` dominates: 50,083 files / 1,617,895,837 logical bytes including
bytecode. Largest individual binaries include torch_cpu.dll (264,942,080 bytes),
Playwright Node (89,953,280), Chroma Rust (59,475,456) and FAISS OpenBLAS
(51,076,488). These are dependencies, not duplicate ATS implementations.
Windows allocation uses [FILE_STANDARD_INFO.AllocationSize](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_standard_info);
global totals deduplicate file identities. Directory/MFT overhead and Docker's
external image/volume storage are excluded. Category totals count paths.

Nine byte-identical groups of files at least 1 MiB contain **468,620,152 duplicate
logical bytes (446.9 MiB)**. The largest is fourteen 27,868,174-byte Groq tokenizers
(362,286,262 redundant bytes). Others include two Gemma tokenizers, pinned
TypeScript/Playwright runtimes and two Flint tokenizers. These copies have workspace
or qualification/evidence references. Consolidating them requires verified reference
migration; no hardlink substitution, deletion or savings is claimed for them.

Static AST inspection covered 256 tracked Python modules. Zero static imports do
not establish disuse: scripts have CLI callers, `application_api_child` is launched
as a child process, and relative/dynamic/historical references are not fully resolved.
The two-line core worker diagnostic is a compatibility import, not a duplicate
implementation. No source module or dependency was removed on filename heuristics.

## Exact cleanup and locations

The operator approved manifest SHA256
`c918f7a5a003a2e82b2176c2546b00e59a88a8c923ca7375ed2442bf11a04049`
through `call_3b11db79fbd74e2daa698648b83c0f29`. Sixteen exact regular, single-link
files were removed after contained-path, non-reparse and file/source/archive hash
checks: fourteen stale source-paired caches and two superseded inspection outputs
created in this increment. Both raw outputs have byte-exact verified gzip copies.

**Actual removal: 10,348,509 logical / 10,375,168 allocated bytes.** New archives
use 2,378,954 logical bytes, giving **7,969,555 bytes (7.60 MiB) net logical
savings for this cleanup transaction**, before other new source/review outputs.
Only 324,970 bytes of removal came from pre-existing stale caches; most savings
compress this increment's inspection output. No large historical cleanup is claimed.
All 6,344 protected historical files passed before/after hashes. All 18,162 valid
caches and two unpaired caches remain, preserving useful startup work.
The final metadata scan before checkpoint review counted60,485files /
2,371,573,332logical bytes. Against the initial fast scan (60,482files /
2,368,384,334bytes), the workspace grew3,188,998bytes (3.04MiB), mainly retained
inventory/verification archives. The cleanup transaction savings above are not an
overall workspace reduction. Final allocation was not remeasured.

Implementation/curated fixtures remain under tracked `app/`, `scripts/`, `tests/`
and `examples/`. Existing immutable evidence remains at its recorded `tmp/`,
`cache/`, `memory/`, `output/` and `monitoring/` paths; **tmp is not disposable by
name**. New consolidation manifests/measurements live under ignored
`artifacts/consolidation/20261115/`, outside source. Future scratch belongs under
`artifacts/scratch/<task>/`; deletion still requires classification/reference review.
No existing ledger, approval, response, receipt or workspace was moved.

The maintained [inventory command](../scripts/repository_hygiene.py) writes a fresh
read-only inventory under `artifacts/`; it has no deletion mode or application imports.
It checks cache headers, source pairing, links, retained locations and direct cache
filename references. It is an aid to exact review, not permission to remove files.
`.vscode/settings.json` excludes dependencies/evidence from routine watchers/search
and hides bytecode; source stays visible. Other personal editor files stay ignored.
[VS Code workspace settings](https://code.visualstudio.com/docs/configure/settings)
support this policy; editor latency improvement was not measured.

## Reuse and remaining application coupling

The minimal interface already exists in [ApplicationProfileV1](../app/application_adapter_contracts.py):
auth scheme, operation method/route, payload/capture paths, typed string/integer
bindings and owned-data lifecycle. Reviewed M0 and intent grounding own business
oracles; [dependency planning](../app/core/intent_dependencies.py) derives unique
execution dependencies. The adapter validates actor, session, origin, fresh resource,
payload and capture types. Its controlled mock port alone is not live qualification.

| Concern | Current reusable boundary | Remaining specific integration |
| --- | --- | --- |
| Auth, routes, schemas, captures | RealWorld/Vikunja JSON profiles; typed bindings | Token/Bearer JSON only; provisioning/login envelope and identity checks differ |
| Planning | Shared semantic intent/dependency compiler | Source-to-M0/oracle bindings still need review; no automatic discovery-to-authority |
| Package | Shared Playwright compiler and explicit environment V2 | Static profile activation, Vikunja template/material selection, V1 compatibility defaults |
| Test data/cleanup | Explicit owned-resource lifecycle and scoped synthetic identities | Article tables vs projects/tasks/Inbox IDs; reset and fixture semantics remain specific |
| Isolation | Shared custody, deadlines, claims, private pipe and host verification | RW two containers; scratch Vikunja requires CHOWN-only initializer plus private namespace anchor/target/worker |
| Results | Shared native IDs, M3 reconciliation, host transcript support | Exact 13/14-request ceilings, domain datasets, Vikunja profile/uncertainty checks |

Actual coupling is in `api_execution_contracts.py`/`vikunja_execution_contracts.py`
(origins, images, topology, mutation lists), adapter execution/fixture code and
`application_profiles.py`/`vikunja_package.py` (finite profile/template activation).
Legacy `app/agents` is the browser/extraction/repair path, not the API runner.
Deleting it or its ML dependencies would require an independent legacy-owner review.

This increment extracts only contiguous ordinals/request ceiling and positive host
support for native passes into `selected_api_results.host_transcript_issues`.
Both adapters call it while retaining their different dataset/profile/uncertainty
gates and issue ordering. This removes proven duplicated mechanics without merging
different runtime topologies. A universal runner/plugin would add authority and
compatibility risk without a third qualified requirement; it was not introduced.

Configuration-driven onboarding is therefore **partial**. Blockers are static
profile/template selection, reviewed source-to-obligation binding, broader auth/schema
types, qualified topology/image/provisioning/reset descriptors, app-specific worker
fixtures and legacy/API harness separation. A declarative profile alone cannot grant
target authority or establish runtime qualification.

## Timing and the implemented optimization

Historical measurements, seconds; intervals overlap and must not be summed:

| Phase or observation | RealWorld | Vikunja | Evidence/limit |
| --- | ---: | ---: | --- |
| Host operation | 76.265 | 78.359 | Host receipt timer |
| Worker child | 64.749 | 57.008 | Retained child measurement |
| Playwright native run | 49.432 | 41.393 | Native stats |
| Target create → start | 1.702 | 1.112 | Retained Docker metadata |
| Initializer / anchor create → start | n/a | 1.172 / 1.162 | Retained Docker metadata |
| Target start → first registration claim | 1.818 | 4.084 | Cross-clock/file-write readiness upper-bound proxy |
| Worker start → native start | 15.467 | 15.797 | Cross-clock startup proxy |
| Native start → first test | 15.512 | 15.116 | Native clock; collection/setup not separated |
| All HTTP bridge calls | 2.843 | 3.174 | Sum of timed private-pipe calls; includes provisioning |
| Functional HTTP bridge calls | 2.031 | 2.454 | Subset of preceding row |
| Receipt write → M3 report write | 0.667 | 0.693 | File-write proxy, not isolated M3 CPU time |
| Worker exit → target stopped | 1.748 | 1.307 | Docker stop-tail proxy, not full cleanup |

Preparation before first container create, exact readiness CPU, collection/import/
TypeScript and detailed evidence/shutdown phases lack separate historical timers.
Approximately thirty seconds before the first test suggests startup/collection
work, but Windows bind mounts/imports are hypotheses, not established causes.
No speculative warm-container change was made. Retain pinned images/dependencies
and valid bytecode for developer checks; acceptance still needs fresh owned state.

Read-only profiling located a smaller proven bottleneck: authority validation
compiled the same design twice in one boundary. The new private renderer consumes
that boundary's freshly verified resolution. Public rendering still resolves;
every subsequent validation recompiles. There is no cross-call approval/source cache.
Paired alternating four-sample before/after authority checks yielded:

| Application | Before median | After median | Reduction |
| --- | ---: | ---: | ---: |
| Vikunja | 0.881439s | 0.751837s | 14.70% |
| RealWorld | 1.057901s | 1.025008s | 3.11% |

Results were identical and workspace DBs unchanged. This measures authority checks,
not a newly executed end-to-end run. Negative tests cover tampered intent, fresh
validation on the next call and public-renderer checks. A shared persistent cache
was the simpler-looking alternative but risks stale authority; local reuse avoids it.

## Finite development envelope proposal — not implemented

The current executor writes its immutable single-use claim **before** Docker create.
A pre-start failure therefore consumes the packet; a claim without a complete result
is uncertain/no-resend. Historical one-run/no-retry approvals did not authorize
additional names or attempts. An initializer that changes volume ownership is an
effect even if the application never starts.

Smallest proposal: a separately reviewed preflight envelope with exact pinned assets,
trusted helpers, mounts/resources, deadline and a finite list of fresh names/slots.
Only complete metadata proving no process start (zero StartedAt/PID, no application,
generated worker or HTTP effect), unchanged package/oracles and a known failure may
consume a distinct setup slot. Preserve each failed claim. Unknown create/start,
timeout, any started process, target effect, changed scope or exhausted budget stops.
Provisioning such as CHOWN must be explicitly authorized separately. After preflight,
actual target mutation still requires a fresh exact target grant.

Transparent retries would conflict with existing V1/V2 `no_retry` packets. A phased
profile would require new contract/negative-test qualification, so this increment
leaves authority unchanged. Required future negatives: unknown outcome, start/effect,
extra name, changed package, expiry and exhausted slots all deny; existing consumed
claims must continue to produce zero Docker sends. No historical grant is reusable.

## Verification, evidence and capability review

Detailed local artifacts: `artifacts/consolidation/20261115/` contains
`inventory-summary.json`, byte-exact inspection gzip archives, `cleanup-manifest.json`,
`cleanup-receipt.json`, `static-callers.json`, `authority-benchmark.json`,
`container-timestamps.json` and `execution-breakdown.json`.

RealWorld run `17acb4ee-e239-48c8-850f-cd8d93035621` and Vikunja run
`6bd54332-2a02-4135-b9fb-2aaff557ee75` remain at their original
`tmp/api-run-20261110/` and `tmp/vikunja-run-20261115/` paths. Pure offline M3
reconciliation reproduced both original reports byte-for-byte, six passing tests
each; no process calls were permitted. Package identities remain
`609630c0…f06fdc6` and `57a9d652…bd11093`. Original model output, M0/M1/package
decisions, claims, receipts, all historical unknown-cost holds and retained volumes
are untouched. The unrelated comparison JSON remains excluded from the checkpoint.

Affected regression command (PowerShell, `PYTHONPATH=tests;.`):
`.venv\Scripts\python.exe -B -m unittest test_resolution_reuse test_host_transcript test_repository_hygiene test_scenario_intent test_intent_dependencies test_vikunja_planning test_vikunja_package test_api_execution test_vikunja_execution test_vikunja_runtime test_selected_api_package`.
Initial result: **102 checks /143.650s,101 passed,one failure,zero errors/skips**.
The failure expected the old global M2 blocker; loading HEAD's validation in memory
reproduced it (one failure/3.155s). Current status requires a selected API package;
unqualified package intake still rejects. The test now checks that exact blocker,
generation blocked and execution disabled. Follow-up: that test plus five inventory
checks **6 passed/3.760s**, including the added hardlink-protection case. Thus
103 distinct affected checks have passed across these runs, not a new full-suite run.
The new compilation-count regression had first failed against the old double
resolution, then passed after the fix. No assertions/oracles were weakened.

No full-suite, maintained CI/lint/type, production trust, general
model-quality or portability claim follows. Historical640/two failures and FIT-03
remain open.

Affected ATS-FIT review: FIT-01/02/08 retain exact plan/package lineage and identical
historical M3 bytes; FIT-06/07/11 retain tamper, host-support, hardlink, consumed-
claim/no-resend and immutable-file denials. FIT-13 requires local link/inventory
validation at checkpoint. FIT-03 remains open: this is same-author review, with
no independent attestation. FIT-04/05 clean-install/maintained CI/lint/type and
FIT-09/10/12 quality/defect/portability need their existing separate evidence; none
was replaced by these checks. Owners and next review triggers remain in the tracker.

Completed scoped DATA/RECOVERY/OBS/EFFICIENCY/EXT work is exact cleanup, measured
reuse, shared checks and preserved evidence. Due is the reviewed local checkpoint.
Blocked is config-only live onboarding and finite-envelope contract qualification.
Broader WORKFLOW/HITL/COVERAGE/EVAL/AUTHENV/MODEL/LAB, manual/UI/framework, CI/PORT
and release obligations retain existing owners/gates. Reconsider at a separately
authorized onboarding, runtime-contract or release task. All nineteen owner rows
and original acceptances survive; no capability is silently removed or fully closed.
Stop after this consolidation; no third application or model experiment is authorized.
