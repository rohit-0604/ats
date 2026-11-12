# Local read-only operator console

The console inspects the original persistent project, reviews, API reports, criterion
coverage, diagnostic controls and repair evidence. It has no review-write, execute,
automatic repair, proxy, arbitrary-file or legacy F01 route. All consequential work
continues through its existing separately authorized service boundary.

## Start and develop

```powershell
.venv/Scripts/python.exe -B -m app.operator_console --workspace tmp/enterprise-20261109/realworld-project --port 8765
```

Open http://127.0.0.1:8765; stop the foreground server with Ctrl+C. The private
workspace and original evidence must exist locally and are excluded from Git.
No target, provider, dependency installation or Docker startup is needed.

The frontend uses native-DOM TypeScript compiled to local ES modules; no framework
runtime or remote fonts/assets. Edit `app/operator_frontend/*.ts`, then use:

```powershell
.venv/Scripts/python.exe -B scripts/build_operator_console.py
.venv/Scripts/python.exe -B scripts/build_operator_console.py --check
```

The default uses the retained TypeScript5.9.3 qualification package; `--typescript`
accepts another existing package directory of that version. Startup serves emitted
assets. Clean-machine dependency/bootstrap qualification remains FIT-04 work.
Pinned Lucide0.468.0 icons retain their local license/provenance.

## Use

Project separates six tests from five passed criteria, two manual/UI HOLDs and two
deferred criteria. Executions show admission dates, duration, request counts and
receipt-ordered tests. Test detail retains original oracles, actor/resource aliases,
observed checks, dependency explanations and original assertion byte ranges.

Traceability links requirements, criteria, approved scenarios, tests and observations.
Manual/deferred scope never becomes an automated pass. Investigations compare the
seeded observation with an independent control, rationale and uncertainty. Repair
shows the original proposal, exact delta and both actual validation builds. Reviews
separate effective M0/M1/M2-R sequences1/1/2 from the historical pending proposal.

Ctrl+K opens evidence search; arrow keys/Enter navigate; Escape closes. Filters
survive drill-down in memory. IDs have exact-copy feedback and expandable values.
Refresh revalidates stores and clears cached success on failure.

## Service and security boundary

[Read model](../app/core/operator_read_model.py) uses existing read-only stores,
API replay/custody and diagnostic inspection services. The
[sources catalog](operator-console/sources.json) pins existing API/batch manifests;
it is not approval or attestation. Browser identities only select verified in-memory
data and cannot resolve paths, destinations or grants.

[HTTP adapter](../app/operator_console.py) binds loopback and serves an exact asset
allowlist plus one authenticated same-origin read endpoint. Host/Origin/Fetch-Site,
HttpOnly/SameSite cookie, method/path/query denial, CSP and safe text-node rendering
are tested. No CORS, exports or arbitrary downloads. Private responses, headers,
credentials and session values are omitted; bounded display text is redacted.

This is a trusted single-operator tool, not hostile same-user isolation or hosted
multi-user authentication. Inner M3 `untrusted_import`, local custody, controlled
diagnostic origin and human decisions remain different claims. FIT-03 and production
ingestion/attestation are open. The separate legacy runtime's F01/F02/F03/F11 remain.

## Historical UI qualification

The earlier console/redesign phases recorded70focused tests,45browser checks,
17before/33after/sixedge screenshots and independent rendered design critique/fixes.
They were scoped local evidence, not full accessibility, human usability or a human
security audit. This engineering reset does not redesign or rerun browser/UI work.

Removed the86bulky UI evidence/source artifacts from the source tree after exact
archive verification, including66screenshots. Their original bytes, original JSON
records, design/research/critique and reports are retained in the verified local
`tmp/engineering-reset-20261112/recovery-before.zip`, indexed by their original paths.
[Cleanup hashes and recovery](history/DOCUMENTATION_CONSOLIDATION_2026-11-07.md#2026-11-12-recoverable-consolidation).
The runtime sources catalog and immutable execution/diagnostic evidence remain in place.

Next operator write work needs subject/sequence-bound review forms and a separately
reviewed execution operation. [Active objective and acceptance](CURRENT_STATE.md).
