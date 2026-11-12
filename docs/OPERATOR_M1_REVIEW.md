# Exact operator-authored M1 review

Current status: the operator delegated the exact approval decision under the completion
directive; M1 approval was recorded at review sequence 1. The [active API completion
map](API_VERTICAL_SLICE.md) owns current state and actual package approval at sequence2.
The original pending-review record below remains historical and unchanged.

2026-11-10. **One complete selected-design proposal is registered and PENDING human
review through the actual product CLI/LangGraph workflow. No approval was issued.**

Plan: **`sha256:292fb3b3b41383dcaa806c3a4bbf66ca679f079ea023b0e48de8df06a4b6ee2a`**

Selection: **`sha256:11e379426ae85f21547bf3255bccdfe4dc17754e8d68f1a7de87946a871f7649`**

M0: `sha256:ad98870b238cdd2975550e66ca5c28803ca3112245a0ce327f6b4ed6543ad2c6`,
approved sequence 1. M1 review sequence **0**, expected M0 project sequence **1**.
Structural result: `ready_for_selected_review`; raw review `pending`, effective false;
blocker `PLAN_NOT_APPROVED`; execution disabled. This is design readiness only.

## What is being reviewed

The [complete readable scenarios](realworld/operator-m1-20261110/SCENARIOS.md) contain
eight scenarios for seven selected criteria: six API scenarios implement five API
criteria (authentication has separate A/B scenarios), plus two selected manual/UI
designs. Both other baseline criteria remain explicitly unselected/deferred.

| Design obligation | Actual reviewed content |
| --- | --- |
| Authenticate A | Nested login credentials via aliases; 200/nonempty token captured; current-user200 uses A session and expected fixture username |
| Authenticate B | Independent B login/capture/current-user200 with B session/username; no A-session substitution |
| Create as A | Nested article title/description/body; 201, exact submitted values/author, nonempty returned slug capture |
| Deny B update | Valid nested body-change payload; 403/forbidden; same returned article remains200 with original body |
| Deny B delete | B session, A-owned returned slug; 403/forbidden; same article remains200 with same slug |
| Owner deletion | A session and captured slug; after all consumers; 204 then404/not-found assertion |
| Rendered article | Explicit conceptual manual procedure; title/body/returned-URL expectation; browser session/navigation/DOM unobserved/HOLD |
| Nonowner controls | Separate B-context conceptual procedure; approved controls-not-visible expectation; session/navigation/locators unobserved/HOLD |

Every criterion oracle is unchanged from approved M0. The retained-body and survival
checks remain explicitly labelled ATS safety invariants, rather than being falsely
attributed to upstream denial tests. No boundary case for the two unselected criteria
was added or counted. The [scope inventory](realworld/operator-m1-20261110/coverage.json)
records exact requirement/criterion/scenario sets: design obligations **8/8**, selected
design criteria **7/7**, full-baseline design inventory **7/9**, executed/passed criteria
**zero**. These are distinct measures; no functional or UI coverage is claimed.

## Provenance and exact bytes

The original [operator example](realworld/scenario-intent-20261110/operator-example.json)
was authored with **Codex assistance**. Personal human authorship has not been attested.
It is not a successful Groq proposal, a new model-quality result or human approval.
Historical AI responses and all failed native outcomes remain unchanged.

The [intent bytes](realworld/operator-m1-20261110/intent.json), selection, stable scenario
IDs and [compiled business steps](realworld/operator-m1-20261110/compiled-proposal.json)
are unchanged from that example. Existing source-reference fields now embed the
explicit [operator provenance](realworld/operator-m1-20261110/provenance.json) and the
proposed fixture-lifecycle qualification boundary. Those additions change the exact
plan subject while preserving all business expectations and IDs. They are inert review
content, not new executable policy or an authorship-attestation subsystem. Binding
provenance only to a detached sidecar would not include it in the reviewed subject;
adding a new persistence schema is unnecessary for this bounded operator proposal.

Reviewable immutable artifacts:

- [Frozen registered plan](realworld/operator-m1-20261110/plan.json),
  [input draft](realworld/operator-m1-20261110/plan.draft.json),
  [exact identity and trace digests](realworld/operator-m1-20261110/review-identity.json).
- [Grounding](realworld/operator-m1-20261110/grounding.json),
  [per-action/manual binding trace](realworld/operator-m1-20261110/binding-trace.json),
  [selected design assessment](realworld/operator-m1-20261110/design-assessment.json).
- [Actual CLI registration](realworld/operator-m1-20261110/actual-registration.json),
  [current product status](realworld/operator-m1-20261110/actual-review-status.json),
  [fresh-process replay](realworld/operator-m1-20261110/actual-replay.json).

## Shared resource and manual/API order

The [dependency analysis](realworld/operator-m1-20261110/dependency-analysis.json)
finds no duplicate keys, circular or missing predecessors. A/B sessions and the
created slug precede consumers; A cleanup follows both denial observations and both
manual consumers. In the current shared-fixture design, unresolved manual work means
cleanup cannot safely be treated as runnable now. No design edge has been removed.

Existing contracts do **not** distinguish design ordering from a separately provisioned
API execution order. The [smallest proposed M2 distinction](SELECTED_API_M2_PROPOSAL.md)
retains this full design and uses a separately reviewed API fixture instance. Later
manual/UI work receives an independent fresh fixture. API cleanup can never delete a
resource still consumed by selected manual/UI work. The projection and its two
cross-instance edges need explicit qualification/package review; they are not currently
implemented or approved. Selected M2 remains unqualified and denied.

## Verification and checkpoint

Starting HEAD `3878cac5f0630ab94570b46051fe626a25391491`, empty index, 16 modified
and 36 untracked files. All 52 prior public files were individually inventoried,
fingerprint-verified and secret-scanned; staged paths and bytes matched exactly.
The one authorized local checkpoint is **`9cc814ac9d5c57def0a106934c0de924e47c3ece`**,
52 files/1,082 insertions/7 deletions. No push; its local commit permission is consumed.
New review documents/evidence remain an unstaged working diff; no application code
or persisted contract implementation changed in this task.

The initial staged whitespace check flagged existing CRLF evidence as trailing
whitespace. The CRLF-aware check passed without altering historical evidence bytes.
The first static-check helper used Windows default text decoding on the UTF-8 roadmap
and failed; explicit UTF-8 decoding corrected the helper without changing assertions.
Focused verification ran **70 tests in 56.118 s**, zero failures/errors/skips:
21 compiler, 19 selected-design and 30 legacy M1 checks, including dependency failures,
revocation, native rejection/accounting and replay. All frozen source fingerprints
remained unchanged. [Exact command/results and source hashes](realworld/operator-m1-20261110/focused-verification.json).
Historical full regression stays **640 tests with two unresolved failures**; no rerun.

Registration used `app.product_cli.main ... submit-scenarios`, which invoked existing
workspace, review store and LangGraph. Native send/credential seams were set to fail;
zero sends/lookups occurred. Fresh-process resume retained the same pending subject,
subject count and review sequence, with no decision or execution. M0/model ledgers,
old M1 exports/subjects/decisions and prior evidence remain preserved; the only review
store addition is this pending subject. [Final preservation/static checks](realworld/operator-m1-20261110/final-verification.json).
The three RealWorld unknown-cost holds remain30,000micro-USD total; cart10,000 unchanged.
No credentials, sessions, model call, Docker/target, SPA/UI, POM, generated code, resource
mutation, deployment or publication was accessed or performed for this task.

All 19 owners remain binding. Scoped due M1 review/custody work is complete; human
approval is pending. Selected API M2/FRAMEWORK/POM compatibility is due next only after
approved design and explicit implementation scope. EXEC/AUTHENV runtime/LAB/DIAG remain
blocked on worker/target/defect evidence. Mature manual/UI/governance, adaptive MODEL,
other frameworks, PORT/SHOWCASE retain documented deferral reasons and next workstream/
release/deployment triggers. [M2 proposal reconciliation](SELECTED_API_M2_PROPOSAL.md)
maps remaining obligations. FIT-03 stays OPEN; no new human/independent audit or AI
quality, executable-package, safe-worker or defect-detection claim is made.

## Exact human decision and stop

**Approve, reject or request revision of the exact M1 plan digest above.** Approval
would review the operator-authored selected **design only**, including two unresolved
manual cases and two unselected deferrals. It would not approve the proposed API
fixture projection, M2 package, worker or any execution. Human revision/approval is
not inferred from this request to register the proposal.

The [prepared review command](realworld/operator-m1-20261110/human-review-command.NOT_EXECUTED.json)
and [decision identity/sequences](realworld/operator-m1-20261110/human-review-decision.json)
are **NOT EXECUTED**. See [the review commands](realworld/operator-m1-20261110/HUMAN_DECISION.md)
for an operator action after making the decision. Fresh sequences must be checked if
state changes; no stale action should be forced through.

The smallest next implementation action after approved M1 is to qualify the versioned
selected API package/fixture projection, preserving full scope and exact parent review.
That is followed by an accurately authored multi-file API package, with worker/target
qualification before generated execution. Stop here at the human M1 decision.
