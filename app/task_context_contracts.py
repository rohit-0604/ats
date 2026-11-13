"""Additive task/context V2; historical context and M0-M5 records stay readable."""
from typing import Annotated, Literal
from pydantic import Field, model_validator

from app.baseline_contracts import Digest, SourceKey, UUIDText, Timestamp, ShortText
from app.context_contracts import ContextRequestV1, ContextManifestV1, KnowledgeDocumentV1
from app.plan_contracts import PlanModel,PlanError,_tuple_tree
from app.product_contracts import ProductError


class TaskApplicationV1(PlanModel):
    profile_id: SourceKey
    profile_revision: Annotated[str, Field(min_length=1, max_length=128)]
    profile_digest: Digest
    criterion_ids: Annotated[tuple[UUIDText, ...], Field(min_length=1, max_length=500)]


class TaskGroundingV1(PlanModel):
    criterion_id: UUIDText
    profile_id: SourceKey
    baseline_source_ids: Annotated[tuple[UUIDText, ...], Field(min_length=1, max_length=64)]
    required_source_ids: Annotated[tuple[SourceKey, ...], Field(min_length=1, max_length=64)]


class SourceFreeEvidenceV1(PlanModel):
    reason: ShortText
    baseline_source_ids: Annotated[tuple[UUIDText, ...], Field(min_length=1, max_length=64)]


class AnalysisRequestV1(ContextRequestV1):
    task_type: Literal['application_analysis']


def parse_task_template(value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    cls=AnalysisRequestV1 if isinstance(value,dict) and value.get('task_type')=='application_analysis' else ContextRequestV1
    return cls.model_validate(value)


class TaskContextBindingV1(PlanModel):
    schema_version: Literal[1]
    request: ContextRequestV1
    build_digest: Digest | None
    applications: Annotated[tuple[TaskApplicationV1, ...], Field(max_length=8)]
    grounding: Annotated[tuple[TaskGroundingV1, ...], Field(max_length=500)]
    source_set_digest: Digest
    source_free: SourceFreeEvidenceV1 | None
    model_effect_authorized: Literal[False] = False
    execution_authorized: Literal[False] = False

    @model_validator(mode='after')
    def references(self):
        selected=set(self.request.selected_criterion_ids)
        covered=[c for a in self.applications for c in a.criterion_ids]
        if len({a.profile_id for a in self.applications})!=len(self.applications) or len(covered)!=len(set(covered)):
            raise ProductError('TASK_APPLICATION_SCOPE_INVALID')
        if self.source_free is not None:
            if self.applications or self.grounding or self.request.source_pins or self.request.required_source_ids or self.request.exact_source_ids:
                raise ProductError('TASK_SOURCE_FREE_INVALID')
        elif not self.applications or set(covered)!=selected or len(self.grounding)!=len(selected) or {g.criterion_id for g in self.grounding}!=selected:
            raise ProductError('TASK_GROUNDING_REQUIRED')
        if len({g.criterion_id for g in self.grounding})!=len(self.grounding):
            raise ProductError('TASK_GROUNDING_INVALID')
        return self


class TaskContextReviewV1(PlanModel):
    schema_version: Literal[1]
    task_id: UUIDText
    review_id: UUIDText
    binding_digest: Digest
    workspace_id: UUIDText
    review_store_id: UUIDText
    project_id: UUIDText
    baseline_digest: Digest
    baseline_approval_sequence: int
    baseline_project_sequence: int
    reviewed_at: Timestamp
    expires_at: Timestamp
    reviewer: ShortText
    reason: ShortText
    context_use_approved: Literal[True] = True
    model_effect_authorized: Literal[False] = False
    execution_authorized: Literal[False] = False


class TaskContextRevocationV1(PlanModel):
    schema_version: Literal[1]
    task_id: UUIDText
    review_id: UUIDText
    review_digest: Digest
    revoked_at: Timestamp
    reason: ShortText


def _v2_boundary(cls,value):
    if isinstance(value,dict):
        if set(value)-set(cls.model_fields):raise PlanError('UNKNOWN_FIELD')
        if type(value.get('schema_version')) is not int:raise PlanError('INVALID_INPUT')
        if value['schema_version']!=2:raise PlanError('UNSUPPORTED_VERSION')
        return _tuple_tree(value)
    return value


class ContextRequestV2(ContextRequestV1):
    schema_version: Literal[2]
    task_type: Literal['scenario_generation','application_analysis']
    task_binding_digest: Digest
    task_review_id: UUIDText
    task_review_digest: Digest
    build_digest: Digest | None

    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):return _v2_boundary(cls,value)


class ContextManifestV2(ContextManifestV1):
    schema_version: Literal[2]
    request: ContextRequestV2
    task_binding_digest: Digest
    task_review_digest: Digest

    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):return _v2_boundary(cls,value)


class AnalysisRetrievalManifestV1(ContextManifestV1):
    request: AnalysisRequestV1


class AnalysisSourceV1(PlanModel):
    document: KnowledgeDocumentV1
    baseline_source_ids: Annotated[tuple[UUIDText,...],Field(min_length=1,max_length=64)]


class TaskContextBindingV2(TaskContextBindingV1):
    """Explicit local evidence profile; no inferred application/source association."""
    schema_version: Literal[2]
    request: AnalysisRequestV1
    evidence: Annotated[tuple[AnalysisSourceV1,...],Field(min_length=1,max_length=32)]
    assessment_policy_digest: Digest

    @model_validator(mode='before')
    @classmethod
    def boundary(cls,value):return _v2_boundary(cls,value)


def parse_task_binding(value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    return (TaskContextBindingV2 if value.get('schema_version')==2 else TaskContextBindingV1).model_validate(value)


class TaskWitnessReferenceV1(PlanModel):
    schema_version: Literal[1]
    task_id: UUIDText
    task_binding_digest: Digest
    task_review_digest: Digest
    manifest_digest: Digest
    source_id: SourceKey
    document_digest: Digest
    criterion_ids: tuple[UUIDText, ...]
    selector: str
    start_byte: int
    end_byte: int
    text_digest: Digest


def parse_context_request(value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    if not isinstance(value,dict) or value.get('schema_version')!=2:
        raise ProductError('CONTEXT_TASK_BINDING_REQUIRED')
    return ContextRequestV2.model_validate(value)


def parse_context_manifest(value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    return (ContextManifestV2 if value.get('schema_version')==2 else ContextManifestV1).model_validate(value)


def retrieval_request(value: ContextRequestV2) -> ContextRequestV1:
    data=value.model_dump(mode='json',exclude={'task_binding_digest','task_review_id','task_review_digest','build_digest'})
    data['schema_version']=1
    return parse_task_template(data)
