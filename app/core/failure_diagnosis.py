"""Deterministic causal triage. No model calls, retries, code edits or target effects."""
from __future__ import annotations
import difflib,html,json
from app.diagnosis_contracts import DiagnosisInputV1,DiagnosticProbeV1
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.product_contracts import ProductError


def classify_failure(value):
    request=DiagnosisInputV1.model_validate(value)
    observed=request.observation
    candidates=(observed,*request.controls)
    failures=[o for o in candidates if o.original_failure or o.transport_error or any(not c.passed for c in o.checks)]
    trusted=lambda o:o.custody in ('local_host_reference_verified','fixture_only')
    compatible=lambda o:(o.project_id,o.baseline_digest,o.parent_package_digest,o.criterion_id,o.test_id,o.oracle_digest,o.oracle_text)==(
        observed.project_id,observed.baseline_digest,observed.parent_package_digest,observed.criterion_id,observed.test_id,observed.oracle_digest,observed.oracle_text)
    controls=[o for o in request.controls if compatible(o) and trusted(o)]
    passed=lambda o:bool(o.checks) and all(c.passed for c in o.checks) and not o.transport_error and o.target_ready
    delta=lambda kind:any(d.kind==kind and d.precommitted and d.exact_delta_verified for d in request.interventions)
    findings=[];uncertainty=[]
    def finding(category,reason,ids,state='supported'):
        scope='controlled_offline_fixture' if any(o.source=='controlled_offline_fixture' for o in candidates) else 'owned_controlled_trial'
        findings.append(dict(category=category,state='supported_in_fixture' if scope=='controlled_offline_fixture' and state=='confirmed_scoped' else state,
            reason=reason,observation_ids=ids,evidence_scope=scope))
    if not trusted(observed):
        uncertainty.append('Origin/custody is unverified; supplied source labels cannot establish root cause.')
    else:
        if observed.transport_error and not observed.target_ready and any(e.kind=='infrastructure' for e in observed.evidence):
            finding('environment_failure','Host infrastructure witness shows the operation could not reach a running target; no application assertion was observed.',[observed.observation_id],'confirmed_scoped')
        correct=[o for o in controls if passed(o) and o.actor_verified and o.requested_resource==o.intended_resource]
        if observed.requested_resource!=observed.intended_resource and observed.actor_verified and delta('wrong_resource_suffix'):
            paired=[o for o in correct if (o.build_digest,o.environment_digest,o.fixture_class_digest)==(observed.build_digest,observed.environment_digest,observed.fixture_class_digest)]
            if paired:
                finding('automation_defect','Exact artifact delta changes the resource binding; an independent canonical request passes on the same correct build with the unchanged oracle.',
                    [observed.observation_id,paired[0].observation_id],'confirmed_scoped')
        for failure in [o for o in failures if compatible(o) and trusted(o)]:
            if failure.transport_error or not failure.target_ready or not failure.actor_verified or failure.requested_resource!=failure.intended_resource:continue
            paired=[o for o in correct if o.artifact_digest==failure.artifact_digest and o.build_digest!=failure.build_digest and o.fixture_class_digest==failure.fixture_class_digest]
            witnessed=any(d.kind=='ownership_guard_disabled' and d.precommitted and d.exact_delta_verified
                and d.before_digest==o.build_digest and d.after_digest==failure.build_digest for d in request.interventions for o in paired)
            if paired and witnessed:
                finding('application_defect','Canonical actor/resource request fails on the source-bound seeded build and passes on the paired original build; the precommitted exact guard delta is verified.',
                    [failure.observation_id,paired[0].observation_id],'confirmed_scoped')
            elif paired:
                finding('application_defect','Cross-build discrepancy suggests an application cause, but source/intervention attribution is incomplete.',[failure.observation_id,paired[0].observation_id],'suspected')
        if delta('approved_oracle_revision') and any(e.kind=='approved_baseline' for e in observed.evidence) and failures:
            finding('requirement_mismatch','An independently verified approved oracle revision differs; this report does not modify the original expectation.',[observed.observation_id],'suspected')
        repeats=[o for o in candidates if compatible(o) and trusted(o) and o.target_ready and not o.transport_error
                 and o.actor_verified and o.requested_resource==o.intended_resource and (o.build_digest,o.artifact_digest,o.environment_digest,o.fixture_class_digest)==
                 (observed.build_digest,observed.artifact_digest,observed.environment_digest,observed.fixture_class_digest)]
        if any(passed(o) for o in repeats) and any(o.checks and not all(c.passed for c in o.checks) for o in repeats):
            finding('nondeterministic_result','Existing comparable attempts disagree. This establishes variation, not its root cause; no new attempt is requested.',[o.observation_id for o in repeats],'suspected')
    own_failure=bool(observed.original_failure or observed.transport_error or any(not c.passed for c in observed.checks))
    if own_failure and not findings:
        finding('unknown','The failure is observed, but no sufficient independent causal/control evidence is available.',[observed.observation_id],'insufficient_evidence')
    if not own_failure and not findings:outcome='no_failure_observed'
    elif all(f['category']=='unknown' for f in findings):outcome='abstained'
    else:outcome='diagnosed'
    if any(o.custody=='fixture_only' for o in candidates):uncertainty.append('Controlled offline fixtures qualify rules only; they are not real defect-detection results.')
    uncertainty.extend(['Local host references are not remote attestation or production trusted-ingestion qualification.',
                        'Unobserved state, additional causes and broader application behavior remain outside this evidence.'])
    return dict(schema_version=1,profile='evidence-grounded-diagnosis-v1',outcome=outcome,
        observation=observed.model_dump(mode='json'),controls=[o.model_dump(mode='json') for o in request.controls],
        interventions=[d.model_dump(mode='json') for d in request.interventions],findings=findings,uncertainty=uncertainty,
        alternatives=['Incorrect or incomplete test mechanism','Unavailable or misbound environment','Application behavior or data-state difference','Approved requirement may have changed'],
        production_trust_qualified=False,oracle_changed=False,repair_applied=False,execution_authorized=False)


def repair_proposal(broken,correct,driver_digest):
    before=DiagnosticProbeV1.model_validate(broken);after=DiagnosticProbeV1.model_validate(correct)
    left=before.model_dump(mode='json');right=after.model_dump(mode='json')
    changed=[key for key in left if left[key]!=right[key]]
    if changed!=['resource_suffix'] or before.resource_suffix!='-ats-missing' or after.resource_suffix!='':
        raise ProductError('DIAG_REPAIR_ORACLE_OR_SCOPE_CHANGE')
    raw_before=proposal_bytes(before);raw_after=proposal_bytes(after)
    diff=''.join(difflib.unified_diff(json.dumps(left,sort_keys=True,indent=2).splitlines(keepends=True),
        json.dumps(right,sort_keys=True,indent=2).splitlines(keepends=True),fromfile='broken/probe.json',tofile='proposed/probe.json'))
    return dict(schema_version=1,profile='diagnostic-repair-proposal-v1',status='proposal_only',
        broken_probe_digest=proposal_digest(raw_before),proposed_probe_digest=proposal_digest(raw_after),driver_digest=driver_digest,
        criterion_id=before.criterion_id,test_id=before.test_id,oracle_digest=before.oracle_digest,oracle_preserved=True,
        mechanism='Remove the deliberate wrong-resource suffix; preserve actor and all business assertions.',
        changed_fields=changed,diff=diff,requires_new_exact_package_review=True,validation_evidence=[],automatically_applied=False)


def render_diagnosis(report):
    def safe(v):return html.escape(str(v)).replace('|','&#124;').replace('`','&#96;').replace('\n',' ')
    o=report['observation']
    lines=['# ATS evidence-grounded diagnosis','',f"Outcome: {safe(report['outcome'])}",'',
        f"Original operation: {safe(o['operation'])}",f"Original failure: {safe(o['original_failure'])}",
        f"Criterion: `{o['criterion_id']}`; oracle `{o['oracle_digest']}`",f"Unchanged expectation: {safe(o['oracle_text'])}",
        f"Build: `{o['build_digest']}`; artifact `{o['artifact_digest']}`",'',
        '| Check | Expected | Observed | Passed |','| --- | --- | --- | --- |']
    lines += [f"| {safe(c['name'])} | {safe(c['expected'])} | {safe(c['observed'])} | {c['passed']} |" for c in o['checks']]
    lines += ['','| Classification | State | Evidence / reasoning |','| --- | --- | --- |']
    lines += [f"| {f['category']} | {f['state']} | {safe(f['reason'])} |" for f in report['findings']]
    if not report['findings']:lines.append('| none | no failure observed | No root-cause claim is made for a passing observation |')
    lines += ['','Uncertainty:']+[f'- {safe(u)}' for u in report['uncertainty']]
    lines += ['','The immutable JSON retains exact comparison observations, evidence digests, hypotheses and alternatives. No oracle or artifact is changed by diagnosis.','']
    return '\n'.join(lines).encode('utf-8')
