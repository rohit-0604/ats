"""Independent fixed-label retrieval evaluator. Does not import the retriever/ranker."""
import hashlib,json
from datetime import datetime


def _digest(raw):return 'sha256:'+hashlib.sha256(raw).hexdigest()
def _canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()


def evaluate_context(manifest, *, snapshot, expected_criteria, required_sources, forbidden_sources, documents, baseline_text=None,expected_request=None):
    expected={c.criterion_id:c.expected_outcome for c in snapshot.criteria if c.criterion_id in expected_criteria}
    if baseline_text is not None:
        data=json.loads(baseline_text);rows=data['baseline']['criteria'];sources=[];spans=[];text=baseline_text
    else:
        text=manifest.model_visible_context;data=json.loads(text) if text else {};rows=data.get('approved_business',{}).get('criteria',[])
        spans=list(manifest.selected_spans);sources=sorted({s.source_id for s in spans})
    actual={r['criterion_id']:r['expected_outcome'] for r in rows}
    correct=sum(actual.get(k)==v for k,v in expected.items())
    index={_digest(_canonical(d.model_dump(mode='json'))):d for d in documents};invalid=[]
    if manifest is not None:
        if expected_request is not None and _canonical(manifest.request.model_dump(mode='json'))!=_canonical(expected_request.model_dump(mode='json')):
            invalid.append('request_binding_mismatch')
        if _canonical(data.get('evidence',[]))!=_canonical([s.model_dump(mode='json',exclude={'projection_inputs'}) for s in spans]):invalid.append('model_view_evidence_mismatch')
        pins={p.source_id:p for p in manifest.request.source_pins}
    for s in spans:
        d=index.get(s.document_digest)
        if d is None:invalid.append(s.source_id);continue
        original=d.text.encode()[s.start_byte:s.end_byte]
        pin=pins.get(s.source_id)
        age=(datetime.fromisoformat(manifest.request.as_of.replace('Z','+00:00'))-datetime.fromisoformat(d.observed_at.replace('Z','+00:00'))).total_seconds()
        trust={'observation':'observation_not_oracle','lesson':'curated_evidence_not_oracle'}.get(d.kind,'untrusted_source')
        if (s.text.encode()!=original or s.text_digest!=_digest(original) or s.document_digest!=_digest(_canonical(d.model_dump(mode='json')))
                or s.revision!=d.revision or s.source_digest!=d.source_digest
                or s.projection_inputs!=d.projection_inputs
                or s.reference!=d.reference or s.selector!=d.selector or s.representation!=d.representation or s.trust!=trust or s.criterion_ids!=d.criterion_ids
                or s.actor_ids!=d.subject.actor_ids or s.resource_ids!=d.subject.resource_ids or s.dependencies!=d.dependencies or s.classification!=d.classification
                or pin is None or pin.revision!=d.revision or pin.document_digest!=s.document_digest
                or not 0<=age<=manifest.request.max_age_seconds or d.classification not in manifest.request.allowed_data_classes
                or d.kind=='model_output'
                or (d.subject.project_id,d.subject.application_id,d.subject.environment_id,d.subject.tenant_id)!=(
                    manifest.request.subject.project_id,manifest.request.subject.application_id,manifest.request.subject.environment_id,manifest.request.subject.tenant_id)
                or not set(d.subject.actor_ids)<=set(manifest.request.subject.actor_ids)
                or not set(d.subject.resource_ids)<=set(manifest.request.subject.resource_ids)
                or not set(s.criterion_ids)<={c.criterion_id for c in snapshot.criteria}):invalid.append(s.source_id)
    required=set(required_sources)
    return dict(required_evidence_found=len(required&set(sources)),required_evidence_total=len(required),
        required_evidence_recall=len(required&set(sources))/len(required) if required else 1,
        labeled_irrelevant_sources=sorted(set(sources)&set(forbidden_sources)),
        additional_nonrequired_sources=sorted(set(sources)-required),invalid_source_bindings=invalid,
        oracles_preserved=correct,oracle_total=len(expected),oracle_preservation=correct==len(expected),
        extra_criterion_ids=sorted(set(actual)-set(expected)),context_utf8_bytes=len(text.encode()),
        measurement='UTF-8 byte upper bound; not actual model tokens',selected_sources=sources,
        blocked=False if baseline_text is not None else manifest.status=='blocked')
