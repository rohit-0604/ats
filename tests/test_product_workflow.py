"""Cross-service product tests with real stores/checkpoints and independent oracles."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from langgraph.types import Command
from app.baseline_contracts import M0Error, canonical_bytes
from app.core.baseline_review import freeze_baseline, import_legacy_bundle, validate_draft
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.plan_contracts import PlanError, scenario_id
from app.product_contracts import ProductError
from app.review_contracts import ReviewError

FIXTURES = Path(__file__).parent / 'fixtures' / 'product'
PROJECT = '346b212a-b9e1-4582-9ae2-989fc4296a4a'


def data(name):
    return json.loads((FIXTURES / name).read_bytes())


class ProductWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ats_product_')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = ProductWorkspace.initialize(self.root / 'project', 'Fixture operator', PROJECT)
        self.flow = ProductWorkflow(self.workspace)

    def write(self, name, value):
        path = self.root / name
        path.write_bytes(canonical_bytes(value))
        return str(path)

    def imported(self, draft=None):
        return self.flow.import_requirements(str(FIXTURES / 'cart_source.json'),
            str(FIXTURES / 'cart_baseline_draft.json') if draft is None else self.write('draft.json', draft))

    def baseline_command(self, decision='approve', **changes):
        status = self.flow.status()
        return dict(schema_version=1, project_id=PROJECT, subject_digest=status['baseline_digest'],
            decision=decision, request_id=str(uuid4()), reason='Explicit fixture review',
            expected_sequence=status['baseline_review']['project_sequence'], **changes)

    def baseline_reviewed(self):
        self.imported()
        return self.flow.review('baseline', self.baseline_command())

    def scenarios(self, draft=None):
        return self.flow.submit_scenarios(str(FIXTURES / 'cart_plan_proposal.json') if draft is None
                                         else self.write('plan.json', draft))

    def plan_command(self, decision='approve'):
        status = self.flow.status()
        return dict(schema_version=1, project_id=PROJECT, kind='plan', subject_digest=status['plan_digest'],
            request_id=str(uuid4()), expected_sequence=status['plan_review']['review_sequence'],
            expected_m0_sequence=status['baseline_review']['project_sequence'] if decision == 'approve' else None,
            decision=decision, note='Explicit whole-plan fixture review')

    def approved(self):
        self.baseline_reviewed()
        self.scenarios()
        return self.flow.review('plan', self.plan_command())

    def assert_code(self, code, call):
        with self.assertRaises((ProductError, M0Error, PlanError, ReviewError)) as error:
            call()
        self.assertEqual(code, error.exception.code)

    def test_exact_source_criteria_five_scenarios_and_persistent_reviews(self):
        self.assertEqual('requirements_pending', self.flow.status()['stage'])
        self.assertEqual('baseline_review_required', self.imported()['stage'])
        before = self.flow.status(inspect=True)
        self.assertEqual((FIXTURES / 'cart_source.json').read_text(), before['source'])
        original = data('cart_baseline_draft.json')
        self.assertEqual({c['criterion_id']: c for c in original['criteria']},
                         {c['criterion_id']: c for c in before['baseline']['criteria']})
        self.assertEqual(original['sources'], before['baseline']['sources'])
        self.assertEqual('scenarios_required', self.flow.review('baseline', self.baseline_command())['stage'])
        self.assertEqual('plan_review_required', self.scenarios()['stage'])
        self.assertEqual('plan_reviewed', self.flow.review('plan', self.plan_command())['stage'])
        # Reopen both the app stores and actual SqliteSaver in a new object.
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        final = reopened.status(inspect=True)
        self.assertEqual(('plan_reviewed', 'pending', 'disabled', []),
            (final['stage'], final['generation'], final['execution'], final['blockers']))
        scenarios = final['plan']['scenarios']
        self.assertEqual({'quantity-1', 'quantity-2', 'quantity-5', 'quantity-0', 'quantity-6'},
                         {s['scenario_key'] for s in scenarios})
        criteria = {c['criterion_id']: c for c in final['baseline']['criteria']}
        for scenario in scenarios:
            expected = criteria[scenario['criterion_id']]['expected_outcome']
            self.assertIn('3998', expected)
            if scenario['scenario_key'] in ('quantity-0', 'quantity-6'):
                self.assertTrue(expected.startswith('Show a validation message; retain'))
        self.assertEqual(1, len(final['baseline_history']['decisions']))
        self.assertEqual(final['baseline_digest'], final['baseline_history']['decisions'][0]['subject_digest'])
        self.assertEqual(final['plan_digest'], final['plan_history']['decisions'][0]['subject_digest'])
        self.assertEqual(final, reopened.status(inspect=True))
        self.assertEqual('plan_reviewed', reopened.resume()['stage'])
        self.assertGreater(len(reopened.list_checkpoints()['checkpoints']), 5)

    def test_missing_review_and_forged_resume_never_approve(self):
        self.imported()
        with self.flow.session() as (graph, _):
            graph.invoke(Command(resume={'approved': True, 'execution_authorized': True}), self.flow.config)
        for _ in range(2):
            self.assertEqual('baseline_review_required', self.flow.resume()['stage'])
        self.assertEqual((), self.workspace.baseline.history(PROJECT).decisions)

    def test_baseline_rejection_is_visible_after_restart(self):
        self.imported()
        self.flow.review('baseline', self.baseline_command('reject'))
        status = ProductWorkflow(ProductWorkspace(self.workspace.root)).resume()
        self.assertEqual('baseline_blocked', status['stage'])
        self.assertIn('BASELINE_NOT_ACTIVE', status['blockers'])

    def test_whole_plan_rejection_and_revocation(self):
        self.baseline_reviewed(); self.scenarios()
        self.assertEqual('plan_blocked', self.flow.review('plan', self.plan_command('reject'))['stage'])
        self.assertEqual('plan_reviewed', self.flow.review('plan', self.plan_command())['stage'])
        status = self.flow.review('plan', self.plan_command('revoke'))
        self.assertEqual('plan_blocked', status['stage'])
        self.assertEqual('not_started', status['generation'])
        self.assertEqual('plan_blocked', self.flow.resume()['stage'])

    def test_baseline_revocation_invalidates_already_finished_graph(self):
        self.approved()
        self.flow.review('baseline', self.baseline_command('revoke'))
        status = self.flow.resume()
        self.assertEqual('baseline_blocked', status['stage'])
        self.assertIn('BASELINE_NOT_ACTIVE', status['plan_review']['blockers'])
        self.assertFalse(status['plan_review']['plan_review_effective'])

    def test_external_revocation_reobserved_without_product_checkpoint_write(self):
        self.approved()
        command = self.baseline_command('revoke')
        from app.baseline_contracts import ReviewCommandV1
        self.workspace.baseline.record_review(ReviewCommandV1(**command), self.workspace.baseline.local_context(PROJECT))
        self.assertEqual('baseline_blocked', self.flow.status()['stage'])
        self.assertEqual('baseline_blocked', self.flow.resume()['stage'])

    def test_child_revision_preserves_original_ids_and_requires_new_approval(self):
        old = self.approved()
        draft = data('cart_baseline_draft.json')
        draft['parent_digest'] = old['baseline_digest']
        draft['criteria'][0]['preconditions'].append('Operator-authored clarification')
        revised = self.imported(draft)
        self.assertNotEqual(old['baseline_digest'], revised['baseline_digest'])
        self.assertNotIn('plan_digest', revised)
        self.assertEqual('baseline_review_required', revised['stage'])
        self.assertEqual('approved', self.workspace.baseline.inspect(PROJECT, old['baseline_digest']).review.status)
        self.flow.review('baseline', self.baseline_command())
        self.assertEqual('superseded', self.workspace.baseline.inspect(PROJECT, old['baseline_digest']).review.status)
        self.assert_code('SUBJECT_MISMATCH', lambda: self.scenarios())

    def test_revision_cannot_drop_criterion_or_reselect_root(self):
        old = self.baseline_reviewed()
        draft = data('cart_baseline_draft.json'); draft['parent_digest'] = old['baseline_digest']
        draft['criteria'].pop()
        self.assert_code('PARENT_ID_LOSS', lambda: self.imported(draft))
        # Rejected input must leave the previous usable selection intact.
        self.assertEqual(old['baseline_digest'], self.flow.status()['baseline_digest'])
        self.assertEqual(1, len(self.workspace.baseline.history(PROJECT).decisions))
        draft = data('cart_baseline_draft.json'); draft['criteria'][0]['preconditions'].append('Changed')
        self.assert_code('BASELINE_REVISION_REQUIRED', lambda: self.imported(draft))

    def test_changed_plan_does_not_inherit_approval(self):
        old = self.approved()
        candidate = data('cart_plan_proposal.json'); candidate['scenarios'][0]['title'] += ' revised'
        new = self.scenarios(candidate)
        self.assertNotEqual(old['plan_digest'], new['plan_digest'])
        self.assertEqual('plan_review_required', new['stage'])
        self.assertFalse(new['plan_review']['plan_review_effective'])

    def test_baseline_commit_before_checkpoint_replay_is_one_decision(self):
        self.imported(); command = self.baseline_command()
        def crash(store, stage):
            if stage == 'committed' and store.history(PROJECT).decisions:
                raise RuntimeError('simulated process loss after committed M0 transaction')
        with patch.object(ReviewStore, '_checkpoint', crash):
            with self.assertRaisesRegex(RuntimeError, 'simulated process loss'):
                self.flow.review('baseline', command)
        self.assertEqual(1, len(self.workspace.baseline.history(PROJECT).decisions))
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        self.assertEqual('scenarios_required', reopened.resume()['stage'])
        self.assertEqual('scenarios_required', reopened.review('baseline', command)['stage'])
        self.assertEqual(1, len(self.workspace.baseline.history(PROJECT).decisions))

    def test_plan_commit_before_checkpoint_replay_is_one_decision(self):
        self.baseline_reviewed(); self.scenarios(); command = self.plan_command()
        def crash(_, stage):
            if stage == 'committed':
                raise RuntimeError('simulated process loss after committed plan transaction')
        with patch.object(PackageReviewStore, '_checkpoint', crash):
            with self.assertRaisesRegex(RuntimeError, 'simulated process loss'):
                self.flow.review('plan', command)
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        self.assertEqual('plan_reviewed', reopened.resume()['stage'])
        self.assertEqual('plan_reviewed', reopened.review('plan', command)['stage'])
        self.assertEqual(1, len(self.workspace.reviews.inspect_history().decisions))

    def test_intake_commit_before_checkpoint_replays_same_snapshot(self):
        original = ReviewStore.store_snapshot
        def crash(store, snapshot):
            original(store, snapshot)
            raise RuntimeError('intake crash')
        with patch.object(ReviewStore, 'store_snapshot', crash):
            with self.assertRaisesRegex(RuntimeError, 'intake crash'):
                self.imported()
        # Input registration may commit before the first graph checkpoint; repeat
        # the same explicit import to select that immutable stored snapshot.
        self.assertEqual('baseline_review_required', self.imported()['stage'])
        self.assertEqual('baseline_review_required', self.flow.resume()['stage'])
        self.assertEqual((), self.workspace.baseline.history(PROJECT).decisions)

    def test_stale_baseline_review_does_not_refresh_expected_sequence(self):
        self.imported(); stale = self.baseline_command(); self.flow.review('baseline', self.baseline_command())
        self.assert_code('STALE_SEQUENCE', lambda: self.flow.review('baseline', stale))
        self.assertEqual(1, len(self.workspace.baseline.history(PROJECT).decisions))

    def test_plan_stale_store_sequence_and_stale_m0_sequence(self):
        self.baseline_reviewed(); self.scenarios(); stale = self.plan_command()
        self.flow.review('plan', self.plan_command('reject'))
        self.assert_code('STALE_SEQUENCE', lambda: self.flow.review('plan', stale))
        fresh = dict(stale, request_id=str(uuid4()), expected_sequence=1, expected_m0_sequence=0)
        self.assert_code('STALE_AUTHORITY', lambda: self.flow.review('plan', fresh))

    def test_request_id_content_conflict_is_refused_before_review(self):
        self.imported(); cmd = self.baseline_command(); self.flow.review('baseline', cmd)
        cmd['reason'] = 'Different command'
        self.assert_code('REQUEST_ID_CONFLICT', lambda: self.flow.review('baseline', cmd))

    def test_wrong_project_store_thread_and_cursor_version_refused(self):
        self.imported()
        self.flow.config = {'configurable': {'thread_id': str(uuid4())}}
        self.assert_code('THREAD_IDENTITY_MISMATCH', self.flow.resume)
        self.flow = ProductWorkflow(self.workspace)
        with self.flow.session() as (graph, _):
            cursor = self.flow._cursor(graph).model_dump(mode='json')
        for field in ('project_id', 'thread_id', 'workspace_id', 'review_store_id'):
            self.assert_code('CURSOR_IDENTITY_MISMATCH', lambda f=field:
                self.workspace.check_cursor({**cursor, f: str(uuid4())}))
        self.assert_code('UNSUPPORTED_VERSION', lambda: self.workspace.check_cursor({**cursor, 'schema_version': 2}))
        self.assert_code('UNKNOWN_FIELD', lambda: self.workspace.check_cursor({**cursor, 'approved': True}))
        other = ProductWorkspace.initialize(self.root / 'other', 'Fixture operator', PROJECT)
        # Replace with a genuinely different store, not an argument mock.
        shutil.copyfile(other.reviews.path, self.workspace.reviews.path)
        self.assert_code('STORE_IDENTITY_MISMATCH', self.flow.status)

    def test_wrong_baseline_store_replacement_refused(self):
        self.imported()
        other = ProductWorkspace.initialize(self.root / 'other', 'Other operator')
        self.workspace.baseline.path.unlink()
        shutil.copyfile(other.baseline.path, self.workspace.baseline.path)
        self.assert_code('STORE_IDENTITY_MISMATCH', self.flow.status)

    def test_foreign_baseline_source_mismatch_and_imported_approval_rejected(self):
        draft = data('cart_baseline_draft.json'); draft['project_id'] = str(uuid4())
        self.assert_code('PROJECT_MISMATCH', lambda: self.imported(draft))
        draft = data('cart_baseline_draft.json'); draft['approved'] = True
        self.assert_code('UNKNOWN_FIELD', lambda: self.imported(draft))
        draft = data('cart_baseline_draft.json'); draft['sources'][0]['content_digest'] = 'sha256:' + '0' * 64
        self.assert_code('SOURCE_DIGEST_MISMATCH', lambda: self.imported(draft))
        imported = import_legacy_bundle((FIXTURES / 'legacy_approval_claim.json').read_bytes(), PROJECT, 'cart')
        self.assertIn('LEGACY_APPROVAL_UNTRUSTED', [w.code for w in imported.warnings])
        self.assertEqual('unresolved', imported.draft.criteria[0].clarity)
        # Product only accepts explicitly provenance-bound structured source drafts.
        self.assert_code('SOURCE_DIGEST_MISMATCH', lambda: self.imported(imported.draft.model_dump(mode='json')))
        self.assertEqual('requirements_pending', self.flow.status()['stage'])

    def test_unresolved_and_missing_provenance_visible_but_not_approvable(self):
        draft = data('cart_baseline_draft.json')
        draft['criteria'][0].update(action=None, expected_outcome=None, clarity='unresolved', unresolved_reason='Operator must decide')
        draft['criteria'][1]['source_ids'] = []
        status = self.imported(draft)
        self.assertEqual(2, len(status['approval_blockers']))
        self.assert_code('NOT_APPROVABLE', lambda: self.flow.review('baseline', self.baseline_command()))
        self.assertEqual(0, len(self.workspace.baseline.history(PROJECT).decisions))

    def test_foreign_duplicate_malformed_and_partial_scenarios_rejected(self):
        self.baseline_reviewed()
        for mutate, code in (
            (lambda p: p.update(project_id=str(uuid4())), 'SCENARIO_ID_MISMATCH'),
            (lambda p: p['scenarios'].append(copy.deepcopy(p['scenarios'][0])), 'DUPLICATE_ID'),
            (lambda p: p['dispositions'].pop(), 'INVALID_REFERENCE'),
            (lambda p: p.update(approved=True), 'UNKNOWN_FIELD'),
            (lambda p: p['scenarios'][0].update(steps=[]), 'INVALID_INPUT'),
            (lambda p: p.update(baseline_digest='sha256:' + '0' * 64), 'SUBJECT_MISMATCH'),
        ):
            with self.subTest(code=code):
                candidate = data('cart_plan_proposal.json'); mutate(candidate)
                self.assert_code(code, lambda: self.scenarios(candidate))
                self.assertNotIn('plan_digest', self.flow.status())
        candidate = data('cart_plan_proposal.json')
        foreign = str(uuid4()); candidate['scenarios'][0]['criterion_id'] = foreign
        candidate['scenarios'][0]['scenario_id'] = scenario_id(PROJECT, foreign, candidate['scenarios'][0]['scenario_key'])
        self.assert_code('INVALID_REFERENCE', lambda: self.scenarios(candidate))

    def test_unsupported_and_unplanned_scope_remain_visible_not_ready(self):
        draft = data('cart_baseline_draft.json')
        for criterion in draft['criteria']:
            criterion.update(automation_support='unsupported', support_reason='Manual observation required')
        self.imported(draft); self.flow.review('baseline', self.baseline_command())
        candidate = data('cart_plan_proposal.json'); candidate['baseline_digest'] = self.flow.status()['baseline_digest']
        candidate['scenarios'] = []
        for disposition in candidate['dispositions']:
            disposition.update(status='unsupported', reason='Manual observation required')
        status = self.scenarios(candidate)
        self.assertIn('PLAN_STRUCTURALLY_BLOCKED', status['blockers'])
        self.assertEqual(2, status['plan_review']['plan_assessment']['unsupported_criteria'])
        self.assert_code('NOT_APPROVABLE', lambda: self.flow.review('plan', self.plan_command()))
        self.assertEqual(0, len(self.workspace.reviews.inspect_history().decisions))

    def test_no_network_process_provider_browser_or_legacy_imports(self):
        # Fail the actual effect primitives during the complete real-store journey.
        with patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')), \
             patch.object(subprocess, 'Popen', side_effect=AssertionError('process forbidden')), \
             patch.object(os, 'system', side_effect=AssertionError('shell forbidden')):
            self.approved(); self.flow.resume(); self.flow.status(inspect=True)
        for module in ('app.config', 'app.core.react_controller', 'app.core.evaluator_engine',
                       'app.agents.codegen_agent', 'app.llm.router', 'playwright', 'app.memory.agent_memory'):
            self.assertNotIn(module, sys.modules)
        self.assertFalse(list(self.root.rglob('*.ts')))

    def test_corrupt_immutable_input_and_outside_path_refused(self):
        self.imported()
        with self.flow.session() as (graph, _):
            cursor = self.flow._cursor(graph)
        self.workspace.path(cursor.source_digest[7:] + '.json').write_bytes(b'{}')
        self.assert_code('INPUT_INTEGRITY_ERROR', self.flow.status)
        self.assert_code('PATH_POLICY', lambda: self.workspace.path('../outside.json'))

    def test_plan_resume_payload_cannot_grant_review(self):
        self.baseline_reviewed(); self.scenarios()
        with self.flow.session() as (graph, _):
            graph.invoke(Command(resume={'decision': 'approve', 'plan_review_effective': True}), self.flow.config)
        self.assertEqual('plan_review_required', self.flow.resume()['stage'])
        self.assertEqual((), self.workspace.reviews.inspect_history().decisions)

    def test_wrong_selected_review_subject_cannot_rebind_history(self):
        self.imported(); command = self.baseline_command(); command['subject_digest'] = 'sha256:' + '0' * 64
        self.assert_code('SUBJECT_MISMATCH', lambda: self.flow.review('baseline', command))
        self.assertEqual((), self.workspace.baseline.history(PROJECT).decisions)
        self.assertEqual('baseline_review_required', self.flow.status()['stage'])

    def test_bounded_decoder_duplicate_keys_and_truncated_input_leave_selection_intact(self):
        self.baseline_reviewed()
        for raw, code in ((b'{"schema_version":1,"schema_version":1}', 'INVALID_INPUT'),
                          (b'{"schema_version":', 'INVALID_INPUT'),
                          (b'[' * 33 + b']' * 33, 'LIMIT_EXCEEDED'),
                          (b' ' * (8 * 1024 * 1024 + 1), 'LIMIT_EXCEEDED')):
            with self.subTest(code=code):
                path = self.root / 'bad.json'; path.write_bytes(raw)
                self.assert_code(code, lambda: self.flow.submit_scenarios(str(path)))
                self.assertEqual('scenarios_required', self.flow.status()['stage'])

    def test_incomplete_planned_scope_stays_visible_and_blocks_approval(self):
        self.baseline_reviewed()
        candidate = data('cart_plan_proposal.json')
        invalid = candidate['dispositions'][1]['criterion_id']
        candidate['scenarios'] = [s for s in candidate['scenarios'] if s['criterion_id'] != invalid]
        candidate['dispositions'][1].update(status='unplanned', reason='Operator must supply negative cases')
        status = self.scenarios(candidate)
        self.assertEqual(1, status['plan_review']['plan_assessment']['unplanned_criteria'])
        self.assertIn('PLAN_STRUCTURALLY_BLOCKED', status['blockers'])
        self.assert_code('NOT_APPROVABLE', lambda: self.flow.review('plan', self.plan_command()))

    def test_stale_error_preserved_without_hiding_authoritative_state(self):
        self.imported(); stale = self.baseline_command(); self.flow.review('baseline', self.baseline_command())
        self.assert_code('STALE_SEQUENCE', lambda: self.flow.review('baseline', stale))
        status = self.flow.status()
        self.assertEqual('recovery_required', status['checkpoint_state'])
        self.assertEqual(['CHECKPOINT_TASK_FAILED'], status['checkpoint_blockers'])
        self.assertEqual(stale['request_id'], status['pending_request_id'])
        self.assertEqual('approved', status['baseline_review']['status'])
        # Explicit candidate submission continues the same project, discarding no
        # review records and never upgrading the stale request's sequence.
        self.assertEqual('plan_review_required', self.scenarios()['stage'])

    def test_ambient_cloud_tracing_is_disabled_for_local_journey(self):
        from langsmith.client import Client
        from langsmith.utils import tracing_is_enabled
        with patch.dict(os.environ, {'LANGSMITH_TRACING': 'true', 'LANGCHAIN_TRACING_V2': 'true'}), \
             patch.object(Client, '__init__', side_effect=AssertionError('telemetry forbidden')) as client, \
             patch.object(Client, 'create_run', side_effect=AssertionError('telemetry forbidden')) as create, \
             patch.object(socket, 'socket', side_effect=AssertionError('network forbidden')):
            with self.flow.session():
                self.assertFalse(tracing_is_enabled())
            self.approved(); self.flow.resume(); self.flow.status(inspect=True)
            client.assert_not_called()
            create.assert_not_called()

    def test_rejected_initial_candidate_can_be_corrected_without_losing_scope(self):
        self.imported(); rejected = self.flow.review('baseline', self.baseline_command('reject'))
        corrected = data('cart_baseline_draft.json')
        corrected['criteria'][0]['preconditions'].append('Reviewed clarification before first approval')
        # No approved head exists: M0 requires another root candidate, not a child
        # of the rejected snapshot. Both immutable originals remain inspectable.
        status = self.imported(corrected)
        self.assertEqual('baseline_review_required', status['stage'])
        self.assertEqual('rejected', self.workspace.baseline.inspect(PROJECT, rejected['baseline_digest']).review.status)
        self.assertEqual('scenarios_required', self.flow.review('baseline', self.baseline_command())['stage'])
        self.assertEqual(['reject', 'approve'], [d.decision for d in self.workspace.baseline.history(PROJECT).decisions])

    def test_rejected_child_correction_uses_approved_head_and_preserves_candidate_ids(self):
        approved = self.baseline_reviewed()
        candidate = data('cart_baseline_draft.json'); candidate['parent_digest'] = approved['baseline_digest']
        candidate['criteria'][0]['preconditions'].append('First proposed clarification')
        extra = copy.deepcopy(candidate['criteria'][1])
        extra.update(criterion_id=str(uuid4()), action='Review an additional proposed cart validation')
        candidate['criteria'].append(extra)
        rejected = self.imported(candidate)
        self.flow.review('baseline', self.baseline_command('reject'))
        losing = copy.deepcopy(candidate); losing['criteria'].pop()
        self.assert_code('PARENT_ID_LOSS', lambda: self.imported(losing))
        self.assertEqual(rejected['baseline_digest'], self.flow.status()['baseline_digest'])
        candidate['criteria'][0]['preconditions'].append('Corrected clarification')
        revised = self.imported(candidate)
        self.assertNotEqual(rejected['baseline_digest'], revised['baseline_digest'])
        self.assertEqual('scenarios_required', self.flow.review('baseline', self.baseline_command())['stage'])
        self.assertEqual('superseded', self.workspace.baseline.inspect(PROJECT, approved['baseline_digest']).review.status)
        self.assertEqual('rejected', self.workspace.baseline.inspect(PROJECT, rejected['baseline_digest']).review.status)


if __name__ == '__main__':
    unittest.main()
