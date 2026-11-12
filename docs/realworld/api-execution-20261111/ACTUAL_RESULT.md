# First genuine RealWorld API test run: completed

**Six tests passed against the actual isolated application; selected M3 reconciled the genuine evidence.**

Run `d55a1a1f-38fa-4ef1-932c-3213149b6bbe`; packet `sha256:fb1b1ef1fd84df62c81d2587f4eba73773299b9f7380c0f5b3cee8bfd921ac38`.
Package `sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd`; approvals M0/M1/M2-R1/1/2 unchanged.

| Scenario | Test ID | Actual result |
| --- | --- | --- |
| create_bound_article | 1dc38de9-7ed5-59b7-9cd8-ec774576903f | passed |
| deny_update_retain_body | 223694f0-c879-5232-886e-3aa8e1451656 | passed |
| owner_cleanup_and_absence | 3fd75246-9ca6-5812-ad44-d19666e9262e | passed |
| authenticate_b | 58efe63c-ebc9-52d4-b6fd-442c96e62c72 | passed |
| deny_delete_article_survives | 98c633cb-55c0-554b-b224-d0a97e545aed | passed |
| authenticate_a | afbd4570-0a50-5f01-b5ce-1a9287bc3eac | passed |

6passed,0failed,0skipped,0not-run; no retries, flaky results or uncertain requests.
Exactly13application HTTP requests:2registrations and11approved functional requests.
A/B independently returned200login/current-user identities; A creation201; B delete403 then read200;
B update403 then read200 with original body; A deletion204 then read404/not found.
Original assertions, returned slug, actor sessions and expected values were retained.
Host operation 94.281s; native runner 53.292s; worker 72.236s.
These timings include startup/transport overhead and are one local trial, not a product benchmark.

M3 matched allsix exact test IDs and allnine criteria, with0discrepancies/runner issues/host transcript issues.
Five API criteria passed; two manual/UI criteria remain HOLD and two unselected criteria remain deferred.
Inner M3 V1 provenance remains untrusted_import; the separately bound host receipts support this scoped run.
No independent source audit, production qualification or model-quality result is claimed. FIT-03 remains OPEN.

The target and worker used network-none, no published ports, read-only root/code, dropped capabilities,
disabled logging and1CPU/1GiB/128process limits. Exact IDs/mounts/run labels were rechecked read-only.
Worker exit0; target exit2 after the explicit bounded stop. Both are verified nonrunning.
The final readonly dataset observation has2users and0articles/comments/tags; SQLite integrity is ok.
The fresh volume is retained. Both old targets remain stopped; prior evidence, approvals and model ledgers are unchanged.
No post-run application requests were made. Fresh-process replay with Docker/process calls disabled returned the same durable result.
The original preflight-blocked attempt and its consumed authority remain unchanged; the new grant is now consumed.

No blocker remains for this bounded API execution/reconciliation objective. Broader UI/manual/deferred,
FIT-03 and historical640-test/two-failure obligations remain open. No further execution, inference,
installation, commit, push or deployment is authorized by this completed attempt.

Next step toward diagnosis/safe repair: controlled known application-defect, broken-automation and
environment-failure trials under a separately authorized packet, retaining oracles and independent repair verification.
This successful baseline supplies the known-good observation; it does not establish defect-detection quality.

[Operator report](run/REPORT.md), [full selected M3 JSON](run/report.json), [native Playwright JSON](run/playwright.json),
[host receipt](run/worker-receipt.json), [containment/final state](resource-state-after.json),
[no-send replay](actual-replay.json), [immutable byte inventory](immutable-evidence.json),
[summary](execution-summary.json), [preservation](preservation-after.json), [explicit approval](operator-authorization.json).
