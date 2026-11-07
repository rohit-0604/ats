"""Narrow data-only proposal boundary. No SDK imports, provider calls or metering."""
from __future__ import annotations

from typing import Annotated, Protocol
from pydantic import Field, StrictInt, model_validator
from app.baseline_contracts import (
    BaselineSnapshotV1, Digest, FrozenV1, ShortText, SourceKey, UUIDText, Version,
)
from app.plan_contracts import ScenarioPlanV1
from app.artifact_contracts import ArtifactCandidateV1, parse_artifact_candidate
from app.core.plan_policy import validate_plan_references
from app.core.artifact_policy import validate_artifact_references
from app.product_contracts import ProductError


class GenerationInputV1(FrozenV1):
    schema_version: Version
    baseline: BaselineSnapshotV1
    plan: ScenarioPlanV1

    @model_validator(mode='after')
    def references(self):
        validate_plan_references(self.plan, self.baseline)
        return self


class PreparedProviderPolicyV1(FrozenV1):
    """Finite proposed settings, never permission to call or a live usage ledger."""
    schema_version: Version
    provider_id: SourceKey
    model_id: ShortText
    deployment_id: ShortText
    prompt_digest: Digest
    disclosure_review_id: UUIDText
    max_attempts: Annotated[StrictInt, Field(ge=1, le=3)]
    max_input_tokens: Annotated[StrictInt, Field(ge=1, le=32768)]
    max_output_tokens: Annotated[StrictInt, Field(ge=1, le=16384)]
    max_total_tokens: Annotated[StrictInt, Field(ge=1, le=65536)]
    max_cost_microusd: Annotated[StrictInt, Field(ge=1, le=5000000)]
    deadline_seconds: Annotated[StrictInt, Field(ge=1, le=120)]


class GenerationProposalAdapter(Protocol):
    def propose(self, inputs: GenerationInputV1) -> ArtifactCandidateV1: ...


class InertFileProposalAdapter:
    def __init__(self, raw: bytes):
        self.raw = raw

    def propose(self, inputs: GenerationInputV1) -> ArtifactCandidateV1:
        inputs = GenerationInputV1.model_validate(inputs)
        candidate = parse_artifact_candidate(self.raw)
        validate_artifact_references(candidate, inputs.plan, inputs.baseline)
        return candidate


class PreparedProviderAdapter:
    def __init__(self, policy: PreparedProviderPolicyV1):
        self.policy = PreparedProviderPolicyV1.model_validate(policy)

    def propose(self, inputs: GenerationInputV1) -> ArtifactCandidateV1:
        # Even a well-formed policy and input cannot activate this adapter. A future
        # reviewed implementation must reserve/reconcile real effects and usage.
        raise ProductError('PROVIDER_GENERATION_DISABLED')
