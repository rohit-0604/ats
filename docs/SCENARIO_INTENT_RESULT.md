# Scenario intent binding: actual result and stop

2026-11-10. **Compiler implemented; new real AI proposal rejected.** There is no
admissible new M1 candidate and no demonstrated overall improvement in AI scenario
correctness. The one fresh request is consumed. No output correction, prompt rewrite,
retry, fallback, POM or generated execution followed the failure.

## Git recovery and checkpoint

Recovered HEAD was `11d2613615e246040439da18999193534595703a`, index empty, exactly
61 changed/untracked files. Sixty matched the previous final-verification fingerprints;
the remaining file was that final-verification record itself. All 61 were inspected
as public source/test/docs/JSON evidence, parsed where applicable and secret-scanned.
Staged inventory and exact staged bytes were checked against the reviewed allowlist.

The user directly confirmed the checkpoint after automatic approval review retained an
older no-staging boundary. The sole new LOCAL checkpoint is
**`3878cac5f0630ab94570b46051fe626a25391491`**, parent `11d2613...`, 61 files,
1,713 insertions/16 deletions. Tree/index were clean immediately after it. No push.
Current HEAD remains that checkpoint; this task's compiler, tests, docs and evidence
are a separate **unstaged working diff**, index empty. No second commit is authorized.

## What changed and why

[Intent binding specification](SCENARIO_INTENT_BINDING.md) owns the representation,
acceptance matrix, simpler alternative and capability/FIT reconciliation.
[Implementation](../app/core/scenario_intent.py) separates model intent from mechanical
steps while reusing the existing structured contracts, stable IDs, selected M1 store,
V2 provider ledger, CLI and LangGraph. No graph/database/provider subsystem was added.

The model supplies scenario purpose, exact criterion/requirement IDs, case/evidence
type, preconditions, order and approved request/oracle/manual references. Reviewed
contracts supply nested payloads, actor-specific session aliases, returned slug capture
and unchanged assertions. No arbitrary model payload/endpoints/selectors or authority
fields are admitted. Raw intent stays embedded in the exact M1 subject; every review
boundary recompiles and rejects an edited projection. Explicit API/manual binding
digests make normalization reviewable. Missing or wrong intent is rejected, never filled.

The two historical responses remain intact. Their payload/session/capture defects
were mechanical; their omitted authentication/criteria, UI substitution/empty design
and cleanup defects were substantive design failures. Two samples did not establish
model incapability. A richer prompt with schema defaults was the simpler alternative;
it still left the model responsible for mechanics. The narrow compiler was chosen
without changing business assertions or introducing a universal test language.

The separately labelled [operator-authored source example](realworld/scenario-intent-20261110/operator-example.json)
compiles to eight scenarios for seven criteria, with all eight approved interaction
obligations, two explicit unresolved manual procedures and a complete nine-criterion
inventory. This is **offline compiler evidence**, not provider quality or an actual
project registration. Its [compiled proposal](realworld/scenario-intent-20261110/operator-example-compiled.json)
and [binding trace](realworld/scenario-intent-20261110/operator-example-trace.json)
are separately labelled.

## The one actual inference

After 122 focused passing checks and an independent read-only Codex review, the exact
packet `sha256:78689e4cb36504f3b490b1a66efad7ea6af2393d648b584646acda8f16d329d2`
was cleared for one narrow experiment. Automatic approval review initially rejected
the send under the historical consumed-call boundary; the command did not start.
The user then directly approved **this exact inference**, recorded separately from
the original conditional instruction. Fresh existing-V2 authority/grant and the fixed
trusted credential launcher performed one request. No old grant, retry, hold release,
budget reset, replacement workspace or paid escalation was used.

Request `252568c6-8d08-4a77-8e59-f377613d81cb`, Groq `openai/gpt-oss-20b`, correlation
`chatcmpl-d365609d-156a-4b9f-8da1-fde9683f6021`. The sealed wire is 7,999 bytes;
pinned input upper bound 3,944, below 4,096. Limits remained 3,500 completion tokens,
7,596 total, 30 seconds, 32,768 response bytes, 65,536 envelope bytes and a
10,000 micro-USD unknown-cost hold. Input mechanics/fixtures were public abstract
aliases; raw credentials and private session values were not disclosed or emitted.

- HTTP response: **1,937 ms**; launcher/process/graph inclusive **13.837 s**.
- Provider usage: **1,998 input + 726 completion = 2,724 tokens**. The 99 reasoning
  tokens are included in completion. `finish_reason=stop`, well below the output cap.
- Estimated list-price cost: **368 micro-USD ($0.000368)**; billed cost is unknown.
  Free/no-paid status is standing operator attestation; quota/dashboard/ZDR unverified.
  [Official model pricing](https://console.groq.com/docs/model/openai/gpt-oss-20b),
  [public rate limits](https://console.groq.com/docs/rate-limits),
  [accepted retention exceptions](https://console.groq.com/docs/your-data) were refreshed
  through cached official-page retrieval, with cache dates recorded in the evidence.
- Provider returned normally, without a quota/provider error. ATS rejected the design.

[Exact response](realworld/scenario-intent-20261110/actual-response.json),
[complete unchanged AI intent](realworld/scenario-intent-20261110/actual-proposal.json),
[durable failed outcome](realworld/scenario-intent-20261110/actual-model-effect.json),
[measurements](realworld/scenario-intent-20261110/measurements.json).

## Raw quality versus compiled validity

Raw schema is valid: five scenarios, three API-oriented and two manual references.
Criterion/requirement identities are structurally valid, but only **5/7 selected
criterion IDs** are referenced. This is reference accounting, not behavioral coverage.
The deliberately unselected empty-title/guest-create criteria stay outside the design.

| Selected criterion | Unchanged actual intent / assessment |
| --- | --- |
| `03f871eb...` create | Correct create request/oracle refs; depends on itself; A session absent |
| `260d2679...` rendered page | Correct approved manual ref; no article/A-session predecessors; UI unobserved |
| `382a758e...` owner delete | Incorrectly proposes B denial with different criterion oracles; owner 204/404 absent |
| `b4baa717...` nonowner delete | Missing by identity; misplaced behavior cannot count for it |
| `d3ceb4e9...` nonowner controls | Correct approved manual ref; no article/B-session predecessors; UI unobserved |
| `e1fbfac3...` authentication | Missing; strings `login_a`/`login_b` in preconditions create no sessions |
| `e69a906f...` nonowner update | Correct denial/retained-body oracle refs; self-dependency, B session and article unavailable |

Three scenarios depend on themselves. Neither actor has login/current-user actions.
There is no owner cleanup. Both manual references resolve to meaningful conceptual
procedures with explicit unresolved browser/DOM prerequisites; these procedures come
from the reviewed compiler catalog, not newly observed model/UI evidence. Missing
dependencies still invalidate them.

Independent recompilation reproduces **`INTENT_DESIGN_REJECTED`**, with zero of eight
admissible obligations and no candidate bytes registered. Wrong criterion/oracle
meaning is rejected; the compiler does not silently turn B's denial into A's cleanup.
No raw endpoint, payload, selector, role or unselected-case hallucination was observed;
those mechanics are excluded by schema. That is a constrained-output/contract benefit.
It does not establish better model reasoning: scenario count, scope and ordering still
fail. No operator edits or semantic corrections were applied.

[Author assessment and exact findings](realworld/scenario-intent-20261110/quality-assessment.json),
[independent raw quality review](realworld/scenario-intent-20261110/independent-quality-review.json).
The separate reviewer reproduced the failure and verified exact response/intent bytes;
this is not a human audit. FIT-03 remains OPEN.

## Verification, preservation and current M1

**122 unique focused checks passed**, zero final failures/errors/skips:
20 new intent tests in 12.818 s; one additional wire/manual-trace check in 0.041 s;
19 selected-design compatibility checks in 25.660 s; 82 legacy M1/M2-R/native-task/
protected-golden checks in 66.332 s. [Commands and earlier failure corrections](realworld/scenario-intent-20261110/focused-verification.json).
An initial new-test harness error and tuple serialization error were corrected.
Independent review also found a real title/precondition boundary that could strand
settlement; raw constraints and error translation were corrected with a permanent
native failure/accounting regression. No prior test or business assertion was weakened.
No full-suite rerun: historical **640 tests with two unresolved failures** remains.

A fresh Python process/workflow replay, with native HTTP and credential-resolution
seams set to fail, performed **zero sends and zero credential lookups**. The terminal
failed state, consumed count one, current M1 and M0 review remained unchanged.
[Actual replay](realworld/scenario-intent-20261110/actual-replay.json).

All 122 prior public evidence files remain byte-identical. Original request/grant/
authority/state/receipt components remain unchanged; global audit events retain their
original prefix while new events append. M0 database and cart ledger remain byte-
identical; original M1 export and all review decisions remain unchanged. Existing
RealWorld unknown holds are now **30,000 micro-USD** (three separate 10,000 holds);
the original cart's **10,000** hold remains. These are reservations, not billed costs.
[Preservation and final checks](realworld/scenario-intent-20261110/final-verification.json).

Actual M1 remains `sha256:c79291f0c8543ce7f8110dd1019c37c66d9e6be4ad0be95366034886605084dd`,
**pending/effective false**, execution disabled. M0 remains approved at sequence 1.
No new subject or human review decision was issued. Selected/full-baseline distinctions,
all nine criteria, five API/two manual selections, two visible deferrals and original
whole-baseline blockers remain. Selected M2 is still unqualified and cannot be bypassed.

## Stop and concrete next step

The requested one-attempt experiment is complete and failed; stop generation work.
The explicitly operator-authored source-backed example is a **separate option** for a
human-directed revision. It is unregistered and must retain operator provenance; it
must never be relabelled AI-generated or automatically approved.

**Next step: human review of that operator-authored revision as a replacement selected
design.** A valid human-reviewed design is the prerequisite for the next bounded
selected-automation M2 compatibility slice, which must retain manual/unselected scope
before real API test bytes can be generated. No POM or code execution occurred here.
Qualified worker/target/credential isolation, actual generated API execution and defect
detection, UI/browser evidence, FIT-03 and the two historical regression failures remain
product blockers. All 19 capability owners and broader accepted ATS scope remain due
at their documented gates; this increment completes only the intent/compiler subset.
