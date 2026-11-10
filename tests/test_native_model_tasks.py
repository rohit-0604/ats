"""Sequential exact task allocations, real ledger/processes; fake HTTP/keys only."""
from pathlib import Path
import json,subprocess,sys,unittest
from unittest.mock import patch
from uuid import uuid4
import httpx
import test_native_model_effect as prior
from model_effect_boundary_support import policy
from native_model_support import native_budget,review_evidence
from provider_proposal_support import envelope,scenario_proposal
from app.core.model_effects import OperationalModelEffects,decode
from app.core.generation_proposal import proposal_bytes
from app.generation_contracts import GenerationError
from app.model_effect_contracts import ModelNativeBudgetV2,ModelNativeTaskBudgetV2


def task_budget(request_id):
    value=dict(native_budget(),accounting_domain='native_task_once',task_request_id=request_id)
    value['caps']['output_tokens']=3500
    return value


class NativeTaskTests(unittest.TestCase):
    setUp=prior.NativeEffects.setUp
    write=prior.NativeEffects.write
    baseline=prior.NativeEffects.baseline
    review=prior.NativeEffects.review
    code=prior.NativeEffects.code
    create=prior.NativeEffects.create
    authorize=prior.NativeEffects.authorize
    simulate=prior.NativeEffects.simulate
    revoke_baseline=prior.NativeEffects.revoke_baseline

    def task(self):
        rid=str(uuid4());p=policy();p.update(max_output_tokens=3500,max_total_tokens=7596)
        baseline=self.workspace.snapshot(self.base['digest'])
        grounding=dict(schema_version=1,project_id=baseline.project_id,baseline_digest=baseline.digest,
            selected_criterion_ids=[c.criterion_id for c in baseline.criteria],unselected_criterion_ids=[],
            source_references=['Approved synthetic fixture'],application_facts=['UI details unresolved'],sanitized_observations=[])
        with self.flow.session() as (graph,_):cursor=self.flow._cursor(graph)
        self.service.prepare_native(cursor,p,self.pins,rid,str(uuid4()),self.context,grounding=grounding)
        return rid

    def issue(self,rid):
        self.service.authorize_fixture_task(rid,str(uuid4()),task_budget(rid),review_evidence(),str(uuid4()),self.context)
        inspection=self.service.inspect(rid);disclosure=inspection['request']['disclosure_digest']
        self.service.grant_native(rid,str(uuid4()),inspection['native_authority']['budget']['expires_at'],disclosure,str(uuid4()),self.context)

    def finish_task(self,rid):
        body=proposal_bytes(envelope(scenario_proposal(self.base),model='openai/gpt-oss-20b'))
        return self.service.simulate_native(rid,httpx.MockTransport(lambda _:httpx.Response(200,content=body)),self.resolver,self.context)

    def test_two_sequential_tasks_preserve_old_records_metadata_and_unknown_hold(self):
        self.create();self.simulate()
        with self.service._open() as con:
            metadata=con.execute('SELECT content FROM metadata').fetchone()[0]
            original={table:con.execute(f'SELECT * FROM {table} WHERE request_id=?',(self.request_id,)).fetchall()
                for table in ('requests','states','grants','receipts')}
        rid=self.task();self.issue(rid);result=self.finish_task(rid)
        self.assertEqual('candidate',result['state']['status'])
        self.assertEqual(10000,result['state']['held']['cost_microunits'])
        with self.service._open() as con:
            self.assertEqual(metadata,con.execute('SELECT content FROM metadata').fetchone()[0])
            for table,rows in original.items():self.assertEqual(rows,con.execute(f'SELECT * FROM {table} WHERE request_id=?',(self.request_id,)).fetchall())
            totals=self.service._native_accounting(con,None)
        self.assertEqual(2,totals['allocation_count']);self.assertEqual(2,totals['consumed']['model_calls'])
        self.assertEqual(20000,totals['held']['cost_microunits'])
        with patch.object(self.resolver,'_read',side_effect=AssertionError('REPLAY_LOOKUP')):
            self.assertEqual(result['state'],self.finish_task(rid)['state'])

    def test_grounded_task_reaches_m1_and_reopened_workflow_replays_without_lookup(self):
        self.create();self.simulate();rid=self.task();self.issue(rid)
        result=self.flow.simulate_native_scenario(rid,self.response)
        self.assertEqual('plan_review_required',result['stage'])
        self.assertEqual('pending',result['plan_review']['raw_status'])
        from app.core.product_workflow import ProductWorkflow
        from app.core.product_workspace import ProductWorkspace
        from app.core.groq_proposal_transport import FixtureSecretResolver
        reopened=ProductWorkflow(ProductWorkspace(self.workspace.root))
        with patch.object(FixtureSecretResolver,'_read',side_effect=AssertionError('REPLAY_LOOKUP')):
            replay=reopened.simulate_native_scenario(rid,self.response)
        self.assertEqual(result['plan_digest'],replay['plan_digest'])
        self.assertEqual(1,replay['model_effect']['state']['consumed']['model_calls'])

    def test_pending_allocation_and_cross_request_grant_reuse_are_denied(self):
        self.create();rid=self.task()
        self.code('NATIVE_TASK_PENDING',lambda:self.issue(rid))
        self.simulate();self.issue(rid)
        old=self.service.inspect(self.request_id)['grant']
        self.code('MODEL_GRANT_CONFLICT',lambda:self.service.grant_native(rid,old['grant_id'],old['expires_at'],
            self.service.inspect(rid)['request']['disclosure_digest'],str(uuid4()),self.context))

    def test_uncertain_original_send_and_cancel_cannot_clear_hold_for_next_task(self):
        self.create();self.simulate(lambda _:(_ for _ in ()).throw(httpx.ReadTimeout('synthetic')))
        self.assertEqual('uncertain',self.service.inspect(self.request_id)['state']['status'])
        rid=self.task();self.code('NATIVE_PRIOR_ATTEMPT_UNKNOWN',lambda:self.issue(rid))
        self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
        self.code('NATIVE_PRIOR_ATTEMPT_UNKNOWN',lambda:self.issue(rid))
        self.assertEqual(10000,self.service.inspect(self.request_id)['state']['held']['cost_microunits'])

    def test_old_profile_limits_remain_and_new_task_identity_is_exact(self):
        self.create();self.simulate();rid=self.task()
        wrong=task_budget(str(uuid4()))
        self.code('NATIVE_TASK_IDENTITY_MISMATCH',lambda:self.service.authorize_fixture_task(rid,str(uuid4()),wrong,review_evidence(),str(uuid4()),self.context))
        old=native_budget();old['caps']['output_tokens']=3500
        self.code('INVALID_FIRST_CALL_BUDGET',lambda:ModelNativeBudgetV2.model_validate(old))
        value=task_budget(rid);value['caps']['output_tokens']=3501
        self.code('INVALID_MODEL_TASK_BUDGET',lambda:ModelNativeTaskBudgetV2.model_validate(value))

    def test_new_request_cannot_use_old_issuer_or_automation_task_kind(self):
        self.create(authorize=False,grant=False);rid=self.task()
        self.code('NATIVE_TASK_ISSUER_REQUIRED',lambda:self.service.authorize_fixture_deployment(rid,str(uuid4()),native_budget(),review_evidence(),str(uuid4()),self.context))
        request=self.service.inspect(rid)['request'];request['task_kind']='automation'
        from app.model_effect_contracts import ModelNativeTaskRequestV2
        self.code('INVALID_PROPOSAL_INPUT',lambda:ModelNativeTaskRequestV2.model_validate(request))

    def test_task_revocation_before_send_has_no_lookup_or_http(self):
        self.create();self.simulate();rid=self.task();self.issue(rid)
        self.service.stop(rid,str(uuid4()),self.context,revoke=True)
        with patch.object(self.resolver,'_read',side_effect=AssertionError('REVOKED_LOOKUP')):
            self.code('MODEL_GRANT_REVOKED',lambda:self.finish_task(rid))

    def test_task_m0_revocation_denies_before_lookup(self):
        self.create();self.simulate();rid=self.task();self.issue(rid);self.revoke_baseline()
        with patch.object(self.resolver,'_read',side_effect=AssertionError('REVOKED_M0_LOOKUP')):
            self.code('MODEL_BASELINE_AUTHORITY_CHANGED',lambda:self.finish_task(rid))

    def test_second_allocation_late_receipt_is_custodied_without_singleton_lookup(self):
        self.create();self.simulate();rid=self.task();self.issue(rid)
        self.service.reserve(rid,str(uuid4()),self.context);self.service.launch(rid,str(uuid4()),self.context)
        self.service.recover(rid,str(uuid4()),self.context)
        body=proposal_bytes(envelope(scenario_proposal(self.base),model='openai/gpt-oss-20b'))
        from app.core.groq_proposal_transport import HTTPObservation
        self.code('MODEL_STALE_OWNER',lambda:self.service._receipt(rid,0,
            HTTPObservation(body,'HTTP_RESPONSE_RECEIVED',5,'mock_native',len(body)),self.context,late=True))
        with self.service._open() as con:
            self.assertTrue(any(decode(result).get('quarantined') is True for command,result in
                con.execute('SELECT content,result FROM commands') if decode(command).get('request_id')==rid))
        state=self.service.inspect(rid)['state'];self.assertEqual('uncertain',state['status'])
        self.assertEqual(10000,state['held']['cost_microunits']);self.assertIsNone(state['candidate_digest'])
        self.assertEqual(10000,self.service.inspect(self.request_id)['state']['held']['cost_microunits'])

    def test_real_two_process_issuers_race_for_one_sequential_slot(self):
        self.create();self.simulate();ids=[self.task(),self.task()];children=[]
        helper=Path(__file__).with_name('native_task_process.py')
        for rid in ids:
            children.append(subprocess.Popen([sys.executable,'-B',str(helper),str(self.workspace.root),rid],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE))
        for child in children:child.stdin.write(b'go\n');child.stdin.flush()
        outputs=[]
        for child in children:
            raw,errors=child.communicate(timeout=25);self.assertFalse(errors);outputs.append(json.loads(raw)['code'])
        self.assertCountEqual(['OK','NATIVE_TASK_PENDING'],outputs)
        self.assertEqual(10000,self.service.inspect(self.request_id)['state']['held']['cost_microunits'])
