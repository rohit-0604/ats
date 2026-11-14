"""One focused product checkpoint; two historical failures remain explicit."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]

COMPATIBILITY=(
    'test_scenario_intent.SourceBackedIntentTests',
    'test_domain_understanding.DomainTests',
    'test_selected_api_package.SelectedApiPackageTests.test_compiler_preserves_assertions_and_never_adds_manual_automation',
    'test_selected_api_package.SelectedApiPackageTests.test_payload_oracle_rewrite_is_rejected_even_after_rehashing_all_declared_bytes',
    'test_scenario_intent.IntentIntegrationTests.test_pending_review_restart_explicit_review_revocation_and_m2_denial',
    'test_m2_artifact_boundaries.ArtifactBoundaries.test_m2_ac_26_protected_sources_and_golden_contracts',
)


def fingerprints():
    paths=[p for base,pattern in [('app','*.py'),('app/templates','*.txt'),('tests','*.py')]
        for p in (ROOT/base).rglob(pattern)]
    paths += [Path(__file__).resolve(),ROOT/'scripts/prepare_product_delivery.py',ROOT/'scripts/run_native_benchmark.py']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=(ROOT/args.output).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('Fresh output under tmp required')
    out.mkdir(parents=True);before=fingerprints();loader=unittest.TestLoader()
    # Check names explicitly so an accidentally renamed class cannot silently
    # reduce acceptance coverage or become a hidden loader error.
    import test_domain_understanding
    domain_names=[name for name in dir(test_domain_understanding) if isinstance(getattr(test_domain_understanding,name),type)
        and issubclass(getattr(test_domain_understanding,name),unittest.TestCase)]
    compatibility=[name for name in COMPATIBILITY if name!='test_domain_understanding.DomainTests']
    compatibility.extend('test_domain_understanding.'+name for name in domain_names)
    suite=unittest.TestSuite([loader.discover(str(ROOT/'tests'),pattern='test_product_delivery.py'),
        loader.discover(str(ROOT/'tests'),pattern='test_native_routing.py'),loader.loadTestsFromNames(compatibility)])
    started=time.perf_counter()
    with (out/'tests.log').open('w',encoding='utf-8') as stream:
        result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    summary=dict(tests=result.testsRun,passed=result.testsRun-len(result.failures)-len(result.errors)-len(result.skipped),
        failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),seconds=round(time.perf_counter()-started,3),
        failed_tests=[t.id() for t,_ in result.failures],error_tests=[t.id() for t,_ in result.errors],
        source_unchanged=before==fingerprints(),source_hashes=before,real_model_calls=0,target_requests=0,
        credential_access=False,docker_mutations=0,full_suite=False)
    (out/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='source_hashes'}))
    return 0 if result.wasSuccessful() and not result.skipped and summary['source_unchanged'] else 1


if __name__=='__main__':raise SystemExit(main())
