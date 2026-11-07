"""Bounded synthetic evidence storage interface and unchanged M3 linkage.

Only explicitly selected local fixture directories are used. Production ACLs,
encrypted-volume checks and deletion/backup operations are not implemented in P1.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
import html
import os
from pathlib import Path
from uuid import UUID, uuid4

from app.core.baseline_files import validate_path
from app.baseline_contracts import M0Error
from app.lifecycle_contracts import LifecycleError
from app.worker_contracts import (
    EvidencePolicyV1, EvidenceObjectV1, EvidenceManifestV1, WorkerEvidenceLinkV1, WorkerReceiptV1,
    canonical_worker_bytes, decode_record, identity, raw_digest,
)
from app.result_contracts import (
    ObservationBatchV1, ReconciliationV1, canonical_result_bytes, decode_result_json,
)


@dataclass(frozen=True)
class EvidenceAccess:
    project_id: str
    seal: object


class SyntheticEvidenceStore:
    """Exclusive opaque publication with bounded streams; never extracts content."""
    MAX_STORE = 64*1024*1024

    def __init__(self, root: Path, project_id: str, policy: EvidencePolicyV1, clock, *, create=False):
        self.root = Path(root)
        self.project_id = project_id
        self.policy = EvidencePolicyV1.model_validate(policy)
        self.clock = clock
        self._seal = object()
        if create:
            self.root.mkdir(mode=0o700)
        if not self.root.is_dir() or self.root.is_symlink():
            raise LifecycleError('PATH_POLICY')

    def access(self):
        return EvidenceAccess(self.project_id, self._seal)

    def _check(self, access):
        if type(access) is not EvidenceAccess or access.seal is not self._seal or access.project_id != self.project_id:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')

    def _path(self, object_id, suffix):
        try:
            if type(object_id) is not str or str(UUID(object_id)) != object_id:
                raise LifecycleError('PATH_POLICY')
            path = validate_path(self.root / (object_id + suffix))
            if path.exists() and path.stat().st_nlink != 1:
                raise LifecycleError('PATH_POLICY')
            return path
        except (ValueError, M0Error):
            raise LifecycleError('PATH_POLICY') from None

    def _publish(self, object_id, suffix, raw):
        path = self._path(object_id, suffix)
        # Synthetic store bounds include partial/orphan objects; no pruning.
        total = 0
        for index, entry in enumerate(self.root.iterdir()):
            if index >= 4096 or entry.is_symlink() or not entry.is_file():
                raise LifecycleError('LIMIT_EXCEEDED')
            total += entry.stat().st_size
        if total + len(raw) > self.MAX_STORE:
            raise LifecycleError('LIMIT_EXCEEDED')
        temporary = self._path(str(uuid4()), '.partial')
        try:
            with temporary.open('xb') as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            self._checkpoint('object_flushed')
            # Atomic, exclusive name publication on the supported Windows host.
            # POSIX link is used only for offline test portability.
            if os.name == 'nt':
                os.rename(temporary, path)
            else:
                os.link(temporary, path)
                temporary.unlink()
            self._checkpoint('object_published')
        except OSError:
            raise LifecycleError('STORE_FAILURE') from None

    def _checkpoint(self, stage):
        """Trusted publication fault seam."""

    def collect(self, access, chunks, *, stream, media_type, source, expected_size, finished=True, sentinels=()):
        self._check(access)
        if type(expected_size) is not int or expected_size < 0 or type(finished) is not bool:
            raise LifecycleError('INVALID_INPUT')
        cap = 1024*1024 if stream in ('stdout', 'stderr') else 2*1024*1024 if stream == 'screenshot' else 8*1024*1024
        cap = min(cap, self.policy.max_bytes)
        if expected_size > cap or stream == 'screenshot' and not self.policy.screenshots:
            raise LifecycleError('LIMIT_EXCEEDED')
        raw = bytearray()
        for index, chunk in enumerate(chunks):
            if index >= 4096 or type(chunk) is not bytes or len(chunk) > 256*1024 or len(raw) + len(chunk) > cap:
                raise LifecycleError('LIMIT_EXCEEDED')
            raw.extend(chunk)
        raw = bytes(raw)
        quarantined = any(type(sentinel) is bytes and sentinel and sentinel in raw for sentinel in sentinels)
        complete = finished and len(raw) == expected_size
        item = EvidenceObjectV1(schema_version=1, object_id=str(uuid4()), size=len(raw), digest=raw_digest(raw),
                                 media_type=media_type, stream=stream, source=source,
                                 sensitivity='quarantined' if quarantined else 'private', complete=complete,
                                 truncated=not complete)
        self._publish(item.object_id, '.blob', raw)
        return item

    def _read(self, item):
        path = self._path(item.object_id, '.blob')
        try:
            if not path.exists() or path.stat().st_size != item.size:
                raise LifecycleError('EVIDENCE_REQUIRED')
            with path.open('rb') as stream:
                raw = stream.read(item.size+1)
        except OSError:
            raise LifecycleError('EVIDENCE_REQUIRED') from None
        if len(raw) != item.size or raw_digest(raw) != item.digest:
            raise LifecycleError('INTEGRITY_ERROR')
        return raw

    def publish_manifest(self, access, manifest):
        self._check(access)
        manifest = EvidenceManifestV1.model_validate(manifest)
        if manifest.project_id != self.project_id or manifest.policy_digest != identity(self.policy):
            raise LifecycleError('AUTHORITY_MISMATCH')
        if manifest.retention_started_at != self.clock.now():
            raise LifecycleError('CLOCK_UNSAFE')
        if len(manifest.objects) > self.policy.max_objects or sum(item.size for item in manifest.objects) > self.policy.max_bytes:
            raise LifecycleError('LIMIT_EXCEEDED')
        for item in manifest.objects:
            self._read(item)
        self._publish(manifest.invocation_id, '.manifest', canonical_worker_bytes(manifest))
        return identity(manifest)

    def manifest(self, access, invocation_id, key):
        self._check(access)
        path = self._path(invocation_id, '.manifest')
        try:
            with path.open('rb') as stream:
                raw = stream.read(256*1024+1)
        except OSError:
            raise LifecycleError('EVIDENCE_REQUIRED') from None
        manifest = decode_record(EvidenceManifestV1, raw)
        if identity(manifest) != key or manifest.invocation_id != invocation_id or manifest.project_id != self.project_id or manifest.policy_digest != identity(self.policy):
            raise LifecycleError('INTEGRITY_ERROR')
        for item in manifest.objects:
            self._read(item)
        return manifest

    def read(self, access, manifest, object_id):
        self._check(access)
        manifest = self.manifest(access, manifest.invocation_id, identity(manifest))
        started = datetime.strptime(manifest.retention_started_at, '%Y-%m-%dT%H:%M:%S.%fZ')
        now = datetime.strptime(self.clock.now(), '%Y-%m-%dT%H:%M:%S.%fZ')
        if now >= started + timedelta(days=self.policy.raw_days):
            raise LifecycleError('EVIDENCE_REQUIRED')
        item = next((item for item in manifest.objects if item.object_id == object_id), None)
        if item is None:
            raise LifecycleError('EVIDENCE_REQUIRED')
        if item.sensitivity == 'quarantined':
            raise LifecycleError('EVIDENCE_CONFLICT')
        return self._read(item)

    def preview(self, access, manifest, object_id):
        item = next((item for item in manifest.objects if item.object_id == object_id), None)
        if item is None or item.media_type == 'image/png':
            raise LifecycleError('SCOPE_DENIED')
        raw = self.read(access, manifest, object_id)
        text = raw.decode('utf-8', errors='replace')
        return html.escape(''.join(character if ord(character) >= 32 and ord(character) != 127 else f'\\u{ord(character):04x}' for character in text), quote=True)

    def export(self, *args, **kwargs):
        raise LifecycleError('SCOPE_DENIED')

    def purge(self, *args, **kwargs):
        raise LifecycleError('SCOPE_DENIED')


def link_results(result: ReconciliationV1, batch_bytes: bytes, raw_report: bytes, manifest: EvidenceManifestV1,
                 receipt: WorkerReceiptV1, closure_digest: str) -> WorkerEvidenceLinkV1:
    result = ReconciliationV1.model_validate(result)
    batch = ObservationBatchV1.model_validate(decode_result_json(batch_bytes))
    manifest = EvidenceManifestV1.model_validate(manifest)
    receipt = WorkerReceiptV1.model_validate(receipt)
    raw_hash = raw_digest(raw_report)
    if result.provenance != 'untrusted_import' or batch.binding != result.binding:
        raise LifecycleError('EVIDENCE_CONFLICT')
    if raw_hash != result.binding.raw_report_digest or receipt.manifest_digest != identity(manifest):
        raise LifecycleError('INTEGRITY_ERROR')
    context = result.binding.context
    if (context.project_id, context.run_id, context.attempt_id, manifest.invocation_id) != (
        manifest.project_id, manifest.run_id, manifest.attempt_id, receipt.invocation_id):
        raise LifecycleError('AUTHORITY_MISMATCH')
    if manifest.closure_digest != closure_digest or receipt.context_digest != raw_digest(canonical_result_bytes(context)):
        raise LifecycleError('AUTHORITY_MISMATCH')
    if not any(item.stream == 'report' and item.digest == raw_hash and item.size == len(raw_report) and item.complete and not item.truncated for item in manifest.objects):
        raise LifecycleError('EVIDENCE_REQUIRED')
    return WorkerEvidenceLinkV1(schema_version=1, context=context, raw_report_digest=raw_hash,
                                 binding_digest=raw_digest(canonical_result_bytes(result.binding)),
                                 batch_digest=raw_digest(batch_bytes), reconciliation_digest=raw_digest(canonical_result_bytes(result)),
                                 manifest_digest=identity(manifest), receipt_digest=identity(receipt), closure_digest=closure_digest,
                                 attempt_accounting=result.attempt_accounting,
                                 custody='synthetic_verified', assertion_honesty='unverified', business_support='unverified',
                                 execution_authorized=False)
