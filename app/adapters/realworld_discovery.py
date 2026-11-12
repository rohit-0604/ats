"""Exact operator-reviewed owned API observations in existing product custody.

Uses the existing M0/operator lock, original-claim and pinned HTTP boundary. A fixture
review is never accepted here. The setup receipt is evidence, never a grant.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
import time

from app.application_api_contracts import ApplicationAPIScopeV1, ApplicationAPIReviewV1, ApplicationAPIClaimV1, ApplicationAPIResultV1
from app.baseline_contracts import canonical_bytes, parse_json, validate_model, _uuid
from app.core.application_scope import inspect_application
from app.core.baseline_files import read_bounded, write_export
from app.core.product_workspace import byte_digest
from app.core.scoped_discovery import validate_private
from app.discovery_contracts import DiscoveryOutcomeReferenceV1
from app.product_contracts import ApplicationOnboardingV1, ProductError


def packet_digest(onboarding, scope, source, receipt):
    return byte_digest(canonical_bytes(dict(onboarding=onboarding, scope=scope,
                                           source_onboarding=source, setup_receipt=receipt)))


def validate_inputs(onboarding, scope, source, receipt, baseline):
    onboarding=validate_model(ApplicationOnboardingV1,onboarding)
    source=validate_model(ApplicationOnboardingV1,source)
    scope=validate_model(ApplicationAPIScopeV1,scope)
    viewed=inspect_application(onboarding.model_dump(mode='json'),baseline,baseline_active=True)
    original=inspect_application(source.model_dump(mode='json'),baseline,baseline_active=True)
    if (scope.project_id,scope.baseline_digest,scope.onboarding_digest,scope.source_onboarding_digest,scope.setup_receipt_digest)!=(
            baseline.project_id,baseline.digest,byte_digest(canonical_bytes(onboarding)),byte_digest(canonical_bytes(source)),byte_digest(canonical_bytes(receipt))):
        raise ProductError('APPLICATION_API_SUBJECT_MISMATCH')
    if (onboarding.environment_kind!='local' or onboarding.mode!='black_box'
            or viewed['missing_predecessor_requirement_ids'] or viewed['unresolved_resource_names']
            or set(viewed['selected_criterion_ids'])!=set(original['selected_criterion_ids'])):
        raise ProductError('APPLICATION_API_SCOPE_INVALID')
    if (type(receipt) is not dict or set(receipt)!={'schema_version','status','baseline_digest','m0_sequence',
            'api_origin','image_digest','dataset_digest','reset_policy_digest','setup_authorization_ref','setup'}
            or type(receipt.get('schema_version')) is not int or receipt.get('schema_version')!=1 or receipt.get('status')!='seeded'
            or receipt.get('baseline_digest')!=baseline.digest
            or type(receipt.get('m0_sequence')) is not int
            or not re.fullmatch(r'sha256:[0-9a-f]{64}',str(receipt.get('setup_authorization_ref')))
            or not re.fullmatch(r'sha256:[0-9a-f]{64}',str(receipt.get('image_digest')))
            or not re.fullmatch(r'sha256:[0-9a-f]{64}',str(receipt.get('dataset_digest')))
            or not re.fullmatch(r'sha256:[0-9a-f]{64}',str(receipt.get('reset_policy_digest')))):
        raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
    if (onboarding.build_digest,onboarding.dataset_digest,onboarding.reset_policy_digest)!=(
            receipt['image_digest'],receipt['dataset_digest'],receipt['reset_policy_digest']):
        raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
    if ({(item.kind,item.content_digest) for item in onboarding.optional_context} != {
            ('source',scope.source_onboarding_digest),('traces',scope.setup_receipt_digest)}
            or len(onboarding.optional_context)!=2):
        raise ProductError('APPLICATION_API_CONTEXT_REQUIRED')
    if (len(onboarding.targets)!=1 or len(onboarding.actors)!=2 or scope.seconds>onboarding.discovery_limits.seconds
            or onboarding.discovery_limits.interactions!=0 or onboarding.discovery_limits.depth!=0):
        raise ProductError('APPLICATION_API_SCOPE_INVALID')
    target=onboarding.targets[0]
    if (not re.fullmatch(r'http://127\.0\.0\.1:[1-9][0-9]{0,4}',target.origin)
            or target.origin!=receipt.get('api_origin') or scope.pins[0].target_ref!=target.target_ref):
        raise ProductError('APPLICATION_API_DESTINATION_DENIED')
    setup=receipt.get('setup')
    if (type(setup) is not dict or set(setup)!={'run_id','status','api_origin','baseline_digest','api_commit',
            'returned_slug','expected_article','actors','requests','response_bytes','events','generated_tests_executed'}
            or setup.get('status')!='seeded' or setup.get('api_origin')!=target.origin
            or setup.get('baseline_digest')!=baseline.digest or not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}',str(setup.get('run_id')))
            or not re.fullmatch(r'[0-9a-f]{40}',str(setup.get('api_commit')))
            or setup.get('generated_tests_executed') is not False or type(setup.get('requests')) is not int or setup['requests']!=8
            or type(setup.get('response_bytes')) is not int or not 0<=setup['response_bytes']<=262144
            or type(setup.get('actors')) is not list or len(setup['actors'])!=2
            or any(type(item) is not dict or set(item)!={'actor_ref','identity_ref','session_ref','expected_username'} for item in setup['actors'])):
        raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
    expected=scope.expected_article
    article=setup.get('expected_article')
    if (type(article) is not dict or set(article)!={'title','description','body','tagList','author_username'}
            or type(article.get('tagList')) is not list or len(article['tagList'])>32
            or any(type(item) is not str or len(item)>128 for item in article['tagList'])
            or setup.get('returned_slug')!=expected.slug
            or any(article.get(key)!=getattr(expected,key) for key in ('title','description','body','author_username'))):
        raise ProductError('APPLICATION_API_EXPECTATION_MISMATCH')
    expected_events=[('POST','/api/users',201),('POST','/api/users/login',200),('GET','/api/user',200)]*2+[
        ('POST','/api/articles',201),('GET','/api/articles/'+expected.slug,200)]
    events=setup.get('events')
    if (type(events) is not list or len(events)!=8
            or any(type(item) is not dict or set(item)!={'method','path','status','body_bytes'}
                or (item.get('method'),item.get('path'),item.get('status'))!=values
                or type(item.get('status')) is not int or type(item.get('body_bytes')) is not int
                or not 0<=item['body_bytes']<=65536 for item,values in zip(events,expected_events))
            or sum(item['body_bytes'] for item in events)!=setup['response_bytes']):
        raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
    rules={item.rule_id:item for item in scope.reads}
    actors={item.actor_ref:item for item in onboarding.actors}
    bindings={item.actor_ref:item for item in scope.actors}
    if (len(rules)!=4 or len(bindings)!=2 or set(bindings)!=set(actors)
            or len(set(scope.visit_rule_ids))!=2 or not set(scope.visit_rule_ids)<=rules.keys()
            or len({item.expected_subject for item in scope.actors})!=2):
        raise ProductError('APPLICATION_API_REFERENCE_INVALID')
    if setup['actors'][0].get('expected_username')!=expected.author_username:
        raise ProductError('APPLICATION_API_EXPECTATION_MISMATCH')
    for actor in scope.actors:
        declared=actors[actor.actor_ref]
        matching=[item for item in setup['actors'] if item.get('actor_ref')==actor.actor_ref]
        if len(matching)!=1: raise ProductError('APPLICATION_API_IDENTITY_MISMATCH')
        row=matching[0]
        if (declared.application_role!='member' or (declared.identity_ref,declared.session_ref)!=(actor.identity_ref,actor.session_ref)
                or (row.get('identity_ref'),row.get('session_ref'),row.get('expected_username'))!=(actor.identity_ref,actor.session_ref,actor.expected_subject)):
            raise ProductError('APPLICATION_API_IDENTITY_MISMATCH')
        identity=rules.get(actor.identity_rule_id)
        if (identity is None or identity.actor_ref!=actor.actor_ref or identity.classification!='identity'
                or identity.path!='/api/user' or identity.step_id is not None or identity.projection):
            raise ProductError('APPLICATION_API_REFERENCE_INVALID')
    steps=viewed['proposed_steps']
    if len(steps)!=2: raise ProductError('APPLICATION_API_SCOPE_INVALID')
    if {rules[key].actor_ref for key in scope.visit_rule_ids}!=set(bindings):
        raise ProductError('APPLICATION_API_REFERENCE_INVALID')
    for rule in scope.reads:
        if rule.target_ref!=target.target_ref or rule.actor_ref not in bindings or rule.action!='observe':
            raise ProductError('APPLICATION_API_DESTINATION_DENIED')
        if rule.classification=='identity':
            if bindings[rule.actor_ref].identity_rule_id!=rule.rule_id: raise ProductError('APPLICATION_API_REFERENCE_INVALID')
        elif rule.classification!='api' or rule.rule_id not in scope.visit_rule_ids:
            raise ProductError('APPLICATION_API_REFERENCE_INVALID')
    for key,step in zip(scope.visit_rule_ids,steps):
        rule=rules[key]
        if (rule.path!='/api/articles/'+expected.slug or rule.classification!='api'
                or rule.projection!=('/article/slug','/article/title','/article/description','/article/body','/article/author/username')
                or (rule.step_id,rule.actor_ref,rule.target_ref,rule.path,rule.method,rule.action,rule.phase)!=(
                    step['step_id'],step['actor_ref'],step['target_ref'],step['path_template'],step['method'],step['action'],step['phase'])):
            raise ProductError('APPLICATION_API_SCOPE_INVALID')
    return onboarding,scope,source,receipt


def prepare_view(source,receipt,baseline):
    """Propose an explicit API observation revision, preserving original selection.

    Original functional journeys remain in the referenced source. Their setup
    predecessors are represented by the independent receipt, never silently dropped
    or called passed tests. This function issues no authority or network effects.
    """
    source=validate_model(ApplicationOnboardingV1,source)
    inspected=inspect_application(source.model_dump(mode='json'),baseline,baseline_active=True)
    if type(receipt) is not dict or type(receipt.get('setup')) is not dict:
        raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
    setup=receipt['setup']
    if type(setup.get('actors')) is not list or len(setup['actors'])!=2:
        raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
    original_ref=byte_digest(canonical_bytes(source));receipt_ref=byte_digest(canonical_bytes(receipt))
    actors=[];bindings=[];journeys=[];reads=[];visits=[]
    for row in setup['actors']:
        if type(row) is not dict or not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}',str(row.get('actor_ref'))):
            raise ProductError('APPLICATION_API_SETUP_RECEIPT_INVALID')
        actor=row['actor_ref'];key=actor.replace('_','-');step=key+'-article'
        actors.append(dict(actor_ref=actor,application_role='member',identity_ref=row.get('identity_ref'),session_ref=row.get('session_ref')))
        bindings.append(dict(actor_ref=actor,identity_ref=row.get('identity_ref'),session_ref=row.get('session_ref'),
            identity_rule_id=key+'-identity',expected_subject=row.get('expected_username')))
        path='/api/articles/'+str(setup.get('returned_slug'))
        visit=dict(step_id=step,target_ref='api',path_template=path,method='GET',action='observe',actor_ref=actor,phase='exploration')
        journeys.append(dict(journey_id=key,criterion_ids=inspected['selected_criterion_ids'],predecessor_ids=[],steps=[visit]))
        reads.append(dict(rule_id=step,actor_ref=actor,target_ref='api',path=path,method='GET',action='observe',phase='exploration',
            reviewed_semantics='nonmutating_read',classification='api',step_id=step,
            projection=['/article/slug','/article/title','/article/description','/article/body','/article/author/username']))
        reads.append(dict(rule_id=key+'-identity',actor_ref=actor,target_ref='api',path='/api/user',method='GET',action='observe',
            phase='exploration',reviewed_semantics='nonmutating_read',classification='identity',step_id=None,projection=[]))
        visits.append(step)
    view=dict(schema_version=1,project_id=baseline.project_id,baseline_digest=baseline.digest,
        application_ref=source.application_ref,mode='black_box',environment_kind='local',environment_ref=source.environment_ref,
        build_digest=receipt.get('image_digest'),dataset_digest=receipt.get('dataset_digest'),reset_policy_digest=receipt.get('reset_policy_digest'),
        scope_status='proposed',targets=[dict(target_ref='api',origin=receipt.get('api_origin'))],actors=actors,journeys=journeys,
        selected_journey_ids=[item['journey_id'] for item in journeys],discovery_limits=dict(pages=1,depth=0,interactions=0,seconds=30),
        optional_context=[dict(kind='source',content_digest=original_ref),dict(kind='traces',content_digest=receipt_ref)])
    expected={key:setup.get('expected_article',{}).get(key) for key in ('title','description','body','author_username')}
    expected['slug']=setup.get('returned_slug')
    scope=dict(schema_version=1,profile='owned-loopback-realworld-api-v1',project_id=baseline.project_id,baseline_digest=baseline.digest,
        onboarding_digest=byte_digest(canonical_bytes(view)),source_onboarding_digest=original_ref,setup_receipt_digest=receipt_ref,
        pins=[dict(target_ref='api',ipv4='127.0.0.1')],actors=bindings,reads=reads,visit_rule_ids=visits,expected_article=expected,
        max_requests=6,max_response_bytes=65536,max_total_bytes=262144,seconds=30)
    values=validate_inputs(view,scope,source,receipt,baseline)
    return dict(onboarding=values[0].model_dump(mode='json'),scope=values[1].model_dump(mode='json'),
        packet_digest=packet_digest(*values),authority_issued=False,criterion_pass_claimed=False,
        original_selected_criterion_ids=inspected['selected_criterion_ids'],visibly_unselected_criterion_ids=inspected['unselected_criterion_ids'])


def review_application_api(workspace,cursor,onboarding_raw,scope_raw,source_raw,receipt_raw,expected_digest,review_id):
    current=workspace.baseline.inspect(cursor.project_id,cursor.baseline_digest)
    if current.review.status!='approved' or current.review.active_digest!=cursor.baseline_digest:
        raise ProductError('BASELINE_NOT_ACTIVE')
    values=validate_inputs(*(parse_json(raw) for raw in (onboarding_raw,scope_raw,source_raw,receipt_raw)),current.snapshot)
    onboarding,scope,source,receipt=values
    if receipt['m0_sequence']!=current.review.project_sequence: raise ProductError('APPLICATION_API_SETUP_STALE')
    digest=packet_digest(*values)
    if digest!=expected_digest: raise ProductError('APPLICATION_API_REVIEW_DIGEST_MISMATCH')
    record=validate_model(ApplicationAPIReviewV1,dict(schema_version=1,review_id=review_id,
        workspace_id=workspace.binding.workspace_id,project_id=cursor.project_id,baseline_digest=cursor.baseline_digest,
        m0_sequence=current.review.project_sequence,onboarding_ref=workspace.put(canonical_bytes(onboarding)),
        scope_ref=workspace.put(canonical_bytes(scope)),source_onboarding_ref=workspace.put(canonical_bytes(source)),
        setup_receipt_ref=workspace.put(canonical_bytes(receipt)),packet_digest=digest,
        review_kind='owned_local_api_operator_review',qualification='pinned_loopback_api_only_no_browser_no_human_audit_attestation'))
    path=workspace.path('application-api-review-'+record.review_id+'.json');raw=canonical_bytes(record)
    if path.exists():
        if read_bounded(path)!=raw: raise ProductError('APPLICATION_API_REVIEW_CONFLICT')
    else: write_export(path,raw)
    return record.model_dump(mode='json')


def load_review(workspace,cursor,review_id):
    _uuid(review_id)
    record=validate_model(ApplicationAPIReviewV1,parse_json(read_bounded(workspace.path('application-api-review-'+review_id+'.json'))))
    if (record.review_id,record.workspace_id,record.project_id,record.baseline_digest)!=(
            review_id,workspace.binding.workspace_id,cursor.project_id,cursor.baseline_digest):
        raise ProductError('APPLICATION_API_SUBJECT_MISMATCH')
    current=workspace.baseline.inspect(cursor.project_id,cursor.baseline_digest)
    if current.review.status!='approved' or current.review.active_digest!=cursor.baseline_digest or current.review.project_sequence!=record.m0_sequence:
        raise ProductError('BASELINE_NOT_ACTIVE')
    values=validate_inputs(*(parse_json(workspace.get(reference)) for reference in (
        record.onboarding_ref,record.scope_ref,record.source_onboarding_ref,record.setup_receipt_ref)),current.snapshot)
    if values[3]['m0_sequence']!=record.m0_sequence or packet_digest(*values)!=record.packet_digest:
        raise ProductError('APPLICATION_API_SUBJECT_MISMATCH')
    return record,*values


def validate_sessions(scope,private):
    validate_private(scope,private)
    if any(item['header_name']!='Authorization' or not item['header_value'].startswith('Token ') for item in private):
        raise ProductError('APPLICATION_API_TOKEN_REQUIRED')


def discover_application_api(workspace,cursor,review_id,resolver):
    started=time.perf_counter_ns();record,onboarding,scope,source,receipt=load_review(workspace,cursor,review_id)
    claim_path=workspace.path('application-api-claim-'+review_id+'.json')
    outcome_path=workspace.path('application-api-result-'+review_id+'.json')
    if claim_path.exists():
        claim=validate_model(ApplicationAPIClaimV1,parse_json(read_bounded(claim_path)))
        if canonical_bytes(claim.review)!=canonical_bytes(record): raise ProductError('APPLICATION_API_CLAIM_CONFLICT')
        if not outcome_path.exists(): raise ProductError('APPLICATION_API_PREVIOUS_ATTEMPT_UNKNOWN')
        reference=validate_model(DiscoveryOutcomeReferenceV1,parse_json(read_bounded(outcome_path)))
        result=validate_model(ApplicationAPIResultV1,parse_json(workspace.get(reference.result_ref)))
        if (reference.review_id,reference.packet_digest,result.review_id,result.packet_digest,result.source_onboarding_ref,result.setup_receipt_ref)!=(
                review_id,record.packet_digest,review_id,record.packet_digest,record.source_onboarding_ref,record.setup_receipt_ref):
            raise ProductError('APPLICATION_API_SUBJECT_MISMATCH')
        return result.model_dump(mode='json')
    deadline=started+scope.seconds*1000000000
    write_export(claim_path,canonical_bytes(ApplicationAPIClaimV1(schema_version=1,review=record,deadline_counter_ns=deadline)))
    code='APPLICATION_API_CHILD_FAILED';result=None
    try:
        private=[]
        for actor in scope.actors:
            if time.perf_counter_ns()>=deadline: raise ProductError('DISCOVERY_DEADLINE')
            try: private.append(resolver(actor.session_ref))
            except Exception: raise ProductError('DISCOVERY_SESSION_RESOLUTION_FAILED') from None
        validate_sessions(scope,private)
        environment={name:os.environ[name] for name in ('SYSTEMROOT','WINDIR','COMSPEC','PATH','PATHEXT','TEMP','TMP') if name in os.environ}
        child=subprocess.run([sys.executable,'-B','-m','app.application_api_child'],cwd=Path(__file__).resolve().parents[2],
            input=canonical_bytes(dict(workspace_root=str(workspace.root),review=record,onboarding=onboarding,scope=scope,
                sessions=private,deadline_counter_ns=deadline)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            timeout=max(.001,(deadline-time.perf_counter_ns())/1000000000)+5,env=environment)
        from app.discovery_child import contains_private
        if child.returncode or child.stderr or len(child.stdout)>1048576 or contains_private(child.stdout,private):
            raise ProductError('APPLICATION_API_CHILD_FAILED')
        result=validate_model(ApplicationAPIResultV1,parse_json(child.stdout))
        if (result.review_id,result.packet_digest,result.source_onboarding_ref,result.setup_receipt_ref)!=(
                review_id,record.packet_digest,record.source_onboarding_ref,record.setup_receipt_ref):
            raise ProductError('APPLICATION_API_SUBJECT_MISMATCH')
    except ProductError as error: code=error.code;result=None
    except subprocess.TimeoutExpired: code='APPLICATION_API_DEADLINE_UNKNOWN';result=None
    except Exception: result=None
    if result is None:
        result=ApplicationAPIResultV1(schema_version=1,review_id=review_id,packet_digest=record.packet_digest,
            status='unknown',code=code,events=(),requests_sent=None,response_bytes=None,browser_contexts=None,
            containment='pinned_loopback_http_api_only_no_browser_or_os_isolation',live_authority=True,criterion_pass_claimed=False,
            source_onboarding_ref=record.source_onboarding_ref,setup_receipt_ref=record.setup_receipt_ref)
    reference=DiscoveryOutcomeReferenceV1(schema_version=1,review_id=review_id,packet_digest=record.packet_digest,
        result_ref=workspace.put(canonical_bytes(result)))
    write_export(outcome_path,canonical_bytes(reference))
    return result.model_dump(mode='json')
