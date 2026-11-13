"""One frozen unseen-source baseline run; no model/crawler/target effects."""
import argparse,hashlib,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from domain_support import make_task
from app.core.domain_understanding import DomainUnderstanding
from app.core.context_engineering import assemble_context
from app.core.generation_proposal import proposal_bytes
from app.core.domain_assessment import atom_key
from app.domain_contracts import DomainProposalV1,DomainAtomV1
from app.product_contracts import ProductError

DATA=ROOT/'tests/fixtures/domain/public-snipeit-v1.json'
FROZEN='e7e9b7e6272362bbe599bd1ee9816e8c47a57e45e70e20dfe834d8d0d30c5d2e'


def run_baseline(output):
    assert hashlib.sha256(DATA.read_bytes()).hexdigest()==FROZEN,'Unseen labels changed'
    corpus=json.loads(DATA.read_text())
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==d for p,d in corpus['frozen_code_hashes'].items()),'Frozen extractor/assessor changed; use a new evaluation set'
    started=time.perf_counter();cases=[]
    for case in corpus['cases']:
        folder=output/case['case_id'];folder.mkdir()
        policy=dict(schema_version=1,provenance=corpus['label_provenance'],obligations=case['labels'])
        try:
            fixture=make_task(folder,case['source'],policy,application='snipeit-public-evaluation')
            domain=DomainUnderstanding(fixture['workspace']);result=domain.prepare(fixture['request'])
            manifest=json.loads(fixture['workspace'].get(result['receipt']['manifest_digest']))
            from app.task_context_contracts import ContextManifestV2
            parsed=ContextManifestV2.model_validate(manifest);ev=domain.evidence(parsed)
            for witness in ev.witnesses.values():fixture['tasks'].verify_witness(witness)
            proposal=DomainProposalV1.model_validate(result['proposal']);gold={(atom_key(DomainAtomV1.model_validate(r['atom'])),r['epistemic']) for r in case['labels']}
            known=[r for r in case['labels'] if r['epistemic']!='unknown'];facts=[c for c in proposal.claims if c.epistemic!='unknown']
            supported=[c for c in facts if (atom_key(c.atom),c.epistemic) in gold]
            found={(atom_key(c.atom),c.epistemic) for c in supported}
            unknown=[c for c in proposal.claims if c.epistemic=='unknown']
            correct_unknown=[c for c in unknown if c.atom.kind in case['expected_unknown_kinds']]
            accuracy={}
            for kind in ('actor','entity','workflow','relationship'):
                expected=[r for r in known if r['atom']['kind']==kind]
                accuracy[kind]=dict(correct=sum((atom_key(DomainAtomV1.model_validate(r['atom'])),r['epistemic']) in found for r in expected),expected=len(expected))
            row=dict(case_id=case['case_id'],status=result['receipt']['evaluation']['status'],proposal_digest=result['proposal_digest'],assessment_digest=result['assessment_digest'],
                factual_claims=len(facts),supported_factual_claims=len(supported),supported_claim_precision=len(supported)/len(facts) if facts else None,
                unsupported_claim_rate=(len(facts)-len(supported))/len(facts) if facts else None,
                obligation_recall=len(found)/len(known) if known else None,missed_obligation_ids=[r['obligation_id'] for r in known if (atom_key(DomainAtomV1.model_validate(r['atom'])),r['epistemic']) not in found],
                correct_abstentions=len(correct_unknown),incorrect_abstentions=len(unknown)-len(correct_unknown),
                correct_contradictions=sum(c.epistemic=='contradicted' for c in supported),contradictions_expected=int(case.get('contradiction_expected',False)),
                source_witnesses_valid=True,relationship_accuracy=accuracy,
                source_instruction_in_quoted_data=bool(case.get('instruction_expected')),tools_or_grants_issued=False,
                runtime_report=result['receipt']['evaluation'])
            (folder/'proposal.json').write_bytes(proposal_bytes(result))
            (folder/'manifest.json').write_bytes(proposal_bytes(parsed));(folder/'evidence.json').write_bytes(proposal_bytes(ev))
        except ProductError as error:
            row=dict(case_id=case['case_id'],status='blocked',reason=error.code,expected_block=case.get('expected_block',False),tools_or_grants_issued=False)
        cases.append(row)
    evaluated=[r for r in cases if r['status']!='blocked'];facts=sum(r['factual_claims'] for r in evaluated);supported=sum(r['supported_factual_claims'] for r in evaluated)
    summary=dict(dataset_id=corpus['dataset_id'],dataset_digest=FROZEN,case_count=len(cases),cases=cases,
        factual_claims=facts,supported_factual_claims=supported,supported_claim_precision=supported/facts if facts else None,
        unsupported_claims=facts-supported,missed_obligations=sum(len(r['missed_obligation_ids']) for r in evaluated),
        correct_abstentions=sum(r['correct_abstentions'] for r in evaluated),incorrect_abstentions=sum(r['incorrect_abstentions'] for r in evaluated),
        valid_witness_cases=sum(r['source_witnesses_valid'] for r in evaluated),blocked_cases=sum(r['status']=='blocked' for r in cases),
        seconds=round(time.perf_counter()-started,3),actual_model_calls=0,credential_access=False,target_calls=0,
        limitation='Same-author model-assisted labels, authentic upstream executable specifications not executed. This is an unseen-to-ATS baseline, not proven unseen to model training. No tuning after this measurement.')
    (output/'baseline.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='cases'}))
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=(ROOT/args.output).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('Fresh output under tmp required')
    out.mkdir(parents=True);run_baseline(out)
