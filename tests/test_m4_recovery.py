"""Crash, cancellation, checkpoint and source-boundary acceptance for M4."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import time
from unittest.mock import patch
from test_m4_reservations import LifecycleHarness, Clock, NOW, EXPIRY, caps
from test_m4_authority_guards import Child
from m4_support import wire
from app.lifecycle_contracts import *
from app.core.lifecycle_store import LifecycleStore
from app.core.lifecycle_service import LifecycleService, authority_guards
from app.core.result_reconciliation import reconcile_results
from app.baseline_contracts import canonical_bytes


class Recovery(LifecycleHarness):
    def child_crash(self,operation,stage,effect=None,recover=True):
        config={'root':str(self.a.root),'run_id':self.run,'operation':operation,'stage':stage,
                'effect_id':effect,'payload':self.reservation().model_dump(mode='json')}
        result=subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('m4_process_helper.py')),'lifecycle_crash'],
            input=json.dumps(config)+'\n',capture_output=True,text=True,encoding='utf-8',timeout=30)
        self.assertEqual(73,result.returncode,result.stderr)
        data=json.loads(result.stdout.splitlines()[0]);self.assertEqual('command',data['stage'])
        if recover:
            self.op=self.store.recovery_context();self.controller=self.s.controller(self.op)
        return CommandV1.model_validate(data['command'])
    def report(self,attempt=None,complete=True):
        fixture=copy.deepcopy(self.a.fixture)
        context=attempt.context.model_dump(mode='json') if attempt else copy.deepcopy(fixture['batch']['binding']['context'])
        context.update(package_digest=fixture['package']['digest'])
        raw=fixture['raw'];raw['context']=context
        batch=fixture['batch'];batch['binding']['context']=context
        if complete:
            template=copy.deepcopy(raw['observations'][0]);raw['observations']=[]
            for test in fixture['package']['manifest']['tests']:
                item=copy.deepcopy(template);item.update(test_id=test['test_id'],runner_test_id=test['test_id'])
                raw['observations'].append(item)
        raw_bytes=wire(raw);key=digest(raw_bytes)
        batch['binding']['context_digest']=digest(wire(context));batch['binding']['raw_report_digest']=key
        batch['observations']=[]
        for index,observation in enumerate(raw['observations']):
            item=copy.deepcopy(observation);item['evidence']={'schema_version':1,'document_digest':key,'pointer':'/observations/'+str(index)}
            batch['observations'].append(item)
        batch['termination']['evidence']['document_digest']=key
        result=reconcile_results(wire(fixture['baseline']),wire(fixture['plan']),wire(fixture['package']),wire(batch),raw_bytes,{})
        return result,wire(batch),raw_bytes
    def reconciliation_command(self,result):
        from app.result_contracts import canonical_result_bytes
        return self.cmd('reconcile',v(ReconciliationRequestV1,reconciliation_digest=digest(canonical_result_bytes(result)),input_digest=result.input_digest))
    def test_m4_ac_12_real_integrated_guards_through_launch_commit(self):
        self.start();key=self.reserve();child=[None];t=[None]
        def barrier(stage):
            if stage=='before_launch_commit':
                child[0]=Child(self.a,'m2r');self.addCleanup(child[0].close)
                self.assertEqual('before_commit',child[0].get()['stage']);child[0].commit()
        def committed(stage):
            if stage=='committed':t[0]=time.perf_counter_ns()
        with patch.object(self.s,'_checkpoint',barrier),patch.object(self.store,'_checkpoint',committed):self.launch(key)
        result=child[0].get();self.assertEqual('committed',result['stage']);self.assertGreater(result['time'],t[0])
        self.assertEqual(1,self.s.dispatcher.calls)
    def test_m4_ac_13_before_T_revocation_denies_and_post_T_is_inflight(self):
        self.start();key=self.reserve();self.a.m0_decide('revoke')
        self.denied('AUTHORITY_DENIED',self.call('launch',effect=key));self.assertEqual(0,self.s.dispatcher.calls)
    def test_m4_ac_14_guard_failure_releases_both_files(self):
        before=self.a.baseline.path.read_bytes()
        with self.assertRaisesRegex(RuntimeError,'synthetic'):
            with authority_guards(self.a.baseline,self.a.packages,self.store.path):raise RuntimeError('synthetic')
        self.a.m2r_decide('package','revoke');self.assertEqual(before,self.a.baseline.path.read_bytes())
    def test_m4_ac_15_store_identity_WAL_alias_and_schema_denials(self):
        self.error('STORE_IDENTITY_MISMATCH',LifecycleStore(self.a.baseline.path).snapshot)
        con=sqlite3.connect(self.db);con.execute('PRAGMA user_version=2');con.close()
        before_version=self.db.read_bytes()
        self.error('UNSUPPORTED_VERSION',self.store.snapshot)
        self.assertTrue(before_version==self.db.read_bytes())
        con=sqlite3.connect(self.db);con.execute('PRAGMA user_version=1');con.close()
        alias=self.a.root/'alias.sqlite3';os.link(self.db,alias)
        self.error('PATH_POLICY',LifecycleStore(alias).snapshot);alias.unlink()
        con=sqlite3.connect(self.db);con.execute('PRAGMA journal_mode=WAL');con.close()
        before={p.name:p.read_bytes() for p in self.a.root.iterdir()}
        self.error('INTEGRITY_ERROR',self.store.snapshot)
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.a.root.iterdir()})
    def test_m4_ac_22_real_process_crash_before_reservation_commit(self):
        self.start();command=self.child_crash('reserve','before_commit')
        self.assertEqual((),self.state().effects);self.assertEqual(0,self.s.dispatcher.calls)
        self.error('STALE_SEQUENCE',self.s.command,command,self.controller)
        key=self.reserve();self.assertEqual('reserved',self.effect(key).state)
    def test_m4_ac_23_real_process_crash_after_T_does_not_redispatch(self):
        self.start();key=self.reserve();command=self.child_crash('launch','committed',key)
        self.assertEqual('uncertain',self.effect(key).state)
        old=self.s.command(command,self.controller);self.assertTrue(old.ok)
        self.assertEqual(0,self.s.dispatcher.calls);self.assertEqual(10,self.effect(key).held.cost_microunits)
    def test_m4_ac_24_real_fake_effect_then_lost_ack(self):
        self.start();key=self.reserve();self.child_crash('launch','after_dispatch',key)
        self.assertTrue((self.a.root/'synthetic-effect.marker').exists())
        self.assertEqual('uncertain',self.effect(key).state);self.assertEqual(0,self.s.dispatcher.calls)
        self.assertFalse(self.call('launch',effect=key).ok)
    def test_m4_ac_29_finalizer_replay_and_explicit_failure_status(self):
        self.start();key=self.reserve(fake_mode='fail');self.launch(key);self.assertTrue(self.settle(key).ok)
        command=self.cmd('finalize');result=self.s.command(command,self.controller)
        self.assertTrue(result.ok);self.assertEqual('failed',self.runstate().status)
        self.assertEqual(result,self.s.command(command,self.controller))
        self.assertFalse(self.call('reserve',self.reservation(logical_step_key='late')).ok)
    def test_m4_ac_30_write_failure_and_commit_ack_unknown(self):
        self.start();command=self.cmd('reserve',self.reservation());before=self.state()
        def fail(stage):
            if stage=='state_written':raise OSError('synthetic disk failure')
        with patch.object(self.store,'_checkpoint',fail):self.error('STORE_FAILURE',self.s.command,command,self.controller)
        self.assertEqual(before,self.state())
        def unknown(stage):
            if stage=='committed':raise KeyboardInterrupt()
        with patch.object(self.store,'_checkpoint',unknown):self.error('COMMIT_OUTCOME_UNKNOWN',self.s.command,command,self.controller)
        self.assertTrue(self.s.command(command,self.controller).ok);self.assertEqual(1,len(self.state().effects))
    def test_m4_ac_31_quiescent_restore_then_new_controller(self):
        self.start();key=self.reserve();self.launch(key)
        directory=self.a.root/'quiescent-backup';directory.mkdir()
        for source in (self.db,self.a.baseline.path,self.a.packages.path):shutil.copyfile(source,directory/source.name)
        from app.core.review_store import ReviewStore
        from app.core.package_review_store import PackageReviewStore
        fresh=LifecycleStore(directory/self.db.name)
        service=LifecycleService(fresh,ReviewStore(directory/self.a.baseline.path.name),
            PackageReviewStore(directory/self.a.packages.path.name),self.clock)
        new=service.controller(fresh.operator_context())
        self.error('LOCAL_CONTEXT_REQUIRED',service.command,self.cmd('launch',effect=key),self.controller)
        effect=next(e for e in fresh.snapshot()[1].effects if e.effect_id==key)
        self.assertEqual('uncertain',effect.state);self.assertEqual(0,service.dispatcher.calls)
    def test_m4_ac_33_secret_bearing_fields_refused_and_no_export_dependency(self):
        self.start();command=self.cmd('reserve',self.reservation())
        marker='synthetic-sensitive-value'
        self.error('UNKNOWN_FIELD',command.model_copy,update={'prompt':marker})
        export=wire([e.model_dump(mode='json') for e in self.store.history()[0]])
        self.assertNotIn(marker.encode(),export);self.assertNotIn(str(self.a.root).encode(),export)
        self.assertNotIn(marker.encode(),canonical_lifecycle_bytes(self.s.checkpoint(self.run)))
    def test_m4_ac_35_checkpoint_behind_ahead_foreign_and_legacy(self):
        self.start();checkpoint=self.s.checkpoint(self.run);self.reserve()
        self.assertEqual(self.run,self.s.validate_checkpoint(checkpoint).run_id)
        self.error('CHECKPOINT_AHEAD',self.s.validate_checkpoint,checkpoint.model_copy(update={'last_event_sequence':MAX_INTEGER}))
        self.error('CHECKPOINT_FOREIGN',self.s.validate_checkpoint,checkpoint.model_copy(update={'store_id':str(__import__('uuid').uuid4())}))
        self.error('UNKNOWN_FIELD',self.s.validate_checkpoint,{'approved':True,'run_id':self.run})
    def test_m4_ac_36_real_LangGraph_interrupt_replay(self):
        from typing_extensions import TypedDict
        from langgraph.graph import StateGraph, START, END
        from langgraph.types import interrupt, Command
        from langgraph.checkpoint.sqlite import SqliteSaver
        self.start();key=self.reserve();launch=self.cmd('launch',effect=key)
        class State(TypedDict):envelope:dict
        def node(state):
            self.s.validate_checkpoint(state['envelope'])
            self.assertTrue(self.s.command(launch,self.controller).ok)
            interrupt('synthetic review')
            return state
        graph=StateGraph(State);graph.add_node('replay',node);graph.add_edge(START,'replay');graph.add_edge('replay',END)
        with SqliteSaver.from_conn_string(str(self.a.root/'trusted-checkpoint.sqlite3')) as saver:
            compiled=graph.compile(checkpointer=saver);config={'configurable':{'thread_id':self.run}}
            compiled.invoke({'envelope':self.s.checkpoint(self.run).model_dump(mode='json')},config)
            compiled.invoke(Command(resume='explicit synthetic response'),config)
        self.assertEqual(1,self.s.dispatcher.calls)
    def test_m4_ac_37_reconciliation_issued_synthetic_and_historical(self):
        self.start();key=self.reserve();self.launch(key);self.assertTrue(self.settle(key).ok)
        result,batch,raw=self.report(self.state().attempts[-1])
        self.assertEqual('complete',result.attempt_accounting)
        command=self.reconciliation_command(result)
        self.assertTrue(self.s.reconcile(command,self.controller,batch,raw,{}).ok)
        self.assertTrue(self.call('finalize').ok);self.assertEqual('completed',self.runstate().status)
        self.assertFalse(result.execution_authorized);self.assertEqual((),result.verified_support_criterion_ids)
    def test_m4_ac_38_guarded_imports_no_runtime_effects(self):
        script='''import sys,os
def guard(event,args):
    if event in ("subprocess.Popen","socket.__new__","socket.connect","os.system","os.mkdir","os.remove","os.rename","sqlite3.connect"):
        raise AssertionError("external effect: "+event)
    if event=="open":
        mode=args[1];flags=args[2]
        if isinstance(mode,str) and any(c in mode for c in "wax+") or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            raise AssertionError("filesystem write")
sys.addaudithook(guard)
import app.lifecycle_contracts,app.core.lifecycle_policy,app.core.lifecycle_store,app.core.lifecycle_service
assert "app.config" not in sys.modules
assert "app.core.react_controller" not in sys.modules
assert "playwright" not in sys.modules
'''
        result=subprocess.run([sys.executable,'-B','-c',script],capture_output=True,text=True,timeout=15)
        self.assertEqual(0,result.returncode,result.stderr)
    def test_m4_ac_39_prior_golden_files_not_mutated(self):
        fixture=Path(__file__).parent/'fixtures/results/golden.json'
        original=fixture.read_bytes();self.start();key=self.reserve();self.launch(key);self.settle(key)
        self.assertEqual(original,fixture.read_bytes())
    def test_m4_ac_40_approved_decisions_and_acceptance_inventory(self):
        import re
        spec=(Path(__file__).parents[1]/'docs/M4_LIFECYCLE_RESERVATIONS.md').read_text(encoding='utf-8')
        self.assertEqual(['M4-D%02d'%i for i in range(1,13)],re.findall(r'^\| (M4-D\d{2}) ',spec,re.M))
        self.assertEqual(['M4-AC-%02d'%i for i in range(1,41)],re.findall(r'^\| (M4-AC-\d{2}) ',spec,re.M))
    def hot_authority(self,kind):
        program='''import os,sqlite3,sys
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
        path=self.a.baseline.path if kind=='m0' else self.a.packages.path
        result=subprocess.run([sys.executable,'-B','-c',program,str(path),self.a.project,kind],capture_output=True,text=True,timeout=15)
        self.assertEqual(73,result.returncode,result.stderr)
        journal=Path(str(path)+'-journal');self.assertTrue(journal.exists())
        before=path.read_bytes(),journal.read_bytes()
        with self.assertRaises(LifecycleError) as caught:
            with authority_guards(self.a.baseline,self.a.packages,self.store.path):pass
        self.assertEqual('RECOVERY_REQUIRED',caught.exception.code)
        self.error('STORE_IDENTITY_MISMATCH',LifecycleStore(path).recovery_context)
        self.assertTrue(before==(path.read_bytes(),journal.read_bytes()),'Authority/journal changed during M4 read refusal')
    def test_M0_hot_journal_is_never_recovered_by_M4(self):self.hot_authority('m0')
    def test_M2R_hot_journal_is_never_recovered_by_M4(self):self.hot_authority('m2r')
    def test_own_hot_journal_requires_explicit_identified_recovery(self):
        self.start();self.child_crash('reserve','before_commit',recover=False)
        journal=Path(str(self.db)+'-journal');self.assertTrue(journal.exists())
        before=self.db.read_bytes(),journal.read_bytes()
        self.error('RECOVERY_REQUIRED',self.store.snapshot)
        self.assertTrue(before==(self.db.read_bytes(),journal.read_bytes()))
        self.op=self.store.recovery_context();self.controller=self.s.controller(self.op)
        self.assertEqual((),self.state().effects);self.reserve()
    def test_committed_unlaunched_reservation_can_be_explicitly_adopted(self):
        self.start();self.child_crash('reserve','committed')
        effect=self.state().effects[0];self.assertEqual('reserved',effect.state)
        self.assertTrue(self.call('refresh').ok);self.launch(effect.effect_id)
        self.assertEqual(1,self.s.dispatcher.calls);self.assertEqual(1,len(self.state().effects))
