"""Context V1 is evidence preparation, never M0-M5 or effect authority."""
from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.baseline_contracts import Digest, SourceKey, UUIDText, Timestamp
from app.plan_contracts import PlanModel
from app.product_contracts import ProductError


class ContextSubjectV1(PlanModel):
    project_id: UUIDText
    application_id: SourceKey
    environment_id: SourceKey
    tenant_id: SourceKey
    actor_ids: Annotated[tuple[SourceKey, ...], Field(max_length=64)]
    resource_ids: Annotated[tuple[SourceKey, ...], Field(max_length=64)]


class KnowledgeDocumentV1(PlanModel):
    schema_version: Literal[1]
    source_id: SourceKey
    subject: ContextSubjectV1
    revision: Annotated[str, Field(min_length=1, max_length=128)]
    source_digest: Digest
    # Exact local projection inputs; reference may separately identify upstream.
    projection_inputs: dict[str, Digest] = Field(default_factory=dict)
    reference: Annotated[str, Field(min_length=1, max_length=1024)]
    selector: Annotated[str, Field(min_length=1, max_length=512)]
    representation: Literal['adapter_projection', 'source_text']
    kind: Literal['api', 'permission', 'observation', 'lesson', 'model_output', 'document']
    classification: Literal['public_synthetic', 'internal', 'runtime_secret']
    observed_at: Timestamp
    criterion_ids: tuple[UUIDText, ...]
    dependencies: Annotated[tuple[SourceKey, ...], Field(max_length=64)]
    verification_digest: Digest | None = None
    text: Annotated[str, Field(min_length=1, max_length=1048576)]


class SourcePinV1(PlanModel):
    source_id: SourceKey
    revision: Annotated[str, Field(min_length=1, max_length=128)]
    document_digest: Digest


class ContextModelLimitV1(PlanModel):
    provider_id: SourceKey
    model_id: Annotated[str, Field(min_length=1, max_length=128)]
    deployment_id: SourceKey
    context_tokens: Annotated[int, Field(ge=1, le=1048576)]
    input_tokens: Annotated[int, Field(ge=1, le=1048576)]
    output_tokens: Annotated[int, Field(ge=1, le=32768)]
    framing_reserve: Annotated[int, Field(ge=0, le=32768)]
    counter_id: SourceKey = 'utf8_byte_upper_bound'


class ContextRequestV1(PlanModel):
    schema_version: Literal[1]
    task_id: UUIDText
    task_type: Literal['scenario_generation']
    subject: ContextSubjectV1
    baseline_digest: Digest
    selected_criterion_ids: Annotated[tuple[UUIDText, ...], Field(min_length=1, max_length=500)]
    source_pins: Annotated[tuple[SourcePinV1, ...], Field(max_length=256)]
    exact_source_ids: tuple[SourceKey, ...]
    required_source_ids: tuple[SourceKey, ...]
    verified_evidence_digests: tuple[Digest, ...]
    allowed_data_classes: tuple[Literal['public_synthetic', 'internal'], ...]
    as_of: Timestamp
    max_age_seconds: Annotated[int, Field(ge=0, le=31536000)]
    chunk_bytes: Annotated[int, Field(ge=64, le=4096)] = 768
    models: Annotated[tuple[ContextModelLimitV1, ...], Field(min_length=1, max_length=4)]

    @model_validator(mode='after')
    def unique(self):
        for values in (self.selected_criterion_ids, self.exact_source_ids, self.required_source_ids,
                       self.subject.actor_ids, self.subject.resource_ids):
            if len(values) != len(set(values)): raise ProductError('CONTEXT_DUPLICATE_ID')
        if len({p.source_id for p in self.source_pins}) != len(self.source_pins):
            raise ProductError('CONTEXT_DUPLICATE_SOURCE_PIN')
        if len({m.deployment_id for m in self.models}) != len(self.models):
            raise ProductError('CONTEXT_DUPLICATE_MODEL')
        return self


class ContextSpanV1(PlanModel):
    source_id: SourceKey
    document_digest: Digest
    source_digest: Digest
    projection_inputs: dict[str, Digest]  # Manifest custody, omitted from model text.
    revision: str
    reference: str
    selector: str
    representation: Literal['adapter_projection','source_text']
    start_byte: int
    end_byte: int
    text_digest: Digest
    text: str
    criterion_ids: tuple[UUIDText, ...]
    actor_ids: tuple[SourceKey, ...]
    resource_ids: tuple[SourceKey, ...]
    dependencies: tuple[SourceKey, ...]
    classification: Literal['public_synthetic','internal']
    trust: Literal['untrusted_source', 'observation_not_oracle', 'curated_evidence_not_oracle']
    reason: Literal['exact_reference', 'dependency', 'lexical']
    score: int


class ContextOmissionV1(PlanModel):
    source_id: SourceKey
    reason: str
    start_byte: int | None = None


class ContextManifestV1(PlanModel):
    schema_version: Literal[1]
    request: ContextRequestV1
    baseline_approval_sequence: int
    request_digest: Digest
    status: Literal['ready', 'partial', 'blocked']
    approved_oracle_digests: dict[str, Digest]
    selected_spans: tuple[ContextSpanV1, ...]
    omissions: tuple[ContextOmissionV1, ...]
    unresolved: tuple[str, ...]
    budgets: tuple[dict, ...]
    model_visible_context: str
    model_context_digest: Digest
    execution_authorized: Literal[False] = False
    approval_issued: Literal[False] = False
