"""Additive selected-design profile; frozen M0/M1/M2 contracts stay unchanged."""
from typing import Annotated, Literal
from pydantic import Field, field_validator, model_validator
from app.baseline_contracts import Digest, UUIDText, Version, Sequence, EffectiveReviewV1
from app.plan_contracts import (
    PlanModel, PlanError, NonblankText, ScenarioPlanDraftV1, ScenarioPlanV1,
    bounded_json, parse_plan as legacy_parse_plan, parse_plan_draft as legacy_parse_draft,
)
from app.review_contracts import ReviewModel, ReviewSubjectV1, PositiveSequence, StoredReviewSubjectV1, ReviewError
from app.plan_contracts import canonical_plan_bytes


class CriterionSelectionV1(PlanModel):
    criterion_id: UUIDText
    scope: Literal['selected', 'unselected']
    handling: Literal['automated', 'manual', 'deferred', 'unsupported']
    rationale: NonblankText

    @model_validator(mode='after')
    def explicit_exclusion(self):
        if not self.rationale.strip() or self.scope == 'unselected' and self.handling != 'deferred':
            raise PlanError('DISPOSITION_CONFLICT')
        return self


class PlanSelectionV1(PlanModel):
    schema_version: Version
    project_id: UUIDText
    baseline_digest: Digest
    baseline_approval_sequence: Annotated[Sequence, Field(ge=1)]
    source_revision_digest: Digest
    criteria: Annotated[tuple[CriterionSelectionV1, ...], Field(min_length=1, max_length=500)]

    @model_validator(mode='after')
    def exact_inventory(self):
        ids = [c.criterion_id for c in self.criteria]
        if len(ids) != len(set(ids)):
            raise PlanError('DUPLICATE_ID')
        if ids != sorted(ids):
            raise PlanError('INVALID_INPUT')
        return self


class SelectedPlanDraftV1(ScenarioPlanDraftV1):
    review_profile: Literal['selected_design_v1']
    selection: PlanSelectionV1
    design: dict

    @field_validator('design')
    @classmethod
    def typed_design(cls, value):
        if value.get('evidence_profile') == 'intent_dependencies_v2':
            from app.core.scenario_intent import IntentDependencyEvidenceV2
            return IntentDependencyEvidenceV2.model_validate(value).model_dump(mode='json')
        if value.get('evidence_profile') == 'intent_binding_v1':
            from app.core.scenario_intent import IntentDesignEvidenceV1
            return IntentDesignEvidenceV1.model_validate(value).model_dump(mode='json')
        from app.core.scenario_design import StructuredDesignEvidenceV1
        return StructuredDesignEvidenceV1.model_validate(value).model_dump(mode='json')


class SelectedPlanV1(SelectedPlanDraftV1, ScenarioPlanV1):
    pass


def parse_plan(raw):
    value = bounded_json(raw)
    if isinstance(value, dict) and value.get('review_profile') == 'selected_design_v1':
        return SelectedPlanV1.model_validate(value)
    return legacy_parse_plan(raw)


def parse_plan_draft(raw):
    value = bounded_json(raw)
    if isinstance(value, dict) and value.get('review_profile') == 'selected_design_v1':
        return SelectedPlanDraftV1.model_validate(value)
    return legacy_parse_draft(raw)


class SelectedStoredSubjectV1(StoredReviewSubjectV1):
    @model_validator(mode='after')
    def content_identity(self):
        if self.subject.kind != 'plan':raise ReviewError('SUBJECT_CONFLICT')
        value=parse_plan(self.canonical_content);s=self.subject
        if (not isinstance(value,SelectedPlanV1)
                or (value.project_id,value.baseline_digest,value.digest)!=(s.project_id,s.baseline_digest,s.subject_digest)
                or s.plan_digest!=value.digest or canonical_plan_bytes(value)!=self.canonical_content):
            raise ReviewError('SUBJECT_CONFLICT')
        return self


class SelectedPlanAssessmentV1(PlanModel):
    schema_version: Version
    policy_version: Literal['m1-selected-design-v1']
    project_id: UUIDText
    baseline_digest: Digest
    plan_digest: Digest
    selection_digest: Digest
    disposition: Literal['ready_for_selected_review', 'blocked']
    total_criteria: Sequence
    selected_criteria: Sequence
    unselected_criteria: Sequence
    automated_criteria: Sequence
    manual_criteria: Sequence
    deferred_criteria: Sequence
    unsupported_criteria: Sequence
    findings: tuple[dict[str, str], ...]
    plan_approved: Literal[False] = False
    execution_authorized: Literal[False] = False

    @field_validator('plan_approved','execution_authorized',mode='before')
    @classmethod
    def no_authority(cls,value):
        if value is not False:raise PlanError('INVALID_INPUT')
        return False

    @model_validator(mode='after')
    def accounting(self):
        if (self.total_criteria != self.selected_criteria + self.unselected_criteria
                or self.total_criteria != self.automated_criteria + self.manual_criteria + self.deferred_criteria + self.unsupported_criteria
                or (self.disposition == 'ready_for_selected_review') != (not self.findings)):
            raise PlanError('INVALID_INPUT')
        return self


class SelectedPlanReviewV1(ReviewModel):
    schema_version: Version
    policy_version: Literal['m2r-selected-design-v1']
    # Use the exact existing subject/review types, without changing their V1 models.
    subject: ReviewSubjectV1
    store_id: UUIDText
    review_sequence: Sequence
    raw_status: Literal['pending', 'approved', 'rejected', 'revoked']
    latest_decision_sequence: PositiveSequence | None
    baseline_review: EffectiveReviewV1
    baseline_approval_sequence: PositiveSequence | None
    plan_approval_sequence: PositiveSequence | None
    plan_assessment: SelectedPlanAssessmentV1
    blockers: tuple[str, ...]
    plan_review_effective: bool
    disposition: Literal['reviewed_for_selected_design', 'blocked']
    closure_status: Literal['unverified'] = 'unverified'
    execution_authorized: Literal[False] = False

    @field_validator('execution_authorized',mode='before')
    @classmethod
    def no_execution(cls,value):
        if value is not False:raise ReviewError('INVALID_INPUT')
        return False

    @model_validator(mode='after')
    def consistency(self):
        p, s, b = self.plan_assessment, self.subject, self.baseline_review
        if (s.kind != 'plan' or (s.project_id,s.baseline_digest,s.subject_digest) != (p.project_id,p.baseline_digest,p.plan_digest)
                or (b.project_id,b.subject_digest) != (s.project_id,s.baseline_digest)
                or self.blockers != tuple(sorted(set(self.blockers)))
                or self.plan_review_effective != (not self.blockers)
                or (self.disposition == 'reviewed_for_selected_design') != self.plan_review_effective
                or (self.raw_status == 'pending') != (self.latest_decision_sequence is None)
                or self.plan_approval_sequence != (self.latest_decision_sequence if self.raw_status == 'approved' else None)
                or (self.baseline_approval_sequence is not None) != (self.raw_status == 'approved')
                or self.latest_decision_sequence is not None and self.latest_decision_sequence > self.review_sequence):
            from app.review_contracts import ReviewError
            raise ReviewError('INVALID_INPUT')
        if self.plan_review_effective and (self.raw_status != 'approved' or b.status != 'approved'
                or b.active_digest != s.baseline_digest or self.baseline_approval_sequence != b.decision_sequence
                or p.disposition != 'ready_for_selected_review'):
            from app.review_contracts import ReviewError
            raise ReviewError('INVALID_INPUT')
        return self
