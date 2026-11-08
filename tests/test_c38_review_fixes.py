"""Permanent C38 review counterexamples; fake credentials, HTTP and local stores."""
import asyncio
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import ssl
import tempfile
import threading
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
import test_native_model_effect as native
from provider_proposal_support import envelope,scenario_proposal
from model_effect_boundary_support import deployment
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.groq_proposal_transport import GroqOneShotTransport,HTTPObservation,_contains_credential
from app.generation_contracts import GenerationError


class C38ReviewFixes(unittest.TestCase):
    def fixture(self,**kwargs):
        f=native.NativeEffects('runTest');f.setUp();self.addCleanup(f.doCleanups)
        f.create(**kwargs)
        return f

    def absent(self,f,*values):
        for path in f.workspace.root.rglob('*'):
            if path.is_file():
                raw=path.read_bytes()
                for value in values:self.assertNotIn(value,raw,str(path))

    def nested(self,f):
        proposal=scenario_proposal(f.base);proposal['scenarios'][0]['title']=f.secret
        inner=proposal_bytes(proposal).decode().replace(f.secret,
            ''.join('\\u%04x'%ord(c) for c in f.secret))
        response=envelope({},model=deployment()['model_id'])
        response['choices'][0]['message']['content']=inner
        return proposal_bytes(response)

    def test_nested_scenario_unicode_echo_cannot_enter_custody_or_m1(self):
        f=self.fixture();raw=self.nested(f)
        state=f.simulate(lambda _:httpx.Response(200,content=raw))['state']
        self.assertEqual('PROVIDER_CREDENTIAL_ECHO_DENIED',state['code'])
        self.assertIsNone(state['candidate_digest'])
        self.assertEqual((140,54),(state['usage']['input_tokens'],state['usage']['output_tokens']))
        self.assertEqual(10000,state['held']['cost_microunits'])
        result=f.flow.simulate_native_scenario(f.request_id,f.response)
        self.assertEqual('scenarios_required',result['stage'])
        self.assertNotIn('plan_digest',result)
        with f.flow.session() as (graph,_):
            cursor=f.flow._cursor(graph)
            self.assertIsNone(cursor.plan_input_digest)
            self.assertIsNone(f.workspace.plan(cursor))
        self.assertEqual(1,f.resolver.calls)
        self.absent(f,f.secret.encode(),hashlib.sha256(raw).hexdigest().encode())

    def test_malformed_nested_url_unicode_and_correlation_echoes_are_denied(self):
        for kind in ('malformed','error200','error429','url','correlation'):
            with self.subTest(kind=kind):
                f=self.fixture();raw=self.nested(f);status=200;headers={}
                if kind=='malformed':raw=b'{broken,'+raw[1:]
                if kind.startswith('error'):
                    status=int(kind[5:])
                    inner=json.dumps(dict(message=f.secret)).replace(f.secret,
                        ''.join('\\u%04x'%ord(c) for c in f.secret))
                    raw=proposal_bytes(dict(error=dict(code=[],message=inner),
                        usage=dict(prompt_tokens=321,completion_tokens=123,total_tokens=444)))
                if kind=='url':raw=raw.replace(b'\\\\u',b'%5Cu')
                if kind=='correlation':headers={'x-request-id':json.dumps(f.secret).replace(f.secret,
                    ''.join('\\u%04x'%ord(c) for c in f.secret))};raw=b'{}'
                state=f.simulate(lambda _:httpx.Response(status,content=raw,headers=headers))['state']
                self.assertEqual('PROVIDER_CREDENTIAL_ECHO_DENIED',state['code'])
                self.assertIsNone(state['candidate_digest'])
                self.assertEqual(10000,state['held']['cost_microunits'])
                self.absent(f,f.secret.encode(),hashlib.sha256(raw).hexdigest().encode())

    def test_contaminated_errors_keep_only_safe_accounting_and_correlation(self):
        f=self.fixture()
        raw=proposal_bytes(dict(id='chatcmpl-safe-accounting',error=dict(code='invalid_api_key',message=f.secret),
            usage=dict(prompt_tokens=321,completion_tokens=123,total_tokens=444)))
        state=f.simulate(lambda _:httpx.Response(200,content=raw))['state']
        self.assertEqual('PROVIDER_CREDENTIAL_ECHO_DENIED',state['code'])
        self.assertEqual((321,123,444),tuple(state['usage'][name] for name in ('input_tokens','output_tokens','total_tokens')))
        self.assertEqual('chatcmpl-safe-accounting',state['usage']['provider_request_id'])
        self.assertIsNone(state['candidate_digest'])
        self.absent(f,f.secret.encode(),hashlib.sha256(raw).hexdigest().encode())

    def test_containment_work_is_bounded_and_clean_unicode_is_accepted(self):
        secret='C38_FAKE_CREDENTIAL_ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        self.assertFalse(_contains_credential(proposal_bytes(dict(title='Café cart 😀',message=json.dumps({'ok':True}))),secret))
        nested=secret
        for _ in range(12):nested=json.dumps(nested)
        self.assertTrue(_contains_credential(nested,secret))
        self.assertTrue(_contains_credential(b'x'*524289,secret))

    def test_tls_keylog_environment_denies_before_credential_lookup(self):
        f=self.fixture();destination=f.root/'forbidden-tls-keylog.log';calls=[]
        with patch('app.core.groq_proposal_transport.os.environ',{'SSLKEYLOGFILE':str(destination)}):
            state=f.simulate(lambda _:calls.append('HTTP'))['state']
        self.assertEqual('PROVIDER_TLS_INITIALIZATION_UNSAFE',state['code'])
        self.assertEqual((0,[]),(f.resolver.calls,calls))
        self.assertFalse(destination.exists())
        self.assertIsNone(state['candidate_digest'])
        self.assertEqual(10000,state['held']['cost_microunits'])

    def test_actual_native_constructor_uses_verified_context_without_key_logging(self):
        constructor=httpx.AsyncHTTPTransport
        with tempfile.TemporaryDirectory(prefix='ats_c38_tls_') as directory:
            destination=Path(directory)/'forbidden-tls-keylog.log'
            with patch('app.core.groq_proposal_transport.os.environ',{}), \
                    patch('httpx.AsyncHTTPTransport',wraps=constructor) as actual:
                transport=GroqOneShotTransport._native_transport()
                try:
                    self.assertEqual(1,actual.call_count)
                    context=actual.call_args.kwargs['verify']
                    self.assertIsInstance(context,ssl.SSLContext)
                    self.assertEqual(ssl.CERT_REQUIRED,context.verify_mode)
                    self.assertTrue(context.check_hostname)
                    self.assertIsNone(context.keylog_filename)
                    self.assertIs(context,transport._pool._ssl_context)
                    self.assertFalse(actual.call_args.kwargs['trust_env'])
                    self.assertEqual(0,actual.call_args.kwargs['retries'])
                finally:asyncio.run(transport.aclose())
            with patch('app.core.groq_proposal_transport.os.environ',{'SSLKEYLOGFILE':str(destination)}), \
                    patch('httpx.AsyncHTTPTransport',wraps=constructor) as blocked:
                with self.assertRaises(GenerationError) as caught:GroqOneShotTransport._native_transport()
                self.assertEqual('PROVIDER_TLS_INITIALIZATION_UNSAFE',caught.exception.code)
                self.assertEqual(0,blocked.call_count)
            self.assertFalse(destination.exists())

    def test_unsafe_tls_initialization_precedes_any_resolver_or_http_constructor(self):
        f=self.fixture();request=f.service.inspect(f.request_id)['request']
        unsafe=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT);unsafe.check_hostname=False;unsafe.verify_mode=ssl.CERT_NONE
        with patch('app.core.groq_proposal_transport.os.environ',{}), \
                patch('ssl.create_default_context',return_value=unsafe), \
                patch.object(GroqOneShotTransport,'_resolve_credential',side_effect=AssertionError('credential lookup')) as lookup, \
                patch('httpx.AsyncHTTPTransport',side_effect=AssertionError('unsafe TLS reached HTTP')) as constructor:
            observation=GroqOneShotTransport()._exchange(request['policy'],
                f.workspace.get(request['wire_digest']),None,connect_seconds=5,read_seconds=10,
                overall_seconds=1,envelope_limit=65536,cancelled=None,late_receipt=None,
                access=object(),provenance='mock_native')
        self.assertEqual('PROVIDER_TLS_INITIALIZATION_UNSAFE',observation.code)
        self.assertEqual((0,0),(lookup.call_count,constructor.call_count))

    def test_late_receipt_survives_exhausted_recovery_quota_and_replay(self):
        f=self.fixture(deadline=1);release=threading.Event();done=threading.Event()
        self.addCleanup(lambda:done.wait(5));self.addCleanup(release.set)
        raw=Path(f.response).read_bytes()
        async def resistant(request):
            try:await asyncio.Event().wait()
            except asyncio.CancelledError:await asyncio.to_thread(release.wait,5)
            return httpx.Response(200,content=raw)
        def checkpoint(stage):
            if stage=='late_evidence_persisted':done.set()
        with patch.object(f.service,'_checkpoint',side_effect=checkpoint):
            f.simulate(resistant)
            for _ in range(2):f.service.recover(f.request_id,str(uuid4()),f.context)
            with self.assertRaises(GenerationError) as caught:f.service.recover(f.request_id,str(uuid4()),f.context)
            self.assertEqual('MODEL_CLOSING_QUOTA_EXHAUSTED',caught.exception.code)
            release.set();self.assertTrue(done.wait(5),'late receipt missing after recovery quota exhaustion')
        with closing(sqlite3.connect(f.service.path)) as con:
            commands=[(json.loads(c),json.loads(r)) for c,r in con.execute('SELECT content,result FROM commands')]
        late=[(c,r) for c,r in commands if c['operation']=='receipt' and c['arguments']['digest']==proposal_digest(raw)]
        self.assertEqual(1,len(late));command,result=late[0]
        self.assertTrue(result['quarantined']);self.assertEqual(140,result['usage']['input_tokens'])
        observation=HTTPObservation(raw,'HTTP_RESPONSE_RECEIVED',command['arguments']['elapsed'],'mock_native',len(raw))
        with self.assertRaises(GenerationError):f.service._receipt(f.request_id,0,observation,f.context,late=True)
        state=f.simulate(lambda _:self.fail('late replay redispatched'))['state']
        self.assertIsNone(state['candidate_digest']);self.assertEqual(10000,state['held']['cost_microunits'])
        self.assertEqual(1,f.resolver.calls)
        with closing(sqlite3.connect(f.service.path)) as con:
            self.assertEqual(len(commands),con.execute('SELECT count(*) FROM commands').fetchone()[0])

    def test_late_receipt_atomically_fences_active_owner_without_recovery_slots(self):
        f=self.fixture()
        for _ in range(2):f.service.recover(f.request_id,str(uuid4()),f.context)
        f.service.reserve(f.request_id,str(uuid4()),f.context)
        f.service.launch(f.request_id,str(uuid4()),f.context)
        observation=HTTPObservation(Path(f.response).read_bytes(),'HTTP_RESPONSE_RECEIVED',1200,'mock_native')
        with self.assertRaises(GenerationError) as caught:f.service._receipt(f.request_id,0,observation,f.context,late=True)
        self.assertEqual('MODEL_STALE_OWNER',caught.exception.code)
        state=f.service.inspect(f.request_id)['state']
        self.assertEqual(('uncertain',1),(state['status'],state['owner_epoch']))
        self.assertIsNone(state['candidate_digest']);self.assertEqual(10000,state['held']['cost_microunits'])
        with self.assertRaises(GenerationError):f.service._receipt(f.request_id,0,observation,f.context,late=True)
        self.assertEqual(1,f.service.inspect(f.request_id)['state']['owner_epoch'])
        f.simulate(lambda _:self.fail('fenced owner redispatched'))
        self.assertEqual(0,f.resolver.calls)

    def test_malformed_error_codes_keep_usage_and_valid_header_correlation(self):
        for kind in ([],{},True,42,None,'unknown','invalid_api_key'):
            with self.subTest(kind=kind):
                f=self.fixture();correlation='req_review123456'
                raw=proposal_bytes(dict(id={'invalid':True},error=dict(code=kind,message='DISCARD_PROVIDER_MESSAGE'),
                    usage=dict(prompt_tokens=321,completion_tokens=123,total_tokens=444)))
                state=f.simulate(lambda _:httpx.Response(200,content=raw,headers={'x-request-id':correlation}))['state']
                self.assertEqual('PROVIDER_AUTH_REJECTED' if kind=='invalid_api_key' else 'PROVIDER_HTTP_REJECTED',state['code'])
                self.assertEqual((321,123,444),tuple(state['usage'][key] for key in ('input_tokens','output_tokens','total_tokens')))
                self.assertEqual(correlation,state['usage']['provider_request_id'])
                self.assertIsNone(state['candidate_digest']);self.assertEqual(10000,state['held']['cost_microunits'])
                self.absent(f,b'DISCARD_PROVIDER_MESSAGE',f.secret.encode())
