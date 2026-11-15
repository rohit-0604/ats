"""Additive V2 native-routing profile. Historical native/synthetic records stay exact."""
from typing import Annotated,Literal
from pydantic import Field,StrictInt,StrictBool,model_validator
from app.baseline_contracts import Digest,SourceKey,UUIDText,Timestamp
from app.generation_contracts import ProposalRecord,Amount,GenerationError
from app.model_effect_contracts import OperationalRecord,ModelBudgetV1,ModelRequestV1,ModelGrantV2,ModelStateV2,ModelNativeUsageV2
from app.generation_contracts import ProposedFileV1

Task=Literal['classification','domain_analysis','requirements_analysis','scenarios','code_generation','diagnosis_repair','model_evaluation']
Count=Annotated[StrictInt,Field(ge=1,le=1048576)]

class NativeDeployment(ProposalRecord):
    deployment_id:SourceKey
    provider_id:Literal['groq','gemini','openrouter']
    model_id:Annotated[str,Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9._/:-]{0,127}$')]
    credential_source:Literal['Models_Apis.md','.env','environment']
    tasks:tuple[Task,...]
    context_tokens:Count
    input_tokens:Annotated[StrictInt,Field(ge=1,le=32768)]
    output_tokens:Annotated[StrictInt,Field(ge=1,le=8192)]
    deadline_seconds:Annotated[StrictInt,Field(ge=1,le=30)]
    max_input_bytes:Annotated[StrictInt,Field(ge=1,le=131072)]=65536
    max_output_bytes:Annotated[StrictInt,Field(ge=1,le=65536)]=65536
    token_counter:Literal['pinned_gptoss_bpe','pinned_gemma4_json','pinned_flint_json','gemini_count_tokens','unqualified']
    tokenizer_digest:Digest|None=None
    framing_digest:Digest|None=None
    framing_reserve:Annotated[StrictInt,Field(ge=0,le=4096)]=2048
    reasoning:Literal['low','disabled']='low'
    billing:Literal['free_operator_asserted','free_catalog_verified','unknown','paid']
    structured_json:StrictBool=True
    data_classes:tuple[Literal['public_synthetic'],...]=('public_synthetic',)
    documented_evidence:tuple[str,...]
    discovery_digest:Digest
    verified_at:Timestamp
    expires_at:Timestamp
    declared_strength:Literal['small','reasoning']
    minimum_interval_seconds:Annotated[StrictInt,Field(ge=0,le=60)]=6

    @model_validator(mode='after')
    def exact(self):
        if self.model_id in ('auto','latest','default','openrouter/free') or self.model_id.endswith('-latest'):raise GenerationError('MODEL_ID_NOT_EXACT')
        if self.input_tokens+self.output_tokens>self.context_tokens:raise GenerationError('MODEL_CONTEXT_LIMIT')
        if self.provider_id=='groq' and self.token_counter!='pinned_gptoss_bpe':raise GenerationError('TOKEN_QUALIFICATION_UNAVAILABLE')
        if self.provider_id=='gemini' and self.token_counter!='gemini_count_tokens':raise GenerationError('TOKEN_QUALIFICATION_UNAVAILABLE')
        if self.token_counter=='pinned_gemma4_json' and (self.provider_id,self.model_id)!=('openrouter','google/gemma-4-26b-a4b-it:free'):raise GenerationError('TOKEN_QUALIFICATION_UNAVAILABLE')
        if self.token_counter=='pinned_gemma4_json' and self.reasoning!='disabled':raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
        if self.token_counter=='pinned_flint_json' and (self.provider_id,self.model_id)!=('openrouter','recursive/flint-v1.0:free'):
            raise GenerationError('TOKEN_QUALIFICATION_UNAVAILABLE')
        if self.provider_id=='openrouter' and self.billing=='free_catalog_verified' and not self.model_id.endswith(':free'):raise GenerationError('PAID_MODEL_DENIED')
        return self

class NativeRegistry(OperationalRecord):
    schema_version:Literal[2]=2
    profile:Literal['native_routing_v2']='native_routing_v2'
    deployments:Annotated[tuple[NativeDeployment,...],Field(min_length=1,max_length=4)]
    @model_validator(mode='after')
    def unique(self):
        if len({d.deployment_id for d in self.deployments})!=len(self.deployments):raise GenerationError('DUPLICATE_DEPLOYMENT')
        return self

class ExperimentBudget(OperationalRecord,ModelBudgetV1):
    schema_version:Literal[2]=2
    @model_validator(mode='after')
    def bounded(self):
        if self.caps.model_calls>16 or self.caps.input_tokens+self.caps.output_tokens>120000:raise GenerationError('EXPERIMENT_BUDGET_EXCEEDED')
        return self

class ExperimentAuthorization(OperationalRecord):
    schema_version:Literal[2]=2
    authorization_id:UUIDText
    source_request_digest:Digest
    registry_digest:Digest
    budget_digest:Digest
    expires_at:Timestamp
    max_calls:Annotated[StrictInt,Field(ge=1,le=16)]
    max_combined_tokens:Annotated[StrictInt,Field(ge=1,le=120000)]
    max_attempts_per_task:Literal[2]=2
    max_paid_spend_microusd:Literal[0]=0
    public_synthetic_only:Literal[True]=True
    account_assertion:Literal['operator_states_no_billing_access']='operator_states_no_billing_access'
    provenance:Literal['explicit_user_delegated_local_operator']='explicit_user_delegated_local_operator'
    domain:Literal['fixture_native_routing','live_native_routing']

class NativePolicy(ProposalRecord):
    schema_version:Literal[1]=1
    provider_id:Literal['groq','gemini','openrouter']
    model_id:str
    deployment_id:SourceKey
    max_input_tokens:Count
    max_output_tokens:Count
    max_total_tokens:Count
    deadline_seconds:Annotated[StrictInt,Field(ge=1,le=30)]
    max_input_bytes:Count
    max_output_bytes:Count
    max_cost_microusd:Literal[10000]=10000
    input_microusd_per_million:Literal[0]=0
    output_microusd_per_million:Literal[0]=0

class NativeRoutedRequest(OperationalRecord,ModelRequestV1):
    schema_version:Literal[2]=2
    admission:Literal['native_routing_once']='native_routing_once'
    policy:NativePolicy
    task_kind:Task
    benchmark_task_id:UUIDText
    bundle_digest:Digest
    registry_digest:Digest
    deployment_digest:Digest
    authorization_digest:Digest
    input_bound:dict

class NativeRoutedGrant(ModelGrantV2):
    permission:Literal['native_routing_once']='native_routing_once'
    authority_digest:Digest
    task_review_digest:Digest

class NativeRoutedState(ModelStateV2):
    usage:ModelNativeUsageV2|None

class EngineeringFinding(ProposalRecord):
    finding_id:SourceKey
    category:SourceKey
    statement:Annotated[str,Field(min_length=1,max_length=2048)]
    source_id:SourceKey
    exact_quote:Annotated[str,Field(min_length=1,max_length=2048)]

class EngineeringAdvisory(OperationalRecord):
    schema_version:Literal[2]=2
    task_kind:Task
    task_id:UUIDText
    manifest_digest:Digest
    findings:Annotated[tuple[EngineeringFinding,...],Field(min_length=1,max_length=32)]
    unknowns:Annotated[tuple[str,...],Field(max_length=32)]
    proposed_files:Annotated[tuple[ProposedFileV1,...],Field(max_length=16)]
    approval_issued:Literal[False]=False
    execution_authorized:Literal[False]=False
