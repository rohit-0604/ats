"""Finite source grammars and API structure extraction; never business inference.

No application names, benchmark labels, network, model or historical memory inputs.
Unrecognized prose is retained as evidence and explicitly left uninterpreted.
"""
import json,re
from app.domain_contracts import DomainAtomV1,DomainObservationV1,DomainEvidenceV1,DomainProposalV1,DomainClaimV1
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.generation_contracts import GenerationError


def key(prefix,value):return prefix+proposal_digest(proposal_bytes(value))[7:31]


def _json_ranges(text):
    """Exact JSON-pointer field/container spans, including object property names.

    Uses the standard decoder, not an executing template or application parser.
    Source size/depth is already bounded by task/M0 admission.
    """
    decoder=json.JSONDecoder();ranges={}
    def whitespace(i):
        while i<len(text) and text[i].isspace():i+=1
        return i
    def scan(i,pointer):
        i=whitespace(i);start=i
        if text[i]=='{':
            i=whitespace(i+1)
            while text[i]!='}':
                field_start=i;name,end=decoder.raw_decode(text,i);i=whitespace(end)
                if not isinstance(name,str) or text[i]!=':':raise ValueError()
                child=pointer+'/'+name.replace('~','~0').replace('/','~1')
                i=scan(i+1,child);ranges[child]=(field_start,i);i=whitespace(i)
                if text[i]==',':i=whitespace(i+1)
                elif text[i]!='}':raise ValueError()
            i+=1
        elif text[i]=='[':
            i=whitespace(i+1);index=0
            while text[i]!=']':
                i=scan(i,pointer+'/'+str(index));index+=1;i=whitespace(i)
                if text[i]==',':i=whitespace(i+1)
                elif text[i]!=']':raise ValueError()
            i+=1
        else:_,i=decoder.raw_decode(text,i)
        ranges[pointer]=(start,i);return i
    end=scan(0,'')
    if whitespace(end)!=len(text):raise ValueError()
    return ranges


def extract_evidence(manifest,witnesses):
    refs={key('w_',w):w for w in witnesses};observations={};unparsed=0
    grouped={}
    for span in manifest.selected_spans:grouped.setdefault(span.source_id,[]).append(span)
    for source,spans in sorted(grouped.items()):
        spans=sorted(spans,key=lambda s:s.start_byte)
        if spans[0].start_byte!=0 or any(a.end_byte!=b.start_byte for a,b in zip(spans,spans[1:])):
            raise GenerationError('DOMAIN_EVIDENCE_INCOMPLETE')
        text=''.join(s.text for s in spans)
        try:parsed=json.loads(text);ranges=_json_ranges(text)
        except (json.JSONDecodeError,ValueError,IndexError):parsed=None;ranges={}
        def add(kind,subject,predicate,obj,quote,selector,mode='json_field',negative=False):
            atom=DomainAtomV1(kind=kind,subject=str(subject),predicate=predicate,object=str(obj),negative=negative)
            if selector in ranges:
                char_start,char_end=ranges[selector];quote=text[char_start:char_end];start=len(text[:char_start].encode())
            else:
                if quote not in text:raise GenerationError('DOMAIN_QUOTE_NOT_EXACT')
                start=text.encode().find(quote.encode())
            end=start+len(quote.encode())
            ids=tuple(k for k,w in refs.items() if w.source_id==source and w.start_byte<end and w.end_byte>start)
            row=dict(atom=atom.model_dump(mode='json'),source_id=source,selector=selector,quote=quote,witness_ids=ids,extraction=mode)
            oid=key('o_',row);observations[oid]=DomainObservationV1(observation_id=oid,**row)
        def literal(value):
            for q in (json.dumps(value,ensure_ascii=False),json.dumps(value),str(value)):
                if q in text:return q
            return text
        def sentences(value,selector):
            nonlocal unparsed
            patterns=[
                (r'Purpose: (.+)\.',lambda m:('purpose','application','purpose',m[1],False)),
                (r'Actor ([\w-]+) is a ([\w-]+)\.',lambda m:('actor',m[1],'role',m[2],False)),
                (r'Actor ([\w-]+) (can|cannot) (.+)\.',lambda m:('permission',m[1],'may',m[3],m[2]=='cannot')),
                (r'Entity ([\w-]+) uses ([\w-]+) identifiers\.',lambda m:('identifier',m[1],'identifier',m[2],False)),
                (r'Entity ([\w-]+) belongs to ([\w-]+)\.',lambda m:('relationship',m[1],'belongs_to',m[2],False)),
                (r'Workflow ([\w-]+) requires ([\w-]+)\.',lambda m:('workflow',m[1],'requires',m[2],False)),
                (r'State ([\w-]+) transitions to ([\w-]+)\.',lambda m:('transition',m[1],'transitions_to',m[2],False)),
                (r'Invariant: (.+) must (not )?(.+)\.',lambda m:('invariant',m[1],'must',m[3],bool(m[2]))),
                (r'Integration ([\w-]+) uses (.+)\.',lambda m:('integration',m[1],'uses',m[2],False)),
            ]
            # Deliberately finite controlled prose; no category stereotypes.
            for sentence in re.split(r'(?<=\.)\s+|\n',value):
                sentence=sentence.strip()
                if not sentence:continue
                for pattern,convert in patterns:
                    match=re.fullmatch(pattern,sentence)
                    if match:
                        kind,s,p,o,negative=convert(match)
                        add(kind,s,p,o,literal(sentence),selector,'documented_sentence',negative)
                        if kind=='transition':
                            add('state',s,'documented_state','true',literal(sentence),selector,'documented_sentence')
                            add('state',o,'documented_state','true',literal(sentence),selector,'documented_sentence')
                        break
                else:
                    unparsed+=1
                    if len(sentence)>=12 and ' ' in sentence:
                        add('unknown','source','quoted_statement',sentence[:512],literal(sentence),selector,'json_field')
        def walk(value,pointer=''):
            if isinstance(value,dict):
                scheme_key='authorization_scheme' if 'authorization_scheme' in value else 'authentication'
                scheme=value.get(scheme_key)
                if isinstance(scheme,str):
                    add('integration','authentication','scheme',scheme,literal(scheme),pointer+'/'+scheme_key)
                resources=value.get('resource_contracts',[]);bindings=value.get('bindings',[])
                resources=resources if isinstance(resources,list) else []
                bindings=bindings if isinstance(bindings,list) else []
                resource_rows=[(r,pointer+'/resource_contracts/'+str(i)) for i,r in enumerate(resources)]
                resource_rows += [(b,pointer+'/bindings/'+str(i)) for i,b in enumerate(bindings) if isinstance(b,dict) and b.get('kind')=='resource']
                for resource,resource_pointer in resource_rows:
                    if isinstance(resource,dict) and isinstance(resource.get('key'),str) and isinstance(resource.get('scalar'),str):
                        add('identifier',resource['key'],'scalar',resource['scalar'],literal(resource['key']),resource_pointer)
                if all(isinstance(value.get(k),str) for k in ('key','method','path','effect')):
                    add('workflow',value['key'],'endpoint',value['method']+' '+value['path'],literal(value['path']),pointer,'api_structure')
                    add('entity',value['key'],'effect',value['effect'],literal(value['effect']),pointer+'/effect','api_structure')
                    def fields(body,parents=()):
                        if not isinstance(body,dict):return
                        for name,child in body.items():
                            if isinstance(child,dict):fields(child,(*parents,name))
                            else:add('relationship',value['key'],'request_field','.'.join((*parents,name)),literal(name),pointer+'/body','api_structure')
                    fields(value.get('body',{}))
                if isinstance(value.get('paths'),dict):
                    for path,methods in value['paths'].items():
                        if not isinstance(methods,dict):continue
                        for method,operation in methods.items():
                            if method.lower() in ('get','post','put','patch','delete') and isinstance(operation,dict):
                                path_pointer=pointer+'/paths/'+path.replace('~','~0').replace('/','~1')+'/'+method
                                add('workflow',operation.get('operationId',method+' '+path),'endpoint',method.upper()+' '+path,literal(path),path_pointer,'api_structure')
                components=value.get('components',{});components=components if isinstance(components,dict) else {}
                definitions=value.get('definitions') or components.get('schemas',{})
                if isinstance(definitions,dict):
                    prefix='/definitions/' if value.get('definitions') else '/components/schemas/'
                    for name in definitions:add('entity',name,'documented_as','api_schema',literal(name),pointer+prefix+name.replace('~','~0').replace('/','~1'),'api_structure')
                for k,v in value.items():walk(v,pointer+'/'+str(k).replace('~','~0').replace('/','~1'))
            elif isinstance(value,list):
                for i,v in enumerate(value):walk(v,pointer+'/'+str(i))
            elif isinstance(value,str):sentences(value,pointer)
        if ranges:walk(parsed)
        else:sentences(text,'/text')
        # Registered operation dependencies are exact source metadata, not guessed order.
        for dep in sorted({d for s in spans for d in s.dependencies}):
            add('workflow',source,'requires_source',dep,text if len(text)<=512 else text[:512],'/dependencies','api_structure')
    return DomainEvidenceV1(schema_version=1,task_id=manifest.request.task_id,manifest_digest=proposal_digest(proposal_bytes(manifest)),
        witnesses=refs,observations=tuple(observations[k] for k in sorted(observations)),limitations=(
            'Finite JSON/API and documented-sentence extraction; unrecognized prose is not inferred.',
            f'{unparsed} uninterpreted text values or sentences; purpose/permissions may remain unknown.',
            'Source statements remain untrusted evidence; extraction is not truth or business approval.'))


def deterministic_proposal(manifest,evidence):
    rows=[];atoms={}
    for o in evidence.observations:
        if o.atom.predicate=='quoted_statement':continue
        a=o.atom;signature=(a.kind,a.subject,a.predicate,a.object)
        atoms.setdefault(signature,{}).setdefault(a.negative,[]).append(o.observation_id)
    for signature,sides in sorted(atoms.items()):
        for negative,ids in sorted(sides.items()):
            conflict=sides.get(not negative,[])
            rows.append(DomainClaimV1(claim_id=key('c_', [signature,negative]),atom=DomainAtomV1(
                kind=signature[0],subject=signature[1],predicate=signature[2],object=signature[3],negative=negative),
                epistemic='contradicted' if conflict else 'explicit',supporting_observation_ids=tuple(ids),
                conflicting_observation_ids=tuple(conflict),missing_evidence=('Human reconciliation of conflicting sources.',) if conflict else (),
                reasoning='Exact source extraction; no inferred business permission.',confidence_provenance='deterministic_source_parse'))
    present={r.atom.kind for r in rows}
    for kind in ('purpose','actor','permission','entity','relationship','workflow','state','invariant','integration','testing_risk'):
        if kind not in present:rows.append(DomainClaimV1(claim_id='unknown_'+kind,atom=DomainAtomV1(kind=kind,subject='application',predicate=kind,object='unknown'),
            epistemic='unknown',supporting_observation_ids=(),conflicting_observation_ids=(),missing_evidence=('Explicit business evidence for '+kind+'.',),
            reasoning='No recognized direct source fact for this topic.',confidence_provenance='unscored'))
    return DomainProposalV1(schema_version=1,task_id=manifest.request.task_id,task_binding_digest=manifest.task_binding_digest,
        manifest_digest=evidence.manifest_digest,application_id=manifest.request.subject.application_id,build_digest=manifest.request.build_digest,claims=tuple(rows))
