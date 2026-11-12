# Proposed selected API package qualification

Current status: the new [completion directive and implemented API package connection](API_VERTICAL_SLICE.md)
supersede the proposal-only stop below. The exact M1 design is approved at sequence 1;
the selected API envelope/compiler and existing M2-R integration are implemented.
Whole-package approval is now recorded at sequence2; real worker/execution qualification remains separate.
The dated proposal below records the alternatives and acceptance basis, not current authority.

2026-11-10. **Proposal only.** No M2 implementation, test-file generation, worker
qualification or execution is authorized or performed by this document. The exact
operator-authored [M1 design](OPERATOR_M1_REVIEW.md) is pending human approval.

The immediate problem is concrete: its shared-resource cleanup depends on two
unresolved manual/UI consumers. The existing `DesignedScenarioV1.after` is a single
design-order relation; the compiler checks capture availability and cleanup after all
consumers. Neither [selected policy](../app/core/selected_plan_policy.py) nor
[product package intake](../app/core/product_workspace.py) implements an executable
projection. Package intake explicitly returns `SELECTED_DESIGN_M2_UNQUALIFIED`.

The original [M2 policy](../app/core/artifact_policy.py) accepts the frozen full-plan
type and requires a disposition for every scenario. Unbuilt scenarios block readiness.
The [M2-R services](../app/core/package_review_service.py) preserve that parent and
whole-package authority. Marking manual cases unbuilt and suppressing their blockers,
casting the plan to V1, or dropping their rows would bypass existing contracts.

The simplest safe alternative is to retain one physical article and wait for UI
qualification before any cleanup or whole-workflow execution. That is compatible
today, but unnecessarily couples a useful API slice to unknown browser contracts.
An API-only child plan is another option, but would need separate M1 selection/review
and would not by itself solve full-inventory accounting. A general workflow engine
adds unnecessary scope. Prefer one small, separately versioned selected API package
envelope and policy, reusing the existing stores and immutable artifact primitives.

The distinction must be explicit and reviewable:

| Design review | Proposed package/run projection |
| --- | --- |
| Exact parent plan retains eight scenarios, seven selected criteria and two unselected criteria | Six API scenarios implement five selected criteria; both manual scenarios stay selected/HOLD; both unselected criteria stay visible/deferred |
| `after` retains the original complete shared-fixture order | A separately reviewed API fixture instance has its own concrete session/article lifecycle |
| Cleanup waits for both manual consumers when sharing that fixture | API cleanup follows every consumer of the API instance; later manual/UI work must receive a separate fresh fixture instance |
| Symbolic `article_slug`, A/B and returned captures remain unchanged | Concrete bindings are scoped by run and fixture instance; the same alias cannot reuse the API article for later manual work |
| No execution results exist | Manual/not-run/unresolved cannot become pass, skip-as-success, executed coverage or automation evidence |

The [dependency analysis](realworld/operator-m1-20261110/dependency-analysis.json)
identifies exactly two cross-instance edges: `rendered_article_design` and
`nonowner_controls_design` before `owner_cleanup_and_absence`. They remain in M1.
A future projection may account for them only by explicitly assigning later manual
work to an independent fixture. Filtering every manual edge or sharing the deleted
API resource is forbidden. If isolation cannot be demonstrated, cleanup stays blocked.
The proposal does not permit deletion while any selected test still consumes that
same concrete resource. No resource has been provisioned or deleted in this task.

The proposed API instance order is A/B authentication and current-user verification,
A article creation, B update-denial/retained-body and delete-denial/survival checks,
then A deletion/404 verification. The two denial scenarios may have only their already
declared predecessor constraints; no new business ordering is invented. Owner deletion
remains an asserted criterion, not an unobserved teardown substitute. Failure, blocked
dependencies and uncertain writes must remain visible; cleanup cannot hide an earlier
failure or automatically retry an uncertain mutation.

## Smallest next implementation action after M1 approval

Qualify a tagged `selected_api_package_v1` envelope with explicit exact-parent
selection, scenario dispositions and fixture-instance dependency projection. The tag
is a proposed name, not an accepted current field. Bind parent plan/selection digests,
M0/M1 review sequences, all eight scenario IDs, all nine criterion identities, the
six API mappings and two manual HOLD reasons, environment/profile identity, fixture
policy and complete artifact-byte inventory into the new package subject digest.

Reuse existing logical paths, payload hashes, test IDs, configuration memberships,
criterion-bound assertion locations and whole-package reviews where compatible.
Add narrowly dispatched selected-package parsing/policy/subject validation in the
existing M2/M2-R services and SQLite subject store; retain direct V1 rejection and
golden compatibility. Do not add a database, mutate old reviews or launder a projected
V1 plan as the approved parent. Parent and package review remain separate; changed
selection, projection, fixture binding, file bytes or approval sequence invalidates
effective package eligibility. A projection creates no execution authority.

Required offline acceptance before claiming this profile qualified:

1. Preserve V1 M0-M5 bytes, full-plan M1/M2 policy and all old selected-M2 denials.
2. Reject absent/pending/stale/revoked/foreign parent reviews and changed selection.
3. Account for exactly eight scenarios/nine criteria, with six API mappings, two
   manual HOLD rows and the two unselected criteria retained through parent selection.
4. Reject manual-to-API substitution, hidden rows, fabricated passes and denominator
   changes. Artifact availability is distinct from executed or evidence-backed coverage.
5. Verify the full design DAG and explicit projection; reject cycles, missing producers,
   cross-instance shared resources, silent edge removal and premature cleanup.
6. Bind per-instance actors, returned sessions/slug and body-change fixtures to the
   approved operation contracts. Retain the exact 403, body/survival and 204/404 oracles.
7. Preserve exact file bytes, paths, imports, test/configuration/criterion IDs and
   visible business assertions; no helper may silently weaken the spec oracle.
8. Register and separately review the complete package in existing M2-R; changed
   parent/selection/files/projection revoke effective eligibility. Test replay/restart
   and failure recovery without inference, credential lookup or generated execution.
9. Keep execution denied until a separately qualified API worker/target profile and
   fresh execution authority exist. Static declarations and source compilation are
   insufficient worker, application or defect-detection evidence.

After that bounded compatibility work, the intended deliverable is an **inert,
genuine multi-file API test package**: criterion-visible specs, small typed API helpers,
isolated A/B/resource fixtures, API-only runner configuration, dependency lock/runtime
descriptor and exact ATS manifest/assertion mappings. Start from the existing pinned
TypeScript/Playwright Test family and qualify its API-only transport/collection profile;
do not launch a browser, install dependencies or claim the current M5 guest profile
already supports authenticated API mutations. Configuration loading and test discovery
can execute code and require the worker boundary too.

Package authorship must be recorded accurately: deterministic/operator code derived
from these contracts is not demonstrated external AI code generation. No new inference
is needed or authorized here. POM is not required for this API-only package. The old
application dataset and returned slug must never become a shortcut for its fresh
fixture lifecycle. Target credentials require separately scoped trusted resolution;
provider credentials and ambient host environment must never enter generated tests.

## Capability and assurance review

All [19 capability owners](ROADMAP.md#persistent-capability-delivery-tracker) remain
binding. WORKFLOW/HITL/MANUAL/COVERAGE/AUTHENV receive the current exact design and
explicit manual/scope accounting, not complete capability acceptance. OBS/DATA/RECOVERY
retain original provenance, custody, decisions and replay. FRAMEWORK/POM/EXT/EFFICIENCY
are due for the small compatible package/profile slice after approved M1 and a fresh
implementation scope. MODEL/EVAL receive no new AI-quality result; later quality work
needs separately scoped evidence. EXEC/LAB/DIAG remain blocked by worker/target and
real defect-evidence gates. Mature manual/UI/governance, adaptive routing and broader
workflows remain deferred to their documented next workstream/release triggers;
PORT/SHOWCASE retain deployment/publication triggers. No requirement is removed.

FIT-01/02/06/07/08/11 require the exact lineage, compatibility, adversarial fixture,
authority and replay tests above. FIT-13 requires accurate documentation. FIT-03 remains
OPEN; no new independent or human audit is claimed. FIT-04/05/09/10/12/14 remain
unqualified by this proposal. Historical 640-test/two-failure evidence is unchanged.
