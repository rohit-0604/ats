"""Failure-driven accounting, liveness and custody regressions."""
from unittest.mock import patch
from contextlib import closing
import json
import sqlite3
from uuid import uuid4

from m5_support import *
from app.core import execution_lifecycle_store as ledger_module
from app.core.artifact_closure import plan_closure


class Accounting(M5Harness):
    def test_m5_ac_37_events_preserve_status_authority_and_usage_trajectory(self):
        self.start()
        key = self.reserve()
        event = self.store.history()[0][-1]
        self.assertEqual('effect_reserved',event.kind)
        self.assertEqual(self.a.project,event.project_id)
        self.assertEqual('ready',event.status)
        self.assertEqual('execution',event.phase)
        self.assertEqual(UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=1100),event.project_held)
        self.assertEqual(self.effect(key).observation,event.authority)
        self.launch(key)
        event = self.store.history()[0][-1]
        self.assertEqual('launch_committed',event.kind)
        self.assertEqual('running',event.status)
        self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        outcome = next(event for event in self.store.history()[0] if event.kind=='effect_outcome')
        self.assertEqual(UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100),outcome.budget_delta)
        self.assertEqual(UsageV1(),outcome.project_held)
        self.assertEqual('results',outcome.phase)
        self.assertEqual('ready',outcome.status)

    def test_m5_ac_01_11_persisted_semantic_and_input_identity_tamper(self):
        self.start()
        self.reserve()
        with closing(sqlite3.connect(self.store.path)) as connection:
            original = connection.execute('SELECT content FROM state').fetchone()[0]
        for field in ('semantic_key','input_digest'):
            with self.subTest(field=field):
                changed = json.loads(original)
                effect = changed['effects'][0]
                effect[field] = sha(b'changed persisted identity')
                if field == 'input_digest':
                    effect['semantic_key'] = sha(b'ats:m5:effect:v2\0'+wire([effect['run_id'],effect['request']['kind'],
                        effect['request']['logical_step'],effect['input_digest'],effect['request']['retry_ordinal']]))
                with closing(sqlite3.connect(self.store.path)) as connection:
                    connection.execute('UPDATE state SET content=?',(wire(changed),))
                    connection.commit()
                self.error('INTEGRITY_ERROR',self.store.snapshot)
        with closing(sqlite3.connect(self.store.path)) as connection:
            connection.execute('UPDATE state SET content=?',(original,))
            connection.commit()

    def test_m5_ac_07_future_qualification_and_insufficient_time_denied(self):
        original = self.qualification,self.environment,self.plan,self.closure
        self.qualification = self.qualification.model_copy(update={'issued_at':'2026-11-07T00:00:10.000000Z'})
        self.environment = self.environment.model_copy(update={'qualification_digest':identity(self.qualification)})
        self.plan = plan_closure(wire(self.a.fixture['package']),self.environment,self.profile)
        self.closure = self.closure.model_copy(update={'plan_digest':identity(self.plan)})
        for record in (self.qualification,self.environment,self.plan,self.closure):
            self.register(record)
        self.start(grant=False)
        with self.subTest(case='future qualification'):
            self.denied('DEADLINE_EXPIRED',self.call('grant_issue',GrantIssueV2(schema_version=2,expires_at=EXPIRY,actions=('owned-surface',)),operator=True))
        self.qualification,self.environment,self.plan,self.closure = original
        self.start(grant=False)
        self.assertTrue(self.call('grant_issue',GrantIssueV2(schema_version=2,expires_at='2026-11-07T00:00:00.500000Z',actions=('owned-surface',)),operator=True).ok)
        with self.subTest(case='insufficient time'):
            self.denied('DEADLINE_EXPIRED',self.call('reserve',self.reservation()))

    def test_m5_ac_14_37_spent_usage_cannot_be_reset_by_policy_or_new_run(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        lower = self.policy.model_copy(update={'caps':vector(tool_calls=0)})
        self.denied('BUDGET_EXHAUSTED',self.call('policy_replace',lower,operator=True))
        exact = self.policy.model_copy(update={'caps':vector(tool_calls=1)})
        self.assertTrue(self.call('policy_replace',exact,operator=True).ok)
        self.start()
        self.denied('BUDGET_EXHAUSTED',self.call('reserve',self.reservation()))
        self.assertEqual(1,sum(effect.consumed.tool_calls for effect in self.state().effects))

    def test_m5_ac_14_audit_stop_headroom_is_reserved_before_T(self):
        self.start()
        before = self.state().event_sequence
        exact = before+1+ledger_module.EFFECT_HEADROOM-1+2
        with patch.object(ledger_module,'MAX_EVENTS',exact-1):
            self.error('LIMIT_EXCEEDED',self.call,'reserve',self.reservation())
        self.assertEqual((),self.state().effects)
        with patch.object(ledger_module,'MAX_EVENTS',exact):
            key = self.reserve()
            self.launch(key)
            # Mandatory successful transitions consume their own reserved slots.
            self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        self.assertTrue(self.effect(key).disposed)

    def test_m5_ac_14_27_reserved_headroom_allows_recovery_and_cancel(self):
        self.start()
        key = self.reserve()
        exact = self.state().event_sequence+ledger_module.EFFECT_HEADROOM-1+2
        with patch.object(ledger_module,'MAX_EVENTS',exact):
            previous_epoch = self.controller.owner_epoch
            self.controller = self.service.controller(self.operator)
            self.assertGreater(self.controller.owner_epoch,previous_epoch)
            self.launch(key)
            self.assertTrue(self.call('cancel',operator=True).ok)
            self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
            self.assertTrue(self.call('finalize',FinalizeV2(schema_version=2,status='cancelled')).ok)
        self.assertEqual('cancelled',self.runstate().status)

    def test_m5_ac_14_25_disposal_failure_quarantines_capacity(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        stopped = self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100),dispose=False)
        self.assertTrue(stopped.stopped)
        self.assertFalse(stopped.disposed)
        self.assertTrue(stopped.capacity_quarantined)
        self.start()
        self.error('RECOVERY_REQUIRED',self.call,'reserve',self.reservation())

    def test_m5_ac_37_unmetered_stop_and_overrun_fail_closed(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        stopped = self.service.stop(key,self.controller)
        self.assertEqual(stopped.request.reservation,stopped.held)
        self.assertEqual(UsageV1(),stopped.consumed)

    def test_m5_ac_37_trusted_meter_overrun_blocks_admission(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        self.service.stop(key,self.controller,usage=UsageV1(tool_calls=2,execution_attempts=1,runtime_ms=100))
        self.assertEqual('blocked',self.runstate().status)
        self.start()
        self.denied('USAGE_OVERRUN',self.call('reserve',self.reservation()))

    def test_m5_ac_37_mutation_retry_requires_issued_reset_proof(self):
        self.environment = self.environment.model_copy(update={'mutation':'disposable_write'})
        self.register(self.environment)
        self.plan = plan_closure(wire(self.a.fixture['package']),self.environment,self.profile)
        self.register(self.plan)
        self.closure = self.closure.model_copy(update={'plan_digest':identity(self.plan)})
        self.register(self.closure)
        self.start()
        key = self.reserve()
        self.launch(key)
        self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        retry = self.reservation(retry_ordinal=1,reservation=UsageV1(tool_calls=1,execution_attempts=1,retry_attempts=1,runtime_ms=1100))
        self.denied('UNCERTAIN_EFFECT',self.call('reserve',retry))
        proof = self.service.synthetic_reset(key,self.operator)
        self.denied('UNCERTAIN_EFFECT',self.service.command(self.command('reserve',retry),self.controller,repeat_proof=proof.evidence.model_dump(mode='json')))
        result = self.service.command(self.command('reserve',retry),self.controller,repeat_proof=proof)
        self.assertTrue(result.ok,result.code)
        self.assertEqual(identity(proof.evidence),self.effect(result.effect_id).retry_authorization)
        self.assertNotEqual(self.effect(key).context.attempt_id,self.effect(result.effect_id).context.attempt_id)

    def test_m5_ac_29_semantic_receipt_duplicates_add_no_event(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        receipt = self.supervisor.status(self.effect(key).invocation_id)[0]
        original = self.call('receipt',receipt,effect_id=key)
        before = self.state().event_sequence
        repeated = self.call('receipt',receipt,effect_id=key)
        self.assertEqual(original,repeated)
        self.assertEqual(before,self.state().event_sequence)

    def test_m5_ac_03_restore_cannot_forget_supervisor_tombstones(self):
        self.start()
        key = self.reserve()
        old_ledger = self.store.path.read_bytes()
        self.launch(key)
        self.store.path.write_bytes(old_ledger)
        self.error('RECOVERY_REQUIRED',ExecutionLifecycleService,self.store,self.a.baseline,self.a.packages,self.supervisor,self.clock)

    def test_m5_ac_03_authority_high_water_rollback_refused(self):
        old_baseline = self.a.baseline.path.read_bytes()
        old_reviews = self.a.packages.path.read_bytes()
        self.a.m2r_decide('plan','revoke')
        self.a.m2r_decide('plan','approve')
        self.a.m2r_decide('package','approve')
        self.start()
        self.reserve()
        self.call('cancel',operator=True)
        self.a.baseline.path.write_bytes(old_baseline)
        self.a.packages.path.write_bytes(old_reviews)
        self.start()
        self.denied('STALE_AUTHORITY',self.call('reserve',self.reservation()))

    def test_m5_ac_15_post_T_revoke_prevents_original_fake_send(self):
        self.start()
        key = self.reserve()
        def revoke(stage):
            if stage == 'after_T':
                self.a.m0_decide('revoke')
        with patch.object(self.service,'_checkpoint',revoke):
            self.launch(key)
        self.assertEqual('launch_committed',self.effect(key).state)
        self.assertEqual(0,self.supervisor.calls)
