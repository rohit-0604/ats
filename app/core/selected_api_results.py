"""Versioned selected API M3 ingress and operator report, with exact native IDs."""
from __future__ import annotations
import html
import json
import re
from app.baseline_contracts import BaselineSnapshotV1,parse_json,validate_model
from app.selected_plan_contracts import parse_plan,SelectedPlanV1
from app.selected_artifact_contracts import parse_package,SelectedApiPackageV1
from app.core.selected_artifact_policy import validate_references
from app.core.result_reconciliation import _reconcile_inventory
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.result_contracts import AttemptContextV1,ResultBindingV1,ObservationBatchV1,ResultError,canonical_result_bytes


def decode_native_report(raw):
    """Bounded native JSON; ANSI SGR is accepted only in diagnostic leaf strings.

    Original bytes and diagnostic values are retained. No output text is executed;
    rendering escapes its context. Legacy M3's decoder remains unchanged.
    """
    from app.selected_artifact_contracts import _document
    try:value=_document(raw)
    except Exception as exc:raise ResultError(getattr(exc,'code','INVALID_INPUT')) from None
    count=0
    def walk(value,path=''):
        nonlocal count
        count+=1
        if count>100000:raise ResultError('LIMIT_EXCEEDED')
        if isinstance(value,dict):
            for key,item in value.items():walk(key);walk(item,path+'/'+key)
        elif isinstance(value,(list,tuple)):
            for n,item in enumerate(value):walk(item,path+'/'+str(n))
        elif isinstance(value,str):
            if len(value)>16384:raise ResultError('LIMIT_EXCEEDED')
            check=value
            if re.search(r'/(?:errors/\d+|error)/(?:message|stack|snippet)$',path):check=re.sub(r'\x1b\[[0-9;]*m','',check)
            if any(ord(c)<32 and c not in '\n\r\t' or 0xD800<=ord(c)<=0xDFFF for c in check):raise ResultError('INVALID_INPUT')
    walk(value)
    return value


def host_transcript_issues(receipt,reconciled,counts,request_ceiling):
    """Shared mechanical pass-support checks; application oracles stay in adapters."""
    calls=receipt.get('calls',[]);issues=[]
    if [c.get('ordinal') for c in calls]!=list(range(1,len(calls)+1)) or len(calls)>request_ceiling:
        issues.append('HOST_TRANSCRIPT_INTEGRITY')
    for pair in reconciled.pairs:
        if pair.final_outcome=='passed':
            observed=[c for c in calls if c.get('scenario_id')==pair.scenario_id]
            if len(observed)!=counts[pair.scenario_id] or not all(c.get('checks') and all(k.get('passed') is True for k in c['checks']) for c in observed):
                issues.append('RUNNER_PASS_WITHOUT_HOST_SUPPORT:'+pair.test_id)
    return issues


def profile_host_issues(receipt,reconciled,counts,package):
    """V3 host support is checked against reviewed configuration, never its own claim."""
    from app.profile_execution_contracts import ProfileExecutionPacketV3
    from app.core.profile_api_runtime import target_for
    from app.artifact_contracts import decode_payload
    from app.core.generation_proposal import proposal_digest
    from app.result_contracts import ResultError
    try:
        packet=ProfileExecutionPacketV3.model_validate(receipt.get('environment',{}))
        environment=json.loads(next(decode_payload(p.content_base64) for p in package.payloads if p.path=='data/environment.proposed.json'))
        profile,target=target_for(environment['application_profile_id'])
    except Exception:raise ResultError('AUTHORITY_MISMATCH') from None
    if (environment.get('schema_version')!=3 or (packet.application_profile_id,packet.application_profile_digest,packet.origin,
            packet.package_digest,packet.run_id,packet.attempt_id)!=(environment['application_profile_id'],environment['application_profile_digest'],
            environment['origin'],package.digest,receipt['run_id'],receipt['attempt_id'])
            or packet.target_configuration_digest!=proposal_digest(proposal_bytes(target))
            or packet.request_ceiling!=sum(counts.values())):
        raise ResultError('AUTHORITY_MISMATCH')
    issues=host_transcript_issues(receipt,reconciled,counts,sum(counts.values()));calls=receipt.get('calls',[])
    if receipt.get('attempted_requests')!=len(calls) or receipt.get('uncertain_requests'):
        if 'HOST_TRANSCRIPT_INTEGRITY' not in issues:issues.insert(0,'HOST_TRANSCRIPT_INTEGRITY')
    if all(p.final_outcome=='passed' for p in reconciled.pairs):
        initial=receipt.get('initial_dataset') or {};final=receipt.get('final_dataset') or {}
        expected_initial={t.name:t.initial_count for t in target.tables};expected_final={t.name:t.final_count for t in target.tables}
        valid=(len(calls)==sum(counts.values()) and initial.get('integrity')=='ok' and final.get('integrity')=='ok'
            and initial.get('table_counts')==expected_initial and final.get('table_counts')==expected_final
            and receipt.get('dataset_quality')=='quiescent_after_runner_report')
        for table in target.tables:
            before=initial.get('ids',{}).get(table.name);after=final.get('ids',{}).get(table.name)
            if (not isinstance(before,list) or not isinstance(after,list) or len(before)!=table.initial_count or len(after)!=table.final_count
                    or table.initial_count==table.final_count and before!=after):valid=False
        if not valid:issues.append('FINAL_DATASET_CONFLICT')
    return issues


def reconcile_selected_api(baseline_raw,plan_raw,package_raw,runner_raw,receipt):
    baseline=validate_model(BaselineSnapshotV1,parse_json(baseline_raw))
    plan=parse_plan(plan_raw);package=parse_package(package_raw)
    if not isinstance(plan,SelectedPlanV1) or not isinstance(package,SelectedApiPackageV1):
        raise ResultError('UNSUPPORTED_PROFILE')
    validate_references(package,plan,baseline)
    if (receipt.get('package_digest'),receipt.get('plan_digest'),receipt.get('baseline_digest'),receipt.get('selection_digest'))!=(
        package.digest,plan.digest,baseline.digest,package.qualification.selection_digest):
        raise ResultError('AUTHORITY_MISMATCH')
    native=decode_native_report(runner_raw)
    projects=native['config']['projects']
    if len(projects)!=1 or projects[0]['name']!='api' or projects[0]['retries']!=0 or projects[0]['repeatEach']!=1:
        raise ResultError('UNSUPPORTED_PROFILE')
    if native['config'].get('rootDir')!='/work/package/specs' or projects[0].get('testDir')!='/work/package/specs':
        raise ResultError('AUTHORITY_MISMATCH')
    if any(not t.spec_path.startswith('specs/') for t in package.manifest.tests):raise ResultError('UNSUPPORTED_PROFILE')
    context=AttemptContextV1(schema_version=1,project_id=plan.project_id,run_id=receipt['run_id'],
        attempt_id=receipt['attempt_id'],baseline_digest=baseline.digest,plan_digest=plan.digest,package_digest=package.digest)
    binding=ResultBindingV1(schema_version=1,context=context,context_digest=proposal_digest(canonical_result_bytes(context)),
        adapter_id='playwright-test-json-1.58.2-v1',runner_version='1.58.2',raw_report_digest=proposal_digest(runner_raw),
        configuration_bindings=[dict(configuration_key='api',runner_project_id=projects[0]['id'],runner_project_name='api')],
        execution_shape=dict(repeat_each=1,shard=None,selection='full_package',dependency_projects=False))
    termination=receipt['termination']
    termination_raw=proposal_bytes(termination)
    termination_digest=proposal_digest(termination_raw)
    batch=ObservationBatchV1(schema_version=1,binding=binding,provenance='untrusted_import',
        termination=dict(schema_version=1,status=termination['status'],exit_code=termination['exit_code'],
            evidence=dict(schema_version=1,document_digest=termination_digest,pointer='')),observations=[],runner_issues=[])
    # Runner claims remain untrusted in the unchanged V1 accounting contract.
    # The new report separately retains the actual host-observed worker receipt.
    reconciled=_reconcile_inventory(baseline,plan,package,canonical_result_bytes(batch),runner_raw,{termination_digest:termination_raw},
        native_paths={t.test_id:t.spec_path.removeprefix('specs/') for t in package.manifest.tests},decode_document=decode_native_report)
    transcript_issues=[]
    if receipt.get('source') in ('owned_realworld_worker','owned_vikunja_worker','owned_profile_api_worker'):
        from app.core.scenario_intent import resolve_design_evidence
        evidence=resolve_design_evidence(plan.design,baseline)
        counts={next(s.scenario_id for s in plan.scenarios if s.scenario_key==scenario.scenario_key):len(scenario.steps)
            for scenario in evidence.proposal.scenarios if scenario.evidence=='api'}
        if receipt['source']=='owned_realworld_worker':
            from app.adapters.realworld_results import host_issues
        elif receipt['source']=='owned_vikunja_worker':
            from app.adapters.vikunja_results import host_issues
        if receipt['source']=='owned_profile_api_worker':transcript_issues=profile_host_issues(receipt,reconciled,counts,package)
        else:transcript_issues=host_issues(receipt,reconciled,counts)
    rows=[]
    tests={t.test_id:t for t in package.manifest.tests}
    for pair in reconciled.pairs:
        rows.append(dict(test_id=pair.test_id,scenario_id=pair.scenario_id,criterion_id=pair.criterion_id,
            configuration=pair.configuration_key,outcome=pair.final_outcome if pair.state=='resolved' else
                'not_run' if pair.state=='missing' else 'unknown',state=pair.state,
            expected_outcome=next(c.expected_outcome for c in baseline.criteria if c.criterion_id==pair.criterion_id),
            assertion_ranges=[a.model_dump(mode='json') for a in tests[pair.test_id].assertions]))
    criteria=[]
    evidence_eligible=not reconciled.discrepancies and not reconciled.runner_issues and not transcript_issues and termination['status']=='completed'
    selections={c.criterion_id:c for c in plan.selection.criteria}
    for criterion in baseline.criteria:
        selected=selections[criterion.criterion_id]
        matching=[r for r in rows if r['criterion_id']==criterion.criterion_id]
        outcomes=[r['outcome'] for r in matching]
        if selected.scope=='unselected':status='deferred'
        elif selected.handling=='manual':status='HOLD'
        elif outcomes and all(o=='passed' for o in outcomes) and evidence_eligible:status='passed'
        elif any(o in ('failed','timed_out','error') for o in outcomes):status='failed'
        elif outcomes and all(o=='skipped' for o in outcomes):status='skipped'
        elif outcomes and all(o=='not_run' for o in outcomes):status='not_run'
        else:status='unknown'
        criteria.append(dict(criterion_id=criterion.criterion_id,requirement_id=criterion.requirement_id,
            status=status,expected_outcome=criterion.expected_outcome,test_ids=[r['test_id'] for r in matching],
            rationale=selected.rationale))
    return dict(schema_version=1,profile='selected-api-m3-report-v1',run_id=receipt['run_id'],
        baseline_digest=baseline.digest,plan_digest=plan.digest,selection_digest=package.qualification.selection_digest,
        package_digest=package.digest,worker_evidence=receipt,runner_report_digest=proposal_digest(runner_raw),
        tests=rows,criteria=criteria,reconciliation=reconciled.model_dump(mode='json'),evidence_eligible=evidence_eligible,
        host_transcript_issues=transcript_issues,
        source=receipt['source'],defect_classification='Unadjudicated observations; failed assertions do not establish application defects.',
        independent_assertion_audit=False,execution_authorized=False)


def render_report(report):
    def safe(value):
        text=html.escape(str(value)).replace('|','&#124;').replace('\n',' ')
        for char in ('\\','[',']','`','*','_','~','#'):text=text.replace(char,'\\'+char)
        return text
    lines=['# ATS API execution report','',f"Run: `{report['run_id']}`",'',
        f"Package: `{report['package_digest']}`",'',f"Evidence source: {safe(report['source'])}",'',
        report['defect_classification'],'','| Test ID | Criterion ID | Outcome |','| --- | --- | --- |']
    lines += [f"| {r['test_id']} | {r['criterion_id']} | {safe(r['outcome'])} |" for r in report['tests']]
    lines += ['','| Criterion | Status | Approved expected outcome |','| --- | --- | --- |']
    lines += [f"| {r['criterion_id']} | {safe(r['status'])} | {safe(r['expected_outcome'])} |" for r in report['criteria']]
    receipt=report['worker_evidence']
    lines += ['','## Host-observed API evidence','','| Call | Actor | Operation | Status | Expected / observed checks |','| --- | --- | --- | --- | --- |']
    for call in receipt.get('calls',[]):
        checks='; '.join(f"{c.get('path','status')}: {safe(c['expected'])} / {safe(c['observed'])} ({'pass' if c['passed'] else 'fail'})" for c in call['checks'])
        lines.append(f"| {call['ordinal']} | {safe(call['actor'])} | {safe(call['method']+' '+call['path'])} | {call['status']} | {checks} |")
    lines += ['','## Environment and limits','',
        f"Host operation duration: {safe(receipt.get('elapsed_ms','not measured'))} ms. Per-call transport timings include Docker/IPC overhead.",
        f"Worker measurements: {safe(json.dumps(receipt.get('worker_measurements',{})))}",
        f"Host resource samples: {safe(json.dumps(receipt.get('resource_samples',[])))}",
        f"Dataset observation quality: {safe(receipt.get('dataset_quality','controlled fixture'))}",
        '','Scoped Docker process/network/filesystem qualification; no complete sandbox, independent code audit or production qualification is claimed.',
        '','Original evidence: [worker receipt](worker-receipt.json), [native Playwright report](playwright.json), [full M3 report](report.json).',
        '','All identities, assertion ranges, sanitized responses, environment/build and approval tokens remain in the immutable JSON evidence.','']
    return '\n'.join(lines).encode('utf-8')
