# Secure foundation and two application adapters

## Actual Vikunja acceptance - 2026-11-15

The source-reviewed [M0](../examples/applications/vikunja/baseline.reviewed.json)
and [source witnesses](../examples/applications/vikunja/source-bundle.reviewed.json)
received actual approval; the older draft below remains historical. Six original
Groq business rows passed actual M1/package review and real isolated Vikunja0.24.6
execution:6tests/5criteria/14HTTP,78.359s,0retries/uncertain calls. Owner A's task1
in project3 survived B's403 rename with original title; cleanup restored default
Inbox project IDs1/2 and no tasks. All four containers stopped.0.267s zero-effect
replay left all four DBs/evidence unchanged. [Acceptance](../examples/model-routing/vikunja-m1.public.json).

The existing compiler now activates Bearer/integer support through explicit V2
application environment binding; V1 bytes remain qualified by affected tests.
Positive-integer plans require the updated reader; legacy V1 compilation rejects
that operator. Explicit V2 environment/profile binding activates it; old persisted
bytes are not migrated.
A separate static application execution adapter preserves authority, no-resend,
private IPC and M3 while avoiding RealWorld data/session/target assumptions.
The scratch target uses a bounded private PID/network anchor; generated code has
its own nonroot network-none worker. Fresh volumes forbid image copy-up. Two early
setup failures and all inference failures/holds remain intact; no oracle weakened.
Review-only pinned upstream text retains its source/license notices; no upstream
Go implementation is incorporated into ATS execution logic. [Source notice](../examples/applications/vikunja/NOTICE.md).
No general model quality, production isolation, portable release or independent
security review is established. [CURRENT_STATE](CURRENT_STATE.md) owns exact evidence.

## Historical offline boundary - 2026-11-12

2026-11-12. Offline implementation and local checkpoints are authorized. No new
model call, credential access, target start/mutation, install, publication or deployment.
[CURRENT_STATE](CURRENT_STATE.md) is the handoff; this page owns the adapter boundary.

## Implemented boundary and acceptance

[ApplicationProfileV1](../app/application_adapter_contracts.py) is an additive,
strict description. It does not migrate M0-M5, issue authority or approve an oracle.
The [static registry](../app/adapters/application_profiles.py) selects reviewed
data files and verifies local source digests. No caller-supplied executable plugin
or profile filesystem path is loaded.

[Generic request/capture functions](../app/core/application_adapters.py) share
scope, origin, actor/session/freshness, operation, payload and resource validation.
They handle string and integer captures without coercion and keep private values
out of representations. The controlled port admits exact `httpx.MockTransport`
and `.invalid` destinations only. It has finite calls, no redirects/retries and
closes after an uncertain response, 429 or server failure. It is a test port,
not an execution worker, durable effect ledger or hostile same-process boundary.

| Profile | Wire/session/resource differences | Independent expectation |
| --- | --- | --- |
| [RealWorld](../app/adapters/profiles/realworld.json) | Token header; user/article envelopes; returned string slug | Existing preserved [source pack](../examples/realworld/article-ownership/source-pack.json) and [expectations](../examples/realworld/article-ownership/independent-expectations.json) |
| [Vikunja](../app/adapters/profiles/vikunja.json) | Bearer JWT; flat login/project/task bodies; returned positive integer IDs | New [pinned API extraction](../examples/applications/vikunja/source-contract.json), [provenance](../examples/applications/vikunja/provenance.json), [M0 draft](../examples/applications/vikunja/baseline.draft.json) and separate [expectations](../examples/applications/vikunja/independent-expectations.json); inferred, pending human review |

The source-derived Vikunja workflow is: register two synthetic users, log in and
verify each identity; A creates a private root project and a task; A reads the
task; unrelated B attempts a task rename and receives 403; A reads unchanged
state; A deletes the task, verifies 404, then deletes the project. The scripted
fixture exercises 14 requests; those are **mock requests, not application traffic**.
The update handler returns an Echo 403 when project write rights are absent;
it does not establish a numeric domain error code. Expectations do not assume one.

Lifecycle definitions require a fresh owned disposable instance and per-run
synthetic identities. Cleanup is explicit and ordered, never inferred from a
timeout; uncertain effects hold state without resend/cleanup. Volume disposal
needs separate authorization. These are tested definitions, not actual reset proof.

## Candidate decision and remaining runtime work

Vikunja v0.24.6 is pinned to
[`c934124b88e6ca239377ca39d32645b64b17e3de`](https://github.com/go-vikunja/vikunja/tree/c934124b88e6ca239377ca39d32645b64b17e3de).
Its [source license](https://github.com/go-vikunja/vikunja/blob/c934124b88e6ca239377ca39d32645b64b17e3de/LICENSE)
declares AGPL-3.0-or-later. No upstream implementation code is vendored into ATS.
Pinned source/API access, a different domain/auth/lifecycle and a SQLite setup
without a paid service justify this **offline candidate**. This older release is
not represented as current, supported or security-audited. Actual resource use,
image availability and Windows/container compatibility are unmeasured.

The simpler alternative was to parameterize the RealWorld origin and header.
That leaves fixed article setup, table counts, 13/11 call assumptions, string-only
generated captures and the Node-in-target pipe. Two declarative wire profiles plus
an explicit application adapter are the smaller honest boundary. A generic worker
or plugin framework would add unqualified scope. Evidence against this choice would
be a third bounded API domain needing domain conditionals in the generic functions.

Existing RealWorld execution and controlled diagnostics now live in application
adapters with compatibility entry points. Their exact packet/profile schemas,
reviews, original package/oracle bytes and old receipts are retained. Code moves
invalidate old source qualification fingerprints; they do not renew consumed grants.
Historical discovery, response projections, read gateway and diagnostic intake
also reside in explicit application adapters behind compatibility imports. These
qualified historical profiles do not support arbitrary applications.

Before actual Vikunja execution:

1. Review the inferred M0 requirements/oracles and exact selected scope/actors.
2. Qualify generation/package intake for Bearer auth and integer captures. The old
   selected-package TypeScript helper still uses Token/string captures; the new
   descriptive profile cannot silently enter that existing execution family.
3. Pin image/build/dataset identities and qualify isolated target/session/data
   adapters, bounded readiness, network denial, resources and cancellation. The
   scratch Vikunja image cannot use RealWorld's Node-in-target pipe unchanged.
4. Obtain fresh exact package, mutation and one-use execution authorization.
5. Reconcile actual native test/criterion IDs and host custody through M3, then
   supply genuine failure/control evidence. Offline diagnosis currently demonstrates
   an unchanged-oracle **abstention**, not a new confirmed application defect.

## Verification and compatibility

```powershell
.venv/Scripts/python.exe -B scripts/qualify_application_adapters.py --output tmp/application-adapters/new-run
.venv/Scripts/python.exe -B -m app.product_cli --workspace tmp/unused inspect-application-profile --profile vikunja-task-v1
```

The inspection command does not open/create that workspace. Qualification includes
both wire formats, a 14-request scripted task workflow, source freshness, scope/
session/path/type/native-transport denials, uncertain-send closure, M0 draft parsing,
existing diagnosis abstention, legacy quarantine and affected compatibility tests.
[Compact result](checkpoints/application-adapters-20261112.json) records actual
counts/fingerprints, errors and limitations. Initial focused run:261/263 passed,
2 failures,0 errors/skips,1188.641s. Link failures were corrected. Final affected
run:109/110 passed,1 failure,0 errors/skips,75.104s;27 routing checks passed in
188.325s. After omitting an unused public example JWT from the API extraction
and refreshing pending source/profile digests,20 adapter tests passed in20.696s.
No wire rule or oracle changed. The unchanged pre-M2 blanket source-byte assertion still fails against
authorised later changes; no clean suite claim is made. Seven legacy bodies are
byte-identical to the reset baseline after removing their denial guards, and all
18 existing contract files are unchanged. The development-harness owner must
reconcile the historical freeze before CI or a maintained-green-suite claim; no
assertion is skipped or relaxed here. No full-suite rerun or live trial is implied.
FIT-01/02/06/07/08/11/13 receive scoped evidence; FIT-03 remains open.

## Context engineering: precise next slice

Build a bounded context-manifest preparation function and an independent offline
evaluator through the existing V2 proposal/graph path. Inputs are reviewed M0
criterion/oracle identities, profile/source-fragment digests and selectors, actor/
resource dependencies, separate observation/uncertainty references, retrieval time/
revision and a model/deployment-specific token/framing budget. Output is immutable
selected context plus explicit exclusions/unknowns, never automatic authority.

Use both domains: article ownership/Token/string captures and project write rights/
Bearer/integer captures. Hold out distractors: swapped auth schemes, foreign-domain
endpoints, obsolete source revisions, unauthorized actor dependencies and observed
200 responses conflicting with an approved 403 oracle. An evaluator independent of
the selector must detect lost or altered oracles and missing provenance; compare a
simple curated fragment selection baseline under equal budgets before adding RAG.
No new context engine or model-quality claim is implemented in this increment.

## Capability reconciliation

All 19 owners remain in the [delivery tracker](ROADMAP.md#persistent-capability-delivery-tracker).

| Owners | Scoped disposition and next review trigger |
| --- | --- |
| EXT, AUTHENV | Completed offline profile/request/capture/session denials; actual identity and worker compatibility blocked until runtime qualification |
| EXEC, DATA, RECOVERY, OBS | Completed legacy containment and recoverable local checkpoint; broader isolation, durable second-target effects/governance/telemetry due at runtime integration |
| WORKFLOW, DIAG, COVERAGE | Completed source-backed pending M0 input and fixture diagnosis intake; full second-app generation/review/execution/M3 is blocked at the runtime prerequisites above |
| MODEL, EVAL, EFFICIENCY | Due next: context provenance/budgets and independent equal-budget evaluation; current routing/unknown holds preserved, no new real provider claim |
| POM, FRAMEWORK, MANUAL | Deferred to existing framework/manual gates: this API descriptor does not qualify browser/manual or other test categories; review at package-generation expansion |
| HITL, SHOWCASE | Existing console retained; representative review UX/accessibility and public showcase remain due at existing release/publication gates; no redesign authorized |
| PORT, LAB | Offline application diversity is not deployment portability or a lab; review at isolated target/two-deployment-profile qualification |

Agent harness/tool orchestration, retrieval/RAG, memory, task-aware provider routing,
specialized reasoning, evaluation, observability/drift and safe iterative improvement
are reviewed at the next context/evaluation slice. Knowledge graphs/GraphRAG remain
optional techniques with a measured retrieval-need trigger, not erased requirements.
Framework/category expansion and change-impact/assertion evolution retain their
FRAMEWORK/WORKFLOW/COVERAGE review gates; changed oracles require a new reviewed M0
revision, never substitution of observed values.
