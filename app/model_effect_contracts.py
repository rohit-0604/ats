"""Additive model-effect-v1 contracts. Operational authorization is unavailable.

This family never changes the M4/M5 or C35 wire formats. Qualification allocations
and HTTP claims are synthetic evidence, never live billing or disclosure authority.
"""
from typing import Annotated, Literal
from pydantic import Field, StrictInt, model_validator
from app.baseline_contracts import Digest, Timestamp, UUIDText, Version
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
