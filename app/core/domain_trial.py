"""Inspectable, deliberately ungranted first-domain-trial packet preparation."""
import hashlib,json
from pathlib import Path
from uuid import uuid4
from app.core.baseline_files import write_export,read_bounded
from app.core.context_engineering import assemble_context
from app.core.context_model_tasks import native_domain_wire
from app.core.domain_understanding import DomainUnderstanding
from app.core.generation_proposal import proposal_bytes,proposal_digest,decode_provider_json
from app.core.model_effects import OperationalModelEffects
from app.domain_contracts import DomainProposalV1
from app.generation_contracts import ProposalProviderPolicyV1,GenerationError
from app.baseline_contracts import M0Error


def prepare_trial_packet(workspace,cursor,request,policy,output,pins=None):
    """Prepare only. No native authority, grant, reserve, launch or key resolver."""
    root=Path(__file__).resolve().parents[2];output=Path(output).resolve()
    if output.exists() or not output.is_relative_to((root/'tmp').resolve()):raise GenerationError('TRIAL_FRESH_LOCAL_OUTPUT_REQUIRED')
    policy=ProposalProviderPolicyV1.model_validate(policy);domain=DomainUnderstanding(workspace)
    docs=domain.tasks.documents(request);manifest=assemble_context(workspace.baseline,request,docs,workspace=workspace)
    evidence=domain.evidence(manifest);assessment_policy=domain.policy(manifest,evidence)
    wire=native_domain_wire(policy,manifest,evidence,check_budget=False)
    def labels_visible(value):
        if isinstance(value,dict):
            if {'obligation_id','supporting_quotes','conflicting_quotes'}<=set(value):return True
            return any(labels_visible(v) for v in value.values())
        if isinstance(value,list):return any(labels_visible(v) for v in value)
        return False
    visible=json.loads(json.loads(wire)['messages'][1]['content'])
    if labels_visible(visible):raise GenerationError('TRIAL_LABEL_LEAKAGE')
    output.mkdir(parents=True)
    def put(name,value):
        raw=value if isinstance(value,bytes) else proposal_bytes(value)
        write_export(output/name,raw);return proposal_digest(raw)
    files={name:put(name,value) for name,value in {
        'model-request.json':wire,'manifest.json':manifest,'evidence.json':evidence,
        'evaluation-policy.private.json':assessment_policy,'provider-policy.json':policy,
        'response-schema.json':DomainProposalV1.model_json_schema()}.items()}
    native_request_id=str(uuid4());native=None;bound=None;diagnostic=None
    blockers=['FRESH_OPERATOR_INFERENCE_AUTHORIZATION_REQUIRED','INDEPENDENT_TRIAL_REVIEW_REQUIRED',
        'ACCOUNT_FREE_TIER_QUOTA_BILLING_UNVERIFIED','ACCOUNT_DATA_CONTROLS_UNVERIFIED','EXACT_PROVIDER_FRAMING_REVIEW_REQUIRED']
    if pins is not None:
        effects=OperationalModelEffects(workspace)
        try:
            native=effects.prepare_native(cursor,policy,pins,native_request_id,str(uuid4()),effects.operator_context(),domain_manifest=manifest)
        except GenerationError as error:blockers.append(error.code)
        if native is not None:bound=native.input_bound.model_dump(mode='json');files['native-request.json']=put('native-request.json',native)
        try:
            from tokenizers import Tokenizer
            tokenizer=Tokenizer.from_str(read_bounded(workspace.path('groq-tokenizer.json'),32*1024*1024).decode());tokenizer.no_truncation();tokenizer.no_padding()
            frame=decode_provider_json(read_bounded(workspace.path('groq-framing.json')))
            messages=json.loads(wire)['messages'];counts=[len(tokenizer.encode(m['content'],add_special_tokens=False).ids) for m in messages]
            diagnostic=dict(content_tokens=counts,historical_framing_allowance=frame['fixed_tokens']+len(messages)*frame['per_message_tokens'],
                proposed_upper=sum(counts)+frame['fixed_tokens']+len(messages)*frame['per_message_tokens'],status='Local asset calculation only; fresh exact-trial framing review absent')
        except (ValueError,OSError,M0Error,GenerationError,TypeError,KeyError):blockers.append('TOKEN_DIAGNOSTIC_UNAVAILABLE')
    else:blockers.append('TOKEN_ASSETS_NOT_PINNED')
    effects=OperationalModelEffects(workspace)
    with effects._open() as con:
        grants=con.execute('SELECT count(*) FROM grants').fetchone()[0]
        authorities=len(effects._native_authorities(con))
    if grants or authorities:raise GenerationError('TRIAL_ALREADY_HAS_AUTHORITY')
    _,binding,review,_=domain.tasks._load(request)
    code=['app/core/domain_trial.py','app/core/context_model_tasks.py','app/core/domain_evidence.py','app/core/domain_assessment.py','app/core/domain_understanding.py','app/core/model_effects.py','app/core/groq_proposal_transport.py']
    packet=dict(schema_version=1,status='BLOCKED_NO_SEND',native_request_id=native_request_id,native_request_prepared=native is not None,
        task_id=manifest.request.task_id,application_id=manifest.request.subject.application_id,task_binding_digest=manifest.task_binding_digest,
        task_review_digest=manifest.task_review_digest,review_expires_at=review.expires_at,baseline_digest=manifest.request.baseline_digest,
        source_set_digest=binding.source_set_digest,sources=[p.model_dump(mode='json') for p in manifest.request.source_pins],
        wire_digest=proposal_digest(wire),wire_bytes=len(wire),manifest_digest=proposal_digest(proposal_bytes(manifest)),artifacts=files,
        provider_id=policy.provider_id,model_id=policy.model_id,deployment_id=policy.deployment_id,endpoint='https://api.groq.com/openai/v1/chat/completions',
        privacy='Public upstream specifications and controlled fixture task metadata only; no private user inputs. Account retention/ZDR unverified.',
        disclosure_class='public_synthetic',budget=dict(max_model_calls=1,max_input_tokens=policy.max_input_tokens,max_output_tokens=policy.max_output_tokens,
            max_input_bytes=policy.max_input_bytes,max_response_bytes=policy.max_output_bytes,deadline_seconds=policy.deadline_seconds,
            requested_max_billable_usd='0.00_free_tier_only_unverified',worst_case_accounting_hold_microusd=policy.max_cost_microusd,
            list_price_estimate_ceiling_microusd=(policy.max_input_tokens*policy.input_microusd_per_million+policy.max_output_tokens*policy.output_microusd_per_million+999999)//1000000),
        input_bound=bound,token_diagnostic=diagnostic,blockers=sorted(set(blockers)),grant_count=grants,native_authority_count=authorities,
        credential_access_authorized=False,inference_authorized=False,
        code_hashes={p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in code},
        stop_conditions=['Any denial, expiry, cancellation, timeout, HTTP error, model identity mismatch, malformed/refused/tool response, resource overrun or unsupported claim ends the trial.',
            'No retry, prompt change, provider switch, paid fallback, M0 promotion, scenario registration or trusted-memory write.'],
        expected_evidence=['Original provider envelope or credential-safe error evidence','Native usage/latency/held-cost receipt','Domain proposal and independent assessment when parseable','Baseline comparison and separately labelled human adjudication','Zero-send replay evidence'],
        authorization_template=f'After every listed blocker is cleared, authorize exactly one request with wire {proposal_digest(wire)} to Groq openai/gpt-oss-20b. Free-tier only, no paid spend, one {policy.deadline_seconds}-second attempt, {policy.max_input_tokens} input/{policy.max_output_tokens} completion tokens, no retries/fallback. Separately authorize scoped credential provisioning and a fresh native authority/grant; this packet issues none.')
    digest=put('trial-packet.json',packet)
    return dict(packet_digest=digest,packet=packet,output=str(output),inference_authorized=False)
