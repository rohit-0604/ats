"""Offline developer qualification; real V2 ledger/graph, controlled adapters only.

Uses authored test fixtures; never opens an existing project or provider credential.
All outputs go to a new ignored directory. No install, native HTTP or Docker.
"""
import argparse,hashlib,io,json,socket,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
import httpx
from test_model_routing import RoutingTests,routing_policy
from app.core.routing_adapters import Availability
from app.core.generation_proposal import proposal_bytes
from provider_proposal_support import scenario_proposal,envelope
from app.core.model_routing import command_id


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path('tmp/model-routing-qualification')/str(uuid4()))
    args=parser.parse_args();out=(ROOT/args.output).resolve()
    if not out.is_relative_to(ROOT/'tmp') or out==ROOT/'tmp':parser.error('Output must be a new directory within ignored tmp')
    out.mkdir(parents=True,exist_ok=False)
    paths=[ROOT/n for n in ['app/routing_contracts.py','app/core/model_routing.py','app/core/routing_adapters.py','app/core/routing_fixtures.py',
        'app/core/model_effects.py','app/core/generation_proposal.py','app/core/product_workflow.py','app/product_cli.py','tests/test_model_routing.py','tests/routing_process.py']]
    hashes={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    stream=io.StringIO();start=time.perf_counter()
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(RoutingTests)
    tested=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    (out/'tests.log').write_text(stream.getvalue(),encoding='utf-8',newline='\n')
    matrix=[];forbidden=[]
    def deny(*args,**kwargs):forbidden.append('network');raise AssertionError('FORBIDDEN_NETWORK')
    for key in ['primary_success','primary_unavailable','rate_limited_preflight','paid_fallback','unauthorized_fallback','free_budget_empty','ambiguous_send','invalid_scenario','revoked','restart_replay']:
        case=RoutingTests();case.setUp()
        try:
            policy=routing_policy()
            if key=='paid_fallback':policy['deployments'][1]['billing']='paid'
            if key=='free_budget_empty':
                for d in policy['deployments']:d['free_requests_remaining']=0
            case.create(policy,grants=(0,) if key=='unauthorized_fallback' else (0,1))
            if key=='invalid_scenario':
                value=scenario_proposal(case.base);value['scenarios'][0]['criterion_expected_outcome']='Incorrect oracle'
                case.raws['primary']=proposal_bytes(envelope(value,model='alpha-20261112'))
            if key=='revoked':case.service.stop(command_id(case.rid,'attempt:0'),str(uuid4()),case.context,revoke=True)
            availability={'primary':Availability('unavailable')} if key in ('primary_unavailable','paid_fallback','unauthorized_fallback') else {}
            if key=='rate_limited_preflight':availability={'primary':Availability('rate_limited',60)}
            def timeout(request,provider):raise httpx.ReadTimeout('CONTROLLED_FAULT',request=request)
            with patch.object(socket.socket,'connect',deny),patch.object(socket,'getaddrinfo',deny):
                result=case.run_route(availability,timeout if key=='ambiguous_send' else None)
                if key=='restart_replay':
                    first=dict(case.calls)
                    result=case.run_route();assert case.calls==first
            matrix.append(dict(case=key,provenance='controlled_adapters_only',calls=dict(case.calls),
                outcome=result['result']['outcome'],decisions=result['decisions'],
                attempts=[dict(provider=a['request']['policy']['provider_id'],model=a['request']['policy']['model_id'],
                    grant_id=a['grant']['grant_id'] if a['grant'] else None,disclosure_digest=a['request']['disclosure_digest'],state=a['state']) for a in result['attempts']]))
        finally:case.doCleanups()
    expected={'primary_success':'CANDIDATE_REQUIRES_HUMAN_REVIEW','primary_unavailable':'CANDIDATE_REQUIRES_HUMAN_REVIEW','rate_limited_preflight':'CANDIDATE_REQUIRES_HUMAN_REVIEW',
        'paid_fallback':'NO_ELIGIBLE_PROVIDER','unauthorized_fallback':'MODEL_GRANT_REQUIRED','free_budget_empty':'NO_ELIGIBLE_PROVIDER',
        'ambiguous_send':'SEND_OR_ACCOUNTING_UNCERTAIN','invalid_scenario':'INFERENCE_OUTPUT_REJECTED','revoked':'MODEL_GRANT_REVOKED','restart_replay':'CANDIDATE_REQUIRES_HUMAN_REVIEW'}
    assert all(r['outcome']==expected[r['case']] for r in matrix)
    assert not forbidden
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest for p,digest in hashes.items())
    record=dict(profile='scenario-routing-controlled-qualification-v1',command='.venv/Scripts/python.exe -B scripts/qualify_model_routing.py --output '+str(out.relative_to(ROOT)).replace('\\','/'),
        tests=tested.testsRun,failures=len(tested.failures),errors=len(tested.errors),skips=len(tested.skipped),seconds=round(time.perf_counter()-start,3),
        matrix=matrix,source_hashes=hashes,source_unchanged=True,forbidden_network_attempts=len(forbidden),real_provider_calls=0,credential_lookups=0,
        paid_inference=0,target_requests=0,docker_mutations=0,scope='Offline qualification only: two controlled protocols, synthetic source/approvals/budgets. No genuine second provider integration, real account quota, real billing, hard native deadline or model-quality claim.')
    (out/'result.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in record.items() if k not in ['matrix','source_hashes']}))
    if not tested.wasSuccessful():print(stream.getvalue()[-12000:])
    return 0 if tested.wasSuccessful() else 1


if __name__=='__main__':raise SystemExit(main())
