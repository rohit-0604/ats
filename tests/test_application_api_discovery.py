"""Actual loopback HTTP/new process API profile; no RealWorld target or credentials."""
import copy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import time
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.baseline_contracts import canonical_bytes, M0Error
from app.application_api_contracts import ApplicationAPIClaimV1
from app.core.application_api_discovery import prepare_view, packet_digest
from app.core.product_workflow import ProductWorkflow
from app.core.product_workspace import ProductWorkspace, byte_digest
from app.product_contracts import ProductError
from discovery_fixture_support import FixtureProject


class ApplicationAPIDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(prefix='ats_application_api_');self.addCleanup(self.folder.cleanup)
        self.sessions={actor:'Token '+uuid4().hex+'.'+uuid4().hex+'.'+uuid4().hex for actor in ('member_a','member_b')}
        self.hits=[];self.mode='valid';self.on_identity=None;self.returned_tokens={}
        test=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                actor=next((key for key,value in test.sessions.items() if self.headers.get('Authorization')==value),None)
                test.hits.append((actor,self.path))
                status=200
                if actor is None: status=401;value={'errors':{'token':['invalid']}}
                elif self.path=='/api/user':
                    if test.on_identity: test.on_identity()
                    value={'user':dict(id=1 if actor=='member_a' else 2,username=actor,email=actor+'@example.invalid',
                        token=test.sessions[actor][6:],bio=None,image=None)}
                    if test.mode=='new_token_echo':
                        test.returned_tokens[actor]=uuid4().hex+'.'+uuid4().hex+'.'+uuid4().hex
                        value['user']['token']=test.returned_tokens[actor]
                    if test.mode=='wrong_identity': value['user']['username']='wrong_member'
                    if test.mode=='401': status=401
                elif self.path=='/api/articles/returned-slug':
                    value={'article':dict(slug='returned-slug',title='Fixture title',description='Fixture description',body='Fixture body',
                        author=dict(username='member_a',bio=None,image=None,following=False),tagList=[],
                        createdAt='2026-11-09T00:00:00Z',updatedAt='2026-11-09T00:00:00Z',favorited=False,favoritesCount=0)}
                    if test.mode=='mismatch': value['article']['body']='Actual wrong body'
                    if test.mode=='echo': value['article']['body']=test.sessions[actor][6:]
                    if test.mode=='new_token_echo': value['article']['body']=test.returned_tokens[actor]
                else: status=404;value={'errors':{'article':['not found']}}
                if test.mode=='redirect': status=302
                raw=json.dumps(value).encode();self.send_response(status)
                self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)))
                if status==302: self.send_header('Location','http://127.0.0.2:1/escape')
                self.end_headers();self.wfile.write(raw)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.addCleanup(self.close)
        # Existing generic fixture creates/approves only an isolated test baseline.
        self.project=FixtureProject(self.folder.name,self)
        self.flow=self.project.flow;self.workspace=self.project.workspace
        self.source=copy.deepcopy(self.project.onboarding)
        baseline=self.workspace.snapshot(self.source['baseline_digest'])
        actors=[dict(actor_ref=row['actor_ref'],identity_ref=row['identity_ref'],session_ref=row['session_ref'],
            expected_username=row['actor_ref']) for row in self.source['actors']]
        api_origin='http://127.0.0.1:'+str(self.server.server_port)
        expected=dict(title='Fixture title',description='Fixture description',body='Fixture body',tagList=[],author_username='member_a')
        sequence=[('POST','/api/users',201),('POST','/api/users/login',200),('GET','/api/user',200)]*2+[
            ('POST','/api/articles',201),('GET','/api/articles/returned-slug',200)]
        self.receipt=dict(schema_version=1,status='seeded',baseline_digest=baseline.digest,m0_sequence=1,
            api_origin=api_origin,image_digest='sha256:'+'1'*64,dataset_digest='sha256:'+'2'*64,
            reset_policy_digest='sha256:'+'3'*64,setup_authorization_ref='sha256:'+'4'*64,
            setup=dict(run_id='controlled_fixture',status='seeded',api_origin=api_origin,
                baseline_digest=baseline.digest,api_commit='5'*40,returned_slug='returned-slug',expected_article=expected,actors=actors,
                requests=8,response_bytes=8,events=[dict(method=m,path=p,status=s,body_bytes=1) for m,p,s in sequence],generated_tests_executed=False))
        prepared=prepare_view(self.source,self.receipt,baseline)
        self.onboarding=prepared['onboarding'];self.scope=prepared['scope'];self.review_id=str(uuid4())
        self.private=self.project.private
        for value in self.private.values(): value['header_name']='Authorization';value['header_value']=self.sessions[value['actor_ref']]

    def close(self):
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=3)

    def review(self):
        for name,value in [('api-onboarding.json',self.onboarding),('api-scope.json',self.scope),
                           ('api-source.json',self.source),('api-receipt.json',self.receipt)]:
            (Path(self.folder.name)/name).write_bytes(canonical_bytes(value))
        digest=packet_digest(self.onboarding,self.scope,self.source,self.receipt)
        return self.flow.review_application_api(*(str(Path(self.folder.name)/name) for name in
            ('api-onboarding.json','api-scope.json','api-source.json','api-receipt.json')),digest,self.review_id)

    def run_observation(self):
        return self.flow.discover_application_api(self.review_id,lambda key:self.private[key])

    def rebind_receipt(self):
        reference=byte_digest(canonical_bytes(self.receipt))
        self.scope['setup_receipt_digest']=reference
        for item in self.onboarding['optional_context']:
            if item['kind']=='traces': item['content_digest']=reference
        self.scope['onboarding_digest']=byte_digest(canonical_bytes(self.onboarding))

    def test_real_http_two_token_actors_no_role_no_browser_and_replay_without_effects(self):
        self.review();result=self.run_observation()
        self.assertEqual('completed',result['status'],result['code']);self.assertEqual(6,result['requests_sent'])
        self.assertEqual(6,len(self.hits));self.assertEqual(0,result['browser_contexts']);self.assertFalse(result['criterion_pass_claimed'])
        identities=[event for event in result['events'] if event['kind']=='identity']
        self.assertEqual(4,len(identities));self.assertTrue(all(set(event['projection'])=={'username'} for event in identities))
        actual=[event for event in result['events'] if event['code']=='API_PROJECTION_OBSERVED']
        self.assertEqual(['member_a','member_b'],[event['actor_ref'] for event in actual])
        self.assertTrue(all(event['projection']['matches_expected_content'] for event in actual))
        for private in self.sessions.values():
            self.assertNotIn(private[6:],json.dumps(result))
            self.assertFalse(any(private[6:].encode() in path.read_bytes() for path in self.workspace.root.iterdir() if path.is_file()))
        reopened=ProductWorkflow(ProductWorkspace(self.workspace.root))
        with patch('app.core.application_api_discovery.subprocess.run',side_effect=AssertionError('RESEND_FORBIDDEN')):
            replay=reopened.discover_application_api(self.review_id,lambda key:self.fail('Replay resolved session'))
        self.assertEqual(result,replay);self.assertEqual(6,len(self.hits))

    def test_wrong_identity_redirect_and_401_stop_before_article(self):
        for mode in ('wrong_identity','redirect','401'):
            self.mode=mode;self.review_id=str(uuid4());self.hits.clear();self.review()
            result=self.run_observation();self.assertEqual('denied',result['status'])
            self.assertTrue(all(path=='/api/user' for _,path in self.hits));self.assertEqual(1,len(self.hits))

    def test_actual_content_mismatch_is_retained_without_approval_or_hidden_oracle_change(self):
        self.mode='mismatch';self.review();result=self.run_observation()
        self.assertEqual('APPLICATION_API_CONTENT_MISMATCH',result['code'])
        rows=[event for event in result['events'] if event['code']=='API_PROJECTION_OBSERVED']
        self.assertTrue(all(event['projection']['body']=='Actual wrong body' for event in rows))
        self.assertTrue(all(not event['projection']['matches_expected_content'] for event in rows))
        self.assertEqual('Fixture body',self.scope['expected_article']['body'])

    def test_private_echo_is_denied_and_never_exported(self):
        self.mode='echo';self.review();result=self.run_observation()
        self.assertEqual('denied',result['status']);self.assertEqual('REALWORLD_PRIVATE_PROJECTION_DENIED',result['code'])
        self.assertFalse(any(event['code']=='API_PROJECTION_OBSERVED' for event in result['events']))

    def test_newly_signed_response_token_is_private_across_later_reads_without_refresh(self):
        self.mode='new_token_echo';self.review();result=self.run_observation()
        self.assertEqual('denied',result['status']);self.assertEqual('REALWORLD_PRIVATE_PROJECTION_DENIED',result['code'])
        self.assertTrue(all(actor is not None for actor,_ in self.hits))
        for value in self.returned_tokens.values(): self.assertNotIn(value,json.dumps(result))
        self.assertFalse(any(event['code']=='API_PROJECTION_OBSERVED' for event in result['events']))

    def test_routes_origins_method_budget_projection_and_actor_mutations_deny_before_effects(self):
        original=copy.deepcopy(self.scope)
        mutations=[lambda value:value['reads'][0].update(path='/api/tags'),
            lambda value:value['reads'][0].update(method='POST'),lambda value:value.update(max_requests=7),
            lambda value:value['reads'][0].update(projection=['/user/token']),
            lambda value:value['actors'][0].update(session_ref=value['actors'][1]['session_ref']),
            lambda value:value['pins'][0].update(ipv4='127.0.0.2'),
            lambda value:value.update(visit_rule_ids=['unknown','also_unknown'])]
        for mutation in mutations:
            self.scope=copy.deepcopy(original);mutation(self.scope)
            with self.assertRaises((M0Error,ProductError)): self.review()
            self.assertEqual([],self.hits)

    def test_setup_receipt_extra_private_fields_are_rejected_before_custody(self):
        self.receipt['token']='must-not-be-stored'
        self.rebind_receipt()
        with self.assertRaises(ProductError): self.review()
        self.assertEqual([],self.hits)
        self.assertFalse(any(b'must-not-be-stored' in path.read_bytes() for path in self.workspace.root.iterdir() if path.is_file()))

    def test_receipt_boolean_version_cannot_be_treated_as_integer_v1(self):
        self.receipt['schema_version']=True
        self.rebind_receipt()
        with self.assertRaises(ProductError) as caught:self.review()
        self.assertEqual('APPLICATION_API_SETUP_RECEIPT_INVALID',caught.exception.code)
        self.assertEqual([],self.hits)
        self.assertFalse((self.workspace.root/('application-api-review-'+self.review_id+'.json')).exists())

    def test_fixture_review_cannot_be_promoted_and_missing_claim_outcome_never_resends(self):
        self.project.review()
        with self.assertRaises((M0Error,ProductError)): self.flow.discover_application_api(self.project.review_id,lambda key:self.fail('No lookup'))
        self.review();self.run_observation();count=len(self.hits)
        (self.workspace.root/('application-api-result-'+self.review_id+'.json')).unlink()
        with self.assertRaises(ProductError) as found:self.run_observation()
        self.assertEqual('APPLICATION_API_PREVIOUS_ATTEMPT_UNKNOWN',found.exception.code);self.assertEqual(count,len(self.hits))

    def test_expired_cross_actor_or_bearer_sessions_cannot_send(self):
        original=copy.deepcopy(self.private)
        for mode in ('expired','cross_actor','bearer'):
            self.private=copy.deepcopy(original);self.review_id=str(uuid4());self.review();self.hits.clear()
            values=list(self.private.values())
            if mode=='expired': values[0]['expires_at']=int(time.time())-1
            elif mode=='cross_actor': values[0]['header_value']=values[1]['header_value']
            else: values[0]['header_value']='Bearer '+values[0]['header_value'][6:]
            result=self.run_observation();self.assertIn(result['status'],('denied','unknown'));self.assertEqual([],self.hits)

    def test_m0_revocation_between_identity_reads_fences_all_later_requests(self):
        self.review()
        def revoke():
            if len(self.hits)==2:
                store=self.workspace.baseline;project=self.workspace.binding.project.project_id
                store.record_review(dict(schema_version=1,project_id=project,subject_digest=self.source['baseline_digest'],
                    decision='revoke',request_id=str(uuid4()),reason='Controlled mid-operation revocation',expected_sequence=1),
                    store.local_context(project))
        self.on_identity=revoke
        result=self.run_observation()
        self.assertEqual('DISCOVERY_BASELINE_AUTHORITY_CHANGED',result['code'])
        self.assertEqual(2,len(self.hits));self.assertTrue(all(path=='/api/user' for _,path in self.hits))

    def test_total_body_limit_stops_with_attributed_denial_and_one_detection_byte(self):
        self.scope['max_total_bytes']=128;self.review();result=self.run_observation()
        self.assertEqual('DISCOVERY_RESPONSE_BUDGET',result['code'])
        self.assertEqual(129,result['response_bytes']);self.assertEqual(1,len(self.hits))
        self.assertEqual('member_a',result['events'][-1]['actor_ref'])
        self.assertEqual('member-a-identity',result['events'][-1]['rule_id'])

    def test_tampered_original_child_deadline_cannot_send_or_mint_a_new_attempt(self):
        record=self.review();deadline=time.perf_counter_ns()+10000000000
        claim=ApplicationAPIClaimV1(schema_version=1,review=record,deadline_counter_ns=deadline)
        path=self.workspace.root/('application-api-claim-'+self.review_id+'.json');path.write_bytes(canonical_bytes(claim))
        payload=dict(workspace_root=str(self.workspace.root),review=record,onboarding=self.onboarding,scope=self.scope,
                     sessions=list(self.private.values()),deadline_counter_ns=deadline+1000000000)
        result=subprocess.run([sys.executable,'-B','-m','app.application_api_child'],cwd=Path(__file__).resolve().parents[1],
            input=canonical_bytes(payload),capture_output=True,timeout=15)
        self.assertEqual(2,result.returncode);self.assertEqual(b'',result.stdout);self.assertEqual(b'',result.stderr)
        self.assertEqual([],self.hits)
        self.assertFalse((self.workspace.root/('application-api-launch-'+self.review_id+'.json')).exists())


if __name__=='__main__': unittest.main()
