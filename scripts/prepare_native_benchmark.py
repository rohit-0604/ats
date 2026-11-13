"""Prepare a single-ledger public benchmark under the explicitly delegated authorization.

No inference or credential reads. All source/M0/task reviews use existing genuine
local operator mechanisms; labels are same-author, not independent human attestations.
"""
import argparse,copy,json,sys,hashlib
from pathlib import Path
from uuid import uuid4
from datetime import datetime,timedelta,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.native_routing import NativeRoutedEffects
from app.core.task_context import TaskContextService
from app.task_context_contracts import AnalysisRequestV1,ContextRequestV2
from app.context_contracts import ContextRequestV1
from app.native_routing_contracts import ExperimentBudget,NativeRegistry
from app.adapters.context_sources import profile_inputs
from domain_support import atom,write_json
from context_support import request_for,reviewed_task

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);parser.add_argument('--registry',required=True);parser.add_argument('--authorization-source',required=True)
    parser.add_argument('--public-tokenizer',required=True);parser.add_argument('--public-framing',required=True);args=parser.parse_args()
    out=(ROOT/args.output).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('Fresh output under tmp required')
    out.mkdir(parents=True);registry=NativeRegistry.model_validate_json(Path(args.registry).read_bytes())
    source_request=Path(args.authorization_source).read_bytes()
    # Exact authorization source is private local custody, never prompt content.
    text=source_request.decode('utf-8-sig')
    if 'Maximum 16 actual provider inference requests' not in text or 'No paid requests, ever.' not in text:raise SystemExit('Expected explicit experimental authorization required')
    project=str(uuid4());draft,_=profile_inputs('realworld-article-v1');draft=copy.deepcopy(draft);draft['project_id']=project
    material=(ROOT/'examples/realworld/article-ownership/source-pack.json').read_bytes();materials={proposal_digest(material):material.decode()}
    corpus_path=ROOT/'tests/fixtures/domain/public-snipeit-v1.json';corpus=json.loads(corpus_path.read_text())
    assert hashlib.sha256(corpus_path.read_bytes()).hexdigest()=='e7e9b7e6272362bbe599bd1ee9816e8c47a57e45e70e20dfe834d8d0d30c5d2e'
    snipe=next(c for c in corpus['cases'] if c['case_id']=='requestable-permission')
    vik=json.loads((ROOT/'examples/applications/vikunja/provenance.json').read_text());facts=vik['facts']
    vik_source=dict(provenance=dict(revision=vik['revision'],sources=[s for s in vik['sources'] if s['path'] in ('pkg/models/tasks_rights.go','pkg/models/project_rights.go','pkg/web/handler/update.go')]),
        domain=facts['domain'],task_authorization=facts['task_authorization'],forbidden_http_status=facts['forbidden_http_status'],forbidden_body=facts['forbidden_body'])
    def rule(key,kind,subject,predicate,obj,quote,negative=False):return dict(obligation_id=key,atom=atom(kind,subject,predicate,obj,negative),epistemic='explicit',supporting_quotes=[quote],conflicting_quotes=[])
    vik_labels=[rule('rights','workflow','task-update','requires','project write rights',facts['task_authorization']),
        rule('deny','permission','unrelated non-shared user','may','update tasks',facts['task_authorization'],True),
        rule('identifier','identifier','task','identifier','numeric',facts['domain']),
        dict(obligation_id='retention-unknown',atom=atom('unknown','application','data_retention','unknown'),epistemic='unknown',supporting_quotes=[],conflicting_quotes=[])]
    cases=[dict(case_id='snipeit-requestable',application='snipeit-public-benchmark',task='domain_analysis',source=snipe['source'],labels=snipe['labels'],label_provenance=corpus['label_provenance']),
        dict(case_id='vikunja-rights',application='vikunja-public-benchmark',task='domain_analysis',source=vik_source,labels=vik_labels,
            label_provenance='Same-author model-assisted expectations from previously pinned public source extraction; not unseen or independent human ground truth')]
    for case in cases:
        raw=proposal_bytes(case['source']);reference='fixture://public-multimodel/'+case['case_id'];sid=str(uuid4());rid=str(uuid4());criterion=str(uuid4())
        case.update(source_id=sid,criterion_id=criterion,reference=reference);materials[proposal_digest(raw)]=raw.decode()
        draft['sources'].append(dict(evidence_id=sid,kind='document',reference=reference,content_digest=proposal_digest(raw),excerpt=next(iter(case['source']))))
        draft['requirements'].append(dict(requirement_id=rid,title='Public '+case['case_id']+' analysis',description='Analyze only this exact public source; outputs remain advisory.',source_ids=[sid],dependency_ids=[],legacy=None))
        draft['criteria'].append(dict(criterion_id=criterion,requirement_id=rid,preconditions=[],action='Propose source-grounded application understanding with exact witnesses.',
            expected_outcome='Facts, inferences, contradictions and unknowns remain separately assessed proposals, without business or execution authority.',origin='human_authored',clarity='specified',unresolved_reason=None,automation_support='supported',support_reason=None,source_ids=[sid]))
    workspace=ProductWorkspace.initialize(out/'project','Delegated local operator for approved public-only multi-model experiment',project);flow=ProductWorkflow(workspace)
    write_json(out/'source-bundle.json',dict(schema_version=1,format='ats_public_evidence_bundle_v1',materials=materials));write_json(out/'baseline.draft.json',draft)
    flow.import_requirements(str(out/'source-bundle.json'),str(out/'baseline.draft.json'));status=flow.status()
    flow.review('baseline',dict(schema_version=1,project_id=project,subject_digest=status['baseline_digest'],decision='approve',reason='Explicit user delegated bounded public benchmark only; original requirements/oracles unchanged',expected_sequence=0,request_id=str(uuid4())))
    stamp=datetime.now(timezone.utc);expires=(stamp+timedelta(hours=3)).strftime('%Y-%m-%dT%H:%M:%S.%fZ');observed=stamp.strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    models=[dict(provider_id=p.provider_id,model_id=p.model_id,deployment_id=p.deployment_id,context_tokens=32768,input_tokens=28000,output_tokens=p.output_tokens,framing_reserve=p.framing_reserve) for p in registry.deployments]
    tasks=TaskContextService(workspace);requests=[]
    for case in cases:
        req=AnalysisRequestV1(schema_version=1,task_id=str(uuid4()),task_type='application_analysis',subject=dict(project_id=project,application_id=case['application'],environment_id='public-qualification',tenant_id='local-operator',actor_ids=['a','b'],resource_ids=['public-resource']),
            baseline_digest=status['baseline_digest'],selected_criterion_ids=[case['criterion_id']],source_pins=[],exact_source_ids=[],required_source_ids=[],verified_evidence_digests=[],allowed_data_classes=['public_synthetic'],as_of=observed,max_age_seconds=86400,chunk_bytes=4096,models=models)
        raw=proposal_bytes(case['source']);document=dict(schema_version=1,source_id=case['case_id'],subject=req.subject.model_dump(mode='json'),revision='public-pinned-v1',source_digest=proposal_digest(raw),projection_inputs={},reference=case['reference'],selector='/',representation='source_text',kind='document',classification='public_synthetic',observed_at=observed,criterion_ids=[case['criterion_id']],dependencies=[],verification_digest=None,text=raw.decode())
        policy=dict(schema_version=1,provenance=case['label_provenance'],obligations=case['labels']);prepared=tasks.prepare_analysis(req,[dict(document=document,baseline_source_ids=[case['source_id']])],policy)
        reviewed=tasks.review(prepared['binding'],prepared['binding_digest'],str(uuid4()),prepared['baseline_project_sequence'],expires,'Delegate only exact public source/task/disclosure within the user experiment; independent labels remain same-author',workspace.reviews.local_context())
        path=out/(case['case_id']+'-request.json');write_json(path,reviewed['request']);requests.append(dict(case_id=case['case_id'],task=case['task'],request=str(path),quality_alternative=True))
        write_json(out/(case['case_id']+'-private-policy.json'),policy)
        if case['case_id']=='snipeit-requestable':
            simple=req.model_copy(update={'task_id':str(uuid4())});prepared_simple=tasks.prepare_analysis(simple,[dict(document=document,baseline_source_ids=[case['source_id']])],policy)
            reviewed_simple=tasks.review(prepared_simple['binding'],prepared_simple['binding_digest'],str(uuid4()),prepared_simple['baseline_project_sequence'],expires,
                'Delegated public-only classification of the same PHP permission excerpt inside the shared envelope',workspace.reviews.local_context())
            simple_path=out/'simple-classification-request.json';write_json(simple_path,reviewed_simple['request'])
            requests.insert(0,dict(case_id='simple-classification',task='classification',request=str(simple_path),quality_alternative=False,preference=registry.deployments[0].deployment_id))
    snapshot=workspace.snapshot(status['baseline_digest']);_,expectations=profile_inputs('realworld-article-v1');criterion=next(c['criterion_id'] for c in expectations['cases'] if c['case_key']=='deny-update')
    req,_=request_for(snapshot,'realworld-article-v1',[criterion]);req=req.model_copy(update={'models':tuple(__import__('app.context_contracts',fromlist=['ContextModelLimitV1']).ContextModelLimitV1.model_validate(m) for m in models)})
    req,_=reviewed_task(workspace,req,expires_at=expires);path=out/'realworld-scenarios-request.json';write_json(path,req)
    rules=dict(schema_version=1,baseline_digest=status['baseline_digest'],provenance='Same-author independent literal inventory from the unchanged public RealWorld criterion; not a human audit',behaviors=[
        dict(behavior_id='denial',criterion_id=criterion,description='B receives forbidden on update',all_groups=[['B','unrelated'],['403','forbidden'],['update','PUT']]),
        dict(behavior_id='retained',criterion_id=criterion,description='Owner re-read proves unchanged resource',all_groups=[['read','GET','retrieve'],['unchanged','original'],['slug','identifier']])],unsupported_literals=['HTTP 200 for B update','grant administrator'])
    rules_path=out/'realworld-private-rules.json';write_json(rules_path,rules);requests.append(dict(case_id='realworld-scenarios',task='scenarios',request=str(path),rules=str(rules_path),quality_alternative=True))
    # Explicit public asset pins, never a historical project/ledger/credential copy.
    for name,source,expected in [('groq-tokenizer.json',args.public_tokenizer,registry.deployments[0].tokenizer_digest),('groq-framing.json',args.public_framing,registry.deployments[0].framing_digest)]:
        raw=Path(source).read_bytes()
        if proposal_digest(raw)!=expected:raise SystemExit('Public token asset mismatch')
        workspace.path(name).write_bytes(raw)
    budget=ExperimentBudget(caps=dict(model_calls=16,input_tokens=96000,output_tokens=24000,runtime_ms=480000,cost_microunits=160000),expires_at=expires)
    service=NativeRoutedEffects.initialize(workspace,budget,deployment=registry)
    auth=dict(schema_version=2,authorization_id=str(uuid4()),source_request_digest=proposal_digest(source_request),registry_digest=service.registry_digest,budget_digest=proposal_digest(proposal_bytes(budget)),expires_at=expires,max_calls=16,max_combined_tokens=120000,domain='live_native_routing')
    service.authorize_experiment(auth,service.operator_context());write_json(out/'authorization.json',auth)
    write_json(out/'benchmark.json',dict(schema_version=1,workspace=str(workspace.root),requests=requests,source_request_digest=proposal_digest(source_request),public_only=True,
        labels='Same-author model-assisted, excluded from model-visible messages; exploratory comparison, not blind independent validation',single_shared_V2_ledger=True))
    print(json.dumps(dict(output=str(out),tasks=len(requests),workspace=str(workspace.root),max_calls=16,max_combined_tokens=120000,paid_spend_authorized=0,provider_inference_calls=0)))

if __name__=='__main__':main()
