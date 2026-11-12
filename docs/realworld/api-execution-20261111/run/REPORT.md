# ATS RealWorld API execution report

Run: `d55a1a1f-38fa-4ef1-932c-3213149b6bbe`

Package: `sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd`

Evidence source: owned\_realworld\_worker

Unadjudicated observations; failed assertions do not establish application defects.

| Test ID | Criterion ID | Outcome |
| --- | --- | --- |
| 1dc38de9-7ed5-59b7-9cd8-ec774576903f | 03f871eb-a016-5ccd-981f-5d89d1fbdd1d | passed |
| 223694f0-c879-5232-886e-3aa8e1451656 | e69a906f-9f8e-59d6-a0ac-da7e34d39bac | passed |
| 3fd75246-9ca6-5812-ad44-d19666e9262e | 382a758e-2699-58db-a63b-20bd85495a81 | passed |
| 58efe63c-ebc9-52d4-b6fd-442c96e62c72 | e1fbfac3-4d23-5b35-950a-f12cd36501e0 | passed |
| 98c633cb-55c0-554b-b224-d0a97e545aed | b4baa717-bcd2-5eb9-9682-1065dc14125e | passed |
| afbd4570-0a50-5f01-b5ce-1a9287bc3eac | e1fbfac3-4d23-5b35-950a-f12cd36501e0 | passed |

| Criterion | Status | Approved expected outcome |
| --- | --- | --- |
| 03f871eb-a016-5ccd-981f-5d89d1fbdd1d | passed | HTTP 201; returned title, description and body equal submitted values, author is A, and slug is a nonempty string used as returned, without guessing its format. |
| 260d2679-6b64-5fef-8a8f-bc14a5c6e9b2 | HOLD | The article page displays the submitted title and body; the URL identifies the returned article. |
| 382a758e-2699-58db-a63b-20bd85495a81 | passed | Deletion returns HTTP 204; subsequent retrieval returns HTTP 404 with errors.article\[0\] reporting not found. |
| 6196f4eb-8afe-5a22-8f79-239ea10f9db3 | deferred | HTTP 422; errors.title\[0\] reports a blank title. |
| 63d1e9ec-009b-592e-91e5-066db6e452cb | deferred | HTTP 401; errors.token\[0\] reports missing authentication. |
| b4baa717-bcd2-5eb9-9682-1065dc14125e | passed | HTTP 403; errors.article\[0\] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test. |
| d3ceb4e9-e3f5-5367-9755-a3b622e6c2c2 | HOLD | Edit Article and Delete Article controls are not visible in B context. |
| e1fbfac3-4d23-5b35-950a-f12cd36501e0 | passed | Login returns HTTP 200 and a nonempty session token; current-user returns HTTP 200 with the corresponding username. |
| e69a906f-9f8e-59d6-a0ac-da7e34d39bac | passed | HTTP 403; errors.article\[0\] reports forbidden. The article must retain its original body; this retained-state check is an ATS safety invariant to review, not an explicit assertion in the upstream update-denial test. |

## Host-observed API evidence

| Call | Actor | Operation | Status | Expected / observed checks |
| --- | --- | --- | --- | --- |
| 1 | synthetic\_provisioning | POST /api/users | 201 |  |
| 2 | synthetic\_provisioning | POST /api/users | 201 |  |
| 3 | a | POST /api/users/login | 200 | status: 200 / 200 (pass); user.token: True / True (pass) |
| 4 | a | GET /api/user | 200 | status: 200 / 200 (pass); user.username: ats\_d55a1a1f-38f\_a / ats\_d55a1a1f-38f\_a (pass) |
| 5 | b | POST /api/users/login | 200 | status: 200 / 200 (pass); user.token: True / True (pass) |
| 6 | b | GET /api/user | 200 | status: 200 / 200 (pass); user.username: ats\_d55a1a1f-38f\_b / ats\_d55a1a1f-38f\_b (pass) |
| 7 | a | POST /api/articles | 201 | status: 201 / 201 (pass); article.title: ATS API d55a1a1f-38fa-4ef1-932c-3213149b6bbe / ATS API d55a1a1f-38fa-4ef1-932c-3213149b6bbe (pass); article.description: Disposable approved API run / Disposable approved API run (pass); article.body: Synthetic body d55a1a1f-38fa-4ef1-932c-3213149b6bbe / Synthetic body d55a1a1f-38fa-4ef1-932c-3213149b6bbe (pass); article.author.username: ats\_d55a1a1f-38f\_a / ats\_d55a1a1f-38f\_a (pass); article.slug: True / True (pass) |
| 8 | b | DELETE /api/articles/ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b | 403 | status: 403 / 403 (pass); errors.article[0]: forbidden / forbidden (pass) |
| 9 | b | GET /api/articles/ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b | 200 | status: 200 / 200 (pass); article.slug: ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b / ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b (pass) |
| 10 | b | PUT /api/articles/ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b | 403 | status: 403 / 403 (pass); errors.article[0]: forbidden / forbidden (pass) |
| 11 | b | GET /api/articles/ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b | 200 | status: 200 / 200 (pass); article.body: Synthetic body d55a1a1f-38fa-4ef1-932c-3213149b6bbe / Synthetic body d55a1a1f-38fa-4ef1-932c-3213149b6bbe (pass) |
| 12 | a | DELETE /api/articles/ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b | 204 | status: 204 / 204 (pass) |
| 13 | a | GET /api/articles/ATS-API-d55a1a1f-38fa-4ef1-932c-3213149b6bbe-9c48c89b | 404 | status: 404 / 404 (pass); errors.article[0]: not found / not found (pass) |

## Environment and limits

Host operation duration: 94281.0 ms. Per-call transport timings include Docker/IPC overhead.
Worker measurements: {&quot;elapsed\_ms&quot;: 72236, &quot;stdout\_bytes&quot;: 627, &quot;stderr\_bytes&quot;: 0, &quot;node\_version&quot;: &quot;v22.23.4&quot;}
Host resource samples: \[{&quot;source&quot;: &quot;host\_docker\_stats\_single\_sample&quot;, &quot;BlockIO&quot;: &quot;0B / 0B&quot;, &quot;CPUPerc&quot;: &quot;0.02%&quot;, &quot;Container&quot;: &quot;f95553cba46cd9bd7fd48fd60d4d2ae7910c9aa7bfd6291e5a01b0bdc4b5501d&quot;, &quot;ID&quot;: &quot;f95553cba46c&quot;, &quot;MemPerc&quot;: &quot;25.09%&quot;, &quot;MemUsage&quot;: &quot;257MiB / 1GiB&quot;, &quot;Name&quot;: &quot;ats-api-d55a1a1f-38f-worker&quot;, &quot;NetIO&quot;: &quot;0B / 0B&quot;, &quot;PIDs&quot;: &quot;31&quot;}, {&quot;source&quot;: &quot;host\_docker\_stats\_single\_sample&quot;, &quot;BlockIO&quot;: &quot;0B / 0B&quot;, &quot;CPUPerc&quot;: &quot;0.00%&quot;, &quot;Container&quot;: &quot;ab37aec85454ae1d5fc449eab4ad15345c2f3744b14496afc2ae3f93be631712&quot;, &quot;ID&quot;: &quot;ab37aec85454&quot;, &quot;MemPerc&quot;: &quot;10.82%&quot;, &quot;MemUsage&quot;: &quot;110.8MiB / 1GiB&quot;, &quot;Name&quot;: &quot;ats-api-d55a1a1f-38f-target&quot;, &quot;NetIO&quot;: &quot;0B / 0B&quot;, &quot;PIDs&quot;: &quot;12&quot;}\]
Dataset observation quality: quiescent\_after\_runner\_report

Scoped Docker process/network/filesystem qualification; no complete sandbox, independent code audit or production qualification is claimed.

Original evidence: [worker receipt](worker-receipt.json), [native Playwright report](playwright.json), [full M3 report](report.json).

All identities, assertion ranges, sanitized responses, environment/build and approval tokens remain in the immutable JSON evidence.
