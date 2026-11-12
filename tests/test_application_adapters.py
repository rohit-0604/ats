"""Two independent scripted wire contracts. No target, generated code or native HTTP."""
import copy
import json
import subprocess
import sys
import time
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from uuid import NAMESPACE_URL, uuid5

import httpx

from app.adapters.application_profiles import load_profile
from app.application_adapter_contracts import ApplicationProfileV1
from app.core.baseline_review import freeze_baseline, validate_draft
from app.core.application_adapters import (
    ControlledApplicationPort, OfflineScope, SessionBinding, capture_response,
    inspect_profile, prepare_request, profile_digest,
)
from app.core.failure_diagnosis import classify_failure
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.diagnosis_contracts import FailureObservationV1
from app.product_contracts import ProductError

ROOT = Path(__file__).resolve().parents[1]


class ApplicationAdapterTests(unittest.TestCase):
    def setUp(self):
        self.p = load_profile('vikunja-task-v1')
        self.scope = OfflineScope('fixture-run', profile_digest(self.p), 'http://target.invalid', 'a',
                                  tuple(op.key for op in self.p.operations), 16, time.time()+60)
        self.session = SessionBinding(self.scope.profile_digest, self.scope.origin, 'a', self.scope.scope_id,
                                      time.time()+60, 'fixture-session-a')

    def assertCode(self, code, fn):
        with self.assertRaises(ProductError) as error: fn()
        self.assertEqual(code, error.exception.code)

    def test_two_profiles_share_one_interface_but_distinct_auth_and_wire(self):
        for name, header, body in [('realworld-article-v1', 'Token fixture-session-a', {'user': {'email': 'a@fixture.invalid', 'password': 'fixture-password'}}),
                                   ('vikunja-task-v1', 'Bearer fixture-session-a', {'username': 'fixture_a', 'password': 'fixture-password'})]:
            with self.subTest(name=name):
                p = load_profile(name)
                s = replace(self.scope, profile_digest=profile_digest(p))
                values = {'email': 'a@fixture.invalid', 'password': 'fixture-password'} if name.startswith('realworld') else {'username': 'fixture_a', 'password': 'fixture-password'}
                self.assertEqual(body, prepare_request(p, s, 'login', values).body)
                session = replace(self.session, profile_digest=s.profile_digest)
                self.assertEqual(header, prepare_request(p, s, 'identity', {}, session).headers['Authorization'])
                self.assertFalse(inspect_profile(name)['execution_authorized'])

    def test_numeric_resource_capture_is_not_coerced_to_slug_or_string(self):
        self.assertEqual({'task_id': 501}, capture_response(self.p, 'create_task', {'id': 501}))
        for invalid in ('501', True, 0, -1, 2**53):
            self.assertCode('ADAPTER_CAPTURE_TYPE', lambda: capture_response(self.p, 'create_task', {'id': invalid}))
        p = load_profile('realworld-article-v1')
        self.assertEqual({'slug': 'returned-slug'}, capture_response(p, 'create_article', {'article': {'slug': 'returned-slug'}}))
        self.assertCode('ADAPTER_CAPTURE_MISSING', lambda: capture_response(p, 'create_article', {'slug': 'wrong-envelope'}))

    def test_realworld_create_update_and_delete_keep_original_envelopes(self):
        p=load_profile('realworld-article-v1')
        scope=replace(self.scope,profile_digest=profile_digest(p),operation_keys=tuple(o.key for o in p.operations))
        session=replace(self.session,profile_digest=scope.profile_digest)
        expected=[('POST','/api/articles',{'article':{'title':'Title','description':'Description','body':'Original'}},201,
                   {'article':{'slug':'returned-slug','title':'Title','body':'Original'}}),
                  ('PUT','/api/articles/returned-slug',{'article':{'body':'Changed'}},403,{'errors':{'article':['forbidden']}}),
                  ('DELETE','/api/articles/returned-slug',{},204,{})]
        calls=[]
        def callback(request):
            method,path,body,status,response=expected[len(calls)]
            self.assertEqual((method,path),(request.method,request.url.path))
            self.assertEqual(body,json.loads(request.content) if request.content else {})
            self.assertEqual('Token fixture-session-a',request.headers['authorization'])
            calls.append(request);return httpx.Response(status,json=response) if response else httpx.Response(status)
        port=ControlledApplicationPort(p,scope,httpx.MockTransport(callback))
        status,body=port.request('create_article',{'title':'Title','description':'Description','text':'Original'},session)
        self.assertEqual(201,status)
        resource=capture_response(p,'create_article',body)
        self.assertEqual((403,{'errors':{'article':['forbidden']}}),port.request('update_article',{**resource,'text':'Changed'},session))
        self.assertEqual((204,{}),port.request('delete_article',resource,session))
        self.assertEqual(3,len(calls))

    def test_source_spec_and_wire_operations_are_consistent(self):
        source = json.loads((ROOT/'examples/applications/vikunja/source-contract.json').read_text())
        for op in self.p.operations:
            route = op.path.removeprefix('/api/v1').replace('{task_id}', '{id}').replace('{project_id}', '{id}')
            self.assertIn(op.method.lower(), source['paths'][route])
        self.assertEqual(source['revision'], self.p.revision)
        self.assertEqual(source['authorization'], self.p.authorization_scheme)

    def test_source_change_denies_profile_loading(self):
        from app.adapters import application_profiles
        original = application_profiles.read_bounded
        def changed(path):
            raw = original(path)
            return raw+b'\n' if str(path).endswith('source-contract.json') else raw
        with patch.object(application_profiles, 'read_bounded', side_effect=changed):
            self.assertCode('ADAPTER_SOURCE_CHANGED', lambda: load_profile('vikunja-task-v1'))

    def test_unregistered_and_changed_profiles_are_rejected(self):
        self.assertCode('APPLICATION_PROFILE_UNSUPPORTED', lambda: load_profile('../../private'))
        value = self.p.model_dump(mode='json');value['authorization_scheme'] = 'Token'
        p = ApplicationProfileV1.model_validate(value)
        self.assertCode('APPLICATION_PROFILE_CHANGED', lambda: prepare_request(p, self.scope, 'identity', {}, self.session))

    def test_scope_actor_origin_profile_and_expiry_denials_make_zero_calls(self):
        sent=[]
        changes=[dict(actor='b'),dict(origin='http://other.invalid'),dict(scope_id='foreign-run'),
                 dict(profile_digest='sha256:'+'0'*64),dict(expires_at_epoch=time.time()-1),dict(value='bad\r\nheader'),
                 dict(value=None),dict(expires_at_epoch='invalid')]
        port = ControlledApplicationPort(self.p, self.scope, httpx.MockTransport(lambda r: sent.append(r)))
        for fields in changes:
            self.assertCode('ADAPTER_SESSION_DENIED', lambda: port.request('identity', {}, replace(self.session, **fields)))
        self.assertEqual([], sent)
        self.assertEqual(0, port.calls)

    def test_expired_scope_and_operation_deny_before_callback(self):
        for scope in (replace(self.scope, expires_at_epoch=time.time()-1), replace(self.scope, request_limit=True),
                      replace(self.scope, expires_at_epoch=float('nan')), replace(self.scope, operation_keys=()),
                      replace(self.scope, expires_at_epoch='invalid')):
            self.assertCode('ADAPTER_SCOPE_DENIED', lambda: prepare_request(self.p, scope, 'identity', {}, self.session))

    def test_unknown_operation_and_binding_keys_fail_closed(self):
        self.assertCode('APPLICATION_OPERATION_UNSUPPORTED', lambda: prepare_request(self.p, replace(self.scope,operation_keys=('unknown',)), 'unknown', {}, self.session))
        self.assertCode('ADAPTER_BINDING_MISMATCH', lambda: prepare_request(self.p, self.scope, 'read_task', {'task_id':501,'extra':'ignored'}, self.session))
        self.assertCode('ADAPTER_BINDING_MISMATCH', lambda: prepare_request(self.p, self.scope, 'read_task', {}, self.session))

    def test_resource_injection_and_wrong_types_denied(self):
        for bad in ('../secrets', '//evil.invalid', '501', True, -1):
            self.assertCode('ADAPTER_BINDING_TYPE', lambda: prepare_request(self.p, self.scope, 'read_task', {'task_id':bad}, self.session))
        p = load_profile('realworld-article-v1');scope=replace(self.scope,profile_digest=profile_digest(p),operation_keys=('read_article',))
        session=replace(self.session,profile_digest=scope.profile_digest)
        for bad in ('../secrets', '.', '..', 'back\\slash'):
            self.assertCode('ADAPTER_RESOURCE_DENIED', lambda: prepare_request(p, scope, 'read_article', {'slug':bad}, session))

    def test_returned_string_resource_is_encoded_without_guessing_slug_format(self):
        p=load_profile('realworld-article-v1')
        scope=replace(self.scope,profile_digest=profile_digest(p),operation_keys=('read_article',))
        session=replace(self.session,profile_digest=scope.profile_digest)
        r=prepare_request(p,scope,'read_article',{'slug':'caf\u00e9 !?redirect=1'},session)
        self.assertEqual('http://target.invalid/api/articles/caf%C3%A9%20%21%3Fredirect%3D1',r.url)

    def test_native_transport_and_real_destinations_denied(self):
        self.assertCode('ADAPTER_CONTROLLED_TRANSPORT_REQUIRED', lambda: ControlledApplicationPort(self.p, self.scope, httpx.HTTPTransport()))
        self.assertCode('ADAPTER_CONTROLLED_TRANSPORT_REQUIRED', lambda: ControlledApplicationPort(self.p, replace(self.scope,origin='http://127.0.0.1:3456'), httpx.MockTransport(lambda _: None)))
        for origin in ('http://user:password@target.invalid', 'http://target.invalid/path', 'http://target.invalid\\evil'):
            self.assertCode('ADAPTER_ORIGIN_DENIED', lambda: prepare_request(self.p, replace(self.scope,origin=origin), 'identity', {}, self.session))

    def test_timeout_unknown_receipt_is_terminal_and_never_retried(self):
        calls=[]
        def timeout(request):
            calls.append(request);raise httpx.ReadTimeout('private contents must not escape')
        port=ControlledApplicationPort(self.p,self.scope,httpx.MockTransport(timeout))
        self.assertCode('ADAPTER_RESPONSE_UNCERTAIN',lambda:port.request('identity',{},self.session))
        self.assertCode('ADAPTER_ATTEMPT_CLOSED',lambda:port.request('identity',{},self.session))
        self.assertEqual(1,len(calls))

    def test_redirect_malformed_oversize_and_rate_limit_do_not_follow_or_retry(self):
        for response in (httpx.Response(302,headers={'location':'https://outside.invalid'}),httpx.Response(200,content=b'bad json'),
                         httpx.Response(200,content=b'{"id":1,"id":2}'),
                         httpx.Response(200,content=b'x'*65537),httpx.Response(429,json={}),httpx.Response(503,json={})):
            calls=[]
            def callback(request): calls.append(request);return response
            port=ControlledApplicationPort(self.p,self.scope,httpx.MockTransport(callback))
            try: port.request('identity',{},self.session)
            except ProductError: pass
            self.assertTrue(port.terminal)
            self.assertCode('ADAPTER_ATTEMPT_CLOSED',lambda:port.request('identity',{},self.session))
            self.assertEqual(1,len(calls))

    def test_budget_denies_the_next_request_before_callback(self):
        scope=replace(self.scope,request_limit=1)
        port=ControlledApplicationPort(self.p,scope,httpx.MockTransport(lambda _:httpx.Response(200,json={'id':1})))
        self.assertEqual((200,{'id':1}),port.request('identity',{},self.session))
        self.assertCode('ADAPTER_ATTEMPT_CLOSED',lambda:port.request('identity',{},self.session))
        self.assertEqual(1,port.calls)

    def test_private_values_are_absent_from_repr_and_inspection(self):
        private='PRIVATE_SENTINEL'
        r=prepare_request(self.p,self.scope,'login',{'username':'fixture_a','password':private})
        self.assertNotIn(private,repr(r))
        self.assertNotIn(private,repr(replace(self.session,value=private)))
        self.assertNotIn(private,json.dumps(inspect_profile(self.p.profile_id)))

    def test_pending_source_backed_baseline_uses_existing_m0_contract(self):
        draft=validate_draft((ROOT/'examples/applications/vikunja/baseline.draft.json').read_bytes())
        frozen=freeze_baseline(draft)
        expected=json.loads((ROOT/'examples/applications/vikunja/independent-expectations.json').read_text())
        self.assertEqual(5,len(frozen.criteria))
        self.assertEqual({c.criterion_id:c.expected_outcome for c in frozen.criteria},{c['criterion_id']:c['expected'] for c in expected['cases']})
        self.assertTrue(all(c.origin=='inferred' for c in frozen.criteria))
        self.assertFalse(expected['approved'])

    def test_cli_inspects_both_profiles_without_creating_a_workspace(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            workspace=Path(folder)/'absent'
            for profile in ('realworld-article-v1','vikunja-task-v1'):
                result=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(workspace),
                                       'inspect-application-profile','--profile',profile],cwd=ROOT,capture_output=True,text=True,timeout=20)
                self.assertEqual(0,result.returncode,result.stderr)
                self.assertFalse(json.loads(result.stdout)['execution_authorized'])
            self.assertFalse(workspace.exists())

    def test_vikunja_business_workflow_uses_independent_wire_transcript(self):
        # Scripted source-contract responses, not a running demo application. No
        # response is manufactured by reading the adapter's request templates.
        transcript=[
            ('register','POST','/api/v1/register','a',{'username':'fixture_a','email':'a@fixture.invalid','password':'fixture-password'},200,{'id':1,'username':'fixture_a'}),
            ('register','POST','/api/v1/register','b',{'username':'fixture_b','email':'b@fixture.invalid','password':'fixture-password'},200,{'id':2,'username':'fixture_b'}),
            ('login','POST','/api/v1/login','a',{'username':'fixture_a','password':'fixture-password'},200,{'token':'session-a'}),
            ('login','POST','/api/v1/login','b',{'username':'fixture_b','password':'fixture-password'},200,{'token':'session-b'}),
            ('identity','GET','/api/v1/user','a',{},200,{'id':1,'username':'fixture_a'}),
            ('identity','GET','/api/v1/user','b',{},200,{'id':2,'username':'fixture_b'}),
            ('create_project','PUT','/api/v1/projects','a',{'title':'Fixture project'},201,{'id':314,'title':'Fixture project'}),
            ('create_task','PUT','/api/v1/projects/314/tasks','a',{'title':'Original task'},201,{'id':501,'project_id':314,'title':'Original task'}),
            ('read_task','GET','/api/v1/tasks/501','a',{},200,{'id':501,'project_id':314,'title':'Original task'}),
            ('update_task','POST','/api/v1/tasks/501','b',{'title':'Forbidden change'},403,{'message':'Forbidden'}),
            ('read_task','GET','/api/v1/tasks/501','a',{},200,{'id':501,'project_id':314,'title':'Original task'}),
            ('delete_task','DELETE','/api/v1/tasks/501','a',{},200,{'message':'Successfully deleted.'}),
            ('read_task','GET','/api/v1/tasks/501','a',{},404,{'message':'Not found'}),
            ('delete_project','DELETE','/api/v1/projects/314','a',{},200,{'message':'Successfully deleted.'}),
        ]
        current=[None];sent=[]
        def callback(request):
            op,method,path,actor,body,status,response=current[0]
            self.assertEqual((method,path),(request.method,request.url.path))
            self.assertEqual(body,json.loads(request.content) if request.content else {})
            self.assertEqual(None if op in ('register','login') else 'Bearer session-'+actor,request.headers.get('authorization'))
            sent.append((method,path));return httpx.Response(status,json=response)
        port=ControlledApplicationPort(self.p,self.scope,httpx.MockTransport(callback))
        captured={};sessions={}
        for row in transcript:
            current[0]=row;op,_,_,actor,body,status,response=row
            scope=replace(self.scope,actor=actor);port.scope=scope
            if op=='register': values=body
            elif op=='login': values=body
            elif op=='create_project': values=body
            elif op=='create_task': values={'project_id':captured['project_id'],**body}
            elif op=='update_task': values={'task_id':captured['task_id'],**body}
            elif op in ('read_task','delete_task'): values={'task_id':captured['task_id']}
            elif op=='delete_project': values={'project_id':captured['project_id']}
            else: values={}
            observed_status,observed=port.request(op,values,sessions.get(actor) if op not in ('register','login') else None)
            self.assertEqual(status,observed_status)
            self.assertEqual(response,observed)
            captures=capture_response(self.p,op,observed)
            if op=='login':sessions[actor]=replace(self.session,actor=actor,value=captures['session'])
            else:captured.update(captures)
        self.assertEqual(14,len(sent))
        self.assertNotEqual(sessions['a'].value,sessions['b'].value)
        self.assertEqual({'project_id':314,'task_id':501},captured)

    def test_second_domain_failure_enters_existing_diagnosis_and_abstains(self):
        draft=freeze_baseline(validate_draft((ROOT/'examples/applications/vikunja/baseline.draft.json').read_bytes()))
        criterion=next(c for c in draft.criteria if 'B attempts' in (c.action or ''))
        uid=lambda k:str(uuid5(NAMESPACE_URL,'controlled-adapter/'+k))
        port=ControlledApplicationPort(self.p,self.scope,httpx.MockTransport(lambda _:httpx.Response(200,json={'id':501,'title':'Forbidden change'})))
        observed_status,body=port.request('update_task',{'task_id':501,'title':'Forbidden change'},self.session)
        digest=proposal_digest(proposal_bytes(body))
        o=FailureObservationV1.model_validate(dict(schema_version=1,observation_id=uid('observation'),run_id=uid('run'),project_id=draft.project_id,
            baseline_digest=draft.digest,parent_package_digest=digest,criterion_id=criterion.criterion_id,test_id=uid('test'),
            oracle_digest=proposal_digest(criterion.expected_outcome.encode()),oracle_text=criterion.expected_outcome,
            build_digest=digest,environment_digest=digest,artifact_digest=digest,fixture_class_digest=digest,
            source='controlled_offline_fixture',custody='fixture_only',original_failure='Non-member task update unexpectedly succeeded',
            operation='POST task update as unrelated member',requested_resource='/api/v1/tasks/501',intended_resource='/api/v1/tasks/501',
            actor_verified=True,target_ready=True,transport_error=None,checks=[dict(name='update.status',expected=403,observed=observed_status,passed=observed_status==403)],
            evidence=[dict(kind='probe_report',digest=digest,pointer='scripted_fixture')]))
        result=classify_failure(dict(schema_version=1,observation=o,controls=[],interventions=[]))
        self.assertFalse(result['oracle_changed'])
        self.assertFalse(result['execution_authorized'])
        self.assertFalse(result['production_trust_qualified'])
        self.assertEqual('abstained',result['outcome'])
        self.assertEqual(['unknown'],[f['category'] for f in result['findings']])
