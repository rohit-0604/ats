"""Proposal-only provider wire records. These records never authorize live effects."""
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import Field, StrictInt, StrictStr, ValidationError, model_validator
from app.baseline_contracts import Digest, FrozenV1, ShortText, SourceKey, UUIDText, Version, Timestamp, M0Error
from app.plan_contracts import CriterionDispositionV1
from app.artifact_contracts import ConfigurationV1, LogicalPath
from app.product_contracts import ProductError


class GenerationError(ProductError):
    def as_dict(self):
        return {'source': 'generation', 'code': self.code, 'message': str(self)}


class ProposalRecord(FrozenV1):
    @model_validator(mode='wrap')
    @classmethod
    def safe(cls, value, handler):
        try:
            return handler(value)
        except (M0Error, ValidationError):
            raise GenerationError('INVALID_PROPOSAL_INPUT') from None


Amount = Annotated[StrictInt, Field(ge=0, le=10**12)]
Content = Annotated[StrictStr, Field(min_length=1, max_length=16384)]


class ProposalProviderPolicyV1(ProposalRecord):
    @model_validator(mode='before')
    @classmethod
    def strict_attempts(cls, value):
        if isinstance(value, dict) and type(value.get('max_attempts')) is not int:
            raise GenerationError('INVALID_PROPOSAL_INPUT')
        return value

    schema_version: Version
    provider_id: Literal['groq']
    model_id: Annotated[StrictStr, Field(pattern=r'^[a-zA-Z0-9][a-zA-Z0-9._/-]{0,127}$')]
    environment_id: SourceKey
    deployment_id: SourceKey
    secret_ref: UUIDText
    disclosure_review_ref: UUIDText
    price_record_digest: Digest
    input_microusd_per_million: Amount
    output_microusd_per_million: Amount
    max_attempts: Literal[1]
    max_input_tokens: Annotated[StrictInt, Field(ge=1, le=32768)]
    max_output_tokens: Annotated[StrictInt, Field(ge=1, le=16384)]
    max_total_tokens: Annotated[StrictInt, Field(ge=1, le=49152)]
    max_cost_microusd: Annotated[StrictInt, Field(ge=1, le=1000000)]
    deadline_seconds: Annotated[StrictInt, Field(ge=1, le=60)]
    max_input_bytes: Annotated[StrictInt, Field(ge=1, le=131072)]
    max_output_bytes: Annotated[StrictInt, Field(ge=1, le=131072)]

    @model_validator(mode='after')
    def exact_model_and_budget(self):
        if self.model_id in ('auto', 'default', 'latest') or self.model_id.endswith('-latest'):
            raise GenerationError('MODEL_ID_NOT_EXACT')
        maximum = (self.max_input_tokens * self.input_microusd_per_million
                   + self.max_output_tokens * self.output_microusd_per_million + 999999) // 1000000
        if maximum > self.max_cost_microusd or self.max_total_tokens < self.max_input_tokens + self.max_output_tokens:
            raise GenerationError('PROPOSAL_BUDGET_EXCEEDED')
        return self


class ProposedScenarioV1(ProposalRecord):
    criterion_id: UUIDText
    scenario_key: SourceKey
    title: ShortText
    preconditions: Annotated[tuple[Content, ...], Field(max_length=64)]
    steps: Annotated[tuple[Content, ...], Field(min_length=1, max_length=64)]
    criterion_expected_outcome: Content


class ScenarioProposalV1(ProposalRecord):
    schema_version: Version
    scenarios: Annotated[tuple[ProposedScenarioV1, ...], Field(max_length=500)]
    dispositions: Annotated[tuple[CriterionDispositionV1, ...], Field(min_length=1, max_length=500)]


class ProposedFileV1(ProposalRecord):
    path: LogicalPath
    role: Literal['spec', 'helper', 'fixture', 'config', 'dependency_lock', 'runtime_descriptor', 'data']
    content: Content


class ProposedAssertionV1(ProposalRecord):
    criterion_id: UUIDText
    path: LogicalPath
    exact_text: Content
    criterion_expected_outcome: Content


class ProposedTestV1(ProposalRecord):
    scenario_id: UUIDText
    test_key: Literal['main']
    spec_path: LogicalPath
    configuration_keys: Annotated[tuple[SourceKey, ...], Field(min_length=1, max_length=8)]
    assertions: Annotated[tuple[ProposedAssertionV1, ...], Field(min_length=1, max_length=16)]


class AutomationProposalV1(ProposalRecord):
    schema_version: Version
    files: Annotated[tuple[ProposedFileV1, ...], Field(min_length=1, max_length=64)]
    configurations: Annotated[tuple[ConfigurationV1, ...], Field(min_length=1, max_length=8)]
    tests: Annotated[tuple[ProposedTestV1, ...], Field(min_length=1, max_length=500)]


class ProposalRequestV1(ProposalRecord):
    schema_version: Version
    request_id: UUIDText
    workspace_id: UUIDText
    project_id: UUIDText
    thread_id: UUIDText
    review_store_id: UUIDText
    task: Literal['scenarios', 'automation']
    mode: Literal['dry_run', 'live_disabled']
    baseline_digest: Digest
    baseline_approval_sequence: Annotated[StrictInt, Field(ge=1)]
    plan_digest: Digest | None
    plan_approval_sequence: Annotated[StrictInt, Field(ge=1)] | None
    prior_plan_input_digest: Digest | None
    prior_package_input_digest: Digest | None
    policy: ProposalProviderPolicyV1
    wire_request_digest: Digest
    response_digest: Digest | None
    created_at: Timestamp
    expires_at: Timestamp


class ProposalUsageV1(ProposalRecord):
    input_tokens: Amount | None
    output_tokens: Amount | None
    total_tokens: Amount | None
    estimated_cost_microusd: Amount | None
    # Never call a price-derived estimate an invoice or independent observation.
    billed_cost_microusd: None
    source: Literal['simulated_provider_claim', 'unknown', 'no_dispatch']
    reservation_hold_microusd: Amount


class ProposalOutcomeV1(ProposalRecord):
    schema_version: Version
    request_id: UUIDText
    request_digest: Digest
    status: Literal['candidate', 'failed', 'unknown', 'cancelled', 'blocked']
    code: Annotated[StrictStr, Field(pattern=r'^[A-Z][A-Z0-9_]{0,95}$')]
    candidate_digest: Digest | None
    provider_request_id: Annotated[StrictStr, Field(pattern=r'^[a-zA-Z0-9][a-zA-Z0-9._-]{0,127}$')] | None
    usage: ProposalUsageV1
    provenance: Literal['offline_simulation']


class ProposalCancellationV1(ProposalRecord):
    schema_version: Version
    request_id: UUIDText
    request_digest: Digest
