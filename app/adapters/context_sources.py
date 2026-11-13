"""Registered application projections over pinned public evidence, never runtime state.

The knowledge adapter contains domain mappings. Retrieval/ranking contains none.
"""
import json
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
        facts='examples/realworld/article-ownership/source-pack.json',
        bindings={'auth':['op_login','op_identity'], 'create':['op_create_article'],
                  'deny-delete':['op_delete_article','op_read_article','permissions'],
                  'deny-update':['op_update_article','op_read_article','permissions'],
                  'owner-delete':['op_delete_article','op_read_article']},
        dependencies={'create_article':['op_login','op_identity'], 'read_article':['op_create_article'],
                      'update_article':['op_create_article'], 'delete_article':['op_create_article']},
        format='Pinned upstream specification/source extraction'),
    'vikunja-task-v1':dict(base='examples/applications/vikunja',facts='examples/applications/vikunja/provenance.json',
        bindings={'identity':['op_login','op_identity'],'project':['op_create_project'],
                  'task':['op_create_task','op_read_task'], 'authorization':['op_update_task','op_read_task','permissions'],
                  'cleanup':['op_delete_task','op_read_task','op_delete_project']},
        dependencies={'create_project':['op_login','op_identity'],'create_task':['op_create_project'],
                      'read_task':['op_create_task'],'update_task':['op_create_task'],
                      'delete_task':['op_create_task'],'delete_project':['op_create_project']},
        format='Swagger 2.0; basePath /api/v1; paths/definitions/securityDefinitions, not OpenAPI 3'),
}


def profile_inputs(profile_id):
    if profile_id not in CATALOG:raise ProductError('CONTEXT_PROFILE_UNSUPPORTED')
    c=CATALOG[profile_id]
    return json.loads(read_bounded(ROOT/(c['base']+'/baseline.draft.json'))),json.loads(read_bounded(ROOT/(c['base']+'/independent-expectations.json')))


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
