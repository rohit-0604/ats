# First real Groq scenario result

2026-11-08, 21:29 IST (15:59 UTC). **One real Groq response is durably registered in
the existing M1 workflow, pending human review.** This proves the bounded generation/
custody/review journey works. The actual output is incomplete under the pre-inference
rubric and is **not recommended for plan approval or POM generation**.

## Actual operation

| Measurement | Observed result |
| --- | --- |
| Provider/model | Groq `openai/gpt-oss-20b`, actual response model validated |
| Request | `62dd5f0d-28d8-4e42-ae07-9a38388aaf5a`; exactly one admitted native attempt |
| Provider correlation | `chatcmpl-fe020226-a148-4ae2-ae59-9144f4a8ffc4` |
| HTTP/result | `HTTP_RESPONSE_RECEIVED`; schema/oracle/ID validation accepted a candidate; no provider or quota error |
| HTTP elapsed | **1125 ms**, host-observed; complete launcher command elapsed 7.827 s, including process/admission/accounting/graph overhead |
| Provider-reported usage | **1341 input + 393 completion = 1734** tokens; completion includes **39 reasoning tokens**, not added twice |
| Provider timing claims | Prompt 0.091198 s, completion 0.442812 s, total 0.534010 s; distinct from host HTTP elapsed |
| Local input proof | 1239 content + 2048 framing allowance = 3287; actual reported input 1341 is below the approved bound. One observation does not qualify arbitrary inputs |
| Billing | Provider invoice/charge unknown. List-price estimate **219 micro-USD = USD 0.000219** is not an invoice. **USD 0.01** unknown-cost hold remains. Free/no-paid account status is the operator's attestation |
| Review | `plan_review_required`, `raw_status=pending`, `plan_review_effective=false`; execution disabled / `WORKER_UNQUALIFIED` |

[Actual result/usage/oracles](actual-result-20261108.json),
[exact registered plan bytes](actual-plan-20261108.json),
[independent semantic assessment](quality-assessment-20261108.json).

Plan digest: `sha256:e5eb42f545a44cc49b3e7ae33cc3e09bc847f54ef5b116e23583ffb008ef9844`.
Response digest: `sha256:7743333ef59b5cec4448383e1f3ed58a594e00ff3955372212f2a6b316a84262`.
Original wire/disclosure digests are unchanged from the approved packet. The immutable
native receipt remains in the bound V2 ledger; exports contain synthetic model output
and accounting, no credential values.

## Generated scenarios, unchanged

**Guest updates cart quantity to a valid value**

- Scenario `34cace79-8369-5570-bd05-0975dcf997dc`, key `guest_cart_quantity_valid`.
- Criterion `1b9502b5-23f7-5b70-a5a3-be2e50747f9c`.
- Precondition: One SKU costs 1999 US cents; cart quantity is 1.
- Actual steps: Navigate to cart page; Enter quantity 2 in quantity input; Click Update
  button; Verify subtotal displays 3998 US cents.
- Exact criterion oracle retained: The subtotal equals quantity multiplied by 1999
  US cents; quantity 2 totals 3998.

**Guest attempts to set cart quantity to an invalid value**

- Scenario `ab289435-9f95-5ac6-9bf5-14562814bbaa`, key `guest_cart_quantity_invalid`.
- Criterion `b46f9a8e-d81c-560b-9376-00a963ad95c5`.
- Precondition: The last valid cart quantity is 2 and subtotal is 3998 US cents.
- Actual steps: Navigate to cart page; Enter quantity 0 in quantity input; Click Update
  button; Verify validation message appears; Verify quantity remains 2 and subtotal
  remains 3998 US cents.
- Exact criterion oracle retained: Show a validation message; retain quantity 2 and
  subtotal 3998 US cents.

## Independent semantic evaluation

The separate Codex reviewer read the actual exports and original source, verified the
plan digest and compared the output to the independently authored pre-inference labels.
No additional model call, credential access, stored-plan edit or review decision occurred.

| Authored obligation | Proposed coverage |
| --- | --- |
| Quantity 1 -> 1999 | Missing |
| Quantity 2 -> 3998 | Covered by valid scenario |
| Quantity 5 -> 9995 | Missing |
| Quantity 0 -> validation, retain 2/3998 | Covered by invalid scenario |
| Quantity 6 -> validation, retain 2/3998 | Missing |

**2/5 (40%) semantic behavior coverage.** Both criterion IDs have a faithful
representative scenario (2/2 mapped); this is not full criterion verification or a
runtime coverage claim. No scenario was executed. Duplicate behavior: **0 observed**.
Invented business features: **0 observed**. Both scenarios assume a quantity input,
cart page and **Update button** without an approved UI/DOM contract. These are
unsupported UI assumptions, not proven target behavior. Unit-price invariance is
not explicitly checked. Both oracle strings match exactly and the sampled arithmetic/
retained-state expectations are faithful; copying the strings does not cure omissions.

Reviewer recommendation: **reject/request revision as incomplete** before whole-plan
approval. The actual stored M1 decision remains **pending**, preserving the user's
review gate. The model output was not rewritten, assertions were not weakened, no
second call was made and no POM generation started. This is one evaluated response
on one of six prepared cases, not a general model-quality benchmark.

## Private setup and authority

The operator explicitly authorized local-only programmatic credential parsing,
ephemeral child injection, Free/no-paid account attestation, disclosure acceptance
and the narrow experimental human-review exception. [Operator authorization](operator-authorization-20261108.json),
[account attestation](account-attestation-20261108.json),
[disclosure consent](disclosure-consent-20261108.json) and
[actual review evidence](experiment-review-evidence-20261108.json) bind the operation.
**FIT-03 remains OPEN; no independent human audit is claimed.**

The original Models_Apis.md was not modified. `/Models_Apis.md` is ignored and untracked.
The final exclusion is repository-local `.git/info/exclude`; tracked `.gitignore`
bytes are preserved exactly. This satisfies the historical source-preservation gates.
`app.credential_launcher` parses only an explicit unique same-line provider-labelled
credential, with bounded local file reads and fixed safe errors. Raw values never
enter chat, source, logs, reports, command arguments or Git. Only the current Groq key
is passed as `ATS_GROQ_FIRST_CALL_KEY` to a fixed trusted ATS child, in a minimal
process-only environment. No repository `.env` or Windows user/system environment
write occurs. OpenRouter/NVIDIA are not injected or called; their future contracts
are not guessed or enabled. No remote provider receives the credential file.

The existing M0 review, native preparation, V2 deployment issuer and exact one-use grant
were used. The launcher issues no authority and supplies no alternative transport.
[Issued operation](issued-operation-20261108.json) retains its before-send state;
actual consumed state is in the result. One launch/call/receipt is consumed. No retries,
redirects, fallback or paid escalation. Reusing the launcher does not replenish a grant.
The [independent launcher review](CREDENTIAL_LAUNCHER_REVIEW.md) records the output
buffering limitation; its size check limits forwarding, not peak capture memory.

## Restart/replay evidence and verification

[Actual-state replay record](replay-evidence-20261108.json): a fresh workspace/workflow
instance resumed and replayed the same operation with socket, native transport and
credential resolution patched to hard-fail. None was called. The same plan remained
pending, all **18** prior checkpoints survived, and state/usage/receipt and all table
counts stayed unchanged: 1 request, 1 grant, 1 receipt, 8 commands, 8 events. No resend
or new authority was issued. No crash was deliberately injected into the live call;
existing process crash tests remain offline regression evidence.

Focused launcher checks passed **10 tests in 0.027 s**; independent rerun passed
**10 in 0.031 s**, all fake-key cases, zero failures/errors/skips.
[Milestone regression evidence](regression-evidence-20261108.json): one full run
executed **553 tests in 791.302 s**, with **551 passing / 2 failures / 0 errors/skips**.
Both failures were historical byte-preservation checks detecting the new `.gitignore`
line. The tracked file was restored exactly and the same credential exclusion moved
to `.git/info/exclude`. Both unchanged checks then passed (**2 in 4.588 s**). An
initial local-exclude setup command found no `info` directory; it was explicitly
created and the effective Git exclusion and launcher check verified. No assertion,
expected value or protected source was changed to pass. All **140 frozen source/test
hashes** stayed identical. This is complete full-run plus focused repair evidence,
**not a single clean full-suite pass**; no repeat full run was needed for that local
configuration/report-only correction.

`python -B -m pip check` returned **No broken requirements found**. The local
[containment audit](credential-containment-audit-20261108.json) found zero copies of
the used Groq key in 61 scoped source/doc/test/export/runtime files, checking raw and
fully Unicode-encoded forms without emitting values. This is not a general secret-free
or memory-erasure claim. An initial multi-provider audit refused an unsupported
OpenRouter label; no parser assertion was relaxed and no future provider was configured.
The final audit covers the actual Groq credential only. The original file stayed
unchanged during that read-only audit and remains ignored/untracked. No further send.
Final typed/JSON/link/security checks passed for **46 changed/new source/document/data
paths**, **15 Markdown files**, **29 JSON files**, **506 local links** and all **19
capability owners**. All 140 frozen source/test hashes still match; existing Python
sources are unchanged, the index is empty and HEAD remains `6a12a3e`. No Git publication.

## Product continuation

Immediate operator outcome: the actual plan is visible in existing M1 review with a
specific, evidence-backed revision recommendation. Correct the three missing cases,
address unit-price invariance and resolve UI assumptions before seeking plan approval.
Do not automatically alter the plan or make another model call.

[Next bounded POM implementation](../POM_GENERATION_NEXT.md) is prepared against the
existing automation adapter, native admission, graph and M2/M2-R services. It stays
behind explicit M1 plan review and a separate task-qualified generation grant. No
worker, Lab execution, deployment or broader infrastructure work is started here.
All M0-M5 contracts, V1/V2 evidence and [19 capability owners](../ROADMAP.md#persistent-capability-delivery-tracker)
remain. This advances MODEL/EXT/WORKFLOW/HITL/OBS/DATA/RECOVERY within one experiment;
EVAL records actual insufficiency. Full FIT-03, production qualification, worker/Lab/
M3/DIAG, mature provider routing and release gates remain open with existing triggers.
