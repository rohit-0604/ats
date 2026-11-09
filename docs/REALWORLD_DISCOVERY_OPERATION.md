# First self-hosted RealWorld observation packet

2026-11-09. **HOLD / NOT AUTHORIZED / NOT EXECUTED.** This is a concrete next operation
proposal, not a live grant, M0 decision or claim that the current static fixture
profile supports RealWorld's application scripts.

[Machine-readable proposal](discovery/20261109/realworld-operation.proposed.json)
preserves exact source/onboarding/criterion references and nullable setup facts.

## Exact existing inputs

[Source-pinned package](../examples/realworld/article-ownership/README.md),
[original onboarding](../examples/realworld/article-ownership/onboarding.proposed.json),
[independent expectations](../examples/realworld/article-ownership/independent-expectations.json).
Project `d9991deb-b1c3-5713-8cce-6aa1a78bdc4b`; baseline
`ad98870b238cdd2975550e66ca5c28803ca3112245a0ce327f6b4ed6543ad2c6` remains pending
at sequence zero. Preserve all nine criteria; seven selected and two unselected
remain visible. [Original inspection](enterprise/20261109/operator-demo.json)
binds their exact IDs and onboarding digest. No original input was modified.

Spec commit `25588846c314b15a5e427ffe816e6b4af7be68c7`; proposed self-hosted Angular
`d426ec804f7d035c374aa4a1b48ecdb05a03eb02` and Nitro/Prisma/Zod SQLite backend
`428056b3bed0655c0c8bcd0d85739fe33a0748dd`. Neither has been installed or started.

## Proposed single observation

Purpose: observe one already-created, disposable synthetic article as author A and
distinct member B, retaining identity/DOM/API evidence without any state-changing
test step. Owner A/B account roles are both member; ownership differs. Existing
sign-in → creation → article observation → ownership-denial tests → author cleanup
workflow is preserved. Discovery does not execute sign-in POST, registration, creation,
PUT, DELETE, negative mutation attempts or cleanup.

Prerequisites must come from separately authorized fixture setup: two synthetic
identities, verified private session references, known build/dataset/reset, and a
receipt binding the returned article slug to that setup. Never derive the slug from
its title. Current placeholders `.ats.invalid` are not deployed origins or pins.

| Proposed exact route | Action / actor / evidence |
| --- | --- |
| `GET /api/user` | Verify each intended private identity before any protected read; export no token/email/session values. The documented API uses `Authorization: Token ...`, not a guessed login/Bearer convention |
| `GET /api/articles/{returned_slug}` | Read exact title/body/author projections as A/B against independent approved expectations; no list/feed/crawl expansion |
| `GET /article/{returned_slug}` | Browser observation of actual rendered article title/body and A/B control visibility only after the required script/assets/network profile is qualified |

Choose concrete origins/ports/IP and HTTPS identity where applicable; enumerate every
incidental asset/API destination/method explicitly for the pinned build. There is
currently **no incidental-resource allowance**. Any unknown URL, method, frame,
redirect, challenge or action stops. A general wildcard or public demo is excluded.
An observation may report a discrepancy but cannot infer access-control requirements
or weaken the reviewed oracle. B's absent UI controls do not establish API denial.

Proposed ceilings before dispatch: one attempt, two document visits, zero interactive
actions/link following, at most ten total identity/document/API reads, 30 seconds,
64 KiB per response and 256 KiB total, no retries. These are proposal limits, not
authority; a build requiring additional assets needs a fresh explicit reviewed packet
and finite allowance before any request. Discovery has no write permission.

## Why this packet cannot run yet

1. The nine-criterion M0 extraction and inferred retained-state checks still need the
   user's explicit review. The original onboarding is proposed, with functional
   predecessors and unresolved resource/session state. Current fixture admission
   correctly rejects it; no step is silently discarded to make it eligible.
2. RealWorld setup, concrete owned origins/build/reset/accounts/article receipt and
   session references have not been authorized/provisioned or verified. The source
   `/api/user` response has no generic fixture `role` field: a source-backed identity
   adapter must verify the intended username/member context without inventing that
   field or exporting `user.token`. Current fixture subject/role semantics cannot be
   asserted as RealWorld identity qualification.
3. Current execution admission is exclusively `fixture-loopback-static-v1` with local
   fixture operator provenance. It cannot issue a live grant or promote synthetic
   qualification. No live discovery issuer/record is created in this iteration.
4. The browser profile disables application JS and all subresources. A static Angular
   shell cannot count as a rendered article observation. Enabled SPA transport,
   concrete assets, private session adaptation/identity semantics and HTTPS where
   required need their own narrow demonstrated qualification before this UI step.
   Current private-session authority is confined to each identity endpoint's exact
   origin. An allowlisted UI origin cannot automatically receive the API token;
   cross-origin authenticated session adaptation remains unqualified.

The smallest next real-target operation can be **identity plus exact article API
observation only**, retaining UI unresolved, once the first three conditions are
legitimately met. Do not represent that as a browser result. A subsequent rendered
browser observation additionally needs condition 4. This sequencing keeps the
current static qualification honest without introducing another orchestration,
budget or storage subsystem.

Next bounded work: review the exact baseline/scope, then explicitly authorize the
disposable self-hosted setup and finite read-only observation profile. Extend only
the existing scope-consuming path for the chosen transport/identity profile; retain
all existing M0-M5/V2 gates. No setup, live grant, browser visit, external inference,
generated test, infrastructure deployment or publication follows from this packet.
