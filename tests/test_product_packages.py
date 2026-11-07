"""Product generation/package integration: actual services, checkpoints and processes."""
from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from langgraph.types import Command
from app.baseline_contracts import M0Error, canonical_bytes, validate_model
from app.artifact_contracts import ArtifactError, decode_payload
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.package_review_store import PackageReviewStore
from app.core.generation_proposal import (
    GenerationInputV1, InertFileProposalAdapter, PreparedProviderAdapter, PreparedProviderPolicyV1,
)
from app.product_contracts import ProductCursorV1, ProductCursorV2, ProductError, upgrade_cursor
from app.review_contracts import ReviewError
from product_package_support import (
    ROOT, FIXTURES, cart_candidate, process_cli, replace_payload, reviewed_c32_project, wire,
)

PROJECT = '346b212a-b9e1-4582-9ae2-989fc4296a4a'


class ProductPackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ats_packages_')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = ProductWorkspace.initialize(self.root / 'project', 'Package operator', PROJECT)
        self.flow = ProductWorkflow(self.workspace)

    def command(self, kind, action='approve', **changes):
        status = self.flow.status()
        command = dict(schema_version=1, project_id=PROJECT, subject_digest=status[kind + '_digest'],
            request_id=str(uuid4()), decision=action)
        if kind == 'baseline':
            command.update(reason='Explicit criteria review', expected_sequence=status['baseline_review']['project_sequence'])
        else:
            command.update(kind=kind, note='Explicit whole-' + kind + ' review',
                expected_sequence=status[kind + '_review']['review_sequence'],
                expected_m0_sequence=status['baseline_review']['project_sequence'] if action == 'approve' else None)
        command.update(changes)
        return command

    def plan_reviewed(self):
        self.flow.import_requirements(str(FIXTURES / 'cart_source.json'), str(FIXTURES / 'cart_baseline_draft.json'))
        self.flow.review('baseline', self.command('baseline'))
        self.flow.submit_scenarios(str(FIXTURES / 'cart_plan_proposal.json'))
        return self.flow.review('plan', self.command('plan'))

    def submit(self, candidate=None):
        path = FIXTURES / 'cart_artifact_candidate.json'
        if candidate is not None:
            path = self.root / 'candidate.json'; path.write_bytes(wire(candidate))
        return self.flow.propose_generation(str(path))

    def candidate(self):
        return json.loads((FIXTURES / 'cart_artifact_candidate.json').read_bytes())

    def reviewed_package(self):
        self.plan_reviewed(); self.submit()
        return self.flow.review('package', self.command('package'))

    def code(self, expected, call):
        with self.assertRaises((ProductError, M0Error, ArtifactError, ReviewError)) as caught:
            call()
        self.assertEqual(expected, caught.exception.code)

    def test_complete_real_store_chain_bytes_annotations_and_restart(self):
        old = self.plan_reviewed(); baseline_file = self.workspace.baseline.path.read_bytes()
        project_file = self.workspace.path('project.json').read_bytes()
        status = self.submit()
        self.assertEqual('package_review_required', status['stage'])
        self.assertEqual(1, status['package_review']['review_sequence'])  # Plan review only.
        self.assertFalse(status['package_review']['package_review_effective'])
        self.assertEqual('package_reviewed', self.flow.review('package', self.command('package'))['stage'])
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        result = reopened.status(inspect=True)
        self.assertEqual(('package_reviewed', 'candidate_reviewed', 'disabled', 2),
            (result['stage'], result['generation'], result['execution'], result['cursor_schema_version']))
        self.assertEqual(old['baseline_digest'], result['baseline_digest'])
        self.assertEqual(old['plan_digest'], result['plan_digest'])
        self.assertEqual(project_file, self.workspace.path('project.json').read_bytes())
        self.assertEqual(baseline_file, self.workspace.baseline.path.read_bytes())
        package = result['package']; manifest = package['manifest']
        self.assertEqual(8, len(manifest['files']))
        self.assertEqual(5, len(manifest['tests']))
        payloads = {p['path']: base64.b64decode(p['content_base64']) for p in package['payloads']}
        for entry in manifest['files']:
            self.assertEqual('sha256:' + hashlib.sha256(payloads[entry['path']]).hexdigest(), entry['digest'])
        spec = payloads['specs/cart.spec.ts']
        annotations = set(re.findall(rb"type: 'ats.test_id', description: '([^']+)'", spec))
        self.assertEqual({t['test_id'].encode() for t in manifest['tests']}, annotations)
        scenarios = {s['scenario_id']: s for s in result['plan']['scenarios']}
        for test in manifest['tests']:
            scenario = scenarios[test['scenario_id']]
            self.assertEqual(scenario['criterion_id'], test['assertions'][0]['criterion_id'])
            span = test['assertions'][0]
            assertion = spec[span['start_byte']:span['end_byte']]
            if scenario['scenario_key'] in ('quantity-2', 'quantity-0', 'quantity-6'):
                self.assertIn(b"toHaveText('3998')", assertion)
            if scenario['scenario_key'] in ('quantity-0', 'quantity-6'):
                self.assertIn(b'toBeVisible()', assertion)
                self.assertIn(b"toHaveValue('2')", assertion)
        self.assertEqual(result['package_digest'], result['plan_history']['decisions'][-1]['subject_digest'])
        self.assertEqual('package_reviewed', reopened.resume()['stage'])
        self.assertEqual([], result['blockers'])
        self.assertEqual('unverified', result['closure_status'])
        self.assertFalse(result['package_review']['execution_authorized'])
        self.assertEqual(spec.decode(), reopened.inspect_file('specs/cart.spec.ts')['content_utf8'])
        self.code('UNKNOWN_FILE', lambda: reopened.inspect_file('../../outside'))

    def test_missing_or_pending_plan_cannot_submit_package(self):
        self.code('REQUIREMENTS_REQUIRED', self.submit)
        self.plan_reviewed(); self.flow.review('plan', self.command('plan', 'revoke'))
        self.code('PLAN_NOT_REVIEWED', self.submit)
        self.assertNotIn('package_digest', self.flow.status())

    def test_rejected_pending_and_revoked_packages_stay_blocked(self):
        self.plan_reviewed(); self.submit()
        self.assertEqual('package_review_required', self.flow.resume()['stage'])
        self.flow.review('package', self.command('package', 'reject'))
        self.assertEqual('package_blocked', self.flow.resume()['stage'])
        self.assertFalse(self.flow.status()['package_review']['package_review_effective'])
        self.flow.review('package', self.command('package'))
        self.flow.review('package', self.command('package', 'revoke'))
        self.assertEqual('package_blocked', self.flow.resume()['stage'])
        self.assertEqual('disabled', self.flow.status()['execution'])

    def test_changed_payload_without_new_hash_is_rejected_and_old_bytes_retained(self):
        original = self.reviewed_package(); candidate = self.candidate()
        candidate['payloads'][0]['content_base64'] = base64.b64encode(b'altered reviewed bytes').decode()
        self.code('INTEGRITY_ERROR', lambda: self.submit(candidate))
        status = self.flow.status()
        self.assertEqual(original['package_digest'], status['package_digest'])
        self.assertTrue(status['package_review']['package_review_effective'])

    def test_changed_valid_revision_is_pending_without_inherited_review(self):
        original = self.reviewed_package(); candidate = self.candidate()
        path = 'pages/cart.page.ts'
        before = base64.b64decode(next(p['content_base64'] for p in candidate['payloads'] if p['path'] == path))
        replace_payload(candidate, path, before + b'\n// Separately proposed revision.\n')
        revised = self.submit(candidate)
        self.assertNotEqual(original['package_digest'], revised['package_digest'])
        self.assertEqual('package_review_required', revised['stage'])
        self.assertFalse(revised['package_review']['package_review_effective'])
        self.assertEqual(2, len(self.workspace.reviews.snapshot().decisions))

    def test_baseline_and_parent_plan_revocations_invalidate_package(self):
        self.reviewed_package()
        self.flow.review('plan', self.command('plan', 'revoke'))
        self.assertFalse(self.flow.status()['package_review']['package_review_effective'])
        self.flow.review('plan', self.command('plan'))
        status = self.flow.status()
        self.assertIn('PARENT_PLAN_APPROVAL_CHANGED', status['package_review']['blockers'])
        self.flow.review('package', self.command('package'))
        self.assertTrue(self.flow.status()['package_review']['package_review_effective'])
        self.flow.review('baseline', self.command('baseline', 'revoke'))
        self.assertEqual('baseline_blocked', self.flow.status()['stage'])
        self.assertIn('BASELINE_NOT_ACTIVE', self.flow.status()['package_review']['blockers'])

    def test_changed_baseline_and_plan_selection_clear_package_without_rebinding(self):
        original = self.reviewed_package()
        proposal = json.loads((FIXTURES / 'cart_plan_proposal.json').read_bytes())
        proposal['scenarios'][0]['title'] += ' revised'
        path = self.root / 'plan.json'; path.write_bytes(wire(proposal))
        status = self.flow.submit_scenarios(str(path))
        self.assertNotIn('package_digest', status)
        self.assertEqual(2, self.flow.status()['cursor_schema_version'])
        self.flow.review('plan', self.command('plan'))
        self.code('AUTHORITY_MISMATCH', self.submit)
        draft = json.loads((FIXTURES / 'cart_baseline_draft.json').read_bytes())
        draft['parent_digest'] = original['baseline_digest']; draft['criteria'][0]['preconditions'].append('Reviewed clarification')
        path = self.root / 'baseline.json'; path.write_bytes(wire(draft))
        status = self.flow.import_requirements(str(FIXTURES / 'cart_source.json'), str(path))
        self.assertNotIn('package_digest', status)
        self.assertEqual(2, self.flow.status()['cursor_schema_version'])
        self.assertEqual('baseline_review_required', status['stage'])

    def test_duplicate_foreign_missing_and_invalid_assertion_mappings(self):
        self.plan_reviewed()
        cases = [
            (lambda c: c['manifest']['tests'].append(copy.deepcopy(c['manifest']['tests'][0])), 'DUPLICATE_ID'),
            (lambda c: c['manifest']['scenario_dispositions'].pop(), 'INVALID_REFERENCE'),
            (lambda c: c['manifest']['tests'][0]['assertions'][0].update(criterion_id=str(uuid4())), 'INVALID_REFERENCE'),
            (lambda c: c['manifest']['tests'][0]['assertions'][0].update(end_byte=999999), 'INVALID_REFERENCE'),
            (lambda c: c['manifest'].update(plan_digest='sha256:' + '0' * 64), 'AUTHORITY_MISMATCH'),
            (lambda c: c['payloads'].pop(), 'INTEGRITY_ERROR'),
            (lambda c: c['manifest']['files'][0].update(path='../outside'), 'PATH_POLICY'),
            (lambda c: c.update(approved=True), 'UNKNOWN_FIELD'),
        ]
        for mutate, code in cases:
            with self.subTest(code=code):
                candidate = self.candidate(); mutate(candidate)
                self.code(code, lambda: self.submit(candidate))
                self.assertNotIn('package_digest', self.flow.status())

    def test_unbuilt_scope_is_rejected_by_product_policy_without_selection(self):
        self.plan_reviewed(); candidate = self.candidate()
        scenario = candidate['manifest']['tests'].pop()['scenario_id']
        next(d for d in candidate['manifest']['scenario_dispositions'] if d['scenario_id'] == scenario).update(
            status='unbuilt', reason='No candidate for this scenario')
        self.code('PACKAGE_INCOMPLETE', lambda: self.submit(candidate))
        self.assertNotIn('package_digest', self.flow.status())

    def test_package_review_commit_before_checkpoint_replay_is_one_decision(self):
        self.plan_reviewed(); self.submit(); command = self.command('package')
        original = self.workspace.reviews._checkpoint
        def crash(stage):
            if stage == 'committed' and len(self.workspace.reviews.snapshot().decisions) == 2:
                raise RuntimeError('simulated loss after package review committed')
        self.workspace.reviews._checkpoint = crash
        with self.assertRaisesRegex(RuntimeError, 'simulated loss'):
            self.flow.review('package', command)
        self.workspace.reviews._checkpoint = original
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        self.assertEqual('package_reviewed', reopened.resume()['stage'])
        self.assertEqual('package_reviewed', reopened.review('package', command)['stage'])
        self.assertEqual(2, len(self.workspace.reviews.snapshot().decisions))

    def test_stale_command_has_explicit_safe_clear_and_exact_retry_recovery(self):
        self.plan_reviewed(); self.submit(); stale = self.command('package')
        self.flow.review('package', self.command('package', 'reject'))
        self.code('STALE_SEQUENCE', lambda: self.flow.review('package', stale))
        status = self.flow.status()
        self.assertEqual(stale['request_id'], status['recovery_action']['request_id'])
        self.code('FAILED_REQUEST_MISMATCH', lambda: self.flow.clear_review_request(str(uuid4())))
        cleared = self.flow.clear_review_request(stale['request_id'])
        self.assertFalse(cleared['request_decision_recorded'])
        self.assertEqual('rejected', cleared['package_review']['raw_status'])
        self.assertEqual('waiting', self.flow.status()['checkpoint_state'])
        self.assertEqual('package_reviewed', self.flow.review('package', self.command('package'))['stage'])
        self.assertEqual(3, len(self.workspace.reviews.snapshot().decisions))

    def test_forged_resume_and_cursor_never_create_package_review(self):
        self.plan_reviewed(); self.submit()
        with self.flow.session() as (graph, _):
            graph.invoke(Command(resume={'approved': True, 'package_review_effective': True}), self.flow.config)
            cursor = self.flow._cursor(graph).model_dump(mode='json')
        self.assertEqual(1, len(self.workspace.reviews.snapshot().decisions))
        self.assertEqual('package_review_required', self.flow.resume()['stage'])
        self.code('UNKNOWN_FIELD', lambda: self.workspace.check_cursor({**cursor, 'package_approved': True}))
        self.code('CURSOR_IDENTITY_MISMATCH', lambda: self.workspace.check_cursor({**cursor, 'project_id': str(uuid4())}))
        self.code('UNSUPPORTED_VERSION', lambda: self.workspace.check_cursor({**cursor, 'schema_version': 3}))

    def test_exact_existing_c32_project_checkpoint_transitions_without_identity_loss(self):
        old_workspace = self.root / 'c32_project'
        before = reviewed_c32_project(self.root, old_workspace)
        flow = ProductWorkflow(ProductWorkspace(old_workspace))
        binding = (old_workspace / 'project.json').read_bytes()
        baseline = (old_workspace / 'baseline.sqlite3').read_bytes()
        original_history = flow.status(inspect=True)['plan_history']['decisions']
        self.assertEqual(1, flow.status()['cursor_schema_version'])
        self.assertEqual('plan_reviewed', flow.resume()['stage'])
        status = flow.propose_generation(str(FIXTURES / 'cart_artifact_candidate.json'))
        self.assertEqual('package_review_required', status['stage'])
        self.assertEqual(2, flow.status()['cursor_schema_version'])
        self.assertEqual(binding, (old_workspace / 'project.json').read_bytes())
        self.assertEqual(baseline, (old_workspace / 'baseline.sqlite3').read_bytes())
        self.assertEqual(original_history, flow.status(inspect=True)['plan_history']['decisions'])
        self.assertEqual(before['thread_id'], status['thread_id'])
        self.assertEqual(before['plan_digest'], status['plan_digest'])
        current = {c['checkpoint_id'] for c in flow.list_checkpoints()['checkpoints']}
        self.assertTrue(set(before['old_checkpoint_ids']) <= current)

    def test_existing_c32_pending_plan_interrupt_can_resume_then_upgrade(self):
        workspace = self.root / 'c32_project'
        old = reviewed_c32_project(self.root, workspace, approve_plan=False)
        code, status, error = process_cli(workspace, 'review-plan', '--subject', old['plan_digest'], '--decision', 'approve',
            '--expected-sequence', '0', '--expected-m0-sequence', '1', '--request-id', str(uuid4()), '--reason', 'Continued original review')
        self.assertEqual(0, code, (status, error))
        self.assertEqual('plan_reviewed', status['stage'])
        code, status, error = process_cli(workspace, 'propose-generation', '--file', str(FIXTURES / 'cart_artifact_candidate.json'))
        self.assertEqual(0, code, (status, error))
        self.assertEqual('package_review_required', status['stage'])

    def test_actual_process_exit_after_package_review_commit(self):
        self.plan_reviewed(); self.submit(); command = self.command('package')
        program = '''import json,os,sys
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
w=ProductWorkspace(sys.argv[1])
def crash(stage):
    if stage=='committed' and len(w.reviews.snapshot().decisions)==2: os._exit(73)
w.reviews._checkpoint=crash
ProductWorkflow(w).review('package',json.loads(sys.argv[2]))
'''
        result = subprocess.run([sys.executable, '-B', '-c', program, str(self.workspace.root), json.dumps(command)],
            cwd=ROOT, capture_output=True, text=True, timeout=45)
        self.assertEqual(73, result.returncode, result.stderr)
        code, status, error = process_cli(self.workspace.root, 'resume')
        self.assertEqual(0, code, (status, error))
        self.assertEqual('package_reviewed', status['stage'])
        self.assertEqual(2, len(self.workspace.reviews.snapshot().decisions))

    def test_large_m2_payload_uses_m2_decoder_not_m0_ordinary_strings(self):
        self.plan_reviewed(); candidate = self.candidate()
        replace_payload(candidate, 'pages/cart.page.ts', b'// Inert byte custody only.\n' * 2000)
        self.assertEqual('package_review_required', self.submit(candidate)['stage'])

    def test_prepared_provider_adapter_is_typed_finite_and_always_disabled(self):
        self.plan_reviewed()
        with self.flow.session() as (graph, _):
            cursor = self.flow._cursor(graph)
        inputs = GenerationInputV1(schema_version=1, baseline=self.workspace.snapshot(cursor.baseline_digest),
            plan=self.workspace.plan(cursor))
        candidate = InertFileProposalAdapter((FIXTURES / 'cart_artifact_candidate.json').read_bytes()).propose(inputs)
        self.assertEqual(5, len(candidate.manifest.tests))
        policy = dict(schema_version=1, provider_id='future-provider', model_id='exact-model-required',
            deployment_id='exact-deployment-required', prompt_digest='sha256:' + '0' * 64,
            disclosure_review_id=str(uuid4()), max_attempts=2, max_input_tokens=16384, max_output_tokens=8192,
            max_total_tokens=49152, max_cost_microusd=1000000, deadline_seconds=60)
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')):
            adapter = PreparedProviderAdapter(PreparedProviderPolicyV1(**policy))
            self.code('PROVIDER_GENERATION_DISABLED', lambda: adapter.propose(inputs))
        for field, value in (('max_attempts', 0), ('max_attempts', 4), ('max_cost_microusd', 0), ('max_input_tokens', True)):
            self.code('INVALID_INPUT', lambda f=field, v=value: validate_model(PreparedProviderPolicyV1, {**policy, f: v}))

    def test_package_registration_commit_before_cursor_selection_is_idempotent(self):
        self.plan_reviewed()
        from app.core import package_review_service as service
        original = service.register_package
        def crash(*args):
            original(*args)
            raise RuntimeError('registered before checkpoint selection')
        with patch.object(service, 'register_package', crash):
            with self.assertRaisesRegex(RuntimeError, 'registered before'):
                self.submit()
        self.assertNotIn('package_digest', self.flow.status())
        self.assertEqual('package_review_required', self.submit()['stage'])
        self.assertEqual(1, len([key for key in self.workspace.reviews.snapshot().subjects if key[0] == 'package']))
        self.assertEqual(1, len(self.workspace.reviews.snapshot().decisions))

    def test_cli_package_review_inspection_stale_clear_and_execution_disabled(self):
        self.plan_reviewed()
        def call(expected, *args):
            code, value, error = process_cli(self.workspace.root, *args)
            self.assertEqual(expected, code, (value, error))
            return value
        status = call(0, 'propose-generation', '--file', str(FIXTURES / 'cart_artifact_candidate.json'))
        subject = status['package_digest']
        self.assertIn("toHaveText('3998')", call(0, 'inspect-file', '--path', 'specs/cart.spec.ts')['content_utf8'])
        self.assertEqual('INVALID_ARGUMENTS', call(2, 'review-package')['error']['code'])
        self.assertEqual(1, len(self.workspace.reviews.snapshot().decisions))
        call(0, 'review-package', '--subject', subject, '--decision', 'approve', '--expected-sequence', '1',
             '--expected-m0-sequence', '1', '--request-id', str(uuid4()), '--reason', 'Inspected exact files and mappings')
        self.assertEqual('package_reviewed', call(0, 'resume')['stage'])
        request = str(uuid4())
        self.assertEqual('STALE_SEQUENCE', call(2, 'review-package', '--subject', subject, '--decision', 'approve',
            '--expected-sequence', '1', '--expected-m0-sequence', '1', '--request-id', request,
            '--reason', 'Deliberately stale operator sequence')['error']['code'])
        recovery = call(0, 'status')['recovery_action']
        self.assertEqual(request, recovery['request_id'])
        cleared = call(0, 'clear-review-request', '--request-id', request)
        self.assertFalse(cleared['request_decision_recorded'])
        self.assertTrue(cleared['package_review']['package_review_effective'])
        self.assertEqual('WORKER_UNQUALIFIED', call(3, 'execute')['code'])
        self.assertEqual(2, len(self.workspace.reviews.snapshot().decisions))

    def test_copied_candidate_is_immutable_and_corruption_fails_closed(self):
        self.plan_reviewed(); path = self.root / 'candidate.json'
        path.write_bytes((FIXTURES / 'cart_artifact_candidate.json').read_bytes())
        original = self.flow.propose_generation(str(path))
        path.write_bytes(b'{}')
        self.assertEqual(original['package_digest'], self.flow.status()['package_digest'])
        with self.flow.session() as (graph, _):
            cursor = self.flow._cursor(graph)
        self.workspace.path(cursor.package_input_digest[7:] + '.json').write_bytes(b'{}')
        self.code('INPUT_INTEGRITY_ERROR', self.flow.status)

    def test_clearing_committed_failed_request_preserves_the_decision(self):
        self.plan_reviewed(); self.submit(); command = self.command('package')
        original = self.workspace.reviews._checkpoint
        def crash(stage):
            if stage == 'committed' and len(self.workspace.reviews.snapshot().decisions) == 2:
                raise RuntimeError('lost committed response')
        self.workspace.reviews._checkpoint = crash
        with self.assertRaisesRegex(RuntimeError, 'lost committed response'):
            self.flow.review('package', command)
        self.workspace.reviews._checkpoint = original
        result = self.flow.clear_review_request(command['request_id'])
        self.assertTrue(result['request_decision_recorded'])
        self.assertEqual('package_reviewed', result['stage'])
        self.assertEqual(2, len(self.workspace.reviews.snapshot().decisions))
        self.assertEqual('complete', self.flow.status()['checkpoint_state'])

    def test_fresh_process_full_package_journey_has_only_contained_writes(self):
        self.plan_reviewed()
        program = '''import os,pathlib,sys
from urllib.parse import unquote,urlsplit
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from uuid import uuid4
root=pathlib.Path(sys.argv[1]).resolve()
flow=ProductWorkflow(ProductWorkspace(root))
def contained(value):
    if isinstance(value,(str,bytes,os.PathLike)) and not pathlib.Path(value).resolve().is_relative_to(root):
        raise AssertionError('write outside workspace')
def guard(event,args):
    if event in ('subprocess.Popen','socket.__new__','socket.connect','os.system'): raise AssertionError('forbidden effect')
    if event=='open':
        mode,flags=args[1],args[2]
        if isinstance(mode,str) and any(c in mode for c in 'wax+') or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC): contained(args[0])
    if event in ('os.mkdir','os.remove','os.rmdir'): contained(args[0])
    if event=='sqlite3.connect':
        value=args[0]
        if isinstance(value,str) and value.startswith('file:'):
            value=unquote(urlsplit(value).path)
            if os.name=='nt' and value.startswith('/'): value=value[1:]
        contained(value)
    if event in ('os.rename','os.link'): contained(args[0]);contained(args[1])
sys.addaudithook(guard)
s=flow.propose_generation(sys.argv[2])
flow.inspect_file('specs/cart.spec.ts')
flow.review('package',dict(schema_version=1,project_id=s['project_id'],kind='package',subject_digest=s['package_digest'],
    request_id=str(uuid4()),decision='approve',expected_sequence=1,expected_m0_sequence=1,note='Guarded package review'))
assert flow.resume()['stage']=='package_reviewed'
assert flow.status(inspect=True)['execution']=='disabled'
assert 'app.config' not in sys.modules
assert 'app.core.evaluator_engine' not in sys.modules
'''
        result = subprocess.run([sys.executable, '-B', '-c', program, str(self.workspace.root),
            str(FIXTURES / 'cart_artifact_candidate.json')], cwd=ROOT, capture_output=True, text=True, timeout=50)
        self.assertEqual(0, result.returncode, result.stderr)

    def test_no_provider_network_shell_browser_materialization_or_legacy_effects(self):
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')), \
             patch.object(os, 'system', side_effect=AssertionError('shell forbidden')):
            self.reviewed_package(); self.flow.resume(); self.flow.status(inspect=True)
            self.flow.inspect_file('playwright.config.ts')
        for module in ('app.config', 'app.core.react_controller', 'app.core.evaluator_engine',
                       'app.agents.codegen_agent', 'app.llm.router', 'playwright'):
            self.assertNotIn(module, sys.modules)
        self.assertFalse(list(self.workspace.root.rglob('*.ts')))
        self.assertFalse((self.workspace.root / 'node_modules').exists())


if __name__ == '__main__':
    unittest.main()
