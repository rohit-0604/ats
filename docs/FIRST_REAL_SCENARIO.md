# First real scenario: exact operation for approval

Latest operation result, 2026-11-08: **[one real Groq response reached M1 review](first-call/ACTUAL_RESULT.md)**.
The user explicitly authorized trusted local credential discovery, ephemeral child
injection and the exact native operation, confirmed Free/no-paid attestation and
disclosure acceptance, and allowed the narrow experimental human-review exception.
FIT-03 stays OPEN. The earlier stopped preflight below is historical, not a renewed
block or current permission. The one call is now consumed; no retry or further call
is authorized. Two scenarios remain pending human M1 review with only 2/5 authored
behaviors covered. No automatic approval, POM generation or execution occurred.
The rest of this page preserves the exact preparation/disclosure packet.

2026-11-08. Product-delivery preparation from observed C38 checkpoint
`6a12a3e3ca559fe51b61d27be4636b917b1aa1f1` (parent
`558ced62cb76e462cda456f6e1aadbe316ec70f9`). **No real inference or key access has
occurred.** This packet prepares one operation through the existing product CLI,
V2 ledger, LangGraph and M1 review. It adds no application subsystem or authority.
Earlier C38 working-diff descriptions are historical; the checkpoint now exists.

## Exact request and disclosure

| Subject | Proposed operation |
| --- | --- |
| Provider/model | Groq `openai/gpt-oss-20b` |
| Endpoint | `https://api.groq.com/openai/v1/chat/completions` |
| Body | [Exact 5,185-byte request](first-call/scenario-request.json), SHA-256 `95b8b6bf63b888e9821b5964f2498c3764eb339b83218759b82d4df585e760ab` |
| Requirements | [Existing synthetic cart source](../tests/fixtures/product/cart_source.json), [exact proposed baseline](first-call/baseline.proposed.json); two criteria, unit price 1999 US cents, valid quantities 1..5, invalid 0/6 retain prior quantity 2/subtotal 3998 |
| Other body content | Existing system instructions, criterion/source/project IDs, source digest/excerpt and JSON response schema. No repository code, user documents, target access or evaluation labels are sent |
| Settings | JSON object mode, temperature 0, n=1, stream=false, low reasoning, include_reasoning=false; no tools/history/images |
| Bounds | One attempt; input <=4096; completion <=2048 including reasoning; <=6144 total; <=16 KiB request, <=64 KiB envelope, <=32 KiB content; HTTP reporting deadline <=30 s with documented scheduling/cleanup limitations |
| Cost policy | Free account only; zero paid fallback. Existing local unknown-cost hold <=10000 micro-USD (USD 0.01) is not an external invoice cap |
| Credentials | Opaque [proposed policy](first-call/policy.proposed.json) secret UUID; fixed `ATS_GROQ_FIRST_CALL_KEY` handle. No key is configured/read by this preparation |
| Binding | [Review packet](first-call/review-packet.json) records exact workspace/thread/store/deployment identities and proposed request UUID |
| Disclosure | [Exact proposed disclosure object](first-call/native-disclosure.proposed.json), SHA-256 `bec61d15ff0a7277927cfb78053b7a00da5651422dbaf4be948bf4e7e44332fb` |

The operator workspace exists at `tmp/first-call-20261108/operator-project`.
Its baseline is **pending**; native preparation denies `BASELINE_NOT_ACTIVE`.
Requests, commands, grants, states and receipts are all empty. No fixture authority
was issued. Preparation did not copy/promote an earlier qualification balance or grant.
Fresh finite live allocation/expiry and the exact native request/grant must be issued
only after actual approval, using existing commands. Recompute and compare these
digests before issuance; any changed body, policy, pins or framing requires review.

Safe inspection:

```powershell
.venv/Scripts/python.exe -B -m app.product_cli --workspace tmp/first-call-20261108/operator-project status
```

## Genuine tokenizer and proposed framing

Public, data-only assets were retrieved without credentials from OpenAI's
[pinned model revision](https://huggingface.co/openai/gpt-oss-20b/tree/6cee5e81ee83917806bbde320786a8fb61efebee).
Only `tokenizer.json`, `tokenizer_config.json`, `chat_template.jinja` and `LICENSE`
were downloaded. No model weights, hub authentication, remote code, template execution,
dependency installation or inference was used. Downloads are retained locally under
`tmp/first-call-20261108/public-assets`; the tokenizer is also in the prepared workspace.

Tokenizer: 27,868,174 bytes, SHA-256
`0614fe83cadab421296e664e1f48f4261fa8fef6e03e63bb75c20f38e37d07d3`.
[All asset hashes and framing rationale](first-call/framing-evidence.proposed.json)
are separate from [proposed contract pins](first-call/tokenizer-pins.proposed.json).
Installed `tokenizers==0.22.2` loads it data-only, disables truncation/padding and
round-trips both message contents exactly. Content counts: 162 + 1077 = **1239**.

The [proposed framing](first-call/groq-framing.proposed.json) uses the existing
contract's maximum allowance: 1024 fixed + 512 per message = **2048** overhead,
giving [input bound 3287](first-call/input-bound.proposed.json), below 4096 by 809.
A [manually reconstructed upstream no-tools reference](first-call/reference-framing-check.json)
counts 1313 total / 74 overhead, without executing downloaded Jinja. This is evidence
for a conservative inference for these exact bytes, **not an observation or proof of
Groq's unpublished internal serialization**. Independent review must accept the scoped
framing inference before live qualification. Contract provenance strings in `.proposed`
files are candidate values, not evidence that a review or approval happened.

## Account, terms and one consolidated authorization

The user confirms a Free-tier account. [Account evidence](first-call/account-evidence.json)
truthfully leaves organization alias, remaining quota and ZDR setting unknown; no account
was accessed. Open weights alone do not establish API price, quota or privacy.

Public evidence checked on 2026-11-08:

- [Groq model page](https://console.groq.com/docs/model/openai/gpt-oss-20b): supports the
  chosen model, JSON mode and reasoning; [reasoning docs](https://console.groq.com/docs/reasoning)
  support low effort and excluding returned reasoning. [Public list-price record](first-call/price-evidence.json)
  supplies conservative accounting, not a claim that this Free account will be billed.
- [Rate limits](https://console.groq.com/docs/rate-limits): published model summary is
  30 RPM / 1000 RPD / 8000 TPM / 200000 TPD, with organization-specific exceptions.
  Remaining quota is unverified. A quota denial must terminate the attempt; no extra
  preflight inference, retry or provider switch is authorized.
- [Data handling](https://console.groq.com/docs/your-data): usage metadata is retained;
  inference content is not retained by default but reliability/abuse exceptions may
  retain it up to 30 days, possibly longer when legally required. ZDR is available;
  retained customer data is stored in the US. This account's settings are unknown.

One final approval must cover the exact packet, synthetic baseline/body/disclosure,
the Free account and acceptable quota-denial behavior, the disclosed privacy terms,
and secure fixed-handle credential configuration without exposing its value to chat,
source, arguments or logs. After independent review, that approval may authorize:

1. Existing explicit M0 baseline review for the exact subject.
2. Existing `prepare-native-scenario`, verifying packet digests again.
3. Existing `authorize-live-model-deployment` with actual review/account/data/operator
   evidence and a fresh finite native allocation; then `grant-native-model-effect` for
   this one request/disclosure/expiry. Do not generate placeholder approval digests.
4. Exactly one `send-native-scenario`. Uncertain completion remains fenced; no automatic
   resend, fallback or balance reset. Expired/denied/changed evidence requires renewed approval.

At preparation, no credential lookup, real authority/grant or send was approved.
The later conditional permission and stopped preflight are recorded at the top of
this document; mandatory conditions still prohibit issuance or sending. This is the
specific external-effect/credential/disclosure gate in the user's request and the
[existing first-operation contract](PRODUCT_MODEL_EFFECT_VERIFICATION.md#c38-independent-review-and-first-operation-gate),
not permission inferred from a key, provenance tag, Free-tier statement or model output.
The [independent scoped Codex review](first-call/SECURITY_REVIEW.md) found no reproduced
application blocker and accepted the conservative framing for this exact experiment.
It supplies evidence, not operation approval.

## Independent expectations and actual-output assessment

[Evaluation set](first-call/evaluation-set.json) has **six pre-inference cases** covering
normal, boundary, invalid, ambiguous/conflicting, unsupported and prompt-injection inputs.
The first cart case has five independently authored behavior obligations: 1 -> 1999,
2 -> 3998, 5 -> 9995; 0 and 6 validate and retain 2/3998. Labels were authored before
observing any Groq output; separate human label/quality review is not claimed.
Other cases are prepared inputs, not approved additional calls or evaluated samples.

After the one authorized response, inspect actual steps/preconditions, criterion IDs,
dispositions and unchanged oracles. Record exact response/candidate/dataset hashes,
provider/model, latency, usage provenance/unknowns, failure code and reviewer findings.
Measure semantic criterion coverage against **2** criteria, behavior coverage against
**5** obligations, unsupported functionality, duplicate behavior and oracle fidelity.
The dataset defines denominators and adjudication rules. Do not use scenario titles,
keyword matches, copied oracle text or schema validity as proof of semantic correctness.

The existing workflow admits structurally valid output to **pending M1 review**.
Semantically incorrect, duplicated, incomplete or invented behavior must not receive
effective approval: use existing `review-plan` rejection and retain evidence. A correct
candidate still needs explicit whole-plan review. No automatic repair/oracle change,
hidden retry or extra inference is allowed. Initial sample size is one; no broad model
quality conclusion follows. Quality/latency/usage measurements are currently **not run**.

## Security review and applicable guidance

Narrow review scope: the exact C38 security diff and this packet, not a new architecture.
Review authority/grant/expiry binding and replay; credential reachability; TLS/logging;
pre-custody containment; deadlines/late custody/accounting; input proof; pending M1 review.
The separate Codex reviewer may inspect and run bounded offline tests only, with no
keys, network, edits or sends. Its result is a scoped agent review, not a human audit.
The [completed review](first-call/SECURITY_REVIEW.md) independently verified the full
input/disclosure proof and passed eight selected native authority/replay/token-pin/
TLS/logging/process-race tests in 14.797 s, zero failures/errors/skips. It does not
close full-system FIT-03 or any operational authorization gate.

[ASVS 5.0.0 requirements](https://github.com/OWASP/ASVS/blob/v5.0.0/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv)
inform this scope: v5.0.0-1.3.6 (fixed outbound destination), 2.2.1 (strict inputs),
8.2.1 (explicit operation permission), 12.3.2 (certificate validation), 13.3.2
(restricted secret access), 16.2.5/16.5.1 (safe logging/errors). This is no ASVS certification.
[OWASP's published LLM Top 10](https://genai.owasp.org/llm-top-10/) is the **2025** edition
at retrieval, not a verified 2026 edition. Applicable risks are prompt injection,
sensitive disclosure, supply chain, improper output handling, excessive agency,
misinformation and unbounded consumption. The untrusted-input corpus, pinned data
assets, schema/oracle checks, human semantic review and existing admission/effect bounds
address these risks within this one-call scope; no tools execute model content.

## Working-product sequence and next POM task

| Increment | User-visible result and exit evidence |
| --- | --- |
| A. Real scenarios | One actual provider response, truthful semantic assessment and existing M1 review/restart; this packet stops before the external operation |
| B. Real multi-file POM | After A and its human plan approval, extend the **existing** native model-effect path to automation. Bind exact approved plan digest and M0/M1 review sequences in the request/grant/registration checks. Reuse `AutomationProposalV1`, existing adapter conversion, workspace import and M2/M2-R whole-package review. Qualify task-specific prompt/context/output limits and obtain a new exact disclosure/grant; never reuse the scenario grant. Demonstrate real helper/fixture/spec bytes with explicit criterion/test IDs; keep generated code inert |
| C. Worker + owned Lab | Qualify one explicitly authorized isolated profile and owned validation target against existing M5 gates; demonstrate target/egress/secret/cancellation controls before a real run. The Lab validates broader ATS capability; it does not limit the product to that target |
| D. Results + diagnosis | Preserve real Playwright evidence and IDs through M3 reconciliation; demonstrate ordinary failure vs infrastructure failure and a seeded defect. Diagnosis may abstain; retain oracles and human repair review |
| E. Operator UI | Expose the same project/review/effect/evidence services and true blocked states. Verify the full operator journey and accessibility; do not create another orchestration or approval authority |

Groq is first because this guarded path exists. OpenRouter/NVIDIA require explicit
adapter/disclosure qualification and measured suitability after A; no silent switch
or speculative routing platform. M0-M5, V1/V2 records, all 19 owners and working-product/
release gates remain binding. Due now: A's consolidated authorization and review.
Blocked: real sends by this gate; execution/results by separate worker/target authority.
Deferred until their next vertical increment: B-E's operational behaviors, adaptive
routing, other profiles and mature capability acceptance. Preserve the
[tracker's owners and review triggers](ROADMAP.md#persistent-capability-delivery-tracker).

## Verification of this preparation

The guarded preparation used real stores/checkpoints and genuine local tokenizer data;
network connects and real-key `.get` lookups were denied. It ended at
`baseline_review_required`, proved `BASELINE_NOT_ACTIVE` before native request creation,
and verified all five model-effect tables above empty. An initial preparation-harness
error referenced nonexistent `ProjectRecordV1.store_id`; it was corrected to the actual
baseline file identity. Existing artifacts were retained and the pending workspace
rechecked; no application code or assertion changed.

Fresh focused command:

```powershell
.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_c38_review_fixes.py -v
```

**10 tests passed in 20.489 s**, zero failures/errors/skips. The existing 18-process
`native_model_demo.py` also passed earlier in this conversation with 11 checkpoints,
V1/V2 preservation, pending M1 review and zero real calls/key lookups; it is fake HTTP,
not live model evidence. Full C38 regression (**543 in 805.530 s**) is historical
checkpoint evidence, not a new run. No application/dependency/contract changed in this
preparation; no full-suite rerun or production-readiness claim is warranted for these
data/document edits. Installed profile: tokenizers 0.22.2, httpx 0.28.1, pydantic 2.12.5,
langgraph 1.1.1, langgraph-checkpoint-sqlite 3.0.3. Clean install/CI/portability and
TLS/DNS/provider behavior remain outside this local evidence.

Final preparation checks validated all **14 JSON documents**, existing typed proposal/
deployment/baseline/input-proof contracts, exact request/disclosure bytes and hashes,
six unique evaluation cases/five cart obligations, reviewer-report hash and empty
request/grant/receipt state. A guarded child CLI still reports baseline_review_required.
Scoped document/inventory validation passed for **23 paths**, **9 Markdown files**,
**327 local links** and **19 capability owners**, with zero link/anchor errors or
bounded secret-pattern matches. HEAD is unchanged and the index is empty.
