# Scoped authenticated discovery: static loopback qualification

## URL discovery and state-bound locators

2026-11-16 implementation: `owned-loopback-browser-v1` is a separate anonymous,
public/synthetic observation profile, not a migration of the static V1 profile.
`app/browser_discovery_contracts.py` defines exact origin/read/navigation/action
permissions and route/state/interaction/request/time budgets. `app/core/url_discovery.py`
uses existing immutable file publication, canonical digests, exclusive claims and
`discovery_child.NumericConnection`; `browser_evidence.py` records page-state,
accessibility, DOM and locator witnesses. Legacy crawler imports model/config/memory
and its selectors were unverified; it is neither imported nor reactivated.

A static-only DOM scan was the simpler alternative but cannot observe SPA route
transitions or toggled states. The scoped entry therefore permits reviewed local JS
in sandboxed Chromium with a fresh anonymous offline context; only its numeric
GET broker reaches exact reviewed paths. Redirects, cookies, downloads, forms,
workers, frames, popup destinations, WebSockets and ambient DNS/proxy egress are
not enabled. A Windows kill-on-close job contains the trusted child/browser tree.
The applied CSP and offline behavior are disclosed observation perturbations.
This is not an OS-isolated worker for generated code or arbitrary hostile targets.

Role/name, label and test-ID candidates are executed through actual Playwright
locators: uniqueness alone is insufficient; two counts and element-object identity
must agree with the observed node. A semantic ancestor test-ID may resolve a
same-name ambiguity. No nth/first candidate tie breaker is published. Proof applies
to that state only; unstable/detached, missing and ambiguous candidates stay unresolved.
Unknown controls/links are evidence, never permission. Values, bodies, headers,
cookies and storage are not exported; query values and credential-shaped text are
redacted. No completeness, accessibility conformance or business-oracle claim follows.

The compact inspectable output is immutable `result.json` plus escaped, script-free
`report.html` in a fresh `artifacts/url-discovery/<date>/<journey>/` directory.
Packet/source/runtime hashes and claim/launch/result references preserve lineage.
No M0 baseline is fabricated to observe a URL. Future context/graph/domain consumers
may use these typed observations, but requirements, AI intent, reviewed business
expectations and test execution authority remain separate.

Actual acceptance after operator decision `call_f06cfb945b57498badc6b03057aebd12`:
run `937c1be8-45c2-428a-a864-8a02f0576559` completed once through the exact approved
packet `1e2d2a0e6094cb8258976e3d56ec75b222df6921a16804182a0b5f6785ddeec9`.

| Actual evidence | Result |
| --- | --- |
| Routes / states | Four / five: home, library collapsed/expanded, help, item |
| Browser interactions | Three client-side link transitions and one approved filter toggle |
| Graph | 29edges:4followed,12visible-only,13scope-blocked observations |
| Locator checks | 52verified candidates across46element/state observations;6ambiguous candidates |
| Unresolved elements | Six observations: duplicate Save and unnamed controls in two states |
| Semantic scoping | Two same-name Preview buttons bind uniquely within distinct ancestor test-IDs |
| Actual network | Nine approved GETs;4unreviewed GETs+4POSTs blocked before send;no target writes |
| Unknowns | Private shelf/logout/external/unreviewed links unvisited;auth/protection not inferred;other controls unexercised |
| Shutdown | Server receipt stopped;no TCP listener;browser operation exited under Windows descendant job |
| Replay / preservation | Zero child/target calls;12run files unchanged;6,344historical files,68prior API run files,four DBs/raw output/unrelated edit unchanged |

[Actual inspectable HTML report](../artifacts/url-discovery/20261116/journey-2/report.html)
and [typed original observations](../artifacts/url-discovery/20261116/journey-2/result.json)
are local retained artifacts, not committed evidence. Packet/result digests, actual
human approval, claim/launch, target receipt and `acceptance-checks.json` are beside
them. The report displays the actual accessibility evidence and count/identity proof;
it is not a unit-test mock. An individual verified locator may refer to an unapproved
control: binding evidence never authorizes clicking or invents an expected outcome.
Eight focused offline tests/0.391s, JS syntax and Windows job preflight passed before
launch. Actual acceptance/replay/preservation checks passed/9.885s. No extra browser
or target run followed. OS WMI process enumeration returned access denied; process
shutdown relies on the verified job lifecycle/child exit rather than independent WMI
attestation. No full OS/process/network isolation or broad browser-compatibility claim.
The first unapproved preparation remains superseded with a zero-effect closure after
an integer-timer correction; no authorized run failed or was retried. Original actual
output/reviews remain immutable. No API target or model/accounting store changed.

CAP/FIT: completed scoped WORKFLOW/AUTHENV anonymous state observation, POM locator
evidence, OBS/DATA lineage, RECOVERY single-use/replay and EXT reuse. Blocked for a
complete AI UI test: reviewed UI requirements/oracles, genuine AI/M1, browser package/
POM and qualified generated-code worker/authority; observations alone cannot fill them.
Deferred with triggers: protected sessions/auth and external/HTTPS/asset profiles at
a separately approved target increment; AI UI planning/M1/package/oracles and generated
browser execution at their existing product/worker gates. MODEL, RAG/context, KG,
specialized agents, memory/learning, diagnosis/repair and framework expansion retain
all permanent requirements and owners; none is implemented or removed here.
FIT-01/02/06/07/08/11/13 have scoped contract/actual-journey/replay evidence. FIT-03,
clean install/CI/portability, model/defect quality and production worker trust stay open.
Official references: [Playwright locators](https://playwright.dev/python/docs/locators),
[network interception](https://playwright.dev/python/docs/network); installed Python
Playwright1.58.0 signatures and Chromium metadata were checked, with no installation.


2026-11-09. Implemented and demonstrated a **fixture-only static observation profile**
in the existing product/crawler path. HEAD remains
`6a12a3e3ca559fe51b61d27be4636b917b1aa1f1`. Prior working edits/data are preserved.
No RealWorld setup/contact, public demo, external inference, generated test, live
discovery grant, staging, commit or push occurred. The actual RealWorld M0 remains
pending; cart proposals and the consumed model call/unknown hold remain untouched.

## Delivered path and authority

[Discovery contracts](../app/discovery_contracts.py),
[product admission/custody](../app/core/scoped_discovery.py),
[fixed child](../app/discovery_child.py), and
[existing product workflow entry point](../app/core/product_workflow.py) implement:
exact fixture scope review → bound synthetic identities → ordered permitted reads →
static DOM/API projections → immutable export → safe stop/replay.

`ProductWorkflow.review_fixture_discovery` and CLI `review-fixture-discovery` consume
the exact expected canonical packet digest. Existing M0 must be active; the review
binds workspace/project/baseline, M0 sequence, onboarding/scope content references and
explicit `local_fixture_operator_review` provenance. A proposed onboarding label,
supplied digest or JSON packet alone is not execution admission. These records are
qualification-only, never live grants or independent human-review attestations.

The callable discovery entry requires that stored review, exact content-addressed
inputs and current original M0 approval sequence. The existing operator lock handles
selection/concurrent invocations. An exclusive durable claim is written before
session resolution or launch; it seals an integer `perf_counter_ns` deadline beginning
in the parent. The fixed child independently checks M0/review/input/claim identity and
the identical IPC deadline, then exclusively writes its launch marker before sockets.
Public JSON cannot mint the original reviewed launch. Existing M0/M2-R rollback read
guards recheck approval sequence, session expiry and deadline at each actual HTTP
transmission point. Revocation after a dispatched read cannot undo that read; it
blocks subsequent sends. No new SQLite ledger, budget service, provider route, graph
node/edge or M0-M5/cursor schema is introduced.

Result bytes use existing workspace content-addressed custody. The exclusive outcome
reference binds review/packet/result digests; replay verifies all three. Completed
replay returns the original result without session lookup, browser or HTTP. A claim
without a final outcome is unknown and cannot resume/retry. Crash before launch or
after HTTP preserves that stop. Child failure/timeout measurements are **null**, not
invented zero usage. No uncertain attempt is reset or automatically repeated.

## Enforced profile and trust limits

| Surface | Enforced behavior / actual qualification limit |
| --- | --- |
| Scope | Exact onboarding/baseline/actor/target/step IDs; all selected predecessor steps retained in order. Functional predecessors, unresolved templates or missing source dependencies reject preparation; no silent filtering |
| Read authority | Only explicitly reviewed `nonmutating_read`, GET, exploration rules. Identity, active document and active API classes are distinct. Method alone never grants permission; a known mutating GET absent from reviewed scope is denied |
| Destinations | Exact declared HTTP origins with explicit port; only typed pin `127.0.0.1`. Trusted client connects a numeric AF_INET socket, verifies peer and supplies exact Host. No DNS, resolver cache, ambient proxy, redirect follow or address-family fallback. Other IPs/HTTPS/live transports are not implemented |
| Identity | Private UUID session/identity handles must match actor. Exact subject and role are verified through the reviewed identity JSON endpoint before protected reads, then reverified for each planned observation. Expired/invalid/wrong-subject/wrong-role/401/403/redirect/login-HTML failures stop; no guest fallback, login guessing or refresh |
| Private values | One opaque Cookie or one Bearer/Token value only. Every actor read must share the exact target of its identity endpoint; origin allowlisting never widens credential audience. No shared actor value or cookie jar. Values travel solely in memory/anonymous stdin to a fixed child; no arguments, environment, session-state file, prompt or exported values. Resolver exceptions are sanitized |
| Browser | Installed Chromium bundle revision 1208 (metadata 145.0.7632.6), Python Playwright 1.58.0; separate nonpersistent contexts. Offline emulation, page JS disabled, service workers blocked, downloads disabled, no permissions; blackhole proxy with implicit loopback bypass removed, host resolution disabled and QUIC/background networking disabled |
| Browser requests | Context-wide handler is bound to the exact actor and owning Page. Only that planned top-frame document GET can be fulfilled through the same pinned client, once. No `route.continue`, `route.fetch`, browser API request context, direct target connection, popup or frame navigation |
| Incidental resources | All subresources are unsupported: frames, images, links/resource hints, external scripts, media, objects and base tags deny before fulfillment. Meta refresh and ambiguous duplicate HTML attributes deny. Discovered anchors remain observations, never new seeds/permissions |
| JS transports | Application scripts do not execute, so fetch/XHR, WebSocket, WebRTC, worker and service-worker code in pages is disabled. WebSocket interception also closes without connecting upstream. This is not qualification for enabled application JS or WebRTC containment |
| Actions | No clicking, typing, submitting, auth, account registration, mutation or generated code. Forms are inert under disabled page JS and enforced CSP `form-action 'none'`. Fixed trusted Playwright extraction does use evaluate; do not claim that no JavaScript executes anywhere |
| Responses | No redirect follow; 200 login/password challenges, attachments/encodings, wrong content types and private echoes deny. Only approved JSON scalar projections and bounded selector structure are exported; no raw HTML/API body, screenshots, cookies, headers or token-returning debug interface |
| Budgets | Finite reviewed ordered visits, pages, zero exploratory interactions/link expansion, total HTTP attempts including identity probes, response-body/aggregate-body bytes, and one original dispatch deadline. No retries. Each read can exceed a body-byte ceiling by at most one detection byte; HTTP headers have the standard parser's separate limits and the operation deadline |
| Time | No new send after the shared deadline. Parent termination is bounded by that deadline plus five seconds of cleanup. A slow/trickling HTTP header can outlast the dispatch deadline until parent termination; such outcomes have unknown/null measurements. This is not a hard whole-HTTP completion deadline |

Application GET semantics are still an owner-reviewed fact. A wrongly classified
server endpoint may mutate on GET; network filtering cannot prove its business
semantics. The controlled application's data remained unchanged in the demonstrated
scope. Do not generalize that to arbitrary servers. Role claims are checked against
the exact fixture identity service; general SSO/MFA/CAPTCHA/refresh/adaptive discovery
and arbitrary tenant/session semantics remain unsupported, never bypassed.

Browser offline/interception is not an OS network sandbox. Actual fixture HTTP and
browser denials below are demonstrated; arbitrary binary/browser compromise, host
filesystem/process isolation, all-system packet capture and unrestricted live-network
containment are not qualified. The only enabled TCP destination in the trusted client
is loopback. No untrusted application JS, generated code or live target is admitted.
Official [Playwright routing guidance](https://playwright.dev/python/docs/network)
and [service-worker limitations](https://playwright.dev/python/docs/service-workers)
informed the disabled transports; installed-version behavior was tested directly.

## Reuse and simpler alternative

The old crawler supplies the selector schema/precedence, but its source bytes are
protected by M2/M2-R and its imports initialize config/memory/model routing. The
adjacent scoped adapter therefore reuses `SelectorEntry`, the same locator precedence
and fixed trusted bounded attribute extraction without importing that module. It is
an exact-visit observer, not another unrestricted crawler. Legacy source is restored
byte-for-byte to the verified starting/HEAD bytes; no golden check was changed.
Scoped import/extraction initializes none of the legacy crawler/auth/config/memory/
router paths. It never guesses routes, reads sitemap/robots or invokes broad crawling.

Using ordinary online Chromium plus a URL predicate would be smaller but would not
justify claims about service workers, DNS, WebRTC or direct API requests. The qualified
first slice instead disables those paths and mediates finite reads. A general browser
proxy/network sandbox would add much more complexity before a real authorized target
exists. It remains a future bounded qualification need, not an invented infrastructure
milestone or a reason to weaken current boundaries.

## Actual operator result

[Exact qualified fixture onboarding](discovery/20261109/qualified/fixture-onboarding.json),
[scope](discovery/20261109/qualified/fixture-scope.json),
[review record](discovery/20261109/qualified/fixture-review.json),
[result](discovery/20261109/qualified/fixture-result.json),
[operator/replay observation](discovery/20261109/qualified/operator-demo.json).

User-authorized controlled fixture project `798f39ac-02a9-4fb5-8ab0-387ed4317899`,
fixture M0 sequence 1; exact packet
`a3f339a3aa4980588628b3b3187365c89f4323820c62be707a2bd655a21cb006`.
The fixture M0 decision is test-control setup, not approval of RealWorld/cart or a
human audit. Stored exact scope review preceded private identity verification.

Observed: **two verified members, two browser contexts, two protected document visits,
two API projections, ten GETs, zero application mutations, zero forbidden-sentinel
requests**. API observations retain the correct A/B principal association; selectors
come from the actual Chromium DOM. No raw session value appears in exports or custody.
A fresh workflow instance returned identical saved evidence with zero resolver/browser/
HTTP activity. **89 prior cart/RealWorld runtime/evidence files** remain byte-identical.
One old model call and its 10000 micro-USD unknown hold remain; new model calls zero.

## Independent findings and permanent regressions

Separate read-only Codex reviewer `first_call_security_review` reproduced these initial
defects before qualification and gave final **scoped GO** after corrections:

| Reproduced defect | Correction / permanent proof |
| --- | --- |
| Multi-cookie component echo missed by whole-header filtering | Support exactly one opaque cookie/token; shared/multi-value sessions reject before network |
| Actor-A page could use current actor-B rule | Bind actual Page and actor in context handler; counterexample now aborts with zero GETs |
| Approval sequence/late revocation not rechecked | Seal exact M0 sequence; reuse existing authority guards at each send; unrelated review-sequence change and midrun revoke fence later reads |
| Unknown visit ID filtered until after effects | Validate complete visit ID subset/order before review/claim/resolution |
| Foreign cached result accepted structurally | Typed exact review/packet/outcome reference plus content hash verification |
| Aggregate-byte cap read a larger chunk before denial | Bound every read by both remaining caps plus one detection byte |
| Duplicate HTML attributes interpreted differently by parser/browser | Reject duplicates before rendering; refresh/password challenge regressions |
| Session could expire while acquiring authority guard | Recheck private expiry inside the guard immediately before transmission; guard-delay probe sends nothing |
| Caller could stretch a reset child deadline | Parent-started integer nanosecond deadline sealed in claim, checked before child launch; modified IPC sends nothing |
| An actor's private header followed it to another allowlisted origin | Independently reproduced accepted two-origin scope; exact identity-target audience is now enforced before review/resolution/effects. Cross-origin authenticated reads remain unsupported |

The reviewer independently rechecked the final expiry/deadline deltas with two pure
probes in 0.806 s and zero network calls. This is a Codex security review, not an
independent human audit; FIT-03 remains OPEN. No review-attestation fabrication.
The audience counterexample was independently reproduced in 0.703 s and independently
denied after correction in 0.654 s, with no network/session reads/review records.
Final verdict is scoped GO with no remaining identified blocker in this profile.
The final import/extraction compatibility delta was independently rechecked in
0.624 s, including exact legacy bytes and no legacy imports, with no network calls.

Development verification also caught denial status incorrectly reported as generic
failure, invalid fixture-side prevalidation and an attempted test transition that M0
correctly forbids (reapproving a terminal revoked baseline). Those were corrected;
M0 transitions were preserved. A later focused run caught floating-point timestamps
being rejected by existing canonical M0 JSON; integer `perf_counter_ns` corrected the
wire without relaxing canonical validation. No existing assertion was weakened.

## Verification and continuation

Focused command: `.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_scoped_discovery.py -v`.
Final core suite **22 passed in 98.332 s**; added deadline-tampering regression
**1 passed in 2.053 s**; final audience denial plus same-origin actual-browser success
**2 passed in 4.577 s**, all zero failures/errors/skips. The final file has 24 distinct
methods. [Permanent tests](../tests/test_scoped_discovery.py)
use actual loopback HTTP servers and actual installed Chromium, not mocked HTTP replies.
The adverse-navigation harness redirects real `Page.goto` to an unauthorized URL or
removes routing; actual sentinel counters remain zero. Pure guard-delay/page-binding
counterexamples supplement those integration runs.

Covered: valid/failed/expired/wrong identities; A/B separation; redirects, frames,
resource hints, downloads, ambiguous HTML, private echoes, inactive/changed reviews,
unknown routes/methods/pins, byte/request caps, trickling bodies/headers, actual browser
out-of-scope and missing-router failure, direct-child admission/replay, two-process race,
crashes before launch and after HTTP, immutable replay, no DNS in the pinned client,
and no legacy config/memory/router import. API/DOM projections are observations, not
new business requirements, oracle changes, plan approvals or functional-test results.

Final frozen integration regression: **604 tests passed**, zero failures/errors/skips,
in **572.917 s wall time**. The exact ordinary unittest discovery inventory ran once,
split by module into two disjoint isolated groups of 302 (571.106 s and 397.152 s).
All **158 source/test/example hashes** remain unchanged. Command:

```powershell
.venv/Scripts/python.exe -B tmp/discovery-20261109/run_qualification_regression.py
```

[Final verification record](discovery/20261109/qualified/verification-final.json)
binds both full logs, the exact 604-ID inventory and frozen source manifest by SHA-256.
Local Markdown links/anchors and JSON records validate. `pip check` reports no broken
requirements; bounded changed/new-file provider-key scanning has no matches. Git HEAD
is unchanged, index empty, tracked `.gitignore` and legacy crawler bytes match HEAD;
the credential source remains ignored/untracked and was not read. All other starting
files outside the twelve intentional source/status updates, all 19 owner rows and
89 prior cart/RealWorld runtime/evidence files are unchanged. Actual RealWorld review
remains pending/sequence zero and both cart plans pending; consumed native call 1 and
unknown-cost hold 10000 micro-USD remain intact.

Earlier runs remain explicit: the first frozen run was deliberately interrupted at
916.381 s for the confirmed session-audience gap; it is **not counted as passed**.
The first two-group run completed all 604 tests with two protected-source failures
(M2 AC-26 and M2-R AC-28). Both correctly detected the changed legacy crawler. Exact
legacy restoration plus the adjacent adapter fixed them without changing golden
assertions: discovery/import **2 passed in 5.105 s**, unchanged M2 guard **1 passed
in 2.059 s**, unchanged M2-R guard **1 passed in 2.471 s**. A temporary summary-driver
variable shadowing bug was also corrected; original per-group logs/results are
retained, and no failed/interrupted run is claimed as passing. The final full run
uses distinct immutable source/test inventories in `qualification-regression`.
[First RealWorld operation packet](REALWORLD_DISCOVERY_OPERATION.md) is prepared and
blocked, not executed. All nine original criteria and the two unselected criteria
remain intact and pending human M0 review. Auth/create/ownership-negative/cleanup
functional steps remain in the original journey and never execute during discovery.

Scoped CAP/FIT reconciliation: WORKFLOW/AUTHENV gain qualified fixture identity/scope
observation; DATA/OBS gain private IPC, projections and immutable denial/export evidence;
RECOVERY gains original-claim/replay/crash proof; EXT reuses the crawler/M0/custody.
Due: human RealWorld M0/scope decision, separate cart M1 decision. Blocked: live
admission/owned target setup, SPA/HTTPS/asset qualification, generated execution/M5,
and additional inference allocations. Deferred: other transports/auth profiles at
the next specifically approved discovery increment; actual model/POM/results/diagnosis/
UI at their existing vertical gates. All [19 owners](ROADMAP.md#persistent-capability-delivery-tracker)
and M0-M5 remain; no full CAP or working-product/release acceptance closes.
FIT-01/02/07/08/11 have scoped source/adversarial/actual-fixture/replay evidence;
FIT-06 is qualified only on the stated fixture boundary; FIT-13 owns final evidence
accuracy. FIT-03/04/05/09/10/12/14 retain their broader missing proof.
