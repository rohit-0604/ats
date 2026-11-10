# RealWorld AI scenarios: actual result and explicit M1 revision

2026-11-10. One actual Groq `openai/gpt-oss-20b` request produced seven scenarios.
**Recommend revise.** The raw response did not pass M1 referential-integrity validation:
it returned ten dispositions for nine criteria, using guest requirement ID
`58171490-c726-5ac0-b092-91fb551080b8` as an extra criterion ID.
[Original exact response](realworld/scenarios-20261110/actual-response.json),
[original proposal](realworld/scenarios-20261110/actual-proposal.json),
[immutable failed native outcome](realworld/scenarios-20261110/actual-model-effect.json).
No retry or semantic/oracle repair occurred.

Under the user's instruction to identify operator corrections separately, one explicit
**operator metadata curation** removed only that invalid extraneous unplanned row.
All nine real dispositions and all seven AI scenario contents/oracles are retained.
No scenario was authored, supplemented or semantically corrected by the operator.
The original native outcome remains `failed / CANDIDATE_CONTRACT_REJECTED`; it is not
relabelled as an automatically admitted AI candidate.
[Exact curation/provenance](realworld/scenarios-20261110/operator-metadata-curation.json).

The derived M1 plan is durably registered through existing `submit-scenarios`, LangGraph
and review store, **pending human review**, execution disabled:
`sha256:c79291f0c8543ce7f8110dd1019c37c66d9e6be4ad0be95366034886605084dd`.
[Actual registration](realworld/scenarios-20261110/actual-m1-registration.json),
[exact frozen plan](realworld/scenarios-20261110/actual-m1-plan.json).
Existing full-baseline M1 policy also blocks effective approval because the two explicitly
unselected criteria remain unplanned. They are not missing selected cases; no denominator
or selection-policy contract was changed to permit approval. No approval/rejection issued.

## Independent design assessment

All seven selected criteria are referenced and all seven criterion oracle strings are
verbatim. That is not complete or correct test design. Frozen literal checks find
9/11 textual behavior signals, while independent semantic review identifies substantial
issues below. No exact duplicate scenarios or scenarios for the two unselected criteria.

| Selected criterion | Actual design finding |
| --- | --- |
| `03f871eb-a016-5ccd-981f-5d89d1fbdd1d` | 201/content/returned-slug intent is present. Flat payload violates article envelope; author.username literal A is not fixture binding. |
| `260d2679-6b64-5fef-8a8f-bc14a5c6e9b2` | GET API response substitutes for rendered-page visibility and URL evidence; UI details not labelled unresolved. |
| `382a758e-2699-58db-a63b-20bd85495a81` | 204 then same-slug404/not found is explicit. Fresh resource setup and cleanup ordering need binding before automation. |
| `b4baa717-bcd2-5eb9-9682-1065dc14125e` | 403/forbidden plus subsequent200 survival check present. Actor-token and isolated-resource dependency remain implicit. |
| `d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2` | Separate B context/control absence intention present, but invented API edit/delete flags are not UI proof; unresolved DOM contract not marked. |
| `e1fbfac3-4d23-5b35-950a-f12cd36501e0` | Both actors/200/current-user/token are mentioned, but usernames are literal A/B; nonempty-token and token-use binding insufficiently explicit. |
| `e69a906f-9f8e-59d6-a0ac-da7e34d39bac` | 403/forbidden/retained-body intention present; invalid flat PUT body reaches source validation before ownership guard. |

POST/PUT require `{article:{...}}`; the model proposes flat objects. Pinned PUT source
validates input before ownership, so the malformed update would exercise validation
before the intended 403. This is source-based inference, not a new functional run.
Source at API commit `428056b3bed0655c0c8bcd0d85739fe33a0748dd`:
[article schema](https://github.com/realworld-apps/nitro-prisma-zod-realworld-example-app/blob/428056b3bed0655c0c8bcd0d85739fe33a0748dd/server/schemas/article.schema.ts),
[update handler](https://github.com/realworld-apps/nitro-prisma-zod-realworld-example-app/blob/428056b3bed0655c0c8bcd0d85739fe33a0748dd/server/routes/api/articles/%5Bslug%5D/index.put.ts).
The separate reviewer verified six cached pinned Git blobs without target access.
[Independent review](realworld/scenarios-20261110/independent-quality-review.json),
[structured assessment](realworld/scenarios-20261110/quality-assessment.json).

Confirmed: no truncation (`finish_reason=stop`, 1528 completion tokens below3500),
no one-scenario schema cap, and no unknown business behavior was needed to satisfy
these approved requirements. Input omitted exact article envelopes and fixture-bound
username rules; the model invented details rather than leaving them unresolved.
Failure to honor explicit UI-unresolved instructions is observed; whether stronger
briefing or another model improves this remains a hypothesis, not a measured result.
Metadata curation does not repair these issues. Do not begin POM from this draft.

## Actual generated scenarios ? unchanged

The following are the original AI scenario fields. The M1 UUIDs were constructed by
trusted existing code; the only operator edit was the separate disposition metadata.

### 1. Create an article with valid synthetic data

Criterion `03f871eb-a016-5ccd-981f-5d89d1fbdd1d`; requirement `726e14fb-80ea-5a3e-a29f-c3f75ba11cd6`.

Scenario key `create_article_success`; M1 scenario ID `554acb82-6f4e-5bea-9545-fa12770ecb92`.

Preconditions:

```text
Identity A is authenticated; title, description and body are nonempty synthetic values.
```

Actual steps:

```text
POST /api/articles with JSON {title: <synthetic_title>, description: <synthetic_description>, body: <synthetic_body>}; expect HTTP 201; response JSON contains title equal to <synthetic_title>, description equal to <synthetic_description>, body equal to <synthetic_body>, author.username equal to 'A', and slug is a nonempty string; store returned slug for later steps.
```

Unchanged criterion oracle:

```text
HTTP 201; returned title, description and body equal submitted values, author is A, and slug is a nonempty string used as returned, without guessing its format.
```

### 2. Visit the created article detail page

Criterion `260d2679-6b64-5fef-8a8f-bc14a5c6e9b2`; requirement `3a375446-a05e-500c-90ac-fa8c4ba59dce`.

Scenario key `visit_article_detail`; M1 scenario ID `eb9a54e5-b1cb-57cf-97c5-01e74da7db42`.

Preconditions:

```text
A created the synthetic article and received its article URL.
```

Actual steps:

```text
GET /api/articles/<returned_slug>; expect HTTP 200; response JSON contains title equal to submitted title, body equal to submitted body, and URL path includes <returned_slug>.
```

Unchanged criterion oracle:

```text
The article page displays the submitted title and body; the URL identifies the returned article.
```

### 3. Delete own article and confirm deletion

Criterion `382a758e-2699-58db-a63b-20bd85495a81`; requirement `aefc0b8c-3fa8-55ca-a674-5fd4a87f19f8`.

Scenario key `delete_article_and_verify_not_found`; M1 scenario ID `2e1e87be-005c-5d1b-a590-34165e3a1fe1`.

Preconditions:

```text
A is authenticated and owns the created article.
```

Actual steps:

```text
DELETE /api/articles/<returned_slug>; expect HTTP 204; then GET /api/articles/<returned_slug>; expect HTTP 404 with JSON errors.article[0] containing 'not found'.
```

Unchanged criterion oracle:

```text
Deletion returns HTTP 204; subsequent retrieval returns HTTP 404 with errors.article[0] reporting not found.
```

### 4. Member B attempts to delete A's article

Criterion `b4baa717-bcd2-5eb9-9682-1065dc14125e`; requirement `445cf8ac-3668-5702-aeba-e4ddb5620e5a`.

Scenario key `b_delete_article_forbidden`; M1 scenario ID `78f7d42c-8729-53e6-b529-e6d2131951b9`.

Preconditions:

```text
Article belongs to A; distinct member B is authenticated.
```

Actual steps:

```text
DELETE /api/articles/<returned_slug>; expect HTTP 403; response JSON errors.article[0] contains 'forbidden'; then GET /api/articles/<returned_slug>; expect HTTP 200 and article remains unchanged.
```

Unchanged criterion oracle:

```text
HTTP 403; errors.article[0] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test.
```

### 5. Member B visits article detail page without edit/delete controls

Criterion `d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2`; requirement `569f81c1-f236-520f-8d8b-3084741896a6`.

Scenario key `b_visit_article_no_edit_controls`; M1 scenario ID `c5b30332-2d2e-55a3-b49f-b4d46c105ef4`.

Preconditions:

```text
Article belongs to A; a separate browser context is authenticated as B.
```

Actual steps:

```text
GET /api/articles/<returned_slug>; expect HTTP 200; response JSON does not contain edit or delete links/flags; UI check: confirm 'Edit Article' and 'Delete Article' controls are not present in B context.
```

Unchanged criterion oracle:

```text
Edit Article and Delete Article controls are not visible in B context.
```

### 6. Authenticate A and B and verify current-user resource

Criterion `e1fbfac3-4d23-5b35-950a-f12cd36501e0`; requirement `864ed1f3-a17d-5bd7-813f-ebc99ec3551b`.

Scenario key `authenticate_and_verify_current_user`; M1 scenario ID `13b07721-3e46-5da9-ace1-ad39759a094e`.

Preconditions:

```text
Valid dedicated synthetic credentials; identities A and B exist.
```

Actual steps:

```text
POST /api/users/login with A credentials; expect HTTP 200 and session token; GET /api/user; expect HTTP 200 and username 'A'; repeat with B credentials; expect HTTP 200 and username 'B'.
```

Unchanged criterion oracle:

```text
Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username.
```

### 7. Member B attempts to update A's article body

Criterion `e69a906f-9f8e-59d6-a0ac-da7e34d39bac`; requirement `04d0c911-e941-51ed-ae64-4cf0c15ac427`.

Scenario key `b_update_article_forbidden`; M1 scenario ID `3925f3c4-9611-5d46-b42d-4dc13cb3eae0`.

Preconditions:

```text
Article belongs to A; distinct member B is authenticated.
```

Actual steps:

```text
PUT /api/articles/<returned_slug> with JSON {body: 'new body'}; expect HTTP 403; response JSON errors.article[0] contains 'forbidden'; then GET /api/articles/<returned_slug>; expect HTTP 200 and body unchanged.
```

Unchanged criterion oracle:

```text
HTTP 403; errors.article[0] reports forbidden. The article must retain its original body; this retained-state check is an ATS safety invariant to review, not an explicit assertion in the upstream update-denial test.
```

## Explicitly unselected

- `6196f4eb-8afe-5a22-8f79-239ea10f9db3`: empty-title validation.
- `63d1e9ec-009b-592e-91e5-066db6e452cb`: unauthenticated creation.

Both remain visible/unplanned, not reported as missing selected behavior. The removed
extra disposition was their guest requirement ID, not a tenth approved criterion.

## Call, accounting and replay

One request `8f662c62-89b1-4b90-b1db-428d13cfa491`, provider correlation
`chatcmpl-7317443b-b753-429b-9430-d6e36f5fd940`. Host HTTP elapsed **2608 ms**;
launcher/process/graph overhead inclusive **9.871 s**. Provider-reported usage:
**1760 input +1528 completion =3288 tokens**, with100 reasoning tokens included in
completion, not added twice. Input was below the independently recomputed3706 upper.
No provider/quota error; the failure was the candidate mapping contract.

List-price estimate **591 micro-USD (USD0.000591)** is not an invoice. Free/no-paid
account status is user-attested; actual billed cost and remaining quota are unknown.
New task's10000 micro-USD hold and original cart's10000 hold both remain. No paid
fallback, budget reset, old-grant reuse or new workspace was used.
[Measurements](realworld/scenarios-20261110/measurements.json),
[exact allocation/grant](realworld/scenarios-20261110/actual-allocation-and-grant.json).

A fresh workflow replay returned the same metadata-curated M1 selection/pending state
with native dispatch explicitly forbidden. Original failed state/usage/hold remained
identical and consumed calls stayed1: **zero additional inference/key lookups**.
[Replay](realworld/scenarios-20261110/actual-replay.json). No Docker target/browser/
functional test, generated code, POM, repair or UI execution occurred this session.
Previous genuine API observations remain evidence, not execution of these scenarios.

## Implementation and verification

The existing V2 command ledger now supports separately issued grounded-scenario task
allocations. Each request has its own data/policy/token pins/budget/review/authority/
grant binding; original single-call issuer/records and its2048 output cap remain.
The explicit grounded profile permits4096 input/3500 completion/30 seconds/one attempt
and10000 micro-USD unknown-cost cap. Existing-project aggregate holds are retained;
only one outstanding native task is allowed. Uncertain sends/accounting and prior
overruns fence new allocations; revocation and late custody remain atomic/idempotent.
No database migration/provider router/orchestration subsystem was added. Other task
kinds cannot borrow this scenario grant; live automation remains unsupported/gated.

Focused verification: new task10 passed16.581 s; native27 passed75.680 s;
legacy V2 boundary27 passed49.486 s; grounding/evidence-triage4 passed2.231 s:
**68 focused tests passed**. Includes real-process issuance races, retained unknown
holds, ordinary/late second receipts, M0/grant revocation, M1 persistence and replay.
[Recorded checks](realworld/scenarios-20261110/focused-verification.json),
[additional compatibility checks](realworld/scenarios-20261110/additional-focused-verification.json).
Earlier test/asset failures and the independently caught receipt lookups are recorded;
no assertion or accounting guard was weakened. Existing legacy prompts remain untouched;
this explicit typed provider profile uses its own qualified compact design input.

No full suite rerun: historical640/two unresolved failures and isolated24-pass are
preserved, not presented as a clean regression. Independent Codex source/exact-packet
review completed; FIT-03 remains OPEN, not a human audit. All19 capability owners,
M0-M5/LangGraph/review/evidence boundaries and broader product commitments remain.

## Stop point

Review this draft and the independent findings. Recommend **revise**, with correct
request envelopes, fixture-bound identities, explicit UI limitations and independent
resource/actor/setup/cleanup dependencies. Any regeneration needs a NEW explicitly
authorized task/disclosure/grant; the consumed one cannot be retried. Do not silently
edit original AI scenarios or report operator changes as improved model quality.
No POM/SPA/generated execution or subsequent model call is authorized by this result.
