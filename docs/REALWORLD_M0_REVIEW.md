# RealWorld M0: exact human review packet

Baseline `sha256:ad98870b238cdd2975550e66ca5c28803ca3112245a0ce327f6b4ed6543ad2c6`,
project `d9991deb-b1c3-5713-8cce-6aa1a78bdc4b`, was presented pending at sequence 0.
The user subsequently explicitly approved this exact baseline, including both inferred
safety checks. [Existing M0 decision evidence](realworld/20261109/m0-approval.json)
records approval at sequence 1. Setup and execution remain unauthorized.

All nine stored criteria have `origin=inferred`: they are assistant-authored
**paraphrases** of pinned official sources, not verbatim official requirements.
Seven are selected through sign-in/create/ownership/cleanup predecessor closure.
Guest creation and empty-title validation remain visibly unselected. Approval of
this baseline alone does not authorize setup, network access or execution.

The retained-body and article-survival additions below are explicitly **ATS-inferred
safety expectations**. They need human acceptance alongside the source-backed
403 behavior. Returning a slug without guessing its format is an ATS handling
constraint. None of these assertions has been tested against the proposed build.
The pinned Hurl creation test directly asserts a string slug; requiring it to be
nonempty and safe for an exact path is an additional ATS handling guard. This
annotation does not change the already approved expected outcome.

## 1. Create an article as its author — SELECTED

Criterion: `03f871eb-a016-5ccd-981f-5d89d1fbdd1d`; requirement: `726e14fb-80ea-5a3e-a29f-c3f75ba11cd6`.

Preconditions: Identity A is authenticated; title, description and body are nonempty synthetic values.

Action: Create an article using the declared synthetic article data.

Exact expected outcome: HTTP 201; returned title, description and body equal submitted values, author is A, and slug is a nonempty string used as returned, without guessing its format.

Official behavior source (paraphrased): [specs/api/hurl/articles.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/articles.hurl).

## 2. Show the created article content — SELECTED

Criterion: `260d2679-6b64-5fef-8a8f-bc14a5c6e9b2`; requirement: `3a375446-a05e-500c-90ac-fa8c4ba59dce`.

Preconditions: A created the synthetic article and received its article URL.

Action: Visit the created article detail page.

Exact expected outcome: The article page displays the submitted title and body; the URL identifies the returned article.

Official behavior source (paraphrased): [specs/e2e/articles.spec.ts](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/e2e/articles.spec.ts).

## 3. Allow the author to delete the article — SELECTED

Criterion: `382a758e-2699-58db-a63b-20bd85495a81`; requirement: `aefc0b8c-3fa8-55ca-a674-5fd4a87f19f8`.

Preconditions: A is authenticated and owns the created article.

Action: A deletes its own article and then requests the same returned slug.

Exact expected outcome: Deletion returns HTTP 204; subsequent retrieval returns HTTP 404 with errors.article[0] reporting not found.

Official behavior source (paraphrased): [specs/api/hurl/articles.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/articles.hurl).

## 4. Reject an empty article title — UNSELECTED

Criterion: `6196f4eb-8afe-5a22-8f79-239ea10f9db3`; requirement: `ca23bee6-cb7e-59e5-bdb5-bffda90b2cc1`.

Preconditions: Identity A is authenticated; description and body are nonempty.

Action: Attempt creation with an empty title.

Exact expected outcome: HTTP 422; errors.title[0] reports a blank title.

Official behavior source (paraphrased): [specs/api/hurl/errors_articles.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/errors_articles.hurl).

## 5. Reject unauthenticated creation — UNSELECTED

Criterion: `63d1e9ec-009b-592e-91e5-066db6e452cb`; requirement: `58171490-c726-5ac0-b092-91fb551080b8`.

Preconditions: A guest session has no authentication.

Action: Attempt creation with otherwise valid synthetic article fields.

Exact expected outcome: HTTP 401; errors.token[0] reports missing authentication.

Official behavior source (paraphrased): [specs/api/hurl/errors_articles.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/errors_articles.hurl).

## 6. Prevent another member from deleting an article — SELECTED

Criterion: `b4baa717-bcd2-5eb9-9682-1065dc14125e`; requirement: `445cf8ac-3668-5702-aeba-e4ddb5620e5a`.

Preconditions: Article belongs to A; distinct member B is authenticated.

Action: B attempts to delete the article.

Exact expected outcome: HTTP 403; errors.article[0] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test.

Official behavior source (paraphrased): [specs/api/hurl/errors_authorization.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/errors_authorization.hurl).

## 7. Hide article editing and deletion from other members — SELECTED

Criterion: `d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2`; requirement: `569f81c1-f236-520f-8d8b-3084741896a6`.

Preconditions: Article belongs to A; a separate browser context is authenticated as B.

Action: B visits the article detail page.

Exact expected outcome: Edit Article and Delete Article controls are not visible in B context.

Official behavior source (paraphrased): [specs/e2e/articles.spec.ts](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/e2e/articles.spec.ts).

## 8. Sign in and identify the current user — SELECTED

Criterion: `e1fbfac3-4d23-5b35-950a-f12cd36501e0`; requirement: `864ed1f3-a17d-5bd7-813f-ebc99ec3551b`.

Preconditions: Valid dedicated synthetic credentials; identities A and B exist.

Action: Authenticate each identity and request its current-user resource.

Exact expected outcome: Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username.

Official behavior source (paraphrased): [specs/api/hurl/auth.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/auth.hurl).

## 9. Prevent another member from updating an article — SELECTED

Criterion: `e69a906f-9f8e-59d6-a0ac-da7e34d39bac`; requirement: `04d0c911-e941-51ed-ae64-4cf0c15ac427`.

Preconditions: Article belongs to A; distinct member B is authenticated.

Action: B attempts to update the article body.

Exact expected outcome: HTTP 403; errors.article[0] reports forbidden. The article must retain its original body; this retained-state check is an ATS safety invariant to review, not an explicit assertion in the upstream update-denial test.

Official behavior source (paraphrased): [specs/api/hurl/errors_authorization.hurl](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl/errors_authorization.hurl).

Review decisions must bind the exact baseline and expected sequence 0.
Requested changes require an explicit new revision; do not edit this original
[draft](../examples/realworld/article-ownership/baseline.draft.json) or silently
weaken its expected outcomes. No M0 approval is inferred from this packet.
