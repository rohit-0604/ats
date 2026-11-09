# Scenario coverage planning and M1 revision

2026-11-09. HEAD remains `6a12a3e3ca559fe51b61d27be4636b917b1aa1f1`; existing working
edits/data were preserved. The current project now has a **five-case operator-authored
revision pending M1 human review**, with explicit unit-price invariance and unresolved
UI details. The original real Groq response and immutable two-case proposal are unchanged.
**No additional model call occurred. New model quality is unmeasured.**

## Diagnosis: evidence versus hypotheses

| Question | Finding |
| --- | --- |
| Schema/count restriction? | Ruled out as the immediate limit: `ScenarioProposalV1` permits 500 scenarios and M1 permits multiple scenarios per criterion. The original response finished normally at 393/2048 completion tokens |
| Missing approved facts? | The approved baseline already contains 1..5, example 2/3998, invalid 0/6, 1999 unit price and the unchanged-unit-price requirement. No baseline/oracle correction was needed |
| Prompt coverage instructions? | Confirmed absence of an explicit boundary/decision inventory. The used `GroqProposalAdapter.prepare('scenarios')` system text also contains POM/codegen directions, without a specific prohibition on invented UI/navigation. That may have encouraged UI assumptions, but causality is unproven from one response |
| Decomposition/boundary analysis? | No deterministic case inventory was supplied on the original path. One valid and one invalid representative satisfied its structural checks. This is a confirmed product gap, not proof of model inability |
| Post-generation validation? | Adapter/M1 validation checks schemas, IDs, dispositions and exact criterion oracle text; the structural M1 rule needs only at least one scenario per planned criterion. It does not establish all boundary behaviors or invariance in steps |
| Model reasoning limitation? | Hypothesis only. One low-effort sample cannot isolate model capability from prompt/decomposition. No second live sample or comparative model evaluation was authorized by a usable allocation |

The used scenario path is the embedded Groq adapter, not the separate legacy
`prompts/agent_b_codegen_v1.txt` override/inline fallback in `codegen_agent.py`.
Both were inspected for routing; neither legacy prompt nor its behavior was changed.

## Delivered behavior and simpler alternative

Prompt-only advice would be smaller but still permit silent omissions. This increment
adds one pure, bounded case-planning/checking module and reuses existing workspace
JSON custody, product commands, M1/M2-R stores and graph. It introduces no provider,
budget, database, orchestration or general-purpose rule subsystem.

The supported profile is intentionally narrow: an **operator-declared bounded integer
range with a constant linear total, invalid-state retention and an invariant**.
Values and field names come from [explicit source-linked facts](../tests/fixtures/product/cart_design_facts.json),
not cart literals in generator code. A second-domain test uses units 3..9, rate 7,
example 6/42 and invalid 2/10. Source/numeric ambiguity or unsupported forms fail
closed; this is not automatic natural-language interpretation. Declaring a rule is
not human plan approval and does not change the approved requirement/oracle.

The planner enumerates lower/upper boundaries, explicit representative values and
both immediately outside cases. It preserves original criterion IDs/oracles and
creates explicit case IDs with concrete action, retained-state and invariant checks.
UI/DOM status stays unresolved. It supplies no controls, navigation, selectors or code.

New explicit preview/validation methods in the existing Groq adapter supply every case
and require corresponding IDs/preconditions/checks, without changing old frozen wire
preparation. The fresh synthetic preview is **6931 bytes**, digest
`2189ce361288c74823476d9072416d40fb29fab585fe60511a86f4f1804b069e`;
the local tokenizer calculation gives proposed input upper **3774/4096**. It was
**not admitted or sent**, and that calculation is no operational qualification.

An immutable, baseline-bound inventory reference uses the existing content-addressed
workspace. Explicit legacy case/scenario-ID mappings are separate from model output;
no title matching is used. Product status shows case/branch/boundary completeness and
issues. Product plan approval, resumed pending approval and package preparation refuse
an incomplete registered profile with `SCENARIO_COVERAGE_INCOMPLETE`. Old projects
without an inventory retain their prior contracts. All M0-M5/store/cursor schemas and
graph nodes/edges remain unchanged; this is an additive product prerequisite, not a
replacement review authority. Trusted low-level M1/M2-R contracts remain structural.

Checks deliberately require exact inventoried actions/assertions/preconditions.
Paraphrases are marked unreviewed, not silently interpreted or corrected. Complete
literal checks alone cannot prove arbitrary title/prose semantics or runtime behavior;
explicit M1 human review remains mandatory.

## Original and improved candidates

| Case | Approved expected behavior | Original real model | Operator-authored revision |
| --- | --- | --- | --- |
| quantity-1 | Quantity 1; subtotal 1999; unit price stays 1999 | Missing | Explicit |
| quantity-2 | Quantity 2; subtotal 3998; unit price stays 1999 | Sampled subtotal, no explicit invariance | Explicit |
| quantity-5 | Quantity 5; subtotal 9995; unit price stays 1999 | Missing | Explicit |
| quantity-0 | Validation; retain quantity 2/subtotal 3998; unit price stays 1999 | Validation/retention, no explicit invariance | Explicit |
| quantity-6 | Validation; retain quantity 2/subtotal 3998; unit price stays 1999 | Missing | Explicit |

| Measure | Original | Revision |
| --- | --- | --- |
| Provenance | Actual Groq `openai/gpt-oss-20b` response | **Operator-authored, deterministically expanded from approved facts** |
| Criterion IDs represented | 2/2, representative cases only | 2/2, all five inventoried cases |
| Independent behavior coverage | 2/5 (40%) | 5/5 explicit obligations; not a new model score |
| Decision branches represented | 2/2 valid/invalid | 2/2 |
| Boundary cases represented | 1/4 (invalid 0) | 4/4 (1,5,0,6) |
| Explicit unit-price checks | 0/2 scenarios | 5/5 scenarios |
| Criterion oracle fidelity | 2 original strings match baseline | All five preserve the same criterion oracles and concrete expectations |
| Duplicates/overlap | 0 observed | 0; distinct explicit inputs |
| Unsupported UI assumptions | Both assume an Update button/input/navigation | None; UI/DOM explicitly unresolved |
| Actual review decision | Pending | Pending; no approval or rejection issued |

The newly registered strict profile reports original **2/5 case presence but 0/5 fully
specified profile cases**, because its original wording lacks invariance and differs
from the explicit case checks. That is not a revision of the independent original
2/5 behavior finding. Do not confuse strict-profile conformance with semantic or
runtime coverage. No target, browser or generated test was executed.

Original plan: `e5eb42f545a44cc49b3e7ae33cc3e09bc847f54ef5b116e23583ffb008ef9844`.
Selected revision: `31d9db02300767a29440956e9b62371a7eb8dc488a34fb1c2c3b5ecc1a976e8d`.

[Original exact plan](first-call/actual-plan-20261108.json),
[complete revised plan](scenario-quality/operator-revision-20261109.json),
[case inventory with exact criterion oracles](scenario-quality/coverage-inventory-20261109.json),
[original explicit case mapping](scenario-quality/original-case-mapping-20261109.json),
[independent review](scenario-quality/INDEPENDENT_REVIEW.md).

## Why no additional real inference

The existing V2 `_native_authority` is a singleton and `_authorize_native` rejects
another with `NATIVE_AUTHORITY_EXISTS`. The actual request has consumed one call and
retains its **10000 micro-USD unknown-cost hold**. There is no legitimate subsequent
allocation operation for this workspace. No synthetic grant, reset, fresh workspace,
budget replenishment, cost release or authority bypass was attempted.

The user's explicit fallback was used: author and submit a distinctly labelled M1
revision with existing `submit-scenarios`. The narrow missing live capability is
**additional independently authorized, finite task allocations in the existing V2
service that preserve the consumed allocation and aggregate unknown holds**. It was
identified, not implemented here. The changed prompt therefore has no new live quality,
latency/token/billing result. The original one-response measurements remain historical.

## Actual operator workflow and preservation

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --workspace tmp/first-call-20261108/operator-project design-scenario-coverage --facts tests/fixtures/product/cart_design_facts.json --inventory-out docs/scenario-quality/coverage-inventory-20261109.json --operator-candidate-out docs/scenario-quality/operator-revision-20261109.json
.venv/Scripts/python.exe -B -m app.product_cli --workspace tmp/first-call-20261108/operator-project register-scenario-coverage --inventory docs/scenario-quality/coverage-inventory-20261109.json --mapping docs/scenario-quality/original-case-mapping-20261109.json
.venv/Scripts/python.exe -B -m app.product_cli --workspace tmp/first-call-20261108/operator-project submit-scenarios --file docs/scenario-quality/operator-revision-20261109.json
.venv/Scripts/python.exe -B -m app.product_cli --workspace tmp/first-call-20261108/operator-project resume
```

The actual demonstration ran these through `tests/native_cli_process.py`, denying
socket connections and the fixed real-key lookup in every child. Files are exclusive
outputs; rerunning the authoring command cannot overwrite its existing evidence.
[Actual workflow/replay record](scenario-quality/operator-workflow-20261109.json):
same project/thread/baseline, original and revised pending, same revision after restart
and repeat submission, all **26 prior checkpoints preserved**, no review decisions.
Native ledger and M0 baseline store remain byte-for-byte identical; **35 prior evidence/
binding files** are unchanged. One old call and its unknown hold remain; new calls: **0**.
Only new inventory/mapping/proposal metadata and normal M1 registration/checkpoints
were added. No credential file/value was read or used in this increment.

## Verification and limits

Focused command:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_scenario_coverage.py -v
```

Final **13 tests passed in 8.158 s**, zero failures/errors/skips. They cover unrelated
numeric data, source conflicts/tampering, initial missing boundaries, wrong/ambiguous
unit witnesses, missing invariants, wrong oracles, invented UI steps, duplicate/unmapped
cases, no title matching, unchanged original wire, schema-valid but incomplete rejection,
review/replay gates, inventory conflicts and explicit-review-only approval in fixtures.
The initial discovery also included 31 existing workflow methods through an imported
fixture class: **42 passed in 43.879 s**. That discovery alias was corrected; the new
suite contains 13 distinct methods and no duplicated legacy methods.

Independent review initially reproduced two real correctness failures, described in
the linked review; both were corrected and permanently tested **before actual
registration**. A development probe also caught a numeric lexer excluding numbers
before sentence-final punctuation and a Pydantic field/method name collision; both
were corrected before the focused/operator runs. No existing assertion was weakened.

One complete integration regression passed **566 tests in 814.897 s**, zero failures,
errors or skips, against **143 frozen source/test/fixture files**, all unchanged
through the run (816.594 s including the driver). Command:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_*.py -v
```

[Final verification record](scenario-quality/verification-final-20261109.json) binds
the local full log and frozen manifest by SHA-256. `pip check` found no broken
requirements. Local Markdown links/anchors and JSON records pass validation; bounded
changed/new-file provider-key pattern scanning found no matches. HEAD is unchanged,
the index is empty, `.gitignore` matches HEAD and the credential source stays ignored
and untracked. The 19 capability-owner rows and 35 protected prior evidence/binding
files are unchanged. Final guarded status confirms both plans pending, the revised
5/5 profile, execution disabled, and one consumed native call with its unchanged hold.
No credential source/value was read. FIT-03 remains OPEN; no human audit, automatic
general semantic understanding or real execution qualification is claimed.

Scoped ATS-FIT: FIT-01 traces baseline/criterion/inventory/plan identities; FIT-02/07
cover compatibility, tampering, incomplete/incorrect expectations and review denial;
FIT-08/11 have actual existing-project operator/restart/replay and preservation evidence;
FIT-13 uses final data/link/inventory checks. FIT-03 stays OPEN despite the scoped
second-agent review; FIT-04/05 clean install/lint/CI, FIT-09 new live model quality,
FIT-10 defect detection and FIT-12/14 portability/professional UX gain no qualification.

## Capability and next review

Scoped completed: COVERAGE/WORKFLOW source-linked decision inventory and explicit
revision; MODEL/EXT covered-wire preparation/validation without changing old wire;
HITL/RECOVERY incomplete-profile approval/replay guards; OBS/EVAL truthful original vs
operator provenance and metrics. No full CAP acceptance is closed. All [19 owners](ROADMAP.md#persistent-capability-delivery-tracker)
and M0-M5 contracts remain required. Due: explicit human decision on the selected
revision. Blocked: another live call by the actual singleton-allocation limit; POM
by plan review and separately approved scope. Deferred: other design profiles until
their source domains are requested/qualified, live prompt evaluation until legitimate
additional allocation support, worker/results/diagnosis/UI to the existing vertical
sequence. Review at the next approved generation/domain increment and before release.
