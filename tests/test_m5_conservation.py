"""Independent V1 bytes/balance vectors before substantive V2 bridge code."""
from pathlib import Path
from contextlib import closing
from uuid import uuid4
import sqlite3

from test_m4_reservations import LifecycleHarness, caps
from app.core.execution_conservation import inspect_predecessor, activate_successor, successor_rehearsal
from app.worker_contracts import canonical_worker_bytes
from app.core.execution_lifecycle_store import ExecutionLifecycleStore
from app.core.lifecycle_store import LifecycleStore
from app.lifecycle_contracts import LifecycleError, UsageV1


class Conservation(LifecycleHarness):
    def test_m5_ac_03_actual_v2_seed_conserves_nonzero_counters_and_history(self):
        self.start()
        effect = self.reserve()
        self.launch(effect)
        self.assertTrue(self.settle(effect).ok)
        before = self.db.read_bytes()
        metadata, state = successor_rehearsal(self.store,str(uuid4()))
        successor = ExecutionLifecycleStore(Path(self.tmp.name)/'rehearsal.sqlite3')
        successor.create(successor.path,canonical_worker_bytes(metadata),canonical_worker_bytes(state))
        loaded_metadata, loaded = successor.snapshot()
        self.assertEqual(self.state().revision,loaded.revision)
        self.assertEqual(self.state().event_sequence,loaded.event_sequence)
        self.assertEqual(self.state().budget_policy,loaded.policy)
        self.assertEqual(UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=1000,cost_microunits=10),loaded.historical_consumed)
        self.assertEqual(UsageV1(),loaded.historical_held)
        self.assertEqual(1,loaded_metadata.predecessor.effect_count)
        self.error('SCOPE_DENIED',successor.operator_context)
        self.assertEqual(before,self.db.read_bytes())

    def test_m5_ac_03_read_only_history_conservation(self):
        self.start()
        effect = self.reserve()
        self.launch(effect)
        self.assertTrue(self.settle(effect).ok)
        before = self.db.read_bytes()
        plan = inspect_predecessor(self.store)
        # These numbers come from fixture policy, not from the planner's sums.
        self.assertEqual(UsageV1(tool_calls=1, execution_attempts=1, runtime_ms=1000, cost_microunits=10), plan.consumed)
        self.assertEqual(UsageV1(), plan.held)
        self.assertEqual((effect,), plan.effect_ids)
        self.assertEqual(self.state().revision, plan.command_count)
        self.assertEqual(self.state().event_sequence, plan.event_sequence)
        self.assertFalse(plan.activation_authorized)
        self.assertEqual(before, self.db.read_bytes())
        with self.assertRaises(LifecycleError):
            activate_successor(plan)

    def test_m5_ac_03_unresolved_holds_cannot_migrate(self):
        self.start()
        self.reserve()
        self.error('UNCERTAIN_EFFECT', inspect_predecessor, self.store)
        self.assertEqual(caps(), self.runstate().request.budgets)

    def test_m5_ac_02_v1_v2_store_identity_separation(self):
        successor = ExecutionLifecycleStore(Path(self.tmp.name) / 'v2.sqlite3')
        successor.create(successor.path, b'{}', b'{}')
        self.error('STORE_IDENTITY_MISMATCH', LifecycleStore(successor.path).snapshot)
        with self.assertRaises(LifecycleError) as caught:
            with ExecutionLifecycleStore(self.db).open():
                self.fail('V2 accepted V1')
        self.assertEqual('STORE_IDENTITY_MISMATCH', caught.exception.code)

    def test_m5_ac_03_unknown_schema_and_version_refused(self):
        path = Path(self.tmp.name) / 'v2.sqlite3'
        store = ExecutionLifecycleStore(path)
        store.create(path, b'{}', b'{}')
        with closing(sqlite3.connect(path)) as connection:
            connection.execute('PRAGMA user_version=3')
        with self.assertRaises(LifecycleError) as caught:
            with store.open():
                self.fail('future version accepted')
        self.assertEqual('UNSUPPORTED_VERSION', caught.exception.code)
