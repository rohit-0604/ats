"""C38 author verification over actual V2 custody, fake keys and mock HTTP only."""
import asyncio
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import socket
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4
import httpx
import test_model_effect_boundary as c37
from model_effect_boundary_support import budget,deployment,policy
from native_model_support import native_budget,review_evidence,make_assets
from provider_proposal_support import envelope,scenario_proposal
from app.core.generation_proposal import proposal_bytes
from app.core.groq_proposal_transport import FixtureSecretResolver,GroqOneShotTransport,_LivePermit
from app.core.model_effects import OperationalModelEffects,ModelEffects
from app.generation_contracts import ProposalProviderPolicyV1,GenerationError
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow

ROOT=Path(__file__).resolve().parents[1]
HELPER=Path(__file__).with_name('native_model_process.py')


class NativeEffects(unittest.TestCase):
    setUp=c37.BoundaryTests.setUp
    write=c37.BoundaryTests.write
    baseline=c37.BoundaryTests.baseline
    review=c37.BoundaryTests.review
    code=c37.BoundaryTests.code
    revoke_baseline=c37.BoundaryTests.revoke_baseline
    test_native_m0_revocation_waits_through_launch_commit=c37.v1.ModelEffectsTests.test_actual_m0_revocation_waits_through_launch_commit

    def create(self,*,authorize=True,grant=True,deadline=30):
        self.base=self.baseline()
        self.v1=ModelEffects.initialize(self.workspace,c37.v1.budget())
        self.service=OperationalModelEffects.initialize(self.workspace,budget(),deployment=deployment())
        self.context=self.service.operator_context()
        p=policy();p['deadline_seconds']=deadline
        self.policy_path=self.write('native-policy.json',p)
        wire,_=self.service._prepare_wire(ProposalProviderPolicyV1.model_validate(p),self.workspace.snapshot(self.base['digest']))
        self.pins=make_assets(self.workspace,wire);self.pins_path=self.write('pins.json',self.pins)
        self.request_id=str(uuid4())
        self.flow.prepare_native_scenario(self.policy_path,self.pins_path,self.request_id,str(uuid4()))
        self.secret='C38_TEST_CREDENTIAL_ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        self.resolver=FixtureSecretResolver(self.secret)
        response=envelope(scenario_proposal(self.base),model=deployment()['model_id'])
        response['usage']['completion_tokens_details']=dict(reasoning_tokens=12)
        self.response=self.write('native-response.json',response)
        if authorize:
            self.service.authorize_fixture_deployment(self.request_id,str(uuid4()),native_budget(),review_evidence(),str(uuid4()),self.context)
        if authorize and grant:self.authorize()

    def authorize(self):
        subject=self.service.inspect(self.request_id)['request']['disclosure_digest']
        return self.service.grant_native(self.request_id,str(uuid4()),c37.v1.expiry(1800),subject,str(uuid4()),self.context)

    def simulate(self,handler=None):
        raw=Path(self.response).read_bytes()
        return self.service.simulate_native(self.request_id,httpx.MockTransport(handler or (
            lambda _:httpx.Response(200,content=raw))),self.resolver,self.context)

    def assert_no_secret(self):
        for path in self.workspace.root.rglob('*'):
            if path.is_file():
                raw=path.read_bytes()
                self.assertNotIn(self.secret.encode(),raw)
                self.assertNotIn(hashlib.sha256(self.secret.encode()).hexdigest().encode(),raw)

    def child(self,operation,rid=None):
        child=subprocess.Popen([sys.executable,'-B',str(HELPER),operation,str(self.workspace.root),
            rid or self.request_id,self.response],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True)
        def cleanup():
            if child.poll() is None:child.kill()
            child.communicate(timeout=15)
        self.addCleanup(cleanup);return child

    def test_native_fixture_goes_through_authority_permit_receipt_and_human_review(self):
        self.create()
        old=self.v1.path.read_bytes();binding=self.workspace.path('project.json').read_bytes()
        calls=[]
        def handler(request):
            calls.append(request)
            self.assertEqual(deployment()['endpoint'],str(request.url))
            self.assertEqual('Bearer '+self.secret,request.headers['authorization'])
            return httpx.Response(200,content=Path(self.response).read_bytes())
        self.simulate(handler)
        result=self.flow.simulate_native_scenario(self.request_id,self.response)
        self.assertEqual('plan_review_required',result['stage'])
        self.assertFalse(result['plan_review']['plan_review_effective'])
        state=self.service.inspect(self.request_id)['state']
        self.assertEqual((1,1),(len(calls),self.resolver.calls))
        self.assertEqual('mock_native',state['usage']['provenance'])
        self.assertEqual((140,54,12),(state['usage']['input_tokens'],state['usage']['output_tokens'],state['usage']['reasoning_tokens']))
        self.assertIsNone(state['usage']['billed_cost_microusd'])
        self.assertEqual(10000,state['held']['cost_microunits'])
        self.assertEqual(old,self.v1.path.read_bytes());self.assertEqual(binding,self.workspace.path('project.json').read_bytes())
        self.assert_no_secret()

    def test_no_live_authority_or_key_read_from_fixture_assets(self):
        self.create(authorize=False)
        def guard(name,default=None):
            if name=='ATS_GROQ_FIRST_CALL_KEY':raise AssertionError('real lookup')
            return default
        with patch('app.core.groq_proposal_transport.os.environ.get',side_effect=guard):
            self.code('LIVE_TOKEN_QUALIFICATION_REQUIRED',lambda:self.service.authorize_live_deployment(
                self.request_id,str(uuid4()),native_budget(),review_evidence(),str(uuid4()),self.context))
            self.code('NATIVE_AUTHORITY_REQUIRED',lambda:self.service.send(self.request_id,self.context))
            self.code('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED',lambda:GroqOneShotTransport._resolve_credential('ATS_GROQ_FIRST_CALL_KEY'))
        self.assertEqual(0,self.resolver.calls)

    def test_secret_echo_200_non200_malformed_content_correlation_and_escaped(self):
        for kind in ('200-error','401-error','content','correlation','malformed','escaped'):
            with self.subTest(kind=kind):
                if hasattr(self,'service'):
                    from app.core.product_workspace import ProductWorkspace
                    from app.core.product_workflow import ProductWorkflow
                    self.workspace=ProductWorkspace.initialize(self.root/kind,'Echo fixture',c37.v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create()
                raw=proposal_bytes(dict(error=dict(code='invalid_api_key',message=self.secret)))
                headers={};status=401 if kind=='401-error' else 200
                if kind=='content':raw=proposal_bytes(dict(choices=[dict(message=dict(content=self.secret))]))
                if kind=='correlation':raw=b'{}';headers={'x-request-id':self.secret}
                if kind=='malformed':raw=b'{invalid '+self.secret.encode()
                if kind=='escaped':raw=raw.replace(b'C',b'\\u0043')
                state=self.simulate(lambda _:httpx.Response(status,content=raw,headers=headers))['state']
                self.assertEqual('PROVIDER_CREDENTIAL_ECHO_DENIED',state['code'])
                self.assertIsNone(state['candidate_digest']);self.assertEqual(10000,state['held']['cost_microunits'])
                self.assert_no_secret()

    def test_exception_text_or_code_cannot_persist_credential(self):
        for exception in (httpx.ReadTimeout,RuntimeError,GenerationError):
            with self.subTest(exception=exception):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/exception.__name__,'Exception fixture',c37.v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create()
                state=self.simulate(lambda _:(_ for _ in ()).throw(exception(self.secret)))['state']
                self.assertIn(state['code'],('PROVIDER_TIMEOUT_UNKNOWN','PROVIDER_LOCAL_FAILURE_UNKNOWN'))
                self.assertIsNone(state['candidate_digest']);self.assert_no_secret()

    def test_no_key_lookup_on_denial_expiry_cancel_or_replay(self):
        self.create(grant=False)
        self.code('MODEL_GRANT_REQUIRED',lambda:self.simulate())
        self.assertEqual(0,self.resolver.calls)
        self.authorize()
        self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
        self.code('MODEL_GRANT_REVOKED',lambda:self.simulate())
        self.assertEqual(0,self.resolver.calls)
        self.workspace=ProductWorkspace.initialize(self.root/'expiry','Expiry fixture',c37.v1.prior.PROJECT)
        self.flow=ProductWorkflow(self.workspace);self.create()
        with patch('app.core.model_effects.now',return_value=c37.v1.expiry(7200)):
            self.code('MODEL_AUTHORITY_EXPIRED',lambda:self.simulate())
        self.assertEqual(0,self.resolver.calls)
        self.workspace=ProductWorkspace.initialize(self.root/'replay','Replay fixture',c37.v1.prior.PROJECT)
        self.flow=ProductWorkflow(self.workspace);self.create()
        self.simulate();self.simulate(lambda _:self.fail('redispatch'))
        self.assertEqual(1,self.resolver.calls)

    def test_fixture_authority_never_unlocks_real_send_or_real_resolver(self):
        self.create()
        with patch.object(GroqOneShotTransport,'_resolve_credential',side_effect=AssertionError('resolver')):
            self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:self.service.send(self.request_id,self.context))
        self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:GroqOneShotTransport()._send_admitted(_LivePermit(),{},None,None))
        self.assertEqual(0,self.resolver.calls)

    def test_qualification_commands_cannot_mint_or_consume_native_authority(self):
        self.create(grant=False)
        subject=self.service.inspect(self.request_id)['request']['disclosure_digest']
        self.code('NATIVE_GRANT_REQUIRED',lambda:self.service.grant(self.request_id,str(uuid4()),
            c37.v1.expiry(1800),subject,str(uuid4()),self.context))
        self.code('NATIVE_ADMISSION_REQUIRED',lambda:self.service.simulate(self.request_id,
            httpx.MockTransport(lambda _:self.fail('qualification transport')),self.context))
        view=self.service.inspect(self.request_id)
        self.assertIsNone(view['grant']);self.assertIsNone(view['state'])
        self.authorize();self.assertEqual('candidate',self.simulate()['state']['status'])

    def test_forged_context_and_supplied_authority_json_cannot_issue(self):
        from app.core.model_effects import ModelOperator
        self.create(authorize=False)
        self.write('forged-live-authority.json',dict(domain='live_native_once',approved=True))
        forged=ModelOperator(self.service.store_id,self.service.binding_digest,object())
        self.code('MODEL_OPERATOR_REQUIRED',lambda:self.service.authorize_fixture_deployment(self.request_id,
            str(uuid4()),native_budget(),review_evidence(),str(uuid4()),forged))
        self.code('NATIVE_AUTHORITY_REQUIRED',lambda:self.simulate())
        self.assertEqual(0,self.resolver.calls)

    def test_authority_is_singleton_no_budget_reset_or_domain_promotion(self):
        self.create()
        self.code('NATIVE_AUTHORITY_EXISTS',lambda:self.service.authorize_fixture_deployment(self.request_id,
            str(uuid4()),native_budget(),review_evidence(),str(uuid4()),self.context))
        self.simulate()
        self.code('NATIVE_AUTHORITY_EXISTS',lambda:self.service.authorize_live_deployment(self.request_id,
            str(uuid4()),native_budget(),review_evidence(),str(uuid4()),self.context))
        self.assertEqual(10000,self.service.inspect(self.request_id)['state']['held']['cost_microunits'])

    def test_wire_mismatch_consumes_permit_without_lookup_and_cannot_replay(self):
        self.create();captured=[]
        def capture(*args):
            captured.append(args);raise GenerationError('TEST_CAPTURED_PERMIT')
        with patch.object(GroqOneShotTransport,'_send_admitted',side_effect=capture):
            self.code('TEST_CAPTURED_PERMIT',lambda:self.simulate())
        permit,p,wire,ref=captured[0]
        transport=GroqOneShotTransport()
        self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:transport._send_admitted(permit,p,wire+b' ',ref))
        self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:transport._send_admitted(permit,p,wire,ref))
        self.assertEqual(0,self.resolver.calls)
        self.assertEqual('uncertain',self.simulate()['state']['status'])

    def test_stale_epoch_before_dispatch_denies_lookup(self):
        self.create()
        def recover(stage):
            if stage=='native_permit_issued':self.service.recover(self.request_id,str(uuid4()),self.context)
        with patch.object(self.service,'_checkpoint',side_effect=recover):
            state=self.simulate()['state']
        self.assertEqual('uncertain',state['status']);self.assertEqual(0,self.resolver.calls)
        self.assertEqual(10000,state['held']['cost_microunits'])

    def test_token_asset_change_between_prepare_and_launch_denies_lookup(self):
        self.create()
        self.workspace.path('groq-tokenizer.json').write_bytes(b'{}')
        self.code('TOKEN_ASSET_IDENTITY_MISMATCH',lambda:self.simulate())
        self.assertEqual(0,self.resolver.calls)

    def test_token_bounds_recomputed_no_truncation_and_output_reasoning_overrun(self):
        from app.core.groq_input_bound import PinnedGroqInputBound
        self.create()
        request=self.service.inspect(self.request_id)['request']
        bound=request['input_bound']['input_tokens_upper']
        self.assertLessEqual(bound,4096);self.assertGreater(bound,0)
        wire=json.loads(self.workspace.get(request['wire_digest']))
        wire['messages'][1]['content']='~'
        fixed=PinnedGroqInputBound(self.workspace,self.pins).bound(proposal_bytes(wire)).input_tokens_upper-1
        wire['messages'][1]['content']='~'*(4096-fixed)
        self.assertEqual(4096,PinnedGroqInputBound(self.workspace,self.pins).bound(proposal_bytes(wire)).input_tokens_upper)
        wire['messages'][1]['content']+='~'
        self.code('PROVIDER_INPUT_TOKEN_LIMIT',lambda:PinnedGroqInputBound(self.workspace,self.pins).bound(proposal_bytes(wire)))
        raw=json.loads(Path(self.response).read_bytes())
        raw['usage'].update(completion_tokens=2049,total_tokens=2189)
        raw['usage']['completion_tokens_details']['reasoning_tokens']=2050
        state=self.simulate(lambda _:httpx.Response(200,content=proposal_bytes(raw)))['state']
        self.assertEqual('MODEL_RESOURCE_OVERRUN',state['code'])
        self.assertEqual(2049,state['consumed']['output_tokens']);self.assertIsNone(state['candidate_digest'])

    def test_http_error_usage_size_redirect_and_unknown_billing(self):
        self.create()
        state=self.simulate(lambda _:httpx.Response(429,json=dict(error=dict(code='rate_limit_exceeded',message='unsafe'),
            usage=dict(prompt_tokens=140,completion_tokens=54,total_tokens=194)),headers={'x-request-id':'req_01c38fixture'}))['state']
        self.assertEqual('PROVIDER_RATE_LIMITED',state['code'])
        self.assertEqual('req_01c38fixture',state['usage']['provider_request_id'])
        self.assertEqual(140,state['usage']['input_tokens']);self.assertIsNone(state['usage']['billed_cost_microusd'])
        self.assertEqual(10000,state['held']['cost_microunits'])
        self.assert_no_secret()

    def test_native_http_caps_partial_responses_and_redirects_never_retry(self):
        for kind in ('oversize-success','oversize-error','content','redirect','partial'):
            with self.subTest(kind=kind):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/kind,'HTTP fixture',c37.v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create();calls=[]
                response=json.loads(Path(self.response).read_bytes())
                if kind=='partial':response['choices'][0]['finish_reason']='length'
                if kind=='content':response['choices'][0]['message']['content']='x'*32769
                def handler(request):
                    calls.append(request)
                    if kind.startswith('oversize-'):return httpx.Response(500 if kind.endswith('error') else 200,content=b'x'*65537)
                    if kind=='redirect':return httpx.Response(307,headers={'location':'https://forbidden.invalid'})
                    return httpx.Response(200,content=proposal_bytes(response))
                state=self.simulate(handler)['state']
                expected='PROVIDER_REDIRECT_DENIED' if kind=='redirect' else 'PROVIDER_PARTIAL_RESPONSE' if kind=='partial' else 'PROVIDER_OUTPUT_LIMIT'
                self.assertEqual(expected,state['code']);self.assertEqual((1,1),(len(calls),self.resolver.calls))
                self.assertIsNone(state['candidate_digest']);self.assertEqual(10000,state['held']['cost_microunits'])

    def test_native_client_ignores_proxies_and_tracing_and_uses_verified_tls(self):
        self.create();configs=[];original=httpx.AsyncClient
        def client(*args,**kwargs):configs.append(kwargs);return original(*args,**kwargs)
        with asyncio.Runner() as runner:
            runner.get_loop()
            with patch('app.core.groq_proposal_transport.asyncio.run',side_effect=runner.run), \
                    patch('app.core.groq_proposal_transport.httpx.AsyncClient',side_effect=client), \
                    patch.object(socket.socket,'connect',side_effect=AssertionError('network')), \
                    patch('app.core.groq_proposal_transport.os.environ',dict(HTTPS_PROXY='http://forbidden.invalid',
                        LANGSMITH_TRACING='true',OTEL_EXPORTER_OTLP_ENDPOINT='http://forbidden.invalid')):
                self.assertEqual('candidate',self.simulate()['state']['status'])
        self.assertTrue(configs[0]['verify']);self.assertFalse(configs[0]['trust_env']);self.assertFalse(configs[0]['follow_redirects'])
        self.assertEqual((5,10,5,5),(configs[0]['timeout'].connect,configs[0]['timeout'].read,
            configs[0]['timeout'].write,configs[0]['timeout'].pool))

    def test_client_logging_with_provider_controlled_text_denies_before_key_lookup(self):
        import logging
        for name,level in (('httpcore.http11',logging.DEBUG),('httpcore.c38',logging.DEBUG),('httpx',logging.INFO)):
            with self.subTest(logger=name):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/name,'Logging fixture',c37.v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create()
                logger=logging.getLogger(name);previous=logger.level
                try:
                    logger.setLevel(level)
                    state=self.simulate(lambda _:self.fail('unsafe logging reached HTTP'))['state']
                    self.assertEqual('PROVIDER_CLIENT_LOGGING_UNSAFE',state['code'])
                    self.assertEqual(0,self.resolver.calls)
                    self.assertIsNone(state['candidate_digest'])
                    self.assertEqual(10000,state['held']['cost_microunits'])
                    self.assertEqual(level,logger.level)
                finally:
                    logger.setLevel(previous)
                self.assert_no_secret()

    def test_native_usage_survives_revoked_baseline_and_unknown_usage_retains_holds(self):
        self.create()
        def revoke(request):
            self.revoke_baseline();return httpx.Response(200,content=Path(self.response).read_bytes())
        state=self.simulate(revoke)['state']
        self.assertEqual('MODEL_BASELINE_AUTHORITY_CHANGED',state['code'])
        self.assertEqual(140,state['usage']['input_tokens']);self.assertIsNone(state['candidate_digest'])
        self.workspace=ProductWorkspace.initialize(self.root/'unknown','Unknown usage fixture',c37.v1.prior.PROJECT)
        self.flow=ProductWorkflow(self.workspace);self.create()
        response=json.loads(Path(self.response).read_bytes());response.pop('usage')
        state=self.simulate(lambda _:httpx.Response(200,content=proposal_bytes(response)))['state']
        self.assertEqual('candidate',state['status']);self.assertIsNone(state['usage']['input_tokens'])
        self.assertEqual((4096,2048,10000),(state['held']['input_tokens'],state['held']['output_tokens'],state['held']['cost_microunits']))

    def test_synthetic_v2_records_and_balance_remain_distinct(self):
        self.create();legacy=str(uuid4())
        p=policy();path=self.write('legacy-policy.json',p)
        self.flow.prepare_model_effect(path,legacy,str(uuid4()),operational=True)
        request=self.service.inspect(legacy)['request']
        self.service.grant(legacy,str(uuid4()),c37.v1.expiry(1800),request['disclosure_digest'],str(uuid4()),self.context)
        self.service.simulate(legacy,httpx.MockTransport(lambda _:httpx.Response(200,content=Path(self.response).read_bytes())),self.context)
        with self.service._open() as con:
            before={table:con.execute('SELECT content FROM '+table+' WHERE request_id=?',(legacy,)).fetchone()[0]
                for table in ('requests','grants','states')}
            metadata=con.execute('SELECT content FROM metadata').fetchone()[0]
        self.simulate()
        with self.service._open() as con:
            for table,value in before.items():self.assertEqual(value,con.execute('SELECT content FROM '+table+' WHERE request_id=?',(legacy,)).fetchone()[0])
            self.assertEqual(metadata,con.execute('SELECT content FROM metadata').fetchone()[0])
        self.assertEqual(1,self.service.inspect(legacy)['state']['consumed']['model_calls'])
        self.assertEqual(10000,self.service.inspect(legacy)['state']['held']['cost_microunits'])

    def test_tokenizer_truncation_cannot_produce_a_false_input_bound(self):
        from tokenizers import Tokenizer
        from app.core.groq_input_bound import PinnedGroqInputBound
        from app.core.generation_proposal import proposal_digest
        self.create();path=self.workspace.path('groq-tokenizer.json')
        tokenizer=Tokenizer.from_str(path.read_text(encoding='utf-8'));tokenizer.enable_truncation(max_length=1)
        raw=tokenizer.to_str().encode();path.write_bytes(raw)
        pins=dict(self.pins,tokenizer_digest=proposal_digest(raw))
        request=self.service.inspect(self.request_id)['request'];wire=json.loads(self.workspace.get(request['wire_digest']))
        wire['messages'][1]['content']='~'*4096
        self.code('PROVIDER_INPUT_TOKEN_LIMIT',lambda:PinnedGroqInputBound(self.workspace,pins).bound(proposal_bytes(wire)))

    def test_two_processes_cannot_reserve_same_one_call_grant_twice(self):
        self.create();children=[self.child('reserve') for _ in range(2)]
        for child in children:self.assertEqual('READY',child.stdout.readline().strip())
        for child in children:child.stdin.write('go\n');child.stdin.flush()
        results=[]
        for child in children:
            out,err=child.communicate(timeout=20);self.assertEqual(0,child.returncode,err);results.append(out.strip())
        self.assertCountEqual(['OK','MODEL_EFFECT_EXISTS'],results)
        self.assertEqual(1,self.service.inspect(self.request_id)['state']['held']['model_calls'])

    def test_process_revocation_before_and_after_registration_claim(self):
        for operation in ('register-before','register-after'):
            with self.subTest(operation=operation):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/operation,'Claim fixture',c37.v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create();self.simulate();child=self.child(operation)
                self.assertEqual('BARRIER',child.stdout.readline().strip())
                self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
                child.stdin.write('go\n');child.stdin.flush();out,err=child.communicate(timeout=20)
                self.assertEqual(0,child.returncode,err)
                state=json.loads(out)
                self.assertEqual(operation=='register-after',state['plan_digest'] is not None)
                if operation=='register-after':self.assertFalse(self.flow.status()['plan_review']['plan_review_effective'])

    def test_process_inflight_cancellation_independent_of_operator_lock(self):
        self.create();child=self.child('inflight')
        self.assertEqual('INFLIGHT',child.stdout.readline().strip())
        self.service.stop(self.request_id,str(uuid4()),self.context)
        out,err=child.communicate(timeout=20);self.assertEqual(0,child.returncode,err)
        state=json.loads(out)
        self.assertEqual('cancelled',state['status']);self.assertEqual(10000,state['held']['cost_microunits'])

    def test_process_crashes_before_after_launch_permit_receipt_and_registration(self):
        for operation in ('crash-before','crash-after','crash-permit','crash-receipt','crash-claim','crash-registration'):
            with self.subTest(operation=operation):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/operation,'Crash fixture',c37.v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create();child=self.child(operation);_,err=child.communicate(timeout=20)
                self.assertEqual(75,child.returncode,err)
                if operation in ('crash-after','crash-permit'):
                    self.assertEqual('uncertain',self.simulate(lambda _:self.fail('redispatch'))['state']['status'])
                    self.assertEqual(0,self.resolver.calls)
                elif operation=='crash-before':self.assertEqual('candidate',self.simulate()['state']['status'])
                else:
                    result=self.flow.simulate_native_scenario(self.request_id,self.response) if operation=='crash-receipt' else self.flow.resume()
                    self.assertEqual('plan_review_required',result['stage'])
                    self.assertFalse(result['plan_review']['plan_review_effective'])

    def test_http_deadline_not_blocked_by_sqlite_contention(self):
        self.create(deadline=1);locked=threading.Event()
        def writer():
            with closing(sqlite3.connect(self.service.path,isolation_level=None,timeout=3)) as con:
                con.execute('BEGIN EXCLUSIVE');locked.set();time.sleep(1.6);con.execute('COMMIT')
        thread=threading.Thread(target=writer)
        async def pending(request):
            thread.start();await asyncio.to_thread(locked.wait,3);await asyncio.Event().wait()
        start=time.monotonic();state=self.simulate(pending)['state'];total=time.monotonic()-start;thread.join(timeout=3)
        self.assertLess(state['consumed']['runtime_ms'],1350)
        self.assertGreater(total,1.5)  # Durable reconciliation waits for the writer.
        self.assertEqual(10000,state['held']['cost_microunits']);self.assertIsNone(state['candidate_digest'])
        print('C38_CONTENTION '+json.dumps(dict(http_ms=state['consumed']['runtime_ms'],end_to_end_ms=round(total*1000))),flush=True)

    def test_bounded_cleanup_late_response_is_quarantined_without_release(self):
        self.create(deadline=1);late=threading.Event();raw=Path(self.response).read_bytes()
        self.addCleanup(lambda:late.wait(4))
        def checkpoint(stage):
            if stage=='late_evidence_persisted':late.set()
        async def resistant(request):
            try:await asyncio.Event().wait()
            except asyncio.CancelledError:await asyncio.sleep(.4)
            return httpx.Response(200,content=raw)
        with patch.object(self.service,'_checkpoint',side_effect=checkpoint):
            start=time.monotonic();state=self.simulate(resistant)['state'];reported=time.monotonic()-start
            # Admission tokenization and durable reconciliation have their own
            # measured cost. Bound the HTTP wait/cleanup, not those prior effects.
            self.assertLess(state['consumed']['runtime_ms'],1200)
            self.assertEqual('failed',state['status'])
            self.assertEqual('MODEL_RESOURCE_OVERRUN',state['code'])
            self.assertTrue(late.wait(4),'late evidence missing')
        state=self.service.inspect(self.request_id)['state']
        self.assertEqual('failed',state['status']);self.assertIsNone(state['candidate_digest'])
        self.assertEqual(10000,state['held']['cost_microunits'])
        self.assertGreater(state['consumed']['runtime_ms'],1000)
        self.assertEqual(1,self.resolver.calls)
        print('C38_CLEANUP '+json.dumps(dict(end_to_end_ms=round(reported*1000),late_elapsed_ms=state['consumed']['runtime_ms'])),flush=True)
