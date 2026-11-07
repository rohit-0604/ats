"""Offline execution-lifecycle-v2 acceptance against real temporary authorities."""
from contextlib import closing
import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

from m5_support import *
from app.core.worker_protocol import real_worker


class Lifecycle(M5Harness):
    def test_m5_ac_11_guarded_v2_launch_chain(self):
        self.start()
        key = self.reserve()
        result = self.launch(key)
        self.assertFalse(result.execution_authorized)
        self.assertEqual(1, self.supervisor.calls)
        effect = self.effect(key)
        self.assertEqual('launch_committed', effect.state)
        self.assertEqual(self.run_id, effect.context.run_id)
        permit = self.store.record(effect.permit_digest, ExecutionPermitV2)
        self.assertEqual(effect.context, permit.context)
        self.assertEqual(sha(wire(effect.context.model_dump(mode='json'))), permit.context_digest)
        self.assertEqual(self.a.fixture['package']['digest'], permit.package_digest)
        self.assertFalse(permit.execution_authorized)
        self.assertTrue(permit.offline_only)

    def test_m5_ac_11_authority_revocations_deny(self):
        self.start()
        key = self.reserve()
        self.a.m0_decide('revoke')
        self.denied('AUTHORITY_DENIED', self.call('launch', effect_id=key))
        self.assertEqual(0, self.supervisor.calls)

    def test_m5_ac_13_parent_reapproval_invalidates_preparation(self):
        self.start()
        key = self.reserve()
        self.a.m2r_decide('plan', 'revoke')
        self.a.m2r_decide('plan', 'approve')
        self.denied('AUTHORITY_DENIED', self.call('launch', effect_id=key))
        self.assertEqual(0, self.supervisor.calls)

    def test_m5_ac_07_expired_and_revoked_qualification(self):
        self.start()
        self.call('qualification_revoke', ReferenceV2(schema_version=2, reference=identity(self.qualification)), operator=True)
        self.denied('GRANT_REVOKED', self.call('reserve', self.reservation()))
        self.assertEqual((), self.state().effects)

    def test_m5_ac_11_missing_and_revoked_grants(self):
        self.start(grant=False)
        self.denied('GRANT_REQUIRED', self.call('reserve', self.reservation()))
        self.call('grant_issue', GrantIssueV2(schema_version=2, expires_at=EXPIRY, actions=('owned-surface',)), operator=True)
        self.call('grant_revoke', ReferenceV2(schema_version=2, reference=self.runstate().grant_id), operator=True)
        self.denied('GRANT_REVOKED', self.call('reserve', self.reservation()))

    def test_m5_ac_11_imported_context_and_real_worker_refused(self):
        self.start()
        self.error('LOCAL_CONTEXT_REQUIRED', self.service.command, self.command('reserve', self.reservation()), {'role':'controller'})
        self.error('M5_WORKER_REQUIRED', self.service.enable_worker)
        self.error('M5_WORKER_REQUIRED', real_worker)
        self.error('M5_WORKER_REQUIRED', ExecutionLifecycleService, self.store, self.a.baseline, self.a.packages, object(), self.clock)
        record = self.qualification.model_copy(update={'assurance':'platform_qualified'})
        self.denied('M5_WORKER_REQUIRED', self.call('register', RegistrationV2(schema_version=2, family='QualificationV1', record=record), operator=True))

    def test_m5_ac_14_exact_project_and_run_budget_boundaries(self):
        self.start(caps=vector(tool_calls=1, execution_attempts=1, runtime_ms=1100))
        self.reserve()
        self.denied('BUDGET_EXHAUSTED', self.call('reserve', self.reservation(kind='validate', closure_evidence_digest=None,
            reservation=UsageV1(tool_calls=1, runtime_ms=1100))))
        self.assertEqual(1, len(self.state().effects))

    def test_m5_ac_14_concurrent_final_budget_and_CAS(self):
        self.start(caps=vector(tool_calls=1))
        command = self.command('reserve', self.reservation())
        other = command.model_copy(update={'request_id':str(uuid4())})
        def invoke(item):
            try:
                return self.service.command(item, self.controller).code
            except LifecycleError as error:
                return error.code
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(invoke, (command, other)))
        self.assertEqual(['OK','STALE_SEQUENCE'], sorted(outcomes))
        self.assertEqual(1, len(self.state().effects))

    def test_m5_ac_14_slot_fencing(self):
        self.start()
        first = self.reserve()
        self.launch(first)
        self.start()
        second = self.reserve()
        self.denied('DISPATCH_SLOT_BUSY', self.call('launch', effect_id=second))
        self.assertEqual(1, self.supervisor.calls)

    def test_m5_ac_14_reservation_maxima_and_model_denial(self):
        self.start()
        for usage in (UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=1099),
                      UsageV1(model_calls=1,tool_calls=1,execution_attempts=1,runtime_ms=1100),
                      UsageV1(tool_calls=0,execution_attempts=1,runtime_ms=1100)):
            with self.subTest(usage=usage):
                self.denied('SCOPE_DENIED', self.call('reserve', self.reservation(reservation=usage)))
        self.denied('LIMIT_EXCEEDED', self.call('reserve', self.reservation(maximum_evidence_bytes=4095)))

    def test_m5_ac_15_launch_replay_never_sends_twice(self):
        self.start()
        key = self.reserve()
        command = self.command('launch', effect_id=key)
        first = self.service.command(command, self.controller)
        count = self.state().event_sequence
        self.assertEqual(first, self.service.command(command, self.controller))
        self.assertEqual(count, self.state().event_sequence)
        self.assertEqual(1, self.supervisor.calls)

    def test_m5_ac_15_ambiguous_T_never_dispatches(self):
        self.start()
        key = self.reserve()
        command = self.command('launch', effect_id=key)
        def failure(stage):
            if stage == 'committed':
                raise KeyboardInterrupt()
        with patch.object(self.store, '_checkpoint', failure):
            self.error('COMMIT_OUTCOME_UNKNOWN', self.service.command, command, self.controller)
        self.assertEqual('launch_committed', self.effect(key).state)
        self.assertTrue(self.service.command(command, self.controller).ok)
        self.assertEqual(0, self.supervisor.calls)
        self.controller = self.service.controller(self.operator)
        self.assertEqual('uncertain', self.effect(key).state)

    def test_m5_ac_25_before_T_cancel_voids_without_dispatch(self):
        self.start()
        key = self.reserve()
        self.assertTrue(self.call('cancel', operator=True).ok)
        effect = self.effect(key)
        self.assertEqual('voided', effect.state)
        self.assertEqual(UsageV1(), effect.held)
        self.denied('INVALID_TRANSITION', self.call('launch', effect_id=key))
        self.assertEqual(0, self.supervisor.calls)

    def test_m5_ac_25_after_T_cancel_requires_host_stop(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        self.call('cancel', operator=True)
        self.assertEqual('cancelling', self.runstate().status)
        self.assertFalse(self.effect(key).stopped)
        self.service.stop(key, self.controller, host_stop=False)
        self.assertFalse(self.effect(key).stopped)
        stopped = self.service.stop(key, self.controller, usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        self.assertTrue(stopped.stopped)
        self.assertTrue(stopped.disposed)
        self.assertEqual('cancelled', stopped.state)
        self.assertEqual('unknown', stopped.target_effect)
        self.assertTrue(self.call('finalize', FinalizeV2(schema_version=2,status='cancelled')).ok)

    def test_m5_ac_27_restart_preserves_invocation_and_uncertainty(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        original = self.effect(key)
        old = self.controller
        self.controller = self.service.controller(self.operator)
        self.assertEqual('uncertain', self.effect(key).state)
        self.error('STALE_OWNER', self.service.command, self.command('launch',effect_id=key), old)
        self.service.synchronize(key, self.controller)
        self.assertEqual(original.invocation_id, self.effect(key).invocation_id)
        self.assertEqual(1, self.supervisor.calls)
        self.denied('INVALID_TRANSITION', self.call('launch',effect_id=key))

    def test_m5_ac_37_unknown_usage_keeps_holds(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        effect = self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1),unknown=('runtime_ms',))
        self.assertTrue(effect.stopped)
        self.assertEqual(1100,effect.held.runtime_ms)
        self.denied('UNCERTAIN_EFFECT',self.call('finalize',FinalizeV2(schema_version=2,status='partial')))
        self.denied('UNCERTAIN_EFFECT',self.call('reserve',self.reservation(retry_ordinal=1,reservation=UsageV1(tool_calls=1,execution_attempts=1,retry_attempts=1,runtime_ms=1100))))

    def test_m5_ac_36_versioned_checkpoint_bounds(self):
        self.start()
        checkpoint = self.service.checkpoint(self.run_id)
        self.reserve()
        self.assertEqual(self.run_id,self.service.validate_checkpoint(checkpoint).run_id)
        self.assertNotIn(b'permit',canonical_worker_bytes(checkpoint))
        self.error('CHECKPOINT_AHEAD',self.service.validate_checkpoint,checkpoint.model_copy(update={'last_event_sequence':9999}))
        self.error('CHECKPOINT_FOREIGN',self.service.validate_checkpoint,checkpoint.model_copy(update={'store_id':str(uuid4())}))
        self.error('UNSUPPORTED_VERSION',ExecutionCheckpointV2.model_validate,{'schema_version':1})

    def test_m5_ac_36_real_checkpoint_interrupt_replays_status(self):
        from typing_extensions import TypedDict
        from langgraph.graph import StateGraph, START, END
        from langgraph.types import interrupt, Command
        from langgraph.checkpoint.sqlite import SqliteSaver
        self.start()
        key = self.reserve()
        launch = self.command('launch', effect_id=key)
        class State(TypedDict):
            envelope: dict
        def node(state):
            self.service.validate_checkpoint(state['envelope'])
            self.assertTrue(self.service.command(launch,self.controller).ok)
            interrupt('synthetic fixture pause')
            return state
        graph = StateGraph(State)
        graph.add_node('fixture',node)
        graph.add_edge(START,'fixture')
        graph.add_edge('fixture',END)
        with SqliteSaver.from_conn_string(str(self.root/'checkpoint.sqlite3')) as saver:
            compiled = graph.compile(checkpointer=saver)
            config = {'configurable':{'thread_id':self.run_id}}
            compiled.invoke({'envelope':self.service.checkpoint(self.run_id).model_dump(mode='json')},config)
            compiled.invoke(Command(resume='explicit fixture response'),config)
        self.assertEqual(1,self.supervisor.calls)
