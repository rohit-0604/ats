"""Small reviewed local fixtures. No labels or application knowledge in product code."""
import copy,json
from pathlib import Path
from uuid import uuid4
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.task_context import TaskContextService
from app.task_context_contracts import AnalysisRequestV1,ContextRequestV2
from test_model_effects import expiry

ROOT=Path(__file__).resolve().parents[1]
DEVELOPMENT_SOURCE={
    'description':['Purpose: coordinate reviewed work.','Actor editor is a staff-member.','Actor editor can submit work.',
        'Actor guest cannot submit work.','Entity work uses integer identifiers.','Entity work belongs to project.',
        'Workflow publish requires review.','Workflow review requires submit.','State draft transitions to reviewed.',
        'Invariant: work must retain owner.','Integration notifier uses outbound-event.'],
    'openapi':'3.0.0','paths':{'/work':{'post':{'operationId':'submit-work'}}},
    'components':{'schemas':{'work':{'type':'object'}}}}


def atom(kind,subject,predicate,obj,negative=False):return dict(kind=kind,subject=subject,predicate=predicate,object=obj,negative=negative)


def policy_for(source=None):
    return dict(schema_version=1,provenance='Independent operator-authored development obligations; not model output',obligations=[
        dict(obligation_id='actor',atom=atom('actor','editor','role','staff-member'),epistemic='explicit',supporting_quotes=['Actor editor is a staff-member.'],conflicting_quotes=[]),
        dict(obligation_id='deny',atom=atom('permission','guest','may','submit work',True),epistemic='explicit',supporting_quotes=['Actor guest cannot submit work.'],conflicting_quotes=[]),
        dict(obligation_id='dependency',atom=atom('workflow','publish','requires','submit'),epistemic='inferred',supporting_quotes=['Workflow publish requires review.','Workflow review requires submit.'],conflicting_quotes=[]),
    ])


def make_task(folder,source=None,policy=None,application='development-work',review=True,models=None):
    folder=Path(folder);source=copy.deepcopy(source or DEVELOPMENT_SOURCE);raw=proposal_bytes(source)
    project=str(uuid4());criterion=str(uuid4());evidence=str(uuid4());requirement=str(uuid4())
    reference='fixture://'+application+'/reviewed-source';excerpt=next(iter(source))
    draft=dict(schema_version=1,project_id=project,parent_digest=None,
        requirements=[dict(requirement_id=requirement,title='Review application understanding',description='Analyze only the explicitly reviewed source; no target execution.',source_ids=[evidence],dependency_ids=[],legacy=None)],
        criteria=[dict(criterion_id=criterion,requirement_id=requirement,preconditions=[],action='Prepare a non-authorizing domain understanding proposal.',
            expected_outcome='Source-backed claims remain proposals pending human adjudication.',origin='human_authored',clarity='specified',unresolved_reason=None,
            automation_support='supported',support_reason=None,source_ids=[evidence])],
        sources=[dict(evidence_id=evidence,kind='document',reference=reference,content_digest=proposal_digest(raw),excerpt=excerpt)])
    workspace=ProductWorkspace.initialize(folder/'project','Explicit local domain fixture reviewer',project);flow=ProductWorkflow(workspace)
    write=lambda name,value:write_json(folder/name,value)
    (folder/'source.json').write_bytes(raw);flow.import_requirements(str(folder/'source.json'),write('baseline.json',draft))
    status=flow.status();flow.review('baseline',dict(schema_version=1,project_id=project,subject_digest=status['baseline_digest'],decision='approve',
        reason='Approve independent temporary fixture only',expected_sequence=0,request_id=str(uuid4())))
    request=AnalysisRequestV1(schema_version=1,task_id=str(uuid4()),task_type='application_analysis',
        subject=dict(project_id=project,application_id=application,environment_id='offline-fixture',tenant_id='fixture',actor_ids=['editor','guest'],resource_ids=['work']),
        baseline_digest=status['baseline_digest'],selected_criterion_ids=[criterion],source_pins=[],exact_source_ids=[],required_source_ids=[],verified_evidence_digests=[],
        allowed_data_classes=['public_synthetic'],as_of='2026-11-13T00:00:00.000000Z',max_age_seconds=86400,chunk_bytes=4096,
        models=models or [dict(provider_id='fixture-alpha',model_id='alpha-20261112',deployment_id='primary',context_tokens=32768,input_tokens=28000,output_tokens=2000,framing_reserve=2048)])
    document=dict(schema_version=1,source_id='reviewed-local-source',subject=request.subject.model_dump(mode='json'),revision='fixture-v1',source_digest=proposal_digest(raw),
        projection_inputs={},reference=reference,selector='/',representation='source_text',kind='document',classification='public_synthetic',
        observed_at=request.as_of,criterion_ids=[criterion],dependencies=[],verification_digest=None,text=raw.decode())
    service=TaskContextService(workspace);policy=policy or policy_for()
    sources=[dict(document=document,baseline_source_ids=[evidence])]
    prepared=service.prepare_analysis(request,sources,policy)
    bound=None
    if review:
        reviewed=service.review(prepared['binding'],prepared['binding_digest'],str(uuid4()),1,expiry(),
            'Explicit task, evidence, disclosure and independent assessment inventory review',workspace.reviews.local_context())
        bound=ContextRequestV2.model_validate(reviewed['request'])
    return dict(workspace=workspace,flow=flow,tasks=service,request=bound,template=request,prepared=prepared,source=source,sources=sources,policy=policy,write=write)


def write_json(path,value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    Path(path).write_bytes(proposal_bytes(value));return str(path)
