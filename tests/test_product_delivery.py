"""Product regression and independent synthetic counterexamples; no live effects."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import httpx
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.task_context import TaskContextService
from app.core.context_engineering import assemble_context
from app.context_contracts import ContextRequestV1
from app.core.native_routing import NativeRoutedEffects
from app.native_routing_contracts import NativeRegistry,NativeDeployment,ExperimentBudget
from app.core.native_providers import make_wire,wire_messages
from app.core.groq_proposal_transport import FixtureSecretResolver
from app.core.domain_semantics import canonical_atom,assess_domain_policy,exact_quote_witnesses
from app.generation_contracts import GenerationError
from test_native_routing import profile,envelope
from native_model_support import make_assets
from test_model_effects import expiry
from domain_support import make_task,policy_for
from test_domain_understanding import inferred_candidate

ROOT=Path(__file__).resolve().parents[1]


class SemanticCounterexamples(unittest.TestCase):
    def test_invalid_policy_shapes_fail_as_contract_errors(self):
        from app.domain_semantic_contracts import parse_domain_policy
        from app.plan_contracts import PlanError
        for bad in (None,[],42,'invalid'):
            with self.assertRaises(PlanError):parse_domain_policy(bad)

    def test_literal_decoded_quote_maps_back_to_exact_unicode_source_bytes(self):
        text=json.dumps({'code':'if (actor != owner) { return "forbidden"; }','note':'évidence'},ensure_ascii=True)
        manifest=dict(selected_spans=[dict(source_id='source',start_byte=0,end_byte=len(text.encode()),text=text)])
        quote='return "forbidden";'
        found=exact_quote_witnesses(manifest,'source',quote)
        self.assertEqual('decoded_json_string',found[0]['representation'])
        self.assertEqual('/code',found[0]['selector']);self.assertFalse(found[0]['semantic_approval'])
        raw=text.encode()[found[0]['start_byte']:found[0]['end_byte']]
        self.assertEqual(proposal_digest(raw),found[0]['field_digest'])
        for bad in ('return "allowed";','is permitted to edit'):
            with self.assertRaises(GenerationError):exact_quote_witnesses(manifest,'source',bad)
        with self.assertRaises(GenerationError):exact_quote_witnesses(manifest,'foreign',quote)

    def test_normalization_preserves_actor_polarity_and_invented_privileges(self):
        def atom(subject='member b',obj='edit records',negative=True):
            return dict(kind='permission',subject=subject,predicate='may',object=obj,negative=negative)
        original=canonical_atom(atom())
        self.assertEqual(canonical_atom(dict(atom(),predicate='can')),original)
        for bad in (atom('member a'),atom('member-b'),atom(negative=False),atom(obj='edit records as administrator'),atom(obj='admin_permission')):
            self.assertNotEqual(original,canonical_atom(bad))
        number=dict(kind='identifier',subject='record',predicate='identifier',object='numeric',negative=False)
        self.assertNotEqual(canonical_atom(number),canonical_atom(dict(number,object='integer')))

    def test_opt_in_paraphrase_passes_and_changed_actor_polarity_and_missing_obligation_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            reviewed_policy=policy_for();reviewed_policy.update(schema_version=2,normalization_profile='actor_preserving_terms_v1')
            data=make_task(Path(folder),policy=reviewed_policy);domain=__import__('app.core.domain_understanding',fromlist=['DomainUnderstanding']).DomainUnderstanding(data['workspace'])
            manifest=assemble_context(data['workspace'].baseline,data['request'],data['tasks'].documents(data['request']),workspace=data['workspace'])
            evidence=domain.evidence(manifest);policy=domain.policy(manifest,evidence).model_dump(mode='json')
            policy.update(schema_version=2,normalization_profile='actor_preserving_terms_v1')
            proposal=inferred_candidate(manifest,evidence).model_dump(mode='json')
            report=assess_domain_policy(proposal,evidence,policy)
            self.assertEqual('reviewable',report['status'])
            # An equivalent requirement term is independent of particular app labels.
            candidate=copy.deepcopy(proposal)
            target=next((c for c in candidate['claims'] if c['atom']['predicate']=='requires' and c['epistemic']=='inferred'),None)
            self.assertIsNotNone(target);target['atom']['predicate']='needs'
            self.assertEqual('reviewable',assess_domain_policy(candidate,evidence,policy)['status'])
            strict=copy.deepcopy(policy);strict.pop('normalization_profile');strict['schema_version']=1
            self.assertNotEqual('reviewable',assess_domain_policy(candidate,evidence,strict)['status'])
            result=domain.assess(manifest,evidence,candidate,origin='controlled_ai_response')
            self.assertEqual('reviewable',result['receipt']['evaluation']['status'])
            self.assertEqual(candidate,json.loads(data['workspace'].get(result['proposal_digest'])))
            self.assertTrue(result['receipt']['evaluation']['normalization']['transformations'])
            for field,value in [('subject','foreign actor'),('negative',not target['atom']['negative']),('object','invented administrator permission')]:
                bad=copy.deepcopy(candidate);row=next(c for c in bad['claims'] if c['claim_id']==target['claim_id']);row['atom'][field]=value
                self.assertEqual('rejected',assess_domain_policy(bad,evidence,policy)['status'])
            missing=copy.deepcopy(candidate);missing['claims'].remove(next(c for c in missing['claims'] if c['claim_id']==target['claim_id']))
            self.assertNotEqual('reviewable',assess_domain_policy(missing,evidence,policy)['status'])


class NativeIntentProduct(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.g=json.loads((ROOT/'docs/realworld/scenario-intent-20261110/grounding.json').read_bytes())
        self.value=json.loads((ROOT/'docs/realworld/scenario-intent-20261110/operator-example.json').read_bytes())
        self.w=ProductWorkspace.initialize(self.root/'project','Explicit fixture reviewer',self.g['project_id'])
        self.flow=ProductWorkflow(self.w)
        status=self.flow.import_requirements(str(ROOT/'examples/realworld/article-ownership/source-pack.json'),str(ROOT/'examples/realworld/article-ownership/baseline.draft.json'))
        self.flow.review('baseline',dict(schema_version=1,project_id=status['project_id'],subject_digest=status['baseline_digest'],decision='approve',reason='Fixture input only',expected_sequence=0,request_id=str(uuid4())))
        p=profile();p.update(context_tokens=131072,input_tokens=32768,max_input_bytes=131072,deadline_seconds=3)
        # Synthetic tokenizer used for controlled protocol regression only.
        wire=make_wire(NativeDeployment.model_validate(p),[dict(role='system',content='synthetic alphabet'),dict(role='user',content=proposal_bytes(self.g).decode())])
        pins=make_assets(self.w,wire);p.update(tokenizer_digest=pins['tokenizer_digest'],framing_digest=pins['framing_digest'])
        self.registry=NativeRegistry(deployments=[p])
        request=ContextRequestV1(schema_version=1,task_id=str(uuid4()),task_type='scenario_generation',subject=dict(project_id=status['project_id'],application_id='realworld-article-v1',environment_id='fixture',tenant_id='fixture',actor_ids=['a','b'],resource_ids=['owned-resource']),
            baseline_digest=status['baseline_digest'],selected_criterion_ids=self.g['selected_criterion_ids'],source_pins=[],exact_source_ids=[],required_source_ids=[],verified_evidence_digests=[],allowed_data_classes=['public_synthetic'],as_of='2026-11-13T00:00:00.000000Z',max_age_seconds=2592000,
            models=[dict(provider_id=p['provider_id'],model_id=p['model_id'],deployment_id=p['deployment_id'],context_tokens=131072,input_tokens=120000,output_tokens=4096,framing_reserve=48)])
        tasks=TaskContextService(self.w);pending=tasks.prepare(request)
        reviewed=tasks.review(pending['binding'],pending['binding_digest'],str(uuid4()),pending['baseline_project_sequence'],expiry(1800),'Explicit fixture task',self.w.reviews.local_context())
        from app.task_context_contracts import ContextRequestV2
        self.request=ContextRequestV2.model_validate(reviewed['request'])
        budget=ExperimentBudget(caps=dict(model_calls=2,input_tokens=96000,output_tokens=8000,runtime_ms=60000,cost_microunits=20000),expires_at=expiry(3600))
        self.service=NativeRoutedEffects.initialize(self.w,budget,deployment=self.registry);self.context=self.service.operator_context()
        self.service.authorize_experiment(dict(schema_version=2,authorization_id=str(uuid4()),source_request_digest=proposal_digest(b'SYNTHETIC ONLY'),registry_digest=self.service.registry_digest,budget_digest=proposal_digest(proposal_bytes(budget)),expires_at=expiry(1800),max_calls=2,max_combined_tokens=104000,domain='fixture_native_routing'),self.context)
        with self.flow.session() as (graph,_):self.cursor=self.flow._cursor(graph)

    def run_route(self,value=None):
        self.sent=[];self.resolver=FixtureSecretResolver('SYNTHETIC_INTENT_ONLY')
        def send(request):self.sent.append(request.content);return httpx.Response(200,content=envelope(self.value if value is None else value))
        return self.service.run_task(self.cursor,self.request,'scenarios',self.context,credential_availability={'groq-dev':True},quality_alternative=True,intent_grounding=self.g,
            mocks={'groq-dev':httpx.MockTransport(send)},resolvers={'groq-dev':self.resolver})

    def test_qualified_intent_registers_pending_plan_without_another_call_or_approval(self):
        result=self.run_route();self.assertEqual(1,len(self.sent));self.assertEqual(1,len(result['attempts']))
        attempt=result['attempts'][0];self.assertEqual('candidate',attempt['state']['status'])
        visible=json.loads(wire_messages(self.registry.deployments[0],self.sent[0])[1]['content'])
        manifest=assemble_context(self.w.baseline,self.request,TaskContextService(self.w).documents(self.request),workspace=self.w)
        full=json.loads(manifest.model_visible_context)
        self.assertEqual(full['approved_business'],visible['context']['approved_business'])
        self.assertEqual(self.g['application_facts'],visible['intent_catalog']['facts'])
        self.assertEqual([(r['source_id'],r['document_digest'],r['text']) for r in full['evidence']],[(r['source_id'],r['document_digest'],r['text']) for r in visible['context']['evidence']])
        candidate=json.loads(self.w.get(attempt['state']['candidate_digest']));self.assertEqual(self.value,candidate['design']['intent'])
        self.assertEqual('intent_binding_v1',candidate['design']['evidence_profile'])
        state=self.flow.register_native_scenarios(attempt['request']['request_id'])
        self.assertFalse(state['approval_issued']);self.assertFalse(state['execution_authorized'])
        self.assertFalse(state['plan_review']['plan_review_effective'])
        again=self.flow.register_native_scenarios(attempt['request']['request_id'])
        self.assertEqual(state['plan_digest'],again['plan_digest']);self.assertEqual(1,self.resolver.calls)

    def test_weakened_negative_and_missing_actor_are_rejected_with_original_findings(self):
        bad=copy.deepcopy(self.value);row=next(s for s in bad['scenarios'] if s['scenario_key']=='deny_update_retain_body')
        row['actions'][0]['oracle']='owner_delete_ok'
        result=self.run_route(bad);self.assertEqual('failed',result['attempts'][0]['state']['status'])
        with self.service._open() as con:reports=self.service._record(con,'model_assessment')
        self.assertEqual('INTENT_DESIGN_REJECTED',reports[0]['assessment']['reason'])
        self.assertTrue(reports[0]['assessment']['findings']);self.assertIsNone(self.flow.status().get('plan_digest'))

    def test_changed_intent_contract_on_replay_is_rejected_before_any_effect(self):
        result=self.run_route();changed=copy.deepcopy(self.g);changed['application_facts'].append('Unauthorized change')
        with self.assertRaises(GenerationError):
            self.service.run_task(self.cursor,self.request,'scenarios',self.context,credential_availability={},intent_grounding=changed)
        self.assertEqual(1,len(self.sent));self.assertEqual(1,self.resolver.calls)
