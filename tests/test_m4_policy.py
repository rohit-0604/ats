"""Additional adversarial policy/ledger cases; no live adapters or target traffic."""
import copy
from dataclasses import replace
import json
import os
import sqlite3
from unittest.mock import patch
from uuid import uuid4
from test_m4_reservations import LifecycleHarness, NOW, EXPIRY, caps
import test_m4_recovery as recovery
from app.lifecycle_contracts import *
from app.core.lifecycle_policy import reserve_vector, allowed_actions, validate_transition, TERMINAL
from app.core.lifecycle_service import authority_guards


class Policies(LifecycleHarness):
    def test_all_budget_dimensions_exact_zero_and_over(self):
        self.assertEqual(('model_calls','tool_calls','generation_attempts','execution_attempts','retry_attempts',
            'input_tokens','output_tokens','runtime_ms','cost_microunits'),tuple(UsageV1.model_fields))
        for dimension in UsageV1.model_fields:
            with self.subTest(dimension=dimension):
                one=UsageV1(**{dimension:1});two=UsageV1(**{dimension:2})
                self.assertEqual(one,reserve_vector(one,UsageV1(),UsageV1(),one))
                self.error('BUDGET_EXHAUSTED',reserve_vector,UsageV1(),UsageV1(),UsageV1(),one)
                self.error('BUDGET_EXHAUSTED',reserve_vector,one,UsageV1(),UsageV1(),two)
    def test_project_budget_preserves_holds_across_runs(self):
        policy=self.policy.model_copy(update={'caps':UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=1000,cost_microunits=10)})
        self.assertTrue(self.call('policy_replace',policy,role=self.op).ok)
        self.start();self.reserve();self.start()
        self.denied('BUDGET_EXHAUSTED',self.call('reserve',self.reservation()))
    def test_post_T_cancel_cannot_relabel_launch_owner(self):
        self.start();key=self.reserve()
        def cancel(stage):
            if stage=='before_dispatch':self.assertTrue(self.call('cancel',role=self.op).ok)
        with patch.object(self.s,'_checkpoint',cancel):self.launch(key)
        receipt=self.s.dispatcher.receipt(key)
        self.assertLess(receipt.owner_epoch,self.effect(key).owner_epoch)
        self.denied('STALE_OWNER',self.settle(key,receipt))
        self.assertFalse(self.effect(key).stopped)
        event=self.store.history()[0][-1]
        self.assertEqual(receipt.payload,self.store.evidence(event.evidence_refs[0]))
    def test_forged_receipt_and_retry_safety_label_are_not_proof(self):
        self.start();key=self.reserve(fake_mode='fail',effect_class='external_mutation');self.launch(key)
        proof=self.s.dispatcher.receipt(key)
        self.denied('EVIDENCE_REQUIRED',self.settle(key,replace(proof)))
        self.assertTrue(self.settle(key,proof).ok)
        retry=self.reservation(fake_mode='fail',effect_class='external_mutation',retry_ordinal=1,repeat_safety='verified_reset',
            reservation=UsageV1(tool_calls=1,execution_attempts=1,retry_attempts=1,runtime_ms=1000,cost_microunits=10))
        self.denied('EVIDENCE_REQUIRED',self.call('reserve',retry))
        permit=self.s.dispatcher.reset(self.effect(key))
        result=self.call('reserve',retry,proof=permit);self.assertTrue(result.ok,result.code)
        self.assertEqual(2,len(self.state().attempts));self.assertNotEqual(self.state().attempts[0].context.attempt_id,self.state().attempts[1].context.attempt_id)
    def test_duplicate_completion_and_conflict_keep_original_outcome(self):
        self.start();key=self.reserve();self.launch(key);first=self.settle(key)
        self.assertEqual(first,self.settle(key));self.assertEqual('succeeded',self.effect(key).state)
        bad=self.s.dispatcher._issue(self.effect(key),'failed',self.effect(key).reservation,())
        self.denied('EVIDENCE_CONFLICT',self.settle(key,bad));self.assertEqual('succeeded',self.effect(key).state)
    def test_unknown_usage_refinement_and_overrun_never_refunds(self):
        self.start();key=self.reserve();self.launch(key)
        effect=self.effect(key)
        partial=self.s.dispatcher._issue(effect,'succeeded',effect.consumed,('cost_microunits',))
        self.assertTrue(self.settle(key,partial).ok);self.assertEqual(10,self.effect(key).held.cost_microunits)
        usage=effect.reservation.model_copy(update={'cost_microunits':11})
        complete=self.s.dispatcher._issue(effect,'succeeded',usage,())
        self.assertTrue(self.settle(key,complete).ok)
        self.assertEqual(11,self.effect(key).consumed.cost_microunits)
        self.denied('USAGE_OVERRUN',self.call('refresh'))
        self.denied('USAGE_OVERRUN',self.call('reserve',self.reservation(logical_step_key='later')))
    def test_phase_status_stop_matrix_is_finite(self):
        statuses=('ready','running','waiting_review','blocked','cancelling','completed','partial','failed','cancelled')
        for status in statuses:
            for workflow in ('requirements_review','scenarios_review','package_review','execution_rehearsal','historical_reconcile'):
                actions=allowed_actions(workflow,status,False,False,False)
                if status!='ready':self.assertEqual((),actions)
                self.assertNotIn('done',actions);self.assertNotIn('repair',actions);self.assertNotIn('crawl',actions)
        for terminal in TERMINAL:
            for target in statuses:self.error('INVALID_TRANSITION',validate_transition,terminal,target)
        expected={
            'ready':('running','waiting_review','blocked','cancelling','finalization'),
            'running':('ready','waiting_review','blocked','cancelling','finalization'),
            'waiting_review':('ready','blocked','cancelling','finalization'),
            'blocked':('ready','waiting_review','cancelling','finalization'),
            'cancelling':('blocked','finalization'),
            'finalization':('completed','partial','failed','cancelled'),
        }
        for current in statuses+('finalization',):
            for target in statuses+('finalization',):
                if target in expected.get(current,()):validate_transition(current,target)
                else:self.error('INVALID_TRANSITION',validate_transition,current,target)
    def test_design_and_package_rehearsals_stop_at_review(self):
        for workflow,action,refs,bound in (
            ('scenarios_review','design',SubjectRefsV1(baseline_digest=self.a.subject.digest,plan_digest=None,package_digest=None,source_digest=None),
             SubjectRefsV1(baseline_digest=self.a.subject.digest,plan_digest=self.a.fixture['plan']['digest'],package_digest=None,source_digest=None)),
            ('package_review','generate',SubjectRefsV1(baseline_digest=self.a.subject.digest,plan_digest=self.a.fixture['plan']['digest'],package_digest=None,source_digest=None),self.refs())):
            with self.subTest(workflow=workflow):
                self.start(workflow=workflow,refs=refs)
                result=self.call('reserve',self.reservation(action=action,required_capabilities=('model',),
                    reservation=UsageV1(model_calls=1,generation_attempts=int(action=='generate'),input_tokens=10,output_tokens=10,runtime_ms=100,cost_microunits=5)))
                self.assertTrue(result.ok,result.code);key=result.effect_id
                self.assertFalse(self.call('bind',bound).ok)
                self.launch(key);self.assertTrue(self.settle(key).ok)
                self.assertTrue(self.call('bind',bound).ok);self.assertEqual('waiting_review',self.runstate().status)
                self.assertTrue(self.call('refresh').ok);self.assertTrue(self.call('finalize').ok)
                self.assertEqual('completed',self.runstate().status)
    def test_runtime_timeout_remains_unknown_not_cancelled(self):
        self.start();key=self.reserve(fake_mode='pause');self.launch(key)
        self.clock.value='2026-11-06T00:00:02.000000Z';self.clock.tick=2000
        self.assertTrue(self.call('refresh').ok)
        self.assertEqual('uncertain',self.effect(key).state);self.assertEqual('blocked',self.runstate().status)
        self.assertFalse(self.effect(key).stopped)
    def test_detected_authority_high_water_rollback_denies(self):
        self.start();key=self.reserve();before=self.db.read_bytes()
        con=sqlite3.connect(self.db)
        try:
            row=con.execute('SELECT content FROM state').fetchone()[0];value=json.loads(row)
            value['m0_high_water']=100
            con.execute('UPDATE state SET content=?',(json.dumps(value,sort_keys=True,separators=(',',':')).encode(),));con.commit()
        finally:con.close()
        self.denied('STALE_AUTHORITY',self.call('launch',effect=key));self.assertEqual(0,self.s.dispatcher.calls)
    def test_recovery_and_finalization_reserved_headroom(self):
        self.start()
        with patch('app.core.lifecycle_store.MAX_EVENTS',30):key=self.reserve()
        # A diagnostic cannot spend the remaining space promised to this effect.
        with patch('app.core.lifecycle_store.MAX_EVENTS',28):
            self.error('LIMIT_EXCEEDED',self.call,'reserve',self.reservation())
        self.assertTrue(self.call('cancel',role=self.op).ok);self.assertTrue(self.call('finalize').ok)
        self.assertEqual('cancelled',self.runstate().status)
    def test_exact_outcome_and_node_count_bounds(self):
        self.start();key=self.reserve(maximum_outcome_bytes=1);self.launch(key)
        self.denied('LIMIT_EXCEEDED',self.settle(key))
        self.assertFalse(self.effect(key).stopped)
        from app.lifecycle_contracts import _tree
        self.assertEqual((0,)*9999,_tree([0]*9999))
        self.error('LIMIT_EXCEEDED',_tree,[0]*10000)
        self.error('LIMIT_EXCEEDED',decode_command_json,b' '* (MAX_COMMAND+1))
    def test_sql_corruption_and_schema_changes_fail_closed(self):
        con=sqlite3.connect(self.db);con.execute('CREATE TABLE unexpected(x)');con.close()
        self.error('INTEGRITY_ERROR',self.store.snapshot)
    def test_no_real_destination_or_bool_authority_coercion(self):
        self.error('INVALID_INPUT',self.env.model_copy,update={'destinations':({'scheme':'https','host':'example.com','port':443},)})
        self.start();result=self.call('refresh')
        for value in (0,1,'true',True):
            self.error('INVALID_INPUT',result.model_copy,update={'execution_authorized':value})
    def test_explicit_budget_shapes_and_contract_size_edges(self):
        self.error('INVALID_INPUT',self.policy.model_copy,update={'caps':{}})
        self.assertEqual({},decode_command_json(b'{}'+b' '*(MAX_COMMAND-2)))
        self.error('LIMIT_EXCEEDED',decode_command_json,b'{}'+b' '*(MAX_COMMAND-1))
        env=self.env.model_copy(update={'resource_profile_ref':'a'*256})
        self.assertEqual(256,len(env.resource_profile_ref))
        self.error('INVALID_INPUT',env.model_copy,update={'resource_profile_ref':'a'*257})
        destinations=tuple({'scheme':'https','host':'lab'+str(i)+'.invalid','port':443} for i in range(64))
        self.assertEqual(64,len(env.model_copy(update={'destinations':destinations}).destinations))
        self.error('INVALID_INPUT',env.model_copy,update={'destinations':destinations+({'scheme':'https','host':'overflow.invalid','port':443},)})
        from app.lifecycle_contracts import _tree
        nested=0
        for _ in range(16):nested=[nested]
        _tree(nested);self.error('LIMIT_EXCEEDED',_tree,[nested])
    def test_project_mutation_permission_and_profile_cannot_be_invented(self):
        env=self.env.model_copy(update={'mutation_categories':('none',),'reset_policy_ref':None})
        self.env=env;self.start()
        self.denied('SCOPE_DENIED',self.call('reserve',self.reservation(effect_class='external_mutation')))
        self.error('INVALID_INPUT',env.model_copy,update={'runner_profile_ref':'unqualified-runner-v1'})
    def test_after_T_deadline_failure_never_calls_dispatcher(self):
        self.start();key=self.reserve()
        def expire(stage):
            if stage=='before_dispatch':self.clock.value=EXPIRY
        with patch.object(self.s,'_checkpoint',expire):self.error('DEADLINE_EXPIRED',self.call,'launch',effect=key)
        self.assertEqual(0,self.s.dispatcher.calls);self.assertEqual('launch_committed',self.effect(key).state)
        self.call('recover',role=self.op);self.assertEqual('uncertain',self.effect(key).state)
    def test_effect_count_and_accumulated_outcome_capacity(self):
        self.start();key=self.reserve(maximum_outcome_bytes=MAX_OUTCOME)
        with patch('app.core.lifecycle_service.MAX_EFFECTS',1):
            self.denied('LIMIT_EXCEEDED',self.call('reserve',self.reservation(logical_step_key='overflow')))
        # The configured aggregate is 16 MiB. A reduced exact capacity exercises
        # independent reservations without allocating large untrusted output blobs.
        with patch('app.core.lifecycle_service.MAX_RUN_BYTES',MAX_OUTCOME+4096):
            self.reserve(logical_step_key='exact',maximum_outcome_bytes=4096)
            self.denied('LIMIT_EXCEEDED',self.call('reserve',self.reservation(logical_step_key='one-over',maximum_outcome_bytes=1)))
        self.assertEqual(16*1024*1024,MAX_RUN_BYTES)
    def test_event_byte_limit_is_enforced_on_copies(self):
        self.start();event=self.store.history()[0][-1];size=len(canonical_lifecycle_bytes(event))
        with patch.object(LifecycleEventV1,'byte_limit',size):self.assertEqual(event,event.model_copy())
        with patch.object(LifecycleEventV1,'byte_limit',size-1):self.error('LIMIT_EXCEEDED',event.model_copy)
    def test_reserved_model_cannot_discard_its_hold(self):
        self.start();key=self.reserve()
        self.error('INTEGRITY_ERROR',self.effect(key).model_copy,update={'held':UsageV1()})


class ReconciliationEdges(LifecycleHarness):
    report=recovery.Recovery.report
    reconciliation_command=recovery.Recovery.reconciliation_command
    def test_historical_results_survive_revocation_without_issued_upgrade(self):
        self.a.m0_decide('revoke');self.start(workflow='historical_reconcile')
        result,batch,raw=self.report(complete=False)
        self.assertTrue(self.s.reconcile(self.reconciliation_command(result),self.controller,batch,raw,{}).ok)
        self.assertTrue(self.call('finalize').ok)
        self.assertEqual((),self.state().attempts);self.assertEqual('synthetic',result.provenance)
    def test_foreign_result_cannot_complete_current_attempt(self):
        self.start();key=self.reserve();self.launch(key);self.settle(key)
        result,batch,raw=self.report()
        self.denied('EVIDENCE_REQUIRED',self.s.reconcile(self.reconciliation_command(result),self.controller,batch,raw,{}))
        self.assertFalse(self.runstate().result_refs)
    def test_native_result_text_is_not_copied_into_operational_ledger(self):
        self.start();key=self.reserve();self.launch(key);self.settle(key)
        result,batch,raw=self.report(self.state().attempts[-1])
        marker='synthetic-sensitive-result-text'
        pair=result.pairs[0];retry=pair.retries[0].model_copy(update={'native_status':marker})
        pair=pair.model_copy(update={'retries':(retry,)})
        result=result.model_copy(update={'pairs':(pair,)+result.pairs[1:]})
        self.assertTrue(self.s.command(self.reconciliation_command(result),self.controller,reconciliation=result).ok)
        self.assertFalse(marker.encode() in self.db.read_bytes(),'Native result text entered the operational ledger')
    def test_partial_accounting_cannot_be_finalized_as_complete(self):
        self.start();key=self.reserve();self.launch(key);self.settle(key)
        result,batch,raw=self.report(self.state().attempts[-1],complete=False)
        self.assertEqual('partial',result.attempt_accounting)
        self.assertTrue(self.s.reconcile(self.reconciliation_command(result),self.controller,batch,raw,{}).ok)
        self.assertTrue(self.call('finalize').ok);self.assertEqual('partial',self.runstate().status)
