"""Explicit execution/replay of the prepared public benchmark inside one V2 envelope."""
import argparse,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.native_routing import NativeRoutedEffects,decode
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.generation_contracts import GenerationError

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--benchmark',required=True);parser.add_argument('--execute',action='store_true');parser.add_argument('--replay-only',action='store_true');args=parser.parse_args()
    if args.execute==args.replay_only:raise SystemExit('Select explicit --execute or --replay-only')
    path=Path(args.benchmark).resolve()
    if not path.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('Local prepared benchmark under tmp required')
    definition=json.loads(path.read_text());workspace=ProductWorkspace(definition['workspace']);flow=ProductWorkflow(workspace);service=NativeRoutedEffects(workspace)
    out=path.parent/'results';out.mkdir(exist_ok=True);started=time.perf_counter();rows=[];failures=[]
    if args.replay_only:
        from unittest.mock import patch
        from app.core.provider_credentials import RuntimeCredentials
        from app.core.native_providers import NativeProviderTransport
        from contextlib import ExitStack
        stack=ExitStack();stack.enter_context(patch.object(RuntimeCredentials,'resolve',side_effect=AssertionError('REPLAY_KEY_LOOKUP')))
        stack.enter_context(patch.object(NativeProviderTransport,'admitted',side_effect=AssertionError('REPLAY_SEND')))
        stack.enter_context(patch('app.core.provider_discovery.public_request',side_effect=AssertionError('REPLAY_COUNT_REQUEST')))
    else:stack=None
    try:
        for case in definition['requests']:
            if not args.replay_only:
                # Bounded local spacing, no provider retries or sleeps to hide failures.
                time.sleep(6)
            try:
                if args.replay_only:
                    req=decode(Path(case['request']).read_bytes())
                    with service._open() as con:
                        if not any(r['route']['task_id']==req['task_id'] for r in service._record(con,'native_route')):
                            failures.append(dict(case_id=case['case_id'],reason='NO_ROUTE_TO_REPLAY'));continue
                result=flow.run_native_route(case['request'],case['task'],quality_alternative=case['quality_alternative'],rules_path=case.get('rules'),preference=case.get('preference'),grounding_path=case.get('grounding'))
                (out/(case['case_id']+'-route.json')).write_bytes(proposal_bytes(result))
                for item in result['routing']['attempts']:
                    request=item['request'];state=item['state'];usage=state['usage'] or {};rid=request['request_id']
                    with service._open() as con:
                        quality=next((q for q in service._record(con,'model_quality') if q['request_id']==rid),None)
                        receipt=con.execute('SELECT body,code,elapsed FROM receipts WHERE request_id=?',(rid,)).fetchone()
                    if receipt and receipt[0] is not None:(out/(rid+'-original-response.json')).write_bytes(receipt[0])
                    (out/(rid+'-exact-request.json')).write_bytes(workspace.get(request['wire_digest']))
                    if quality:(out/(rid+'-assessment.json')).write_bytes(proposal_bytes(quality))
                    tokens=usage.get('total_tokens');score=quality['quality'] if quality else None
                    row=dict(case_id=case['case_id'],task=case['task'],task_id=request['benchmark_task_id'],request_id=rid,provider=request['policy']['provider_id'],model=request['policy']['model_id'],
                        deployment=request['policy']['deployment_id'],wire_digest=request['wire_digest'],disclosure_digest=request['disclosure_digest'],bundle_digest=request['bundle_digest'],
                        status=state['status'],code=state['code'],validation_accepted=state['status']=='candidate',human_approved=False,quality=score,
                        input_tokens=usage.get('input_tokens'),output_tokens_including_reasoning=usage.get('output_tokens'),reasoning_tokens=usage.get('reasoning_tokens'),total_tokens=tokens,
                        latency_ms=state['consumed']['runtime_ms'],token_bound=request['input_bound'],cost_estimate_microusd=usage.get('estimated_cost_microusd'),
                        billed_cost_verified=False,unknown_cost_hold_microusd=state['held']['cost_microunits'],free_tier_basis='Operator no-billing assertion plus current official model free-tier documentation',
                        original_response_digest=usage.get('response_digest'),fallback_eligibility='Completed known-usage result only; no uncertain-send retry',
                        quality_alternative=result['routing']['route']['quality_alternative'],quality_adjusted_efficiency=score/tokens if score is not None and tokens else None,
                        tokens_per_validated_result=tokens if state['status']=='candidate' else None,
                        assessment=quality['assessment'] if quality else None)
                    rows.append(row);print(json.dumps({k:row[k] for k in ('case_id','provider','model','status','code','input_tokens','output_tokens_including_reasoning','latency_ms','quality')}),flush=True)
            except GenerationError as error:failures.append(dict(case_id=case['case_id'],reason=error.code));print(json.dumps(failures[-1]),flush=True)
        with service._open() as con:
            states=service._states_for_budget(con,None);budget=service._metadata(con)
            actual_calls=sum(s.consumed.model_calls for s in states);known_tokens=sum((s.usage.total_tokens or 0) if s.usage else 0 for s in states)
            unresolved_tokens=sum(s.held.input_tokens+s.held.output_tokens for s in states);cost_hold=sum(s.held.cost_microunits for s in states)
        with service._open() as con:authority=service._authority(con)
        assert actual_calls<=authority.max_calls and known_tokens+unresolved_tokens<=authority.max_combined_tokens
        summary=dict(schema_version=1,actual_inference_calls=actual_calls,known_combined_tokens=known_tokens,unresolved_token_reservations=unresolved_tokens,unknown_cost_holds_microusd=cost_hold,
            paid_spend_authorized=0,billing_invoice_verified=False,provider_ids=sorted({r['provider'] for r in rows}),rows=rows,failures=failures,
            seconds=round(time.perf_counter()-started,3),replay_only=args.replay_only,
            limits=f'{authority.max_calls} requests, two distinct model attempts per reviewed task, {authority.max_combined_tokens} combined tokens. One shared existing V2 ledger. No paid fallback.',
            quality_limitations='Same-author labels and finite source/atom or literal triage; exploratory cases, not statistically significant ranking or human acceptance. Original frozen Snipe-IT baseline unchanged.')
        name='replay-report.json' if args.replay_only else 'quality-report.json';(out/name).write_text(json.dumps(summary,indent=2)+'\n')
        print(json.dumps({k:v for k,v in summary.items() if k!='rows'}),flush=True)
    finally:
        if stack:stack.close()

if __name__=='__main__':main()
