# Actual API execution attempt: blocked before setup

**No real end-to-end run completed. All six API tests are not run.**

Run `022f8ec1-34f1-448a-9dde-6c786aa4defa`; approved packet `sha256:47c9ba4672f2dc9118f3a80736ba07d3fea66aa83953990ba4e696e77a080d7e`.
Package `sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd`; M0/M1/M2-R approval sequences 1/1/2 remain effective.

The single-use claim was consumed. Setup stopped in 359.0 ms with `API_DOCKER_OPERATION_FAILED`.
Docker returned `Error response from daemon: get ats-api-022f8ec1-34f-data: no such volume`.
The preflight helper matched only capitalized `No such`, so expected absence was misclassified as failure.
Read-only reproduction confirmed the cause. This is an ATS preflight defect, not a RealWorld application failure.

Zero containers, volumes, accounts, articles or application HTTP requests were created by this attempt.
The target and worker names and proposed dataset volume remain absent. No dataset was observed.
There are no actual response/status/actor/resource assertions or worker CPU/memory samples.
No native Playwright report exists; actual selected M3 reconciliation was not reached.
The original durable blocked JSON and worker receipt are retained without rewriting them.

| Test ID | Criterion ID | Actual outcome |
| --- | --- | --- |
| 1dc38de9-7ed5-59b7-9cd8-ec774576903f | 03f871eb-a016-5ccd-981f-5d89d1fbdd1d | not_run |
| 223694f0-c879-5232-886e-3aa8e1451656 | e69a906f-9f8e-59d6-a0ac-da7e34d39bac | not_run |
| 3fd75246-9ca6-5812-ad44-d19666e9262e | 382a758e-2699-58db-a63b-20bd85495a81 | not_run |
| 58efe63c-ebc9-52d4-b6fd-442c96e62c72 | e1fbfac3-4d23-5b35-950a-f12cd36501e0 | not_run |
| 98c633cb-55c0-554b-b224-d0a97e545aed | b4baa717-bcd2-5eb9-9682-1065dc14125e | not_run |
| afbd4570-0a50-5f01-b5ce-1a9287bc3eac | e1fbfac3-4d23-5b35-950a-f12cd36501e0 | not_run |

| Criterion | Status | Original expected outcome |
| --- | --- | --- |
| 03f871eb-a016-5ccd-981f-5d89d1fbdd1d | not_run | HTTP 201; returned title, description and body equal submitted values, author is A, and slug is a nonempty string used as returned, without guessing its format. |
| 260d2679-6b64-5fef-8a8f-bc14a5c6e9b2 | HOLD | The article page displays the submitted title and body; the URL identifies the returned article. |
| 382a758e-2699-58db-a63b-20bd85495a81 | not_run | Deletion returns HTTP 204; subsequent retrieval returns HTTP 404 with errors.article[0] reporting not found. |
| 6196f4eb-8afe-5a22-8f79-239ea10f9db3 | deferred | HTTP 422; errors.title[0] reports a blank title. |
| 63d1e9ec-009b-592e-91e5-066db6e452cb | deferred | HTTP 401; errors.token[0] reports missing authentication. |
| b4baa717-bcd2-5eb9-9682-1065dc14125e | not_run | HTTP 403; errors.article[0] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test. |
| d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2 | HOLD | Edit Article and Delete Article controls are not visible in B context. |
| e1fbfac3-4d23-5b35-950a-f12cd36501e0 | not_run | Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username. |
| e69a906f-9f8e-59d6-a0ac-da7e34d39bac | not_run | HTTP 403; errors.article[0] reports forbidden. The article must retain its original body; this retained-state check is an ATS safety invariant to review, not an explicit assertion in the upstream update-denial test. |

The five API criteria have no execution evidence. Two manual/UI criteria remain HOLD; two unselected criteria remain deferred.
The controlled qualification reports remain separate: six fixture passes do not establish RealWorld behavior.

The preflight correction now accepts exact container/object/volume absence only for the inspected identity.
Access errors, missing daemon/pipe errors and another resource identity still fail closed.
Three new regressions reproduced the original lowercase-volume error and foreign-resource false acceptance.
After correction, 72 focused checks passed; read-only daemon checks confirmed all three names absent.
No corrected execution was attempted. The consumed packet binds the original source bytes and cannot authorize changed code.

Next single action: prepare and approve one fresh execution packet for the corrected preflight, retaining this attempt.
Existing M0/M1/M2-R approvals and approved package bytes need no new decision. No second execution is authorized here.

Evidence: [original blocked report](actual-report.json), [original host receipt](actual-worker-receipt.json),
[exact diagnosis](blocked-diagnosis.json), [full scope inventory](actual-inventory.json), [no-send replay](actual-replay.json),
[postflight tests](postflight-verification.json), [preservation](preservation-after.json), [explicit approval](operator-authorization.json).
