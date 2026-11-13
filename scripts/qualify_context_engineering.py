"""Focused offline context/integration compatibility, retaining the known policy failure."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts')]
from evaluate_context_retrieval import run_benchmark

MODULES=('test_context_engineering','test_context_workflow','test_task_context_binding','test_product_workflow','test_model_routing','test_native_model_tasks',
         'test_scenario_intent','test_scenario_grounding','test_secure_foundation','test_m5_handoff')


def fingerprints():
    paths=list((ROOT/'app').rglob('*.py'))+list((ROOT/'app/adapters').rglob('*.json'))
    paths+=list((ROOT/'tests/fixtures/context').glob('*.json'))
    paths += [ROOT/'tests'/(m+'.py') for m in MODULES]
    paths += [ROOT/'tests/context_support.py',ROOT/'scripts/evaluate_context_retrieval.py',Path(__file__).resolve(),ROOT/'examples/applications/vikunja/context-api-format.json']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=(ROOT/args.output).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('New output under tmp required')
    out.mkdir(parents=True);before=fingerprints()
    loader=unittest.TestLoader();suite=unittest.TestSuite(loader.discover(str(ROOT/'tests'),pattern=m+'.py') for m in MODULES)
    suite.addTests(loader.loadTestsFromName('test_m2_artifact_boundaries.ArtifactBoundaries.test_m2_ac_26_protected_sources_and_golden_contracts'))
    started=time.perf_counter()
    with (out/'tests.log').open('w',encoding='utf-8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),seconds=round(time.perf_counter()-started,3),
        failed_tests=[t.id() for t,_ in result.failures],error_tests=[t.id() for t,_ in result.errors],source_unchanged=before==fingerprints(),source_hashes=before,
        full_suite=False,real_model_calls=0,actual_target_requests=0,credential_access=False,docker_mutations=0,
        retained_regression='Unchanged historical pre-M2 source-byte policy and selected-package blocker-name assertions remain explicit failures; no clean-suite claim.',
        retrieval_benchmark_scope='Private V1 retrieval kernel only; task admission is qualified by task binding and workflow tests, not these retrieval labels.')
    benchmark_dir=out/'benchmark';benchmark_dir.mkdir();benchmark=run_benchmark(benchmark_dir)
    summary['benchmark_summary']={k:v for k,v in benchmark.items() if k!='cases'}
    (out/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('source_hashes','benchmark_summary')}))
    return 0 if result.wasSuccessful() and not result.skipped and summary['source_unchanged'] else 1


if __name__=='__main__':raise SystemExit(main())
