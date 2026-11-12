"""Actual V2 SQLite/graph qualification with two controlled provider protocols."""
import json,socket,unittest,subprocess,sys,time
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import httpx
import test_product_ai_proposals as prior
from model_effect_boundary_support import budget as qualification_budget
from native_model_support import review_evidence
from provider_proposal_support import scenario_proposal,envelope
from test_model_effects import expiry
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.model_routing import RoutedModelEffects,command_id
from app.core.model_effects import OperationalModelEffects
from app.core.routing_adapters import Availability
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.generation_contracts import GenerationError
from app.lifecycle_contracts import UsageV1
from app.routing_contracts import RoutingPolicy


def routing_policy():
    common=dict(tasks=['scenarios'],structured_json=True,context_tokens=32768,output_tokens=4000,
        data_classes=['public_synthetic'],region='fixture-local',no_training=True,billing='free',free_requests_remaining=2)
    return dict(schema_version=1,policy_id='scenario-routing-v1',capabilities=dict(task='scenarios',structured_json=True,
        preserve_oracles=True,input_tokens=16000,output_tokens=2000),
        deployments=[dict(**common,deployment_id='primary',provider_id='fixture-alpha',model_id='alpha-20261112',adapter='controlled_chat_v1'),
                     dict(**common,deployment_id='fallback',provider_id='fixture-beta',model_id='beta-20261112',adapter='controlled_messages_v1')],
        chain=['primary','fallback'],max_attempts=2,data_class='public_synthetic',allowed_regions=['fixture-local'],require_no_training=True,
        attempt_cost_hold_microusd=10000,attempt_deadline_seconds=5,max_response_bytes=65536)


def route_budget(route_id, calls=2):
    return dict(schema_version=2,route_id=route_id,expires_at=expiry(),caps=UsageV1(model_calls=calls,
        input_tokens=32000,output_tokens=4000,runtime_ms=10000,cost_microunits=20000).model_dump(mode='json'))


class RoutingTests(unittest.TestCase):
    setUp=prior.AIProposals.setUp
    write=prior.AIProposals.write
    baseline=prior.AIProposals.baseline
    review=prior.AIProposals.review
    code=prior.AIProposals.code

    def create(self,policy=None,grants=(0,1),calls=2,budget_changes=None,reuse=False):
        if not reuse:
            self.base=self.baseline()
            self.service=RoutedModelEffects.initialize(self.workspace,qualification_budget(),deployment=dict(schema_version=2,profile='routing_fixture_v1'))
        else:self.service=RoutedModelEffects(self.workspace)
        self.context=self.service.operator_context();self.rid=str(uuid4());self.policy=policy or routing_policy()
        self.flow.prepare_routed_scenarios(self.write('routing-policy.json',self.policy),self.rid)
        budget=route_budget(self.rid,calls)
        if budget_changes:budget['caps'].update(budget_changes)
        self.service.authorize_route(self.rid,budget,review_evidence(),self.context)
        for i in grants:self.grant(i)
        self.calls={'primary':0,'fallback':0};self.wires={}
        self.raws={'primary':proposal_bytes(envelope(scenario_proposal(self.base),model='alpha-20261112')),
            'fallback':proposal_bytes(dict(request_id='beta-result-1',engine='beta-20261112',stop_reason='end_turn',
                content=[dict(type='text',text=proposal_bytes(scenario_proposal(self.base)).decode())],usage=dict(input_tokens=140,output_tokens=54)))}

    def grant(self,i):
        request=self.service.inspect(command_id(self.rid,'attempt:'+str(i)))['request']
        self.service.grant_attempt(self.rid,i,str(uuid4()),request['disclosure_digest'],review_evidence(),self.context)

    def run_route(self,availability=None,handler=None):
        def response(request,key):
            self.calls[key]+=1;self.wires[key]=json.loads(request.content)
            return handler(request,key) if handler else httpx.Response(200,content=self.raws[key])
        transports={k:httpx.MockTransport(lambda req,k=k:response(req,k)) for k in self.calls}
        with patch.object(socket.socket,'connect',side_effect=AssertionError('FORBIDDEN_NETWORK')),patch.object(socket,'getaddrinfo',side_effect=AssertionError('FORBIDDEN_DNS')):
            return self.service.run_route(self.rid,transports,availability or {},self.context)

    def test_primary_success_and_exact_original_provider_custody(self):
        self.create();result=self.run_route();self.assertEqual({'primary':1,'fallback':0},self.calls)
        self.assertEqual('CANDIDATE_REQUIRES_HUMAN_REVIEW',result['result']['outcome'])
        state=result['attempts'][0]['state'];self.assertEqual(1,state['consumed']['model_calls'])
        self.assertEqual(10000,state['held']['cost_microunits']);self.assertIsNone(state['usage']['billed_cost_microusd'])
        self.assertEqual(self.raws['primary'],self.workspace.get(state['usage']['response_digest']))
        self.assertEqual('alpha-20261112',self.wires['primary']['model']);self.assertNotIn('engine',self.wires['primary'])

    def test_unavailable_primary_uses_separately_granted_different_provider(self):
        self.create();result=self.run_route({'primary':Availability('unavailable')})
        self.assertEqual({'primary':0,'fallback':1},self.calls)
        self.assertEqual(['UNAVAILABLE_BEFORE_SEND','SELECTED'],[d['reason'] for d in result['decisions']])
        self.assertIsNone(result['attempts'][0]['state']);state=result['attempts'][1]['state']
        self.assertEqual('candidate',state['status']);self.assertEqual(194,state['usage']['total_tokens'])
        self.assertEqual(self.raws['fallback'],self.workspace.get(state['usage']['response_digest']))
        self.assertIn('engine',self.wires['fallback']);self.assertNotIn('messages',self.wires['fallback'])
        self.assertEqual('fixture-beta',result['attempts'][1]['request']['policy']['provider_id'])

    def test_rate_limited_preflight_records_delay_without_sleep_or_send(self):
        self.create();result=self.run_route({'primary':Availability('rate_limited',3600)})
        self.assertEqual({'primary':0,'fallback':1},self.calls)
        self.assertEqual(('RATE_LIMITED_BEFORE_SEND',3600),tuple(result['decisions'][0][k] for k in ('reason','retry_after_seconds')))

    def test_paid_privacy_capability_context_and_free_exhaustion_deny_fallback(self):
        for change,reason in [(dict(billing='paid'),'PAID_OR_UNKNOWN_BILLING_DENIED'),(dict(billing='unknown'),'PAID_OR_UNKNOWN_BILLING_DENIED'),
            (dict(data_classes=[]),'PRIVACY_INELIGIBLE'),(dict(no_training=False),'PRIVACY_INELIGIBLE'),(dict(region='elsewhere'),'PRIVACY_INELIGIBLE'),
            (dict(tasks=[]),'CAPABILITY_INELIGIBLE'),(dict(structured_json=False),'CAPABILITY_INELIGIBLE'),
            (dict(context_tokens=100),'CONTEXT_INELIGIBLE'),(dict(output_tokens=100),'CONTEXT_INELIGIBLE'),
            (dict(free_requests_remaining=0),'FREE_TIER_EXHAUSTED')]:
            with self.subTest(change=change):
                # Separate actual ledgers avoid sharing/resetting an allocation.
                case=RoutingTests();case.setUp()
                try:
                    p=routing_policy();p['deployments'][1].update(change);case.create(p)
                    result=case.run_route({'primary':Availability('unavailable')})
                    self.assertEqual({'primary':0,'fallback':0},case.calls)
                    self.assertEqual(reason,result['decisions'][1]['reason'])
                    self.assertEqual('NO_ELIGIBLE_PROVIDER',result['result']['outcome'])
                finally:case.doCleanups()

    def test_ungranted_fallback_is_denied_without_an_attempt(self):
        self.create(grants=(0,));result=self.run_route({'primary':Availability('unavailable')})
        self.assertEqual('MODEL_GRANT_REQUIRED',result['result']['outcome'])
        self.assertEqual({'primary':0,'fallback':0},self.calls);self.assertIsNone(result['attempts'][1]['state'])

    def test_no_free_tier_budget_dispatches_nothing(self):
        p=routing_policy()
        for d in p['deployments']:d['free_requests_remaining']=0
        self.create(p);result=self.run_route();self.assertEqual({'primary':0,'fallback':0},self.calls)
        self.assertTrue(all(d['reason']=='FREE_TIER_EXHAUSTED' for d in result['decisions']))

    def test_ambiguous_timeout_keeps_all_unknown_holds_and_never_falls_back(self):
        self.create()
        def timeout(request,key):raise httpx.ReadTimeout('PRIVATE_CANARY',request=request)
        result=self.run_route(handler=timeout)
        self.assertEqual({'primary':1,'fallback':0},self.calls);self.assertEqual('SEND_OR_ACCOUNTING_UNCERTAIN',result['result']['outcome'])
        state=result['attempts'][0]['state'];self.assertEqual(16000,state['held']['input_tokens'])
        self.assertEqual(10000,state['held']['cost_microunits']);self.assertNotIn('PRIVATE_CANARY',json.dumps(result))
        self.assertEqual(result['result'],self.run_route()['result']);self.assertEqual({'primary':1,'fallback':0},self.calls)

    def test_post_dispatch429_is_uncertain_not_a_safe_fallback_signal(self):
        self.create();result=self.run_route(handler=lambda req,key:httpx.Response(429,content=b'{"error":"rate limit"}'))
        self.assertEqual({'primary':1,'fallback':0},self.calls);self.assertEqual('SEND_OR_ACCOUNTING_UNCERTAIN',result['result']['outcome'])
        self.assertEqual(10000,result['attempts'][0]['state']['held']['cost_microunits'])

    def test_invalid_scenario_is_preserved_and_terminal_not_provider_unavailability(self):
        self.create();bad=scenario_proposal(self.base);bad['scenarios'][0]['criterion_expected_outcome']='Wrong business oracle'
        self.raws['primary']=proposal_bytes(envelope(bad,model='alpha-20261112'))
        result=self.run_route();self.assertEqual({'primary':1,'fallback':0},self.calls)
        self.assertEqual('INFERENCE_OUTPUT_REJECTED',result['result']['outcome'])
        self.assertEqual('ORACLE_OR_CRITERION_MISMATCH',result['attempts'][0]['state']['code'])
        self.assertEqual(self.raws['primary'],self.workspace.get(result['attempts'][0]['state']['usage']['response_digest']))
        self.assertIsNone(result['attempts'][0]['state']['candidate_digest'])

    def test_unknown_usage_cannot_register_an_otherwise_valid_candidate(self):
        self.create();self.raws['primary']=proposal_bytes(envelope(scenario_proposal(self.base),usage=False,model='alpha-20261112'))
        result=self.run_route();self.assertEqual('SEND_OR_ACCOUNTING_UNCERTAIN',result['result']['outcome'])
        self.assertIsNone(result['attempts'][0]['state']['candidate_digest']);self.assertEqual({'primary':1,'fallback':0},self.calls)

    def test_budget_hold_and_call_caps_are_enforced_before_send(self):
        self.create();budget=route_budget(self.rid);budget['caps']['input_tokens']=1
        # Already-issued authority cannot be overwritten to mint another balance.
        self.code('MODEL_COMMAND_CONFLICT',lambda:self.service.authorize_route(self.rid,budget,review_evidence(),self.context))
        with self.service._open() as con:
            original=con.execute('SELECT content FROM metadata').fetchone()[0]
        self.run_route()
        with self.service._open() as con:self.assertEqual(original,con.execute('SELECT content FROM metadata').fetchone()[0])

    def test_insufficient_route_budget_denies_reservation_before_send(self):
        self.create(budget_changes=dict(input_tokens=1));result=self.run_route()
        self.assertEqual('BUDGET_EXHAUSTED',result['result']['outcome'])
        self.assertEqual({'primary':0,'fallback':0},self.calls)
        self.assertIsNone(result['attempts'][0]['state'])

    def test_wrong_disclosure_is_denied_without_grant(self):
        self.create(grants=())
        self.code('MODEL_DISCLOSURE_MISMATCH',lambda:self.service.grant_attempt(self.rid,0,str(uuid4()),'sha256:'+'0'*64,review_evidence(),self.context))
        self.assertIsNone(self.service.inspect_route(self.rid)['attempts'][0]['grant'])

    def test_grant_identity_cannot_be_reused_for_another_provider(self):
        self.create(grants=(0,));items=self.service.inspect_route(self.rid)['attempts']
        self.code('MODEL_GRANT_CONFLICT',lambda:self.service.grant_attempt(self.rid,1,items[0]['grant']['grant_id'],
            items[1]['request']['disclosure_digest'],review_evidence(),self.context))
        self.assertEqual('controlled_route_once',items[0]['grant_permission'])
        self.assertEqual(2,items[0]['project_budget']['caps']['model_calls'])

    def test_response_usage_and_elapsed_overruns_are_terminal(self):
        self.create();raw=json.loads(self.raws['primary']);raw['usage'].update(prompt_tokens=20000,total_tokens=20054)
        self.raws['primary']=proposal_bytes(raw);result=self.run_route()
        self.assertEqual('MODEL_RESOURCE_OVERRUN',result['result']['outcome']);self.assertEqual({'primary':1,'fallback':0},self.calls)
        self.assertIsNone(result['attempts'][0]['state']['candidate_digest'])

    def test_tool_request_is_rejected_without_fallback(self):
        self.create();raw=json.loads(self.raws['primary']);raw['choices'][0]['message']['function_call']={'name':'run_command'}
        self.raws['primary']=proposal_bytes(raw);result=self.run_route()
        self.assertEqual('INFERENCE_OUTPUT_REJECTED',result['result']['outcome']);self.assertEqual({'primary':1,'fallback':0},self.calls)

    def test_actual_m0_revocation_denies_launch_without_fallback(self):
        self.create();self.review('baseline','revoke');result=self.run_route()
        self.assertEqual('MODEL_BASELINE_AUTHORITY_CHANGED',result['result']['outcome'])
        self.assertEqual({'primary':0,'fallback':0},self.calls)

    def test_unknown_prior_route_cannot_receive_a_new_allocation(self):
        self.create()
        self.run_route(handler=lambda request,key:(_ for _ in ()).throw(httpx.ReadTimeout('fixture')))
        second=str(uuid4());self.flow.prepare_routed_scenarios(self.write('second-policy.json',routing_policy()),second)
        self.code('ROUTE_PRIOR_ATTEMPT_UNKNOWN',lambda:self.service.authorize_route(second,route_budget(second),review_evidence(),self.context))

    def test_prior_native_grant_consumption_and_unknown_cost_hold_are_unchanged(self):
        import test_native_model_effect as native
        case=native.NativeEffects();case.setUp();self.addCleanup(case.doCleanups);case.create();case.simulate()
        self.workspace,self.flow,self.root,self.base=case.workspace,case.flow,case.root,case.base
        with case.service._open() as con:
            metadata=con.execute('SELECT content FROM metadata').fetchone()[0]
            rows={table:con.execute('SELECT * FROM '+table+' WHERE request_id=?',(case.request_id,)).fetchall() for table in ('requests','states','grants','receipts')}
        self.create(reuse=True);self.run_route({'primary':Availability('unavailable')})
        with self.service._open() as con:
            self.assertEqual(metadata,con.execute('SELECT content FROM metadata').fetchone()[0])
            for table,expected in rows.items():self.assertEqual(expected,con.execute('SELECT * FROM '+table+' WHERE request_id=?',(case.request_id,)).fetchall())
        old=case.service.inspect(case.request_id)['state'];self.assertEqual(1,old['consumed']['model_calls']);self.assertEqual(10000,old['held']['cost_microunits'])

    def test_two_processes_race_and_fresh_replay_send_only_once(self):
        self.create();fixture=dict(schema_version=1,deployments=[dict(deployment_id=k,availability='available',response_text=self.raws[k].decode()) for k in self.calls])
        path=self.write('process-fixture.json',fixture);helper=Path(__file__).with_name('routing_process.py')
        children=[]
        for name in ['a','b']:
            child=subprocess.Popen([sys.executable,'-B',str(helper),str(self.workspace.root),self.rid,path,name],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            children.append(child)
            self.addCleanup(lambda child=child:child.kill() if child.poll() is None else None)
        deadline=time.monotonic()+20
        while not all((self.root/('ready-'+name)).exists() for name in ['a','b']):
            self.assertLess(time.monotonic(),deadline);time.sleep(.02)
        (self.root/'go').write_text('go')
        results=[]
        for child in children:
            stdout,stderr=child.communicate(timeout=25);self.assertEqual('',stderr);self.assertIn(child.returncode,(0,2));results.append(json.loads(stdout))
        self.assertTrue(any(r.get('outcome')=='CANDIDATE_REQUIRES_HUMAN_REVIEW' for r in results))
        self.assertEqual('primary\n',(self.root/'routing-calls.txt').read_text())
        replay=subprocess.run([sys.executable,'-B',str(helper),str(self.workspace.root),self.rid,path,'replay'],capture_output=True,text=True,timeout=25)
        self.assertEqual(0,replay.returncode,replay.stderr);self.assertEqual('primary\n',(self.root/'routing-calls.txt').read_text())

    def test_revoked_attempt_cannot_dispatch_or_choose_another_provider(self):
        self.create();rid=command_id(self.rid,'attempt:0')
        self.service.stop(rid,str(uuid4()),self.context,revoke=True)
        result=self.run_route();self.assertEqual({'primary':0,'fallback':0},self.calls)
        self.assertEqual('MODEL_GRANT_REVOKED',result['result']['outcome'])

    def test_inflight_cancellation_retains_receipt_and_never_registers(self):
        self.create()
        def cancel(request,key):
            self.service.cancel_route(self.rid,self.context)
            return httpx.Response(200,content=self.raws[key])
        result=self.run_route(handler=cancel)
        self.assertEqual('CANCELLED',result['result']['outcome']);self.assertEqual({'primary':1,'fallback':0},self.calls)
        self.assertIsNone(result['attempts'][0]['state']['candidate_digest'])
        self.assertEqual(self.raws['primary'],self.workspace.get(result['attempts'][0]['state']['usage']['response_digest']))

    def test_launch_crash_reopens_as_uncertain_with_zero_replay_sends(self):
        self.create()
        class Crash(BaseException):pass
        def crash(stage):
            if stage=='route_launch_acknowledged':raise Crash()
        with patch.object(self.service,'_checkpoint',side_effect=crash),self.assertRaises(Crash):self.run_route()
        self.assertEqual({'primary':0,'fallback':0},self.calls)
        self.service=RoutedModelEffects(ProductWorkspace(self.workspace.root));self.context=self.service.operator_context()
        result=self.run_route();self.assertEqual('SEND_OR_ACCOUNTING_UNCERTAIN',result['result']['outcome'])
        self.assertEqual({'primary':0,'fallback':0},self.calls)

    def test_old_dispatch_grant_and_live_paths_cannot_bypass_routed_admission(self):
        self.create(grants=());rid=command_id(self.rid,'attempt:0');old=OperationalModelEffects(self.workspace);context=old.operator_context()
        request=old.inspect(rid)['request']
        self.code('ROUTED_GRANT_REQUIRED',lambda:old.grant(rid,str(uuid4()),expiry(),request['disclosure_digest'],str(uuid4()),context))
        self.code('ROUTED_ADMISSION_REQUIRED',lambda:old.simulate(rid,httpx.MockTransport(lambda r:self.fail('old transport')),context))
        self.code('LIVE_ROUTING_NOT_QUALIFIED',lambda:self.service.send(rid,self.context))
        self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:old.send(rid,context))

    def test_policy_cycles_aliases_and_unsupported_keys_fail_before_any_send(self):
        for update in [dict(chain=['primary','primary']),dict(max_attempts=True),dict(max_attempts=3),dict(api_key='PRIVATE_CANARY')]:
            with self.subTest(update=update),self.assertRaises(GenerationError):RoutingPolicy.model_validate(dict(routing_policy(),**update))

    def test_explicit_fixture_workflow_reaches_same_pending_m1_then_replays(self):
        self.create()
        fixture=dict(schema_version=1,deployments=[dict(deployment_id=k,availability='unavailable' if k=='primary' else 'available',response_text=self.raws[k].decode()) for k in self.calls])
        path=self.write('routing-fixture.json',fixture)
        result=self.flow.simulate_routed_scenarios(self.rid,path)
        self.assertEqual('plan_review_required',result['stage']);self.assertFalse(result['plan_review']['plan_review_effective'])
        reopened=ProductWorkflow(ProductWorkspace(self.workspace.root))
        with patch('app.core.routing_adapters.ControlledChatAdapter.simulate',side_effect=AssertionError('REPLAY_SEND')):
            replay=reopened.simulate_routed_scenarios(self.rid,path)
        self.assertEqual(result['plan_digest'],replay['plan_digest']);self.assertEqual('disabled',replay['execution'])
        self.assertFalse(list(self.workspace.root.rglob('*.ts')))

    def test_cli_controlled_failover_reaches_pending_review_and_inspects(self):
        self.create();fixture=dict(schema_version=1,deployments=[dict(deployment_id=k,availability='unavailable' if k=='primary' else 'available',response_text=self.raws[k].decode()) for k in self.calls])
        path=self.write('cli-fixture.json',fixture)
        result=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(self.workspace.root),
            'simulate-scenario-route','--route-id',self.rid,'--fixture',path],capture_output=True,text=True,timeout=30)
        self.assertEqual(0,result.returncode,result.stderr);data=json.loads(result.stdout)
        self.assertEqual('plan_review_required',data['stage']);self.assertFalse(data['plan_review']['plan_review_effective'])
        self.assertEqual('fixture-beta',data['routing']['attempts'][1]['request']['policy']['provider_id'])
        view=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(self.workspace.root),
            'inspect-scenario-route','--route-id',self.rid],capture_output=True,text=True,timeout=30)
        self.assertEqual(0,view.returncode,view.stderr);self.assertEqual('controlled_adapters_only',json.loads(view.stdout)['provenance'])


if __name__=='__main__':unittest.main()
