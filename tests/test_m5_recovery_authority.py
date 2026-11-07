"""Real-process V2 integration, crash boundaries and absence of import effects."""
from contextlib import closing
import json
from pathlib import Path
from queue import Empty, Queue
import sqlite3
import subprocess
import sys
import time
from threading import Thread
from unittest.mock import patch

from m5_support import *
from test_m4_authority_guards import Child
from app.core.lifecycle_service import authority_guards


class JsonChild(Child):
    def __init__(self, config):
        self.p = subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('m5_process_helper.py'))],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
        self.q = Queue()
        def reader():
            for line in self.p.stdout:
                self.q.put(json.loads(line))
        self.thread = Thread(target=reader,daemon=True)
        self.thread.start()
        self.p.stdin.write(json.dumps(config)+'\n')
        self.p.stdin.flush()

    def signal(self, value):
        self.p.stdin.write(value+'\n')
        self.p.stdin.flush()


class RecoveryAuthority(M5Harness):
    def crash(self, command, stage):
        config = {'root':str(self.root),'deployment':self.deployment,'operation':'crash','stage':stage,
                  'command':command.model_dump(mode='json')}
        result = subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('m5_process_helper.py'))],
            input=json.dumps(config)+'\n',text=True,capture_output=True,timeout=30)
        self.assertEqual(73,result.returncode,result.stderr)
        emitted = json.loads(result.stdout.splitlines()[0])
        self.assertEqual('command',emitted['stage'])
        self.operator = self.store.operator_context(recover=True)
        self.controller = self.service.controller(self.operator)
        return ExecutionCommandV2.model_validate(emitted['command'])

    def test_m5_ac_12_13_integrated_actual_T_holds_real_revokers(self):
        self.start()
        key = self.reserve()
        child = [None]
        at_T = [None]
        def barrier(stage):
            if stage == 'before_commit':
                child[0] = Child(self.a,'m2r',long_writer=True)
                self.addCleanup(child[0].close)
                self.assertEqual('before_commit',child[0].get()['stage'])
                child[0].commit()
                with self.assertRaises(Empty):
                    child[0].get(.25)
            elif stage == 'committed':
                at_T[0] = time.perf_counter_ns()
        with patch.object(self.store,'_checkpoint',barrier):
            self.launch(key)
        result = child[0].get()
        self.assertEqual('committed',result['stage'])
        self.assertGreater(result['time'],at_T[0])
        self.assertLessEqual(self.supervisor.calls,1)
        self.assertFalse(self.effect(key).stopped)

    def test_m5_ac_13_WAL_and_guard_error_leave_authorities_unchanged(self):
        self.start()
        self.reserve()
        with closing(sqlite3.connect(self.a.packages.path)) as connection:
            self.assertEqual('wal',connection.execute('PRAGMA journal_mode=WAL').fetchone()[0])
        before = self.a.packages.path.read_bytes()
        self.error('INTEGRITY_ERROR',self.call,'reserve',self.reservation(kind='validate',closure_evidence_digest=None))
        self.assertEqual(before,self.a.packages.path.read_bytes())
        with closing(sqlite3.connect(self.a.packages.path)) as connection:
            connection.execute('PRAGMA journal_mode=DELETE')
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with authority_guards(self.a.baseline,self.a.packages,self.store.path):
                raise RuntimeError('fixture')
        self.a.m2r_decide('plan','revoke')
        self.assertFalse(reviews.assess_package_review(self.a.packages,self.a.baseline,self.a.fixture['package']['digest']).package_review_effective)

    def test_m5_ac_13_parent_plan_revoker_process_waits_through_v2_T(self):
        self.start()
        key = self.reserve()
        child = [None]
        at_T = [None]
        def barrier(stage):
            if stage == 'before_commit':
                child[0] = JsonChild({'operation':'revoke_plan','root':str(self.root),'project':self.a.project,
                                      'digest':self.a.fixture['plan']['digest']})
                self.addCleanup(child[0].close)
                self.assertEqual('before_commit',child[0].get()['stage'])
                child[0].commit()
                with self.assertRaises(Empty):
                    child[0].get(.25)
            elif stage == 'committed':
                at_T[0] = time.perf_counter_ns()
        with patch.object(self.store,'_checkpoint',barrier):
            self.launch(key)
        result = child[0].get()
        self.assertEqual('committed',result['stage'])
        self.assertGreater(result['time'],at_T[0])
        self.assertEqual(0,self.supervisor.calls)

    def test_m5_ac_14_independent_controllers_fenced_before_last_budget(self):
        self.start(caps=vector(tool_calls=1))
        config = {'operation':'race','root':str(self.root),'deployment':self.deployment,
                  'command':self.command('reserve',self.reservation()).model_dump(mode='json')}
        first = JsonChild(config)
        self.addCleanup(first.close)
        self.assertEqual('command',first.get()['stage'])
        second = JsonChild(config)
        self.addCleanup(second.close)
        self.assertEqual('command',second.get()['stage'])
        first.signal('go')
        second.signal('go')
        self.assertEqual(['OK','STALE_OWNER'],sorted([first.get()['code'],second.get()['code']]))
        self.assertEqual(0,first.p.wait(timeout=10))
        self.assertEqual(0,second.p.wait(timeout=10))
        self.assertEqual(1,len(self.state().effects))
        self.assertEqual(1,self.state().effects[0].held.tool_calls)
        self.assertEqual(0,self.supervisor.calls)

    def test_m5_ac_13_actual_authority_hot_journals_are_not_recovered(self):
        program = '''import os,sqlite3,sys
c=sqlite3.connect(sys.argv[1],isolation_level=None)
c.execute('PRAGMA cache_size=10');c.execute('PRAGMA synchronous=FULL');c.execute('BEGIN IMMEDIATE')
if sys.argv[3]=='m0':
 c.execute('UPDATE project_state SET review_sequence=99')
 c.execute('INSERT INTO snapshots VALUES(?,?,NULL,?)',(sys.argv[2],'sha256:'+'e'*64,b'x'*3000000))
else:
 c.execute('DROP TRIGGER store_metadata_no_update')
 c.execute('UPDATE store_metadata SET content=?',(b'x'*3000000,))
os._exit(73)
'''
        # Temporary, synthetic authority files only; failed reads must leave
        # both database and its actual hot rollback journal byte-identical.
        for kind in ('m0','m2r'):
            with self.subTest(kind=kind):
                directory = self.root/('hot-'+kind)
                directory.mkdir()
                authorities = Authorities(directory)
                path = authorities.baseline.path if kind=='m0' else authorities.packages.path
                result = subprocess.run([sys.executable,'-B','-c',program,str(path),authorities.project,kind],text=True,capture_output=True,timeout=20)
                self.assertEqual(73,result.returncode,result.stderr)
                journal = Path(str(path)+'-journal')
                self.assertTrue(journal.exists())
                before = path.read_bytes(),journal.read_bytes()
                with self.assertRaises(LifecycleError) as caught:
                    with authority_guards(authorities.baseline,authorities.packages,self.store.path):
                        self.fail('Hot authority admitted')
                self.assertEqual('RECOVERY_REQUIRED',caught.exception.code)
                self.assertEqual(before,(path.read_bytes(),journal.read_bytes()))

    def test_m5_ac_13_ledger_busy_refuses_without_unlocked_fallback(self):
        helper = subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('m5_process_helper.py'))],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            helper.stdin.write(json.dumps({'root':str(self.root),'operation':'lock'})+'\n')
            helper.stdin.flush()
            self.assertEqual('locked',json.loads(helper.stdout.readline())['stage'])
            self.error('STORE_BUSY',self.store.snapshot)
            helper.stdin.write('release\n')
            helper.stdin.flush()
            self.assertEqual(0,helper.wait(timeout=10))
        finally:
            if helper.poll() is None:
                helper.kill()
                helper.wait(timeout=10)
            for stream in (helper.stdin,helper.stdout,helper.stderr):
                stream.close()
        self.store.snapshot()

    def test_m5_ac_15_crash_before_reservation_commit_recovers_without_effect(self):
        self.start()
        self.crash(self.command('reserve',self.reservation()),'before_commit')
        self.assertEqual((),self.state().effects)
        self.assertEqual(0,self.supervisor.calls)

    def test_m5_ac_15_after_T_and_accept_crashes_never_redispatch(self):
        self.start()
        first = self.reserve()
        self.crash(self.command('launch',effect_id=first),'after_T')
        self.assertEqual('uncertain',self.effect(first).state)
        self.error('UNCERTAIN_EFFECT',self.supervisor.status,self.effect(first).invocation_id)
        self.assertEqual(0,self.supervisor.calls)
        self.assertEqual(self.effect(first).request.reservation,self.effect(first).held)

    def test_m5_ac_16_27_supervisor_accept_intent_start_fault_matrix(self):
        # Each case has independent stores and a fresh invocation; subprocesses
        # actually exit at each publication boundary.
        for stage,expected in (('accepted',('accepted',)),('start_intent',('accepted','start_intent')),
                               ('vm_started',('accepted','start_intent','vm_started'))):
            with self.subTest(stage=stage):
                nested = M5Harness('runTest')
                nested.setUp()
                try:
                    nested.start()
                    key = nested.reserve()
                    config = {'root':str(nested.root),'deployment':nested.deployment,'operation':'crash','stage':stage,
                              'command':nested.command('launch',effect_id=key).model_dump(mode='json')}
                    result = subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('m5_process_helper.py'))],
                        input=json.dumps(config)+'\n',text=True,capture_output=True,timeout=30)
                    self.assertEqual(73,result.returncode,result.stderr)
                    nested.operator = nested.store.operator_context(recover=True)
                    nested.controller = nested.service.controller(nested.operator)
                    effect = nested.effect(key)
                    self.assertEqual('uncertain',effect.state)
                    self.assertEqual(expected,tuple(receipt.kind for receipt in nested.supervisor.status(effect.invocation_id)))
                    nested.service.synchronize(key,nested.controller)
                    self.assertFalse(nested.effect(key).stopped)
                    self.assertEqual(0,nested.supervisor.calls)
                finally:
                    nested.doCleanups()

    def test_m5_ac_02_import_has_no_legacy_filesystem_process_network_effects(self):
        program = '''import sys,os
def guard(event,args):
    if event in ('subprocess.Popen','socket.__new__','socket.connect','os.system','os.mkdir','os.remove','os.rename','sqlite3.connect'):
        raise AssertionError('effect during import')
    if event=='open':
        mode,flags=args[1],args[2]
        if isinstance(mode,str) and any(c in mode for c in 'wax+') or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            raise AssertionError('write during import')
sys.addaudithook(guard)
import app.worker_contracts,app.execution_lifecycle_contracts
import app.core.execution_lifecycle_store,app.core.execution_lifecycle_service
import app.core.artifact_closure,app.core.worker_protocol,app.core.worker_evidence,app.core.execution_conservation
assert 'app.config' not in sys.modules
assert 'app.core.evaluator_engine' not in sys.modules
assert 'app.core.react_controller' not in sys.modules
'''
        result = subprocess.run([sys.executable,'-B','-c',program],text=True,capture_output=True,timeout=20)
        self.assertEqual(0,result.returncode,result.stderr)

    def test_m5_ac_25_monitor_revocation_and_heartbeat_runtime_stop_simulations(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        self.service.monitor(self.controller)
        self.assertFalse(self.effect(key).stopped)
        self.a.m0_decide('revoke')
        self.service.monitor(self.controller)
        self.assertTrue(self.effect(key).stopped)
        self.assertEqual('cancelling',self.runstate().status)
        self.assertEqual(self.effect(key).request.reservation,self.effect(key).held)

    def test_m5_ac_25_37_explicit_tick_does_not_make_unknown_usage_free(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        self.clock.value = '2026-11-07T00:00:06.000000Z'
        self.clock.tick = 6000
        self.assertEqual((self.effect(key).invocation_id,),self.supervisor.tick())
        self.service.synchronize(key,self.controller)
        self.assertTrue(self.effect(key).stopped)
        self.assertEqual(self.effect(key).request.reservation,self.effect(key).held)
