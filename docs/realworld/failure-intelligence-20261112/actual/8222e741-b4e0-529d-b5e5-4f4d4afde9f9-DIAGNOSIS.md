# ATS evidence-grounded diagnosis

Outcome: diagnosed

Original operation: Target availability before business assertions
Original failure: target_not_running
Criterion: `b4baa717-bcd2-5eb9-9682-1065dc14125e`; oracle `sha256:08adc0c84d35b305e3fa8834a6138e520a92480ea6df5e478fd437e9656b5f8d`
Unchanged expectation: HTTP 403; errors.article[0] reports forbidden. The article must remain retrievable; this survival check is an ATS safety invariant to review, not an explicit assertion in the upstream article-delete-denial test.
Build: `sha256:ae924df3e8846fbf975c0bf82e0a1bb2b089f52a6e9c93dc0f1557f10c69086d`; artifact `sha256:9ce03492ae5345e126b915166383c21f3bbb7957ce71b6c33c780ebccc28cf9d`

| Check | Expected | Observed | Passed |
| --- | --- | --- | --- |

| Classification | State | Evidence / reasoning |
| --- | --- | --- |
| environment_failure | confirmed_scoped | Host infrastructure witness shows the operation could not reach a running target; no application assertion was observed. |

Uncertainty:
- Local host references are not remote attestation or production trusted-ingestion qualification.
- Unobserved state, additional causes and broader application behavior remain outside this evidence.

The immutable JSON retains exact comparison observations, evidence digests, hypotheses and alternatives. No oracle or artifact is changed by diagnosis.
