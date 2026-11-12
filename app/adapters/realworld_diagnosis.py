"""Local custody validation and durable diagnostic reports above existing M3."""
from __future__ import annotations
import json,re
from uuid import UUID,uuid5
from app.core.api_execution import APIExecution,ROOT
from app.core.baseline_files import read_bounded,write_export
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.scenario_intent import resolve_design_evidence
from app.core.failure_diagnosis import classify_failure,render_diagnosis
from app.diagnosis_contracts import FailureObservationV1
from app.selected_plan_contracts import parse_plan
from app.product_contracts import ProductError

DELETE_TEST='98c633cb-55c0-554b-b224-d0a97e545aed'


def oracle_context(workspace,packet):
    package=APIExecution(workspace).authority(packet)
    test=next(t for t in package.manifest.tests if t.test_id==DELETE_TEST)
    plan=parse_plan(workspace.reviews.export_subject('plan',packet.plan_digest))
    criterion_id=next(s.criterion_id for s in plan.scenarios if s.scenario_id==test.scenario_id)
    baseline=workspace.snapshot(packet.baseline_digest)
    criterion=next(c for c in baseline.criteria if c.criterion_id==criterion_id)
    evidence=resolve_design_evidence(plan.design,baseline)
    scenario_key=next(s.scenario_key for s in plan.scenarios if s.scenario_id==test.scenario_id)
    design=next(s for s in evidence.proposal.scenarios if s.scenario_key==scenario_key)
    if len(design.steps)!=2 or [s.status for s in design.steps]!=[403,200]:raise ProductError('DIAG_UNSUPPORTED_ORACLE')
    if [[(c.path,c.operator,c.value) for c in s.checks] for s in design.steps]!=[[('errors.article[0]','contains','forbidden')],[('article.slug','eq','$article_slug')]]:
        raise ProductError('DIAG_UNSUPPORTED_ORACLE')
    oracle=dict(baseline_digest=baseline.digest,criterion_id=criterion_id,test_id=test.test_id,
        expected_outcome=criterion.expected_outcome,steps=[s.model_dump(mode='json') for s in design.steps])
    return oracle,proposal_digest(proposal_bytes(oracle))


def store_report(workspace,report):
    raw=proposal_bytes(report);digest=proposal_digest(raw);path=workspace.path('diagnosis-'+digest[7:]+'.json')
    if path.exists():
        if read_bounded(path)!=raw:raise ProductError('DIAG_CUSTODY_CHANGED')
    else:write_export(path,raw)
    return dict(diagnosis_digest=digest,report_file=path.name,outcome=report['outcome'],findings=report['findings'])


class DiagnosisService:
    def __init__(self,workspace):self.workspace=workspace

    def load_selected_run(self,digest):
        service=APIExecution(self.workspace);packet=service.packet(digest);package=service.authority(packet)
        result=service.replay(digest)
        if result.get('execution')!='finished':raise ProductError('DIAG_NATIVE_EVIDENCE_UNAVAILABLE')
        report_raw=read_bounded(self.workspace.path(result['report_file']));report=json.loads(report_raw)
        if report.get('profile')!='selected-api-m3-report-v1':raise ProductError('DIAG_UNSUPPORTED_RESULT')
        root=ROOT/'tmp/api-run-20261110'/packet.run_id
        if str(root)!=result['evidence_directory']:raise ProductError('DIAG_CUSTODY_PATH')
        receipt_raw=read_bounded(root/'worker-receipt.json');native=read_bounded(root/'playwright.json')
        receipt=json.loads(receipt_raw)
        claim=json.loads(read_bounded(self.workspace.path('api-claim-'+packet.run_id+'.json')))
        grant=json.loads(read_bounded(self.workspace.path('api-authority-'+packet.run_id+'.json')))
        if (claim['packet_digest']!=digest or grant['packet_digest']!=digest or receipt['packet_digest']!=digest
            or receipt!=report['worker_evidence'] or report['runner_report_digest']!=proposal_digest(native)
            or result.get('run_id')!=packet.run_id or report.get('run_id')!=packet.run_id or receipt.get('run_id')!=packet.run_id
            or receipt.get('attempt_id')!=packet.attempt_id or receipt.get('environment')!=packet.model_dump(mode='json')
            or receipt.get('source')!='owned_realworld_worker' or report.get('source')!='owned_realworld_worker'
            or set(t['test_id'] for t in report['tests'])!=set(t.test_id for t in package.manifest.tests)):
            raise ProductError('DIAG_CUSTODY_MISMATCH')
        for key in ('baseline_digest','plan_digest','package_digest','selection_digest'):
            if report[key]!=getattr(packet,key):raise ProductError('DIAG_SUBJECT_MISMATCH')
        return packet,report,proposal_digest(report_raw),proposal_digest(receipt_raw)

    def diagnose_selected_run(self,digest):
        packet,m3,m3_digest,receipt_digest=self.load_selected_run(digest)
        results=[]
        for test in m3['tests']:
            checks=[];calls=[c for c in m3['worker_evidence']['calls'] if c['scenario_id']==test['scenario_id']]
            for call in calls:
                for c in call['checks']:
                    checks.append(dict(name=c.get('path','status'),operator=c.get('operator','eq'),expected=c['expected'],observed=c['observed'],passed=c['passed']))
            oracle=proposal_digest(proposal_bytes(dict(baseline_digest=packet.baseline_digest,criterion_id=test['criterion_id'],expected_outcome=test['expected_outcome'],assertions=test['assertion_ranges'])))
            observation=FailureObservationV1(schema_version=1,observation_id=str(uuid5(UUID(packet.run_id),test['test_id'])),
                run_id=packet.run_id,project_id=packet.project_id,baseline_digest=packet.baseline_digest,parent_package_digest=packet.package_digest,
                criterion_id=test['criterion_id'],test_id=test['test_id'],oracle_digest=oracle,oracle_text=test['expected_outcome'],
                build_digest=packet.image_digest,environment_digest=proposal_digest(proposal_bytes(packet)),artifact_digest=packet.package_digest,
                fixture_class_digest=proposal_digest(b'actual-selected-realworld-api-v1'),source='recorded_selected_worker',custody='local_host_reference_verified',
                original_failure='' if test['outcome']=='passed' else 'Original M3 outcome: '+test['outcome'],
                operation='; '.join(c['method']+' '+c['path'] for c in calls),requested_resource=calls[-1]['path'] if calls else '',intended_resource=calls[-1]['path'] if calls else '',
                actor_verified=bool(calls) and all(c['session_bound'] or c['method']=='POST' and c['path']=='/api/users/login' for c in calls),
                target_ready=m3['worker_evidence']['termination']['status']=='completed',transport_error=None,
                checks=tuple(checks),evidence=(dict(kind='m3_report',digest=m3_digest,pointer='/tests/'+test['test_id']),dict(kind='host_receipt',digest=receipt_digest,pointer='')))
            report=classify_failure(dict(schema_version=1,observation=observation,controls=[],interventions=[]))
            results.append(store_report(self.workspace,report))
        body=dict(schema_version=1,profile='selected-run-diagnostic-intake-v1',run_id=packet.run_id,packet_digest=digest,
            reports=results,original_coverage=m3['criteria'],new_execution=False,
            provenance=dict(origin='owned-selected-api-worker-v1',inner_m3='untrusted_import',custody='local_host_reference_verified',
                production_trusted_ingestion=False,gap='Host-local files/references are checked; independent identity signatures, remote attestation and production ACL/append-only custody are not qualified.'))
        raw=proposal_bytes(body);key=proposal_digest(raw);path=self.workspace.path('diagnosis-intake-'+key[7:]+'.json')
        if not path.exists():write_export(path,raw)
        elif read_bounded(path)!=raw:raise ProductError('DIAG_CUSTODY_CHANGED')
        return dict(intake_digest=key,run_id=packet.run_id,reports=results,provenance=body['provenance'],new_application_requests=0)

    def inspect(self,digest):
        if not re.fullmatch('sha256:[a-f0-9]{64}',digest):raise ProductError('DIAG_INVALID_DIGEST')
        raw=read_bounded(self.workspace.path('diagnosis-'+digest[7:]+'.json'))
        if proposal_digest(raw)!=digest:raise ProductError('DIAG_CUSTODY_CHANGED')
        return json.loads(raw)
