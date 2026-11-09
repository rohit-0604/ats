# RealWorld article creation and ownership

Source-backed **onboarding proposal**, 2026-11-09. No target has been installed,
provisioned, contacted or approved. This is application data outside ATS core.

## Sources and chosen target

The maintained upstream moved from `gothinkster/realworld` to `realworld-apps/realworld`.
Read-only research verified spec commit
[`25588846c314b15a5e427ffe816e6b4af7be68c7`](https://github.com/realworld-apps/realworld/tree/25588846c314b15a5e427ffe816e6b4af7be68c7).
Its [OpenAPI contract](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/openapi.yml),
[Hurl suite](https://github.com/realworld-apps/realworld/tree/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/api/hurl),
[article E2E tests](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/e2e/articles.spec.ts)
and [selector contract](https://github.com/realworld-apps/realworld/blob/25588846c314b15a5e427ffe816e6b4af7be68c7/specs/e2e/SELECTORS.md)
were inspected, not executed. Hurl is the current API test source; Bruno is its generated
mirror, rather than independent corroboration. Do not assume the older Postman docs
describe the current reference suite.
[The upstream verification record](../../../docs/enterprise/20261109/upstream-verification.json)
retains the checked commit and twelve source-file blob identities.

Select the official Angular frontend at
[`d426ec804f7d035c374aa4a1b48ecdb05a03eb02`](https://github.com/realworld-apps/angular-realworld-example-app/tree/d426ec804f7d035c374aa4a1b48ecdb05a03eb02)
and Nitro/Prisma/Zod SQLite backend at
[`428056b3bed0655c0c8bcd0d85739fe33a0748dd`](https://github.com/realworld-apps/nitro-prisma-zod-realworld-example-app/tree/428056b3bed0655c0c8bcd0d85739fe33a0748dd)
as the **proposed self-hosted pair**. README/spec references support the choice;
build/toolchain/selector compatibility has not been demonstrated. No install command
from upstream documentation was run. Conduit is enterprise-like for auth, ownership,
state and API/UI integration; it does not establish SSO, tenancy or enterprise readiness.

## Files and independent expectations

| File | Purpose |
| --- | --- |
| [source-pack.json](source-pack.json) | Assistant-authored paraphrases, exact upstream commit/paths, provenance and explicit inferred safety checks |
| [baseline.draft.json](baseline.draft.json) | Existing M0 V1: nine requirements/nine criteria, all extraction origins `inferred`; pending human review |
| [onboarding.proposed.json](onboarding.proposed.json) | New standalone proposed input: actors, origins, journeys, phase distinctions and finite limits |
| [synthetic-data.json](synthetic-data.json) | Synthetic identity aliases/emails and article values; no credentials/accounts created |
| [independent-expectations.json](independent-expectations.json) | Upstream-derived expected results, kept separate from any future model output |

Project `d9991deb-b1c3-5713-8cce-6aa1a78bdc4b`; M0 proposal digest
`ad98870b238cdd2975550e66ca5c28803ca3112245a0ce327f6b4ed6543ad2c6`.
M0 `SourceEvidenceV1.content_digest` binds the exact normalized source-pack bytes,
not a claim to hash upstream file bytes. Pinned upstream URLs/blob metadata preserve
the extraction provenance. Human review is still necessary for paraphrases and scope.

Selected closure: **sign-in → create-article → ownership → cleanup**, 16 proposed
steps and seven criteria. The two `input-validation` criteria (guest create 401 and
empty title 422) remain visible as unselected, not silently removed or unsupported.
This input is journey inspection, not a new M1 partial-automation selection authority.

| Selected obligation | Independent expected behavior |
| --- | --- |
| Sign-in/current identity | Login 200 and nonempty token; current-user 200 matches each dedicated identity |
| Creation | 201; title/description/body equal synthetic inputs; author A; capture returned nonempty slug, never derive it from title |
| Rendering | Created article detail shows submitted title and body |
| Other member update | 403 forbidden; proposed extra retained-body safety invariant is explicitly inferred and needs review |
| Other member deletion | 403 forbidden; proposed extra survival check is explicitly inferred and needs review |
| Other member UI | Edit/Delete controls absent in a separate B context; this does not prove API authorization |
| Author cleanup | Author DELETE 204; subsequent same-slug GET 404/not found |

Both A and B are application **members**, distinguished by resource ownership and
separate identities/contexts, not invented admin/non-owner roles. Guest is separate.
HTTP 401 means missing authentication; HTTP 403 is the documented ownership denial.
Session values must never enter this package, model disclosure or exported evidence.

## Proposed journey scope and setup

Declared origin placeholders are `https://conduit-ui.ats.invalid:443` and
`https://conduit-api.ats.invalid:443`; they are not provisioned destinations or grants.
Authorized candidates would require new exact reviewed input with actual owned origins,
build/dataset/reset identity and network pins. No public shared demo is selected.

Seeds/predecessors: UI `/login`, then `/editor`, then `/article/{slug}` only after
creation returns the slug. API `/api/users/login`, `/api/user`, `/api/articles`,
`/api/articles/{slug}`. Methods/actions/actors and exploration versus functional steps
are explicit in JSON. Account registration is **outside exploration**: fixture setup
must independently provision two fresh identities before sign-in. No comments, feed,
favorites, external profile images, telemetry or arbitrary link crawling is in scope.
Any incidental application request requires an explicit reviewed read allowance before
the first browser visit; unknown traffic must stop rather than expand scope.

Limits: six pages, depth three, twelve exploration interactions, 120 seconds.
Functional attempts need their own finite authorized operation limits; these discovery
numbers do not grant writes. Local data/reset prerequisites: isolated disposable
SQLite dataset, two accounts, per-run article namespace, known clean snapshot and
owner-only cleanup of recorded resource IDs. Reset must verify restored state and
report uncertain mutations; never retry automatically or delete by broad title match.

Upstream UI/selector documents are expected contracts, **not observed DOM evidence**.
Do not assume a selected build conforms, copy secret-returning debug interfaces into
ATS evidence, or execute the upstream suite wholesale: it registers users/mutates
state, includes retry/wait policies and reaches workflows outside this scope.

See [actual guarded operator demonstration](../../../docs/enterprise/20261109/operator-demo.json),
[onboarding contract](../../../docs/APPLICATION_ONBOARDING.md) and
[assessment/next action](../../../docs/ENTERPRISE_READINESS.md). Baseline is pending;
no RealWorld M1 proposal, model request, generated POM or browser result exists.
