"""Offline source-bound onboarding and real operator CLI continuation."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4

from app.baseline_contracts import M0Error, canonical_bytes
from app.core.baseline_review import freeze_baseline, validate_draft
from app.core.application_scope import inspect_application
from app.product_contracts import ProductError

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / 'examples/realworld/article-ownership'


class ApplicationOnboardingTests(unittest.TestCase):
    def setUp(self):
        self.baseline = freeze_baseline(validate_draft((EXAMPLE / 'baseline.draft.json').read_bytes()))
        self.value = json.loads((EXAMPLE / 'onboarding.proposed.json').read_bytes())

    def inspect(self, value=None, active=False):
        return inspect_application(value or self.value, self.baseline, baseline_active=active)

    def deny(self, value, code):
        with self.assertRaises((M0Error, ProductError)) as raised:
            self.inspect(value)
        self.assertEqual(code, raised.exception.code)

    def test_real_source_baseline_and_exact_predecessor_selection(self):
        result = self.inspect()
        self.assertEqual(['sign-in', 'create-article', 'ownership', 'cleanup'], result['ordered_journeys'])
        self.assertEqual(7, len(result['selected_criterion_ids']))
        self.assertEqual(2, len(result['unselected_criterion_ids']))
        self.assertEqual([], result['missing_predecessor_requirement_ids'])
        self.assertEqual(['slug'], result['unresolved_resource_names'])
        self.assertEqual(16, len(result['proposed_steps']))
        self.assertIn('BASELINE_REVIEW_REQUIRED', result['blockers'])
        self.assertIn('SESSION_NOT_VERIFIED', result['blockers'])
        self.assertFalse(result['runtime_authorized'])
        self.assertFalse(result['execution_authorized'])
        self.assertFalse(result['model_call_authorized'])
        self.assertEqual(0, result['network_requests'])
        source_digest = 'sha256:' + hashlib.sha256((EXAMPLE / 'source-pack.json').read_bytes()).hexdigest()
        self.assertTrue(all(s.content_digest == source_digest for s in self.baseline.sources))

    def test_expectations_are_independent_and_inferences_visible(self):
        evaluation = json.loads((EXAMPLE / 'independent-expectations.json').read_bytes())
        self.assertFalse(evaluation['model_generated'])
        cases = {c['criterion_id']: c for c in evaluation['cases']}
        self.assertEqual(9, len(cases))
        for criterion in self.baseline.criteria:
            self.assertEqual(cases[criterion.criterion_id]['expected'], criterion.expected_outcome)
            self.assertEqual('inferred', criterion.origin)
        inferred = [c for c in cases.values() if 'explicitly inferred' in c['expectation_kind']]
        self.assertEqual(2, len(inferred))

    def test_design_mode_requires_no_browser_target_or_session(self):
        value = copy.deepcopy(self.value)
        value.update(mode='design', targets=[], actors=[])
        for journey in value['journeys']:
            journey['steps'] = []
        result = self.inspect(value, active=True)
        self.assertEqual([], result['blockers'])
        self.assertEqual([], result['proposed_steps'])
        self.assertFalse(result['runtime_authorized'])

    def test_integrated_optional_context_never_grants_authority(self):
        value = copy.deepcopy(self.value)
        value.update(mode='integrated', optional_context=[dict(kind='traces', content_digest='sha256:' + 'a' * 64)])
        result = self.inspect(value, active=True)
        self.assertFalse(result['runtime_authorized'])
        self.assertIn('WORKER_UNQUALIFIED', result['blockers'])
        self.assertNotIn('BASELINE_REVIEW_REQUIRED', result['blockers'])

    def test_foreign_baseline_and_unknown_references_are_denied(self):
        value = copy.deepcopy(self.value); value['baseline_digest'] = 'sha256:' + 'f' * 64
        self.deny(value, 'ONBOARDING_SUBJECT_MISMATCH')
        for field in ('selected_journey_ids',):
            value = copy.deepcopy(self.value); value[field] = ['not-declared']
            self.deny(value, 'ONBOARDING_REFERENCE_INVALID')
        value = copy.deepcopy(self.value); value['journeys'][0]['criterion_ids'] = [str(uuid4())]
        self.deny(value, 'ONBOARDING_REFERENCE_INVALID')
        value = copy.deepcopy(self.value); value['journeys'][0]['steps'][0]['actor_ref'] = 'not-declared'
        self.deny(value, 'ONBOARDING_REFERENCE_INVALID')

    def test_journey_cycles_and_missing_requirement_dependencies_stay_visible(self):
        value = copy.deepcopy(self.value); value['journeys'][0]['predecessor_ids'] = ['ownership']
        self.deny(value, 'ONBOARDING_DEPENDENCY_CYCLE')
        value = copy.deepcopy(self.value); value['journeys'][2]['predecessor_ids'] = []
        result = self.inspect(value)
        self.assertIn('REQUIREMENT_PREDECESSOR_MISSING', result['blockers'])
        self.assertGreater(len(result['missing_predecessor_requirement_ids']), 0)
        self.assertNotIn('create-article', result['ordered_journeys'])

    def test_exploration_never_includes_declared_mutations(self):
        for action, method in [('authenticate', 'POST'), ('create', 'POST'), ('update', 'PUT'), ('delete', 'DELETE')]:
            value = copy.deepcopy(self.value)
            value['journeys'][0]['steps'][0].update(action=action, method=method)
            self.deny(value, 'ONBOARDING_EXPLORATION_MUTATION_DENIED')
        value = copy.deepcopy(self.value); value['journeys'][0]['steps'][0]['method'] = 'POST'
        self.deny(value, 'ONBOARDING_EXPLORATION_MUTATION_DENIED')

    def test_origins_reject_credentials_redirects_paths_and_noncanonical_forms(self):
        for origin in ('https://user:password@site.invalid', 'https://site.invalid/path',
                       'https://site.invalid?next=https://other.invalid', 'https://site.invalid#fragment',
                       'https://SITE.invalid', 'https://site.invalid:0', 'https://site.invalid:99999',
                       'file://site.invalid', 'https://site.invalid\\@other.invalid'):
            value = copy.deepcopy(self.value); value['targets'][0]['origin'] = origin
            self.deny(value, 'ONBOARDING_ORIGIN_INVALID')

    def test_unknown_routes_and_encoded_traversal_fail_before_exploration(self):
        for path in ('//evil.invalid', '/../admin', '/x/../admin', '/%2e%2e/admin',
                     '/article/{bad-name}', '/api/articles?next=secret', '/article/{slug}/#x', '/a\\b'):
            value = copy.deepcopy(self.value); value['journeys'][0]['steps'][0]['path_template'] = path
            self.deny(value, 'ONBOARDING_ROUTE_INVALID')

    def test_finite_limits_versions_and_raw_session_fields_are_rejected(self):
        for field, bad in [('pages', 101), ('depth', 11), ('interactions', -1), ('seconds', 601)]:
            value = copy.deepcopy(self.value); value['discovery_limits'][field] = bad
            self.deny(value, 'INVALID_INPUT')
        value = copy.deepcopy(self.value); value['schema_version'] = 2
        self.deny(value, 'UNSUPPORTED_VERSION')
        value = copy.deepcopy(self.value); value['actors'][0]['password'] = 'must-never-be-echoed'
        self.deny(value, 'UNKNOWN_FIELD')

    def test_identity_and_session_handles_cannot_be_shared_across_actors(self):
        for field in ('identity_ref', 'session_ref'):
            value = copy.deepcopy(self.value); handle = str(uuid4())
            value['actors'][0][field] = value['actors'][1][field] = handle
            self.deny(value, 'ONBOARDING_DUPLICATE_ID')

    def test_production_requires_https_and_remains_explicitly_blocked(self):
        value = copy.deepcopy(self.value); value['environment_kind'] = 'production'
        self.assertIn('PRODUCTION_POLICY_REVIEW_REQUIRED', self.inspect(value)['blockers'])
        value['targets'][0]['origin'] = 'http://site.invalid:80'
        self.deny(value, 'ONBOARDING_ORIGIN_INVALID')

    def test_another_application_has_no_core_conduit_route_assumptions(self):
        value = copy.deepcopy(self.value); value['application_ref'] = 'issue-tracker'
        value['journeys'][1]['steps'][2]['path_template'] = '/tickets/{ticket_id}'
        self.assertEqual(['slug', 'ticket_id'], self.inspect(value)['unresolved_resource_names'])

    def test_actual_guarded_cli_import_inspection_and_restart_never_approve(self):
        with tempfile.TemporaryDirectory(prefix='ats_onboarding_') as folder:
            workspace = Path(folder) / 'project'
            def call(*args, expected=0):
                child = subprocess.run([sys.executable, '-B', str(ROOT / 'tests/native_cli_process.py'),
                    '--workspace', str(workspace), *map(str, args)], cwd=ROOT, capture_output=True, text=True, timeout=45)
                self.assertEqual(expected, child.returncode, child.stdout + child.stderr)
                self.assertFalse(child.stderr)
                return json.loads(child.stdout)
            call('init', '--project-id', self.baseline.project_id, '--reviewer', 'Offline onboarding operator')
            imported = call('import-requirements', '--source', EXAMPLE / 'source-pack.json', '--draft', EXAMPLE / 'baseline.draft.json')
            self.assertEqual('baseline_review_required', imported['stage'])
            before = {name: (workspace / name).read_bytes() for name in ('baseline.sqlite3', 'reviews.sqlite3', 'checkpoints.sqlite3')}
            first = call('inspect-application', '--file', EXAMPLE / 'onboarding.proposed.json')
            second = call('inspect-application', '--file', EXAMPLE / 'onboarding.proposed.json')
            self.assertEqual(first, second)
            self.assertEqual(before, {name: (workspace / name).read_bytes() for name in before})
            resumed = call('resume')
            self.assertEqual('pending', resumed['baseline_review']['status'])
            self.assertEqual(0, resumed['baseline_review']['project_sequence'])
            self.assertEqual('disabled', resumed['execution'])
            self.assertFalse((workspace / 'model-effects-v2.sqlite3').exists())
            bad = copy.deepcopy(self.value); bad['actors'][0]['password'] = 'must-never-be-echoed'
            bad_path = Path(folder) / 'bad.json'; bad_path.write_bytes(canonical_bytes(bad))
            rejected = call('inspect-application', '--file', bad_path, expected=2)
            self.assertNotIn('must-never-be-echoed', json.dumps(rejected))
            self.assertEqual('UNKNOWN_FIELD', rejected['error']['code'])
