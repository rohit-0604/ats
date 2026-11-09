"""Pure application/journey inspection. No crawler, session resolver or authority."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from app.baseline_contracts import BaselineSnapshotV1, canonical_bytes, validate_model
from app.core.product_workspace import byte_digest
from app.product_contracts import ApplicationOnboardingV1, ProductError


def _distinct(values):
    if len(values) != len(set(values)):
        raise ProductError('ONBOARDING_DUPLICATE_ID')


def _origin(raw: str, production: bool) -> None:
    try:
        url = urlsplit(raw)
        host = url.hostname or ''
        if (url.scheme not in ('http', 'https') or not host or url.username is not None
                or url.password is not None or url.path or url.query or url.fragment
                or production and url.scheme != 'https'
                or url.port is not None and not 1 <= url.port <= 65535
                or not re.fullmatch(r'[a-z0-9]+(?:[.-][a-z0-9]+)*', host)
                or raw != f'{url.scheme}://{host}' + (f':{url.port}' if url.port is not None else '')):
            raise ValueError()
    except ValueError:
        raise ProductError('ONBOARDING_ORIGIN_INVALID') from None


def inspect_application(value: dict, baseline: BaselineSnapshotV1, *, baseline_active: bool) -> dict:
    """Validate declared scope and dependency closure without treating input as approval.

    GET and a declared observation action are necessary planning checks, never proof
    of a safe endpoint. Actual browser/network enforcement remains unqualified.
    """
    item = validate_model(ApplicationOnboardingV1, value)
    if (item.project_id, item.baseline_digest) != (baseline.project_id, baseline.digest):
        raise ProductError('ONBOARDING_SUBJECT_MISMATCH')
    targets = {t.target_ref: t for t in item.targets}
    actors = {a.actor_ref: a for a in item.actors}
    journeys = {j.journey_id: j for j in item.journeys}
    _distinct([t.target_ref for t in item.targets]); _distinct([t.origin for t in item.targets])
    _distinct([a.actor_ref for a in item.actors]); _distinct([j.journey_id for j in item.journeys])
    _distinct([a.identity_ref for a in item.actors if a.identity_ref is not None])
    _distinct([a.session_ref for a in item.actors if a.session_ref is not None])
    _distinct(item.selected_journey_ids)
    for target in item.targets:
        _origin(target.origin, item.environment_kind == 'production')
    criteria = {c.criterion_id: c for c in baseline.criteria}
    requirements = {r.requirement_id: r for r in baseline.requirements}
    for journey in item.journeys:
        _distinct(journey.criterion_ids); _distinct(journey.predecessor_ids)
        _distinct([s.step_id for s in journey.steps])
        if not set(journey.criterion_ids) <= criteria.keys() or not set(journey.predecessor_ids) <= journeys.keys():
            raise ProductError('ONBOARDING_REFERENCE_INVALID')
        if item.mode != 'design' and not journey.steps:
            raise ProductError('ONBOARDING_STEPS_REQUIRED')
        for step in journey.steps:
            if step.actor_ref not in actors or step.target_ref not in targets:
                raise ProductError('ONBOARDING_REFERENCE_INVALID')
            path = step.path_template
            plain = re.sub(r'\{[a-z][a-z0-9_]*\}', 'resource', path)
            if (not re.fullmatch(r'/[A-Za-z0-9/_~.-]*', plain) or '//' in plain
                    or any(s in ('.', '..') for s in plain.split('/'))):
                raise ProductError('ONBOARDING_ROUTE_INVALID')
            methods = {'navigate': ('GET',), 'observe': ('GET',), 'authenticate': ('POST',),
                       'create': ('POST',), 'update': ('PUT', 'PATCH'), 'delete': ('DELETE',)}
            if (step.method not in methods[step.action] or step.phase == 'exploration'
                    and step.action not in ('navigate', 'observe')):
                raise ProductError('ONBOARDING_EXPLORATION_MUTATION_DENIED')
    if not set(item.selected_journey_ids) <= journeys.keys():
        raise ProductError('ONBOARDING_REFERENCE_INVALID')
    # Validate the entire dependency graph, then select only explicit predecessor closure.
    complete = set(); visiting = set(); ordered = []
    def visit(key, result):
        if key in visiting:
            raise ProductError('ONBOARDING_DEPENDENCY_CYCLE')
        if key in complete:
            return
        visiting.add(key)
        for predecessor in journeys[key].predecessor_ids:
            visit(predecessor, result)
        visiting.remove(key); complete.add(key); result.append(key)
    for key in journeys:
        visit(key, [])
    complete.clear()
    for key in item.selected_journey_ids:
        visit(key, ordered)
    selected = [journeys[key] for key in ordered]
    selected_criteria = {c for journey in selected for c in journey.criterion_ids}
    selected_requirements = {criteria[c].requirement_id for c in selected_criteria}
    needed = set(); states = {}
    for key in selected_requirements:
        stack = [(key, False)]
        while stack:
            current, leaving = stack.pop()
            if leaving:
                states[current] = 2
            elif states.get(current) == 1:
                raise ProductError('ONBOARDING_REQUIREMENT_CYCLE')
            elif states.get(current) != 2:
                states[current] = 1
                parents = requirements[current].dependency_ids
                needed.update(parents)
                stack.append((current, True))
                stack.extend((parent, False) for parent in parents)
    missing = sorted(needed - selected_requirements)
    steps = [s for journey in selected for s in journey.steps]
    _distinct([s.step_id for s in steps])
    resources = sorted({name for s in steps for name in re.findall(r'\{([a-z][a-z0-9_]*)\}', s.path_template)})
    mutations = [s.step_id for s in steps if s.action not in ('navigate', 'observe')]
    blockers = [] if baseline_active else ['BASELINE_REVIEW_REQUIRED']
    if missing: blockers.append('REQUIREMENT_PREDECESSOR_MISSING')
    if any(criteria[c].clarity != 'specified' for c in selected_criteria): blockers.append('CRITERIA_UNRESOLVED')
    if item.mode != 'design':
        blockers.extend(('TARGET_SCOPE_APPROVAL_REQUIRED', 'WORKER_UNQUALIFIED', 'NETWORK_ENFORCEMENT_UNQUALIFIED',
                         'UI_API_OBSERVATION_REQUIRED'))
        if any(actors[s.actor_ref].application_role != 'guest' for s in steps): blockers.append('SESSION_NOT_VERIFIED')
        if resources: blockers.append('RESOURCE_STATE_UNRESOLVED')
        if mutations: blockers.append('FUNCTIONAL_ACTION_APPROVAL_REQUIRED')
        if not all((item.build_digest, item.dataset_digest, item.reset_policy_digest)): blockers.append('ENVIRONMENT_SETUP_UNVERIFIED')
        if item.environment_kind == 'production': blockers.append('PRODUCTION_POLICY_REVIEW_REQUIRED')
    return dict(application_ref=item.application_ref, onboarding_digest=byte_digest(canonical_bytes(item)),
        baseline_digest=baseline.digest, mode=item.mode, scope_status='proposed',
        ordered_journeys=ordered, selected_criterion_ids=sorted(selected_criteria),
        unselected_criterion_ids=sorted(criteria.keys() - selected_criteria),
        missing_predecessor_requirement_ids=missing, unresolved_resource_names=resources,
        proposed_steps=[s.model_dump(mode='json') for s in steps],
        declared_origins=[t.model_dump(mode='json') for t in item.targets],
        discovery_limits=item.discovery_limits.model_dump(mode='json'), blockers=sorted(set(blockers)),
        requirement_authority='M0 only; observations never define or approve business requirements',
        session_verification='not performed', runtime_authorized=False, model_call_authorized=False,
        execution_authorized=False, network_requests=0)
