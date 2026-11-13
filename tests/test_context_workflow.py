import copy,json,socket,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import httpx

from app.adapters.context_sources import profile_inputs
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.model_routing import RoutedModelEffects,command_id
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.generation_contracts import GenerationError
from app.product_contracts import ProductError
from app.lifecycle_contracts import UsageV1
from context_support import request_for,uid,reviewed_task
from test_model_effects import expiry
from test_model_routing import routing_policy,route_budget
from native_model_support import review_evidence
from model_effect_boundary_support import budget as qualification_budget
from provider_proposal_support import envelope

ROOT=Path(__file__).resolve().parents[1]


class ContextWorkflowTests(unittest.TestCase):
    def setup_profile(self,profile,keys):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        draft,expectations=profile_inputs(profile);draft['project_id']=uid(profile+'/integration')
        source=proposal_bytes(dict(provenance='Controlled fixture copy of public pinned inputs',profile=profile))
        for s in draft['sources']:
            if s['kind']=='document':s['content_digest']=proposal_digest(source)
        self.workspace=ProductWorkspace.initialize(self.root/'project','Offline context fixture reviewer',draft['project_id'])
        self.flow=ProductWorkflow(self.workspace)
        (self.root/'source.json').write_bytes(source)
        self.flow.import_requirements(str(self.root/'source.json'),self.write('draft.json',draft))
        status=self.flow.status()
        self.flow.review('baseline',dict(schema_version=1,project_id=draft['project_id'],subject_digest=status['baseline_digest'],
            decision='approve',reason='Isolated synthetic fixture approval only',expected_sequence=status['baseline_review']['project_sequence'],request_id=str(uuid4())))
        self.snapshot=self.workspace.snapshot(self.flow.status()['baseline_digest'])
        ids={c['case_key']:c['criterion_id'] for c in expectations['cases']}
        self.req,self.docs=request_for(self.snapshot,profile,[ids[k] for k in keys])
        self.service=RoutedModelEffects.initialize(self.workspace,qualification_budget(),deployment=dict(schema_version=2,profile='routing_fixture_v1'))
        self.policy=routing_policy();self.policy.update(chain=['primary'],deployments=self.policy['deployments'][:1],max_attempts=1)
        self.rid=str(uuid4());self.calls=0;self.sent=[]

    def write(self,name,data):
        p=self.root/name;p.write_bytes(proposal_bytes(data));return str(p)

    def prepare(self,grounding=None,rules=None):
        if self.req.schema_version==1:
            self.req,self.docs=reviewed_task(self.workspace,self.req)
        return self.flow.prepare_scenario_context(self.write('context-request.json',self.req),policy_path=self.write('routing-policy.json',self.policy),route_id=self.rid,
            grounding_path=self.write('grounding.json',grounding) if grounding else None,rules_path=self.write('evaluation-rules.json',rules) if rules else None)

    def grant(self):
        context=self.service.operator_context();self.service.authorize_route(self.rid,route_budget(self.rid,calls=1),review_evidence(),context)
        attempt=self.service.inspect(command_id(self.rid,'attempt:0'))
        self.service.grant_attempt(self.rid,0,str(uuid4()),attempt['request']['disclosure_digest'],review_evidence(),context)

    def proposal(self):
        selected=set(self.req.selected_criterion_ids)
        return dict(schema_version=1,scenarios=[dict(criterion_id=c.criterion_id,scenario_key='context_'+str(i),title=c.action,
            preconditions=list(c.preconditions),steps=[c.action+' Expected: '+c.expected_outcome],criterion_expected_outcome=c.expected_outcome)
            for i,c in enumerate(self.snapshot.criteria) if c.criterion_id in selected],
            dispositions=[dict(criterion_id=c.criterion_id,status='planned' if c.criterion_id in selected else 'unplanned',
                reason=None if c.criterion_id in selected else 'Explicitly outside context task scope') for c in self.snapshot.criteria])

    def run_response(self,value):
        raw=proposal_bytes(envelope(value,model='alpha-20261112'))
        fixture=dict(schema_version=1,deployments=[dict(deployment_id='primary',availability='available',response_text=raw.decode())])
        # Observe exact fake transport requests without changing its response semantics.
        from app.core import routing_fixtures
        original=routing_fixtures.fixtures
        def observed(data):
            transports,availability=original(data)
            def handler(request):
                self.calls+=1;self.sent.append(json.loads(request.content));return httpx.Response(200,content=raw)
            return {'primary':httpx.MockTransport(handler)},availability
        with patch.object(routing_fixtures,'fixtures',side_effect=observed),patch.object(socket.socket,'connect',side_effect=AssertionError('NO_NETWORK')):
            result=self.flow.simulate_routed_scenarios(self.rid,self.write('response-script.json',fixture))
        return result,raw

    def test_both_domains_use_existing_v2_and_graph_pending_m1_review(self):
        for profile,key in [('realworld-article-v1','auth'),('vikunja-task-v1','identity')]:
            with self.subTest(profile=profile):
                self.setup_profile(profile,[key]);self.prepare();self.grant()
                result,raw=self.run_response(self.proposal())
                self.assertEqual('CANDIDATE_REQUIRES_HUMAN_REVIEW',result['routing']['result']['outcome'])
                self.assertEqual('plan_review_required',result['stage']);self.assertEqual(1,self.calls)
                state=result['routing']['attempts'][0]['state']
                self.assertEqual(raw,self.workspace.get(state['usage']['response_digest']))
                self.assertEqual(10000,state['held']['cost_microunits'])
                self.assertFalse(result['plan_review']['plan_review_effective'])
                self.assertIn('context',json.loads(self.sent[0]['messages'][1]['content']))
                assessment=result['routing']['context_assessments'][0]['assessment']
                self.assertFalse(assessment['approval_issued']);self.assertEqual(self.req.task_id,assessment['task_id'])

    def test_fresh_process_replay_and_resumed_graph_send_zero_requests(self):
        self.setup_profile('vikunja-task-v1',['identity']);self.prepare();self.grant();self.run_response(self.proposal())
        code='''import json,socket,sys
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.model_routing import RoutedModelEffects
def denied(*a,**k):raise AssertionError('REPLAY_SEND')
socket.socket.connect=denied
from app.core.routing_adapters import ControlledChatAdapter
ControlledChatAdapter.simulate=denied
w=ProductWorkspace(sys.argv[1]);s=RoutedModelEffects(w);r=s.run_route(sys.argv[2],{}, {},s.operator_context())
assert r['result']['outcome']=='CANDIDATE_REQUIRES_HUMAN_REVIEW'
assert ProductWorkflow(w).resume()['stage']=='plan_review_required'
print(json.dumps({'sends':0,'outcome':r['result']['outcome']}))'''
        p=subprocess.run([sys.executable,'-B','-c',code,str(self.workspace.root),self.rid],cwd=ROOT,capture_output=True,text=True,timeout=30)
        self.assertEqual(0,p.returncode,p.stderr);self.assertEqual(0,json.loads(p.stdout)['sends']);self.assertEqual(1,self.calls)

    def test_bad_oracle_is_preserved_rejected_recorded_and_never_retried(self):
        self.setup_profile('vikunja-task-v1',['authorization']);self.prepare();self.grant()
        value=self.proposal();value['scenarios'][0]['criterion_expected_outcome']='HTTP 200; unrelated member can rename the task'
        result,raw=self.run_response(value)
        self.assertEqual('INFERENCE_OUTPUT_REJECTED',result['routing']['result']['outcome']);self.assertEqual(1,self.calls)
        state=result['routing']['attempts'][0]['state'];self.assertEqual('failed',state['status'])
        self.assertEqual(raw,self.workspace.get(state['usage']['response_digest']))
        self.assertEqual('rejected',result['routing']['context_assessments'][0]['assessment']['kind'])
        self.assertIsNone(self.flow.status().get('plan_digest'))

    def test_tiny_budget_wrong_model_and_disclosure_cannot_prepare_attempt(self):
        self.setup_profile('vikunja-task-v1',['identity'])
        for change in ({'model_id':'foreign-model'},{'input_tokens':100}):
            original=self.req
            self.req=self.req.model_copy(update={'models':tuple(m.model_copy(update=change) for m in self.req.models)})
            with self.assertRaises((GenerationError,ProductError)):self.prepare()
            self.req=original
        self.req=self.req.model_copy(update={'allowed_data_classes':('internal',)})
        with self.assertRaises(GenerationError):self.prepare()
        self.assertEqual(0,self.calls)

    def test_cli_assembly_exports_an_inert_manifest(self):
        self.setup_profile('vikunja-task-v1',['identity'])
        self.req,self.docs=reviewed_task(self.workspace,self.req)
        request=self.write('request.json',self.req);output=self.root/'manifest.json'
        p=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(self.workspace.root),
            'assemble-scenario-context','--request',request,'--output',str(output)],cwd=ROOT,capture_output=True,text=True,timeout=30)
        self.assertEqual(0,p.returncode,p.stderr)
        m=json.loads(output.read_text());self.assertFalse(m['approval_issued']);self.assertEqual('ready',m['status'])

    def test_revoked_m0_and_corrupt_context_deny_before_dispatch(self):
        self.setup_profile('vikunja-task-v1',['identity']);prepared=self.prepare();self.grant()
        digest=prepared['route']['context_bundle_digest']
        path=self.workspace.path(digest[7:]+'.json');raw=path.read_bytes();path.write_bytes(raw+b' ')
        with self.assertRaises(ProductError):self.run_response(self.proposal())
        self.assertEqual(0,self.calls)
        path.write_bytes(raw)
        status=self.flow.status()
        self.flow.review('baseline',dict(schema_version=1,project_id=self.snapshot.project_id,subject_digest=self.snapshot.digest,
            decision='revoke',reason='Fixture revocation before dispatch',expected_sequence=status['baseline_review']['project_sequence'],request_id=str(uuid4())))
        result,_=self.run_response(self.proposal())
        self.assertEqual('MODEL_BASELINE_AUTHORITY_CHANGED',result['routing']['result']['outcome'])
        self.assertIsNone(result['routing']['result']['candidate_request_id'])
        self.assertEqual(0,self.calls)

    def test_separately_granted_messages_fallback_uses_the_same_manifest(self):
        from app.core.routing_adapters import Availability
        self.setup_profile('vikunja-task-v1',['identity'])
        self.policy=routing_policy()
        second=self.req.models[0].model_copy(update={'deployment_id':'fallback','provider_id':'fixture-beta','model_id':'beta-20261112'})
        self.req=self.req.model_copy(update={'models':(*self.req.models,second)})
        prepared=self.prepare();context=self.service.operator_context()
        self.service.authorize_route(self.rid,route_budget(self.rid,calls=2),review_evidence(),context)
        for i in (0,1):
            attempt=self.service.inspect(command_id(self.rid,'attempt:'+str(i)))
            self.service.grant_attempt(self.rid,i,str(uuid4()),attempt['request']['disclosure_digest'],review_evidence(),context)
        raw=proposal_bytes(dict(request_id='context-beta',engine='beta-20261112',stop_reason='end_turn',
            content=[dict(type='text',text=proposal_bytes(self.proposal()).decode())],usage=dict(input_tokens=140,output_tokens=54)))
        def fallback(request):
            self.calls+=1;wire=json.loads(request.content)
            self.assertIn('context',json.loads(wire['input']));self.assertNotIn('messages',wire)
            return httpx.Response(200,content=raw)
        with patch.object(socket.socket,'connect',side_effect=AssertionError('NO_NETWORK')):
            result=self.service.run_route(self.rid,{'fallback':httpx.MockTransport(fallback)},{'primary':Availability('unavailable')},context)
        self.assertEqual(1,self.calls);self.assertEqual('CANDIDATE_REQUIRES_HUMAN_REVIEW',result['result']['outcome'])
        self.assertEqual(prepared['route']['context_bundle_digest'],result['route']['context_bundle_digest'])

    def test_existing_intent_compiler_and_independent_evaluation_are_reused(self):
        self.setup_profile('realworld-article-v1',['auth','create','deny-delete','deny-update','owner-delete','render','ui-ownership'])
        grounding=json.loads((ROOT/'docs/realworld/scenario-intent-20261110/grounding.json').read_text())
        grounding.update(project_id=self.snapshot.project_id,baseline_digest=self.snapshot.digest)
        grounding['selection'].update(project_id=self.snapshot.project_id,baseline_digest=self.snapshot.digest,baseline_approval_sequence=1)
        self.req=self.req.model_copy(update={'models':tuple(m.model_copy(update={'input_tokens':30768,'framing_reserve':12500}) for m in self.req.models)})
        self.policy['capabilities']['input_tokens']=30768
        rules=dict(schema_version=1,baseline_digest=self.snapshot.digest,provenance='Independent fixture literal triage only',
            behaviors=[dict(behavior_id='token-reference',criterion_id=self.req.selected_criterion_ids[0],description='Existing compiled fixture has explicit mechanism text',all_groups=[['operation']])],unsupported_literals=[])
        private=copy.deepcopy(grounding)
        private['sanitized_observations'].append('token=PRIVATE_OPAQUE_TOKEN_SENTINEL')
        with self.assertRaises(GenerationError) as denied:self.prepare(private,rules)
        self.assertEqual('CONTEXT_SECRET_DENIED',denied.exception.code)
        self.assertEqual(0,self.calls)
        self.prepare(grounding,rules);self.grant()
        value=json.loads((ROOT/'docs/realworld/scenario-intent-20261110/operator-example.json').read_text())
        result,_=self.run_response(value)
        self.assertEqual('CANDIDATE_REQUIRES_HUMAN_REVIEW',result['routing']['result']['outcome'])
        a=result['routing']['context_assessments'][0]['assessment'];self.assertEqual('intent_compiled',a['kind'])
        self.assertIn('behaviors',a['evaluation']);self.assertFalse(a['evaluation']['criterion_pass_claimed'])
        self.assertNotIn('Independent fixture literal triage',json.dumps(self.sent))

    def test_historical_rejected_intent_remains_rejected(self):
        from app.core.scenario_intent import compile_intent
        self.setup_profile('realworld-article-v1',['auth'])
        g=json.loads((ROOT/'docs/realworld/scenario-intent-20261110/grounding.json').read_text())
        g.update(project_id=self.snapshot.project_id,baseline_digest=self.snapshot.digest)
        g['selection'].update(project_id=self.snapshot.project_id,baseline_digest=self.snapshot.digest,baseline_approval_sequence=1)
        raw=(ROOT/'docs/realworld/scenario-intent-20261110/actual-proposal.json').read_bytes()
        with self.assertRaises(GenerationError):compile_intent(json.loads(raw),self.snapshot,g)
        self.assertEqual(raw,(ROOT/'docs/realworld/scenario-intent-20261110/actual-proposal.json').read_bytes())
