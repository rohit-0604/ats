"""Real native adapter contracts with fake credentials and bounded mock HTTP only."""
import json,tempfile,unittest,copy
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
import httpx
from domain_support import make_task
from native_model_support import make_assets
from test_domain_understanding import inferred_candidate
from test_model_effects import expiry
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.context_engineering import assemble_context
from app.core.context_model_tasks import domain_messages
from app.core.domain_understanding import DomainUnderstanding
from app.core.domain_evidence import deterministic_proposal
from app.core.native_providers import make_wire,NativeProviderTransport,wire_messages
from app.core.native_routing import NativeRoutedEffects
from app.core.groq_proposal_transport import FixtureSecretResolver
from app.native_routing_contracts import NativeRegistry,NativeDeployment,ExperimentBudget
from app.generation_contracts import GenerationError

def profile(provider='groq'):
    return dict(deployment_id=provider+'-dev',provider_id=provider,model_id='openai/gpt-oss-20b' if provider=='groq' else 'gemini-3.8-flash',
        credential_source='.env',tasks=['classification','domain_analysis','requirements_analysis','scenarios','code_generation','diagnosis_repair','model_evaluation'],
        context_tokens=32768,input_tokens=12000,output_tokens=4096,deadline_seconds=2,
        token_counter='pinned_gptoss_bpe' if provider=='groq' else 'gemini_count_tokens',framing_reserve=48 if provider=='groq' else 32,
        billing='free_operator_asserted',documented_evidence=['https://example.invalid/synthetic'],discovery_digest=proposal_digest(b'SYNTHETIC'),
        verified_at='2026-11-13T00:00:00.000000Z',expires_at=expiry(3600),declared_strength='small' if provider=='groq' else 'reasoning',minimum_interval_seconds=0)

def envelope(value,provider='groq',usage=True):
    if provider=='groq':
        data=dict(model='openai/gpt-oss-20b',choices=[dict(finish_reason='stop',message={'content':json.dumps(value)})])
        if usage:data['usage']=dict(prompt_tokens=100,completion_tokens=200,total_tokens=300)
    else:
        data=dict(modelVersion='gemini-3.8-flash',candidates=[dict(finishReason='STOP',content={'parts':[{'text':json.dumps(value)}]})])
        if usage:data['usageMetadata']=dict(promptTokenCount=100,candidatesTokenCount=150,thoughtsTokenCount=50,totalTokenCount=300)
    return proposal_bytes(data)

class NativeRoutingTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        models=[dict(provider_id=p,model_id=profile(p)['model_id'],deployment_id=p+'-dev',context_tokens=32768,input_tokens=28000,output_tokens=4096,framing_reserve=2048) for p in ('groq','gemini')]
        self.data=make_task(self.root,models=models);self.w=self.data['workspace'];self.flow=self.data['flow']
        self.domain=DomainUnderstanding(self.w);self.manifest=assemble_context(self.w.baseline,self.data['request'],self.data['tasks'].documents(self.data['request']),workspace=self.w)
        self.evidence=self.domain.evidence(self.manifest);self.value=inferred_candidate(self.manifest,self.evidence).model_dump(mode='json')
        wire=make_wire(NativeDeployment.model_validate(profile()),domain_messages(self.manifest,self.evidence));pins=make_assets(self.w,wire)
        a=profile();a.update(tokenizer_digest=pins['tokenizer_digest'],framing_digest=pins['framing_digest'])
        self.registry=NativeRegistry(deployments=[a,profile('gemini')])
        self.budget=ExperimentBudget(caps=dict(model_calls=16,input_tokens=96000,output_tokens=24000,runtime_ms=480000,cost_microunits=160000),expires_at=expiry(3600))
        self.service=NativeRoutedEffects.initialize(self.w,self.budget,deployment=self.registry);self.context=self.service.operator_context()
        self.authorization=dict(schema_version=2,authorization_id=str(uuid4()),source_request_digest=proposal_digest(b'SYNTHETIC UNIT AUTHORIZATION'),
            registry_digest=proposal_digest(proposal_bytes(self.registry)),budget_digest=proposal_digest(proposal_bytes(self.budget)),expires_at=expiry(1800),max_calls=16,max_combined_tokens=120000,domain='fixture_native_routing')
        self.service.authorize_experiment(self.authorization,self.context)
        with self.flow.session() as (g,_):self.cursor=self.flow._cursor(g)

    def prepare(self,provider='groq'):
        with patch('app.core.provider_discovery.public_request',return_value=dict(http_status=200,data={'totalTokens':100},body_digest=proposal_digest(b'SYNTHETIC COUNT'))):
            return self.service.prepare_attempt(self.cursor,self.data['request'],'domain_analysis',provider+'-dev',self.context,count_remote=True)['request']['request_id']

    def run_attempt(self,provider='groq',value=None,usage=True):
        rid=self.prepare(provider);self.service.grant_attempt(rid,self.context);resolver=FixtureSecretResolver('SYNTHETIC_NATIVE_ROUTING_ONLY');sent=[]
        raw=envelope(self.value if value is None else value,provider,usage)
        def handler(r):sent.append(r.content);return httpx.Response(200,content=raw)
        with patch.object(NativeProviderTransport,'_native_transport',side_effect=AssertionError('NO_NATIVE_HTTP')):
            result=self.service.send(rid,self.context,transport=httpx.MockTransport(handler),resolver=resolver)
            replay=NativeRoutedEffects(self.w);replay.send(rid,replay.operator_context(),transport=httpx.MockTransport(lambda _:self.fail('REPLAY_SEND')),resolver=resolver)
        self.assertEqual(1,len(sent));self.assertEqual(1,resolver.calls)
        self.assertEqual(raw,self.w.get(result['state']['usage']['response_digest']))
        return result

    def test_both_native_protocols_custody_usage_and_restarted_no_send_replay(self):
        first=self.run_attempt();second=self.run_attempt('gemini')
        self.assertEqual('candidate',first['state']['status']);self.assertEqual('candidate',second['state']['status'])
        self.assertEqual(200,second['state']['usage']['output_tokens']);self.assertEqual(50,second['state']['usage']['reasoning_tokens'])
        self.assertEqual(10000,second['state']['held']['cost_microunits']);self.assertIsNone(self.flow.status().get('plan_digest'))
        view=self.domain.inspect(first['state']['candidate_digest'])
        receipts=view.get('assessments') or [dict(receipt=view['receipt'])]
        self.assertTrue(all(r['receipt']['origin']=='native_fixture_response' for r in receipts))
        with self.assertRaises(GenerationError):self.service.register(self.cursor,second['request']['request_id'])

    def test_missing_grant_revocation_and_fixture_authority_never_unlock_live(self):
        rid=self.prepare();resolver=FixtureSecretResolver('SYNTHETIC_ONLY')
        with self.assertRaises(GenerationError):self.service.send(rid,self.context)
        self.service.grant_attempt(rid,self.context);self.service.stop(rid,str(uuid4()),self.context,revoke=True)
        with self.assertRaises(GenerationError):self.service.send(rid,self.context,transport=httpx.MockTransport(lambda _:self.fail('REVOKED_SEND')),resolver=resolver)
        self.assertEqual(0,resolver.calls)

    def test_unknown_send_or_usage_cannot_quality_escalate(self):
        self.run_attempt(usage=False);rid=self.prepare('gemini')
        with self.assertRaises(GenerationError) as error:self.service.grant_attempt(rid,self.context)
        self.assertEqual('TASK_PRIOR_SEND_UNRESOLVED',error.exception.code)

    def test_semantic_rejection_retained_and_distinct_second_requires_fresh_grant(self):
        value=copy.deepcopy(self.value);value['application_id']='foreign';first=self.run_attempt(value=value)
        self.assertEqual('failed',first['state']['status']);self.assertIsNone(first['state']['candidate_digest'])
        second=self.prepare('gemini');self.assertIsNone(self.service.inspect(second)['grant'])
        self.service.grant_attempt(second,self.context)
        # A second request for the same first deployment cannot disguise a retry.
        rid=self.prepare()
        with self.assertRaises(GenerationError) as error:self.service.grant_attempt(rid,self.context)
        self.assertEqual('TASK_ATTEMPT_LIMIT',error.exception.code)

    def test_task_selection_deterministic_first_context_and_free_gates(self):
        args=dict(input_tokens=100,output_tokens=100,credential_availability={'groq-dev':True,'gemini-dev':True})
        self.assertEqual('groq-dev',self.service.select('classification',**args)['selected'])
        self.assertEqual('gemini-dev',self.service.select('domain_analysis',**args)['selected'])
        self.assertEqual('deterministic',self.service.select('classification',**args,deterministic_result_available=True)['mode'])
        self.assertIsNone(self.service.select('domain_analysis',**dict(args,input_tokens=20000))['selected'])
        result=self.service.select('classification',**args,excluded=['groq-dev']);self.assertEqual('gemini-dev',result['selected'])
        self.service.health('gemini-dev',cooldown_until=expiry(),remaining_requests=0,reason='Injected quota exhausted, no real outage',context=self.context)
        self.assertEqual('groq-dev',self.service.select('domain_analysis',**args)['selected'])

    def test_task_revocation_denies_before_key_or_http(self):
        rid=self.prepare();self.service.grant_attempt(rid,self.context)
        self.data['tasks'].revoke(self.data['request'],'Revoke fixture',self.w.reviews.local_context());resolver=FixtureSecretResolver('SYNTHETIC_ONLY')
        with self.assertRaises(GenerationError):self.service.send(rid,self.context,transport=httpx.MockTransport(lambda _:self.fail('REVOKED_SEND')),resolver=resolver)
        self.assertEqual(0,resolver.calls)

    def test_wire_reconstruction_rejects_tools_and_model_change(self):
        p=self.registry.deployments[0];wire=json.loads(make_wire(p,domain_messages(self.manifest,self.evidence)));wire['tools']=[{'type':'function'}]
        with self.assertRaises(GenerationError):wire_messages(p,proposal_bytes(wire))

    def test_compaction_preserves_all_mandatory_source_and_observation_identities(self):
        rid=self.prepare();current=self.service.inspect(rid)['request'];visible=json.loads(wire_messages(self.registry.deployments[0],self.w.get(current['wire_digest']))[1]['content'])
        original=json.loads(domain_messages(self.manifest,self.evidence)[1]['content'])
        self.assertEqual(original['context'],visible['context'])
        self.assertEqual([{k:v for k,v in o.items() if k!='quote'} for o in original['observations']],visible['observations'])
        self.assertNotIn('quote_digest',json.dumps(visible['observations']))

    def test_experiment_limits_are_not_widened_by_a_profile(self):
        for caps in (dict(model_calls=17,input_tokens=96000,output_tokens=24000,runtime_ms=480000,cost_microunits=170000),
                     dict(model_calls=16,input_tokens=120000,output_tokens=24000,runtime_ms=480000,cost_microunits=160000)):
            with self.assertRaises(GenerationError):ExperimentBudget(caps=caps,expires_at=expiry())

    def test_finite_route_quality_alternative_has_two_grants_and_zero_send_replay(self):
        bad=copy.deepcopy(self.value);bad['application_id']='foreign'
        sent=[];resolvers={p+'-dev':FixtureSecretResolver('SYNTHETIC_'+p.upper()+'_ONLY') for p in ('groq','gemini')}
        def handler(provider,value):
            def once(request):sent.append(provider);return httpx.Response(200,content=envelope(value,provider))
            return httpx.MockTransport(once)
        kwargs=dict(credential_availability={'groq-dev':True,'gemini-dev':True},quality_alternative=True,count_remote=True,
            mocks={'groq-dev':handler('groq',self.value),'gemini-dev':handler('gemini',bad)},resolvers=resolvers)
        with patch('app.core.provider_discovery.public_request',return_value=dict(http_status=200,data={'totalTokens':100},body_digest=proposal_digest(b'SYNTHETIC COUNT'))) as counter:
            result=self.service.run_task(self.cursor,self.data['request'],'domain_analysis',self.context,**kwargs)
            replay=self.service.run_task(self.cursor,self.data['request'],'domain_analysis',self.context,**kwargs)
        self.assertEqual(['gemini','groq'],sent);self.assertEqual(1,counter.call_count)
        self.assertEqual(2,len(result['attempts']));self.assertTrue(result['route']['quality_alternative']);self.assertTrue(replay['replay'])
        self.assertEqual('failed',result['attempts'][0]['state']['status']);self.assertEqual('candidate',result['attempts'][1]['state']['status'])
        self.assertNotEqual(result['attempts'][0]['grant']['grant_id'],result['attempts'][1]['grant']['grant_id'])

    def test_injected_presend_fallback_is_not_an_outage_or_send_retry(self):
        resolver=FixtureSecretResolver('SYNTHETIC_GEMINI_ONLY');sent=[]
        def handler(request):sent.append(request.content);return httpx.Response(200,content=envelope(self.value,'gemini'))
        with patch('app.core.provider_discovery.public_request',return_value=dict(http_status=200,data={'totalTokens':100},body_digest=proposal_digest(b'SYNTHETIC COUNT'))):
            result=self.service.run_task(self.cursor,self.data['request'],'domain_analysis',self.context,credential_availability={'groq-dev':True,'gemini-dev':True},
                preference='groq-dev',excluded=['groq-dev'],count_remote=True,mocks={'gemini-dev':httpx.MockTransport(handler)},resolvers={'gemini-dev':resolver})
        self.assertEqual(1,len(sent));self.assertEqual(1,len(result['attempts']));self.assertTrue(result['route']['pre_send_fallback'])
        self.assertEqual('gemini-dev',result['attempts'][0]['request']['policy']['deployment_id'])

    def test_timeout_keeps_hold_and_fences_other_provider(self):
        rid=self.prepare();self.service.grant_attempt(rid,self.context)
        def timeout(request):raise httpx.ReadTimeout('SYNTHETIC_TIMEOUT')
        result=self.service.send(rid,self.context,transport=httpx.MockTransport(timeout),resolver=FixtureSecretResolver('SYNTHETIC_ONLY'))
        self.assertEqual('uncertain',result['state']['status']);self.assertGreater(result['state']['held']['input_tokens'],0)
        second=self.prepare('gemini')
        with self.assertRaises(GenerationError) as error:self.service.grant_attempt(second,self.context)
        self.assertEqual('NATIVE_PRIOR_ATTEMPT_UNKNOWN',error.exception.code)

    def test_complete_413_needs_exact_new_human_decision_and_preserves_every_hold(self):
        rid=self.prepare();self.service.grant_attempt(rid,self.context)
        raw=proposal_bytes({'error':{'code':'rate_limit_exceeded','message':'SYNTHETIC rejected size'}})
        first=self.service.send(rid,self.context,transport=httpx.MockTransport(lambda _:httpx.Response(413,content=raw)),resolver=FixtureSecretResolver('SYNTHETIC_ONLY'))
        self.assertEqual('PROVIDER_HTTP_REJECTED',first['state']['code']);held=first['state']['held']
        second=self.prepare('gemini')
        with self.assertRaises(GenerationError) as error:self.service.grant_attempt(second,self.context)
        self.assertEqual('TASK_PRIOR_SEND_UNRESOLVED',error.exception.code)
        with self.assertRaises(GenerationError):self.service.acknowledge_rejected_attempt(rid,second,self.authorization['source_request_digest'],'Original general authority is insufficient',self.context)
        result=self.service.acknowledge_rejected_attempt(rid,second,proposal_digest(b'NEW SYNTHETIC HUMAN DECISION'),'One exact distinct successor; preserve unknown holds',self.context)
        self.assertFalse(result['unknown_holds_released']);self.service.grant_attempt(second,self.context)
        self.assertEqual(held,self.service.inspect(rid)['state']['held']);self.assertIsNone(self.service.inspect(second)['state'])

    def test_complete_503_cannot_be_acknowledged_as_a_rejected_size(self):
        rid=self.prepare();self.service.grant_attempt(rid,self.context)
        self.service.send(rid,self.context,transport=httpx.MockTransport(lambda _:httpx.Response(503,content=proposal_bytes({'error':{'code':'rate_limit_exceeded'}}))),resolver=FixtureSecretResolver('SYNTHETIC_ONLY'))
        second=self.prepare('gemini')
        with self.assertRaises(GenerationError) as error:self.service.acknowledge_rejected_attempt(rid,second,proposal_digest(b'NEW SYNTHETIC HUMAN DECISION'),'Cannot permit an unknown outcome',self.context)
        self.assertEqual('REJECTION_EXCEPTION_DENIED',error.exception.code)

    def test_quota_ceiling_rejects_oversized_wire_before_grant_or_send(self):
        prepared_before_quota=self.prepare()
        with self.assertRaises(GenerationError):self.service.health('groq-dev',cooldown_until='',remaining_requests=None,request_token_ceiling=500,reason='',context=self.context)
        self.service.health('groq-dev',cooldown_until='',remaining_requests=None,request_token_ceiling=500,
            reason='Synthetic independently recorded quota ceiling',context=self.context)
        with self.assertRaises(GenerationError) as error:self.prepare()
        self.assertEqual('PROVIDER_REQUEST_QUOTA_LIMIT',error.exception.code)
        with self.service._open() as con:
            self.assertEqual(1,con.execute('SELECT count(*) FROM requests').fetchone()[0])
            self.assertEqual(0,con.execute('SELECT count(*) FROM grants').fetchone()[0])
        with self.assertRaises(GenerationError) as error:self.service.grant_attempt(prepared_before_quota,self.context)
        self.assertEqual('PROVIDER_REQUEST_QUOTA_LIMIT',error.exception.code)
        self.service.health('groq-dev',cooldown_until='',remaining_requests=None,reason='Keep the quota across a health update',context=self.context)
        with self.service._open() as con:self.assertEqual(500,self.service._health(con,'groq-dev')['request_token_ceiling'])

    def test_first_qualified_candidate_stops_a_two_model_quality_chain(self):
        sent=[];resolver=FixtureSecretResolver('SYNTHETIC_ONLY')
        def handler(request):sent.append(request.content);return httpx.Response(200,content=envelope(self.value))
        with patch('app.core.provider_discovery.public_request',side_effect=AssertionError('UNNECESSARY_SECOND_COUNTER')):
            result=self.service.run_task(self.cursor,self.data['request'],'domain_analysis',self.context,
                credential_availability={'groq-dev':True,'gemini-dev':True},preference='groq-dev',quality_alternative=True,
                mocks={'groq-dev':httpx.MockTransport(handler),'gemini-dev':httpx.MockTransport(lambda _:self.fail('UNNECESSARY_SECOND_SEND'))},
                resolvers={'groq-dev':resolver,'gemini-dev':FixtureSecretResolver('SYNTHETIC_SECOND_ONLY')})
        self.assertEqual(1,len(sent));self.assertEqual(1,len(result['attempts']));self.assertFalse(result['route']['quality_alternative'])
        self.assertEqual('candidate',result['attempts'][0]['state']['status'])

    def test_explicit_refusal_continuation_updates_graph_and_replay_never_sends(self):
        first=self.service.run_task(self.cursor,self.data['request'],'domain_analysis',self.context,
            credential_availability={'groq-dev':True},preference='groq-dev',quality_alternative=True,
            mocks={'groq-dev':httpx.MockTransport(lambda _:httpx.Response(413,content=proposal_bytes({'error':{'code':'rate_limit_exceeded'}})))},
            resolvers={'groq-dev':FixtureSecretResolver('SYNTHETIC_ONLY')})
        predecessor=first['attempts'][0]['request']['request_id'];held=first['attempts'][0]['state']['held']
        successor=self.prepare('gemini')
        self.service.acknowledge_rejected_attempt(predecessor,successor,proposal_digest(b'EXACT NEW SYNTHETIC DECISION'),'Explicit fixture successor',self.context)
        original=NativeRoutedEffects.send;resolver=FixtureSecretResolver('SYNTHETIC_ONLY');sent=[]
        def handler(request):sent.append(request.content);return httpx.Response(200,content=envelope(self.value,'gemini'))
        def fake_native(service,rid,context):return original(service,rid,context,transport=httpx.MockTransport(handler),resolver=resolver)
        with patch.object(NativeRoutedEffects,'send',fake_native):result=self.flow.continue_native_rejection(successor)
        self.assertEqual(1,len(sent));self.assertEqual(1,resolver.calls);self.assertEqual(2,len(result['attempts']))
        self.assertEqual(held,self.service.inspect(predecessor)['state']['held'])
        with self.flow.session() as (graph,_):self.assertEqual(result['route_digest'],graph.get_state(self.flow.config).values['last_native_route_digest'])
        with patch.object(NativeProviderTransport,'admitted',side_effect=AssertionError('REPLAY_SEND')):
            replay=self.flow.continue_native_rejection(successor)
        self.assertTrue(replay['replay']);self.assertEqual(1,len(sent));self.assertEqual(1,resolver.calls)

    def test_native_http_read_timeout_uses_full_authorized_30_seconds(self):
        from app.core.model_effects import _NATIVE_PERMITS,_NATIVE_PERMIT_LOCK
        from app.core.groq_proposal_transport import _LivePermit
        from app.native_routing_contracts import NativePolicy
        p=self.registry.deployments[0].model_copy(update={'deadline_seconds':30})
        wire=make_wire(p,[dict(role='system',content='Synthetic protocol check'),dict(role='user',content='Synthetic input')])
        policy=NativePolicy(provider_id=p.provider_id,model_id=p.model_id,deployment_id=p.deployment_id,max_input_tokens=1000,max_output_tokens=4096,max_total_tokens=5096,deadline_seconds=30,max_input_bytes=65536,max_output_bytes=65536)
        observed=[]
        def handler(request):observed.append(request.extensions['timeout']);return httpx.Response(200,content=b'{}')
        permit=_LivePermit()
        with _NATIVE_PERMIT_LOCK:_NATIVE_PERMITS[permit]=dict(profile='native_routing_v2',wire_digest=proposal_digest(wire),policy_digest=proposal_digest(proposal_bytes(policy)),deployment_digest=proposal_digest(proposal_bytes(p)),expires_at=expiry(60),cancelled=lambda:False,late_receipt=lambda _:None,domain='fixture_native_routing',transport=httpx.MockTransport(handler),resolver=FixtureSecretResolver('SYNTHETIC_ONLY'))
        result=NativeProviderTransport(p).admitted(permit,policy,wire)
        self.assertEqual('HTTP_RESPONSE_RECEIVED',result.code);self.assertEqual(1,len(observed))
        self.assertGreater(observed[0]['read'],20);self.assertLessEqual(observed[0]['read'],30);self.assertLessEqual(observed[0]['connect'],5)

    def test_gemini_credential_echo_is_filtered_before_custody(self):
        rid=self.prepare('gemini');self.service.grant_attempt(rid,self.context);secret='SYNTHETIC_ECHO_SECRET_ONLY'
        result=self.service.send(rid,self.context,transport=httpx.MockTransport(lambda _:httpx.Response(200,content=proposal_bytes({'candidates':secret}))),resolver=FixtureSecretResolver(secret))
        self.assertEqual('PROVIDER_CREDENTIAL_ECHO_DENIED',result['state']['code'])
        self.assertNotIn(secret,self.w.get(result['state']['usage']['response_digest']).decode())

    def test_public_multisource_intake_checks_every_exact_material(self):
        from app.core.product_workspace import ProductWorkspace
        from app.product_contracts import ProductError
        raw=proposal_bytes(self.data['source']);bundle=dict(schema_version=1,format='ats_public_evidence_bundle_v1',materials={proposal_digest(raw):raw.decode()})
        snapshot=self.w.snapshot(self.cursor.baseline_digest);ProductWorkspace.check_source(snapshot,proposal_bytes(bundle))
        wrong=copy.deepcopy(bundle);wrong['materials'][proposal_digest(raw)]+=' '
        with self.assertRaises(ProductError):ProductWorkspace.check_source(snapshot,proposal_bytes(wrong))
        extra=copy.deepcopy(bundle);extra['materials'][proposal_digest(b'private')]='private'
        with self.assertRaises(ProductError):ProductWorkspace.check_source(snapshot,proposal_bytes(extra))

    def test_paid_unknown_and_private_only_profiles_cannot_be_selected(self):
        from app.native_routing_contracts import NativeRegistry
        profiles=[self.registry.deployments[0].model_copy(update={'billing':'paid'}),self.registry.deployments[1].model_copy(update={'billing':'unknown'})]
        self.service.registry=NativeRegistry(deployments=profiles)
        result=self.service.select('domain_analysis',input_tokens=1,output_tokens=1,credential_availability={'groq-dev':True,'gemini-dev':True})
        self.assertIsNone(result['selected']);self.assertTrue(all('paid_or_unknown_billing' in d['rejected'] for d in result['decisions']))

    def test_close_denies_new_admission_before_counter_or_credentials(self):
        self.service.close_experiment('Finish bounded fixture',self.context)
        with patch('app.core.provider_discovery.public_request',side_effect=AssertionError('CLOSED_COUNT_REQUEST')):
            with self.assertRaises(GenerationError) as error:self.prepare('gemini')
        self.assertEqual('EXPERIMENT_CLOSED',error.exception.code)

    def test_deterministic_cache_revalidates_review_and_never_calls_a_model(self):
        original=DomainUnderstanding.prepare
        with patch.object(DomainUnderstanding,'prepare',autospec=True,side_effect=original) as prepared:
            first=self.service.deterministic_domain(self.data['request'],self.context)
            second=self.service.deterministic_domain(self.data['request'],self.context)
            self.assertFalse(first['cache_hit']);self.assertTrue(second['cache_hit']);self.assertEqual(1,prepared.call_count)
            self.assertEqual(first['proposal_digest'],second['proposal_digest']);self.assertEqual(0,second['model_calls'])
            self.data['tasks'].revoke(self.data['request'],'Invalidate cached fixture review',self.w.reviews.local_context())
            with self.assertRaises(GenerationError):self.service.deterministic_domain(self.data['request'],self.context)

    def test_existing_operator_cli_initializes_authorizes_and_closes_fixture(self):
        import contextlib,io
        from app.product_cli import main
        folder=self.root/'cli';folder.mkdir();data=make_task(folder,models=[m.model_dump(mode='json') for m in self.data['request'].models]);w=data['workspace']
        registry_path=folder/'registry.json';registry_path.write_bytes(proposal_bytes(self.registry));budget_path=folder/'budget.json';budget_path.write_bytes(proposal_bytes(self.budget))
        args=['--workspace',str(w.root)]
        with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(0,main(args+['initialize-native-routing','--registry',str(registry_path),'--budget',str(budget_path)]))
        service=NativeRoutedEffects(w);auth=dict(self.authorization,authorization_id=str(uuid4()),registry_digest=service.registry_digest)
        auth_path=folder/'authorization.json';auth_path.write_bytes(proposal_bytes(auth))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,main(args+['authorize-native-experiment','--authorization',str(auth_path)]))
            self.assertEqual(0,main(args+['close-native-experiment','--reason','Explicit end of synthetic fixture']))

    def test_restart_after_outcome_before_route_record_does_not_repeat_send(self):
        sent=[];resolver=FixtureSecretResolver('SYNTHETIC_GROQ_ONLY')
        def handler(request):sent.append(request.content);return httpx.Response(200,content=envelope(self.value))
        kwargs=dict(credential_availability={'groq-dev':True,'gemini-dev':False},mocks={'groq-dev':httpx.MockTransport(handler)},resolvers={'groq-dev':resolver})
        def crash(stage):
            if stage=='outcome_persisted':raise RuntimeError('SYNTHETIC_CRASH')
        with patch.object(self.service,'_checkpoint',side_effect=crash),self.assertRaises(RuntimeError):self.service.run_task(self.cursor,self.data['request'],'domain_analysis',self.context,**kwargs)
        fresh=NativeRoutedEffects(self.w);result=fresh.run_task(self.cursor,self.data['request'],'domain_analysis',fresh.operator_context(),**kwargs)
        self.assertEqual(1,len(sent));self.assertEqual(1,resolver.calls);self.assertEqual(1,len(result['attempts']))

if __name__=='__main__':unittest.main()
