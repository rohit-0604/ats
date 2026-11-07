"""Additive execution-lifecycle-v2 records, P1 synthetic authority only."""
from __future__ import annotations
from typing import Annotated, ClassVar, Literal
from pydantic import Field, StrictBool, model_validator
from app.baseline_contracts import Digest, UUIDText, Timestamp, ProjectRecordV1
from app.lifecycle_contracts import (
    Amount, Positive, Ref, UsageV1, BudgetPolicyV1, SubjectRefsV1, AuthorityObservationV1, LifecycleError,
)
from app.result_contracts import AttemptContextV1
from app.worker_contracts import (
    WorkerRecord, WorkerProfileV1, QualificationV1, ExecutionEnvironmentV2, EvidencePolicyV1,
    ClosurePlanV1, ClosureEvidenceV1, WorkerReceiptV1, WorkerEvidenceLinkV1, ExecutionGrantV2,
    json_bytes, raw_digest,
)


class V2Record(WorkerRecord):
    version: ClassVar[int] = 2
    schema_version: Literal[2]


class PredecessorBindingV1(WorkerRecord):
    store_id: UUIDText
    snapshot_digest: Digest
    history_digest: Digest
    tombstone_digest: Digest
    effect_count: Amount
    revision: Amount
    event_sequence: Amount
    owner_epoch: Amount
    m0_high_water: Amount
    review_high_water: Amount
    policy_digest: Digest
    consumed: UsageV1
    held: UsageV1


class ExecutionLedgerV2(V2Record):
    store_id: UUIDText
    deployment_id: UUIDText
    project: ProjectRecordV1
    authority_binding_id: UUIDText
    review_store_id: UUIDText
    policy_version: Literal['execution-lifecycle-v2-p1']
    predecessor_store_id: UUIDText | None
    predecessor: PredecessorBindingV1 | None = None
    created_at: Timestamp
    offline_only: Literal[True]

    @model_validator(mode='after')
    def predecessor_identity(self):
        if (self.predecessor_store_id is None) != (self.predecessor is None):
            raise LifecycleError('INTEGRITY_ERROR')
        if self.predecessor and self.predecessor.store_id != self.predecessor_store_id:
            raise LifecycleError('INTEGRITY_ERROR')
        return self


class RunRequestV2(V2Record):
    project_id: UUIDText
    subjects: SubjectRefsV1
    environment_digest: Digest
    budgets: UsageV1
    deadline: Timestamp

    @model_validator(mode='after')
    def complete_chain(self):
        if not all((self.subjects.baseline_digest, self.subjects.plan_digest, self.subjects.package_digest)):
            raise LifecycleError('AUTHORITY_MISMATCH')
        return self


class RunStateV2(V2Record):
    run_id: UUIDText
    revision: Amount
    request: RunRequestV2
    status: Literal['ready', 'waiting_review', 'running', 'blocked', 'cancelling', 'completed', 'partial', 'failed', 'cancelled']
    cancel_requested: StrictBool
    grant_id: UUIDText | None
    result_refs: Annotated[tuple[Digest, ...], Field(max_length=1000)]
    finalized_event: Positive | None
    last_authority: AuthorityObservationV1 | None = None

    @model_validator(mode='after')
    def finality(self):
        if self.last_authority and (self.last_authority.project_id != self.request.project_id or self.last_authority.subjects != self.request.subjects):
            raise LifecycleError('INTEGRITY_ERROR')
        if (self.status in ('completed', 'partial', 'failed', 'cancelled')) != (self.finalized_event is not None):
            raise LifecycleError('INTEGRITY_ERROR')
        return self


class ReserveExecutionV2(V2Record):
    kind: Literal['validate', 'run']
    logical_step: Ref
    retry_ordinal: Annotated[Amount, Field(le=9)]
    reservation: UsageV1
    closure_plan_digest: Digest
    closure_evidence_digest: Digest | None
    maximum_evidence_bytes: Annotated[Positive, Field(le=16*1024*1024)]


class EffectStateV2(V2Record):
    effect_id: UUIDText
    run_id: UUIDText
    context: AttemptContextV1 | None
    request: ReserveExecutionV2
    semantic_key: Digest
    input_digest: Digest
    owner_epoch: Positive
    state: Literal['reserved', 'launch_committed', 'uncertain', 'succeeded', 'failed', 'cancelled', 'voided']
    consumed: UsageV1
    held: UsageV1
    unknown_dimensions: tuple[Ref, ...]
    observation: AuthorityObservationV1
    invocation_id: UUIDText
    vm_id: UUIDText
    permit_digest: Digest | None
    receipt_sequence: Amount
    receipt_digest: Digest | None
    stopped: StrictBool
    disposed: StrictBool
    capacity_quarantined: StrictBool
    custody_conflicted: StrictBool = False
    quarantine_refs: Annotated[tuple[Digest, ...], Field(max_length=16)] = ()
    target_effect: Literal['unknown', 'none', 'possible']
    evidence_refs: Annotated[tuple[Digest, ...], Field(max_length=64)]
    retry_authorization: Digest | None = None

    @model_validator(mode='after')
    def conservation(self):
        if self.semantic_key != semantic_key(self.run_id,self.request,self.input_digest):
            raise LifecycleError('INTEGRITY_ERROR')
        if (self.request.kind == 'run') != (self.context is not None):
            raise LifecycleError('INTEGRITY_ERROR')
        if self.context and self.context.run_id != self.run_id:
            raise LifecycleError('INTEGRITY_ERROR')
        if any(key not in UsageV1.model_fields for key in self.unknown_dimensions):
            raise LifecycleError('INVALID_INPUT')
        if len(set(self.unknown_dimensions)) != len(self.unknown_dimensions):
            raise LifecycleError('INVALID_INPUT')
        if self.state == 'reserved' and (self.permit_digest or self.stopped or self.consumed != UsageV1() or self.held != self.request.reservation):
            raise LifecycleError('INTEGRITY_ERROR')
        if self.state == 'voided' and (not self.stopped or self.consumed != UsageV1() or self.held != UsageV1()):
            raise LifecycleError('INTEGRITY_ERROR')
        if self.state in ('succeeded', 'failed', 'cancelled') and not self.stopped:
            raise LifecycleError('EVIDENCE_REQUIRED')
        if self.disposed and not self.stopped:
            raise LifecycleError('EVIDENCE_CONFLICT')
        if not self.stopped and any(getattr(self.consumed, key) + getattr(self.held, key) != getattr(self.request.reservation, key)
                                    for key in UsageV1.model_fields):
            raise LifecycleError('INTEGRITY_ERROR')
        return self


class ExecutionStateV2(V2Record):
    byte_limit: ClassVar[int] = 32*1024*1024
    node_limit: ClassVar[int] = 1000000
    revision: Amount
    event_sequence: Amount
    owner_epoch: Amount
    last_observed_at: Timestamp
    m0_high_water: Amount
    review_high_water: Amount
    policy: BudgetPolicyV1
    historical_consumed: UsageV1
    historical_held: UsageV1
    runs: Annotated[tuple[RunStateV2, ...], Field(max_length=1000)]
    effects: Annotated[tuple[EffectStateV2, ...], Field(max_length=10000)]
    grants: Annotated[tuple[ExecutionGrantV2, ...], Field(max_length=1000)]
    registered: Annotated[tuple[Digest, ...], Field(max_length=10000)]
    revoked_qualifications: Annotated[tuple[Digest, ...], Field(max_length=1000)]

    @model_validator(mode='after')
    def identities(self):
        for values in ([run.run_id for run in self.runs], [effect.effect_id for effect in self.effects],
                       [effect.semantic_key for effect in self.effects], [effect.invocation_id for effect in self.effects],
                       [effect.vm_id for effect in self.effects], [grant.grant_id for grant in self.grants], list(self.registered)):
            if len(values) != len(set(values)):
                raise LifecycleError('INTEGRITY_ERROR')
        run_ids = {run.run_id for run in self.runs}
        if any(effect.run_id not in run_ids for effect in self.effects):
            raise LifecycleError('INTEGRITY_ERROR')
        if sum(effect.state in ('launch_committed', 'uncertain') and not effect.stopped for effect in self.effects) > 1:
            raise LifecycleError('DISPATCH_SLOT_BUSY')
        return self


class ExecutionPermitV2(V2Record):
    store_id: UUIDText
    deployment_id: UUIDText
    run_id: UUIDText
    effect_id: UUIDText
    invocation_id: UUIDText
    owner_epoch: Positive
    launch_request_id: UUIDText
    T_event: Positive
    context: AttemptContextV1 | None
    context_digest: Digest
    observation: AuthorityObservationV1
    package_digest: Digest
    closure_plan_digest: Digest
    closure_evidence_digest: Digest | None
    environment_digest: Digest
    grant_id: UUIDText
    profile_digest: Digest
    qualification_digest: Digest
    budget_policy_digest: Digest
    reservation: UsageV1
    deadline: Timestamp
    execution_authorized: Literal[False]
    offline_only: Literal[True]


class ReferenceV2(V2Record):
    reference: Digest | UUIDText | None


class RegistrationV2(V2Record):
    family: Literal['WorkerProfileV1', 'QualificationV1', 'ExecutionEnvironmentV2', 'EvidencePolicyV1', 'ClosurePlanV1', 'ClosureEvidenceV1']
    record: object

    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        value = super().boundary(value)
        if type(value) is dict and 'family' in value and 'record' in value:
            types = {item.__name__: item for item in (WorkerProfileV1, QualificationV1, ExecutionEnvironmentV2,
                                                     EvidencePolicyV1, ClosurePlanV1, ClosureEvidenceV1)}
            if value['family'] not in types:
                raise LifecycleError('INVALID_INPUT')
            value['record'] = types[value['family']].model_validate(value['record'])
        return value


class GrantIssueV2(V2Record):
    expires_at: Timestamp
    actions: Annotated[tuple[Ref, ...], Field(min_length=1, max_length=32)]


class FinalizeV2(V2Record):
    status: Literal['completed', 'partial', 'failed', 'cancelled']


class ExecutionCommandV2(V2Record):
    request_id: UUIDText
    expected_revision: Amount
    expected_run_revision: Amount | None
    owner_epoch: Amount
    run_id: UUIDText | None
    effect_id: UUIDText | None
    operation: Literal['register', 'create_run', 'grant_issue', 'grant_revoke', 'qualification_revoke', 'policy_replace',
                       'refresh', 'reserve', 'launch', 'cancel', 'receipt', 'recover', 'finalize', 'result_link']
    payload: object

    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        value = super().boundary(value)
        if type(value) is dict and 'operation' in value and 'payload' in value:
            types = {'register': RegistrationV2, 'create_run': RunRequestV2, 'grant_issue': GrantIssueV2,
                     'reserve': ReserveExecutionV2, 'policy_replace': BudgetPolicyV1, 'receipt': WorkerReceiptV1,
                     'finalize': FinalizeV2, 'result_link': WorkerEvidenceLinkV1}
            operations = ('register', 'create_run', 'grant_issue', 'grant_revoke', 'qualification_revoke', 'policy_replace',
                          'refresh', 'reserve', 'launch', 'cancel', 'receipt', 'recover', 'finalize', 'result_link')
            if value['operation'] not in operations:
                raise LifecycleError('INVALID_INPUT')
            value['payload'] = types.get(value['operation'], ReferenceV2).model_validate(value['payload'])
        return value

    @model_validator(mode='after')
    def shape(self):
        global_operation = self.operation in ('register', 'create_run', 'qualification_revoke', 'policy_replace', 'recover')
        if global_operation != (self.run_id is None and self.expected_run_revision is None):
            raise LifecycleError('INVALID_INPUT')
        if not global_operation and (self.run_id is None or self.expected_run_revision is None):
            raise LifecycleError('INVALID_INPUT')
        if (self.operation in ('launch', 'receipt', 'result_link')) != (self.effect_id is not None):
            raise LifecycleError('INVALID_INPUT')
        return self


class ExecutionResultV2(V2Record):
    request_id: UUIDText
    revision: Amount
    run_id: UUIDText | None
    effect_id: UUIDText | None
    record_digest: Digest | None
    ok: StrictBool
    code: Ref
    execution_authorized: Literal[False]
    offline_only: Literal[True]


class ExecutionEventV2(V2Record):
    byte_limit: ClassVar[int] = 16*1024
    sequence: Positive
    store_id: UUIDText
    project_id: UUIDText
    request_id: UUIDText
    run_id: UUIDText | None
    effect_id: UUIDText | None
    operation: Ref
    kind: Literal['run_created', 'record_registered', 'grant_issued', 'grant_revoked', 'qualification_revoked',
                  'budget_policy_issued', 'authority_refreshed', 'review_waiting', 'effect_reserved',
                  'launch_committed', 'cancel_requested', 'receipt_recorded', 'effect_outcome', 'usage_settled',
                  'recovery_required', 'run_finalized', 'reconciliation_recorded', 'admission_denied']
    run_revision: Amount | None
    status: Literal['ready', 'waiting_review', 'running', 'blocked', 'cancelling', 'completed', 'partial', 'failed', 'cancelled'] | None
    phase: Literal['execution', 'results', 'finalization'] | None
    owner_epoch: Amount
    authority: AuthorityObservationV1 | None
    budget_delta: UsageV1
    project_consumed: UsageV1
    project_held: UsageV1
    code: Ref
    record_digest: Digest | None
    recorded_at: Timestamp


class ExecutionCheckpointV2(V2Record):
    graph_contract_version: Literal['execution-lifecycle-v2-p1']
    store_id: UUIDText
    deployment_id: UUIDText
    run_id: UUIDText
    observed_run_revision: Amount
    last_event_sequence: Amount
    pending_request_id: UUIDText | None


def semantic_key(run_id: str, request: ReserveExecutionV2, input_digest: str) -> str:
    return raw_digest(b'ats:m5:effect:v2\0' + json_bytes([run_id, request.kind, request.logical_step, input_digest, request.retry_ordinal]))


def execution_input_digest(run: RunStateV2, request: ReserveExecutionV2, policy: BudgetPolicyV1) -> str:
    return raw_digest(b'ats:m5:inputs:v2\0'+json_bytes([run.request.subjects, run.request.environment_digest,
        request.kind, request.closure_plan_digest, request.closure_evidence_digest, policy.currency, policy.cost_basis]))
