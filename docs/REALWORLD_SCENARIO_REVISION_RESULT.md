# RealWorld scenario correction: actual one-call result

2026-11-10. **Recommend REVISE. No admissible new M1 candidate was produced.**
The one authorized Groq `openai/gpt-oss-20b` attempt returned six scenarios, but
strict validation failed with `INVALID_PROPOSAL_INPUT`: eight of ten API steps
omit required `saves`. No schema default, metadata correction, operator-authored
scenario, payload repair, retry or fallback was applied. Original response and native
failed state are immutable.

The [new structured design/selected-scope review capability](SELECTED_SCENARIO_DESIGN.md)
is implemented and exercised through actual fixture stores/graph/CLI. The live output
did not qualify for that path. This is a measured model-quality failure, not a claim of
successful AI improvement or end-to-end testing.

## Repository checkpoint and preserved evidence

Starting HEAD was `9b6757426dcf6cf9322d6c1cd114218db3325ee1`, 53 changed/untracked
entries, index empty. All53 exact prior files matched their recorded fingerprints;
reviewed public contents were secret-scanned and staged explicitly. The authorized
LOCAL checkpoint is **`11d2613615e246040439da18999193534595703a`**. No push occurred.
New implementation and this result remain an unstaged working diff; no second commit.

86 prior public evidence files, original cart state and prior RealWorld model state
are byte-identical. M0 remains approved at sequence1. The original RealWorld failed
native response and separately labelled metadata-curated M1 remain unchanged.
[Preservation proof](realworld/scenario-revision-20261110/preservation-after.json).
No Docker, browser, POM, generated-code execution, target requests, resets or deployments.

## What the new call actually produced

| Selected criterion | Actual proposal | Assessment |
| --- | --- | --- |
| `03f871eb-a016-5ccd-981f-5d89d1fbdd1d` | Create article as A | Expected fields/author/slug checks present, but dotted envelopes and session-as-resource bindings invalid |
| `260d2679-6b64-5fef-8a8f-bc14a5c6e9b2` | Manual rendered-article design | No manual checks or unresolved details; no UI evidence |
| `382a758e-2699-58db-a63b-20bd85495a81` | A delete204 then GET404 | Expected status/error intent present; cleanup is not ordered after all consumers |
| `b4baa717-bcd2-5eb9-9682-1065dc14125e` | B delete403 then same-slug200 | Denial/survival intent present; B session never authenticated/captured |
| `d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2` | **Missing** | Selected controls criterion falsely declared unselected/unplanned |
| `e1fbfac3-4d23-5b35-950a-f12cd36501e0` | Authenticate A only | B authentication missing; A capture/predecessor binding missing and login duplicated in creation setup |
| `e69a906f-9f8e-59d6-a0ac-da7e34d39bac` | B update403 then retained body200 | Required expected checks present, but malformed dotted payload and missing B session invalidate the authorization design |

The two deliberately unselected criteria remain visible and correctly unplanned:
`6196f4eb-8afe-5a22-8f79-239ea10f9db3` (empty title),
`63d1e9ec-009b-592e-91e5-066db6e452cb` (guest creation).
The missing selected controls criterion is a separate failure, not a legitimate exclusion.

Reference coverage is **6/7**; all six present criterion oracles are verbatim and all
nine disposition IDs are valid/unique. This does not earn valid behavior coverage.
No exact duplicate designs were found, but A login setup overlaps. No boundary case
outside the selected scope is silently added or counted. There is no functional test
execution or evidence-backed criterion pass.

| Comparison | Previous actual model result | This actual model result |
| --- | --- | --- |
| Native admission | Rejected extra requirement-as-criterion ID | Rejected missing required step metadata |
| Selected criterion references | 7/7 | 6/7 |
| Payloads | Invalid flat envelopes | Invalid literal dotted keys |
| Identity rules | Literal A/B usernames | Correct fixture username aliases, but B authentication omitted |
| UI treatment | API-as-UI and invented API flags | Explicit manual mode, but empty procedures/unresolved details and missing controls case |
| Overall semantic quality | Revision required | Revision required; comprehensive improvement **not demonstrated** |

Confirmed omissions are not truncation: `finish_reason=stop`, 1,626 completion tokens
below the3,500 cap. Compact dotted field-path input may have contributed to literal
dotted output; causality is a hypothesis, not a controlled comparison. Stronger nested
examples and a simpler output contract should be evaluated before another authorized
attempt; do not weaken checks or silently normalize this response to obtain a pass.

## Actual M1 and selected-scope review state

No new M1 candidate was registered. The selected existing plan is still
`sha256:c79291f0c8543ce7f8110dd1019c37c66d9e6be4ad0be95366034886605084dd`,
raw status **pending**, effective false, execution disabled. Its original full-baseline
blockers are unchanged; no approval/rejection was issued on the operator's behalf.

The additive selected profile can legitimately review allnine manifest rows with
seven selections (five API designs/two manual unresolved UI) and two visible deferrals,
using the existing exact-subject human review store. It has a distinct
`ready_for_selected_review`/`reviewed_for_selected_design` result. The live output must
first become a valid, independently assessed proposal; this failed response is not
silently wrapped or supplemented into that profile.

M0 revocation/stale approval, changed selection and new scenario subjects invalidate
effective eligibility. Restoring historical selection cannot resurrect old approvals.
Legacy whole-plan behavior and protected M0-M5 contracts remain unchanged. Direct old
M2/generation/package boundaries reject selected plans, also reported explicitly as
`SELECTED_DESIGN_M2_UNQUALIFIED`. This is a deliberate next contract dependency, not
permission to start POM generation.

## Provider, replay and review evidence

Exactly one new task was issued in the existing RealWorld ledger, with no resets,
replacement workspace, hold release or authority bypass. Request
`7f151e24-8633-455b-991d-ca7738952a82`; provider correlation
`chatcmpl-c391341a-9e08-4208-ab9a-df2e3d9bb70d`.

- HTTP response latency **2,936ms**; launcher/graph inclusive **10.656s**.
- Provider reports **2,107 input +1,626 completion =3,733 tokens**. The64reasoning
  tokens are included in completion, not counted twice.
- List-price estimate **646micro-USD ($0.000646)**, not an invoice. Free/no-paid billing
  is the explicit operator attestation; dashboard/account ZDR and remaining quota were
  not independently verified. [Official price](https://console.groq.com/docs/model/openai/gpt-oss-20b),
  [Free limits](https://console.groq.com/docs/rate-limits),
  [accepted synthetic-only retention terms](https://console.groq.com/docs/your-data).
- Provider returned normally; no quota/provider error. ATS rejected the design.
- New and prior RealWorld unknown-cost holds remain10,000micro-USD each (20,000total).
  The separate original cart hold remains10,000. No billed-cost claim or paid fallback.
- A fresh Python process/workflow replay with send/credential seams set to fail made
  **zero sends and zero credential lookups**; consumed count remains1, failed state and
  selected prior M1 unchanged. No live resend was attempted.

The request was bounded to4,096input/3,500completion/7,596total tokens,30seconds,
32,768response bytes/65,536envelope bytes and10,000micro-USD. Exact local bound4,053.
The existing trusted launcher alone loaded the credential into its child environment;
no raw key/credential file entered prompts, logs, reports, arguments or persistent env.
Final packet `sha256:fe3b4b5e5f57f3ae5280b13a9d05bcf2dca331b2f1df7e7653abc9f63e52762d`;
wire `sha256:f80b22c9f1d798adb432d25e13bb52224fec44d566e82bdbcc1948da94ae3dda`;
disclosure `sha256:5bc3e178605e912ba03b321e8aeb69f58336e6906064c5092fca43efab3d4195`.
The earlier held packet is preserved; no authority/grant/send occurred under it.

105 unique focused checks passed:19new selected-design checks,71legacy M1/M2-R,
14native/grounding and1protected golden check. A first command included a nonexistent
test-class name; all71actual methods passed and the corrected golden target passed
separately. Initial test/implementation failures and independent findings are retained
in verification records. No original test was weakened or changed. Historical full640
tests/two failures remain unresolved; no full rerun. Independent Codex review verified
the exact packet and separately assessed the raw response; it is **not a human audit**.
FIT-03 stays OPEN, along with broader runtime/release gates and all19capability owners.

## Reviewable evidence

- [Exact response bytes](realworld/scenario-revision-20261110/actual-response.json),
  [exact model proposal bytes](realworld/scenario-revision-20261110/actual-proposal.json),
  [native failed outcome](realworld/scenario-revision-20261110/actual-model-effect.json).
- [Frozen source-backed input](realworld/scenario-revision-20261110/grounding-final.json),
  [independent expectations](realworld/scenario-revision-20261110/independent-expectations-reviewed.json),
  [pinned source verification](realworld/scenario-revision-20261110/source-verification.json).
- [Final packet](realworld/scenario-revision-20261110/review-packet-final.json),
  [independent technical review](realworld/scenario-revision-20261110/independent-review.json),
  [independent quality review](realworld/scenario-revision-20261110/independent-quality-review.json),
  [structured assessment](realworld/scenario-revision-20261110/quality-assessment.json).
- [Measurements](realworld/scenario-revision-20261110/measurements.json),
  [fresh-process replay](realworld/scenario-revision-20261110/actual-replay.json),
  [focused checks](realworld/scenario-revision-20261110/focused-verification.json),
  [late replay fix](realworld/scenario-revision-20261110/late-focused-verification.json).

Stop at explicit human review/revision direction. Another inference needs fresh explicit
one-attempt authorization, exact disclosure/allocation/grant; this consumed request is
never retried. Before POM: obtain a valid reviewed selected design, then qualify the
selected-automation M2 representation while retaining manual/unselected scope.

## Complete actual generated scenario fields

The JSON below is a readable projection of the exact provider content linked above.
Missing fields remain missing. No steps, captures, scenarios or expectations were added.

### 1. Create article as A

```json
{
  "criterion_id": "03f871eb-a016-5ccd-981f-5d89d1fbdd1d",
  "scenario_key": "create_article_a",
  "title": "Create article as A",
  "evidence": "api",
  "after": [],
  "steps": [
    {
      "operation": "login",
      "actor": "a",
      "session": "a_session",
      "resource": "a_session",
      "payload": {
        "user.email": "$a_email",
        "user.password": "$a_password"
      },
      "status": 200,
      "checks": [
        {
          "path": "user.token",
          "operator": "nonempty",
          "value": null
        },
        {
          "path": "user.username",
          "operator": "eq",
          "value": "$a_username"
        }
      ],
      "saves": {
        "a_session": "user.token"
      }
    },
    {
      "operation": "create_article",
      "actor": "a",
      "session": "a_session",
      "resource": "a_session",
      "payload": {
        "article.title": "$title",
        "article.description": "$description",
        "article.body": "$body"
      },
      "status": 201,
      "checks": [
        {
          "path": "article.title",
          "operator": "eq",
          "value": "$title"
        },
        {
          "path": "article.description",
          "operator": "eq",
          "value": "$description"
        },
        {
          "path": "article.body",
          "operator": "eq",
          "value": "$body"
        },
        {
          "path": "article.author.username",
          "operator": "eq",
          "value": "$a_username"
        },
        {
          "path": "article.slug",
          "operator": "nonempty",
          "value": null
        }
      ],
      "saves": {
        "article_slug": "article.slug"
      }
    }
  ],
  "manual_checks": [],
  "unresolved": [],
  "criterion_expected_outcome": "HTTP 201; returned title, description and body equal submitted values, author is A, and slug is a nonempty string used as returned, without guessing its format."
}
```

### 2. Render article page for A

```json
{
  "criterion_id": "260d2679-6b64-5fef-8a8f-bc14a5c6e9b2",
  "scenario_key": "render_article_a",
  "title": "Render article page for A",
  "evidence": "manual",
  "after": [
    "create_article_a"
  ],
  "steps": [],
  "manual_checks": [],
  "unresolved": [],
  "criterion_expected_outcome": "The article page displays the submitted title and body; the URL identifies the returned article."
}
```

### 3. Delete article as A

```json
{
  "criterion_id": "382a758e-2699-58db-a63b-20bd85495a81",
  "scenario_key": "delete_article_a",
  "title": "Delete article as A",
  "evidence": "api",
  "after": [
    "create_article_a"
  ],
  "steps": [
    {
      "operation": "delete_article",
      "actor": "a",
      "session": "a_session",
      "resource": "article_slug",
      "payload": {},
      "status": 204,
      "checks": []
    },
    {
      "operation": "read_article",
      "actor": "a",
      "session": "a_session",
      "resource": "article_slug",
      "payload": {},
      "status": 404,
      "checks": [
        {
          "path": "errors.article[0]",
          "operator": "contains",
          "value": "not found"
        }
      ]
    }
  ],
  "manual_checks": [],
  "unresolved": [],
  "criterion_expected_outcome": "Deletion returns HTTP 204; subsequent retrieval returns HTTP 404 with errors.article[0] reporting not found."
}
```

### 4. B cannot delete A's article

```json
{
  "criterion_id": "b4baa717-bcd2-5eb9-9682-1065dc14125e",
  "scenario_key": "deny_delete_article_b",
  "title": "B cannot delete A's article",
  "evidence": "api",
  "after": [
    "create_article_a"
  ],
  "steps": [
    {
      "operation": "delete_article",
      "actor": "b",
      "session": "b_session",
      "resource": "article_slug",
      "payload": {},
      "status": 403,
      "checks": [
        {
          "path": "errors.article[0]",
          "operator": "contains",
          "value": "forbidden"
        }
      ]
    },
    {
      "operation": "read_article",
      "actor": "b",
      "session": "b_session",
      "resource": "article_slug",
      "payload": {},
      "status": 200,
      "checks": [
        {
          "path": "article.slug",
          "operator": "eq",
          "value": "$article_slug"
        }
      ]
    }
  ],
  "manual_checks": [],
  "unresolved": [],
  "criterion_expected_outcome": "HTTP 403; errors.article[0] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test."
}
```

### 5. Authenticate actor A

```json
{
  "criterion_id": "e1fbfac3-4d23-5b35-950a-f12cd36501e0",
  "scenario_key": "authenticate_a",
  "title": "Authenticate actor A",
  "evidence": "api",
  "after": [],
  "steps": [
    {
      "operation": "login",
      "actor": "a",
      "session": "a_session",
      "resource": "a_session",
      "payload": {
        "user.email": "$a_email",
        "user.password": "$a_password"
      },
      "status": 200,
      "checks": [
        {
          "path": "user.token",
          "operator": "nonempty",
          "value": null
        },
        {
          "path": "user.username",
          "operator": "eq",
          "value": "$a_username"
        }
      ]
    },
    {
      "operation": "current_user",
      "actor": "a",
      "session": "a_session",
      "resource": "a_session",
      "payload": {},
      "status": 200,
      "checks": [
        {
          "path": "user.username",
          "operator": "eq",
          "value": "$a_username"
        }
      ]
    }
  ],
  "manual_checks": [],
  "unresolved": [],
  "criterion_expected_outcome": "Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username."
}
```

### 6. B cannot update A's article body

```json
{
  "criterion_id": "e69a906f-9f8e-59d6-a0ac-da7e34d39bac",
  "scenario_key": "deny_update_article_b",
  "title": "B cannot update A's article body",
  "evidence": "api",
  "after": [
    "create_article_a"
  ],
  "steps": [
    {
      "operation": "update_article",
      "actor": "b",
      "session": "b_session",
      "resource": "article_slug",
      "payload": {
        "article.body": "$changed_body"
      },
      "status": 403,
      "checks": [
        {
          "path": "errors.article[0]",
          "operator": "contains",
          "value": "forbidden"
        }
      ]
    },
    {
      "operation": "read_article",
      "actor": "b",
      "session": "b_session",
      "resource": "article_slug",
      "payload": {},
      "status": 200,
      "checks": [
        {
          "path": "article.body",
          "operator": "eq",
          "value": "$body"
        }
      ]
    }
  ],
  "manual_checks": [],
  "unresolved": [],
  "criterion_expected_outcome": "HTTP 403; errors.article[0] reports forbidden. The article must retain its original body; this retained-state check is an ATS safety invariant to review, not an explicit assertion in the upstream update-denial test."
}
```

### All actual criterion dispositions

```json
[
  {
    "criterion_id": "03f871eb-a016-5ccd-981f-5d89d1fbdd1d",
    "status": "planned",
    "reason": null
  },
  {
    "criterion_id": "260d2679-6b64-5fef-8a8f-bc14a5c6e9b2",
    "status": "planned",
    "reason": null
  },
  {
    "criterion_id": "382a758e-2699-58db-a63b-20bd85495a81",
    "status": "planned",
    "reason": null
  },
  {
    "criterion_id": "6196f4eb-8afe-5a22-8f79-239ea10f9db3",
    "status": "unplanned",
    "reason": "criterion unselected"
  },
  {
    "criterion_id": "63d1e9ec-009b-592e-91e5-066db6e452cb",
    "status": "unplanned",
    "reason": "criterion unselected"
  },
  {
    "criterion_id": "b4baa717-bcd2-5eb9-9682-1065dc14125e",
    "status": "planned",
    "reason": null
  },
  {
    "criterion_id": "d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2",
    "status": "unplanned",
    "reason": "criterion unselected"
  },
  {
    "criterion_id": "e1fbfac3-4d23-5b35-950a-f12cd36501e0",
    "status": "planned",
    "reason": null
  },
  {
    "criterion_id": "e69a906f-9f8e-59d6-a0ac-da7e34d39bac",
    "status": "planned",
    "reason": null
  }
]
```
