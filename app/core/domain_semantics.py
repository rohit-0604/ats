"""Bounded, attributable representation normalization before the existing assessor.

No LLM judge, approximate similarity, actor substitution, polarity changes, missing
obligation completion or privilege invention. Unsupported prose still needs review.
"""
import json
import re
from app.domain_contracts import DomainAtomV1,DomainProposalV1,DomainEvidenceV1
from app.domain_semantic_contracts import parse_domain_policy
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.domain_assessment import assess_domain
from app.generation_contracts import GenerationError


def canonical_atom(atom):
    value=DomainAtomV1.model_validate(atom).model_dump(mode='json')
    term=lambda text:' '.join(text.casefold().split())
    for name in ('subject','predicate','object'):value[name]=term(value[name])
    value['predicate']=re.sub(r'[_-]+',' ',value['predicate'])
    aliases={
        'permission':{'can':'may','is allowed to':'may'},
        'workflow':{'needs':'requires'},
        'identifier':{'id type':'identifier','identifier type':'identifier'},
    }
    value['predicate']=aliases.get(value['kind'],{}).get(value['predicate'],value['predicate'])
    if value['kind']=='identifier' and value['predicate'] in ('identifier','scalar'):
        value['object']={'integer id':'integer','string id':'string'}.get(value['object'],value['object'])
    if value['kind']=='workflow' and value['predicate']=='requires':
        value['object']=re.sub(r'\bwrite (?:rights|access)\b','write permission',value['object'])
    if value['kind']=='permission' and value['predicate']=='may':
        value['object']=re.sub(r'\b(tasks|articles|projects)$',lambda m:m[0][:-1],value['object'])
    return value


def assess_domain_policy(proposal,evidence,policy):
    policy=parse_domain_policy(policy)
    if policy.schema_version==1:return assess_domain(proposal,evidence,policy)
    original=DomainProposalV1.model_validate(proposal)
    evidence=DomainEvidenceV1.model_validate(evidence)
    p=original.model_dump(mode='json');e=evidence.model_dump(mode='json');rules=policy.model_dump(mode='json')
    changes=[]
    for label,rows in [('claim',p['claims']),('observation',e['observations']),('obligation',rules['obligations'])]:
        for row in rows:
            normalized=canonical_atom(row['atom'])
            if normalized!=row['atom']:
                changes.append(dict(kind=label,identity=row.get('claim_id',row.get('observation_id',row.get('obligation_id'))),original=row['atom'],canonical=normalized))
            row['atom']=normalized
    rules.pop('normalization_profile');rules['schema_version']=1
    result=assess_domain(p,e,rules)
    result['normalization']=dict(profile=policy.normalization_profile,original_proposal_digest=proposal_digest(proposal_bytes(original)),
        canonical_proposal_digest=proposal_digest(proposal_bytes(p)),transformations=changes)
    result['limitation']='Finite actor/polarity-preserving term equivalences only; novel semantic paraphrases require explicit grounded adjudication. No general entailment claim.'
    return result


def exact_quote_witnesses(manifest,source_id,quote):
    """Resolve a literal decoded JSON string to its exact original JSON field.

    Complete documents are reconstructed only from contiguous manifest spans.
    The quote must occur verbatim in a JSON string value, never an approximate
    paraphrase. Return exact source byte ranges/digests, without editing the quote.
    """
    from app.core.domain_evidence import _json_ranges
    spans=sorted((s for s in manifest['selected_spans'] if s['source_id']==source_id),key=lambda s:s['start_byte'])
    if not spans or spans[0]['start_byte']!=0 or any(a['end_byte']!=b['start_byte'] for a,b in zip(spans,spans[1:])):
        raise GenerationError('ADVISORY_WITNESS_INVALID')
    text=''.join(s['text'] for s in spans);raw=text.encode();found=[]
    if quote in text:
        start=raw.index(quote.encode());found.append(dict(representation='source_bytes',selector='/',start_byte=start,
            end_byte=start+len(quote.encode()),source_text_digest=proposal_digest(raw)))
    else:
        try:
            data=json.loads(text);ranges=_json_ranges(text)
        except (ValueError,IndexError):raise GenerationError('ADVISORY_WITNESS_INVALID') from None
        def visit(value,pointer=''):
            if isinstance(value,str) and quote in value:
                begin,end=ranges[pointer];piece=text[begin:end]
                found.append(dict(representation='decoded_json_string',selector=pointer,start_byte=len(text[:begin].encode()),
                    end_byte=len(text[:end].encode()),field_digest=proposal_digest(piece.encode()),source_text_digest=proposal_digest(raw)))
            elif isinstance(value,dict):
                for key,child in value.items():visit(child,pointer+'/'+key.replace('~','~0').replace('/','~1'))
            elif isinstance(value,list):
                for index,child in enumerate(value):visit(child,pointer+'/'+str(index))
        visit(data)
    if not found:raise GenerationError('ADVISORY_WITNESS_INVALID')
    return [dict(row,source_id=source_id,quote_digest=proposal_digest(quote.encode()),semantic_approval=False) for row in found]
