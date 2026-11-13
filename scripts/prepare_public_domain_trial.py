"""Fresh public qualification fixture and exact blocked packet, never a live grant."""
import argparse,hashlib,json,sys
from pathlib import Path
from uuid import uuid4
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from domain_support import make_task,write_json
from model_effect_boundary_support import deployment,policy,budget
from app.core.baseline_files import read_bounded
from app.core.generation_proposal import proposal_digest,proposal_bytes
from app.core.model_effects import OperationalModelEffects
from app.core.domain_trial import prepare_trial_packet


def main():
    parser=argparse.ArgumentParser()
    for name in ('output','public-tokenizer','public-framing','pins'):parser.add_argument('--'+name,required=True)
    args=parser.parse_args();out=(ROOT/args.output).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('Fresh output under tmp required')
    out.mkdir(parents=True)
    corpus_path=ROOT/'tests/fixtures/domain/public-snipeit-v1.json';corpus=json.loads(corpus_path.read_text())
    case=next(c for c in corpus['cases'] if c.get('trial_candidate'))
    research_path=ROOT/'examples/domain-trial/groq-public-20261113.json';research=json.loads(research_path.read_text())
    d=deployment();d.update(deployment_id=str(uuid4()),secret_ref=str(uuid4()))
    p=policy();p.update(deployment_id=d['deployment_id'],secret_ref=d['secret_ref'],disclosure_review_ref=str(uuid4()),
        price_record_digest=proposal_digest(research_path.read_bytes()),input_microusd_per_million=research['input_microusd_per_million'],output_microusd_per_million=research['output_microusd_per_million'])
    models=[dict(provider_id='groq',model_id=d['model_id'],deployment_id=d['deployment_id'],context_tokens=32768,input_tokens=28000,output_tokens=2048,framing_reserve=2048)]
    fixture=make_task(out,case['source'],dict(schema_version=1,provenance=corpus['label_provenance'],obligations=case['labels']),application='snipeit-public-domain-trial',models=models)
    workspace=fixture['workspace'];pins=json.loads(read_bounded(args.pins))
    tokenizer=read_bounded(args.public_tokenizer,32*1024*1024);framing=read_bounded(args.public_framing,16384)
    if proposal_digest(tokenizer)!=pins['tokenizer_digest'] or proposal_digest(framing)!=pins['framing_digest']:raise SystemExit('Public asset/pin mismatch')
    for name,raw in [('groq-tokenizer.json',tokenizer),('groq-framing.json',framing)]:
        with workspace.path(name).open('xb') as stream:stream.write(raw)
    OperationalModelEffects.initialize(workspace,budget(),deployment=d)
    with fixture['flow'].session() as (graph,_):cursor=fixture['flow']._cursor(graph)
    result=prepare_trial_packet(workspace,cursor,fixture['request'],p,out/'packet',pins)
    write_json(out/'bound-request.json',fixture['request']);write_json(out/'deployment.json',d);write_json(out/'pins.json',pins)
    write_json(out/'preparation-summary.json',dict(result,workspace=str(workspace.root),
        source_dataset_digest='sha256:'+hashlib.sha256(corpus_path.read_bytes()).hexdigest(),
        approval_provenance='Explicitly labelled temporary public qualification M0/task fixtures; not an operator inference grant. The operator must review/adopt the exact packet and clear its blockers.'))
    print(json.dumps(dict(packet_digest=result['packet_digest'],output=result['output'],status=result['packet']['status'],
        wire_digest=result['packet']['wire_digest'],wire_bytes=result['packet']['wire_bytes'],native_request_prepared=result['packet']['native_request_prepared'],
        token_diagnostic=result['packet']['token_diagnostic'],blockers=result['packet']['blockers'],grants=result['packet']['grant_count'],
        authorities=result['packet']['native_authority_count'],real_provider_calls=0,credential_access=False)))

if __name__=='__main__':main()
