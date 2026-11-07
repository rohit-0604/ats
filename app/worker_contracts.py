"""Strict M5 data contracts. Imported records convey no local authority."""
from __future__ import annotations

import hashlib
import json
import ipaddress
from typing import Annotated, ClassVar, Literal, Self, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, ValidationError, model_validator
from app.baseline_contracts import Digest, UUIDText, Timestamp, M0Error
from app.lifecycle_contracts import UsageV1, Amount, Positive, Ref, LifecycleError, _tree
from app.result_contracts import AttemptContextV1

MAX_ENVELOPE = 256 * 1024
MAX_EVIDENCE = 16 * 1024 * 1024
PROFILE = 'pw-ts-1.58.2-chromium-linux-x64-v1'


def json_bytes(value: object) -> bytes:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode='json')
    def encode(item):
        if isinstance(item, BaseModel):
            return item.model_dump(mode='json')
        raise TypeError('Unsupported canonical value')
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False, default=encode).encode('utf-8')


def raw_digest(raw: bytes) -> str:
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


class WorkerRecord(BaseModel):
    model_config = ConfigDict(strict=True, frozen=True, extra='forbid', revalidate_instances='always')
    version: ClassVar[int] = 1
    byte_limit: ClassVar[int] = MAX_ENVELOPE
    node_limit: ClassVar[int] = 10000
    schema_version: Literal[1]

    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        if isinstance(value, BaseModel):
            value = value.model_dump(mode='python')
        if type(value) is dict:
            if set(value) - set(cls.model_fields):
                raise LifecycleError('UNKNOWN_FIELD')
            if 'schema_version' in value:
                if type(value['schema_version']) is not int:
                    raise LifecycleError('INVALID_INPUT')
                if value['schema_version'] != cls.version:
                    raise LifecycleError('UNSUPPORTED_VERSION')
            for key, field in cls.model_fields.items():
                if key in value and field.annotation in (Literal[False], Literal[True]):
                    if type(value[key]) is not bool:
                        raise LifecycleError('INVALID_INPUT')
                if key in value and get_origin(field.annotation) is Literal and any(type(item) is int for item in get_args(field.annotation)):
                    if type(value[key]) is not int:
                        raise LifecycleError('INVALID_INPUT')
        return _tree(value, max_nodes=cls.node_limit)

    @model_validator(mode='wrap')
    @classmethod
    def safe(cls, value, handler):
        try:
            result = handler(value)
            if len(json_bytes(result)) > cls.byte_limit:
                raise LifecycleError('LIMIT_EXCEEDED')
            return result
        except (ValidationError, M0Error, ValueError, UnicodeError):
            raise LifecycleError('INVALID_INPUT') from None

    def model_copy(self, *, update=None, deep=False) -> Self:
        value = self.model_dump(mode='python')
        value.update(update or {})
        return type(self).model_validate(value)

    def copy(self, *, include=None, exclude=None, update=None, deep=False):
        if include is not None or exclude is not None:
            raise LifecycleError('INVALID_INPUT')
        return self.model_copy(update=update, deep=deep)


def canonical_worker_bytes(value: WorkerRecord) -> bytes:
    if not isinstance(value, WorkerRecord):
        raise LifecycleError('INVALID_INPUT')
    return json_bytes(type(value).model_validate(value))


def identity(value: WorkerRecord) -> str:
    # Class names are versioned family identifiers and part of this wire contract.
    return raw_digest(b'ats:m5:' + type(value).__name__.encode('ascii') + b'\0' + canonical_worker_bytes(value))


def decode_record(cls: type[WorkerRecord], raw: bytes) -> WorkerRecord:
    if type(raw) is not bytes or len(raw) > cls.byte_limit:
        raise LifecycleError('LIMIT_EXCEEDED')
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise LifecycleError('INVALID_INPUT')
            value[key] = item
        return value
    def invalid(_):
        raise LifecycleError('INVALID_INPUT')
    try:
        # Bound nesting before allocating the parsed tree.
        depth, quoted, escaped = 0, False, False
        for character in raw.decode('utf-8'):
            if quoted:
                if escaped:
                    escaped = False
                elif character == '\\':
                    escaped = True
                elif character == '"':
                    quoted = False
            elif character == '"':
                quoted = True
            elif character in '[{':
                depth += 1
                if depth > 16:
                    raise LifecycleError('LIMIT_EXCEEDED')
            elif character in ']}':
                depth -= 1
        return cls.model_validate(json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=invalid))
    except (ValueError, UnicodeError, RecursionError):
        raise LifecycleError('INVALID_INPUT') from None


ExactVersion = Annotated[StrictStr, Field(pattern=r'^[0-9]+\.[0-9]+\.[0-9]+$')]
Hex256 = Annotated[StrictStr, Field(pattern=r'^[0-9a-f]{64}$')]


class ResourcePolicyV1(WorkerRecord):
    vcpus: Annotated[StrictInt, Field(ge=1, le=2)]
    memory_mib: Annotated[StrictInt, Field(ge=1, le=4096)]
    cgroup_mib: Annotated[StrictInt, Field(ge=1, le=3072)]
    tasks: Annotated[StrictInt, Field(ge=1, le=256)]
    open_files: Annotated[StrictInt, Field(ge=1, le=1024)]
    work_mib: Annotated[StrictInt, Field(ge=1, le=1024)]
    tmp_mib: Annotated[StrictInt, Field(ge=1, le=128)]
    collection_ms: Annotated[StrictInt, Field(ge=1, le=60000)]
    invocation_ms: Annotated[StrictInt, Field(ge=1, le=600000)]
    stop_ms: Annotated[StrictInt, Field(ge=1, le=30000)]


class WorkerProfileV1(WorkerRecord):
    profile_id: Literal['pw-ts-1.58.2-chromium-linux-x64-v1']
    host_arch: Literal['x64']
    guest_arch: Literal['x64']
    host_os_build: Ref
    hypervisor_build: Ref
    hypervisor_config_digest: Digest
    guest_os: Literal['ubuntu-24.04']
    guest_kernel: Ref
    image_digest: Digest
    node_version: Annotated[StrictStr, Field(pattern=r'^22\.[0-9]+\.[0-9]+$')]
    npm_version: ExactVersion
    typescript_version: ExactVersion
    playwright_version: Literal['1.58.2']
    chromium_version: Literal['145.0.7632.6']
    chromium_revision: Literal['1208']
    node_digest: Digest
    npm_digest: Digest
    compiler_digest: Digest
    browser_digest: Digest
    inventory_digest: Digest
    lock_digest: Digest
    supervisor_build: Digest
    collector_build: Digest
    network_policy_digest: Digest
    resources: ResourcePolicyV1
    limitations: Annotated[tuple[Ref, ...], Field(min_length=1, max_length=32)]


class QualificationV1(WorkerRecord):
    qualification_id: UUIDText
    profile_digest: Digest
    evidence_refs: Annotated[tuple[Digest, ...], Field(min_length=1, max_length=64)]
    issued_at: Timestamp
    expires_at: Timestamp
    revoked: StrictBool
    assurance: Literal['synthetic_only', 'platform_qualified']
    limitations: Annotated[tuple[Ref, ...], Field(min_length=1, max_length=32)]

    @model_validator(mode='after')
    def expiry(self):
        if self.expires_at <= self.issued_at:
            raise LifecycleError('DEADLINE_EXPIRED')
        return self


class DestinationV2(WorkerRecord):
    scheme: Literal['https']
    host: Annotated[StrictStr, Field(pattern=r'^[a-z0-9][a-z0-9.-]{0,251}[a-z0-9]$')]
    port: Annotated[StrictInt, Field(ge=1, le=65535)]
    pinned_ipv4: StrictStr
    pinned_mac: Annotated[StrictStr, Field(pattern=r'^(?:[0-9a-f]{2}:){5}[0-9a-f]{2}$')]
    tls_identity: Digest

    @model_validator(mode='after')
    def local_pin(self):
        try:
            address = ipaddress.IPv4Address(self.pinned_ipv4)
        except ipaddress.AddressValueError:
            raise LifecycleError('SCOPE_DENIED') from None
        if not address.is_private or address.is_loopback or address.is_link_local or address.is_unspecified or address.is_multicast:
            raise LifecycleError('SCOPE_DENIED')
        if any(not label or len(label) > 63 or label.startswith('-') or label.endswith('-') for label in self.host.split('.')):
            raise LifecycleError('INVALID_INPUT')
        return self


class ExecutionEnvironmentV2(WorkerRecord):
    version: ClassVar[int] = 2
    schema_version: Literal[2]
    project_id: UUIDText
    lab_build_digest: Digest
    dataset_digest: Digest
    reset_policy_digest: Digest
    guest_identity: Literal['guest']
    role: Literal['guest']
    account: None
    destination: DestinationV2
    permitted_actions: Annotated[tuple[Ref, ...], Field(min_length=1, max_length=32)]
    mutation: Literal['none', 'disposable_write']
    full_reachable_surface_granted: Literal[True]
    profile_digest: Digest
    qualification_digest: Digest
    evidence_policy_digest: Digest


class ExecutionGrantV2(WorkerRecord):
    version: ClassVar[int] = 2
    schema_version: Literal[2]
    grant_id: UUIDText
    project_id: UUIDText
    run_id: UUIDText
    environment_digest: Digest
    actions: Annotated[tuple[Ref, ...], Field(min_length=1, max_length=32)]
    issued_at: Timestamp
    expires_at: Timestamp
    revoked: StrictBool
    offline_only: Literal[True]


class InventoryEntryV1(WorkerRecord):
    logical_path: Annotated[StrictStr, Field(min_length=1, max_length=240)]
    size: Annotated[StrictInt, Field(ge=0, le=1024*1024)]
    digest: Digest
    role: Literal['spec', 'helper', 'fixture', 'config', 'dependency_lock', 'runtime_descriptor', 'data']
    kind: Literal['regular']
    link_count: Literal[1]


class DiscoveryPairV1(WorkerRecord):
    test_id: UUIDText
    configuration_key: Ref
    spec_path: StrictStr


class ClosurePlanV1(WorkerRecord):
    package_digest: Digest
    manifest_digest: Digest
    payload_digest: Digest
    environment_digest: Digest
    profile_digest: Digest
    qualification_digest: Digest
    toolchain_digest: Digest
    resolved_dependencies_digest: Digest
    inventory: Annotated[tuple[InventoryEntryV1, ...], Field(min_length=1, max_length=256)]
    expected: Annotated[tuple[DiscoveryPairV1, ...], Field(max_length=5000)]
    checks_required: tuple[Literal['materialization', 'dependencies', 'syntax', 'types', 'imports', 'config', 'cold_collection', 'repeat_collection'], ...]
    closure_status: Literal['unverified']


class ClosureEvidenceV1(WorkerRecord):
    plan_digest: Digest
    inventory_digest: Digest
    toolchain_digest: Digest
    dependencies_digest: Digest
    cold_collection: Annotated[tuple[DiscoveryPairV1, ...], Field(max_length=5000)]
    repeat_collection: Annotated[tuple[DiscoveryPairV1, ...], Field(max_length=5000)]
    checks_passed: tuple[Literal['materialization', 'dependencies', 'syntax', 'types', 'imports', 'config', 'cold_collection', 'repeat_collection'], ...]
    diagnostic_refs: Annotated[tuple[Digest, ...], Field(max_length=16)]
    source: Literal['synthetic_fixture', 'guest_supervisor']
    verdict: Literal['passed', 'rejected']
    limitations: Annotated[tuple[Ref, ...], Field(min_length=1, max_length=32)]


class WorkerInvocationV1(WorkerRecord):
    byte_limit: ClassVar[int] = 16*1024
    invocation_id: UUIDText
    permit_digest: Digest
    challenge: Hex256
    vm_id: UUIDText
    operation: Literal['validate', 'run', 'stop', 'status']
    input_refs: Annotated[tuple[Digest, ...], Field(max_length=16)]
    output_limit: Annotated[StrictInt, Field(ge=1, le=MAX_EVIDENCE)]
    policy_digest: Digest
    target_nic: StrictBool
    deadline: Timestamp
    maximum_runtime_ms: Annotated[StrictInt, Field(ge=1, le=630000)]
    offline_only: Literal[True]

    @model_validator(mode='after')
    def no_validation_target(self):
        if self.operation == 'validate' and self.target_nic:
            raise LifecycleError('SCOPE_DENIED')
        return self


class WorkerReceiptV1(WorkerRecord):
    byte_limit: ClassVar[int] = 16*1024
    supervisor_id: UUIDText
    key_id: UUIDText
    deployment_id: UUIDText
    store_id: UUIDText
    vm_id: UUIDText
    invocation_id: UUIDText
    challenge: Hex256
    permit_digest: Digest
    context_digest: Digest
    effect_id: UUIDText
    owner_epoch: Positive
    sequence: Positive
    previous_digest: Digest | None
    kind: Literal['accepted', 'start_intent', 'vm_started', 'vm_off', 'disposed', 'runner_started', 'runner_exit', 'report_collected']
    source: Literal['host_observed', 'guest_supervisor', 'runner_reported']
    recorded_at: Timestamp
    usage: UsageV1
    unknown_dimensions: tuple[Literal['model_calls', 'tool_calls', 'generation_attempts', 'execution_attempts', 'retry_attempts', 'input_tokens', 'output_tokens', 'runtime_ms', 'cost_microunits'], ...]
    manifest_digest: Digest | None
    target_effect: Literal['unknown', 'none', 'possible']
    offline_only: Literal[True]
    mac: Hex256

    @model_validator(mode='after')
    def truthful_source(self):
        host = self.kind in ('accepted', 'start_intent', 'vm_started', 'vm_off', 'disposed')
        if host != (self.source == 'host_observed'):
            raise LifecycleError('EVIDENCE_CONFLICT')
        if len(set(self.unknown_dimensions)) != len(self.unknown_dimensions):
            raise LifecycleError('INVALID_INPUT')
        return self


class EvidencePolicyV1(WorkerRecord):
    max_bytes: Annotated[StrictInt, Field(ge=1, le=MAX_EVIDENCE)]
    max_objects: Annotated[StrictInt, Field(ge=1, le=64)]
    raw_days: Literal[7]
    derivative_days: Literal[30]
    screenshots: StrictBool
    public_export: Literal[False]
    model_export: Literal[False]
    purge_authorized: Literal[False]
    encrypted_volume_required: Literal[True]


class SyntheticResetEvidenceV1(WorkerRecord):
    reset_id: UUIDText
    invocation_id: UUIDText
    offline_only: Literal[True]


class EvidenceObjectV1(WorkerRecord):
    object_id: UUIDText
    size: Annotated[StrictInt, Field(ge=0, le=8*1024*1024)]
    digest: Digest
    media_type: Literal['application/json', 'text/plain', 'image/png']
    stream: Literal['report', 'stdout', 'stderr', 'screenshot', 'diagnostic']
    source: Literal['host_observed', 'guest_supervisor', 'runner_reported']
    sensitivity: Literal['private', 'quarantined', 'sanitized']
    complete: StrictBool
    truncated: StrictBool

    @model_validator(mode='after')
    def bounded_object(self):
        cap = 1024*1024 if self.stream in ('stdout', 'stderr') else 2*1024*1024 if self.stream == 'screenshot' else 8*1024*1024
        if self.size > cap or self.complete and self.truncated:
            raise LifecycleError('LIMIT_EXCEEDED')
        if (self.stream == 'screenshot') != (self.media_type == 'image/png'):
            raise LifecycleError('INVALID_INPUT')
        return self


class EvidenceManifestV1(WorkerRecord):
    project_id: UUIDText
    run_id: UUIDText
    attempt_id: UUIDText | None
    invocation_id: UUIDText
    closure_digest: Digest | None
    policy_digest: Digest
    objects: Annotated[tuple[EvidenceObjectV1, ...], Field(max_length=64)]
    receipt_refs: Annotated[tuple[Digest, ...], Field(max_length=32)]
    retention_started_at: Timestamp

    @model_validator(mode='after')
    def unique_bounded(self):
        if len({item.object_id for item in self.objects}) != len(self.objects) or sum(item.size for item in self.objects) > MAX_EVIDENCE:
            raise LifecycleError('LIMIT_EXCEEDED')
        return self


class WorkerEvidenceLinkV1(WorkerRecord):
    context: AttemptContextV1
    raw_report_digest: Digest
    binding_digest: Digest
    batch_digest: Digest
    reconciliation_digest: Digest
    manifest_digest: Digest
    receipt_digest: Digest
    closure_digest: Digest
    attempt_accounting: Literal['empty_inventory', 'invalid_evidence', 'partial', 'complete']
    custody: Literal['synthetic_verified', 'unverified', 'conflicted']
    assertion_honesty: Literal['unverified']
    business_support: Literal['unverified']
    execution_authorized: Literal[False]
