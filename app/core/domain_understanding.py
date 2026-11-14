"""Working witnessed domain proposal service over existing task/V2 custody."""
from app.domain_contracts import DomainProposalV1,DomainAssessmentPolicyV1,DomainAdjudicationV1
from app.task_context_contracts import TaskContextBindingV2,ContextManifestV2
from app.core.generation_proposal import proposal_bytes,proposal_digest,decode_provider_json
from app.core.baseline_files import read_bounded,write_export
from app.core.context_engineering import assemble_context,sensitive_content
from app.core.task_context import TaskContextService
from app.core.domain_evidence import extract_evidence,deterministic_proposal
from app.core.domain_assessment import assess_domain
from app.core.domain_semantics import assess_domain_policy
from app.domain_semantic_contracts import parse_domain_policy
from app.generation_contracts import GenerationError
from app.plan_contracts import PlanError


class DomainUnderstanding:
    def __init__(self,workspace):self.workspace=workspace;self.tasks=TaskContextService(workspace)

    def _json(self,digest):return decode_provider_json(self.workspace.get(digest),1048576)

    def _proposal_view(self,digest):
        value=self._json(digest)
        return dict(withheld='recognized_sensitive_content',raw_proposal_digest=digest) if sensitive_content(value) else value

    def _path(self,digest,prefix='domain-proposal-'):
        from app.baseline_contracts import Digest
        from pydantic import TypeAdapter
        TypeAdapter(Digest).validate_python(digest)
        return self.workspace.path(prefix+digest[7:]+'.json')

    def evidence(self,manifest):
        manifest=ContextManifestV2.model_validate(manifest)
        if manifest.request.task_type!='application_analysis':raise GenerationError('DOMAIN_TASK_REQUIRED')
        req,binding,_,_=self.tasks._load(manifest.request)
        if not isinstance(binding,TaskContextBindingV2):raise GenerationError('DOMAIN_ANALYSIS_BINDING_REQUIRED')
        documents=self.tasks.documents(req)
        lengths={d.source_id:len(d.text.encode()) for d in documents}
        if manifest.status!='ready' or any(max((s.end_byte for s in manifest.selected_spans if s.source_id==key),default=0)!=n for key,n in lengths.items()):
            raise GenerationError('DOMAIN_EVIDENCE_INCOMPLETE')
        witnesses=self.tasks.witnesses(manifest)
        return extract_evidence(manifest,witnesses)

    def policy(self,manifest,evidence):
        _,binding,_,_=self.tasks._load(manifest.request)
        policy=parse_domain_policy(self._json(binding.assessment_policy_digest))
        # Labels stay out of the model wire; an unsupported label is not authority.
        quotes=[o.quote for o in evidence.observations]
        for rule in policy.obligations:
            if rule.epistemic=='inferred' and len(rule.supporting_quotes)<2:raise GenerationError('DOMAIN_POLICY_EVIDENCE_REQUIRED')
            if rule.epistemic!='unknown' and not rule.supporting_quotes:raise GenerationError('DOMAIN_POLICY_EVIDENCE_REQUIRED')
            if any(not any(q in text for text in quotes) for q in (*rule.supporting_quotes,*rule.conflicting_quotes)):
                raise GenerationError('DOMAIN_POLICY_EVIDENCE_REQUIRED')
        return policy

    def prepare(self,request):
        docs=self.tasks.documents(request)
        manifest=assemble_context(self.workspace.baseline,request,docs,workspace=self.workspace)
        evidence=self.evidence(manifest);self.policy(manifest,evidence)
        proposal=deterministic_proposal(manifest,evidence)
        return self.assess(manifest,evidence,proposal,origin='deterministic_source_extraction')

    def assess(self,manifest,evidence,value,*,origin,model_identity=None,raw_response_digest=None):
        if sensitive_content(model_identity):raise GenerationError('CONTEXT_SECRET_DENIED')
        manifest=ContextManifestV2.model_validate(manifest)
        fresh=self.evidence(manifest)
        if proposal_bytes(fresh)!=proposal_bytes(evidence):raise GenerationError('DOMAIN_EVIDENCE_CHANGED')
        evidence_digest=self.workspace._put_bytes(proposal_bytes(evidence));raw=proposal_bytes(value)
        digest=self.workspace._put_bytes(raw)
        policy=self.policy(manifest,evidence)
        try:
            if sensitive_content(value):raise GenerationError('CONTEXT_SECRET_DENIED')
            proposal=DomainProposalV1.model_validate(value)
            if (proposal.task_id,proposal.task_binding_digest,proposal.manifest_digest,proposal.application_id,proposal.build_digest)!=(
                    manifest.request.task_id,manifest.task_binding_digest,evidence.manifest_digest,manifest.request.subject.application_id,manifest.request.build_digest):
                raise GenerationError('DOMAIN_PROPOSAL_SCOPE_MISMATCH')
            report=assess_domain_policy(proposal,evidence,policy)
            if origin in ('controlled_ai_response','native_model_response','native_fixture_response'):
                for verdict in report['verdicts'].values():verdict['confidence']='model_self_report_unqualified'
            report['confidence_authority']='Observed source grounding and host-recorded origin only; model confidence/provenance declarations never calibrate or authorize.'
        except (PlanError,GenerationError) as error:
            report=dict(schema_version=1,status='rejected',reason=error.code,unsupported_claim_ids=[],missed_obligation_ids=[],approval_issued=False,execution_authorized=False)
        receipt=dict(schema_version=1,task_id=manifest.request.task_id,task_binding_digest=manifest.task_binding_digest,
            task_review_digest=manifest.task_review_digest,manifest_digest=evidence.manifest_digest,evidence_digest=evidence_digest,
            proposal_digest=digest,proposal_version=1,assessment_policy_digest=proposal_digest(proposal_bytes(policy)),
            origin=origin,model_identity=model_identity,raw_response_digest=raw_response_digest,evaluation=report,
            approval_issued=False,execution_authorized=False)
        receipt_digest=self.workspace._put_bytes(proposal_bytes(receipt))
        path=self.workspace.path('domain-proposal-'+digest[7:]+'-'+receipt_digest[7:]+'.json')
        if path.exists():
            if read_bounded(path)!=proposal_bytes(receipt):raise GenerationError('DOMAIN_RECEIPT_CONFLICT')
        else:write_export(path,proposal_bytes(receipt))
        return dict(proposal_digest=digest,assessment_digest=receipt_digest,receipt=receipt,proposal=self._proposal_view(digest),
            stage='domain_review_required' if report['status']=='reviewable' else 'domain_evidence_required')

    def inspect(self,digest,assessment_digest=None):
        self._path(digest)  # Strict digest validation before glob/path construction.
        paths=sorted(self.workspace.root.glob('domain-proposal-'+digest[7:]+'-*.json'))
        if assessment_digest is not None:
            self._path(assessment_digest)
            paths=[self.workspace.path('domain-proposal-'+digest[7:]+'-'+assessment_digest[7:]+'.json')]
        if not paths:raise GenerationError('DOMAIN_ASSESSMENT_REQUIRED')
        if len(paths)>1:
            assessments=[]
            for path in paths:
                raw=read_bounded(path);child=self.inspect(digest,proposal_digest(raw))
                assessments.append(dict(assessment_digest=child['assessment_digest'],receipt=child['receipt']))
            return dict(proposal_digest=digest,proposal=self._proposal_view(digest),assessment_digest=None,receipt=None,assessments=assessments)
        receipt=decode_provider_json(read_bounded(paths[0]),1048576)
        if sensitive_content(receipt):raise GenerationError('CONTEXT_SECRET_DENIED')
        custody=self.workspace.get(proposal_digest(proposal_bytes(receipt)))
        if custody!=proposal_bytes(receipt) or receipt['proposal_digest']!=digest:raise GenerationError('DOMAIN_RECEIPT_INTEGRITY')
        result=dict(proposal_digest=digest,assessment_digest=proposal_digest(custody),receipt=receipt,proposal=self._proposal_view(digest),adjudication=None)
        path=self._path(digest,'domain-adjudication-')
        if path.exists():
            raw=read_bounded(path);self.workspace.get(proposal_digest(raw))
            result['adjudication']=DomainAdjudicationV1.model_validate(decode_provider_json(raw)).model_dump(mode='json')
        return result

    def adjudicate(self,digest,expected_assessment,decisions,reason,context):
        if context!=self.workspace.reviews.local_context():raise GenerationError('TASK_LOCAL_OPERATOR_REQUIRED')
        with self.workspace.locked():
            current=self.inspect(digest,expected_assessment);receipt=current['receipt']
            manifest=ContextManifestV2.model_validate(self._json(receipt['manifest_digest']))
            evidence=self.evidence(manifest)
            if current['assessment_digest']!=expected_assessment:raise GenerationError('DOMAIN_ASSESSMENT_CHANGED')
            proposal=DomainProposalV1.model_validate(current['proposal'])
            if set(decisions)!={c.claim_id for c in proposal.claims}:raise GenerationError('DOMAIN_ADJUDICATION_INCOMPLETE')
            report=assess_domain_policy(proposal,evidence,self.policy(manifest,evidence))
            if any(value=='accept_advisory' and (not report['verdicts'][key]['grounded'] or next(c for c in proposal.claims if c.claim_id==key).epistemic in ('unknown','contradicted')) for key,value in decisions.items()):
                raise GenerationError('DOMAIN_UNSUPPORTED_ADJUDICATION')
            record=DomainAdjudicationV1(schema_version=1,proposal_digest=digest,assessment_digest=expected_assessment,
                task_review_digest=manifest.task_review_digest,reviewer=context.reviewer_label,decisions=decisions,reason=reason)
            if sensitive_content(record):raise GenerationError('CONTEXT_SECRET_DENIED')
            raw=proposal_bytes(record);self.workspace._put_bytes(raw);path=self._path(digest,'domain-adjudication-')
            if path.exists():
                if read_bounded(path)!=raw:raise GenerationError('DOMAIN_ALREADY_ADJUDICATED')
            else:write_export(path,raw)
            return record.model_dump(mode='json')

    def advisory(self,digest):
        path=self._path(digest,'domain-adjudication-')
        if not path.exists():raise GenerationError('DOMAIN_ADJUDICATION_REQUIRED')
        record=DomainAdjudicationV1.model_validate(decode_provider_json(read_bounded(path)))
        current=self.inspect(digest,record.assessment_digest)
        manifest=ContextManifestV2.model_validate(self._json(current['receipt']['manifest_digest']))
        fresh=self.evidence(manifest)
        if proposal_digest(proposal_bytes(fresh))!=current['receipt']['evidence_digest']:raise GenerationError('DOMAIN_EVIDENCE_CHANGED')
        proposal=DomainProposalV1.model_validate(current['proposal'])
        accepted=current['adjudication']['decisions']
        report=assess_domain_policy(proposal,fresh,self.policy(manifest,fresh))
        if any(value=='accept_advisory' and not report['verdicts'][key]['grounded'] for key,value in accepted.items()):
            raise GenerationError('DOMAIN_UNSUPPORTED_ADJUDICATION')
        return dict(schema_version=1,proposal_digest=digest,task_binding_digest=proposal.task_binding_digest,
            claims=[c.model_dump(mode='json') for c in proposal.claims if accepted[c.claim_id]=='accept_advisory'],
            authority='reviewed_advisory_only_separate_M0_revision_required',approval_issued=False,execution_authorized=False)
