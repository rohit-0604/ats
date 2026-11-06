"""M4 strict, inert V1 records. No runtime configuration or external effects."""
from __future__ import annotations
from typing import Annotated, ClassVar, Literal, Self, get_args
import hashlib
import json
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, ValidationError, model_validator
from app.baseline_contracts import UUIDText, Digest, Timestamp, Version, ProjectRecordV1, M0Error
from app.result_contracts import AttemptContextV1

MAX_INTEGER=2**53-1
MAX_COMMAND=256*1024
MAX_EVENT=16*1024
MAX_OUTCOME=1024*1024
MAX_RUN_BYTES=16*MAX_OUTCOME
MAX_EFFECTS=1000
MAX_EVENTS=10000
MAX_STATE=32*1024*1024
MAX_STORE=128*1024*1024
POLICY_VERSION='m4-lifecycle-v1'
CODES=('INVALID_INPUT','UNKNOWN_FIELD','UNSUPPORTED_VERSION','LIMIT_EXCEEDED','INVALID_TRANSITION',
 'AUTHORITY_DENIED','AUTHORITY_MISMATCH','STALE_AUTHORITY','STALE_SEQUENCE','REQUEST_ID_CONFLICT',
 'DUPLICATE_EFFECT','UNKNOWN_SUBJECT','LOCAL_CONTEXT_REQUIRED','STALE_OWNER','BUDGET_EXHAUSTED',
 'USAGE_OVERRUN','CLOCK_UNSAFE','DEADLINE_EXPIRED','GRANT_REQUIRED','GRANT_REVOKED','SCOPE_DENIED',
 'M5_WORKER_REQUIRED','DISPATCH_SLOT_BUSY','UNCERTAIN_EFFECT','EVIDENCE_REQUIRED','EVIDENCE_CONFLICT',
 'INTEGRITY_ERROR','STORE_IDENTITY_MISMATCH','STORE_EXISTS','STORE_NOT_FOUND','STORE_BUSY',
 'STORE_FAILURE','COMMIT_OUTCOME_UNKNOWN','RECOVERY_REQUIRED','PATH_POLICY','SEQUENCE_EXHAUSTED',
 'CHECKPOINT_AHEAD','CHECKPOINT_FOREIGN','OK')


class LifecycleError(Exception):
    def __init__(self,code):
        if code not in CODES:code='INVALID_INPUT'
        self.code=code
        super().__init__(code.replace('_',' ').capitalize())
    def as_dict(self):return {'catalog':'m4','code':self.code}


def digest(raw:bytes)->str:
    return 'sha256:'+hashlib.sha256(raw).hexdigest()


def _wire(value)->bytes:
    if isinstance(value,BaseModel):value=value.model_dump(mode='json')
    return json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf-8')


def _tree(value,depth=0,count=None,*,max_nodes=10000):
    count=[0] if count is None else count
    count[0]+=1
    if depth>16 or count[0]>max_nodes:raise LifecycleError('LIMIT_EXCEEDED')
    if isinstance(value,BaseModel):value=value.model_dump(mode='python')
    if type(value) is dict:
        if any(type(k) is not str for k in value):raise LifecycleError('INVALID_INPUT')
        return {k:_tree(v,depth+1,count,max_nodes=max_nodes) for k,v in value.items()}
    if type(value) in (list,tuple):
        return tuple(_tree(v,depth+1,count,max_nodes=max_nodes) for v in value)
    if type(value) is str:
        if len(value)>16384:raise LifecycleError('LIMIT_EXCEEDED')
        if any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF for c in value):raise LifecycleError('INVALID_INPUT')
    elif value is not None and type(value) not in (bool,int):raise LifecycleError('INVALID_INPUT')
    return value


def decode_command_json(raw:bytes):
    if type(raw) is not bytes:raise LifecycleError('INVALID_INPUT')
    if len(raw)>MAX_COMMAND:raise LifecycleError('LIMIT_EXCEEDED')
    def pairs(items):
        data={}
        for k,v in items:
            if k in data:raise LifecycleError('INVALID_INPUT')
            data[k]=v
        return data
    def invalid(_):raise LifecycleError('INVALID_INPUT')
    try:return _tree(json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid))
    except (ValueError,UnicodeError,RecursionError):raise LifecycleError('INVALID_INPUT') from None


class Record(BaseModel):
    model_config=ConfigDict(strict=True,frozen=True,extra='forbid',revalidate_instances='always')
    byte_limit:ClassVar[int]=MAX_COMMAND
    node_limit:ClassVar[int]=10000
    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        if isinstance(value,BaseModel):value=value.model_dump(mode='python')
        if type(value) is dict:
            if set(value)-set(cls.model_fields):raise LifecycleError('UNKNOWN_FIELD')
            if 'schema_version' in value:
                if type(value['schema_version']) is not int:raise LifecycleError('INVALID_INPUT')
                if value['schema_version']!=1:raise LifecycleError('UNSUPPORTED_VERSION')
            for name,required in (('execution_authorized',False),('synthetic_only',True),('offline_simulation_only',True)):
                if name in value and (type(value[name]) is not bool or value[name] is not required):
                    raise LifecycleError('INVALID_INPUT')
            for name in ('ok','cancel_requested','revoked','stopped'):
                if name in value and type(value[name]) is not bool:raise LifecycleError('INVALID_INPUT')
        return _tree(value,max_nodes=cls.node_limit)
    @model_validator(mode='wrap')
    @classmethod
    def safe(cls,value,handler):
        try:
            result=handler(value)
            if len(_wire(result))>cls.byte_limit:raise LifecycleError('LIMIT_EXCEEDED')
            return result
        except M0Error:raise LifecycleError('INVALID_INPUT') from None
        except ValidationError:raise LifecycleError('INVALID_INPUT') from None
    def model_copy(self,*,update=None,deep=False)->Self:
        data=self.model_dump(mode='python');data.update(update or {})
        return type(self).model_validate(data)
    def copy(self,*,include=None,exclude=None,update=None,deep=False):
        if include is not None or exclude is not None:raise LifecycleError('INVALID_INPUT')
        return self.model_copy(update=update,deep=deep)


def canonical_lifecycle_bytes(value:Record)->bytes:
    if not isinstance(value,Record):raise LifecycleError('INVALID_INPUT')
    return _wire(type(value).model_validate(value))


def v(cls,**fields):return cls(schema_version=1,**fields)


Amount=Annotated[StrictInt,Field(ge=0,le=MAX_INTEGER)]
Positive=Annotated[StrictInt,Field(ge=1,le=MAX_INTEGER)]
Ref=Annotated[StrictStr,Field(min_length=1,max_length=256,pattern=r'^[a-zA-Z0-9][a-zA-Z0-9._:-]*$')]
Workflow=Literal['requirements_review','scenarios_review','package_review','execution_rehearsal','historical_reconcile']
Phase=Literal['requirements','scenarios','package','execution','results','finalization']
Status=Literal['ready','running','waiting_review','blocked','cancelling','completed','partial','failed','cancelled']
Action=Literal['extract','design','generate','execute']


class UsageV1(Record):
    model_calls:Amount=0
    tool_calls:Amount=0
    generation_attempts:Amount=0
    execution_attempts:Amount=0
    retry_attempts:Amount=0
    input_tokens:Amount=0
    output_tokens:Amount=0
    runtime_ms:Amount=0
    cost_microunits:Amount=0


class BudgetPolicyV1(Record):
    schema_version:Version
    caps:UsageV1
    currency:Ref
    cost_basis:Ref
    expires_at:Timestamp
    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        value=super().boundary(value)
        if type(value) is dict and type(value.get('caps')) is dict and set(value['caps'])!=set(UsageV1.model_fields):
            raise LifecycleError('INVALID_INPUT')
        return value


class DestinationV1(Record):
    scheme:Literal['http','https']
    host:Annotated[StrictStr,Field(pattern=r'^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.invalid$')]
    port:Annotated[StrictInt,Field(ge=1,le=65535)]
    @model_validator(mode='after')
    def canonical_host(self):
        labels=self.host.split('.')
        if len(self.host)>253 or any(not label or len(label)>63 or label.startswith('-') or label.endswith('-') for label in labels):
            raise LifecycleError('INVALID_INPUT')
        return self


class EnvironmentPolicyV1(Record):
    schema_version:Version
    project_id:UUIDText
    environment_ref:Ref
    build_ref:Ref
    data_fixture_ref:Ref
    destinations:Annotated[tuple[DestinationV1,...],Field(min_length=1,max_length=64)]
    permitted_actions:tuple[Action,...]
    mutation_categories:tuple[Literal['none','disposable_write'],...]
    reset_policy_ref:Ref|None
    identity_ref:Ref
    tenant_ref:Ref|None
    role_ref:Ref|None
    secret_refs:Annotated[tuple[UUIDText,...],Field(max_length=64)]
    resource_profile_ref:Ref
    runner_profile_ref:Literal['synthetic-observations-v1','playwright-test-json-1.58.2-v1']
    @model_validator(mode='after')
    def distinct(self):
        keys=[(d.scheme,d.host,d.port) for d in self.destinations]
        if len(set(keys))!=len(keys) or not self.permitted_actions:raise LifecycleError('INVALID_INPUT')
        return self


class SubjectRefsV1(Record):
    baseline_digest:Digest|None
    plan_digest:Digest|None
    package_digest:Digest|None
    source_digest:Digest|None
    @model_validator(mode='after')
    def chain(self):
        if self.package_digest and not self.plan_digest or self.plan_digest and not self.baseline_digest:
            raise LifecycleError('INVALID_INPUT')
        return self


class RunRequestV1(Record):
    schema_version:Version
    project_id:UUIDText
    workflow:Workflow
    requested_stop:Phase
    input_refs:SubjectRefsV1
    budgets:UsageV1
    deadline:Timestamp
    environment_policy_digest:Digest|None
    predecessor_run_id:UUIDText|None
    capabilities:tuple[Literal['model','tool','source','api','logs'],...]
    permitted_capabilities:tuple[Literal['model','tool','source','api','logs'],...]
    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        value=super().boundary(value)
        if type(value) is dict and type(value.get('budgets')) is dict and set(value['budgets'])!=set(UsageV1.model_fields):
            raise LifecycleError('INVALID_INPUT')
        return value
    @model_validator(mode='after')
    def stop(self):
        mapping={'requirements_review':'requirements','scenarios_review':'scenarios','package_review':'package',
                 'execution_rehearsal':'results','historical_reconcile':'results'}
        if self.requested_stop!=mapping[self.workflow]:raise LifecycleError('INVALID_INPUT')
        if self.workflow in ('execution_rehearsal','historical_reconcile') and not self.input_refs.package_digest:
            raise LifecycleError('INVALID_INPUT')
        if len(set(self.capabilities))!=len(self.capabilities) or len(set(self.permitted_capabilities))!=len(self.permitted_capabilities):
            raise LifecycleError('INVALID_INPUT')
        return self


class RunStateV1(Record):
    schema_version:Version
    run_id:UUIDText
    state_revision:Amount
    request:RunRequestV1
    phase:Phase
    status:Status
    input_refs:SubjectRefsV1
    grant_id:UUIDText|None
    cancel_requested:Literal[True,False]
    reason_codes:tuple[Ref,...]
    result_refs:Annotated[tuple[Digest,...],Field(max_length=1000)]
    finalized_event_sequence:Positive|None
    @model_validator(mode='after')
    def final(self):
        terminal=self.status in ('completed','partial','failed','cancelled')
        if terminal!=(self.finalized_event_sequence is not None) or terminal!=(self.phase=='finalization'):
            raise LifecycleError('INTEGRITY_ERROR')
        for name in SubjectRefsV1.model_fields:
            original=getattr(self.request.input_refs,name)
            if original is not None and original!=getattr(self.input_refs,name):raise LifecycleError('INTEGRITY_ERROR')
        return self


class AuthorityObservationV1(Record):
    schema_version:Version
    authority_binding_id:UUIDText
    review_store_id:UUIDText
    project_id:UUIDText
    subjects:SubjectRefsV1
    m0_sequence:Amount
    baseline_approval_sequence:Positive|None
    review_sequence:Amount
    plan_approval_sequence:Positive|None
    package_approval_sequence:Positive|None
    parent_plan_approval_sequence:Positive|None


class TargetGrantV1(Record):
    schema_version:Version
    grant_id:UUIDText
    run_id:UUIDText
    project_id:UUIDText
    environment_policy_digest:Digest
    environment:EnvironmentPolicyV1
    actions:tuple[Action,...]
    expires_at:Timestamp
    revoked:Literal[True,False]
    offline_simulation_only:Literal[True]
    @model_validator(mode='after')
    def identity(self):
        if digest(canonical_lifecycle_bytes(self.environment))!=self.environment_policy_digest or self.project_id!=self.environment.project_id:
            raise LifecycleError('INTEGRITY_ERROR')
        if not self.actions or not set(self.actions)<=set(self.environment.permitted_actions):raise LifecycleError('SCOPE_DENIED')
        return self


class IssuedAttemptV1(Record):
    schema_version:Version
    store_id:UUIDText
    context:AttemptContextV1
    ordinal:Positive
    input_digest:Digest
    environment_policy_digest:Digest
    runner_profile_ref:Ref
    previous_attempt_id:UUIDText|None


class EffectReservationV1(Record):
    schema_version:Version
    effect_id:UUIDText
    run_id:UUIDText
    attempt_id:UUIDText|None
    semantic_key:Digest
    action:Action
    logical_step_key:Ref
    input_digest:Digest
    retry_ordinal:Annotated[StrictInt,Field(ge=0,le=9)]
    owner_epoch:Positive
    state:Literal['reserved','launch_committed','succeeded','failed','cancelled','uncertain','voided']
    reservation:UsageV1
    consumed:UsageV1
    held:UsageV1
    unknown_dimensions:tuple[Ref,...]
    observation:AuthorityObservationV1|None
    fake_mode:Literal['succeed','fail','pause','unknown']
    effect_class:Literal['pure_local','external_read','charged_call','external_mutation']
    repeat_safety:Literal['none','verified_no_effect','qualified_idempotency','verified_reset']
    maximum_outcome_bytes:Annotated[StrictInt,Field(ge=1,le=MAX_OUTCOME)]
    launch_request_id:UUIDText|None
    launched_at:Timestamp|None
    evidence_refs:Annotated[tuple[Digest,...],Field(max_length=16)]
    stopped:Literal[True,False]
    currency:Ref
    cost_basis:Ref
    @model_validator(mode='after')
    def consistent(self):
        launched=self.state not in ('reserved','voided')
        if launched!=(self.launch_request_id is not None and self.launched_at is not None):raise LifecycleError('INTEGRITY_ERROR')
        if self.state in ('succeeded','failed','cancelled') and not self.stopped:raise LifecycleError('EVIDENCE_REQUIRED')
        if not set(self.unknown_dimensions)<=set(UsageV1.model_fields):raise LifecycleError('INVALID_INPUT')
        if self.state=='voided' and self.held!=UsageV1():raise LifecycleError('INTEGRITY_ERROR')
        if self.state=='reserved' and (self.consumed!=UsageV1() or self.held!=self.reservation or self.stopped):
            raise LifecycleError('INTEGRITY_ERROR')
        if self.state=='voided' and (self.consumed!=UsageV1() or not self.stopped):raise LifecycleError('INTEGRITY_ERROR')
        if not self.stopped and any(getattr(self.consumed,k)+getattr(self.held,k)!=getattr(self.reservation,k) for k in UsageV1.model_fields):
            raise LifecycleError('INTEGRITY_ERROR')
        if len(self.unknown_dimensions)!=len(set(self.unknown_dimensions)):raise LifecycleError('INVALID_INPUT')
        expected=digest(json.dumps([self.run_id,self.action,self.logical_step_key,self.input_digest,self.retry_ordinal],separators=(',',':')).encode())
        if self.semantic_key!=expected:raise LifecycleError('INTEGRITY_ERROR')
        return self


class LifecycleStoreV1(Record):
    schema_version:Version
    store_id:UUIDText
    project:ProjectRecordV1
    authority_binding_id:UUIDText
    review_store_id:UUIDText
    policy_version:Literal['m4-lifecycle-v1']
    created_at:Timestamp


class LedgerStateV1(Record):
    byte_limit:ClassVar[int]=MAX_STATE
    node_limit:ClassVar[int]=1000000
    schema_version:Version
    revision:Amount
    event_sequence:Amount
    owner_epoch:Amount
    last_observed_at:Timestamp
    budget_policy:BudgetPolicyV1
    m0_high_water:Amount
    review_high_water:Amount
    runs:Annotated[tuple[RunStateV1,...],Field(max_length=1000)]
    effects:Annotated[tuple[EffectReservationV1,...],Field(max_length=10000)]
    attempts:Annotated[tuple[IssuedAttemptV1,...],Field(max_length=10000)]
    grants:Annotated[tuple[TargetGrantV1,...],Field(max_length=1000)]
    @model_validator(mode='after')
    def identity(self):
        for values,key in ((self.runs,lambda v:v.run_id),(self.effects,lambda v:v.effect_id),
            (self.effects,lambda v:v.semantic_key),(self.attempts,lambda v:v.context.attempt_id),(self.grants,lambda v:v.grant_id)):
            keys=[key(v) for v in values]
            if len(keys)!=len(set(keys)):raise LifecycleError('INTEGRITY_ERROR')
        runs={r.run_id:r for r in self.runs};attempts={a.context.attempt_id:a for a in self.attempts}
        active=[e for e in self.effects if e.state in ('launch_committed','uncertain') and not e.stopped]
        if len(active)>1:raise LifecycleError('INTEGRITY_ERROR')
        for e in self.effects:
            if e.run_id not in runs or e.attempt_id is not None and e.attempt_id not in attempts:raise LifecycleError('INTEGRITY_ERROR')
        for a in self.attempts:
            if a.context.run_id not in runs:raise LifecycleError('INTEGRITY_ERROR')
        return self


class LifecycleEventV1(Record):
    byte_limit:ClassVar[int]=MAX_EVENT
    schema_version:Version
    store_id:UUIDText
    project_id:UUIDText
    run_id:UUIDText|None
    run_revision:Amount|None
    event_sequence:Positive
    request_id:UUIDText
    kind:Literal['run_created','subject_bound','review_waiting','admission_denied','effect_reserved',
        'launch_committed','effect_outcome','usage_settled','cancel_requested','cancellation_observed',
        'recovery_required','reconciliation_recorded','run_finalized','grant_issued','grant_revoked','budget_policy_issued']
    reason_code:Literal[CODES]
    phase:Phase|None
    status:Status|None
    effect_id:UUIDText|None
    attempt_id:UUIDText|None
    authority:AuthorityObservationV1|None
    budget_delta:UsageV1
    evidence_refs:tuple[Digest,...]
    recorded_at:Timestamp


class ReserveRequestV1(Record):
    schema_version:Version
    action:Action
    logical_step_key:Ref
    retry_ordinal:Annotated[StrictInt,Field(ge=0,le=9)]
    reservation:UsageV1
    fake_mode:Literal['succeed','fail','pause','unknown']
    effect_class:Literal['pure_local','external_read','charged_call','external_mutation']
    repeat_safety:Literal['none','verified_no_effect','qualified_idempotency','verified_reset']
    maximum_outcome_bytes:Annotated[StrictInt,Field(ge=1,le=MAX_OUTCOME)]
    required_capabilities:tuple[Literal['model','tool','source','api','logs'],...]
    composed_bound:Literal['no_nested_retries','fully_reserved']
    executor:Literal['synthetic-v1']


class GrantRequestV1(Record):
    schema_version:Version
    environment:EnvironmentPolicyV1
    actions:tuple[Action,...]
    expires_at:Timestamp


class ReferenceV1(Record):
    schema_version:Version
    reference:UUIDText|None


class ReconciliationRequestV1(Record):
    schema_version:Version
    reconciliation_digest:Digest
    input_digest:Digest


class CommandV1(Record):
    schema_version:Version
    request_id:UUIDText
    expected_revision:Amount
    expected_run_revision:Amount|None
    operation:Literal['create_run','bind','refresh','reserve','launch','cancel','settle','recover','finalize',
        'reconcile','grant_issue','grant_revoke','policy_replace']
    run_id:UUIDText|None
    effect_id:UUIDText|None
    payload:object
    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):
        value=super().boundary(value)
        if type(value) is dict and 'operation' in value and 'payload' in value:
            if value['operation'] not in get_args(cls.model_fields['operation'].annotation):raise LifecycleError('INVALID_INPUT')
            types={'create_run':RunRequestV1,'reserve':ReserveRequestV1,'grant_issue':GrantRequestV1,'bind':SubjectRefsV1,
                   'policy_replace':BudgetPolicyV1,'reconcile':ReconciliationRequestV1}
            kind=types.get(value['operation'],ReferenceV1)
            value['payload']=kind.model_validate(value['payload'])
        return value
    @model_validator(mode='after')
    def shape(self):
        types={'create_run':RunRequestV1,'reserve':ReserveRequestV1,'grant_issue':GrantRequestV1,'bind':SubjectRefsV1,
               'policy_replace':BudgetPolicyV1,'reconcile':ReconciliationRequestV1}
        if type(self.payload) is not types.get(self.operation,ReferenceV1):raise LifecycleError('INVALID_INPUT')
        global_op=self.operation in ('create_run','recover','policy_replace')
        if global_op!=(self.run_id is None and self.expected_run_revision is None):raise LifecycleError('INVALID_INPUT')
        if not global_op and (self.run_id is None or self.expected_run_revision is None):raise LifecycleError('INVALID_INPUT')
        if (self.operation in ('launch','settle'))!=(self.effect_id is not None):raise LifecycleError('INVALID_INPUT')
        return self


class CommandResultV1(Record):
    schema_version:Version
    ok:Literal[True,False]
    code:Literal[CODES]
    request_id:UUIDText
    revision:Amount
    run_id:UUIDText|None
    run_revision:Amount|None
    effect_id:UUIDText|None
    attempt_id:UUIDText|None
    execution_authorized:Literal[False]
    synthetic_only:Literal[True]
    @model_validator(mode='after')
    def result(self):
        if self.ok!=(self.code=='OK'):raise LifecycleError('INTEGRITY_ERROR')
        return self


class CheckpointEnvelopeV1(Record):
    schema_version:Version
    graph_contract_version:Literal['m4-offline-v1']
    store_id:UUIDText
    project_id:UUIDText
    run_id:UUIDText
    observed_run_revision:Amount
    last_event_sequence:Amount
    pending_request_id:UUIDText|None


class ReconciliationSummaryV1(Record):
    """No native text; exact original result remains caller-owned behind its digest."""
    schema_version:Version
    context:AttemptContextV1
    input_digest:Digest
    reconciliation_digest:Digest
    attempt_accounting:Literal['empty_inventory','invalid_evidence','partial','complete']
    provenance:Literal['synthetic','untrusted_import']
    execution_authorized:Literal[False]
