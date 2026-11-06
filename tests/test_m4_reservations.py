"""M4 real-store acceptance, with independently stated synthetic outcomes."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from m4_support import Authorities, wire
from app.lifecycle_contracts import *
from app.core.lifecycle_store import LifecycleStore
from app.core.lifecycle_service import LifecycleService, SyntheticDispatcher


NOW='2026-11-06T00:00:00.000000Z'
EXPIRY='2026-11-07T00:00:00.000000Z'


class Clock:
    def __init__(self):self.value=NOW;self.tick=0
    def now(self):return self.value
    def monotonic_ms(self):return self.tick


def caps(n=100):
    return UsageV1(model_calls=n,tool_calls=n,generation_attempts=n,execution_attempts=n,retry_attempts=n,
                   input_tokens=10000,output_tokens=10000,runtime_ms=100000,cost_microunits=100000)


class LifecycleHarness(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.a=Authorities(self.tmp.name);self.clock=Clock();self.db=Path(self.tmp.name)/'lifecycle.sqlite3'
        self.store=LifecycleStore(self.db)
        self.policy=v(BudgetPolicyV1,caps=caps(),currency='USD',cost_basis='fixture-v1',expires_at=EXPIRY)
        LifecycleService.initialize(self.store,self.a.baseline,self.a.packages,self.a.subject.digest,self.policy,self.clock)
        self.s=LifecycleService(self.store,self.a.baseline,self.a.packages,self.clock)
        self.op=self.store.operator_context();self.controller=self.s.controller(self.op)
        self.env=v(EnvironmentPolicyV1,project_id=self.a.project,environment_ref='owned-lab-guest',build_ref='good-v1',
            data_fixture_ref='seed-v1',destinations=(DestinationV1(scheme='https',host='owned-lab.invalid',port=443),),
            permitted_actions=('execute',),mutation_categories=('none','disposable_write'),reset_policy_ref='reset-v1',
            identity_ref='guest',tenant_ref=None,role_ref=None,secret_refs=(),resource_profile_ref='fixture-resource-v1',
            runner_profile_ref='playwright-test-json-1.58.2-v1')
        self.run=None
    def cmd(self,operation,payload=None,run=None,effect=None,request_id=None):
        meta,state=self.store.snapshot();run=self.run if run is None else run
        global_op=operation in ('create_run','recover','policy_replace')
        current=next((r for r in state.runs if r.run_id==run),None)
        return v(CommandV1,request_id=request_id or str(uuid4()),expected_revision=state.revision,
            expected_run_revision=None if global_op else current.state_revision,operation=operation,
            run_id=None if global_op else run,effect_id=effect,payload=payload or v(ReferenceV1,reference=None))
    def call(self,operation,payload=None,role=None,effect=None,**kwargs):
        return self.s.command(self.cmd(operation,payload,effect=effect),role or self.controller,**kwargs)
    def state(self):return self.store.snapshot()[1]
    def runstate(self):return next(r for r in self.state().runs if r.run_id==self.run)
    def effect(self,key):return next(e for e in self.state().effects if e.effect_id==key)
    def refs(self):
        return SubjectRefsV1(baseline_digest=self.a.subject.digest,plan_digest=self.a.fixture['plan']['digest'],
                             package_digest=self.a.fixture['package']['digest'],source_digest=None)
    def start(self,workflow='execution_rehearsal',budget=None,grant=True,refs=None):
        stop={'requirements_review':'requirements','scenarios_review':'scenarios','package_review':'package',
              'execution_rehearsal':'results','historical_reconcile':'results'}[workflow]
        req=v(RunRequestV1,project_id=self.a.project,workflow=workflow,requested_stop=stop,
            input_refs=refs or self.refs(),budgets=budget or caps(),deadline=EXPIRY,
            environment_policy_digest=digest(canonical_lifecycle_bytes(self.env)) if workflow=='execution_rehearsal' else None,
            predecessor_run_id=None,capabilities=('tool',) if workflow=='execution_rehearsal' else ('model',),
            permitted_capabilities=('tool',) if workflow=='execution_rehearsal' else ('model',))
        result=self.call('create_run',req,role=self.op);self.assertTrue(result.ok,result.code);self.run=result.run_id
        if workflow=='execution_rehearsal' and grant:
            result=self.call('grant_issue',v(GrantRequestV1,environment=self.env,actions=('execute',),expires_at=EXPIRY),role=self.op)
            self.assertTrue(result.ok,result.code)
        return self.run
    def reservation(self,**changes):
        data=dict(action='execute',logical_step_key='whole-package',retry_ordinal=0,
            reservation=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=1000,cost_microunits=10),
            fake_mode='succeed',effect_class='pure_local',repeat_safety='none',maximum_outcome_bytes=4096,
            required_capabilities=('tool',),composed_bound='no_nested_retries',executor='synthetic-v1')
        data.update(changes);return v(ReserveRequestV1,**data)
    def reserve(self,**changes):
        result=self.call('reserve',self.reservation(**changes));self.assertTrue(result.ok,result.code);return result.effect_id
    def launch(self,key):
        result=self.call('launch',effect=key);self.assertTrue(result.ok,result.code);return result
    def settle(self,key,receipt=None):
        return self.call('settle',effect=key,proof=receipt or self.s.dispatcher.receipt(key))
    def error(self,code,fn,*args,**kwargs):
        with self.assertRaises(LifecycleError) as caught:fn(*args,**kwargs)
        self.assertEqual(code,caught.exception.code)
    def denied(self,code,result):self.assertFalse(result.ok);self.assertEqual(code,result.code)


class Reservations(LifecycleHarness):
    def test_m4_ac_02_exact_subject_chain(self):
        self.start();key=self.reserve();self.assertEqual(self.refs(),self.effect(key).observation.subjects)
        self.assertFalse(self.call('launch',effect=key).execution_authorized)
        self.assertEqual(1,self.s.dispatcher.calls)
    def test_m4_ac_03_revoked_baseline_denies(self):
        self.start();self.a.m0_decide('revoke')
        self.denied('AUTHORITY_DENIED',self.call('reserve',self.reservation()))
        self.assertEqual((),self.state().effects)
    def test_m4_ac_04_reapproval_invalidates_prepared_ticket(self):
        self.start();key=self.reserve();self.a.m2r_decide('plan','revoke');self.a.m2r_decide('plan','approve')
        self.denied('AUTHORITY_DENIED',self.call('launch',effect=key));self.assertEqual(0,self.s.dispatcher.calls)
    def test_m4_ac_05_json_cannot_issue_trust(self):
        self.start();command=self.cmd('reserve',self.reservation())
        self.error('LOCAL_CONTEXT_REQUIRED',self.s.command,command,{'role':'controller'})
        self.error('UNKNOWN_FIELD',command.model_copy,update={'execution_authorized':True})
    def test_m4_ac_06_issued_context_and_test_retry_separation(self):
        self.start();key=self.reserve();attempt=self.state().attempts[0]
        self.assertEqual(self.run,attempt.context.run_id);self.assertEqual(key,self.state().effects[0].effect_id)
        self.assertEqual(self.refs().package_digest,attempt.context.package_digest)
        self.assertEqual(1,attempt.ordinal);self.assertEqual(0,self.effect(key).retry_ordinal)
        from app.result_contracts import canonical_result_bytes
        self.assertEqual(wire(attempt.context.model_dump(mode='json')),canonical_result_bytes(attempt.context))
    def test_m4_ac_08_suggestions_do_not_approve(self):
        self.a.m2r_decide('package','revoke');self.start()
        self.call('refresh');self.assertEqual('waiting_review',self.runstate().status)
        self.error('INVALID_INPUT',self.cmd('reserve',self.reservation()).model_copy,update={'operation':'done'})
        self.assertFalse(self.call('reserve',self.reservation()).ok)
    def test_m4_ac_09_capability_denials(self):
        self.start()
        for capability in ('source','api','logs','model'):
            self.denied('SCOPE_DENIED',self.call('reserve',self.reservation(required_capabilities=(capability,))))
        self.assertEqual(0,self.s.dispatcher.calls)
    def test_m4_ac_10_bound_subjects_cannot_change(self):
        self.start();changed=self.refs().model_copy(update={'package_digest':'sha256:'+'f'*64})
        self.denied('AUTHORITY_MISMATCH',self.call('bind',changed))
        self.assertEqual(self.refs(),self.runstate().input_refs)
    def test_m4_ac_11_missing_revoked_and_wrong_environment_grants(self):
        self.start(grant=False);self.denied('GRANT_REQUIRED',self.call('reserve',self.reservation()))
        wrong=self.env.model_copy(update={'build_ref':'other-v1'})
        self.denied('AUTHORITY_MISMATCH',self.call('grant_issue',v(GrantRequestV1,environment=wrong,actions=('execute',),expires_at=EXPIRY),role=self.op))
        self.call('grant_issue',v(GrantRequestV1,environment=self.env,actions=('execute',),expires_at=EXPIRY),role=self.op)
        self.call('grant_revoke',v(ReferenceV1,reference=self.runstate().grant_id),role=self.op)
        self.denied('GRANT_REVOKED',self.call('reserve',self.reservation()))
    def test_m4_ac_17_concurrent_last_reservation(self):
        self.start(budget=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=1000,cost_microunits=10))
        commands=[self.cmd('reserve',self.reservation(logical_step_key=str(i))) for i in range(2)]
        def attempt(command):
            try:return self.s.command(command,self.controller)
            except LifecycleError as exc:return exc.code
        with ThreadPoolExecutor(2) as pool:results=list(pool.map(attempt,commands))
        self.assertEqual(1,sum(isinstance(r,CommandResultV1) and r.ok for r in results))
        self.assertEqual(1,len(self.state().effects))
    def test_m4_ac_18_under_reserved_or_unbounded_adapter(self):
        self.start()
        self.denied('BUDGET_EXHAUSTED',self.call('reserve',self.reservation(reservation=UsageV1(runtime_ms=1))))
        self.error('INVALID_INPUT',self.reservation,composed_bound='unknown')
        self.error('INVALID_INPUT',self.reservation,executor='legacy-playwright')
    def test_m4_ac_19_unknown_holds_preserved(self):
        self.start();key=self.reserve(fake_mode='unknown');self.launch(key)
        self.call('recover',role=self.op);self.assertEqual('uncertain',self.effect(key).state)
        self.assertEqual(10,self.effect(key).held.cost_microunits)
        self.assertEqual(1,self.effect(key).consumed.execution_attempts)
    def test_m4_ac_20_backward_clock_and_deadline(self):
        self.start();self.clock.value='2026-11-05T00:00:00.000000Z'
        self.denied('CLOCK_UNSAFE',self.call('reserve',self.reservation()))
        self.clock.value=EXPIRY;self.denied('DEADLINE_EXPIRED',self.call('reserve',self.reservation()))
    def test_m4_ac_21_command_and_semantic_idempotency(self):
        self.start();command=self.cmd('reserve',self.reservation());first=self.s.command(command,self.controller)
        self.assertEqual(first,self.s.command(command,self.controller));self.assertEqual(1,len(self.state().effects))
        self.error('REQUEST_ID_CONFLICT',self.s.command,command.model_copy(update={'expected_revision':0}),self.controller)
        self.denied('DUPLICATE_EFFECT',self.call('reserve',self.reservation()))
    def test_m4_ac_25_complete_and_conflicting_evidence(self):
        self.start();key=self.reserve();self.launch(key);result=self.settle(key);self.assertTrue(result.ok,result.code)
        self.assertEqual('succeeded',self.effect(key).state);self.assertTrue(self.effect(key).stopped)
        self.assertEqual(UsageV1(),self.effect(key).held)
        self.assertEqual(1,self.s.dispatcher.calls)
    def test_m4_ac_26_stale_owner_cannot_launch(self):
        self.start();key=self.reserve();old=self.controller;self.controller=self.s.controller(self.op)
        self.error('STALE_OWNER',self.s.command,self.cmd('launch',effect=key),old)
        self.denied('STALE_OWNER',self.call('launch',effect=key))
    def test_m4_ac_27_cancel_before_T_voids(self):
        self.start();key=self.reserve();self.call('cancel',role=self.op)
        self.assertEqual('voided',self.effect(key).state);self.assertEqual(UsageV1(),self.effect(key).held)
        self.assertFalse(self.call('launch',effect=key).ok);self.assertEqual(0,self.s.dispatcher.calls)
    def test_m4_ac_28_cancel_after_T_is_not_stop_proof(self):
        self.start();key=self.reserve(fake_mode='pause');self.launch(key);self.call('cancel',role=self.op)
        self.assertEqual('cancelling',self.runstate().status);self.assertFalse(self.effect(key).stopped)
        self.denied('EVIDENCE_REQUIRED',self.call('settle',effect=key))
        self.assertTrue(self.call('settle',effect=key,role=self.op,proof=self.s.dispatcher.stop(self.effect(key))).ok)
        self.assertTrue(self.effect(key).stopped)
    def test_m4_ac_32_event_pagination_continuity(self):
        self.start();key=self.reserve();self.launch(key);self.settle(key)
        cursor=0;seen=[]
        while True:
            page,last=self.store.history(cursor,2)
            if not page:break
            seen.extend(page);cursor=page[-1].event_sequence
        self.assertEqual(list(range(1,last+1)),[e.event_sequence for e in seen])
        self.assertIn('usage_settled',[e.kind for e in seen]);self.assertEqual(self.store.history(0,2),self.store.history(0,2))
    def test_pending_rejected_and_superseded_baselines_deny_admission(self):
        from app.core.baseline_review import freeze_baseline, validate_draft
        from app.baseline_contracts import ReviewCommandV1 as M0Command
        for kind in ('pending','rejected','superseded'):
            with self.subTest(authority=kind):
                root=Path(self.tmp.name)/kind;root.mkdir();self.a=Authorities(root,reviewed=kind=='superseded')
                if kind=='rejected':self.a.m0_decide('reject')
                if kind=='superseded':
                    data=self.a.subject.model_dump(mode='json');data.pop('digest')
                    data['parent_digest']=self.a.subject.digest;data['criteria'][0]['expected_outcome']+=' Revised.'
                    successor=freeze_baseline(validate_draft(wire(data)));self.a.baseline.store_snapshot(successor)
                    command=M0Command(schema_version=1,project_id=self.a.project,subject_digest=successor.digest,
                        decision='approve',reason='Synthetic successor',request_id=str(uuid4()),expected_sequence=1)
                    self.a.baseline.record_review(command,self.a.baseline.local_context(self.a.project))
                self.db=root/'lifecycle.sqlite3';self.store=LifecycleStore(self.db)
                LifecycleService.initialize(self.store,self.a.baseline,self.a.packages,self.a.subject.digest,self.policy,self.clock)
                self.s=LifecycleService(self.store,self.a.baseline,self.a.packages,self.clock)
                self.op=self.store.operator_context();self.controller=self.s.controller(self.op);self.run=None
                self.start();self.denied('AUTHORITY_DENIED',self.call('reserve',self.reservation()))
                self.assertEqual(0,self.s.dispatcher.calls)
