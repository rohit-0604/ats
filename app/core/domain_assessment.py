"""Independent atom/obligation assessor. No extractor, prompts or fixture imports.

Exact evidence-grounding and separately reviewed interpretation inventory, not a
general natural-language entailment judge or model-confidence calibration.
"""
from app.domain_contracts import DomainProposalV1,DomainEvidenceV1,DomainAssessmentPolicyV1


def atom_key(atom):return tuple(' '.join(str(v).casefold().split()) for v in (atom.kind,atom.subject,atom.predicate,atom.object))+ (atom.negative,)


def assess_domain(proposal,evidence,policy):
    proposal=DomainProposalV1.model_validate(proposal);evidence=DomainEvidenceV1.model_validate(evidence)
    policy=DomainAssessmentPolicyV1.model_validate(policy)
    observations={o.observation_id:o for o in evidence.observations};verdicts={};found=set();unsupported=[]
    for claim in proposal.claims:
        target=atom_key(claim.atom);support=[observations[k] for k in claim.supporting_observation_ids if k in observations]
        conflict=[observations[k] for k in claim.conflicting_observation_ids if k in observations]
        valid=len(support)==len(claim.supporting_observation_ids) and len(conflict)==len(claim.conflicting_observation_ids)
        matching=[o for o in policy.obligations if atom_key(o.atom)==target and o.epistemic==claim.epistemic]
        opposed=any(atom_key(o.atom)==target[:-1]+(not target[-1],) for o in observations.values())
        def covers(quotes,rows):return all(any(q in row.quote for row in rows) for q in quotes)
        if claim.epistemic=='unknown':
            valid=valid and claim.atom.object=='unknown' and not support and not conflict and bool(claim.missing_evidence)
            valid=valid and not any(atom_key(o.atom)[:3]==target[:3] and o.atom.object!='unknown' for o in observations.values())
        elif claim.epistemic=='explicit':
            licensed=any(o.supporting_quotes and covers(o.supporting_quotes,support) for o in matching)
            valid=valid and bool(support) and all(atom_key(o.atom)==target or o.atom.predicate=='quoted_statement' and licensed for o in support) and not conflict
            # A known opposite source statement cannot be hidden by calling this a fact.
            valid=valid and not opposed
        elif claim.epistemic=='contradicted':
            valid=valid and bool(support) and bool(conflict) and bool(claim.missing_evidence)
            valid=valid and all(atom_key(o.atom)==target for o in support) and all(atom_key(o.atom)==target[:-1]+(not target[-1],) for o in conflict)
        else:
            valid=valid and len(support)>=2 and not conflict and not opposed and any(len(o.supporting_quotes)>=2 and covers(o.supporting_quotes,support) for o in matching)
        if valid:
            found.update(o.obligation_id for o in matching if covers(o.supporting_quotes,support) and covers(o.conflicting_quotes,conflict))
        else:unsupported.append(claim.claim_id)
        verdicts[claim.claim_id]=dict(grounded=bool(valid),epistemic=claim.epistemic,
            confidence='model_self_report_unqualified' if claim.confidence_provenance=='model_self_report' else 'source_parse_or_operator_provenance_only')
    missing=[o.obligation_id for o in policy.obligations if o.required and o.obligation_id not in found]
    total=len(proposal.claims);supported=total-len(unsupported);required=sum(o.required for o in policy.obligations)
    return dict(schema_version=1,verdicts=verdicts,unsupported_claim_ids=unsupported,missed_obligation_ids=missing,
        supported_claim_precision=supported/total,supported_obligation_recall=(required-len(missing))/required if required else None,
        contradictions_correct=sum(c.epistemic=='contradicted' and verdicts[c.claim_id]['grounded'] for c in proposal.claims),
        abstentions_correct=sum(c.epistemic=='unknown' and verdicts[c.claim_id]['grounded'] for c in proposal.claims),
        provenance_valid=not any(k not in observations for c in proposal.claims for k in (*c.supporting_observation_ids,*c.conflicting_observation_ids)),
        status='rejected' if unsupported else 'incomplete' if missing else 'reviewable',
        limitation='Finite normalized atoms and independently supplied obligation labels; novel valid inferences require adjudication, not automatic acceptance.',
        approval_issued=False,execution_authorized=False)
