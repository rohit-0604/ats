"""Dispatch explicit selected-design plans without weakening frozen full-plan policy."""
from collections import Counter
from app.plan_contracts import (
    PlanError, ScenarioPlanDraftV1, ScenarioPlanV1, plan_digest,
)
from app.selected_plan_contracts import (
    SelectedPlanDraftV1, SelectedPlanV1, SelectedPlanAssessmentV1, SelectedPlanReviewV1,
    parse_plan, parse_plan_draft,
)
from app.core import plan_policy as legacy
from app.core.generation_proposal import proposal_bytes, proposal_digest


def validate_plan_references(plan, snapshot):
    if not isinstance(plan,SelectedPlanDraftV1):return legacy.validate_plan_references(plan,snapshot)
    plan=type(plan).model_validate(plan)
    from app.core.scenario_design import validate_grounding
    from app.core.scenario_intent import resolve_design_evidence, _render_resolved_design_evidence
    evidence=resolve_design_evidence(plan.design,snapshot)
    g=validate_grounding(evidence.grounding,snapshot)
    if (plan.project_id,plan.baseline_digest,plan.selection)!=(snapshot.project_id,snapshot.digest,g.selection):
        raise PlanError('AUTHORITY_MISMATCH')
    # Reuse every frozen referential/disposition rule on the exact full inventory.
    plain=ScenarioPlanDraftV1.model_validate(plan.model_dump(mode='json',exclude={'review_profile','selection','design','digest'}))
    legacy.validate_plan_references(plain,snapshot)
    if (sorted([s.model_dump(mode='json') for s in plan.scenarios],key=lambda s:s['scenario_id']) != sorted(_render_resolved_design_evidence(plan.design,evidence),key=lambda s:s['scenario_id'])
            or sorted(plan.dispositions,key=lambda d:d.criterion_id) != sorted(evidence.proposal.dispositions,key=lambda d:d.criterion_id)):
        raise PlanError('INVALID_REFERENCE')
    dispositions={d.criterion_id:d for d in plan.dispositions}
    for row in plan.selection.criteria:
        expected='planned' if row.scope=='selected' and row.handling in ('automated','manual') else (
            'unsupported' if row.handling=='unsupported' else 'unplanned')
        if dispositions[row.criterion_id].status!=expected:raise PlanError('DISPOSITION_CONFLICT')


def assess_plan(plan, inspection):
    if not isinstance(plan,SelectedPlanV1):return legacy.assess_plan(plan,inspection)
    plan=SelectedPlanV1.model_validate(plan);observation=legacy.validate_inspection(inspection)
    validate_plan_references(plan,observation.snapshot)
    # The selected policy reuses the complete frozen observation-coherence checks;
    # only its unplanned-criterion eligibility rule is intentionally different.
    plain=ScenarioPlanDraftV1.model_validate(plan.model_dump(mode='json',exclude={'review_profile','selection','design','digest'}))
    legacy.assess_plan(legacy.freeze_plan(plain,observation.snapshot),observation)
    from app.core.scenario_design import assess_structured_design
    from app.core.scenario_intent import resolve_design_evidence
    evidence=resolve_design_evidence(plan.design,observation.snapshot)
    findings=assess_structured_design(evidence.proposal,observation.snapshot,evidence.grounding)['findings']
    review=observation.review
    if review.status!='approved' or review.active_digest!=plan.baseline_digest:
        findings.append(dict(code='BASELINE_NOT_ACTIVE',scenario_key='',detail=''))
    if review.decision_sequence!=plan.selection.baseline_approval_sequence:
        findings.append(dict(code='SELECTION_BASELINE_APPROVAL_CHANGED',scenario_key='',detail=''))
    if any(r.scope=='selected' and r.handling=='deferred' for r in plan.selection.criteria):
        findings.append(dict(code='SELECTED_CRITERION_DEFERRED',scenario_key='',detail=''))
    counts=Counter(r.handling for r in plan.selection.criteria)
    return SelectedPlanAssessmentV1(schema_version=1,policy_version='m1-selected-design-v1',
        project_id=plan.project_id,baseline_digest=plan.baseline_digest,plan_digest=plan.digest,
        selection_digest=proposal_digest(proposal_bytes(plan.selection)),
        disposition='blocked' if findings else 'ready_for_selected_review',
        total_criteria=len(plan.selection.criteria),selected_criteria=sum(r.scope=='selected' for r in plan.selection.criteria),
        unselected_criteria=sum(r.scope=='unselected' for r in plan.selection.criteria),
        automated_criteria=counts['automated'],manual_criteria=counts['manual'],
        deferred_criteria=counts['deferred'],unsupported_criteria=counts['unsupported'],findings=findings)


def prepare_plan(store,draft):
    if not isinstance(draft,SelectedPlanDraftV1):
        from app.core.plan_service import prepare_plan as prepare_legacy
        return prepare_legacy(store,draft)
    draft=SelectedPlanDraftV1.model_validate(draft)
    observation=legacy.validate_inspection(store.inspect(draft.project_id,draft.baseline_digest))
    validate_plan_references(draft,observation.snapshot)
    plan=SelectedPlanV1.model_validate(dict(**draft.model_dump(mode='json'),digest=plan_digest(draft)))
    return plan,assess_plan(plan,observation)


def plan_review(view,stored,observation):
    plan=parse_plan(stored.canonical_content);structural=assess_plan(plan,observation)
    d=view.latest('plan',plan.digest);approved=d is not None and d.decision=='approve'
    active=observation.review.status=='approved' and observation.review.active_digest==plan.baseline_digest
    blockers=set()
    if not active:blockers.add('BASELINE_NOT_ACTIVE')
    if structural.disposition!='ready_for_selected_review':blockers.add('PLAN_STRUCTURALLY_BLOCKED')
    if not approved:blockers.add('PLAN_NOT_APPROVED')
    if approved and d.baseline_approval_sequence!=observation.review.decision_sequence:blockers.add('BASELINE_APPROVAL_CHANGED')
    if not selection_is_current(view,plan):blockers.add('SELECTION_CHANGED')
    return SelectedPlanReviewV1(schema_version=1,policy_version='m2r-selected-design-v1',subject=stored.subject,
        store_id=view.metadata.store_id,review_sequence=view.sequence,
        raw_status={'approve':'approved','reject':'rejected','revoke':'revoked'}[d.decision] if d else 'pending',
        latest_decision_sequence=d.sequence if d else None,baseline_review=observation.review,
        baseline_approval_sequence=d.baseline_approval_sequence if approved else None,
        plan_approval_sequence=d.sequence if approved else None,plan_assessment=structural,
        blockers=tuple(sorted(blockers)),plan_review_effective=not blockers,
        disposition='blocked' if blockers else 'reviewed_for_selected_design')


def selection_is_current(view,plan):
    """A new selection proposal revokes eligibility, never grants approval.

    Public store snapshots preserve immutable insertion order. Re-registration is
    idempotent and cannot move an old selection back to the head.
    """
    for stored in reversed(tuple(view.subjects.values())):
        if stored.subject.kind=='plan' and stored.subject.baseline_digest==plan.baseline_digest:
            candidate=parse_plan(stored.canonical_content)
            if isinstance(candidate,SelectedPlanV1):return candidate.digest==plan.digest
    return False
