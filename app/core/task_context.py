"""Exact local task reviews in existing workspace custody, never model/run grants.

Uses the existing explicit local fixture-review pattern and immutable publication.
One task identity has one finite review; revocation/expiry is terminal for that ID.
M0 and M2-R stores, schemas and decisions are read, never extended or repurposed.
"""
from datetime import datetime,timezone
from typing import Mapping

from app.baseline_contracts import _uuid,M0Error
from app.context_contracts import ContextRequestV1,SourcePinV1,KnowledgeDocumentV1
from app.core.baseline_files import read_bounded,write_export
from app.core.context_engineering import document_digest,sensitive_content,manifest_digest
from app.core.generation_proposal import proposal_bytes,proposal_digest,decode_provider_json
from app.core.lifecycle_service import authority_guards
from app.generation_contracts import GenerationError
from app.task_context_contracts import (
    TaskContextBindingV1,TaskContextReviewV1,TaskContextRevocationV1,SourceFreeEvidenceV1,
    ContextRequestV2,ContextManifestV2,TaskWitnessReferenceV1,parse_context_request,retrieval_request,
    TaskContextBindingV2,AnalysisRequestV1,AnalysisSourceV1,parse_task_binding,
)


def now():return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
def seconds(value):return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
def source_set_digest(pins):return proposal_digest(proposal_bytes(sorted((p.model_dump(mode='json') for p in pins),key=lambda p:p['source_id'])))


class TaskContextService:
    def __init__(self,workspace):self.workspace=workspace

    def _path(self,task_id,revoked=False):
        _uuid(task_id)
        return self.workspace.path(('context-task-revoked-' if revoked else 'context-task-review-')+task_id+'.json')

    def _baseline(self,request):
        self.workspace.verify()
        if request.subject.project_id!=self.workspace.binding.project.project_id:raise GenerationError('TASK_PROJECT_MISMATCH')
        current=self.workspace.baseline.inspect(request.subject.project_id,request.baseline_digest)
        if current.review.status!='approved' or current.review.active_digest!=request.baseline_digest:
            raise GenerationError('TASK_BASELINE_NOT_ACTIVE')
        return current

    @staticmethod
    def _source_free(snapshot,request,proof):
        proof=SourceFreeEvidenceV1.model_validate(proof)
        sources={s.evidence_id:s for s in snapshot.sources};ids=set(proof.baseline_source_ids)
        selected=[c for c in snapshot.criteria if c.criterion_id in request.selected_criterion_ids]
        if (not ids<=sources.keys() or len(selected)!=len(request.selected_criterion_ids)
                or any(not ids.intersection(c.source_ids) for c in selected)):
            raise GenerationError('TASK_SOURCE_FREE_EVIDENCE_REQUIRED')
        return proof

    def prepare(self,request,applications: Mapping[str,tuple[str,...]]|None=None,*,build_digest=None,source_free=None):
        """Build reviewable data. Never silently approves or infers a source-free task."""
        request=ContextRequestV1.model_validate(request)
        current=self._baseline(request)
        if sensitive_content(request):raise GenerationError('CONTEXT_SECRET_DENIED')
        if source_free is not None:
            if applications:raise GenerationError('TASK_SOURCE_FREE_INVALID')
            proof=self._source_free(current.snapshot,request,source_free);apps=();grounding=();docs=()
        else:
            from app.adapters.context_sources import task_source_plan
            selections=applications if applications is not None else {request.subject.application_id:request.selected_criterion_ids}
            apps,grounding,docs=task_source_plan(current.snapshot,request,selections);proof=None
        pins=tuple(SourcePinV1(source_id=d.source_id,revision=d.revision,document_digest=document_digest(d)) for d in docs)
        required=tuple(sorted(d.source_id for d in docs))
        request=request.model_copy(update=dict(source_pins=pins,required_source_ids=required,exact_source_ids=required))
        binding=TaskContextBindingV1(schema_version=1,request=request,build_digest=build_digest,
            applications=apps,grounding=grounding,source_set_digest=source_set_digest(pins),source_free=proof)
        self._definition(binding,current.snapshot)
        return dict(binding=binding.model_dump(mode='json'),binding_digest=proposal_digest(proposal_bytes(binding)),
                    baseline_project_sequence=current.review.project_sequence,review_required=True)

    def _definition(self,binding,snapshot):
        if sensitive_content(binding):raise GenerationError('CONTEXT_SECRET_DENIED')
        request=binding.request
        if isinstance(binding,TaskContextBindingV2):
            apps,grounding,docs=self._analysis_plan(binding.request,binding.evidence,snapshot)
        elif binding.source_free:
            self._source_free(snapshot,request,binding.source_free);apps=();grounding=();docs=()
        else:
            from app.adapters.context_sources import task_source_plan
            apps,grounding,docs=task_source_plan(snapshot,request,{a.profile_id:a.criterion_ids for a in binding.applications})
        pins=tuple(SourcePinV1(source_id=d.source_id,revision=d.revision,document_digest=document_digest(d)) for d in docs)
        required=tuple(sorted(p.source_id for p in pins))
        if binding.applications!=apps or binding.grounding!=grounding:
            raise GenerationError('TASK_PROFILE_OR_GROUNDING_CHANGED')
        if (binding.source_set_digest!=source_set_digest(pins) or source_set_digest(request.source_pins)!=source_set_digest(pins)
                or tuple(sorted(request.required_source_ids))!=required or tuple(sorted(request.exact_source_ids))!=required):
            raise GenerationError('TASK_SOURCE_SET_MISMATCH')
        if any(d.classification not in request.allowed_data_classes or sensitive_content(d) for d in docs):
            raise GenerationError('TASK_DISCLOSURE_DENIED')
        return docs

    def review(self,binding,expected_digest,review_id,expected_m0_sequence,expires_at,reason,context):
        binding=parse_task_binding(binding);_uuid(review_id)
        if context!=self.workspace.reviews.local_context():raise GenerationError('TASK_LOCAL_OPERATOR_REQUIRED')
        raw=proposal_bytes(binding);digest=proposal_digest(raw)
        if expected_digest!=digest:raise GenerationError('TASK_REVIEW_DIGEST_MISMATCH')
        with self.workspace.locked(),authority_guards(self.workspace.baseline,self.workspace.reviews):
            current=self._baseline(binding.request);self._definition(binding,current.snapshot)
            stamp=now()
            if current.review.project_sequence!=expected_m0_sequence:raise GenerationError('TASK_REVIEW_SEQUENCE_STALE')
            try:valid_expiry=0<seconds(expires_at)-seconds(stamp)<=86400
            except (TypeError,ValueError):valid_expiry=False
            if not valid_expiry:raise GenerationError('TASK_REVIEW_EXPIRY_INVALID')
            record=TaskContextReviewV1(schema_version=1,task_id=binding.request.task_id,review_id=review_id,binding_digest=digest,
                workspace_id=self.workspace.binding.workspace_id,review_store_id=self.workspace.binding.review_store_id,
                project_id=binding.request.subject.project_id,baseline_digest=binding.request.baseline_digest,
                baseline_approval_sequence=current.review.decision_sequence,baseline_project_sequence=current.review.project_sequence,
                reviewed_at=stamp,expires_at=expires_at,reviewer=context.reviewer_label,reason=reason)
            if sensitive_content(record):raise GenerationError('CONTEXT_SECRET_DENIED')
            if self._path(record.task_id).exists() or self._path(record.task_id,True).exists():raise GenerationError('TASK_ID_ALREADY_REVIEWED')
            record_raw=proposal_bytes(record);review_digest=proposal_digest(record_raw)
            request=binding.request.model_dump(mode='json');request.update(schema_version=2,task_binding_digest=digest,
                task_review_id=review_id,task_review_digest=review_digest,build_digest=binding.build_digest)
            bound_request=ContextRequestV2.model_validate(request)
            self.workspace._put_bytes(raw)
            self.workspace._put_bytes(record_raw)
            write_export(self._path(record.task_id),record_raw)
        return dict(review=record.model_dump(mode='json'),request=bound_request.model_dump(mode='json'),
                    task_review_digest=review_digest,model_effect_authorized=False,execution_authorized=False)

    def _load(self,request):
        request=parse_context_request(request)
        try:raw=read_bounded(self._path(request.task_id),1048576)
        except M0Error:raise GenerationError('TASK_REVIEW_REQUIRED') from None
        if raw!=self.workspace.get(request.task_review_digest):raise GenerationError('TASK_REVIEW_INTEGRITY_ERROR')
        record=TaskContextReviewV1.model_validate(decode_provider_json(raw,1048576))
        if (record.task_id,record.review_id,record.binding_digest,record.workspace_id,record.review_store_id,record.project_id,record.baseline_digest)!=(
                request.task_id,request.task_review_id,request.task_binding_digest,self.workspace.binding.workspace_id,
                self.workspace.binding.review_store_id,request.subject.project_id,request.baseline_digest):raise GenerationError('TASK_REVIEW_SUBJECT_MISMATCH')
        if self._path(request.task_id,True).exists():raise GenerationError('TASK_AUTHORITY_REVOKED')
        stamp=now()
        if not record.reviewed_at<=stamp<record.expires_at:raise GenerationError('TASK_AUTHORITY_EXPIRED_OR_CLOCK_UNSAFE')
        binding=parse_task_binding(decode_provider_json(self.workspace.get(record.binding_digest),1048576))
        current=self._baseline(request)
        if (current.review.project_sequence,current.review.decision_sequence)!=(record.baseline_project_sequence,record.baseline_approval_sequence):
            raise GenerationError('TASK_BASELINE_AUTHORITY_CHANGED')
        return request,binding,record,current

    @staticmethod
    def _analysis_plan(request,evidence,snapshot):
        from app.task_context_contracts import TaskApplicationV1,TaskGroundingV1
        selected=set(request.selected_criterion_ids);sources={s.evidence_id:s for s in snapshot.sources}
        criteria={c.criterion_id:c for c in snapshot.criteria};docs=[];rows=[]
        if not selected<=criteria.keys():raise GenerationError('TASK_CRITERION_PROFILE_MISMATCH')
        for row in evidence:
            d=row.document
            if (d.subject!=request.subject or d.kind not in ('api','permission','document','observation')
                    or not set(d.criterion_ids)<=selected or not d.criterion_ids
                    or d.classification not in request.allowed_data_classes):raise GenerationError('TASK_ANALYSIS_SOURCE_SCOPE')
            # Source text is the exact approved artifact, not a caller-labelled projection.
            if d.representation!='source_text' or d.source_digest!=proposal_digest(d.text.encode()):raise GenerationError('TASK_ANALYSIS_SOURCE_DIGEST')
            for key in row.baseline_source_ids:
                s=sources.get(key)
                if s is None or s.content_digest!=d.source_digest or s.reference!=d.reference or s.excerpt not in d.text:
                    raise GenerationError('TASK_BASELINE_WITNESS_MISMATCH')
            docs.append(d)
        if len({d.source_id for d in docs})!=len(docs) or sum(len(d.text.encode()) for d in docs)>65536:
            raise GenerationError('TASK_ANALYSIS_SOURCE_LIMIT')
        for key in sorted(selected):
            matching=[r for r in evidence if key in r.document.criterion_ids and set(r.baseline_source_ids)&set(criteria[key].source_ids)]
            if not matching:raise GenerationError('TASK_GROUNDING_REQUIRED')
            rows.append(TaskGroundingV1(criterion_id=key,profile_id=request.subject.application_id,
                baseline_source_ids=tuple(sorted({s for r in matching for s in r.baseline_source_ids})),
                required_source_ids=tuple(sorted(r.document.source_id for r in matching))))
        app=TaskApplicationV1(profile_id=request.subject.application_id,profile_revision='reviewed-evidence-v1',
            profile_digest=proposal_digest(proposal_bytes([r.model_dump(mode='json') for r in evidence])),criterion_ids=tuple(sorted(selected)))
        return (app,),tuple(rows),tuple(sorted(docs,key=lambda d:d.source_id))

    def prepare_analysis(self,request,evidence,policy,*,build_digest=None):
        from app.domain_contracts import DomainAssessmentPolicyV1
        request=AnalysisRequestV1.model_validate(request);current=self._baseline(request)
        evidence=tuple(AnalysisSourceV1.model_validate(r) for r in evidence)
        policy=DomainAssessmentPolicyV1.model_validate(policy)
        if sensitive_content(policy):raise GenerationError('CONTEXT_SECRET_DENIED')
        apps,grounding,docs=self._analysis_plan(request,evidence,current.snapshot)
        pins=tuple(SourcePinV1(source_id=d.source_id,revision=d.revision,document_digest=document_digest(d)) for d in docs)
        required=tuple(p.source_id for p in pins)
        request=request.model_copy(update=dict(source_pins=pins,required_source_ids=required,exact_source_ids=required))
        policy_raw=proposal_bytes(policy)
        binding=TaskContextBindingV2(schema_version=2,request=request,build_digest=build_digest,applications=apps,
            grounding=grounding,source_set_digest=source_set_digest(pins),source_free=None,evidence=evidence,
            assessment_policy_digest=proposal_digest(policy_raw))
        self._definition(binding,current.snapshot)
        self.workspace._put_bytes(policy_raw)
        return dict(binding=binding.model_dump(mode='json'),binding_digest=proposal_digest(proposal_bytes(binding)),
            baseline_project_sequence=current.review.project_sequence,review_required=True)

    def documents(self,request):
        request,binding,record,current=self._load(request)
        self._request_scope(request,binding)
        return self._definition(binding,current.snapshot)

    @staticmethod
    def _request_scope(request,binding):
        expected=binding.request;actual=retrieval_request(request)
        # Packing may only increase reserve; no scope, classification, model cap,
        # freshness clock or input budget is silently repaired or broadened.
        models={m.deployment_id:m for m in expected.models}
        if set(models)!={m.deployment_id for m in actual.models}:raise GenerationError('TASK_MODEL_SCOPE_MISMATCH')
        for m in actual.models:
            old=models[m.deployment_id]
            if m.framing_reserve<old.framing_reserve or proposal_bytes(m.model_copy(update={'framing_reserve':old.framing_reserve}))!=proposal_bytes(old):
                raise GenerationError('TASK_MODEL_SCOPE_MISMATCH')
        actual=actual.model_copy(update={'models':expected.models})
        if proposal_bytes(actual)!=proposal_bytes(expected) or request.build_digest!=binding.build_digest:
            raise GenerationError('TASK_REQUEST_SCOPE_MISMATCH')

    def admit(self,request,documents):
        request,binding,record,current=self._load(request)
        self._request_scope(request,binding)
        canonical=self._definition(binding,current.snapshot);eligible={d.source_id:d for d in canonical}
        supplied=[KnowledgeDocumentV1.model_validate(d) for d in documents]
        if len({d.source_id for d in supplied})!=len(supplied):raise GenerationError('TASK_SOURCE_SET_MISMATCH')
        for d in supplied:
            if d.source_id not in eligible or document_digest(d)!=document_digest(eligible[d.source_id]):
                raise GenerationError('TASK_SOURCE_CONTENT_CHANGED')
            if d.classification not in request.allowed_data_classes or sensitive_content(d):raise GenerationError('TASK_DISCLOSURE_DENIED')
        return request,binding,record

    def revoke(self,request,reason,context):
        request=parse_context_request(request)
        if context!=self.workspace.reviews.local_context():raise GenerationError('TASK_LOCAL_OPERATOR_REQUIRED')
        with self.workspace.locked():
            raw=read_bounded(self._path(request.task_id),1048576)
            if raw!=self.workspace.get(request.task_review_digest):raise GenerationError('TASK_REVIEW_INTEGRITY_ERROR')
            record=TaskContextReviewV1.model_validate(decode_provider_json(raw,1048576))
            if (record.review_id,record.binding_digest)!=(request.task_review_id,request.task_binding_digest):raise GenerationError('TASK_REVIEW_SUBJECT_MISMATCH')
            path=self._path(request.task_id,True)
            if path.exists():return decode_provider_json(read_bounded(path))
            revocation=TaskContextRevocationV1(schema_version=1,task_id=request.task_id,review_id=request.task_review_id,
                review_digest=request.task_review_digest,revoked_at=now(),reason=reason)
            if sensitive_content(revocation):raise GenerationError('CONTEXT_SECRET_DENIED')
            write_export(path,proposal_bytes(revocation))
            return revocation.model_dump(mode='json')

    def witnesses(self,manifest):
        """Exact attachment seam for future witnessed claims; no inference/promotion."""
        from app.core.context_engineering import assemble_context
        manifest=ContextManifestV2.model_validate(manifest)
        docs=self.documents(manifest.request)
        fresh=assemble_context(self.workspace.baseline,manifest.request,docs,workspace=self.workspace)
        if manifest_digest(fresh)!=manifest_digest(manifest) or fresh.status!='ready':raise GenerationError('TASK_SEALED_CONTEXT_CHANGED')
        digest=self.workspace._put_bytes(proposal_bytes(manifest))
        return tuple(TaskWitnessReferenceV1(schema_version=1,task_id=manifest.request.task_id,
            task_binding_digest=manifest.task_binding_digest,task_review_digest=manifest.task_review_digest,manifest_digest=digest,
            source_id=s.source_id,document_digest=s.document_digest,criterion_ids=s.criterion_ids,
            selector=s.selector,start_byte=s.start_byte,end_byte=s.end_byte,text_digest=s.text_digest) for s in manifest.selected_spans)

    def verify_witness(self,reference):
        reference=TaskWitnessReferenceV1.model_validate(reference)
        manifest=decode_provider_json(self.workspace.get(reference.manifest_digest),1048576)
        if reference not in self.witnesses(manifest):raise GenerationError('TASK_WITNESS_MISMATCH')
        return reference
