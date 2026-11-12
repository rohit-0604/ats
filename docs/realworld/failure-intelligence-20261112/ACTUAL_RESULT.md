# Actual failure-intelligence batch: completed

**ATS distinguished the three controlled causes and validated one unchanged-oracle repair.**

Batch `13b526fc-e20e-464e-b23f-1969c9d9674e`; approved packet `sha256:a1ebf24ce4593d42c3737b29990c1c9270125563ad9ad041484d8936b2921b90`.
Exactly33actual application requests,0uncertain sends,0retries; 132.875seconds.

| Controlled arm | Original failure / independent evidence | Actual diagnosis | Next action |
| --- | --- | --- | --- |
| Correct-build control | B DELETE403 and survival GET200; correct actor/resource | No failure observed | Retain as the contemporaneous independent control |
| Seeded application defect | Same intended B DELETE returned204 and survival GET404; exact ownership-guard delta was loaded; correct control403/200 | application_defect, confirmed_scoped | Preserve defect evidence; do not repair the test or change403/200 |
| Broken automation | Deliberately wrong resource returned404; canonical control on the same correct build returned403/200 | automation_defect, confirmed_scoped | Review the minimal resource-suffix repair and its validation |
| Unavailable environment | Actual host metadata showed the new target never started; worker received target_not_running;0application HTTP | environment_failure, confirmed_scoped | Correct environment in a separately authorized attempt; no application bug or oracle change inferred |
| Repaired-probe sensitivity | Same reviewed repaired package failed403/200 assertions on a fresh guard-disabled target:204/404 | application_defect, confirmed_scoped | Preserve the failure; repair did not hide the seeded defect |

All three primary labels matched the independent pre-execution manifest;0false application attributions and0abstentions in this tiny corpus.
This is scoped controlled evidence, not a general accuracy estimate or independent human adjudication.

The automation repair changes only `resource_suffix` from `-ats-missing` to an empty string.
Criterion/test IDs, oracle digest and403 / contains-forbidden /200 / returned-slug checks are unchanged.
The exact experimental repaired package was reviewed under this packet. It passed on the correct build and
failed on the fresh defective build. No original M2 package, requirement or application code was automatically repaired.
The proposal remains separate from any production M2-R promotion; there is no unrestricted recursive self-healing.

All ten new containers are verified nonrunning. Four started targets exited2after explicit bounded stops;
the intentionally unstarted target remains nonrunning with exit0, and all five workers exited0after protocol completion.
Worker exit0 does not mean intentionally failed assertions passed; failed predicates remain in the JSON evidence.
Each container used the approved pinned image, network-none/no published ports, read-only code/root,1CPU/1GiB/128processes,
dropped capabilities and disabled logs. All five volumes are retained; four old preserved containers remain stopped.

| Final observed dataset | Users | Articles |
| --- | --- | --- |
| control | 2 | 1 |
| application | 2 | 0 |
| automation | 2 | 1 |
| repair_sensitivity | 2 | 0 |

The environment dataset was not initialized because its target never started. No owner-cleanup DELETE or volume deletion occurred.
Fresh-process inspection with Docker and process calls disabled returned the exact stored result and report digest;0new requests.
The one batch grant is consumed. No further trial, retry, inference, dependency install, commit, push or deployment is authorized.

Historical M0/M1/M2-R decisions1/1/2, the six-pass RealWorld baseline,288prior public evidence files and4ledgers/holds remain unchanged.
Original coverage remains five API criteria passed, two manual/UI HOLD and two unselected deferred; all19 broader owners survive.
Original M3 inner untrusted_import is retained; the actual diagnostic-worker origin/local host references are separate.
Production trusted-ingestion, remote attestation/independent signing/ACL guarantees and FIT-03 remain explicit gaps.
Historical640-test/two-failure evidence and the separate legacy F01 unsafe-repair behavior remain open.

Next acceptance: independently reviewed/held-out cases for additional automation mechanisms, mixed causes,
requirement mismatch and nondeterminism, with original assertions and separately approved effects. No automatic promotion or retry.

[Full batch JSON](actual/report.json), [case reports and raw custody inventory](actual-custody.json),
[actual repair proposal](actual/repair-proposal.json), [linked validation receipt](repair-validation-receipt.json), [good-build validation](actual/repair-good-build-validation.json),
[defect sensitivity](actual/repair-defect-sensitivity.json), [actual summary](actual-summary.json),
[read-only containment verification](resource-state-after.json), [no-send replay](actual-replay.json),
[original pre-execution manifest](ground-truth.json), [explicit authorization](operator-authorization.json),
[preservation](preservation-after.json).
