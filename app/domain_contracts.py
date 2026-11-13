"""Non-authorizing application-analysis proposals and exact assessment receipts."""
from typing import Annotated,Literal
from pydantic import Field,model_validator
from app.baseline_contracts import Digest,SourceKey,UUIDText,ShortText
from app.plan_contracts import PlanModel
from app.task_context_contracts import TaskWitnessReferenceV1
from app.generation_contracts import GenerationError

Kind=Literal['purpose','actor','permission','entity','identifier','relationship','workflow','state','transition','invariant','integration','testing_risk','unknown']
Term=Annotated[str,Field(min_length=1,max_length=512)]


class DomainAtomV1(PlanModel):
    kind: Kind
    subject: Term
    predicate: Term
    object: Term
    negative: bool=False


class DomainObservationV1(PlanModel):
    observation_id: SourceKey
    atom: DomainAtomV1
    source_id: SourceKey
    selector: Term
    quote: Annotated[str,Field(min_length=1,max_length=65536)]
    witness_ids: Annotated[tuple[SourceKey,...],Field(min_length=1,max_length=64)]
    extraction: Literal['json_field','documented_sentence','api_structure']


class DomainClaimV1(PlanModel):
    claim_id: SourceKey
    atom: DomainAtomV1
    epistemic: Literal['explicit','inferred','contradicted','unknown']
    supporting_observation_ids: tuple[SourceKey,...]
    conflicting_observation_ids: tuple[SourceKey,...]
    missing_evidence: tuple[Term,...]
    reasoning: Term
    confidence_provenance: Literal['deterministic_source_parse','operator_authored','model_self_report','unscored']
    reported_confidence: Annotated[float,Field(ge=0,le=1)]|None=None
    review_status: Literal['pending_review']='pending_review'

    @model_validator(mode='after')
    def references(self):
        for ids in (self.supporting_observation_ids,self.conflicting_observation_ids):
            if len(ids)!=len(set(ids)):raise GenerationError('DOMAIN_DUPLICATE_REFERENCE')
        if self.epistemic=='unknown' and (self.supporting_observation_ids or self.conflicting_observation_ids or not self.missing_evidence):
            raise GenerationError('DOMAIN_ABSTENTION_INVALID')
        if self.epistemic=='inferred' and len(self.supporting_observation_ids)<2:raise GenerationError('DOMAIN_INFERENCE_EVIDENCE_REQUIRED')
        return self


class DomainProposalV1(PlanModel):
    schema_version: Literal[1]
    task_id: UUIDText
    task_binding_digest: Digest
    manifest_digest: Digest
    application_id: SourceKey
    build_digest: Digest|None
    claims: Annotated[tuple[DomainClaimV1,...],Field(min_length=1,max_length=128)]
    approval_issued: Literal[False]=False
    execution_authorized: Literal[False]=False

    @model_validator(mode='after')
    def unique(self):
        if len({c.claim_id for c in self.claims})!=len(self.claims):raise GenerationError('DOMAIN_DUPLICATE_CLAIM')
        return self


class DomainObligationV1(PlanModel):
    obligation_id: SourceKey
    atom: DomainAtomV1
    epistemic: Literal['explicit','inferred','contradicted','unknown']
    supporting_quotes: tuple[Term,...]
    conflicting_quotes: tuple[Term,...]
    required: bool=True

    @model_validator(mode='after')
    def distinct_premises(self):
        for quotes in (self.supporting_quotes,self.conflicting_quotes):
            normalized=[' '.join(q.split()) for q in quotes]
            if any(not q for q in normalized) or len(normalized)!=len(set(normalized)):
                raise GenerationError('DOMAIN_DUPLICATE_PREMISE')
        return self


class DomainAssessmentPolicyV1(PlanModel):
    schema_version: Literal[1]
    provenance: ShortText
    obligations: Annotated[tuple[DomainObligationV1,...],Field(min_length=1,max_length=128)]

    @model_validator(mode='after')
    def unique(self):
        if len({o.obligation_id for o in self.obligations})!=len(self.obligations):raise GenerationError('DOMAIN_DUPLICATE_OBLIGATION')
        return self


class DomainEvidenceV1(PlanModel):
    schema_version: Literal[1]
    task_id: UUIDText
    manifest_digest: Digest
    witnesses: Annotated[dict[SourceKey,TaskWitnessReferenceV1],Field(max_length=128)]
    observations: Annotated[tuple[DomainObservationV1,...],Field(max_length=512)]
    limitations: tuple[Term,...]


class DomainAdjudicationV1(PlanModel):
    schema_version: Literal[1]
    proposal_digest: Digest
    assessment_digest: Digest
    task_review_digest: Digest
    reviewer: ShortText
    decisions: dict[SourceKey,Literal['accept_advisory','reject','needs_evidence']]
    reason: ShortText
    approval_issued: Literal[False]=False
    execution_authorized: Literal[False]=False
