"""Real local HTTP/Chromium integration plus pure admission and replay denials."""
import copy,json,os
from pathlib import Path
import subprocess,sys,tempfile,time,unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from discovery_fixture_support import LocalApplication,FixtureProject
from app.baseline_contracts import M0Error,canonical_bytes
from app.core import scoped_discovery
from app.core.product_workflow import ProductWorkflow
from app.core.product_workspace import ProductWorkspace
from app.discovery_child import Observation,StaticHTMLGuard,contains_private
from app.product_contracts import ProductError

ROOT=Path(__file__).resolve().parents[1]


class ScopedDiscoveryTests(unittest.TestCase):
 def setUp(self):
  self.folder=tempfile.TemporaryDirectory(prefix='ats_scoped_');self.addCleanup(self.folder.cleanup)
  self.app=LocalApplication();self.app.__enter__();self.addCleanup(self.app.__exit__)
  self.project=FixtureProject(self.folder.name,self.app)

 def run_case(self,mode='plain',identity='valid'):
  self.app.mode=mode;self.app.identity_mode=identity
  self.project.review();return self.project.run()

 def no_mutation(self):
  self.assertEqual(0,self.app.mutations);self.assertEqual([],self.app.sentinel_hits)
  self.assertTrue(all(method=='GET' for method,_,_ in self.app.hits))

 def deny(self,code,call):
  with self.assertRaises((ProductError,M0Error)) as found:call()
  self.assertEqual(code,found.exception.code)

 def test_complete_real_browser_and_http_role_separated_observation_and_replay(self):
  result=self.run_case()
  self.assertEqual('completed',result['status'],result['code'])
  self.assertEqual(2,result['browser_contexts']);self.assertEqual(10,result['requests_sent'])
  self.assertEqual(10,len(self.app.hits));self.no_mutation()
  projections=[e for e in result['events'] if e['code']=='API_PROJECTION_OBSERVED']
  self.assertEqual(['member_a','member_b'],[e['projection']['/article/observer'] for e in projections])
  dom=[e for e in result['events'] if e['kind']=='dom']
  self.assertEqual(2,len(dom));self.assertIn('input[name="quantity"]',dom[0]['selectors'])
  size=len(self.app.hits)
  reopened=ProductWorkflow(ProductWorkspace(self.project.workspace.root))
  self.assertEqual(result,reopened.discover_fixture(self.project.review_id,lambda ref:self.fail('Replay resolved a session')))
  self.assertEqual(size,len(self.app.hits))
  for secret in self.app.sessions.values():
   self.assertNotIn(secret,json.dumps(result))
   self.assertFalse(any(secret.encode() in p.read_bytes() for p in self.project.workspace.root.iterdir() if p.is_file()))

 def test_failed_wrong_subject_wrong_role_and_challenge_never_fetch_protected_routes(self):
  for mode in ('failed','wrong-subject','wrong-role','challenge','redirect'):
   with self.subTest(mode=mode):
    self.app.hits.clear();self.app.identity_mode=mode;self.project.review()
    result=self.project.run()
    self.assertEqual('denied',result['status'])
    self.assertTrue(all(path=='/identity' for _,path,_ in self.app.hits))
    self.assertEqual(0,result['browser_contexts']);self.no_mutation()

 def test_expired_invalid_and_cross_actor_sessions_never_fall_back_to_guest(self):
  for session in self.project.private.values():session['expires_at']=1
  result=self.run_case();self.assertEqual('DISCOVERY_SESSION_EXPIRED',result['code'])
  self.assertEqual([],self.app.hits)
  for session in self.project.private.values():session['expires_at']=int(time.time())+120
  first=list(self.project.private.values())[0];first['header_value']='sid='+uuid4().hex
  self.project.review();result=self.project.run();self.assertEqual('DISCOVERY_AUTHENTICATION_REQUIRED',result['code'])
  self.assertTrue(all(p=='/identity' for _,p,_ in self.app.hits));self.no_mutation()

 def test_multi_cookie_and_shared_private_value_are_denied_before_network(self):
  private=list(self.project.private.values())
  private[0]['header_value']+='; other='+uuid4().hex
  self.project.review();result=self.project.run()
  self.assertEqual('DISCOVERY_SESSION_MISMATCH',result['code']);self.assertEqual([],self.app.hits)
  private[0]['header_value']=private[1]['header_value']
  self.project.review();result=self.project.run()
  self.assertEqual('DISCOVERY_SESSION_MISMATCH',result['code']);self.assertEqual([],self.app.hits)

 def test_resolver_error_never_exports_its_exception(self):
  self.project.review()
  def resolver(ref):raise ProductError('PRIVATE_SENTINEL_MUST_NOT_EXPORT')
  result=self.project.flow.discover_fixture(self.project.review_id,resolver)
  self.assertEqual('DISCOVERY_SESSION_RESOLUTION_FAILED',result['code'])
  self.assertNotIn('PRIVATE_SENTINEL',json.dumps(result));self.assertEqual([],self.app.hits)

 def test_redirect_frames_resource_hints_download_and_duplicate_attrs_stop(self):
  for mode in ('redirect','iframe','image','resource-hint','refresh','download','duplicate-refresh','challenge'):
   with self.subTest(mode=mode):
    self.app.hits.clear();self.app.mode=mode;self.project.review();result=self.project.run()
    self.assertEqual('denied',result['status'],result['code']);self.no_mutation()
    self.assertFalse(any(e['kind']=='dom' for e in result['events']))

 def test_scripts_forms_websocket_worker_and_webrtc_are_not_executed(self):
  result=self.run_case('script')
  self.assertEqual('completed',result['status'],result['code']);self.no_mutation()
  self.assertFalse(any('script-ran' in s for e in result['events'] for s in e['selectors']))

 def test_secret_echo_in_body_and_headers_is_not_hashed_or_exported(self):
  for mode in ('echo','header-echo'):
   with self.subTest(mode=mode):
    self.app.mode=mode;self.project.review();result=self.project.run()
    self.assertEqual('denied',result['status']);self.no_mutation()
    for secret in self.app.sessions.values():
     self.assertNotIn(secret,json.dumps(result))
     self.assertFalse(any(secret.encode() in p.read_bytes() for p in self.project.workspace.root.iterdir() if p.is_file()))

 def test_request_response_and_total_byte_caps_are_enforced(self):
  self.project.scope['max_requests']=2;result=self.run_case()
  self.assertEqual('DISCOVERY_REQUEST_BUDGET',result['code']);self.assertEqual(2,len(self.app.hits))
  self.project.scope['max_requests']=20;self.project.scope['max_total_bytes']=128
  self.project.review();result=self.project.run()
  self.assertEqual('DISCOVERY_RESPONSE_BUDGET',result['code']);self.assertLessEqual(result['response_bytes'],129)
  self.project.scope['max_total_bytes']=65536;self.app.mode='oversize'
  self.project.review();result=self.project.run()
  self.assertEqual('DISCOVERY_RESPONSE_BUDGET',result['code']);self.no_mutation()

 def test_trickle_response_stops_at_absolute_deadline_and_never_replays(self):
  self.project.scope['seconds']=3;self.app.mode='slow';self.project.review()
  started=time.monotonic();result=self.project.run()
  self.assertLess(time.monotonic()-started,9)
  self.assertIn(result['code'],('DISCOVERY_DEADLINE','DISCOVERY_DEADLINE_UNKNOWN','DISCOVERY_ROUTE_FAILED'))
  count=len(self.app.hits);self.assertEqual(result,self.project.run());self.assertEqual(count,len(self.app.hits));self.no_mutation()

 def test_unknown_visit_mutating_get_methods_pins_and_traversal_denied_before_review(self):
  original=copy.deepcopy(self.project.scope)
  self.project.scope['visit_rule_ids'].append('unknown')
  self.deny('DISCOVERY_REFERENCE_INVALID',self.project.review)
  self.project.scope=copy.deepcopy(original);self.project.scope['reads'][0]['path']='/mutating-get'
  self.deny('DISCOVERY_REFERENCE_INVALID',self.project.review)
  for change in (('method','POST'),('path','/%2e%2e/admin')):
   self.project.scope=copy.deepcopy(original);self.project.scope['reads'][0][change[0]]=change[1]
   self.deny('INVALID_INPUT',self.project.review)
  self.project.scope=copy.deepcopy(original);self.project.scope['pins'][0]['ipv4']='8.8.8.8'
  self.deny('INVALID_INPUT',self.project.review);self.assertEqual([],self.app.hits)

 def test_unreviewed_json_tampered_scope_and_pending_realworld_cannot_authorize(self):
  self.deny('PATH_POLICY',lambda:self.project.flow.discover_fixture(str(uuid4()),lambda ref:self.fail('unreviewed resolution')))
  self.project.review()
  reference=self.project.record['scope_ref'];path=self.project.workspace.path(reference[7:]+'.json')
  path.write_bytes(path.read_bytes()+b' ')
  self.deny('INPUT_INTEGRITY_ERROR',self.project.run);self.assertEqual([],self.app.hits)
  # The operator's real M0 can legitimately become approved. Keep this negative
  # case independent of ignored local data, and exercise it on fresh clones too.
  example=ROOT/'examples/realworld/article-ownership'
  draft=json.loads((example/'baseline.draft.json').read_bytes())
  real_flow=ProductWorkflow(ProductWorkspace.initialize(self.project.root/'pending-realworld',
   'Controlled pending-baseline fixture',draft['project_id']))
  imported=real_flow.import_requirements(str(example/'source-pack.json'),str(example/'baseline.draft.json'))
  self.assertEqual('baseline_review_required',imported['stage'])
  self.assertEqual(0,imported['baseline_review']['project_sequence'])
  self.deny('BASELINE_NOT_ACTIVE',lambda:real_flow.review_fixture_discovery(
   str(example/'onboarding.proposed.json'),str(self.project.root/'scope.json'),
   'sha256:'+'0'*64,str(uuid4())))
  self.assertEqual([],self.app.hits)

 def test_sequence_change_fences_old_review_and_midrun_revoke_stops_later_get(self):
  self.project.review();record=self.project.record
  store=self.project.workspace.baseline;project=record['project_id'];baseline=record['baseline_digest']
  def decide(decision,seq):
   store.record_review(dict(schema_version=1,project_id=project,subject_digest=baseline,decision=decision,
    request_id=str(uuid4()),reason='Controlled fixture authority test',expected_sequence=seq),store.local_context(project))
  from app.core.baseline_review import freeze_baseline,validate_draft
  successor=self.project.workspace.snapshot(baseline).model_dump(mode='json');successor.pop('digest');successor['parent_digest']=baseline
  successor=freeze_baseline(validate_draft(canonical_bytes(successor)));store.store_snapshot(successor)
  store.record_review(dict(schema_version=1,project_id=project,subject_digest=successor.digest,decision='reject',
   request_id=str(uuid4()),reason='Separate controlled proposal review advances sequence',expected_sequence=1),store.local_context(project))
  self.deny('BASELINE_NOT_ACTIVE',self.project.run);self.assertEqual([],self.app.hits)
  self.project.review();self.app.on_page=lambda:decide('revoke',2)
  result=self.project.run();self.assertEqual('DISCOVERY_BASELINE_AUTHORITY_CHANGED',result['code'])
  self.assertFalse(any(path=='/api/article' for _,path,_ in self.app.hits));self.no_mutation()

 def test_browser_page_actor_binding_counterexample_cannot_use_other_session(self):
  self.project.review()
  payload=dict(workspace_root=str(self.project.workspace.root),review=self.project.record,
   onboarding=self.project.onboarding,scope=self.project.scope,sessions=list(self.project.private.values()),deadline_counter_ns=time.perf_counter_ns()+20000000000)
  observation=Observation(payload);observation.current_rule=observation.rules['member-b-page']
  page=object();request=SimpleNamespace(method='GET',resource_type='document',
   frame=SimpleNamespace(page=page,parent_frame=None),url=self.project.onboarding['targets'][0]['origin']+'/page',is_navigation_request=lambda:True)
  aborted=[];route=SimpleNamespace(request=request,abort=lambda reason:aborted.append(reason))
  observation.route(route,'member_a',page)
  self.assertEqual('DISCOVERY_UNDECLARED_BROWSER_REQUEST',observation.failure)
  self.assertEqual(['blockedbyclient'],aborted);self.assertEqual([],self.app.hits)

 def test_actual_out_of_scope_browser_navigation_and_missing_router_do_not_contact_sentinel(self):
  original=scoped_discovery.subprocess.run
  for target in (f'http://127.0.0.1:{self.app.sentinel.server_port}/mutating-get','remove-router'):
   with self.subTest(target='out_of_scope' if target!='remove-router' else target):
    self.app.hits.clear();self.project.review()
    def launch(args,**kwargs):
     allowed={'SYSTEMROOT','WINDIR','COMSPEC','PATH','PATHEXT','TEMP','TMP'}
     self.assertLessEqual(set(kwargs['env']),allowed)
     return original([args[0],'-B',str(ROOT/'tests/discovery_browser_probe.py'),target],**kwargs)
    with patch.object(scoped_discovery.subprocess,'run',side_effect=launch):result=self.project.run()
    self.assertIn(result['status'],('denied','failed'))
    self.assertFalse(any(path=='/page' for _,path,_ in self.app.hits));self.no_mutation()

 def test_two_process_race_and_crash_after_effects_do_not_resend(self):
  self.project.review();private=canonical_bytes(self.project.private)
  command=[sys.executable,'-B',str(ROOT/'tests/discovery_fixture_process.py'),str(self.project.workspace.root),self.project.review_id]
  a=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=ROOT)
  b=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=ROOT)
  for process in (a,b):process.stdin.write(private);process.stdin.close();process.stdin=None
  out_a,err_a=a.communicate(timeout=45);out_b,err_b=b.communicate(timeout=45)
  self.assertIn(0,(a.returncode,b.returncode));self.assertFalse(err_a or err_b)
  self.assertEqual(10,len(self.app.hits));self.no_mutation()
  self.project.review();self.app.hits.clear()
  crashed=subprocess.run([*command[:-1],self.project.review_id,'crash-after-http'],input=private,capture_output=True,cwd=ROOT,timeout=45)
  self.assertEqual(32,crashed.returncode);self.assertEqual(10,len(self.app.hits))
  self.deny('DISCOVERY_PREVIOUS_ATTEMPT_UNKNOWN',self.project.run);self.assertEqual(10,len(self.app.hits))

 def test_crash_before_child_claim_and_foreign_cached_result_do_not_resend(self):
  self.project.review()
  command=[sys.executable,'-B',str(ROOT/'tests/discovery_fixture_process.py'),str(self.project.workspace.root),self.project.review_id,'crash-before-child']
  crashed=subprocess.run(command,input=canonical_bytes(self.project.private),capture_output=True,cwd=ROOT,timeout=30)
  self.assertEqual(31,crashed.returncode);self.assertEqual([],self.app.hits)
  self.deny('DISCOVERY_PREVIOUS_ATTEMPT_UNKNOWN',self.project.run)
  self.project.review();result=self.project.run();count=len(self.app.hits)
  path=self.project.workspace.path('discovery-result-'+self.project.review_id+'.json')
  reference=json.loads(path.read_bytes());reference['review_id']=str(uuid4());path.write_bytes(canonical_bytes(reference))
  self.deny('DISCOVERY_SUBJECT_MISMATCH',self.project.run);self.assertEqual(count,len(self.app.hits))

 def test_safe_discovery_import_never_initializes_legacy_crawler_router_config_or_memory(self):
  code="import sys; import app.core.scoped_discovery; assert not {'app.core.route_crawler','app.config','app.llm.router','app.memory.agent_memory'} & sys.modules.keys()"
  done=subprocess.run([sys.executable,'-B','-c',code],cwd=ROOT,capture_output=True,timeout=20)
  self.assertEqual(0,done.returncode);self.assertFalse(done.stderr)

 def test_numeric_http_connection_uses_no_dns_resolution(self):
  from app.discovery_child import NumericConnection
  connection=NumericConnection('127.0.0.1',self.app.server.server_port,timeout=2)
  try:
   with patch('socket.getaddrinfo',side_effect=AssertionError('DNS_LOOKUP_FORBIDDEN')):
    connection.request('GET','/identity',headers={'Host':self.project.onboarding['targets'][0]['origin'].split('//')[1],
     'Cookie':self.app.sessions['member_a']})
    response=connection.getresponse();self.assertEqual(200,response.status);response.read()
  finally:connection.close()
  self.no_mutation()

 def test_header_trickle_is_bounded_by_parent_cleanup_and_remains_unknown(self):
  self.app.mode='slow-headers';self.project.scope['seconds']=3;self.project.review()
  started=time.monotonic();result=self.project.run()
  self.assertLess(time.monotonic()-started,10)
  self.assertEqual('DISCOVERY_DEADLINE_UNKNOWN',result['code'])
  self.assertIsNone(result['requests_sent']);count=len(self.app.hits)
  self.assertEqual(result,self.project.run());self.assertEqual(count,len(self.app.hits));self.no_mutation()

 def test_session_expiring_while_authority_guard_is_acquired_cannot_send(self):
  from contextlib import contextmanager
  self.project.review()
  payload=dict(workspace_root=str(self.project.workspace.root),review=self.project.record,
   onboarding=self.project.onboarding,scope=self.project.scope,sessions=list(self.project.private.values()),deadline_counter_ns=time.perf_counter_ns()+20000000000)
  observation=Observation(payload)
  @contextmanager
  def delayed_guard(*args):
   for session in observation.sessions.values():session['expires_at']=1
   yield
  with patch('app.core.lifecycle_service.authority_guards',delayed_guard):
   self.deny('DISCOVERY_SESSION_EXPIRED',lambda:observation.get(observation.rules['member-a-identity']))
  self.assertEqual([],self.app.hits)

 def test_direct_child_without_review_and_repeated_launch_cannot_send(self):
  self.project.review()
  payload=dict(workspace_root=str(self.project.workspace.root),review=self.project.record,
   onboarding=self.project.onboarding,scope=self.project.scope,sessions=list(self.project.private.values()),deadline_counter_ns=time.perf_counter_ns()+20000000000)
  # A reviewed packet alone lacks a durable original claim.
  child=subprocess.run([sys.executable,'-B','-m','app.discovery_child'],input=canonical_bytes(payload),
   capture_output=True,cwd=ROOT,timeout=20)
  self.assertEqual(2,child.returncode);self.assertFalse(child.stdout or child.stderr);self.assertEqual([],self.app.hits)
  self.assertEqual('completed',self.project.run()['status']);count=len(self.app.hits)
  payload['deadline_counter_ns']=json.loads(self.project.workspace.path('discovery-claim-'+self.project.review_id+'.json').read_bytes())['deadline_counter_ns']
  replay=subprocess.run([sys.executable,'-B','-m','app.discovery_child'],input=canonical_bytes(payload),
   capture_output=True,cwd=ROOT,timeout=20)
  self.assertEqual(2,replay.returncode);self.assertFalse(replay.stdout or replay.stderr);self.assertEqual(count,len(self.app.hits))

 def test_altered_ipc_deadline_cannot_extend_the_durable_claim(self):
  self.project.review();original=scoped_discovery.subprocess.run
  def alter(args,**kwargs):
   payload=json.loads(kwargs['input']);payload['deadline_counter_ns']+=1000000000
   kwargs['input']=canonical_bytes(payload)
   return original(args,**kwargs)
  with patch.object(scoped_discovery.subprocess,'run',side_effect=alter):result=self.project.run()
  self.assertEqual('DISCOVERY_CHILD_FAILED',result['code']);self.assertEqual([],self.app.hits)
  self.assertFalse(self.project.workspace.path('discovery-launch-'+self.project.review_id+'.json').exists())

 def test_session_audience_cannot_follow_actor_to_a_second_allowed_origin(self):
  self.project.onboarding['targets'].append(dict(target_ref='other',origin=f'http://other.fixture.invalid:{self.app.sentinel.server_port}'))
  self.project.onboarding['journeys'][0]['steps'][0]['target_ref']='other'
  self.project.scope['pins'].append(dict(target_ref='other',ipv4='127.0.0.1'))
  self.project.scope['reads'][0]['target_ref']='other'
  from app.core.product_workspace import byte_digest
  self.project.scope['onboarding_digest']=byte_digest(canonical_bytes(self.project.onboarding))
  self.deny('DISCOVERY_SESSION_AUDIENCE_MISMATCH',self.project.review)
  self.assertEqual([],self.app.hits);self.assertEqual([],self.app.sentinel_hits)
  self.assertFalse(any(p.name.startswith('discovery-review-') for p in self.project.workspace.root.iterdir()))

