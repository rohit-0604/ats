"""Additive selected API package envelope; V1 artifact and review bytes stay intact."""
from __future__ import annotations

import hashlib
import json
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from app.baseline_contracts import MAX_INPUT, Digest, Sequence, UUIDText, Version, EffectiveReviewV1
from app.plan_contracts import PlanModel, PlanError
from app.artifact_contracts import (
    ArtifactError, ArtifactPackageV1, canonical_artifact_bytes as legacy_bytes,
    parse_artifact_package as legacy_parse,
)
from app.selected_plan_contracts import SelectedPlanAssessmentV1, SelectedPlanReviewV1
from app.review_contracts import StoredReviewSubjectV1, ReviewError, ReviewSubjectV1

PROFILE = 'selected_api_package_v1'
PositiveSequence = Annotated[Sequence, Field(ge=1)]


def encoded(value: object) -> bytes:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode='json')
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')


class ProjectionRowV1(PlanModel):
    scenario_id: UUIDText
    criterion_id: UUIDText
    status: Literal['api_mapped', 'manual_hold']
    fixture: Literal['api_instance', 'future_manual_instance']
    after: Annotated[tuple[UUIDText, ...], Field(max_length=32)]
    reason: str | None


class PartitionEdgeV1(PlanModel):
    before: UUIDText
    after: UUIDText
    reason: Literal['independent_manual_fixture_required']


class SelectedApiQualificationV1(PlanModel):
    schema_version: Version
    parent_plan_digest: Digest
    selection_digest: Digest
    baseline_approval_sequence: PositiveSequence
    plan_approval_sequence: PositiveSequence
    environment_proposal_digest: Digest
    framework_profile: Literal['playwright-1.58.2-ts-api-candidate-v1']
    authorship: Literal['deterministic_intent_compiler_v1']
    fixture_policy: Literal['fresh_per_run_api_and_separate_future_manual_v1']
    failure_policy: Literal['serial_stop_no_retry_no_implicit_cleanup_v1']
    rows: Annotated[tuple[ProjectionRowV1, ...], Field(min_length=1, max_length=100)]
    partitioned_edges: Annotated[tuple[PartitionEdgeV1, ...], Field(max_length=100)]
    criterion_ids: Annotated[tuple[UUIDText, ...], Field(min_length=1, max_length=500)]
    execution_authorized: Literal[False] = False

    @field_validator('execution_authorized', mode='before')
    @classmethod
    def no_authority(cls, value):
        if value is not False:
            raise ArtifactError('INVALID_INPUT')
        return value


class EnvelopeModel(BaseModel):
    model_config = ConfigDict(frozen=True, strict=True, extra='forbid', revalidate_instances='always')

    @model_validator(mode='wrap')
    @classmethod
    def safe_validation(cls, value, handler):
        try:
            return handler(value)
        except (ValidationError, PlanError):
            raise ArtifactError('INVALID_INPUT') from None

    def model_copy(self, *, update=None, deep=False):
        return type(self).model_validate(dict(self.model_dump(mode='python'), **(update or {})))


def selected_digest(qualification: SelectedApiQualificationV1, artifact: ArtifactPackageV1) -> str:
    # V1 manifest digest already binds all exact file bytes, mappings and paths.
    body = dict(profile=PROFILE, qualification=qualification.model_dump(mode='json'), artifact_digest=artifact.digest)
    return 'sha256:' + hashlib.sha256(encoded(body)).hexdigest()


class SelectedApiCandidateV1(EnvelopeModel):
    schema_version: Version
    profile: Literal['selected_api_package_v1']
    qualification: SelectedApiQualificationV1
    artifact: ArtifactPackageV1

    @property
    def manifest(self):
        return self.artifact.manifest

    @property
    def payloads(self):
        return self.artifact.payloads

    @model_validator(mode='after')
    def parent(self):
        if self.manifest.plan_digest != self.qualification.parent_plan_digest:
            raise ArtifactError('AUTHORITY_MISMATCH')
        if len(encoded(self)) > MAX_INPUT:
            raise ArtifactError('LIMIT_EXCEEDED')
        return self


class SelectedApiPackageV1(SelectedApiCandidateV1):
    digest: Digest

    @model_validator(mode='after')
    def identity(self):
        if self.digest != selected_digest(self.qualification, self.artifact):
            raise ArtifactError('INTEGRITY_ERROR')
        return self


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ArtifactError('INVALID_INPUT')
        result[key] = value
    return result


def _constant(_):
    raise ArtifactError('INVALID_INPUT')


def _document(raw: bytes) -> dict:
    """Bound outer JSON before allocation; inner payload limits remain V1's."""
    if type(raw) is not bytes or len(raw) > MAX_INPUT:
        raise ArtifactError('LIMIT_EXCEEDED' if type(raw) is bytes else 'INVALID_INPUT')
    try:
        text = raw.decode('utf-8')
        depth, quoted, escaped = 0, False, False
        for char in text:
            if quoted:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in '[{':
                depth += 1
                if depth > 32:
                    raise ArtifactError('LIMIT_EXCEEDED')
            elif char in ']}':
                depth -= 1
        value = json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant)
        if type(value) is not dict:
            raise ArtifactError('INVALID_INPUT')
        return value
    except (UnicodeError, ValueError, RecursionError):
        raise ArtifactError('INVALID_INPUT') from None


def parse_selected(raw: bytes, *, frozen: bool = True):
    value = _document(raw)
    cls = SelectedApiPackageV1 if frozen else SelectedApiCandidateV1
    if set(value) != set(cls.model_fields):
        raise ArtifactError('UNKNOWN_FIELD')
    # The original parser owns all base64, path, inventory, ID and byte bounds.
    value['artifact'] = legacy_parse(encoded(value['artifact']))
    return cls.model_validate(value)


def is_selected(raw: bytes) -> bool:
    return _document(raw).get('profile') == PROFILE


def parse_package(raw: bytes):
    return parse_selected(raw) if is_selected(raw) else legacy_parse(raw)


def canonical_package_bytes(value) -> bytes:
    if not isinstance(value, SelectedApiCandidateV1):
        return legacy_bytes(value)
    cls = SelectedApiPackageV1 if isinstance(value, SelectedApiPackageV1) else SelectedApiCandidateV1
    checked = cls.model_validate(value)
    data = checked.model_dump(mode='json')
    data['artifact'] = json.loads(legacy_bytes(checked.artifact))
    return encoded(data)


class SelectedApiStoredSubjectV1(StoredReviewSubjectV1):
    @model_validator(mode='after')
    def content_identity(self):
        s = self.subject
        value = parse_selected(self.canonical_content)
        if (s.kind != 'package' or
                (s.project_id, s.baseline_digest, s.plan_digest, s.subject_digest) !=
                (value.manifest.project_id, value.manifest.baseline_digest, value.manifest.plan_digest, value.digest)
                or canonical_package_bytes(value) != self.canonical_content):
            raise ReviewError('SUBJECT_CONFLICT')
        return self


class SelectedApiAssessmentV1(PlanModel):
    schema_version: Version
    policy_version: Literal['m2-selected-api-v1']
    project_id: UUIDText
    baseline_digest: Digest
    plan_digest: Digest
    package_digest: Digest
    plan_assessment: SelectedPlanAssessmentV1
    scenario_count: Sequence
    mapped_scenario_count: Sequence
    manual_hold_scenario_count: Sequence
    total_criteria: Sequence
    selected_criteria: Sequence
    automated_criteria: Sequence
    manual_criteria: Sequence
    unselected_criteria: Sequence
    test_count: Sequence
    file_count: Sequence
    issues: tuple[str, ...]
    disposition: Literal['ready_for_review_design', 'blocked']
    closure_status: Literal['unverified'] = 'unverified'
    execution_authorized: Literal[False] = False

    @field_validator('execution_authorized', mode='before')
    @classmethod
    def no_authority(cls, value):
        if value is not False:
            raise ArtifactError('INVALID_INPUT')
        return value

    @model_validator(mode='after')
    def accounting(self):
        p = self.plan_assessment
        if (self.scenario_count != self.mapped_scenario_count + self.manual_hold_scenario_count
                or self.total_criteria != self.selected_criteria + self.unselected_criteria
                or self.selected_criteria != self.automated_criteria + self.manual_criteria
                or self.test_count != self.mapped_scenario_count or not self.test_count or not self.file_count
                or (self.total_criteria,self.selected_criteria,self.automated_criteria,self.manual_criteria,self.unselected_criteria) !=
                   (p.total_criteria,p.selected_criteria,p.automated_criteria,p.manual_criteria,p.unselected_criteria)
                or (self.project_id,self.baseline_digest,self.plan_digest) != (p.project_id,p.baseline_digest,p.plan_digest)
                or self.issues != tuple(sorted(set(self.issues)))
                or (self.disposition == 'ready_for_review_design') != (not self.issues)
                or not self.issues and p.disposition != 'ready_for_selected_review'):
            raise ArtifactError('INVALID_INPUT')
        return self


class SelectedApiReviewV1(PlanModel):
    schema_version: Version
    policy_version: Literal['m2r-selected-api-v1']
    subject: ReviewSubjectV1
    store_id: UUIDText
    review_sequence: Sequence
    raw_status: Literal['pending', 'approved', 'rejected', 'revoked']
    latest_decision_sequence: PositiveSequence | None
    baseline_review: EffectiveReviewV1
    baseline_approval_sequence: PositiveSequence | None
    parent_plan_approval_sequence: PositiveSequence | None
    plan_review: SelectedPlanReviewV1
    artifact_assessment: SelectedApiAssessmentV1
    blockers: tuple[str, ...]
    plan_review_effective: bool
    package_review_effective: bool
    disposition: Literal['blocked', 'reviewed_for_later_validation']
    closure_status: Literal['unverified'] = 'unverified'
    execution_authorized: Literal[False] = False

    @field_validator('execution_authorized', mode='before')
    @classmethod
    def no_authority(cls, value):
        if value is not False:
            raise ReviewError('INVALID_INPUT')
        return value

    @model_validator(mode='after')
    def consistency(self):
        p, a, s = self.plan_review, self.artifact_assessment, self.subject
        if (s.kind != 'package' or (s.project_id,s.baseline_digest,s.plan_digest,s.subject_digest) !=
                (a.project_id,a.baseline_digest,a.plan_digest,a.package_digest)
                or (p.subject.project_id,p.subject.baseline_digest,p.subject.subject_digest) !=
                   (s.project_id,s.baseline_digest,s.plan_digest)
                or self.baseline_review != p.baseline_review or a.plan_assessment != p.plan_assessment
                or (self.raw_status == 'pending') != (self.latest_decision_sequence is None)
                or self.latest_decision_sequence is not None and self.latest_decision_sequence > self.review_sequence
                or (self.raw_status == 'approved') != (self.baseline_approval_sequence is not None and self.parent_plan_approval_sequence is not None)
                or self.package_review_effective != (not self.blockers)
                or (self.disposition == 'reviewed_for_later_validation') != self.package_review_effective
                or self.plan_review_effective != self.plan_review.plan_review_effective
                or self.package_review_effective and (not self.plan_review_effective or self.raw_status != 'approved'
                    or self.baseline_approval_sequence != p.baseline_approval_sequence
                    or self.parent_plan_approval_sequence != p.plan_approval_sequence
                    or a.disposition != 'ready_for_review_design')
                or self.blockers != tuple(sorted(set(self.blockers)))):
            raise ReviewError('INVALID_INPUT')
        return self
