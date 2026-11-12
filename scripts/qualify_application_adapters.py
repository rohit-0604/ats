"""Focused offline qualification; no existing project, Docker or provider access.

Use a new ignored output directory. This exercises fixed, trusted test fixtures,
not generated target code. Run from the repository root with the existing venv.
"""
import argparse
import hashlib
import json
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
MODULES = (
    'test_application_adapters', 'test_secure_foundation', 'test_api_execution',
    'test_diagnostic_trial_boundary', 'test_failure_diagnosis', 'test_selected_api_package',
    'test_product_cli', 'test_product_workflow', 'test_product_packages', 'test_operator_console',
    'test_m0_regressions', 'test_m1_plan_boundaries', 'test_m2_artifact_boundaries',
    'test_m3_result_boundaries', 'test_m4_contracts', 'test_m4_authority_guards',
    'test_m5_contracts_closure', 'test_m5_handoff',
)
REVIEW_MODULES = (
    'test_application_adapters', 'test_secure_foundation', 'test_api_execution',
    'test_diagnostic_trial_boundary', 'test_failure_diagnosis',
    'test_application_api_discovery', 'test_loopback_read_gateway', 'test_realworld_api',
    'test_m5_handoff',
)


def fingerprints():
    paths = list((ROOT/'app').rglob('*.py')) + list((ROOT/'app/adapters').rglob('*.json'))
    paths += list((ROOT/'app/adapters').rglob('*.mjs'))
    paths += list((ROOT/'examples/applications').rglob('*.json'))
    paths += [ROOT/'main.py', Path(__file__).resolve()]
    paths += [ROOT/'tests'/(module+'.py') for module in sorted(set(MODULES + REVIEW_MODULES))]
    return {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--review-delta', action='store_true', help='Affected follow-up only; retains the known pre-M2 source-freeze assertion')
    args = parser.parse_args()
    output = (ROOT/args.output).resolve()
    if not output.is_relative_to((ROOT/'tmp').resolve()) or output.exists():
        raise SystemExit('A new directory under tmp is required')
    output.mkdir(parents=True)
    before = fingerprints()
    loader = unittest.TestLoader()
    modules = REVIEW_MODULES if args.review_delta else MODULES
    suite = unittest.TestSuite(loader.discover(str(ROOT/'tests'), pattern=module+'.py') for module in modules)
    if args.review_delta:
        sys.path.insert(0, str(ROOT/'tests'))
        suite.addTests(loader.loadTestsFromName('test_m2_artifact_boundaries.ArtifactBoundaries.test_m2_ac_26_protected_sources_and_golden_contracts'))
    started = time.perf_counter()
    with (output/'tests.log').open('w', encoding='utf-8') as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    record = dict(profile='application-adapter-offline-v1', modules=modules, review_delta=args.review_delta,
                  tests=result.testsRun, seconds=round(time.perf_counter()-started, 3),
                  failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped),
                  source_hashes=before, source_unchanged=before == fingerprints(),
                  qualification='controlled fixtures only; no actual second-app target or trusted M3 evidence')
    (output/'result.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in record.items() if k != 'source_hashes'}), flush=True)
    return 0 if result.wasSuccessful() and not result.skipped and record['source_unchanged'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
