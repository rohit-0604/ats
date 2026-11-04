# M3 implementation and verification

2026-11-04, Asia/Calcutta; C26. The user approved
[M3-SPEC-2026-11-04-v1](M3_RESULT_RECONCILIATION.md), all ten decisions and 36 acceptance
families, offline implementation and a reviewed local checkpoint after verification.
No live runner/provider/target permission follows from this approval.

## Preflight and actual tests

Preflight verified the exact revision and all decision/acceptance rows. Its original
specification SHA-256 was `4fc6ac33e946491ddd4ad8213e397c2652ff9b5e9ebfc058ab7d5b78b7766858`.
The independent frozen M0/M1/M2 golden chain validates through existing pure contracts.
M2-R review/custody tokens and race boundaries require no schema change. The working
tree initially contained the seven preceding M3 specification/handoff documentation
changes; they are preserved and included in the authorized milestone checkpoint.
Starting main/tracking ref was `8a6c5ab674223b6eec72b94512611a420218122b`.

Commands in the existing environment, no installs:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m3_*.py' -v
.venv/Scripts/python.exe -B -m unittest discover -s tests -p 'test_*.py' -v
```

**Final full-suite result: 204 tests passed in 110.565 seconds; zero failures, errors
or skips.** This includes all 157 unchanged M0/M1/M2/M2-R tests and 47 new M3 methods:
36 named acceptance families plus 11 additional boundary regressions. The final run
includes the output-disposition validation correction described below.
After the final source run, staged whitespace validation identified CRLF container
line endings in the new JSON fixture. Only those container newlines were normalized
to LF; parsed data and embedded golden vectors were asserted identical. The complete
focused M3 rerun then passed **47 tests in 4.542 seconds**, no failures/errors/skips.

Earlier evidence: the first test-first run failed import because M3 modules did not yet
exist. The first implemented 18-family run had one error: its new native fixture used a
hardcoded project name inconsistent with a legitimately changed config binding. The
42-method run had one failed assertion because the fixture helper had cleared its own
saved override observation. Both fixture-construction bugs were corrected with unchanged
assertions. Then 45 focused tests passed in 4.523 seconds. After an annotation-pointer
regression, the full **203-test suite passed in 102.560 seconds**, no failures/errors/skips.
Final output-contract review then added a failing disposition-relabel regression (29
boundary methods, one failure, 4.350 seconds); the correction and final rerun are above.
These are dated iterations, not cumulative distinct passing tests or hidden failures.

Environment checked: Python 3.11.9, SQLite 3.45.1, Pydantic 2.12.5, Windows. Tests never
invoke Playwright, browsers, generated scripts, targets, providers, collection/builds or
dependency installation. Existing M0-M2-R tests use their existing trusted local crash/
SQLite fixtures. New M3 tests operate only on synthetic inert bytes and in-memory models.
No verified clean-install, maintained lint/type/CI, independent review or production
effectiveness result is claimed.

## Implemented behavior and decisions

| New path | Responsibility |
| --- | --- |
| [result_contracts.py](../app/result_contracts.py) | Strict immutable V1 attempt/binding/evidence/observation/output records, canonical export, finite limits and safe errors; derived metric/disposition invariants checked on copies |
| [playwright_results.py](../app/core/playwright_results.py) | Pinned 1.58.2 JSON data reader: recursive suites, ATS annotations/config binding, retry/status semantics, top-level errors, duplicate/foreign/missing/conflicting evidence |
| [result_reconciliation.py](../app/core/result_reconciliation.py) | Pure exact frozen-subject chain and expected-pair reconciliation, finality/retry rules, explicit sets/gaps/criterion candidates and no authority/evidence-path access |
| [acceptance tests](../tests/test_m3_results.py) | Independent identity/metric expectations and M3-AC-01..18 |
| [boundary tests](../tests/test_m3_result_boundaries.py) | M3-AC-19..36 plus adversarial model, pointer, aggregate, retry and unsupported-phase regressions |
| [golden fixture](../tests/fixtures/results/golden.json) | Existing independently frozen subjects plus synthetic observations; context/input vectors computed with stdlib JSON/SHA-256 before M3 existed |

The public seam is `reconcile_results(baseline_bytes, plan_bytes, package_bytes,
batch_bytes, raw_report_bytes, auxiliary_documents) -> ReconciliationV1`; export with
`canonical_result_bytes`. No new CLI, database, plugin registry or legacy integration.
Raw source bytes remain caller-owned; output retains digest/JSON-pointer evidence,
not error/DOM/stdout/attachment contents. Exact replay produces identical output bytes.

M3-D01..10 were implemented within their approved bounds. Simpler bounded JSON and
explicit profile checks avoid a universal IR/adapter platform. The cost is a single
report, <=5,000 expected pairs, no shards/repeats/selection or native phase composition;
aggregate node/output bounds may reject otherwise individually valid inputs. Tests
separately exercise 5,000/5,001 pair derivation, exact/over raw-byte/depth/node/text/
pointer/native-text/auxiliary/issue limits, and output cap enforcement. Output-cap unit
fixtures temporarily lower the cap to the actual canonical size; production bounds
are never relaxed. No throughput or fixed peak-memory claim is made.

Loss-aware compatibility means preserving native status/phase/retry/expectation and raw
source references. It does not imply pytest/JUnit adapter support. Unsupported lifecycle
phases are explicit issues and keep the affected pair incomplete. A completed claim is
only a supplied claim; no authenticated worker proof or durable M4 attempt is fabricated.
Execution is literal false, closure unverified, verified criterion support always empty.

## Defects corrected without weakening acceptance

- Unsupported teardown evidence initially left a passing call as a resolved pair. The
  dedicated regression now requires an incomplete pair/null final and zero decisive
  numerator until phase composition is qualified; the original evidence remains visible.
- Mixed failed/timed-out retries were too broadly labeled consistent. They retain their
  final raw outcome but get unknown retry consistency; fail-then-pass remains flaky.
- Duplicate ATS annotation evidence initially used indices within the filtered ATS-only
  list. Original indices now survive unrelated annotations, with an exact-pointer test.
- Direct validated copies could relabel a nonempty result empty, or invalid evidence
  complete. The failing regression reproduced it; output validation now derives and
  checks the disposition against pair sets, discrepancies, issues and termination.
- Review tightened early size/pair checks before oversized hashing/inventory allocation
  and removed repeated rebuilding of diagnostic lookup dictionaries. Limits and assertions
  are unchanged; this is not measured performance qualification.

One preflight script used Windows' default text encoding and produced a plan-digest
mismatch from UTF-8 fixture text. Explicit UTF-8 validated the independent vector;
existing source was not defective. All new file reads in tests use explicit UTF-8.

## Acceptance and capability traceability

Every M3-AC-NN has a named `test_m3_ac_NN_*` method; each family includes the specified
boundary variants or the additional named regressions. The approved specification owns
obligations; this record reports executed fixtures, not arbitrary-program correctness.

| Families | Executed fixture evidence | Applicable CAP / fitness slice |
| --- | --- | --- |
| M3-AC-01..09 | Frozen golden subjects, independent context/input bytes, shared-byte revision, tampering, empty/gapped inventory, exact config subsets, attempt conflicts, history/no-store access and denied trust upgrade | CAP-COVERAGE.A1; CAP-EXEC.A1 accounting only; FIT-01/02/06/08 |
| M3-AC-10..18 | All common outcomes, expectations, phases/errors, nested/duplicate display titles, ATS annotations/spec paths, native project bindings/counters and foreign IDs | CAP-FRAMEWORK.A3 shared semantics; CAP-COVERAGE.A1; FIT-01/07 |
| M3-AC-19..28 | Foreign pairs/correlation, duplicates/contradictions, missing/empty/skip/truncated data, retry/finality/exit cases, 1/10 completeness versus 1/1 pass fraction and full-baseline gaps | CAP-COVERAGE.A1; CAP-OBS.A1/A2 correlation subset; FIT-02/07/08 |
| M3-AC-29..36 | Synthetic pytest/JUnit semantics/limitations, denied fallback, pinned-profile features, forged-origin demonstration, exact resource bounds, safe evidence references and unchanged baseline suite/false fields | CAP-FRAMEWORK.A3; CAP-OBS.A3 identity subset; CAP-RECOVERY.A1/A2 vocabulary only; FIT-06/07/11/13 |

At this completion review: **completed** M3's offline due obligations; **blocked** actual
execution/trusted provenance by M4/M5; **deferred** UI/generation/POM/Lab/OBS/EVAL and other
CAP implementations to separately scoped increments in the
[persistent tracker](ROADMAP.md#persistent-capability-delivery-tracker). Reasons and next
review triggers are recorded there. No CAP is declared wholly delivered by M3.

## Compatibility, safety and remaining risks

All 71 preexisting tracked non-documentation files, including legacy source, existing
tests/fixtures and dependencies, remain byte-identical to task start. Existing M0-M2-R
specifications/ADRs and all CAP acceptance text/IDs are retained. No requirement, assertion,
test skip or expected value was weakened. Only three new app modules, two new test
modules and one synthetic JSON fixture are added outside documentation.

Documentation validation checked 34 Markdown files, 770 local links and 342 anchors
with no errors or lost preexisting stable IDs. The tracker covers all 19 CAP owners;
the full original capability-register body and acceptance IDs remain unchanged. All five
new Python files parse with the existing interpreter. Final Git whitespace/inventory
and staged-content safety checks cover the 16 explicitly reviewed milestone paths;
no real input/database/session/generated-run artifact belongs to that inventory.

M3 self-review and offline regression evidence support scoped FIT-01/02/06/07/08/11/13,
not independent FIT-03 review. Actual profile/isolation/security, full operations,
clean installs/CI, portability, professional UI, model quality and defect sensitivity
remain under their owners. Legacy F01-F17 remain open. The host runner is unsafe;
no live product result is produced here and no passed test proves a correct business oracle.

The [first controlled working-product gate](ROADMAP.md#first-controlled-working-product-gate)
is explicit and not yet delivered. Next is a separately authorized **M4 specification**
for deterministic lifecycle, issued attempts/admission and durable effect reservations.
M5 worker qualification still precedes generated execution. Minimal UI, Lab/reference
fixtures, generation/POM, telemetry and evaluation may progress in parallel only under
their own scopes. Stop after the reviewed local M3 checkpoint; no push or M4/M5 work.
