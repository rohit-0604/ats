"""Additive provider-neutral policy; controlled qualification never grants live effects."""
from typing import Annotated, Literal
from pydantic import Field, StrictInt, StrictBool, model_validator
from app.baseline_contracts import Digest, SourceKey, UUIDText
from app.generation_contracts import Amount, ProposalRecord, GenerationError
from app.model_effect_contracts import ModelBudgetV1, ModelRequestV1, ModelGrantV2, OperationalRecord

Count = Annotated[StrictInt, Field(ge=1, le=32768)]


class TaskCapabilities(ProposalRecord):
    task: Literal['scenarios','domain_analysis'] = 'scenarios'
    structured_json: Literal[True] = True
    preserve_oracles: Literal[True] = True
    input_tokens: Count
    output_tokens: Count


class RoutingDeployment(ProposalRecord):
    deployment_id: SourceKey
    provider_id: SourceKey
    model_id: Annotated[str, Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9._/-]{0,127}$')]
    adapter: Literal['controlled_chat_v1', 'controlled_messages_v1']
    tasks: tuple[Literal['scenarios','domain_analysis'], ...]
    structured_json: StrictBool
    context_tokens: Count
    output_tokens: Count
    data_classes: tuple[Literal['public_synthetic', 'private'], ...]
    region: SourceKey
    no_training: StrictBool
    billing: Literal['free', 'paid', 'unknown']
    free_requests_remaining: Amount

    @model_validator(mode='after')
    def pinned(self):
        if self.model_id in ('auto', 'default', 'latest') or self.model_id.endswith('-latest'):
            raise GenerationError('MODEL_ID_NOT_EXACT')
        return self


class RoutingPolicy(ProposalRecord):
    schema_version: Literal[1]
    policy_id: SourceKey
    capabilities: TaskCapabilities
    deployments: Annotated[tuple[RoutingDeployment, ...], Field(min_length=1, max_length=4)]
    chain: Annotated[tuple[SourceKey, ...], Field(min_length=1, max_length=4)]
    max_attempts: Annotated[StrictInt, Field(ge=1, le=4)]
    data_class: Literal['public_synthetic', 'private']
    allowed_regions: Annotated[tuple[SourceKey, ...], Field(min_length=1, max_length=8)]
    require_no_training: StrictBool
    # Even free inference retains a worst-case unknown-cost hold; no price claim.
    attempt_cost_hold_microusd: Annotated[StrictInt, Field(ge=1, le=10000)]
    attempt_deadline_seconds: Annotated[StrictInt, Field(ge=1, le=30)]
    max_response_bytes: Annotated[StrictInt, Field(ge=1, le=65536)]

    @model_validator(mode='after')
    def finite_chain(self):
        ids=[d.deployment_id for d in self.deployments]
        if (len(set(ids))!=len(ids) or len(set(self.chain))!=len(self.chain)
                or set(self.chain)-set(ids) or self.max_attempts>len(self.chain)):
            raise GenerationError('INVALID_ROUTING_CHAIN')
        return self


class RoutedProviderPolicy(ProposalRecord):
    """Internal one-attempt settings; no URL, credential, SDK retry or live switch."""
    schema_version: Literal[1] = 1
    provider_id: SourceKey
    model_id: str
    deployment_id: SourceKey
    max_input_tokens: Count
    max_output_tokens: Count
    max_total_tokens: Count
    max_cost_microusd: Amount
    deadline_seconds: Annotated[StrictInt, Field(ge=1, le=30)]
    max_output_bytes: Annotated[StrictInt, Field(ge=1, le=65536)]
    input_microusd_per_million: Literal[0] = 0
    output_microusd_per_million: Literal[0] = 0
    max_attempts: Literal[1] = 1


class RoutedRequestV2(OperationalRecord, ModelRequestV1):
    schema_version: Literal[2]
    admission: Literal['controlled_route_once'] = 'controlled_route_once'
    policy: RoutedProviderPolicy
    route_id: UUIDText
    route_digest: Digest
    deployment_digest: Digest
    route_index: Annotated[StrictInt, Field(ge=0, le=3)]


class RoutedBudgetV2(OperationalRecord, ModelBudgetV1):
    schema_version: Literal[2]
    route_id: UUIDText
    domain: Literal['controlled_routing_qualification'] = 'controlled_routing_qualification'


class RoutedGrantV2(ModelGrantV2):
    permission: Literal['controlled_route_once'] = 'controlled_route_once'
    authority_digest: Digest
    review_digest: Digest


class RoutingLedgerDeploymentV2(OperationalRecord):
    schema_version: Literal[2] = 2
    profile: Literal['routing_fixture_v1'] = 'routing_fixture_v1'
    provenance: Literal['controlled_adapters_only'] = 'controlled_adapters_only'
    qualification: Literal['offline_http_only'] = 'offline_http_only'
