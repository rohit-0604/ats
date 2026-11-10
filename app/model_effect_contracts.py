"""Compatible model-effect records, including explicit V2 native authority variants.

M4/M5/C35 and prior V1/V2 qualification schemas remain unchanged. Qualification
allocations and HTTP claims are never live spending or disclosure authority.
"""
from typing import Annotated, Literal
from pydantic import Field, StrictInt, model_validator
from app.baseline_contracts import Digest, Timestamp, UUIDText, Version, _tuples
from app.generation_contracts import Amount, ProposalRecord, ProposalProviderPolicyV1
from app.lifecycle_contracts import UsageV1


class ModelBudgetV1(ProposalRecord):
    schema_version: Version
    caps: UsageV1
    expires_at: Timestamp

    @model_validator(mode='after')
    def finite_model_only(self):
        c = self.caps
        if (not 1 <= c.model_calls <= 64 or not 1 <= c.input_tokens <= 1048576
                or not 1 <= c.output_tokens <= 524288 or not 1 <= c.runtime_ms <= 3840000
                or not 1 <= c.cost_microunits <= 1000000
                or any((c.tool_calls, c.execution_attempts, c.retry_attempts, c.generation_attempts))):
            from app.generation_contracts import GenerationError
            raise GenerationError('INVALID_MODEL_BUDGET')
        return self


class ModelRequestV1(ProposalRecord):
    schema_version: Version
    request_id: UUIDText
    run_id: UUIDText
    binding_digest: Digest
    baseline_digest: Digest
    baseline_approval_sequence: Annotated[StrictInt, Field(ge=1)]
    prior_plan_input_digest: Digest | None
    policy: ProposalProviderPolicyV1
    wire_digest: Digest
    # Exact disclosure subject includes wire, model/deployment and price policy.
    disclosure_digest: Digest
    reservation: UsageV1


class ModelGrantV1(ProposalRecord):
    schema_version: Version
    grant_id: UUIDText
    request_id: UUIDText
    request_digest: Digest
    disclosure_digest: Digest
    expires_at: Timestamp
    domain: Literal['synthetic_http_qualification']


class ModelUsageV1(ProposalRecord):
    provenance: Literal['synthetic_http_claim', 'unknown']
    input_tokens: Amount | None
    output_tokens: Amount | None
    total_tokens: Amount | None
    estimated_cost_microusd: Amount | None
    billed_cost_microusd: None
    provider_request_id: Annotated[str, Field(pattern=r'^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$')] | None
    response_digest: Digest | None
    settled_cost_microusd: Amount | None = None
    settlement_evidence_digest: Digest | None = None


class ModelCostReceiptV1(ProposalRecord):
    schema_version: Version
    request_id: UUIDText
    response_digest: Digest
    cost_microusd: Amount
    currency: Literal['USD']
    provenance: Literal['synthetic_settlement_receipt']


class ModelStateV1(ProposalRecord):
    schema_version: Version
    request_id: UUIDText
    owner_epoch: Annotated[StrictInt, Field(ge=0)]
    status: Literal['reserved', 'launch_committed', 'uncertain', 'received', 'candidate', 'failed', 'cancelled']
    consumed: UsageV1
    held: UsageV1
    cancelled: bool
    code: Annotated[str, Field(pattern=r'^[A-Z][A-Z0-9_]{0,95}$')]
    candidate_digest: Digest | None
    usage: ModelUsageV1 | None


class ModelEventV1(ProposalRecord):
    schema_version: Version
    sequence: Annotated[StrictInt, Field(ge=1)]
    request_id: UUIDText | None
    command_id: UUIDText
    kind: Literal['request_prepared', 'grant_issued', 'grant_revoked', 'effect_reserved',
                  'launch_committed', 'cancel_requested', 'recovery_required',
                  'response_persisted', 'usage_settled', 'admission_denied']
    code: Annotated[str, Field(pattern=r'^[A-Z][A-Z0-9_]{0,95}$')]
    recorded_at: Timestamp


# Original V2 qualification records stay exact. Native variants below have explicit
# discriminators and a separately issued allocation; existing metadata is not flipped.
class OperationalRecord(ProposalRecord):
    @model_validator(mode='before')
    @classmethod
    def boundary(cls, value):
        if isinstance(value, dict):
            if ('schema_version' in value and (type(value['schema_version']) is not int
                    or value['schema_version'] != 2)):
                from app.generation_contracts import GenerationError
                raise GenerationError('MODEL_DOMAIN_MISMATCH')
            return _tuples(value)
        return value


class ModelBudgetV2(OperationalRecord, ModelBudgetV1):
    schema_version: Literal[2]

    @model_validator(mode='after')
    def first_call_only(self):
        c = self.caps
        if (c.model_calls != 1 or c.input_tokens > 4096 or c.output_tokens > 2048
                or c.runtime_ms > 30000 or c.cost_microunits > 10000):
            from app.generation_contracts import GenerationError
            raise GenerationError('INVALID_FIRST_CALL_BUDGET')
        return self


class ModelDeploymentV2(OperationalRecord):
    schema_version: Literal[2]
    deployment_id: UUIDText
    environment_id: Literal['local-first-call']
    provider_id: Literal['groq']
    model_id: Literal['openai/gpt-oss-20b']
    endpoint: Literal['https://api.groq.com/openai/v1/chat/completions']
    secret_ref: UUIDText
    # There is no caller-provided boolean or attestation which unlocks sends.
    qualification: Literal['offline_http_only']
    token_qualification: Literal['unqualified']


class ModelRequestV2(OperationalRecord, ModelRequestV1):
    schema_version: Literal[2]
    deployment_digest: Digest
    reasoning_effort: Literal['low']
    include_reasoning: Literal[False]
    completion_accounting: Literal['includes_reasoning_unqualified']


class ModelGrantV2(OperationalRecord, ModelGrantV1):
    schema_version: Literal[2]
    domain: Literal['operational_model_effect_v2']
    permission: Literal['offline_http_only'] = 'offline_http_only'


class ModelUsageV2(ModelUsageV1):
    provenance: Literal['operational_http_mock', 'unknown']
    reasoning_tokens: Amount | None = None
    completion_accounting: Literal['includes_reasoning_unqualified'] = 'includes_reasoning_unqualified'


class ModelStateV2(OperationalRecord, ModelStateV1):
    schema_version: Literal[2]
    usage: ModelUsageV2 | None


class ModelTokenizerPinsV2(OperationalRecord):
    schema_version: Literal[2]
    model_id: Literal['openai/gpt-oss-20b']
    provenance: Literal['reviewed_local_assets', 'synthetic_fixture']
    revision: Annotated[str, Field(pattern=r'^[a-f0-9]{40}$')]
    tokenizer_digest: Digest
    framing_digest: Digest


class ModelInputBoundV2(OperationalRecord):
    schema_version: Literal[2]
    wire_digest: Digest
    pins: ModelTokenizerPinsV2
    input_tokens_upper: Annotated[StrictInt, Field(ge=1, le=4096)]
    framing_evidence_digest: Digest


class ModelNativeBudgetV2(ModelBudgetV2):
    accounting_domain: Literal['native_once'] = 'native_once'


class ModelNativeRequestV2(ModelRequestV2):
    admission: Literal['native_once'] = 'native_once'
    completion_accounting: Literal['completion_includes_reasoning_v1'] = 'completion_includes_reasoning_v1'
    input_bound: ModelInputBoundV2


class ModelNativeReviewV2(OperationalRecord):
    schema_version: Literal[2]
    independent_review_digest: Digest
    operator_approval_digest: Digest
    account_evidence_digest: Digest
    data_handling_digest: Digest


class ModelNativeAuthorityV2(OperationalRecord):
    schema_version: Literal[2]
    authority_id: UUIDText
    domain: Literal['fixture_native_once', 'live_native_once']
    workspace_id: UUIDText
    project_id: UUIDText
    store_id: UUIDText
    binding_digest: Digest
    deployment_digest: Digest
    request_id: UUIDText
    request_digest: Digest
    baseline_digest: Digest
    baseline_approval_sequence: Annotated[StrictInt, Field(ge=1)]
    wire_digest: Digest
    disclosure_digest: Digest
    policy_digest: Digest
    input_bound_digest: Digest
    secret_ref: UUIDText
    credential_handle: Literal['ATS_GROQ_FIRST_CALL_KEY'] = 'ATS_GROQ_FIRST_CALL_KEY'
    owner_epoch: Literal[0] = 0
    budget: ModelNativeBudgetV2
    review: ModelNativeReviewV2


class ModelNativeGrantV2(ModelGrantV2):
    permission: Literal['native_once'] = 'native_once'
    authority_digest: Digest
    owner_epoch: Literal[0] = 0


class ModelNativeUsageV2(ModelUsageV2):
    provenance: Literal['mock_native', 'provider_reported', 'unknown']
    completion_accounting: Literal['completion_includes_reasoning_v1'] = 'completion_includes_reasoning_v1'


class ModelNativeStateV2(ModelStateV2):
    admission: Literal['native_once'] = 'native_once'
    usage: ModelNativeUsageV2 | None
    transport_provenance: Literal['mock_native', 'provider_reported', 'unknown'] = 'unknown'


class ModelNativeTaskBudgetV2(ModelNativeBudgetV2):
    """Additive task allocation; original first-call budgets retain their limits."""
    accounting_domain: Literal['native_task_once'] = 'native_task_once'
    task_request_id: UUIDText

    @model_validator(mode='after')
    def first_call_only(self):
        c = self.caps
        if (c.model_calls != 1 or c.input_tokens > 4096 or c.output_tokens > 3500
                or c.runtime_ms > 30000 or c.cost_microunits > 10000):
            from app.generation_contracts import GenerationError
            raise GenerationError('INVALID_MODEL_TASK_BUDGET')
        return self


class ModelNativeTaskRequestV2(ModelNativeRequestV2):
    task_profile: Literal['grounded_scenarios_v1'] = 'grounded_scenarios_v1'
    task_kind: Literal['scenarios'] = 'scenarios'
    grounding_digest: Digest


class ModelNativeTaskAuthorityV2(ModelNativeAuthorityV2):
    task_profile: Literal['grounded_scenarios_v1'] = 'grounded_scenarios_v1'
    task_kind: Literal['scenarios'] = 'scenarios'
    budget: ModelNativeTaskBudgetV2
