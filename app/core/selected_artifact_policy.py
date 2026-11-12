"""Explicit API/manual fixture partition; no plan casts or execution permission."""
from __future__ import annotations

from app.artifact_contracts import ArtifactError, decode_payload, canonical_artifact_bytes
from app.selected_artifact_contracts import (
    PROFILE, SelectedApiCandidateV1, SelectedApiPackageV1, SelectedApiQualificationV1,
    SelectedApiAssessmentV1, selected_digest, parse_selected,
)
from app.selected_plan_contracts import SelectedPlanV1
from app.core.selected_plan_policy import assess_plan, validate_plan_references
from app.core.scenario_intent import resolve_design_evidence
from app.core.generation_proposal import proposal_bytes, proposal_digest


def projection(plan: SelectedPlanV1, snapshot) -> tuple[list[dict], list[dict]]:
    """Recompute the complete projection; caller-supplied edge filtering is rejected."""
    if not isinstance(plan, SelectedPlanV1):
        raise ArtifactError('INVALID_INPUT')
    if any(r.scope == 'selected' and r.handling not in ('automated','manual') for r in plan.selection.criteria):
        raise ArtifactError('INVALID_REFERENCE')
    validate_plan_references(plan, snapshot)
    evidence = resolve_design_evidence(plan.design, snapshot)
    scenarios = {s.scenario_key: s for s in evidence.proposal.scenarios}
    ids = {s.scenario_key: s.scenario_id for s in plan.scenarios}
    operations = {op.key: op for op in evidence.grounding.operations}
    rows, edges = [], []
    for key in sorted(scenarios):
        scenario = scenarios[key]
        after = []
        for predecessor in scenario.after:
            before = scenarios[predecessor]
            if scenario.evidence == 'api' and before.evidence == 'manual':
                # Only cleanup may cross the partition. Setup/read/write dependencies
                # cannot be discarded merely because a case is currently manual.
                if not any(operations[s.operation].effect == 'delete' and s.resource for s in scenario.steps):
                    raise ArtifactError('INVALID_REFERENCE')
                edges.append(dict(before=ids[predecessor], after=ids[key],
                                  reason='independent_manual_fixture_required'))
            elif before.evidence == scenario.evidence:
                after.append(ids[predecessor])
            elif scenario.evidence != 'manual':
                raise ArtifactError('INVALID_REFERENCE')
            # Manual -> API setup remains in M1. A future manual fixture must replay
            # fresh setup, never refer to the deleted concrete API resource.
        rows.append(dict(scenario_id=ids[key], criterion_id=scenario.criterion_id,
            status='api_mapped' if scenario.evidence == 'api' else 'manual_hold',
            fixture='api_instance' if scenario.evidence == 'api' else 'future_manual_instance',
            after=sorted(after), reason=None if scenario.evidence == 'api' else
                'Pending manual/UI qualification; fresh independent setup and resource required.'))
    rows.sort(key=lambda r: r['scenario_id'])
    edges.sort(key=lambda e: (e['before'], e['after']))
    return rows, edges


def qualification(plan, snapshot, review, environment_digest: str) -> SelectedApiQualificationV1:
    if not review.plan_review_effective:
        raise ArtifactError('AUTHORITY_MISMATCH')
    rows, edges = projection(plan, snapshot)
    return SelectedApiQualificationV1(schema_version=1,
        parent_plan_digest=plan.digest, selection_digest=proposal_digest(proposal_bytes(plan.selection)),
        baseline_approval_sequence=review.baseline_approval_sequence,
        plan_approval_sequence=review.plan_approval_sequence,
        environment_proposal_digest=environment_digest,
        framework_profile='playwright-1.58.2-ts-api-candidate-v1',
        authorship='deterministic_intent_compiler_v1',
        fixture_policy='fresh_per_run_api_and_separate_future_manual_v1',
        failure_policy='serial_stop_no_retry_no_implicit_cleanup_v1',
        rows=rows, partitioned_edges=edges, criterion_ids=sorted(c.criterion_id for c in snapshot.criteria))


def validate_references(package, plan, snapshot) -> None:
    cls = SelectedApiPackageV1 if isinstance(package, SelectedApiPackageV1) else SelectedApiCandidateV1
    package = cls.model_validate(package)
    if not isinstance(plan, SelectedPlanV1):
        raise ArtifactError('AUTHORITY_MISMATCH')
    validate_plan_references(plan, snapshot)
    q, m = package.qualification, package.manifest
    if ((m.project_id, m.baseline_digest, m.plan_digest) != (plan.project_id, plan.baseline_digest, plan.digest)
            or q.selection_digest != proposal_digest(proposal_bytes(plan.selection))
            or q.baseline_approval_sequence != plan.selection.baseline_approval_sequence
            or tuple(q.criterion_ids) != tuple(sorted(c.criterion_id for c in snapshot.criteria))):
        raise ArtifactError('AUTHORITY_MISMATCH')
    rows, edges = projection(plan, snapshot)
    if ([r.model_dump(mode='json') for r in q.rows] != rows
            or [e.model_dump(mode='json') for e in q.partitioned_edges] != edges):
        raise ArtifactError('INVALID_REFERENCE')
    by_id = {s.scenario_id: s for s in plan.scenarios}
    api = {r.scenario_id for r in q.rows if r.status == 'api_mapped'}
    dispositions = {d.scenario_id: d for d in m.scenario_dispositions}
    if dispositions.keys() != by_id.keys() or not api:
        raise ArtifactError('INVALID_REFERENCE')
    mapped = set()
    for test in m.tests:
        if (test.scenario_id not in api or test.scenario_id in mapped or len(test.configuration_keys) != 1
                or any(a.criterion_id != by_id[test.scenario_id].criterion_id for a in test.assertions)):
            raise ArtifactError('INVALID_REFERENCE')
        mapped.add(test.scenario_id)
    if mapped != api:
        raise ArtifactError('INVALID_REFERENCE')
    for identity, d in dispositions.items():
        if identity in api:
            if d.status != 'mapped' or d.reason is not None:
                raise ArtifactError('INVALID_REFERENCE')
        elif d.status != 'unbuilt' or not d.reason or not d.reason.strip():
            raise ArtifactError('INVALID_REFERENCE')
    if {key for t in m.tests for key in t.configuration_keys} != {c.configuration_key for c in m.configurations}:
        raise ArtifactError('INVALID_REFERENCE')
    env = next((p for p in package.payloads if p.path == 'data/environment.proposed.json'), None)
    if env is None or proposal_digest(decode_payload(env.content_base64)) != q.environment_proposal_digest:
        raise ArtifactError('INTEGRITY_ERROR')
    # This narrow first profile admits only exact deterministic compiler output.
    # It does not infer assertion fidelity from arbitrary declaration byte ranges.
    from app.core.selected_api_compiler import compile_artifact
    expected = compile_artifact(plan, snapshot, decode_payload(env.content_base64))
    if canonical_artifact_bytes(expected) != canonical_artifact_bytes(package.artifact):
        raise ArtifactError('INTEGRITY_ERROR')


def prepare_selected(baseline, reviews, raw, plan):
    from app.core.package_review_service import assess_plan_review
    observation = baseline.inspect(plan.project_id, plan.baseline_digest)
    package = freeze_selected(raw, plan, observation.snapshot)
    parent = assess_plan_review(reviews, baseline, plan.digest)
    q = package.qualification
    if (not parent.plan_review_effective or q.baseline_approval_sequence != parent.baseline_approval_sequence
            or q.plan_approval_sequence != parent.plan_approval_sequence):
        raise ArtifactError('AUTHORITY_MISMATCH')
    return package, assess_selected(package, plan, observation)


def freeze_selected(raw, plan, snapshot):
    candidate = parse_selected(raw, frozen=False)
    validate_references(candidate, plan, snapshot)
    return SelectedApiPackageV1.model_validate(dict(**candidate.model_dump(mode='python'),
        digest=selected_digest(candidate.qualification, candidate.artifact)))


def package_review(view, stored, observation):
    from app.core.package_review_service import _plan_review, _status
    from app.selected_plan_contracts import parse_plan
    from app.selected_artifact_contracts import SelectedApiReviewV1
    package = parse_selected(stored.canonical_content)
    parent = view.subject('plan', stored.subject.plan_digest)
    plan = parse_plan(parent.canonical_content)
    parent_review = _plan_review(view, parent, observation)
    structural = assess_selected(package, plan, observation)
    q = package.qualification
    d = view.latest('package', package.digest)
    approved = d is not None and d.decision == 'approve'
    blockers = set(parent_review.blockers)
    if structural.disposition != 'ready_for_review_design':
        blockers.add('PACKAGE_STRUCTURALLY_BLOCKED')
    if not approved:
        blockers.add('PACKAGE_NOT_APPROVED')
    if q.plan_approval_sequence != parent_review.plan_approval_sequence:
        blockers.add('PARENT_PLAN_APPROVAL_CHANGED')
    if q.baseline_approval_sequence != observation.review.decision_sequence:
        blockers.add('BASELINE_APPROVAL_CHANGED')
    if approved and (d.baseline_approval_sequence != q.baseline_approval_sequence
                     or d.parent_plan_approval_sequence != q.plan_approval_sequence):
        blockers.add('PARENT_PLAN_APPROVAL_CHANGED')
    return SelectedApiReviewV1(schema_version=1, policy_version='m2r-selected-api-v1',
        subject=stored.subject, store_id=view.metadata.store_id, review_sequence=view.sequence,
        raw_status=_status(d), latest_decision_sequence=d.sequence if d else None,
        baseline_review=observation.review,
        baseline_approval_sequence=d.baseline_approval_sequence if approved else None,
        parent_plan_approval_sequence=d.parent_plan_approval_sequence if approved else None,
        plan_review=parent_review, artifact_assessment=structural, blockers=tuple(sorted(blockers)),
        plan_review_effective=parent_review.plan_review_effective, package_review_effective=not blockers,
        disposition='blocked' if blockers else 'reviewed_for_later_validation')


def assess_selected(package, plan, observation):
    validate_references(package, plan, observation.snapshot)
    structural = assess_plan(plan, observation)
    rows = package.qualification.rows
    return SelectedApiAssessmentV1(schema_version=1, policy_version='m2-selected-api-v1',
        project_id=plan.project_id, baseline_digest=plan.baseline_digest, plan_digest=plan.digest,
        package_digest=package.digest, plan_assessment=structural,
        scenario_count=len(rows), mapped_scenario_count=sum(r.status == 'api_mapped' for r in rows),
        manual_hold_scenario_count=sum(r.status == 'manual_hold' for r in rows),
        total_criteria=structural.total_criteria, selected_criteria=structural.selected_criteria,
        automated_criteria=structural.automated_criteria, manual_criteria=structural.manual_criteria,
        unselected_criteria=structural.unselected_criteria,
        test_count=len(package.manifest.tests), file_count=len(package.manifest.files),
        issues=() if structural.disposition == 'ready_for_selected_review' else ('PLAN_BLOCKED',),
        disposition='ready_for_review_design' if structural.disposition == 'ready_for_selected_review' else 'blocked')
