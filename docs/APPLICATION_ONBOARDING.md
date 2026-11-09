# Application onboarding and scoped journey input

APP-ONBOARD-2026-11-09-v1. Implemented **offline planning input**, not a browser,
authorization, session or worker protocol. The typed definitions extend
[product contracts](../app/product_contracts.py); [inspection](../app/core/application_scope.py)
uses the existing product CLI, M0 snapshot and operator lock. Existing persisted
M0-M5, cursor, graph, review and V2 model-effect contracts are unchanged.

The later [scoped runtime](SCOPED_DISCOVERY_VERIFICATION.md) consumes this exact input
through a separate explicit **fixture-only** review/profile. This planning record
remains proposed; inspection never makes it authority. The actual RealWorld input
stays pending and cannot enter that profile.

## Three operating levels

| Level | Minimum evidence and behavior | Current delivery |
| --- | --- | --- |
| A: `design` | Source-backed requirements/acceptance criteria or explicit API contracts; exact M0 reference; selected logical journeys. Browser origins, sessions and route steps may be absent | Structured M0 ingestion/review and offline journey inspection. No automatic OpenAPI-to-baseline parser or general semantic decomposition |
| B: `black_box` | A plus proposed exact environment/origins, role/identity handles, seeds/steps, predecessors, finite limits, data/reset ownership and separate exploration/test permissions | Validated proposed input and deterministic selection; actual session establishment and scoped discovery remain blocked |
| C: `integrated` | B with optional explicitly supplied source/log/trace/CI evidence | Typed digest references accepted. No automatic repository access, build, log query, CI invocation or source mutation |

An API contract supports design without contacting the API. Supplying a repository
or CI reference grants no build, tool, write or execution permission. Source/log/DOM
evidence is untrusted; observed behavior cannot create a business requirement or
correct an approved oracle. Inferred requirements must be explicit pending M0 proposals.

## Minimum input and provenance

All fields are required structurally; nullable/empty fields below explicitly represent
unavailable evidence rather than invented values. Unknown fields/versions fail closed.

| Input | Required information | Optional or unresolved information |
| --- | --- | --- |
| Identity | `schema_version=1`, application/project, exact `baseline_digest`, mode, environment reference/kind | Build, dataset and reset-policy digests may be null for planning; unavailable setup blocks B/C runtime progress |
| Targets | Exact declared origins keyed by `target_ref`; B/C steps must reference declared targets | A can omit targets. No implicit wildcard, subdomain, redirect, IdP, API, asset or third-party origin |
| Actors | Nonsecret actor alias, application's declared role, nullable UUID identity/session references | Handles are not resolved or verified. Shared non-null identity/session handles across actors are rejected. No username/password/token/cookie/storage-state payload fields |
| Journeys | Stable journey IDs; exact baseline criterion IDs; predecessor IDs; selected IDs | Unselected criteria remain visible; dependencies never silently shrink the baseline/M1 denominator |
| Steps | Stable ID, exact target reference, relative path template, method, action, actor and `exploration` or `functional_test` phase | `{resource_id}` templates stay unresolved until authorized setup/observations bind concrete returned state. No slug/ID guessing |
| Limits | Finite pages 1..100, depth 0..10, interactions 0..100 and seconds 1..600 | Planning limits only; no runtime budget/consumption subsystem is added |
| Integrated context | Empty list permitted; optional typed source/log/trace/CI content digests | No raw source/log ingestion or provider disclosure follows from a reference |
| Scope state | Literal `proposed` | Input cannot claim approval or effective authority |

Developer/application-owner facts include intended deployment, authorized identities,
data ownership, routes and safe action semantics. They still need evidence and scope
approval. AI-discovered URLs, DOM, API responses and inferred relationships are
observations with source/time/environment/actor provenance, not permission or oracle
authority. This inspector accepts declarations and reports unresolved facts; it does
not authenticate developer claims or pretend they are verified target observations.

`ApplicationOnboardingV1` is an additive standalone input. Inspection returns its
canonical digest but does not register it as authority, persist it in the cursor,
approve anything or create a grant. Any future effective scope must bind exact
onboarding/baseline/environment/identity revisions at the actual effect boundary.
No existing M4/M5 grant can be inferred from this input.

## Selection and permission rules

Inspection validates IDs and all predecessor references/cycles, then emits only the
selected journeys' predecessor closure in order. It resolves requirement dependency
IDs against the baseline and reports omitted prerequisite requirements. Foreign
baselines/criteria, duplicate IDs, actor/target mismatches and malformed routes fail.

Exploration steps admit only declared `navigate`/`observe` actions with GET. Auth,
creation, update and deletion belong to separate requested functional steps. The
application's authorization result is independent of ATS permission: B may be explicitly
authorized to test an operation that the application must reject with 403. A successful
login or a visible button never grants ATS permission to perform that operation.

GET is not proof of harmless behavior. Known state-changing GET routes, form submits,
downloads, logout, browser dialogs, service workers and background traffic require
explicit action analysis at the future boundary. The inspector enforces declaration
consistency, **not actual network/action safety**. `runtime_authorized`,
`execution_authorized` and `model_call_authorized` always return false.

Origins forbid credentials, paths, query/fragment and noncanonical forms. Production
requires HTTPS and reports an additional policy-review blocker; it is not enabled by
that check. Route syntax is a deliberately conservative ASCII subset: no query strings,
percent encoding, traversal, cross-origin URLs or automatic template expansion.
IPv6/IDN/query-bearing applications need explicit, tested contract extensions rather
than normalization guesses. The current profile does not claim universal URL support.

Local policy permits disposable synthetic data only after target/setup permission;
staging additionally requires dedicated identities, tenant/data ownership and reset
agreement. Production requires a separately approved read-only scope by default;
any authenticated/mutating production experiment needs explicit enumerated approval.
Neither discovery nor onboarding automatically approves state-changing actions.

## Scoped discovery continuation

Extend [the existing crawler](../app/core/route_crawler.py), rather than introduce a
new crawler. A future qualified entry point must consume a reviewed exact scope,
start only from authorized seeds/predecessors, validate role-bound sessions before
protected steps, bind returned resource IDs/state, and capture attributable DOM plus
relevant API observations. Keep separate contexts per identity; expiration, redirects,
unknown state, challenges and unknown destinations/actions stop without guest fallback.

Before every request/redirect/navigation/action, enforce exact scheme/host/port and
per-route/method/action/phase policy, including subresources, XHR/fetch, frames,
WebSockets, browser API requests and direct HTTP. Unknown traffic stops the operation;
observation cannot widen the allowlist. Consume finite page/depth/interaction/time
limits and retain denial/partial evidence. Block unsupported transports. Session and
credential values remain private to the qualified boundary and outside model inputs,
workflow state and evidence exports. These runtime controls are **required continuation,
not implemented or demonstrated by the offline inspector**.

[RealWorld package](../examples/realworld/article-ownership/README.md) and
[fit/gap and acceptance evidence](ENTERPRISE_READINESS.md) give the bounded example
and exact next action. Human M0/M1/M2-R decisions and qualified execution remain separate.
