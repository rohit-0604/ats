"""Exact fixture scope, private IPC and existing immutable product custody.

Only the fixed loopback/static profile is executable. No live issuer/resolver,
legacy crawler/auth fallback or generated-code entry point exists here.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from app.baseline_contracts import canonical_bytes, parse_json, validate_model
from app.core.application_scope import inspect_application
from app.core.baseline_files import read_bounded, write_export
from app.core.product_workspace import byte_digest
from app.discovery_contracts import DiscoveryScopeV1, FixtureDiscoveryReviewV1, DiscoveryResultV1, DiscoveryOutcomeReferenceV1, DiscoveryClaimV1
from app.product_contracts import ApplicationOnboardingV1, ProductError


def observe_static_selectors(page) -> list[str]:
    """Shared SelectorEntry/legacy locator precedence, without legacy imports.

    The legacy crawler bytes are protected by M2/M2-R; importing it initializes
    model/config/memory. Keep this small static-only adapter beside it instead.
    """
    from app.schemas import SelectorEntry
    selected = []
    for element in page.locator('button,input,select,textarea,a[href],[role]').all()[:64]:
        attrs = element.evaluate("el => Object.fromEntries(['data-testid','aria-label','id','name','type','role'].map(k => [k, el.getAttribute(k)]).filter(x => x[1] !== null))")
        attrs = {k:v for k,v in attrs.items() if re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', v)}
        tag = element.evaluate('el => el.tagName.toLowerCase()')
        selector = None; score = 0.0
        for key, weight in (('data-testid',1.0),('aria-label',.9),('id',.8),('name',.7),('type',.6)):
            if key not in attrs or key == 'name' and tag not in ('input','select','textarea','button') or key == 'type' and tag not in ('input','button'):
                continue
            selector = '#'+attrs[key] if key=='id' else f'[{key}="{attrs[key]}"]' if key in ('data-testid','aria-label') else f'{tag}[{key}="{attrs[key]}"]'
            score = weight; break
        if selector is not None and selector not in selected:
            entry = SelectorEntry(selector=selector,score=score,tag=tag,page_url=page.url,confirmed=False,requires_auth=True)
            selected.append(entry.selector)
    return selected


def packet_digest(onboarding, scope):
    return byte_digest(canonical_bytes(dict(onboarding=onboarding, scope=scope)))


def validate_scope(onboarding, scope, baseline):
    onboarding = validate_model(ApplicationOnboardingV1, onboarding)
    scope = validate_model(DiscoveryScopeV1, scope)
    inspected = inspect_application(onboarding.model_dump(mode='json'), baseline, baseline_active=True)
    if (scope.project_id, scope.baseline_digest, scope.onboarding_digest) != (
            baseline.project_id, baseline.digest, byte_digest(canonical_bytes(onboarding))):
        raise ProductError('DISCOVERY_SUBJECT_MISMATCH')
    if onboarding.environment_kind != 'local' or onboarding.mode == 'design':
        raise ProductError('DISCOVERY_FIXTURE_PROFILE_REQUIRED')
    if inspected['missing_predecessor_requirement_ids'] or inspected['unresolved_resource_names']:
        raise ProductError('DISCOVERY_PREDECESSOR_UNRESOLVED')
    steps = inspected['proposed_steps']
    if any(s['phase'] != 'exploration' for s in steps):
        raise ProductError('DISCOVERY_FUNCTIONAL_PREDECESSOR_UNRESOLVED')
    targets = {t.target_ref: t for t in onboarding.targets}
    if any(not t.origin.startswith('http://') or not t.origin.rsplit(':', 1)[-1].isdigit() for t in targets.values()):
        raise ProductError('DISCOVERY_FIXTURE_PROFILE_REQUIRED')
    actors = {a.actor_ref: a for a in onboarding.actors}
    reads = {r.rule_id: r for r in scope.reads}
    bindings = {a.actor_ref: a for a in scope.actors}
    if (len(reads) != len(scope.reads) or len(bindings) != len(scope.actors)
            or len({p.target_ref for p in scope.pins}) != len(scope.pins)
            or {p.target_ref for p in scope.pins} != targets.keys()
            or len(set(scope.visit_rule_ids)) != len(scope.visit_rule_ids)
            or not set(scope.visit_rule_ids) <= reads.keys()):
        raise ProductError('DISCOVERY_REFERENCE_INVALID')
    selected = {s['step_id']: s for s in steps}
    linked = []
    for rule in scope.reads:
        if rule.actor_ref not in bindings or rule.target_ref not in targets or any(p in ('.', '..') for p in rule.path.split('/')) or '//' in rule.path:
            raise ProductError('DISCOVERY_REFERENCE_INVALID')
        if any(not re.fullmatch(r'/(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+', p)
               or re.search(r'token|password|cookie|secret|session|authorization', p, re.I) for p in rule.projection):
            raise ProductError('DISCOVERY_PROJECTION_DENIED')
        if rule.classification == 'identity':
            if rule.step_id is not None or rule.projection:
                raise ProductError('DISCOVERY_REFERENCE_INVALID')
        else:
            step = selected.get(rule.step_id)
            if (step is None or (rule.actor_ref, rule.target_ref, rule.path, rule.method, rule.action, rule.phase) !=
                    (step['actor_ref'], step['target_ref'], step['path_template'], step['method'], step['action'], step['phase'])
                    or (rule.classification == 'document') != (step['action'] == 'navigate')):
                raise ProductError('DISCOVERY_REFERENCE_INVALID')
            linked.append(rule.step_id)
    if len(set(linked)) != len(linked) or set(linked) != selected.keys():
        raise ProductError('DISCOVERY_REFERENCE_INVALID')
    if [reads[k].step_id for k in scope.visit_rule_ids if k in reads] != [s['step_id'] for s in steps]:
        raise ProductError('DISCOVERY_PREDECESSOR_UNRESOLVED')
    for actor in scope.actors:
        declared = actors.get(actor.actor_ref)
        identity = reads.get(actor.identity_rule_id)
        if (declared is None or (declared.identity_ref, declared.session_ref) != (actor.identity_ref, actor.session_ref)
                or identity is None or identity.classification != 'identity' or identity.actor_ref != actor.actor_ref):
            raise ProductError('DISCOVERY_IDENTITY_MISMATCH')
        # A destination allowlist is not credential audience authority. This first
        # profile supports one exact authenticated target per actor/session.
        if any(r.actor_ref == actor.actor_ref and r.target_ref != identity.target_ref for r in scope.reads):
            raise ProductError('DISCOVERY_SESSION_AUDIENCE_MISMATCH')
    if (scope.seconds > onboarding.discovery_limits.seconds or len(scope.visit_rule_ids) > 32
            or sum(r.classification == 'document' for r in scope.reads) > onboarding.discovery_limits.pages):
        raise ProductError('DISCOVERY_BUDGET_INVALID')
    return onboarding, scope


def review_fixture(workspace, cursor, onboarding_raw, scope_raw, expected_digest, review_id):
    observation = workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest)
    if observation.review.status != 'approved' or observation.review.active_digest != cursor.baseline_digest:
        raise ProductError('BASELINE_NOT_ACTIVE')
    onboarding, scope = validate_scope(parse_json(onboarding_raw), parse_json(scope_raw), observation.snapshot)
    digest = packet_digest(onboarding, scope)
    if digest != expected_digest:
        raise ProductError('DISCOVERY_REVIEW_DIGEST_MISMATCH')
    # Existing single-operator filesystem trust; explicitly qualification-only.
    record = validate_model(FixtureDiscoveryReviewV1, dict(schema_version=1, review_id=review_id,
        workspace_id=workspace.binding.workspace_id, project_id=cursor.project_id, baseline_digest=cursor.baseline_digest,
        m0_sequence=observation.review.project_sequence,
        onboarding_ref=workspace.put(canonical_bytes(onboarding)), scope_ref=workspace.put(canonical_bytes(scope)),
        packet_digest=digest, review_kind='local_fixture_operator_review',
        qualification='no_live_authority_no_human_audit_attestation'))
    path = workspace.path('discovery-review-' + record.review_id + '.json')
    raw = canonical_bytes(record)
    if path.exists():
        if read_bounded(path) != raw: raise ProductError('DISCOVERY_REVIEW_CONFLICT')
    else: write_export(path, raw)
    return record.model_dump(mode='json')


def load_review(workspace, cursor, review_id):
    # Validate UUID before constructing paths; no supplied digest can issue authority.
    from app.baseline_contracts import _uuid
    _uuid(review_id)
    record = validate_model(FixtureDiscoveryReviewV1, parse_json(read_bounded(workspace.path('discovery-review-' + review_id + '.json'))))
    if (record.review_id, record.workspace_id, record.project_id, record.baseline_digest) != (
            review_id, workspace.binding.workspace_id, cursor.project_id, cursor.baseline_digest):
        raise ProductError('DISCOVERY_SUBJECT_MISMATCH')
    current = workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest)
    if (current.review.status != 'approved' or current.review.active_digest != cursor.baseline_digest
            or current.review.project_sequence != record.m0_sequence):
        raise ProductError('BASELINE_NOT_ACTIVE')
    onboarding, scope = validate_scope(parse_json(workspace.get(record.onboarding_ref)),
        parse_json(workspace.get(record.scope_ref)), current.snapshot)
    if packet_digest(onboarding, scope) != record.packet_digest:
        raise ProductError('DISCOVERY_REVIEW_DIGEST_MISMATCH')
    return record, onboarding, scope


def validate_private(scope, private):
    if len(private) != len(scope.actors): raise ProductError('DISCOVERY_SESSION_MISMATCH')
    for actor, session in zip(scope.actors, private):
        if (type(session) is not dict or set(session) != {'actor_ref','identity_ref','session_ref','header_name','header_value','expires_at'}
                or (session['actor_ref'], session['identity_ref'], session['session_ref']) != (actor.actor_ref, actor.identity_ref, actor.session_ref)
                or type(session['header_value']) is not str or type(session['expires_at']) is not int):
            raise ProductError('DISCOVERY_SESSION_MISMATCH')
        value = session['header_value']
        cookie = session['header_name'] == 'Cookie' and re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,31}=[A-Za-z0-9._~-]{16,128}',value)
        authorization = session['header_name'] == 'Authorization' and re.fullmatch(r'(?:Bearer|Token) [A-Za-z0-9._~-]{16,192}',value)
        if not cookie and not authorization: raise ProductError('DISCOVERY_SESSION_MISMATCH')
    if len({s['header_value'] for s in private}) != len(private): raise ProductError('DISCOVERY_SESSION_MISMATCH')


def discover_fixture(workspace, cursor, review_id, session_resolver):
    started = time.perf_counter_ns()
    record, onboarding, scope = load_review(workspace, cursor, review_id)
    result_path = workspace.path('discovery-result-' + review_id + '.json')
    claim_path = workspace.path('discovery-claim-' + review_id + '.json')
    if claim_path.exists():
        claim = validate_model(DiscoveryClaimV1, parse_json(read_bounded(claim_path)))
        if canonical_bytes(claim.review) != canonical_bytes(record): raise ProductError('DISCOVERY_CLAIM_CONFLICT')
        if not result_path.exists(): raise ProductError('DISCOVERY_PREVIOUS_ATTEMPT_UNKNOWN')
        reference = validate_model(DiscoveryOutcomeReferenceV1, parse_json(read_bounded(result_path)))
        result = validate_model(DiscoveryResultV1, parse_json(workspace.get(reference.result_ref)))
        if (reference.review_id, reference.packet_digest, result.review_id, result.packet_digest) != (
                review_id, record.packet_digest, review_id, record.packet_digest):
            raise ProductError('DISCOVERY_SUBJECT_MISMATCH')
        return result.model_dump(mode='json')
    # Durable claim BEFORE resolution, child launch, identity probes or HTTP.
    deadline = started + scope.seconds * 1000000000
    claim = DiscoveryClaimV1(schema_version=1, review=record, deadline_counter_ns=deadline)
    write_export(claim_path, canonical_bytes(claim))
    private = []
    code = 'DISCOVERY_CHILD_FAILED'
    try:
        for actor in scope.actors:
            if time.perf_counter_ns() >= deadline: raise ProductError('DISCOVERY_DEADLINE')
            try:
                session = session_resolver(actor.session_ref)
            except Exception:
                raise ProductError('DISCOVERY_SESSION_RESOLUTION_FAILED') from None
            private.append(session)
        validate_private(scope, private)
        env = {k: os.environ[k] for k in ('SYSTEMROOT','WINDIR','COMSPEC','PATH','PATHEXT','TEMP','TMP') if k in os.environ}
        # Fixed trusted child; no shell, arguments, log file or persisted private input.
        child = subprocess.run([sys.executable, '-B', '-m', 'app.discovery_child'], cwd=Path(__file__).resolve().parents[2],
            input=canonical_bytes(dict(workspace_root=str(workspace.root), review=record, onboarding=onboarding, scope=scope,
                sessions=private, deadline_counter_ns=deadline)),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=max(.001, (deadline-time.perf_counter_ns())/1000000000) + 5, env=env)
        from app.discovery_child import contains_private
        if child.returncode or child.stderr or len(child.stdout) > 1048576 or contains_private(child.stdout, private):
            raise ProductError('DISCOVERY_CHILD_FAILED')
        result = validate_model(DiscoveryResultV1, parse_json(child.stdout))
        if (result.review_id, result.packet_digest) != (review_id, record.packet_digest): raise ProductError('DISCOVERY_SUBJECT_MISMATCH')
    except ProductError as error:
        code = error.code
        result = None
    except subprocess.TimeoutExpired:
        code = 'DISCOVERY_DEADLINE_UNKNOWN'
        result = None
    except Exception:
        # Never print resolver/HTTP/browser/private IPC exception representations.
        result = None
    if result is None:
        result = validate_model(DiscoveryResultV1, dict(schema_version=1, review_id=review_id,
            packet_digest=record.packet_digest, status='unknown', code=code, events=[], requests_sent=None,
            response_bytes=None, browser_contexts=None, containment='pinned_loopback_http_offline_static_browser_not_os_isolation', live_authority=False))
    reference = DiscoveryOutcomeReferenceV1(schema_version=1, review_id=review_id,
        packet_digest=record.packet_digest, result_ref=workspace.put(canonical_bytes(result)))
    write_export(result_path, canonical_bytes(reference))
    return result.model_dump(mode='json')
