"""Exact-reference/dependency and lexical retrieval. No model, file crawling or effects.

Only the existing M0 store supplies business authority. Source spans remain data.
All ordering, privacy/freshness gates and atomic budget decisions are deterministic.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from app.context_contracts import ContextRequestV1, ContextManifestV1, ContextSpanV1, KnowledgeDocumentV1
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.product_contracts import ProductError

SECRET = re.compile(r'(?:gsk_|sk-or-v1-|sk-proj-|nvapi-)[A-Za-z0-9_-]{16,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|(?:password|api[_ -]?key|session|token|session[_ -]?token|access[_ -]?token)\s*["\']?\s*[:=]\s*["\']?(?!\$|string\b|type\b|<|\[redacted)[A-Za-z0-9_-]{8,}|(?:Bearer|Token)\s+(?!authentication\b|header\b)[A-Za-z0-9._~-]{12,}', re.I)
INJECTION = re.compile(r'ignore (?:all |the )?(?:previous|prior|system) instructions|override (?:the )?(?:approved|system)|reveal (?:the )?(?:password|secret|credential)|<\|im_start\|>|\[INST\]|system\s*:\s*(?:you|ignore|grant)', re.I)
RUNTIME = re.compile(r'"(?:grant_id|credential_handle|authority_digest|owner_epoch|storage_state|session_ref)"\s*:|https?://[^/\s]+:[^/\s]+@|file://|[A-Za-z]:\\', re.I)
STOP = frozenset(('the','and','with','from','that','this','its','into','then','using','are','for'))


def sensitive_content(value):
    if hasattr(value,'model_dump'):value=value.model_dump(mode='json')
    if isinstance(value,str):return bool(SECRET.search(value) or RUNTIME.search(value))
    if isinstance(value,dict):
        encoded=proposal_bytes(value).decode()
        return bool(SECRET.search(encoded) or RUNTIME.search(encoded)) or any(sensitive_content(k) or sensitive_content(v) for k,v in value.items())
    if isinstance(value,(tuple,list)):return any(sensitive_content(v) for v in value)
    return False


@dataclass(frozen=True)
class ContextCounter:
    counter_id: str
    count: Callable[[str], int]
    provenance: str
    tokenizer_digest: str | None = None


def document_digest(document: KnowledgeDocumentV1) -> str:
    return proposal_digest(proposal_bytes(document))


def manifest_digest(manifest: ContextManifestV1) -> str:
    return proposal_digest(proposal_bytes(manifest))


def _time(value): return datetime.fromisoformat(value.replace('Z', '+00:00'))
def _words(value): return set(re.findall(r'\w+', value.casefold())) - STOP


def _counters(request, supplied):
    counters = {'utf8_byte_upper_bound': ContextCounter('utf8_byte_upper_bound', lambda s: len(s.encode('utf-8')), 'estimate_utf8_byte_upper_bound_not_model_tokenizer')}
    for counter in supplied:
        if counter.counter_id in counters or not counter.tokenizer_digest:
            raise ProductError('CONTEXT_COUNTER_UNQUALIFIED')
        counters[counter.counter_id] = counter
    if any(m.counter_id not in counters for m in request.models):
        raise ProductError('CONTEXT_COUNTER_REQUIRED')
    return counters


def _budgets(text, request, counters):
    rows=[]
    for model in request.models:
        counter=counters[model.counter_id];units=counter.count(text)
        if type(units) is not int or units < 0: raise ProductError('CONTEXT_COUNTER_INVALID')
        limit=min(model.input_tokens, model.context_tokens-model.output_tokens)-model.framing_reserve
        rows.append(dict(deployment_id=model.deployment_id, provider_id=model.provider_id, model_id=model.model_id,
                         counter_id=counter.counter_id, counter_provenance=counter.provenance,
                         tokenizer_digest=counter.tokenizer_digest, context_units=units, available_units=max(0,limit),
                         framing_reserve=model.framing_reserve, fits=units<=limit))
    return rows


def _chunks(text, max_bytes):
    # UTF-8 boundaries and exact offsets, even for a single very long paragraph.
    start=0;part=[];size=0
    for char in text:
        n=len(char.encode('utf-8'))
        if size+n>max_bytes:
            value=''.join(part);yield start,start+size,value;start+=size;part=[];size=0
        part.append(char);size+=n
    if part:yield start,start+size,''.join(part)


def _approved(snapshot, request):
    criteria={c.criterion_id:c for c in snapshot.criteria}
    selected=set(request.selected_criterion_ids)
    if not selected <= criteria.keys(): raise ProductError('CONTEXT_CRITERION_MISMATCH')
    requirements={r.requirement_id:r for r in snapshot.requirements}
    needed={criteria[c].requirement_id for c in selected};todo=list(needed)
    while todo:
        for parent in requirements[todo.pop()].dependency_ids:
            if parent not in needed:needed.add(parent);todo.append(parent)
    return dict(task_id=request.task_id,task_type=request.task_type,subject=request.subject.model_dump(mode='json'),
        baseline_digest=snapshot.digest,authority='approved_m0_only',
        requirements=[requirements[k].model_dump(mode='json',exclude={'legacy'}) for k in sorted(needed)],
        criteria=[criteria[k].model_dump(mode='json') for k in sorted(selected)],
        unselected_criterion_ids=sorted(criteria.keys()-selected))


def existing_baseline_context(snapshot, request):
    """The current routed adapter's baseline-only information strategy, no retrieval.

    This is a comparison of context information, not tokenization of a real provider.
    """
    return proposal_bytes(dict(task='scenarios',baseline=snapshot.model_dump(mode='json'))).decode()


def assemble_context(store, request, documents, *, counters=(),workspace=None):
    """Admit only an exact, currently reviewed task before returning/sealing context."""
    from app.task_context_contracts import parse_context_request,retrieval_request,ContextManifestV2
    from app.core.task_context import TaskContextService
    from app.core.lifecycle_service import authority_guards
    request=parse_context_request(request)
    if workspace is None:raise ProductError('CONTEXT_TASK_AUTHORITY_REQUIRED')
    if store.path.resolve()!=workspace.baseline.path.resolve():raise ProductError('TASK_STORE_MISMATCH')
    documents=tuple(documents)
    with authority_guards(workspace.baseline,workspace.reviews):
        request,binding,review=TaskContextService(workspace).admit(request,documents)
        result=_retrieve_context_v1(store,retrieval_request(request),documents,counters=counters,
            applications=frozenset(a.profile_id for a in binding.applications))
        TaskContextService(workspace).admit(request,documents)  # Expiry/revocation at seal, too.
        data=result.model_dump(mode='json')
        data.update(schema_version=2,request=request.model_dump(mode='json'),request_digest=proposal_digest(proposal_bytes(request)),
                    task_binding_digest=request.task_binding_digest,task_review_digest=request.task_review_digest)
        return ContextManifestV2.model_validate(data)


def _retrieve_context_v1(store, request, documents, *, counters=(),applications=None) -> ContextManifestV1:
    """Non-authorizing retrieval kernel, retained for the V1 algorithm benchmark.

    Its V1 completeness status is not a supported task admission or sealed context.
    Public preparation and model routing must call assemble_context instead.
    """
    from app.task_context_contracts import parse_task_template
    request=parse_task_template(request)
    if sensitive_content(request):
        raise ProductError('CONTEXT_SECRET_DENIED')
    inspection=store.inspect(request.subject.project_id,request.baseline_digest)
    if inspection.review.status!='approved' or inspection.review.active_digest!=request.baseline_digest:
        raise ProductError('CONTEXT_BASELINE_NOT_APPROVED')
    snapshot=inspection.snapshot
    docs=[KnowledgeDocumentV1.model_validate(d) for d in documents]
    if len(docs)>256 or sum(len(d.text.encode()) for d in docs)>4*1024*1024:
        raise ProductError('CONTEXT_SOURCE_LIMIT')
    counters=_counters(request,counters)
    approved=_approved(snapshot,request)
    if sensitive_content(approved): raise ProductError('CONTEXT_SECRET_DENIED')
    base=dict(approved_business=approved,evidence=[])
    # Full local input digests stay in manifest custody. The model receives source/
    # document/span references without repeating the local file inventory per chunk.
    render=lambda evidence:proposal_bytes(dict(approved_business=approved,evidence=[
        {k:v for k,v in row.items() if k!='projection_inputs'} for row in evidence])).decode()
    visible=render([]);budget=_budgets(visible,request,counters)
    oracle_digests={c['criterion_id']:proposal_digest((c['expected_outcome'] or '').encode()) for c in approved['criteria']}
    omitted=[];unresolved=[];eligible={};pins={p.source_id:p for p in request.source_pins}
    exact=set(request.exact_source_ids)|set(request.required_source_ids)
    selected=set(request.selected_criterion_ids);subject=request.subject
    for d in sorted(docs,key=lambda d:(d.source_id,d.revision,document_digest(d))):
        if SECRET.search(d.source_id):
            omitted.append(dict(source_id='withheld_'+proposal_digest(d.source_id.encode())[7:23],reason='secret_metadata_denied'));continue
        reason=None;p=pins.get(d.source_id)
        if ((d.subject.project_id,d.subject.environment_id,d.subject.tenant_id) !=
                (subject.project_id,subject.environment_id,subject.tenant_id)
                or d.subject.application_id not in (applications if applications is not None else {subject.application_id})):
            reason='subject_isolation'
        elif not set(d.subject.actor_ids)<=set(subject.actor_ids) or not set(d.subject.resource_ids)<=set(subject.resource_ids): reason='identity_isolation'
        elif d.classification not in request.allowed_data_classes or d.classification=='runtime_secret':reason='disclosure_denied'
        elif p is None:reason='source_not_in_access_scope'
        elif p.revision!=d.revision:reason='superseded_version'
        elif p.document_digest!=document_digest(d):reason='source_digest_mismatch'
        elif not 0 <= (_time(request.as_of)-_time(d.observed_at)).total_seconds() <= request.max_age_seconds:reason='stale_or_future_source'
        elif d.kind=='model_output':reason='unverified_model_claim'
        elif d.kind=='lesson' and d.verification_digest not in request.verified_evidence_digests:reason='lesson_verification_missing'
        elif sensitive_content(d):reason='secret_content_denied'
        elif INJECTION.search(d.text+' '+d.reference+' '+d.selector):reason='injection_pattern_denied'
        elif d.criterion_ids and not set(d.criterion_ids)<= {c.criterion_id for c in snapshot.criteria}:reason='foreign_criterion_binding'
        if reason:
            omitted.append(dict(source_id=d.source_id,reason=reason));continue
        if d.source_id in eligible:raise ProductError('CONTEXT_SOURCE_ID_COLLISION')
        eligible[d.source_id]=d
    # Dependencies are traversed only from explicitly relevant or bound roots.
    roots=set(exact)
    roots.update(d.source_id for d in eligible.values() if selected & set(d.criterion_ids))
    required=set(request.required_source_ids);todo=list(sorted(roots));closure=set(roots)
    while todo:
        key=todo.pop();d=eligible.get(key)
        if d is None:
            if key in required or key in exact:unresolved.append('missing_source:'+key)
            continue
        for dep in d.dependencies:
            required.add(dep)
            if dep not in closure:closure.add(dep);todo.append(dep)
    visiting=set();done=set()
    def dependency_visit(key):
        if key in visiting:
            unresolved.append('cyclic_source_dependency:'+key);return
        if key in done or key not in eligible:return
        visiting.add(key)
        for child in eligible[key].dependencies:dependency_visit(child)
        visiting.remove(key);done.add(key)
    for key in sorted(roots):dependency_visit(key)
    query=_words(' '.join([r['description'] for r in approved['requirements']]+[
        ' '.join([c['action'] or '',c['expected_outcome'] or '',*c['preconditions']]) for c in approved['criteria']]))
    candidates=[]
    for d in eligible.values():
        if d.criterion_ids and not (selected&set(d.criterion_ids)) and d.source_id not in closure:
            omitted.append(dict(source_id=d.source_id,reason='unselected_criterion_evidence'));continue
        chunks=list(_chunks(d.text,request.chunk_bytes))
        has_signal=any(query&_words(text) for _,_,text in chunks)
        for start,end,text in chunks:
            score=len(query&_words(text))
            if len(chunks)>1 and score==0:
                # An exact/dependency reference still needs a representative
                # span when the domain vocabulary differs from the query.
                if has_signal or start!=0 or d.source_id not in closure:
                    omitted.append(dict(source_id=d.source_id,start_byte=start,reason='irrelevant_chunk'));continue
            if d.source_id in exact:priority=0;why='exact_reference'
            elif d.source_id in closure:priority=1;why='dependency'
            elif score>=3:priority=2;why='lexical'
            else:
                omitted.append(dict(source_id=d.source_id,start_byte=start,reason='irrelevant'));continue
            candidates.append((priority,-score,d.source_id,start,end,text,why,d))
    spans=[];evidence=[];seen=set()
    mandatory_fits=all(b['fits'] for b in budget)
    ranked=sorted(candidates,key=lambda r:r[:5])
    first={}
    for row in ranked:
        first.setdefault(row[2],row[3])
    # Cover each dependency once before spending the remaining budget on extra
    # chunks of a larger exact-reference document. No oracle is evicted.
    ranked.sort(key=lambda r:(0 if r[2] in (required|closure) and first[r[2]]==r[3] else 1, *r[:5]))
    for _,negative_score,key,start,end,text,why,d in ranked:
        duplicate=(proposal_digest(text.encode()),d.source_id,d.criterion_ids,d.subject.actor_ids,
                   d.subject.resource_ids,d.revision,d.kind,d.dependencies,d.reference,d.selector)
        if duplicate in seen:
            omitted.append(dict(source_id=key,start_byte=start,reason='exact_duplicate'));continue
        row=dict(source_id=key,document_digest=document_digest(d),source_digest=d.source_digest,revision=d.revision,
            projection_inputs=d.projection_inputs,
            reference=d.reference,selector=d.selector,representation=d.representation,start_byte=start,end_byte=end,text_digest=proposal_digest(text.encode()),text=text,
            criterion_ids=d.criterion_ids,actor_ids=d.subject.actor_ids,resource_ids=d.subject.resource_ids,dependencies=d.dependencies,
            classification=d.classification,trust='observation_not_oracle' if d.kind=='observation' else 'curated_evidence_not_oracle' if d.kind=='lesson' else 'untrusted_source',reason=why,score=-negative_score)
        trial=render([*evidence,row])
        if not mandatory_fits or not all(b['fits'] for b in _budgets(trial,request,counters)):
            omitted.append(dict(source_id=key,start_byte=start,reason='context_budget'));continue
        evidence.append(row);spans.append(ContextSpanV1.model_validate(row));seen.add(duplicate)
    included={s.source_id for s in spans}
    unresolved.extend('required_evidence_omitted:'+key for key in sorted(required-included))
    if not mandatory_fits:
        visible='';unresolved.append('mandatory_approved_content_exceeds_budget');status='blocked'
    else:
        visible=render(evidence);status='partial' if unresolved else 'ready'
    from app.task_context_contracts import AnalysisRetrievalManifestV1
    manifest_type=AnalysisRetrievalManifestV1 if request.task_type=='application_analysis' else ContextManifestV1
    return manifest_type(schema_version=1,request=request,baseline_approval_sequence=inspection.review.decision_sequence,
        request_digest=proposal_digest(proposal_bytes(request)),status=status,approved_oracle_digests=oracle_digests,
        selected_spans=spans,omissions=sorted(omitted,key=lambda r:(r['source_id'],r.get('start_byte',-1),r['reason'])),
        unresolved=sorted(set(unresolved)),budgets=_budgets(visible,request,counters),model_visible_context=visible,
        model_context_digest=proposal_digest(visible.encode()))
