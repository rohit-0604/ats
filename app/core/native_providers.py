"""Deployment-specific data adapters sharing the existing bounded one-shot HTTP engine."""
import json,re
from app.core.baseline_files import read_bounded
from app.core.generation_proposal import proposal_bytes,proposal_digest,decode_provider_json
from app.core.groq_proposal_transport import GroqOneShotTransport,_LivePermit,_LOOKUPS,_LOOKUP_LOCK,FixtureSecretResolver
from app.core.model_effects import _take_native_permit,now
from app.core.provider_credentials import RuntimeCredentials
from app.native_routing_contracts import NativeDeployment,NativePolicy
from app.generation_contracts import GenerationError

ENDPOINTS={'groq':'https://api.groq.com/openai/v1/chat/completions','openrouter':'https://openrouter.ai/api/v1/chat/completions'}

def endpoint(profile):
    if profile.provider_id=='gemini':return 'https://generativelanguage.googleapis.com/v1beta/models/'+profile.model_id+':generateContent'
    return ENDPOINTS[profile.provider_id]


def intent_reference_schema(catalog):
    """Constrain reference spelling, never choose observations or their order."""
    def obj(properties):return dict(type='object',properties=properties,required=list(properties),additionalProperties=False)
    action=obj(dict(request=dict(type='string',enum=sorted(catalog['requests'])),oracle=dict(type='string',enum=sorted(catalog['oracles']))))
    row=obj(dict(criterion_id=dict(type='string',enum=sorted({r['criterion_id'] for r in catalog['criteria']})),
        requirement_id=dict(type='string',enum=sorted({r['requirement_id'] for r in catalog['criteria']})),
        scenario_key=dict(type='string'),purpose=dict(type='string'),
        test_type=dict(type='string',enum=['positive','negative','boundary','manual']),evidence=dict(type='string',enum=['api','manual']),
        preconditions=dict(type='array',items=dict(type='string')),after=dict(type='array',items=dict(type='string')),
        actions=dict(type='array',items=action),manual=dict(type='array',items=dict(type='string'))))
    return obj(dict(schema_version=dict(type='integer',enum=[1]),scenarios=dict(type='array',items=row)))

def make_wire(profile,messages):
    profile=NativeDeployment.model_validate(profile)
    if len(messages)!=2 or [m.get('role') for m in messages]!=['system','user'] or any(set(m)!={'role','content'} or type(m['content']) is not str for m in messages):raise GenerationError('TOKEN_INPUT_UNSUPPORTED')
    if profile.provider_id=='gemini':
        thinking={'thinkingBudget':0} if profile.reasoning=='disabled' else {'thinkingLevel':'low'}
        return proposal_bytes(dict(systemInstruction={'parts':[{'text':messages[0]['content']}]},contents=[{'role':'user','parts':[{'text':messages[1]['content']}]}],
            generationConfig=dict(responseMimeType='application/json',maxOutputTokens=profile.output_tokens,temperature=0,candidateCount=1,thinkingConfig=dict(thinking,includeThoughts=False))))
    value=dict(model=profile.model_id,messages=messages,response_format={'type':'json_object'},max_completion_tokens=profile.output_tokens,temperature=0,n=1,stream=False)
    try:catalog=decode_provider_json(messages[1]['content'].encode(),131072)
    except GenerationError:catalog={}
    if isinstance(catalog,dict) and catalog.get('response_contract')=='exact_intent_references_v1':
        if profile.provider_id!='groq' or profile.model_id not in ('openai/gpt-oss-20b','openai/gpt-oss-120b'):
            raise GenerationError('MODEL_RESPONSE_CONTRACT_UNQUALIFIED')
        try:schema=intent_reference_schema(catalog)
        except (KeyError,TypeError):raise GenerationError('MODEL_RESPONSE_CONTRACT_INVALID') from None
        value['response_format']=dict(type='json_schema',json_schema=dict(name='ats_intent_references_v1',strict=True,schema=schema))
    if profile.provider_id=='groq':value.update(reasoning_effort='low',include_reasoning=False)
    else:
        value['max_tokens']=value.pop('max_completion_tokens')
        value['provider']=dict(allow_fallbacks=False,require_parameters=True,max_price={'prompt':0,'completion':0})
        if profile.model_id=='google/gemma-4-26b-a4b-it:free':
            # Exact qualified backend, no gateway fallback, tools or paid route.
            value.pop('n')
            value['provider'].update(only=['google-ai-studio'],data_collection='deny')
            value['reasoning']=dict(enabled=False,exclude=True)
        elif profile.model_id=='recursive/flint-v1.0:free':
            value.pop('n')
            value['provider'].update(only=['recursive'],quantizations=['bf16'],data_collection='deny')
            value['reasoning']=dict(effort='low',exclude=True)
    return proposal_bytes(value)

def wire_messages(profile,wire):
    value=decode_provider_json(wire,profile.max_input_bytes)
    try:
        if profile.provider_id=='gemini':
            messages=[{'role':'system','content':value['systemInstruction']['parts'][0]['text']},{'role':'user','content':value['contents'][0]['parts'][0]['text']}]
        else:messages=value['messages']
        if make_wire(profile,messages)!=wire:raise GenerationError('PROVIDER_REQUEST_MISMATCH')
        return messages
    except (KeyError,IndexError,TypeError):raise GenerationError('PROVIDER_REQUEST_MISMATCH') from None

def token_bound(workspace,profile,wire,*,count_remote=False):
    messages=wire_messages(profile,wire)
    if profile.token_counter in ('pinned_gptoss_bpe','pinned_gemma4_json','pinned_flint_json'):
        prefix={'pinned_gemma4_json':'gemma4','pinned_gptoss_bpe':'groq','pinned_flint_json':'flint'}[profile.token_counter]
        raw=read_bounded(workspace.path(prefix+'-tokenizer.json'),32*1024*1024);frame_raw=read_bounded(workspace.path(prefix+'-framing.json'),16384)
        if (proposal_digest(raw),proposal_digest(frame_raw))!=(profile.tokenizer_digest,profile.framing_digest):raise GenerationError('TOKEN_ASSET_IDENTITY_MISMATCH')
        frame=decode_provider_json(frame_raw)
        if frame['model_id']!=profile.model_id or frame['fixed_tokens']+2*frame['per_message_tokens']!=profile.framing_reserve:raise GenerationError('TOKEN_FRAMING_MISMATCH')
        from tokenizers import Tokenizer
        tokenizer=Tokenizer.from_str(raw.decode());tokenizer.no_padding();tokenizer.no_truncation()
        ids=[tokenizer.encode(m['content'],add_special_tokens=False).ids for m in messages]
        if any(tokenizer.decode(v,skip_special_tokens=False)!=m['content'] for v,m in zip(ids,messages)):raise GenerationError('TOKEN_ROUND_TRIP_DENIED')
        schema=decode_provider_json(wire).get('response_format',{}).get('json_schema',{}).get('schema')
        extra={}
        if schema is not None:
            schema_text=proposal_bytes(schema).decode();encoded=tokenizer.encode(schema_text,add_special_tokens=False).ids
            if tokenizer.decode(encoded,skip_special_tokens=False)!=schema_text:raise GenerationError('TOKEN_ROUND_TRIP_DENIED')
            extra['schema_tokens']=len(encoded)
        return dict(method=profile.token_counter,wire_digest=proposal_digest(wire),content_tokens=sum(map(len,ids)),reserve=profile.framing_reserve,
            input_tokens_upper=sum(map(len,ids))+extra.get('schema_tokens',0)+profile.framing_reserve,
            tokenizer_digest=profile.tokenizer_digest,framing_digest=profile.framing_digest,**extra)
    if profile.token_counter=='gemini_count_tokens' and count_remote:
        from app.core.provider_discovery import public_request
        payload=dict(generateContentRequest=dict(decode_provider_json(wire),model='models/'+profile.model_id))
        result=public_request('gemini-count',provider='gemini',source=profile.credential_source,payload=payload,url=endpoint(profile).replace(':generateContent',':countTokens'))
        count=result.get('data',{}).get('totalTokens')
        if result['http_status']!=200 or type(count) is not int or count<=0:raise GenerationError('TOKEN_COUNT_UNAVAILABLE')
        proof=dict(payload=payload,response=result,wire_digest=proposal_digest(wire))
        return dict(method=profile.token_counter,wire_digest=proposal_digest(wire),content_tokens=count,reserve=profile.framing_reserve,
            input_tokens_upper=count+profile.framing_reserve,count_receipt_digest=workspace._put_bytes(proposal_bytes(proof)))
    raise GenerationError('TOKEN_QUALIFICATION_UNAVAILABLE')

def parse_response(profile,body):
    value=decode_provider_json(body,profile.max_output_bytes)
    try:
        if profile.provider_id=='gemini':
            if value.get('modelVersion')!=profile.model_id and not value.get('modelVersion','').startswith(profile.model_id+'-'):raise GenerationError('PROVIDER_MODEL_MISMATCH')
            candidates=value['candidates']
            if len(candidates)!=1 or candidates[0]['finishReason']!='STOP':raise GenerationError('PROVIDER_COMPLETION_INCOMPLETE')
            parts=candidates[0]['content']['parts']
            if any(set(p)-{'text','thought','thoughtSignature'} or p.get('thought') for p in parts):raise GenerationError('PROVIDER_TOOL_OR_REASONING_DENIED')
            content=''.join(p['text'] for p in parts)
        else:
            if value['model']!=profile.model_id:raise GenerationError('PROVIDER_MODEL_MISMATCH')
            if profile.model_id=='recursive/flint-v1.0:free' and str(value.get('provider','')).casefold()!='recursive':
                raise GenerationError('PROVIDER_DEPLOYMENT_MISMATCH')
            if len(value['choices'])!=1 or value['choices'][0]['finish_reason']!='stop':raise GenerationError('PROVIDER_COMPLETION_INCOMPLETE')
            message=value['choices'][0]['message']
            if message.get('tool_calls') or message.get('function_call') or message.get('refusal'):raise GenerationError('PROVIDER_TOOL_OR_REASONING_DENIED')
            content=message['content']
        return decode_provider_json(content.encode(),profile.max_output_bytes),value,None
    except (KeyError,TypeError,AttributeError):raise GenerationError('PROVIDER_RESPONSE_INVALID') from None

class NativeProviderTransport(GroqOneShotTransport):
    def __init__(self,profile):self.profile=NativeDeployment.model_validate(profile)
    def _endpoint(self,policy):return endpoint(self.profile)
    def _auth_headers(self,secret):return {'x-goog-api-key':secret} if self.profile.provider_id=='gemini' else super()._auth_headers(secret)
    def _validate_exchange(self,policy,wire,access,task_profile,envelope_limit):
        policy=NativePolicy.model_validate(policy)
        if (policy.provider_id,policy.model_id,policy.deployment_id)!=(self.profile.provider_id,self.profile.model_id,self.profile.deployment_id):raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
        wire_messages(self.profile,wire)
        return policy
    def _secret(self,access):
        with _LOOKUP_LOCK:entry=_LOOKUPS.pop(access,None)
        if not entry:raise GenerationError('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED')
        domain,profile,resolver,expiry=entry
        if expiry<=now() or proposal_bytes(profile)!=proposal_bytes(self.profile):raise GenerationError('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED')
        if domain=='fixture_native_routing' and type(resolver) is FixtureSecretResolver:return resolver._read()
        if domain=='live_native_routing' and resolver is None:return RuntimeCredentials().resolve(profile.provider_id,profile.credential_source)
        raise GenerationError('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED')
    def admitted(self,permit,policy,wire):
        entry=_take_native_permit(permit)
        if (entry.get('profile')!='native_routing_v2' or entry['wire_digest']!=proposal_digest(wire)
                or entry['policy_digest']!=proposal_digest(proposal_bytes(policy)) or entry['deployment_digest']!=proposal_digest(proposal_bytes(self.profile))
                or entry['expires_at']<=now() or entry['cancelled']()):raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
        access=object()
        with _LOOKUP_LOCK:_LOOKUPS[access]=(entry['domain'],self.profile,entry['resolver'],entry['expires_at'])
        try:return self._exchange(policy,wire,entry['transport'],connect_seconds=5,read_seconds=policy.deadline_seconds,overall_seconds=policy.deadline_seconds,
            envelope_limit=65536,cancelled=entry['cancelled'],late_receipt=entry['late_receipt'],access=access,
            provenance='provider_reported' if entry['domain']=='live_native_routing' else 'mock_native')
        finally:
            with _LOOKUP_LOCK:_LOOKUPS.pop(access,None)

class ResponseAdapter:
    def __init__(self,profile):self.profile=profile
    def response(self,body):return parse_response(self.profile,body)
