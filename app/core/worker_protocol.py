"""Bounded authenticated frames and a durable, explicitly synthetic supervisor.

There is no VM, subprocess, shell, socket or real-worker implementation here.
The caller explicitly supplies a private temporary spool and ephemeral test key.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
from dataclasses import dataclass
from datetime import datetime
from contextlib import contextmanager
from functools import wraps
from threading import RLock
from uuid import uuid4

from app.lifecycle_contracts import LifecycleError, UsageV1, _tree
from app.worker_contracts import (
    WorkerReceiptV1, WorkerInvocationV1, MAX_ENVELOPE, canonical_worker_bytes, json_bytes, identity,
    SyntheticResetEvidenceV1,
)
from app.execution_lifecycle_contracts import ExecutionPermitV2
from app.core.baseline_files import validate_path


def _mac(key: bytes, domain: bytes, raw: bytes) -> str:
    return hmac.new(key, b'ats:m5:' + domain + b'\0' + raw, hashlib.sha256).hexdigest()


def frame(raw: bytes, key: bytes) -> bytes:
    if type(raw) is not bytes or len(raw) > MAX_ENVELOPE or type(key) is not bytes or len(key) != 32:
        raise LifecycleError('LIMIT_EXCEEDED')
    return len(raw).to_bytes(4, 'big') + raw + bytes.fromhex(_mac(key, b'frame:v1', raw))


def unframe(packet: bytes, key: bytes) -> bytes:
    if type(key) is not bytes or len(key) != 32:
        raise LifecycleError('INVALID_INPUT')
    if type(packet) is not bytes or len(packet) < 36 or len(packet) > MAX_ENVELOPE+36:
        raise LifecycleError('LIMIT_EXCEEDED')
    size = int.from_bytes(packet[:4], 'big')
    if size > MAX_ENVELOPE or len(packet) != size+36:
        raise LifecycleError('LIMIT_EXCEEDED')
    raw = packet[4:-32]
    if not hmac.compare_digest(_mac(key, b'frame:v1', raw), packet[-32:].hex()):
        raise LifecycleError('AUTHORITY_DENIED')
    return raw


@dataclass(frozen=True)
class SyntheticResetProof:
    evidence: SyntheticResetEvidenceV1
    seal: object


def serialized(method):
    @wraps(method)
    def call(self, *args, **kwargs):
        with self._write_lock():
            return method(self, *args, **kwargs)
    return call


class FakeSupervisor:
    """Only this concrete fake is accepted by P1. Restarts load the same spool.

    Local context seals protect against imported data, not hostile Python callers.
    Disk publication and the V2 transaction remain separate durability boundaries.
    """
    MAX_SPOOL = 16*1024*1024
    INVOCATION_RESERVE = 1024*1024

    def __init__(self, root: Path, key: bytes, deployment_id: str, clock, *, create: bool = False):
        if type(key) is not bytes or len(key) != 32:
            raise LifecycleError('INVALID_INPUT')
        self.root = Path(root)
        self.key = key
        self.deployment_id = deployment_id
        self.clock = clock
        self._issuer = None
        self._reset_proofs = {}
        self._reset_seal = object()
        self._revoked_key = False
        self.calls = 0
        self._mutex = RLock()
        self._lock_depth = 0
        if create:
            self.root.mkdir(mode=0o700)
            self._publish({'version': 1, 'key_id': str(uuid4()), 'supervisor_id': str(uuid4()),
                           'deployment_id': deployment_id, 'invocations': {}})
        self._load()

    def bind(self, seal):
        if self._issuer is not None and self._issuer is not seal:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        self._issuer = seal

    def _checkpoint(self, stage):
        """Trusted process-fault seam, never supplied by invocation data."""

    @contextmanager
    def _write_lock(self):
        # Cooperating local fake instances serialize the whole read/append/
        # publication operation. The OS releases the lock on abrupt exit.
        with self._mutex:
            if self._lock_depth:
                self._lock_depth += 1
                try:
                    yield
                finally:
                    self._lock_depth -= 1
                return
            path = validate_path(self.root/'writer.lock')
            descriptor = None
            locked = False
            try:
                descriptor = os.open(path,os.O_CREAT|os.O_RDWR|getattr(os,'O_BINARY',0),0o600)
                if os.fstat(descriptor).st_nlink != 1:
                    raise LifecycleError('PATH_POLICY')
                if os.fstat(descriptor).st_size == 0:
                    os.write(descriptor,b'\0')
                os.lseek(descriptor,0,os.SEEK_SET)
                try:
                    if os.name == 'nt':
                        import msvcrt
                        msvcrt.locking(descriptor,msvcrt.LK_NBLCK,1)
                    else:
                        import fcntl
                        fcntl.flock(descriptor,fcntl.LOCK_EX|fcntl.LOCK_NB)
                except OSError:
                    raise LifecycleError('STORE_BUSY') from None
                locked = True
                self._lock_depth = 1
                yield
            except OSError:
                raise LifecycleError('STORE_FAILURE') from None
            finally:
                self._lock_depth = 0
                if descriptor is not None:
                    if locked:
                        os.lseek(descriptor,0,os.SEEK_SET)
                        if os.name == 'nt':
                            import msvcrt
                            msvcrt.locking(descriptor,msvcrt.LK_UNLCK,1)
                        else:
                            import fcntl
                            fcntl.flock(descriptor,fcntl.LOCK_UN)
                    os.close(descriptor)

    def ensure_capacity(self, reserved_bytes):
        if type(reserved_bytes) is not int or not 0 <= reserved_bytes <= self.MAX_SPOOL:
            raise LifecycleError('INVALID_INPUT')
        total = 0
        try:
            for index,path in enumerate(self.root.iterdir()):
                if index >= 4096 or path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
                    raise LifecycleError('PATH_POLICY')
                total += path.stat().st_size
        except OSError:
            raise LifecycleError('STORE_FAILURE') from None
        if total+reserved_bytes > self.MAX_SPOOL:
            raise LifecycleError('LIMIT_EXCEEDED')

    def _path(self):
        # The directory is controller-selected; no producer-chosen path exists.
        try:
            if self.root.is_symlink() or getattr(self.root.stat(), 'st_file_attributes', 0) & 0x400:
                raise LifecycleError('PATH_POLICY')
            return validate_path(self.root / 'journal.json', exists=False)
        except OSError:
            raise LifecycleError('RECOVERY_REQUIRED') from None

    def _publish(self, body):
        raw_body = json_bytes(body)
        raw = json_bytes({'body': body, 'mac': _mac(self.key, b'spool:v1', raw_body)})
        if len(raw) > self.MAX_SPOOL:
            raise LifecycleError('LIMIT_EXCEEDED')
        self.ensure_capacity(len(raw))
        path = self._path()
        temporary = self.root / ('publication-' + str(uuid4()) + '.tmp')
        try:
            with temporary.open('xb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            self._checkpoint('before_spool_publication')
            os.replace(temporary, path)
            self._checkpoint('spool_published')
        except OSError:
            raise LifecycleError('COMMIT_OUTCOME_UNKNOWN') from None

    def _load(self):
        path = self._path()
        try:
            if not path.is_file() or path.stat().st_nlink != 1 or path.stat().st_size > self.MAX_SPOOL:
                raise LifecycleError('RECOVERY_REQUIRED')
            raw = path.read_bytes()
            value = json.loads(raw.decode('utf-8'))
            if set(value) != {'body', 'mac'} or not hmac.compare_digest(value['mac'], _mac(self.key, b'spool:v1', json_bytes(value['body']))):
                raise LifecycleError('RECOVERY_REQUIRED')
            body = value['body']
            if set(body) != {'version', 'key_id', 'supervisor_id', 'deployment_id', 'invocations'} or body['version'] != 1 or body['deployment_id'] != self.deployment_id:
                raise LifecycleError('RECOVERY_REQUIRED')
            if type(body['invocations']) is not dict or len(body['invocations']) > 1000:
                raise LifecycleError('RECOVERY_REQUIRED')
            for invocation_id, entry in body['invocations'].items():
                if set(entry) != {'invocation', 'template', 'receipts', 'started_at', 'heartbeat_at'} or len(entry['receipts']) > 32:
                    raise LifecycleError('RECOVERY_REQUIRED')
                invocation = WorkerInvocationV1.model_validate(entry['invocation'])
                if invocation.invocation_id != invocation_id:
                    raise LifecycleError('RECOVERY_REQUIRED')
                previous = None
                for sequence, receipt in enumerate(entry['receipts'], 1):
                    receipt = WorkerReceiptV1.model_validate(receipt)
                    self.verify(receipt, body=body)
                    if receipt.sequence != sequence or receipt.previous_digest != previous:
                        raise LifecycleError('RECOVERY_REQUIRED')
                    previous = identity(receipt)
            return body
        except (OSError, ValueError, TypeError, KeyError):
            raise LifecycleError('RECOVERY_REQUIRED') from None

    def _emit(self, body, entry, kind, source='host_observed', *, usage=None, unknown=(), manifest=None, target_effect='unknown'):
        receipts = entry['receipts']
        if len(receipts) >= 32:
            raise LifecycleError('LIMIT_EXCEEDED')
        data = dict(entry['template'], schema_version=1, sequence=len(receipts)+1,
                    previous_digest=identity(WorkerReceiptV1.model_validate(receipts[-1])) if receipts else None,
                    kind=kind, source=source, recorded_at=self.clock.now(), usage=usage or UsageV1(),
                    unknown_dimensions=unknown, manifest_digest=manifest, target_effect=target_effect, offline_only=True)
        data['mac'] = _mac(self.key, b'receipt:v1', json_bytes(data))
        receipt = WorkerReceiptV1.model_validate(data)
        receipts.append(receipt.model_dump(mode='json'))
        self._publish(body)
        return receipt

    def verify(self, receipt: WorkerReceiptV1, *, body=None):
        receipt = WorkerReceiptV1.model_validate(receipt)
        body = body or self._load()
        if self._revoked_key or (receipt.key_id, receipt.supervisor_id, receipt.deployment_id) != (
            body['key_id'], body['supervisor_id'], self.deployment_id):
            raise LifecycleError('AUTHORITY_DENIED')
        data = receipt.model_dump(mode='json')
        claimed = data.pop('mac')
        if not hmac.compare_digest(claimed, _mac(self.key, b'receipt:v1', json_bytes(data))):
            raise LifecycleError('AUTHORITY_DENIED')

    @serialized
    def deliver(self, permit, invocation, seal):
        if self._issuer is None or seal is not self._issuer:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        permit = ExecutionPermitV2.model_validate(permit)
        invocation = WorkerInvocationV1.model_validate(invocation)
        if (permit.deployment_id, permit.invocation_id, identity(permit)) != (
            self.deployment_id, invocation.invocation_id, invocation.permit_digest) or permit.deadline <= self.clock.now():
            raise LifecycleError('AUTHORITY_MISMATCH')
        if invocation.operation not in ('validate', 'run'):
            raise LifecycleError('SCOPE_DENIED')
        if invocation.deadline > permit.deadline or invocation.maximum_runtime_ms > permit.reservation.runtime_ms:
            raise LifecycleError('SCOPE_DENIED')
        body = self._load()
        existing = body['invocations'].get(invocation.invocation_id)
        if existing is not None:
            if existing['invocation'] != invocation.model_dump(mode='json'):
                raise LifecycleError('EVIDENCE_CONFLICT')
            return tuple(WorkerReceiptV1.model_validate(item) for item in existing['receipts'])
        if len(body['invocations']) >= 1000:
            raise LifecycleError('LIMIT_EXCEEDED')
        template = dict(supervisor_id=body['supervisor_id'], key_id=body['key_id'], deployment_id=self.deployment_id,
                        store_id=permit.store_id, vm_id=invocation.vm_id, invocation_id=invocation.invocation_id,
                        challenge=invocation.challenge, permit_digest=identity(permit), context_digest=permit.context_digest,
                        effect_id=permit.effect_id, owner_epoch=permit.owner_epoch)
        entry = {'invocation': invocation.model_dump(mode='json'), 'template': template, 'receipts': [],
                 'started_at': self.clock.now(), 'heartbeat_at': self.clock.now()}
        body['invocations'][invocation.invocation_id] = entry
        self._emit(body, entry, 'accepted')
        self._checkpoint('accepted')
        self._emit(body, entry, 'start_intent')
        self._checkpoint('start_intent')
        self.calls += 1
        self._emit(body, entry, 'vm_started')
        self._checkpoint('vm_started')
        return self.status(invocation.invocation_id)

    def status(self, invocation_id):
        body = self._load()
        entry = body['invocations'].get(invocation_id)
        if entry is None:
            raise LifecycleError('UNCERTAIN_EFFECT')
        return tuple(WorkerReceiptV1.model_validate(item) for item in entry['receipts'])

    def invocation_ids(self):
        return tuple(self._load()['invocations'])

    @serialized
    def stop(self, invocation_id, seal, *, usage=None, unknown=None, dispose=True, host_stop=True):
        if self._issuer is None or seal is not self._issuer:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        body = self._load()
        entry = body['invocations'].get(invocation_id)
        if entry is None:
            raise LifecycleError('UNCERTAIN_EFFECT')
        kinds = {item['kind'] for item in entry['receipts']}
        if unknown is None:
            unknown = tuple(UsageV1.model_fields) if usage is None else ()
        if host_stop and 'vm_off' not in kinds:
            self._emit(body, entry, 'vm_off', usage=usage, unknown=unknown)
        if dispose and host_stop and 'disposed' not in kinds:
            self._emit(body, entry, 'disposed', usage=usage, unknown=unknown)
        return self.status(invocation_id)

    @serialized
    def collect(self, invocation_id, manifest_digest, seal):
        if self._issuer is None or seal is not self._issuer:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        body = self._load()
        entry = body['invocations'].get(invocation_id)
        if entry is None:
            raise LifecycleError('UNCERTAIN_EFFECT')
        return self._emit(body, entry, 'report_collected', 'runner_reported', manifest=manifest_digest)

    def revoke_key(self):
        self._revoked_key = True

    @serialized
    def heartbeat(self, invocation_id, seal):
        if self._issuer is None or seal is not self._issuer:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        body = self._load()
        entry = body['invocations'].get(invocation_id)
        if entry is None:
            raise LifecycleError('UNCERTAIN_EFFECT')
        if any(item['kind'] == 'vm_off' for item in entry['receipts']):
            return
        entry['heartbeat_at'] = self.clock.now()
        self._publish(body)

    @serialized
    def tick(self):
        """Explicit synthetic clock tick, not an actual monitoring service."""
        body = self._load()
        def timestamp(value):
            return datetime.strptime(value, '%Y-%m-%dT%H:%M:%S.%fZ')
        now = timestamp(self.clock.now())
        stopped = []
        for invocation_id, entry in body['invocations'].items():
            if any(item['kind'] == 'vm_off' for item in entry['receipts']):
                continue
            invocation = WorkerInvocationV1.model_validate(entry['invocation'])
            elapsed = (now-timestamp(entry['started_at'])).total_seconds()*1000
            heartbeat_gap = (now-timestamp(entry['heartbeat_at'])).total_seconds()*1000
            if elapsed < 0 or heartbeat_gap < 0 or elapsed >= invocation.maximum_runtime_ms or heartbeat_gap >= 5000 or self.clock.now() >= invocation.deadline:
                self.stop(invocation_id, self._issuer)
                stopped.append(invocation_id)
        return tuple(stopped)

    @serialized
    def reset(self, invocation_id, seal):
        if self._issuer is None or seal is not self._issuer:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        if not any(receipt.kind == 'disposed' for receipt in self.status(invocation_id)):
            raise LifecycleError('EVIDENCE_REQUIRED')
        evidence = SyntheticResetEvidenceV1(schema_version=1, reset_id=str(uuid4()), invocation_id=invocation_id, offline_only=True)
        proof = SyntheticResetProof(evidence, self._reset_seal)
        self._reset_proofs[evidence.reset_id] = proof
        return proof

    def permits_repeat(self, invocation_id, proof):
        return (type(proof) is SyntheticResetProof and proof.seal is self._reset_seal
                and self._reset_proofs.get(proof.evidence.reset_id) is proof and proof.evidence.invocation_id == invocation_id)


def real_worker(*args, **kwargs):
    """No provisioning implementation exists in P1."""
    raise LifecycleError('M5_WORKER_REQUIRED')
