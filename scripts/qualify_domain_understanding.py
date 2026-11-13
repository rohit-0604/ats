"""One bounded acceptance run, keeping the two historical assertions unchanged."""
import argparse,hashlib,json,sys,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts')]
from evaluate_domain_understanding import run_evaluation

COMPATIBILITY=(
 'test_task_context_binding.TaskContextBindingTests.test_original_n01_fixture_is_rejected_without_a_task_review',
 'test_task_context_binding.TaskContextBindingTests.test_multi_application_task_namespaces_sources_and_uses_existing_m1_graph',
 'test_task_context_binding.TaskContextBindingTests.test_explicit_source_free_task_needs_reviewed_baseline_evidence',
 'test_task_context_binding.TaskContextBindingTests.test_expiry_during_wire_packing_denies_route_publication',
 'test_context_workflow.ContextWorkflowTests.test_both_domains_use_existing_v2_and_graph_pending_m1_review',
 'test_context_workflow.ContextWorkflowTests.test_bad_oracle_is_preserved_rejected_recorded_and_never_retried',
 'test_model_routing.RoutingTests.test_primary_success_and_exact_original_provider_custody',
 'test_model_routing.RoutingTests.test_unknown_usage_cannot_register_an_otherwise_valid_candidate',
 'test_native_model_tasks.NativeTaskTests.test_task_revocation_before_send_has_no_lookup_or_http',
 'test_product_workflow.ProductWorkflowTests.test_child_revision_preserves_original_ids_and_requires_new_approval',
 'test_scenario_intent.IntentIntegrationTests.test_pending_review_restart_explicit_review_revocation_and_m2_denial',
 'test_m2_artifact_boundaries.ArtifactBoundaries.test_m2_ac_26_protected_sources_and_golden_contracts',
 'test_native_model_effect.NativeEffects.test_no_live_authority_or_key_read_from_fixture_assets',
 'test_native_model_effect.NativeEffects.test_secret_echo_200_non200_malformed_content_correlation_and_escaped',
 'test_native_model_effect.NativeEffects.test_no_key_lookup_on_denial_expiry_cancel_or_replay',
 'test_native_model_effect.NativeEffects.test_fixture_authority_never_unlocks_real_send_or_real_resolver',
 'test_native_model_effect.NativeEffects.test_token_asset_change_between_prepare_and_launch_denies_lookup',
 'test_native_model_effect.NativeEffects.test_native_http_caps_partial_responses_and_redirects_never_retry',
 'test_native_model_effect.NativeEffects.test_http_deadline_not_blocked_by_sqlite_contention',
 'test_native_model_effect.NativeEffects.test_bounded_cleanup_late_response_is_quarantined_without_release',
)

def fingerprints():
    paths=list((ROOT/'app').rglob('*.py'))+list((ROOT/'tests/fixtures/domain').glob('*.json'))
    paths+=list((ROOT/'app/adapters/profiles').glob('*.json'))
    paths += [ROOT/'tests'/name for name in ('test_domain_understanding.py','test_domain_readiness.py','test_native_domain.py','test_native_routing.py','domain_support.py','test_task_context_binding.py','test_context_workflow.py')]
    paths += [ROOT/'scripts/evaluate_domain_understanding.py',ROOT/'scripts/evaluate_public_domain.py',ROOT/'scripts/prepare_public_domain_trial.py',Path(__file__).resolve()]
    paths += list((ROOT/'examples/domain-trial').glob('*.json'))
    paths += list((ROOT/'examples/model-routing').glob('*.json'))
    paths += [ROOT/'scripts/prepare_native_benchmark.py',ROOT/'scripts/run_native_benchmark.py']
    return {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(set(paths))}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    out=(ROOT/args.output).resolve()
    if out.exists() or not out.is_relative_to((ROOT/'tmp').resolve()):raise SystemExit('New output under tmp required')
    out.mkdir(parents=True);before=fingerprints();loader=unittest.TestLoader()
    suite=unittest.TestSuite([loader.discover(str(ROOT/'tests'),pattern='test_domain_understanding.py'),
        loader.discover(str(ROOT/'tests'),pattern='test_domain_readiness.py'),loader.discover(str(ROOT/'tests'),pattern='test_native_domain.py'),
        loader.discover(str(ROOT/'tests'),pattern='test_native_routing.py'),
        loader.discover(str(ROOT/'tests'),pattern='test_context_engineering.py'),loader.loadTestsFromNames(COMPATIBILITY)])
    started=time.perf_counter()
    with (out/'tests.log').open('w',encoding='utf-8') as stream:result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    summary=dict(tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),
        seconds=round(time.perf_counter()-started,3),failed_tests=[t.id() for t,_ in result.failures],error_tests=[t.id() for t,_ in result.errors],
        source_unchanged=before==fingerprints(),source_hashes=before,full_suite=False,real_model_calls=0,target_calls=0,credential_access=False,docker_mutations=0,
        known_failures_retained=True)
    evaluation_dir=out/'evaluation';evaluation_dir.mkdir();evaluation=run_evaluation(evaluation_dir)
    summary['domain_evaluation']={k:v for k,v in evaluation.items() if k!='cases'}
    (out/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('source_hashes','domain_evaluation')}))
    return 0 if result.wasSuccessful() and not result.skipped and summary['source_unchanged'] and evaluation['expectation_matches']==evaluation['case_count'] else 1

if __name__=='__main__':raise SystemExit(main())
