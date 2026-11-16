"""Registered application projections over pinned public evidence, never runtime state.

The knowledge adapter contains domain mappings. Retrieval/ranking contains none.
"""
import json
from collections.abc import Mapping
from pathlib import Path

from app.adapters.application_profiles import load_profile
from app.context_contracts import KnowledgeDocumentV1, ContextRequestV1, SourcePinV1
from app.core.baseline_files import read_bounded
from app.core.context_engineering import document_digest
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.product_contracts import ProductError

ROOT=Path(__file__).resolve().parents[2]
CATALOG={
    'realworld-article-v1':dict(base='examples/realworld/article-ownership',
        context_actor_ids=('a','b'),context_resource_ids=('owned-resource',),
        facts='examples/realworld/article-ownership/source-pack.json',
        bindings={'auth':['op_login','op_identity'], 'create':['op_create_article'],
                  'deny-delete':['op_delete_article','op_read_article','permissions'],
                  'deny-update':['op_update_article','op_read_article','permissions'],
                  'owner-delete':['op_delete_article','op_read_article']},
        dependencies={'create_article':['op_login','op_identity'], 'read_article':['op_create_article'],
                      'update_article':['op_create_article'], 'delete_article':['op_create_article']},
        format='Pinned upstream specification/source extraction'),
    'vikunja-task-v1':dict(base='examples/applications/vikunja',facts='examples/applications/vikunja/provenance.json',
        reviewed_baseline='examples/applications/vikunja/baseline.reviewed.json',reviewed_bundle='examples/applications/vikunja/source-bundle.reviewed.json',
        context_actor_ids=('a','b'),context_resource_ids=('owned-resource',),
        bindings={'identity':['op_login','op_identity'],'project':['op_create_project'],
                  'task':['op_create_task','op_read_task'], 'authorization':['op_update_task','op_read_task','permissions'],
                  'cleanup':['op_delete_task','op_read_task','op_delete_project']},
        dependencies={'create_project':['op_login','op_identity'],'create_task':['op_create_project'],
                      'read_task':['op_create_task'],'update_task':['op_create_task'],
                      'delete_task':['op_create_task'],'delete_project':['op_create_project']},
        format='Swagger 2.0; basePath /api/v1; paths/definitions/securityDefinitions, not OpenAPI 3'),
}


def _reviewed_snapshot(profile_id,snapshot):
    c=CATALOG[profile_id]
    if snapshot is None or 'reviewed_baseline' not in c:return None
    from app.baseline_contracts import BaselineSnapshotV1
    reviewed=BaselineSnapshotV1.model_validate(json.loads(read_bounded(ROOT/c['reviewed_baseline'])))
    if snapshot.digest!=reviewed.digest:return None
    if proposal_bytes(snapshot)!=proposal_bytes(reviewed):raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
    return reviewed


def profile_inputs(profile_id, snapshot=None):
    if profile_id not in CATALOG:raise ProductError('CONTEXT_PROFILE_UNSUPPORTED')
    c=CATALOG[profile_id]
    reviewed=_reviewed_snapshot(profile_id,snapshot)
    if reviewed is not None:
        return reviewed.model_dump(mode='json',exclude={'digest'}),json.loads(read_bounded(ROOT/(c['base']+'/independent-expectations.json')))
    return json.loads(read_bounded(ROOT/(c['base']+'/baseline.draft.json'))),json.loads(read_bounded(ROOT/(c['base']+'/independent-expectations.json')))


def reviewed_source_documents(profile_id, snapshot, subject):
    """Exact M0 source text, not the historical offline API projection."""
    c=CATALOG[profile_id];path=c['reviewed_bundle'];raw=read_bounded(ROOT/path)
    from app.evidence_bundle_contracts import PublicEvidenceBundle
    bundle=PublicEvidenceBundle.model_validate(json.loads(raw))
    approval=json.loads(read_bounded(ROOT/(c['base']+'/m0-approval.public.json')))
    if approval['baseline_digest']!=snapshot.digest:raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
    if set(bundle.materials)!={s.content_digest for s in snapshot.sources}:raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
    result=[]
    for source in snapshot.sources:
        text=bundle.materials[source.content_digest]
        if proposal_digest(text.encode())!=source.content_digest:raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
        representation='source_text';selector=source.reference.split('#',1)[-1] if '#' in source.reference else '/'
        if source.reference.endswith('/pkg/models/project_rights.go'):
            # These two public Go struct tags look like Windows paths after JSON
            # escaping. Keep the credential/path detector intact and disclose
            # exact source spans; the complete original remains in M0 custody.
            raw=text.encode();cursor=0;start=0;fragments=[];omitted=[]
            for line in raw.splitlines(keepends=True):
                end=cursor+len(line)
                if b'`xorm:"extends"`' in line:
                    if start<cursor:fragments.append(dict(start_byte=start,end_byte=cursor,text=raw[start:cursor].decode()))
                    omitted.append(dict(start_byte=cursor,end_byte=end,reason='Public Go struct-tag metadata; full text preserved in reviewed M0 bundle'))
                    start=end
                cursor=end
            if start<len(raw):fragments.append(dict(start_byte=start,end_byte=len(raw),text=raw[start:].decode()))
            if len(omitted)!=2:raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
            text=proposal_bytes(dict(source_digest=source.content_digest,exact_fragments=fragments,omitted=omitted)).decode()
            representation='adapter_projection';selector='exact source spans excluding two Go xorm struct-tag declarations'
        result.append(KnowledgeDocumentV1(schema_version=1,source_id='source_'+source.evidence_id,subject=subject,
            revision=load_profile(profile_id).revision,source_digest=source.content_digest,
            projection_inputs={path:proposal_digest(read_bounded(ROOT/path))},reference=source.reference,selector=selector,
            representation=representation,kind='document',classification='public_synthetic',observed_at=approval['decision']['recorded_at'],
            criterion_ids=tuple(c.criterion_id for c in snapshot.criteria if source.evidence_id in c.source_ids),dependencies=(),text=text))
    return result


def application_documents(profile_id, subject):
    profile=load_profile(profile_id);c=CATALOG[profile_id]
    _,expectations=profile_inputs(profile_id)
    bindings={row['criterion_id']:c['bindings'].get(row['case_key'],[]) for row in expectations['cases']}
    profile_path='app/adapters/profiles/'+('realworld.json' if profile_id=='realworld-article-v1' else 'vikunja.json')
    raw=read_bounded(ROOT/profile_path)
    source_digest=proposal_digest(raw)
    def doc(key,text,kind='api',deps=(),reference=None,selector=None,original=None,inputs=None):
        return KnowledgeDocumentV1(schema_version=1,source_id=key,subject=subject,revision=profile.revision,
            source_digest=original or source_digest,projection_inputs=inputs or {profile_path:source_digest},
            reference=reference or profile.sources[0].url,selector=selector or '/'+key,
            representation='adapter_projection',kind=kind,classification='public_synthetic',observed_at='2026-11-12T00:00:00.000000Z',
            criterion_ids=sorted(k for k,v in bindings.items() if key in v),dependencies=deps,
            text=proposal_bytes(text).decode())
    format_info=c['format']
    contract_inputs={profile_path:source_digest}
    if profile_id=='vikunja-task-v1':
        format_path='examples/applications/vikunja/context-api-format.json'
        format_raw=read_bounded(ROOT/format_path);checked=json.loads(format_raw)
        if checked['revision']!=profile.revision or checked['swagger']!='2.0' or checked['basePath']!='/api/v1':
            raise ProductError('CONTEXT_API_FORMAT_MISMATCH')
        format_info={k:checked[k] for k in ('swagger','basePath','securityDefinitions')}
        contract_inputs[format_path]=proposal_digest(format_raw)
    docs=[doc('profile_contract',dict(format=format_info,authentication=profile.authorization_scheme,
        resource_contracts=[b.model_dump(mode='json') for b in profile.bindings if b.kind=='resource'],
        lifecycle=profile.lifecycle.model_dump(mode='json')),inputs=contract_inputs)]
    for op in profile.operations:
        reference=next(s.url for s in profile.sources if s.key==op.source_keys[0])
        docs.append(doc('op_'+op.key,op.model_dump(mode='json'),deps=tuple(['profile_contract',*c['dependencies'].get(op.key,[])]),reference=reference,selector='/operations/'+op.key))
    facts_raw=read_bounded(ROOT/c['facts']);facts=json.loads(facts_raw)
    # Historical operator extraction remains source data, never M0 approval.
    docs.append(doc('permissions',facts['facts'],kind='permission',deps=('profile_contract',),
                    selector='/facts',reference=c['facts'],original=proposal_digest(facts_raw),inputs={c['facts']:proposal_digest(facts_raw)}))
    return docs


def bind_application_request(request, documents):
    """Convenience for explicit public-profile access; returns data, no grant."""
    request=ContextRequestV1.model_validate(request)
    rows={d.source_id:d for d in documents}
    required=set(request.required_source_ids)
    selected=set(request.selected_criterion_ids)
    required.update(d.source_id for d in documents if selected&set(d.criterion_ids))
    return request.model_copy(update=dict(source_pins=tuple(SourcePinV1(source_id=d.source_id,revision=d.revision,document_digest=document_digest(d)) for d in sorted(documents,key=lambda d:d.source_id)),
                                          exact_source_ids=tuple(sorted(set(request.exact_source_ids)|required)),required_source_ids=tuple(sorted(required))))


def task_source_plan(snapshot, request, selections):
    """Qualified public-profile criterion witnesses; no inference or review decision.

    M0 may contain several applications. Only selected criteria are projected, and
    multi-application source keys are namespaced before dependency resolution.
    Unsupported/changed criterion semantics need separate adapter qualification.
    """
    from app.core.application_adapters import profile_digest
    from app.task_context_contracts import TaskApplicationV1,TaskGroundingV1
    applications=[];grounding=[];documents=[];covered=[]
    current={c.criterion_id:c for c in snapshot.criteria};evidence={s.evidence_id:s for s in snapshot.sources}
    if (not isinstance(selections,Mapping) or not selections or len(selections)>8
            or any(not isinstance(k,str) or not isinstance(v,(tuple,list)) or not all(isinstance(c,str) for c in v)
                   for k,v in selections.items())):raise ProductError('TASK_APPLICATION_SCOPE_INVALID')
    multi=len(selections)>1
    for profile_id,criterion_ids in sorted(selections.items()):
        if profile_id not in CATALOG:
            if multi:raise ProductError('TASK_APPLICATION_SCOPE_INVALID')
            return configured_task_sources(profile_id,snapshot,request,criterion_ids)
        profile=load_profile(profile_id);draft,cases=profile_inputs(profile_id,snapshot)
        reviewed=_reviewed_snapshot(profile_id,snapshot) is not None
        if (set(request.subject.actor_ids)!=set(CATALOG[profile_id]['context_actor_ids'])
                or set(request.subject.resource_ids)!=set(CATALOG[profile_id]['context_resource_ids'])):
            raise ProductError('TASK_IDENTITY_SCOPE_UNSUPPORTED')
        selected=tuple(sorted(criterion_ids));covered.extend(selected)
        if not selected or len(selected)!=len(set(selected)):raise ProductError('TASK_APPLICATION_SCOPE_INVALID')
        if not multi and request.subject.application_id!=profile_id:raise ProductError('TASK_APPLICATION_MISMATCH')
        original={c['criterion_id']:c for c in draft['criteria']};witnesses={s['evidence_id']:s for s in draft['sources']}
        case_keys={c['criterion_id']:c['case_key'] for c in cases['cases']}
        keys=set();rows=[]
        for criterion_id in selected:
            c=current.get(criterion_id);expected=original.get(criterion_id)
            if c is None or expected is None or criterion_id not in request.selected_criterion_ids:
                raise ProductError('TASK_CRITERION_PROFILE_MISMATCH')
            for key in ('requirement_id','action','expected_outcome','preconditions','source_ids'):
                actual=getattr(c,key);wanted=expected[key]
                if proposal_bytes(actual)!=proposal_bytes(wanted):raise ProductError('TASK_CRITERION_PROFILE_MISMATCH')
            for source_id in c.source_ids:
                actual=evidence.get(source_id);wanted=witnesses.get(source_id)
                if (actual is None or wanted is None or (actual.reference,actual.excerpt)!=(wanted['reference'],wanted['excerpt'])
                        or reviewed and actual.content_digest!=wanted['content_digest']):
                    raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
            required=['source_'+s for s in c.source_ids] if reviewed else CATALOG[profile_id]['bindings'].get(case_keys[criterion_id],['profile_contract','permissions'])
            if not required:raise ProductError('TASK_GROUNDING_REQUIRED')
            keys.update(required);rows.append((c,required))
        subject=request.subject.model_copy(update={'application_id':profile_id})
        available={d.source_id:d for d in (reviewed_source_documents(profile_id,snapshot,subject) if reviewed else application_documents(profile_id,subject))}
        todo=list(keys)
        while todo:
            key=todo.pop()
            if key not in available:raise ProductError('TASK_GROUNDING_REQUIRED')
            for parent in available[key].dependencies:
                if parent not in keys:keys.add(parent);todo.append(parent)
        name=lambda key:profile_id+'.'+key if multi else key
        for key in sorted(keys):
            d=available[key]
            documents.append(d.model_copy(update=dict(source_id=name(key),dependencies=tuple(name(k) for k in d.dependencies),
                criterion_ids=tuple(c for c in d.criterion_ids if c in selected))))
        applications.append(TaskApplicationV1(profile_id=profile_id,profile_revision=profile.revision,
            profile_digest=profile_digest(profile),criterion_ids=selected))
        for c,required in rows:
            grounding.append(TaskGroundingV1(criterion_id=c.criterion_id,profile_id=profile_id,
                baseline_source_ids=c.source_ids,required_source_ids=tuple(sorted(name(k) for k in required))))
    if len(covered)!=len(set(covered)) or set(covered)!=set(request.selected_criterion_ids):
        raise ProductError('TASK_APPLICATION_SCOPE_INVALID')
    return tuple(applications),tuple(sorted(grounding,key=lambda g:g.criterion_id)),tuple(sorted(documents,key=lambda d:d.source_id))


def configured_task_sources(profile_id,snapshot,request,criterion_ids):
    """Exact M0/profile/config witnesses, without a per-application Python catalog."""
    from datetime import datetime
    from app.core.application_adapters import profile_digest
    from app.core.baseline_review import freeze_baseline,validate_draft
    from app.core.dependency_planning import reviewed_grounding
    from app.core.baseline_files import validate_path
    from app.task_context_contracts import TaskApplicationV1,TaskGroundingV1
    profile=load_profile(profile_id)  # Also rejects traversal and changed sources.
    base=ROOT/'examples/applications'/profile_id
    draft_path=validate_path(base/'baseline.draft.json',exists=True)
    binding_path=validate_path(base/'intent-grounding.json',exists=True)
    expected=freeze_baseline(validate_draft(read_bounded(draft_path)))
    if proposal_bytes(expected)!=proposal_bytes(snapshot):raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
    binding_raw=read_bounded(binding_path);binding=json.loads(binding_raw)
    grounding=reviewed_grounding(binding,snapshot)
    selected=tuple(sorted(criterion_ids))
    if (not selected or len(set(selected))!=len(selected) or selected!=tuple(sorted(request.selected_criterion_ids))
            or request.subject.application_id!=profile_id or set(selected)!=set(grounding.selected_criterion_ids)
            or set(request.subject.actor_ids)!={b.actor for b in grounding.bindings if b.actor is not None}
            or set(request.subject.resource_ids)!={b.key for b in grounding.bindings if b.kind=='resource'}):
        raise ProductError('TASK_APPLICATION_SCOPE_INVALID')
    documents=[];rows=[]
    for source in snapshot.sources:
        witnesses=[w for w in profile.sources if w.local_digest==source.content_digest]
        if not witnesses:raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
        witness=witnesses[0];raw=read_bounded(validate_path(ROOT/witness.local_path,exists=True))
        if proposal_digest(raw)!=source.content_digest:raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
        metadata=json.loads(raw)
        observed=datetime.fromisoformat(metadata['retrieved_utc'].replace('Z','+00:00')).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        text=raw.decode('utf-8');representation='source_text'
        if witness.selector.startswith('/'):
            # An explicit reviewed JSON pointer can disclose source facts while
            # the full source bundle/hash remains in M0 custody. No redaction or
            # regex exceptions are inferred from a detector failure.
            projected=metadata
            for key in witness.selector[1:].split('/'):
                if not key or '~' in key or not isinstance(projected,dict) or key not in projected:
                    raise ProductError('TASK_BASELINE_WITNESS_MISMATCH')
                projected=projected[key]
            text=proposal_bytes(projected).decode('utf-8');representation='adapter_projection'
        documents.append(KnowledgeDocumentV1(schema_version=1,source_id='source_'+source.evidence_id,
            subject=request.subject,revision=profile.revision,source_digest=source.content_digest,
            projection_inputs={witness.local_path:source.content_digest,binding_path.relative_to(ROOT).as_posix():proposal_digest(binding_raw)},
            reference=source.reference,selector=witness.selector,representation=representation,kind='document',
            classification='public_synthetic',observed_at=observed,
            criterion_ids=tuple(sorted(c.criterion_id for c in snapshot.criteria if source.evidence_id in c.source_ids)),
            dependencies=(),text=text))
    for criterion in sorted(snapshot.criteria,key=lambda c:c.criterion_id):
        if criterion.criterion_id in selected:
            rows.append(TaskGroundingV1(criterion_id=criterion.criterion_id,profile_id=profile_id,
                baseline_source_ids=criterion.source_ids,required_source_ids=tuple(sorted('source_'+s for s in criterion.source_ids))))
    app=TaskApplicationV1(profile_id=profile_id,profile_revision=profile.revision,
        profile_digest=profile_digest(profile),criterion_ids=selected)
    return (app,),tuple(rows),tuple(sorted(documents,key=lambda d:d.source_id))
