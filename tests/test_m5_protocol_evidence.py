"""Custody is authenticated separately from runner truth and business support."""
import copy
import hashlib
import hmac
from unittest.mock import patch
from threading import Event, Thread
from uuid import uuid4

from m5_support import *
from app.core.worker_protocol import frame, unframe
from app.core.worker_evidence import SyntheticEvidenceStore


def sign_changes(receipt, **changes):
    data = receipt.model_dump(mode='json')
    data.update(changes)
    data.pop('mac')
    data['mac'] = hmac.new(SYNTHETIC_KEY,b'ats:m5:receipt:v1\0'+wire(data),hashlib.sha256).hexdigest()
    return WorkerReceiptV1.model_validate(data)


class Protocol(M5Harness):
    def test_m5_ac_16_spool_writers_serialize_and_partial_files_count(self):
        self.start()
        key = self.reserve()
        ready,release = Event(),Event()
        failures = []
        def barrier(stage):
            if stage=='accepted':
                ready.set()
                if not release.wait(10):
                    raise AssertionError('Fixture barrier timeout')
        command = self.command('launch',effect_id=key)
        def launch():
            try:
                self.service.command(command,self.controller)
            except BaseException as error:
                failures.append(error)
        with patch.object(self.supervisor,'_checkpoint',barrier):
            thread = Thread(target=launch)
            thread.start()
            try:
                self.assertTrue(ready.wait(10))
                effect = self.effect(key)
                permit = self.store.record(effect.permit_digest,ExecutionPermitV2)
                invocation = self.store.record(effect.evidence_refs[0],WorkerInvocationV1)
                contender = FakeSupervisor(self.root/'spool',SYNTHETIC_KEY,self.deployment,self.clock)
                contender.bind(self.store._seal)
                self.error('STORE_BUSY',contender.deliver,permit,invocation,self.store._seal)
            finally:
                release.set()
                thread.join(15)
        self.assertFalse(thread.is_alive())
        self.assertEqual([],failures)
        self.assertEqual(1,self.supervisor.calls)
        (self.root/'spool'/'orphan.partial').write_bytes(b'x'*4096)
        with patch.object(self.supervisor,'MAX_SPOOL',4096):
            self.error('LIMIT_EXCEEDED',self.supervisor.ensure_capacity,1)
    def test_m5_ac_16_same_invocation_and_restart_no_second_start(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        effect = self.effect(key)
        permit = self.store.record(effect.permit_digest,ExecutionPermitV2)
        invocation = self.store.record(effect.evidence_refs[0],WorkerInvocationV1)
        original = self.supervisor.status(effect.invocation_id)
        self.assertEqual(original,self.supervisor.deliver(permit,invocation,self.store._seal))
        self.assertEqual(1,self.supervisor.calls)
        fresh = FakeSupervisor(self.root/'spool',SYNTHETIC_KEY,self.deployment,self.clock)
        fresh.bind(self.store._seal)
        self.assertEqual(original,fresh.deliver(permit,invocation,self.store._seal))
        self.assertEqual(0,fresh.calls)
        self.error('EVIDENCE_CONFLICT',fresh.deliver,permit,invocation.model_copy(update={'vm_id':str(uuid4())}),self.store._seal)
        self.error('LOCAL_CONTEXT_REQUIRED',fresh.deliver,permit,invocation,object())

    def test_m5_ac_17_frames_require_exact_length_and_mac(self):
        raw = b'{"operation":"status"}'
        packet = frame(raw,SYNTHETIC_KEY)
        self.assertEqual(raw,unframe(packet,SYNTHETIC_KEY))
        self.error('AUTHORITY_DENIED',unframe,packet[:-1]+bytes([packet[-1]^1]),SYNTHETIC_KEY)
        for bad in (packet[:-1],packet+b'x',(256*1024+1).to_bytes(4,'big')+b'x'*32):
            self.error('LIMIT_EXCEEDED',unframe,bad,SYNTHETIC_KEY)

    def test_m5_ac_27_missing_or_corrupt_spool_is_uncertainty(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        path = self.root/'spool'/'journal.json'
        original = path.read_bytes()
        path.write_bytes(original[:-1])
        self.error('RECOVERY_REQUIRED',self.supervisor.status,self.effect(key).invocation_id)
        path.write_bytes(original)
        path.rename(self.root/'spool'/'missing-fixture.json')
        self.error('RECOVERY_REQUIRED',self.supervisor.status,self.effect(key).invocation_id)
        self.assertFalse(self.effect(key).stopped)
        self.assertEqual(1,self.supervisor.calls)

    def test_m5_ac_29_forgery_binding_and_sequence_rejections(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        self.service.synchronize(key,self.controller)
        receipts = self.supervisor.stop(self.effect(key).invocation_id,self.store._seal,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        receipt = receipts[3]
        self.denied('AUTHORITY_DENIED',self.call('receipt',receipt.model_copy(update={'mac':'0'*64}),effect_id=key))
        for changes in ({'vm_id':str(uuid4())},{'effect_id':str(uuid4())},{'challenge':'f'*64},{'owner_epoch':999},
                        {'context_digest':sha(b'foreign')},{'sequence':99},{'previous_digest':sha(b'foreign')}):
            with self.subTest(changes=changes):
                self.denied('EVIDENCE_CONFLICT',self.call('receipt',sign_changes(receipt,**changes),effect_id=key))
        self.assertFalse(self.effect(key).stopped)
        self.service.synchronize(key,self.controller)
        self.assertTrue(self.effect(key).stopped)

    def test_m5_ac_29_guest_claim_cannot_be_host_stop(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        receipt = self.supervisor.status(self.effect(key).invocation_id)[0]
        self.error('EVIDENCE_CONFLICT',receipt.model_copy,update={'kind':'vm_off','source':'guest_supervisor'})
        self.supervisor.revoke_key()
        self.error('AUTHORITY_DENIED',self.supervisor.verify,receipt)
        self.assertFalse(self.effect(key).stopped)


class Evidence(M5Harness):
    def storage(self):
        return SyntheticEvidenceStore(self.root/'evidence',self.a.project,self.evidence_policy,self.clock,create=True)

    def manifest(self, key, item, storage):
        effect = self.effect(key)
        return EvidenceManifestV1(schema_version=1,project_id=self.a.project,run_id=self.run_id,attempt_id=effect.context.attempt_id,
            invocation_id=effect.invocation_id,closure_digest=identity(self.closure),policy_digest=identity(self.evidence_policy),
            objects=(item,),receipt_refs=(),retention_started_at=NOW)

    def test_m5_ac_31_stream_caps_partial_and_safe_preview(self):
        self.start()
        key = self.reserve()
        storage = self.storage()
        access = storage.access()
        raw = b'<script>inert</script>\x1b[31m'
        item = storage.collect(access,(raw,),stream='stdout',media_type='text/plain',source='runner_reported',expected_size=len(raw)+1,finished=False)
        self.assertFalse(item.complete)
        self.assertTrue(item.truncated)
        manifest = self.manifest(key,item,storage)
        storage.publish_manifest(access,manifest)
        preview = storage.preview(access,manifest,item.object_id)
        self.assertNotIn('<script>',preview)
        self.assertIn('&lt;script&gt;',preview)
        self.assertIn('\\u001b',preview)
        self.error('LIMIT_EXCEEDED',storage.collect,access,(b'x'*4097,),stream='report',media_type='application/json',source='runner_reported',expected_size=4096)
        self.error('PATH_POLICY',storage._path,'../../outside','.blob')

    def test_m5_ac_32_object_tamper_and_missing_publication(self):
        self.start()
        key = self.reserve()
        storage = self.storage()
        item = storage.collect(storage.access(),(b'{}',),stream='report',media_type='application/json',source='runner_reported',expected_size=2)
        manifest = self.manifest(key,item,storage)
        storage.publish_manifest(storage.access(),manifest)
        (storage.root/(item.object_id+'.blob')).write_bytes(b'[]')
        self.error('INTEGRITY_ERROR',storage.manifest,storage.access(),manifest.invocation_id,identity(manifest))
        (storage.root/(item.object_id+'.blob')).rename(storage.root/'orphan-fixture.blob')
        self.error('EVIDENCE_REQUIRED',storage.manifest,storage.access(),manifest.invocation_id,identity(manifest))

    def test_m5_ac_32_disk_failure_leaves_gap(self):
        storage = self.storage()
        def fault(stage):
            if stage == 'object_flushed':
                raise OSError('synthetic disk fault')
        with patch.object(storage,'_checkpoint',fault):
            self.error('STORE_FAILURE',storage.collect,storage.access(),(b'{}',),stream='report',media_type='application/json',source='runner_reported',expected_size=2)
        self.assertEqual(0,len(list(storage.root.glob('*.blob'))))
        self.assertEqual(1,len(list(storage.root.glob('*.partial'))))

    def test_m5_ac_33_private_access_sentinel_retention_no_purge(self):
        self.start()
        key = self.reserve()
        storage = self.storage()
        item = storage.collect(storage.access(),(b'synthetic-',b'sentinel'),stream='stdout',media_type='text/plain',source='runner_reported',
            expected_size=18,sentinels=(b'synthetic-sentinel',))
        self.assertEqual('quarantined',item.sensitivity)
        manifest = self.manifest(key,item,storage)
        storage.publish_manifest(storage.access(),manifest)
        self.error('EVIDENCE_CONFLICT',storage.preview,storage.access(),manifest,item.object_id)
        self.error('LOCAL_CONTEXT_REQUIRED',storage.read,{'project_id':self.a.project},manifest,item.object_id)
        self.error('SCOPE_DENIED',storage.export)
        self.error('SCOPE_DENIED',storage.purge)
        self.clock.value = '2026-11-15T00:00:00.000000Z'
        self.error('EVIDENCE_REQUIRED',storage.read,storage.access(),manifest,item.object_id)
        self.assertTrue((storage.root/(item.object_id+'.blob')).exists())

    def test_m5_ac_30_34_35_exact_m3_custody_does_not_prove_honesty(self):
        self.start()
        key = self.reserve()
        self.launch(key)
        batch, raw, aux = self.report(key)
        storage = self.storage()
        item = storage.collect(storage.access(),(raw,),stream='report',media_type='application/json',source='runner_reported',expected_size=len(raw))
        manifest = self.manifest(key,item,storage)
        manifest_digest = storage.publish_manifest(storage.access(),manifest)
        receipt = self.supervisor.collect(self.effect(key).invocation_id,manifest_digest,self.store._seal)
        self.service.synchronize(key,self.controller)
        self.service.stop(key,self.controller,usage=UsageV1(tool_calls=1,execution_attempts=1,runtime_ms=100))
        recorded,result,link = self.service.reconcile(key,self.controller,batch,raw,aux,storage,manifest_digest,identity(receipt))
        self.assertTrue(recorded.ok,recorded.code)
        self.assertEqual('complete',result.attempt_accounting)
        self.assertEqual('untrusted_import',result.provenance)
        self.assertEqual('unverified',result.closure_status)
        self.assertFalse(result.execution_authorized)
        self.assertEqual((),result.verified_support_criterion_ids)
        self.assertEqual('synthetic_verified',link.custody)
        self.assertEqual('unverified',link.assertion_honesty)
        self.assertEqual('unverified',link.business_support)
        self.assertTrue(self.call('finalize',FinalizeV2(schema_version=2,status='completed')).ok)
        before = self.runstate().request.subjects
        self.a.m0_decide('revoke')
        recorded_again,_,_ = self.service.reconcile(key,self.controller,batch,raw,aux,storage,manifest_digest,identity(receipt))
        self.assertTrue(recorded_again.ok)
        self.assertEqual(before,self.runstate().request.subjects)
        self.assertEqual('completed',self.runstate().status)

    def test_m5_ac_34_missing_and_duplicate_reports_preserve_m3_disposition(self):
        from app.core.result_reconciliation import reconcile_results
        self.start()
        key = self.reserve()
        for missing,duplicate,expected in ((True,False,'partial'),(False,True,'invalid_evidence')):
            with self.subTest(missing=missing,duplicate=duplicate):
                batch,raw,aux = self.report(key,missing=missing,duplicate=duplicate)
                result = reconcile_results(wire(self.a.fixture['baseline']),wire(self.a.fixture['plan']),wire(self.a.fixture['package']),batch,raw,aux)
                self.assertEqual(expected,result.attempt_accounting)
                self.assertFalse(result.execution_authorized)
                self.assertEqual((),result.verified_support_criterion_ids)
