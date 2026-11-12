# Operator-authored selected M1 proposal

Authored as a source-backed operator example with Codex assistance; human review pending.
No new provider call, AI-quality claim, code generation or execution.

Plan: `sha256:292fb3b3b41383dcaa806c3a4bbf66ca679f079ea023b0e48de8df06a4b6ee2a`
Selection: `sha256:11e379426ae85f21547bf3255bccdfe4dc17754e8d68f1a7de87946a871f7649`
M0 approval sequence: 1. Eight scenarios / seven selected criteria / two visible unselected criteria.
Complete design order includes unresolved manual consumers before shared-resource cleanup.
A future API-only lifecycle requires separate M2 qualification and a separate fixture from later manual/UI work.

## Authenticate A and verify current-user identity

Scenario ID: `8bed4454-1130-5f16-9fed-eb3dd2638731`
Criterion: `e1fbfac3-4d23-5b35-950a-f12cd36501e0`; requirement: `864ed1f3-a17d-5bd7-813f-ebc99ec3551b`.
Evidence design: api; predecessors: none.

Approved criterion oracle:

> Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username.

1. `POST /api/users/login`; actor `a`; session `None`; resource `None`.
   Payload: `{"user":{"email":"$a_email","password":"$a_password"}}`; expect HTTP 200.
   Checks: `[{"operator":"nonempty","path":"user.token","value":null}]`.
   Captures: `{"a_session":"user.token"}`.
2. `GET /api/user`; actor `a`; session `a_session`; resource `None`.
   Payload: `{}`; expect HTTP 200.
   Checks: `[{"operator":"eq","path":"user.username","value":"$a_username"}]`.
   Captures: `{}`.

## Authenticate B and verify current-user identity

Scenario ID: `5b960f91-792a-58ac-9150-13135f5d4f55`
Criterion: `e1fbfac3-4d23-5b35-950a-f12cd36501e0`; requirement: `864ed1f3-a17d-5bd7-813f-ebc99ec3551b`.
Evidence design: api; predecessors: none.

Approved criterion oracle:

> Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username.

1. `POST /api/users/login`; actor `b`; session `None`; resource `None`.
   Payload: `{"user":{"email":"$b_email","password":"$b_password"}}`; expect HTTP 200.
   Checks: `[{"operator":"nonempty","path":"user.token","value":null}]`.
   Captures: `{"b_session":"user.token"}`.
2. `GET /api/user`; actor `b`; session `b_session`; resource `None`.
   Payload: `{}`; expect HTTP 200.
   Checks: `[{"operator":"eq","path":"user.username","value":"$b_username"}]`.
   Captures: `{}`.

## Create fresh article owned by A

Scenario ID: `83a327b1-1144-50fd-b653-9a93cf1f2c32`
Criterion: `03f871eb-a016-5ccd-981f-5d89d1fbdd1d`; requirement: `726e14fb-80ea-5a3e-a29f-c3f75ba11cd6`.
Evidence design: api; predecessors: authenticate_a.

Approved criterion oracle:

> HTTP 201; returned title, description and body equal submitted values, author is A, and slug is a nonempty string used as returned, without guessing its format.

1. `POST /api/articles`; actor `a`; session `a_session`; resource `None`.
   Payload: `{"article":{"body":"$body","description":"$description","title":"$title"}}`; expect HTTP 201.
   Checks: `[{"operator":"eq","path":"article.title","value":"$title"},{"operator":"eq","path":"article.description","value":"$description"},{"operator":"eq","path":"article.body","value":"$body"},{"operator":"eq","path":"article.author.username","value":"$a_username"},{"operator":"nonempty","path":"article.slug","value":null}]`.
   Captures: `{"article_slug":"article.slug"}`.

## B cannot update A article and original body survives

Scenario ID: `b9c0cd4f-c323-57bc-837d-d0c2e67bcfac`
Criterion: `e69a906f-9f8e-59d6-a0ac-da7e34d39bac`; requirement: `04d0c911-e941-51ed-ae64-4cf0c15ac427`.
Evidence design: api; predecessors: authenticate_b, create_bound_article.

Approved criterion oracle:

> HTTP 403; errors.article[0] reports forbidden. The article must retain its original body; this retained-state check is an ATS safety invariant to review, not an explicit assertion in the upstream update-denial test.

1. `PUT /api/articles/{resource}`; actor `b`; session `b_session`; resource `article_slug`.
   Payload: `{"article":{"body":"$changed_body"}}`; expect HTTP 403.
   Checks: `[{"operator":"contains","path":"errors.article[0]","value":"forbidden"}]`.
   Captures: `{}`.
2. `GET /api/articles/{resource}`; actor `b`; session `b_session`; resource `article_slug`.
   Payload: `{}`; expect HTTP 200.
   Checks: `[{"operator":"eq","path":"article.body","value":"$body"}]`.
   Captures: `{}`.

## B cannot delete A article and article survives

Scenario ID: `f8c905f5-e598-5693-9766-cc25ef043b14`
Criterion: `b4baa717-bcd2-5eb9-9682-1065dc14125e`; requirement: `445cf8ac-3668-5702-aeba-e4ddb5620e5a`.
Evidence design: api; predecessors: authenticate_b, create_bound_article.

Approved criterion oracle:

> HTTP 403; errors.article[0] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test.

1. `DELETE /api/articles/{resource}`; actor `b`; session `b_session`; resource `article_slug`.
   Payload: `{}`; expect HTTP 403.
   Checks: `[{"operator":"contains","path":"errors.article[0]","value":"forbidden"}]`.
   Captures: `{}`.
2. `GET /api/articles/{resource}`; actor `b`; session `b_session`; resource `article_slug`.
   Payload: `{}`; expect HTTP 200.
   Checks: `[{"operator":"eq","path":"article.slug","value":"$article_slug"}]`.
   Captures: `{}`.

## Manual design for rendered article and returned URL

Scenario ID: `19f52d87-979d-5550-ad28-fb9cce94da0d`
Criterion: `260d2679-6b64-5fef-8a8f-bc14a5c6e9b2`; requirement: `3a375446-a05e-500c-90ac-fa8c4ba59dce`.
Evidence design: manual; predecessors: create_bound_article.

Approved criterion oracle:

> The article page displays the submitted title and body; the URL identifies the returned article.

- Manual procedure: After A creates the article, use a separately qualified A browser session to open its returned article identity.
- Manual procedure: Observe rendered title and body equal the submitted fixtures and confirm the URL identifies the returned article.
- Unresolved / HOLD: Browser session provisioning, article navigation/URL mapping and DOM locators are unobserved. Hold this manual check until qualified; API JSON is insufficient.

## Manual design for absent nonowner controls

Scenario ID: `f984c433-accb-50e3-a46f-e77202f66b63`
Criterion: `d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2`; requirement: `569f81c1-f236-520f-8d8b-3084741896a6`.
Evidence design: manual; predecessors: authenticate_b, create_bound_article.

Approved criterion oracle:

> Edit Article and Delete Article controls are not visible in B context.

- Manual procedure: After A creates the article and B identity is verified, open that returned article in a separate B browser context.
- Manual procedure: Observe that Edit Article and Delete Article controls are not visible in the B context.
- Unresolved / HOLD: B browser-session binding, navigation and control locators are unobserved. Hold this manual check until qualified; no API flags prove control visibility.

## A deletes article after consumers, then retrieval is absent

Scenario ID: `13443859-4c91-504f-bfc9-3bcd83309c7a`
Criterion: `382a758e-2699-58db-a63b-20bd85495a81`; requirement: `aefc0b8c-3fa8-55ca-a674-5fd4a87f19f8`.
Evidence design: api; predecessors: deny_update_retain_body, deny_delete_article_survives, rendered_article_design, nonowner_controls_design.

Approved criterion oracle:

> Deletion returns HTTP 204; subsequent retrieval returns HTTP 404 with errors.article[0] reporting not found.

1. `DELETE /api/articles/{resource}`; actor `a`; session `a_session`; resource `article_slug`.
   Payload: `{}`; expect HTTP 204.
   Checks: `[]`.
   Captures: `{}`.
2. `GET /api/articles/{resource}`; actor `a`; session `a_session`; resource `article_slug`.
   Payload: `{}`; expect HTTP 404.
   Checks: `[{"operator":"contains","path":"errors.article[0]","value":"not found"}]`.
   Captures: `{}`.

## Retained exclusions

- `6196f4eb-8afe-5a22-8f79-239ea10f9db3`: deferred/unselected; Intentionally unselected in the reviewed ownership workflow; retained in full baseline, not covered.
- `63d1e9ec-009b-592e-91e5-066db6e452cb`: deferred/unselected; Intentionally unselected in the reviewed ownership workflow; retained in full baseline, not covered.
