# First operation preflight: stopped without sending

2026-11-08; HEAD remains `6a12a3e3ca559fe51b61d27be4636b917b1aa1f1`.
The user conditionally authorized exactly the existing one-call synthetic-cart
experiment, with no retries, fallback, paid escalation, extra calls, automatic plan
approval or POM generation. This is recorded permission, **not an issued grant**.
It has not been consumed. The user explicitly requires stopping if any mandatory
precondition remains unverified.

[Machine-readable observation](operation-preflight-20261108.json) records the checks,
exact document hashes and zero-effect result. It supplements the original packet;
the earlier independent review/account records are not rewritten as new evidence.

Verified locally:

- Original M0 draft/source and stored baseline agree. Exact saved request, policy,
  public-price record, disclosure, tokenizer/framing assets and evidence, input proof
  and independent-review report agree with their recorded digests.
- Exact body remains 5185 bytes; proposed input bound remains 3287. No retry or
  provider fallback is enabled by the fixed existing path.
- Groq's [public model page](https://console.groq.com/docs/model/openai/gpt-oss-20b)
  returned HTTP 200 and still lists the selected model. This does not authenticate
  the account's plan, model access or remaining quota.
- The latest explicit approval of the experiment as documented is recorded as
  acceptance of its synthetic-only disclosure/retention terms; no ZDR claim is made.

Mandatory conditions still unverified:

1. `ATS_GROQ_FIRST_CALL_KEY` is **absent from the ATS process environment**. The
   check iterated variable names only; it fetched, displayed and persisted no value.
   No credential was read from Models_Apis.md, provisioned or resolved elsewhere.
2. Actual account status/access has not been authenticated. The earlier Free-tier
   statement remains an operator attestation, not an independently verified account
   state. No account session or account-verification API was available to this check.
3. [The recorded independent review](SECURITY_REVIEW.md) is a separate Codex security
   review. No human sign-off is recorded. Do not call that record a human audit or
   silently claim that a human-specific requirement is satisfied.

**Result:** the exact baseline remains pending. Model requests, commands, grants,
states and receipts remain empty. No baseline approval, live allocation, grant,
credential-value lookup or inference send occurred. There are no generated scenarios
or real latency/usage/quality/billing measurements to report. No POM work was started.

Resolve the private-handle/account verification and required sign-off conditions
before entering the already conditionally approved operation. Do not create another
subsystem, fabricate account/review evidence, change the approved bytes or request
another generic permission instead of satisfying the actual conditions. The first
request remains unspent; any materially changed scope needs a new exact review.
