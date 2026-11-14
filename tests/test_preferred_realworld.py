"""Controlled qualification; no credentials, provider inference or target execution."""
import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import httpx
from app.core.baseline_review import freeze_baseline,validate_draft
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.scenario_focus import FOCUS,SOURCE_PLAN,focus_messages,focus_candidate
from app.core.native_providers import make_wire,wire_messages,token_bound,NativeProviderTransport
from app.core.groq_proposal_transport import FixtureSecretResolver
from app.generation_contracts import GenerationError
from app.native_routing_contracts import NativeDeployment

ROOT=Path(__file__).resolve().parents[1]
MODEL='google/gemma-4-26b-a4b-it:free'


def binding():return dict(profile='reviewed_fixture_focus_v1',criterion_id=FOCUS,source_plan_digest=SOURCE_PLAN)


def sample():
    plan=json.loads((ROOT/'docs/realworld/operator-m1-20261110/plan.json').read_bytes())
    row=copy.deepcopy(next(s for s in plan['design']['intent']['scenarios'] if s['criterion_id']==FOCUS))
    row.update(scenario_key='non_owner_edit_rejected',purpose='A separate member cannot replace the owner article body')
    return plan,dict(schema_version=1,scenarios=[row])


class FocusTests(unittest.TestCase):
    def setUp(self):
        self.base=freeze_baseline(validate_draft((ROOT/'examples/realworld/article-ownership/baseline.draft.json').read_bytes()))
        self.plan,self.value=sample()

    def test_exact_oracles_authorship_and_paraphrase_survive_compilation(self):
        raw,report=focus_candidate(self.value,self.base,binding());candidate=json.loads(raw)
        row=next(s for s in candidate['design']['intent']['scenarios'] if s['criterion_id']==FOCUS)
        self.assertEqual(self.value['scenarios'][0],row)
        steps=next(s for s in candidate['design']['proposal']['scenarios'] if s['criterion_id']==FOCUS)['steps']
        self.assertEqual([403,200],[s['status'] for s in steps]);self.assertEqual(['b','b'],[s['actor'] for s in steps])
        self.assertEqual('forbidden',steps[0]['checks'][0]['value']);self.assertEqual('$body',steps[1]['checks'][0]['value'])
        self.assertEqual(1,report['evaluation']['model_scenario_count']);self.assertEqual(7,report['evaluation']['fixed_scenario_count'])
        self.assertFalse(report['evaluation']['approval_issued']);self.assertFalse(report['evaluation']['execution_authorized'])
        for original in self.plan['design']['intent']['scenarios']:
            if original['criterion_id']==FOCUS:continue
            expected=copy.deepcopy(original)
            expected['after']=[row['scenario_key'] if k=='deny_update_retain_body' else k for k in expected['after']]
            self.assertEqual(expected,next(s for s in candidate['design']['intent']['scenarios'] if s['scenario_key']==original['scenario_key']))

    def test_wrong_actor_missing_state_missing_dependency_and_altered_oracle_fail(self):
        changes=(lambda r:r['actions'][1].update(request='read_a'),lambda r:r['actions'].pop(),
            lambda r:r.update(after=[]),lambda r:r['actions'][0].update(oracle='owner_delete_ok'),
            lambda r:r['actions'].reverse(),lambda r:r.update(scenario_key='authenticate_a'))
        for change in changes:
            with self.subTest(change=change):
                bad=copy.deepcopy(self.value);change(bad['scenarios'][0])
                with self.assertRaises(GenerationError):focus_candidate(bad,self.base,binding())

    def test_foreign_multiple_and_changed_source_are_not_repaired(self):
        bad=copy.deepcopy(self.value);bad['scenarios'].append(copy.deepcopy(bad['scenarios'][0]))
        with self.assertRaises(GenerationError):focus_candidate(bad,self.base,binding())
        bad=copy.deepcopy(self.value);bad['scenarios'][0]['criterion_id']=self.base.criteria[0].criterion_id
        with self.assertRaises(GenerationError):focus_candidate(bad,self.base,binding())
        with self.assertRaises(GenerationError):focus_messages(dict(binding(),source_plan_digest=proposal_digest(b'foreign')),self.base)

    def test_compact_prompt_retains_one_criterion_exact_source_and_observations(self):
        messages=focus_messages(binding(),self.base);value=json.loads(messages[1]['content'])
        self.assertEqual(FOCUS,value['criterion']['criterion_id']);self.assertEqual(2,len(value['observations']))
        criterion=next(c for c in self.base.criteria if c.criterion_id==FOCUS)
        self.assertEqual(criterion.expected_outcome,value['criterion']['expected_outcome'])
        self.assertEqual([s.model_dump(mode='json') for s in self.base.sources if s.evidence_id in criterion.source_ids],value['source_witnesses'])
        for c in self.base.criteria:
            if c.criterion_id!=FOCUS:self.assertNotIn(c.criterion_id,messages[1]['content'])
        self.assertLess(len(proposal_bytes(messages)),8500)


class PreferredNativeTests(unittest.TestCase):
    def setUp(self):
        from test_product_delivery import NativeIntentProduct
        from test_native_routing import profile
        from native_model_support import make_assets
        p=profile();p.update(provider_id='openrouter',model_id=MODEL,deployment_id='openrouter-dev',
            token_counter='pinned_gemma4_json',billing='free_catalog_verified',declared_strength='reasoning',reasoning='disabled')
        def assets(w,wire):
            pins=make_assets(w,wire)
            raw=w.path('groq-tokenizer.json').read_bytes();frame=json.loads(w.path('groq-framing.json').read_bytes())
            frame['model_id']=MODEL;frame_raw=proposal_bytes(frame)
            w.path('gemma4-tokenizer.json').write_bytes(raw);w.path('gemma4-framing.json').write_bytes(frame_raw)
            return dict(pins,framing_digest=proposal_digest(frame_raw))
        f=NativeIntentProduct()
        with patch('test_product_delivery.profile',return_value=p),patch('test_product_delivery.make_assets',side_effect=assets):f.setUp()
        self.addCleanup(f.doCleanups);self.f=f
        from app.core.task_context import TaskContextService
        from app.task_context_contracts import ContextRequestV2
        from test_model_effects import expiry
        tasks=TaskContextService(f.w);template=f.request.model_dump(mode='json')
        for key in ('task_binding_digest','task_review_id','task_review_digest','build_digest'):template.pop(key,None)
        template.update(schema_version=1,task_id=str(uuid4()),selected_criterion_ids=[FOCUS])
        pending=tasks.prepare(template)
        reviewed=tasks.review(pending['binding'],pending['binding_digest'],str(uuid4()),pending['baseline_project_sequence'],expiry(1800),'Controlled one-criterion task',f.w.reviews.local_context())
        f.request=ContextRequestV2.model_validate(reviewed['request']);f.g=binding();_,f.value=sample()

    def route(self,handler):
        f=self.f;self.sent=[];self.resolver=FixtureSecretResolver('SYNTHETIC_OPENROUTER_ONLY')
        def once(request):self.sent.append(request.content);return handler(request)
        return f.service.run_task(f.cursor,f.request,'scenarios',f.context,credential_availability={'openrouter-dev':True},
            quality_alternative=True,intent_grounding=f.g,mocks={'openrouter-dev':httpx.MockTransport(once)},resolvers={'openrouter-dev':self.resolver})

    def test_openrouter_exact_wire_custody_pending_m1_and_no_effect_replay(self):
        f=self.f
        body=proposal_bytes(dict(model=MODEL,provider='Google AI Studio',choices=[dict(finish_reason='stop',message=dict(role='assistant',content=json.dumps(f.value)))],
            usage=dict(prompt_tokens=100,completion_tokens=200,total_tokens=300)))
        result=self.route(lambda _:httpx.Response(200,content=body));attempt=result['attempts'][0]
        self.assertEqual('candidate',attempt['state']['status']);self.assertEqual(1,len(self.sent))
        wire=json.loads(self.sent[0]);self.assertNotIn('n',wire)
        self.assertEqual(['google-ai-studio'],wire['provider']['only']);self.assertFalse(wire['provider']['allow_fallbacks'])
        self.assertEqual(dict(prompt=0,completion=0),wire['provider']['max_price']);self.assertEqual('deny',wire['provider']['data_collection'])
        self.assertEqual(dict(enabled=False,exclude=True),wire['reasoning'])
        self.assertEqual(body,f.w.get(attempt['state']['usage']['response_digest']))
        status=f.flow.register_native_scenarios(attempt['request']['request_id'])
        self.assertFalse(status['plan_review']['plan_review_effective']);self.assertFalse(status['execution_authorized'])
        with patch.object(NativeProviderTransport,'admitted',side_effect=AssertionError('REPLAY_SEND')),patch('app.core.provider_credentials.RuntimeCredentials.resolve',side_effect=AssertionError('REPLAY_KEY')):
            replay=f.service.run_task(f.cursor,f.request,'scenarios',f.context,credential_availability={},intent_grounding=f.g)
        self.assertTrue(replay['replay']);self.assertEqual(1,self.resolver.calls)

    def test_timeout_preserves_hold_and_is_not_a_model_quality_score(self):
        def timeout(_):raise httpx.ReadTimeout('SYNTHETIC')
        result=self.route(timeout);attempt=result['attempts'][0];self.assertEqual('uncertain',attempt['state']['status'])
        self.assertGreater(attempt['state']['held']['input_tokens'],0);self.assertIsNone(attempt['state']['usage']['total_tokens'])
        with self.f.service._open() as con:quality=self.f.service._record(con,'model_quality')[-1]
        self.assertIsNone(quality['quality']);self.assertEqual('provider_or_protocol_failure',quality['outcome_class'])
        self.assertEqual(1,len(self.sent));self.assertEqual(1,len(result['attempts']))

    def test_token_asset_tampering_and_wire_fallback_changes_are_rejected(self):
        f=self.f;p=f.registry.deployments[0];wire=make_wire(p,focus_messages(f.g,f.w.snapshot(f.request.baseline_digest)))
        bound=token_bound(f.w,p,wire);self.assertGreater(bound['input_tokens_upper'],0)
        changed=json.loads(wire);changed['provider']['allow_fallbacks']=True
        with self.assertRaises(GenerationError):wire_messages(p,proposal_bytes(changed))
        f.w.path('gemma4-framing.json').write_bytes(b'{}')
        with self.assertRaises(GenerationError):token_bound(f.w,p,wire)


class DiscoveryTests(unittest.TestCase):
    def test_metadata_allowlist_rejects_generation_redirect_and_foreign_urls(self):
        from app.core.provider_discovery import public_request
        with patch.object(NativeProviderTransport,'_native_transport',side_effect=AssertionError('NO_NETWORK')):
            for kind,url in [('unknown','https://example.com'),
                ('openrouter-endpoints','https://openrouter.ai/api/v1/chat/completions'),
                ('openrouter-endpoints','https://other.invalid/api/v1/models/a/b/endpoints'),
                ('openrouter-endpoints','https://openrouter.ai/api/v1/models/a/b/endpoints?next=https://evil.invalid')]:
                with self.assertRaises(GenerationError) as caught:public_request(kind,url=url)
                self.assertEqual('DISCOVERY_ENDPOINT_DENIED',caught.exception.code)

    def test_metadata_cannot_post_or_disclose_a_different_providers_key(self):
        from app.core.provider_discovery import public_request
        with patch('app.core.provider_credentials.RuntimeCredentials.resolve',side_effect=AssertionError('NO_CREDENTIAL_READ')):
            for kind,kwargs in [('nvidia',dict(provider='openrouter')),('openrouter',dict(provider='groq')),
                ('openrouter-endpoints',dict(url='https://openrouter.ai/api/v1/models/a/b/endpoints',payload={'messages':[]})),
                ('gemini-count',dict(provider='groq',payload={},url='https://generativelanguage.googleapis.com/v1beta/models/example:countTokens'))]:
                with self.assertRaises(GenerationError) as caught:public_request(kind,**kwargs)
                self.assertEqual('DISCOVERY_ARGUMENTS_DENIED',caught.exception.code)
