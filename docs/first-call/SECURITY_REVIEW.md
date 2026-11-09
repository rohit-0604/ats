# Independent scoped Codex security review

2026-11-08. Reviewer: separate read-only Codex agent `first_call_security_review`,
selected under the user's explicit delegation. This is an independent agent review,
not a human audit, ASVS certification or full-system security qualification.

**Verdict: suitable for one separately authorized scenario demonstration. No
reproduced application-code blocker found. No send permission is supplied.**

Scope: C38 `6a12a3e3ca559fe51b61d27be4636b917b1aa1f1` relative to
`558ced62cb76e462cda456f6e1aadbe316ec70f9`, its six affected application files,
relevant tests and the exact first-call packet. Review was read-only, without network,
credential access, Models_Apis.md, source edits, authority issuance or sends.

The reviewer checked exact request/grant/expiry binding, original-launch capability
consumption and replay fencing in `model_effects.py` at 852/897/931/1005. Credential
resolution follows a consumed capability; TLS/proxy/retry/logging gates precede it
in `groq_proposal_transport.py` at 82/93/115/274. Pre-custody containment and late/
uncertain accounting remain enforced (transport at 48/235; model effects at 522).
The prepared baseline is pending and requests/grants/receipts are empty.

Independently recomputed exact wire/disclosure hashes:

- Wire: `95b8b6bf63b888e9821b5964f2498c3764eb339b83218759b82d4df585e760ab`, 5185 bytes.
- Disclosure: `bec61d15ff0a7277927cfb78053b7a00da5651422dbaf4be948bf4e7e44332fb`.
- Genuine tokenizer: content counts `[162, 1077]`, exact round-trip, matching pins
  and complete proposed input proof, bound **3287**.

The reviewer accepts **2048 overhead versus 74 in the pinned upstream reference**
as a defensible conservative allowance for this exact two-message/no-tools experiment.
It is not measured Groq usage or proof of unpublished backend serialization. Retain
overrun/unknown accounting and do not generalize provider qualification to other inputs.

Successful command from the repository root:

```powershell
@'
import sys,unittest
sys.path.insert(0,'tests')
methods=['test_no_live_authority_or_key_read_from_fixture_assets','test_no_key_lookup_on_denial_expiry_cancel_or_replay','test_fixture_authority_never_unlocks_real_send_or_real_resolver','test_authority_is_singleton_no_budget_reset_or_domain_promotion','test_token_asset_change_between_prepare_and_launch_denies_lookup','test_native_client_ignores_proxies_and_tracing_and_uses_verified_tls','test_client_logging_with_provider_controlled_text_denies_before_key_lookup','test_two_processes_cannot_reserve_same_one_call_grant_twice']
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_native_model_effect.NativeEffects.'+name for name in methods])
result=unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(not result.wasSuccessful())
'@ | .venv/Scripts/python.exe -B -
```

**8 tests in 14.797 s, OK**, zero failures/errors/skips. Initial invocations used
incorrect interpreter/module paths from `tests/`; the root invocation passed without
source or assertion changes. A separate inline proof read the packet, wire, policy,
disclosure, pins and input proof plus the bound workspace's tokenizer/framing. It
recomputed `PinnedGroqInputBound.bound`, canonical disclosure/hash, direct tokenizer
counts and lossless decoding while socket connections and the fixed key lookup were
patched to raise. No proof script/result file was produced by the reviewer.

Remaining operator decisions: approve the exact baseline/disclosure, accept stated
privacy/framing uncertainty and terminal quota-denial behavior, authorize secure
credential-handle configuration and explicitly authorize single-call issuance/grant/send.
The Free-tier attestation does not confirm remaining quota or ZDR. No approval is
inferred from this report, a provenance tag, a configured key or a model response.
