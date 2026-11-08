"""Independent expectations over actual SQLite, subprocesses and fake HTTP only."""
import asyncio
from contextlib import closing
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4, uuid5, UUID

import httpx
import test_product_ai_proposals as prior
from provider_proposal_support import envelope, policy, scenario_proposal
from app.core.generation_proposal import proposal_bytes, GroqProposalAdapter
from app.core.groq_proposal_transport import GroqOneShotTransport
from app.core.model_effects import ModelEffects, ModelOperator
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.generation_contracts import GenerationError, ProposalProviderPolicyV1
from app.lifecycle_contracts import UsageV1

ROOT = Path(__file__).resolve().parents[1]
HELPER = Path(__file__).with_name('model_effect_process_helper.py')


def expiry(seconds=3600):
    return (datetime.now(timezone.utc)+timedelta(seconds=seconds)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


def budget():
    return dict(schema_version=1, expires_at=expiry(), caps=UsageV1(model_calls=1,
        input_tokens=16384, output_tokens=8192, runtime_ms=60000, cost_microunits=1000000).model_dump())


class ModelEffectsTests(unittest.TestCase):
    setUp = prior.AIProposals.setUp
    write = prior.AIProposals.write
    baseline = prior.AIProposals.baseline
    review = prior.AIProposals.review
    code = prior.AIProposals.code

    def create(self, *, grant=True):
        self.base = self.baseline()
        self.service = ModelEffects.initialize(self.workspace, budget())
        self.context = self.service.operator_context()
        self.request_id = self.prepare()
        self.response = self.write('http-response.json', envelope(scenario_proposal(self.base)))
        if grant:
            self.authorize(self.request_id)
        return self.request_id

    def prepare(self):
        request_id = str(uuid4())
        self.flow.prepare_model_effect(self.policy_path, request_id, str(uuid4()))
        return request_id

    def authorize(self, request_id, *, expires_at=None):
        subject = self.service.inspect(request_id)['request']['disclosure_digest']
        return self.service.grant(request_id, str(uuid4()), expires_at or expiry(1800), subject,
                                  str(uuid4()), self.context)

    def simulate(self, handler=None):
        raw = Path(self.response).read_bytes()
        return self.service.simulate(self.request_id,
            httpx.MockTransport(handler or (lambda request: httpx.Response(200, content=raw))), self.context)

    def child(self, operation, request_id=None):
        process = subprocess.Popen([sys.executable, '-B', str(HELPER), operation,
            str(self.workspace.root), request_id or self.request_id, self.response], cwd=ROOT,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        def cleanup():
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=15)
        self.addCleanup(cleanup)
        return process

    def test_same_project_fake_http_pending_review_and_restart(self):
        self.create()
        binding = self.workspace.path('project.json').read_bytes()
        result = self.flow.simulate_model_effect(self.request_id, self.response)
        self.assertEqual('plan_review_required', result['stage'])
        self.assertFalse(result['plan_review']['plan_review_effective'])
        effect = result['model_effect']['state']
        self.assertEqual('candidate', effect['status'])
        self.assertEqual((140, 54, 194), tuple(effect['usage'][k] for k in ('input_tokens','output_tokens','total_tokens')))
        self.assertEqual('synthetic_http_claim', effect['usage']['provenance'])
        self.assertIsNone(effect['usage']['billed_cost_microusd'])
        self.assertEqual(1000000, effect['held']['cost_microunits'])
        self.assertEqual(1, effect['consumed']['model_calls'])
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        self.assertEqual(result['plan_digest'], reopened.resume()['plan_digest'])
        self.assertEqual(binding, self.workspace.path('project.json').read_bytes())
        self.assertEqual('disabled', reopened.status()['execution'])
        self.assertFalse(list(self.workspace.root.rglob('*.ts')))

    def test_no_operational_document_flag_key_or_http_transport_can_send(self):
        self.create()
        # Initialize Windows asyncio's internal socket pair before denying all
        # connect operations during HTTP qualification itself.
        with asyncio.Runner() as runner:
            runner.get_loop()
            with patch('app.core.groq_proposal_transport.asyncio.run', side_effect=runner.run), \
                patch.object(socket.socket, 'connect', side_effect=AssertionError('network')), \
                patch.dict(os.environ, {'GROQ_API_KEY':'SYNTHETIC_SENTINEL','HTTPS_PROXY':'http://invalid.invalid',
                                        'LANGSMITH_TRACING':'true'}):
                self.code('LIVE_OPERATION_NOT_AUTHORIZED', lambda: GroqOneShotTransport().send(
                    grant=self.service.inspect(self.request_id)['grant'], enabled=True, secret='SYNTHETIC_SENTINEL'))
                self.code('SYNTHETIC_HTTP_TRANSPORT_REQUIRED', lambda: self.service.simulate(
                    self.request_id, object(), self.context))
                result = self.flow.simulate_model_effect(self.request_id, self.response)
        self.assertEqual('disabled', result['model_effect']['live_dispatch'])
        for file in self.workspace.root.glob('*'):
            if file.is_file():
                self.assertNotIn(b'SYNTHETIC_SENTINEL', file.read_bytes())

    def test_missing_forged_changed_expired_and_revoked_grants_deny(self):
        self.create(grant=False)
        calls = []
        handler = lambda request: calls.append(request) or httpx.Response(200, content=b'{}')
        self.code('MODEL_GRANT_REQUIRED', lambda: self.simulate(handler))
        forged = ModelOperator(self.service.store_id, self.service.binding_digest, object())
        self.code('MODEL_OPERATOR_REQUIRED', lambda: self.service.reserve(self.request_id, str(uuid4()), forged))
        subject = self.service.inspect(self.request_id)['request']['disclosure_digest']
        self.code('MODEL_DISCLOSURE_MISMATCH', lambda: self.service.grant(self.request_id, str(uuid4()), expiry(),
            'sha256:'+'0'*64, str(uuid4()), self.context))
        self.code('MODEL_AUTHORITY_EXPIRED', lambda: self.authorize(self.request_id, expires_at=expiry(-1)))
        self.authorize(self.request_id)
        self.code('MODEL_GRANT_CONFLICT', lambda: self.authorize(self.request_id))
        self.service.stop(self.request_id, str(uuid4()), self.context, revoke=True)
        self.code('MODEL_GRANT_REVOKED', lambda: self.simulate(handler))
        self.assertEqual([], calls)

    def test_grant_expiry_between_reservation_and_launch(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        with patch('app.core.model_effects.now', return_value=expiry(7200)):
            self.code('MODEL_AUTHORITY_EXPIRED', lambda: self.service.launch(self.request_id, str(uuid4()), self.context))
        state = self.service.inspect(self.request_id)['state']
        self.assertEqual('reserved', state['status'])
        self.assertEqual(1000000, state['held']['cost_microunits'])

    def test_two_processes_race_for_last_project_budget(self):
        self.create()
        second = self.prepare()
        self.authorize(second)
        children = [self.child('reserve', rid) for rid in (self.request_id, second)]
        for process in children:
            self.assertEqual('READY', process.stdout.readline().strip())
        for process in children:
            process.stdin.write('go\n'); process.stdin.flush()
        results = []
        for process in children:
            stdout, stderr = process.communicate(timeout=20)
            self.assertEqual(0, process.returncode, stderr)
            results.append(stdout.strip())
        self.assertCountEqual(['OK', 'BUDGET_EXHAUSTED'], results)
        states = [self.service.inspect(rid)['state'] for rid in (self.request_id, second)]
        self.assertEqual(1, sum(s['held']['model_calls'] for s in states if s))

    def revoke_baseline(self):
        from app.baseline_contracts import ReviewCommandV1
        view = self.workspace.baseline.inspect(prior.PROJECT, self.base['digest'])
        self.workspace.baseline.record_review(ReviewCommandV1(schema_version=1, project_id=prior.PROJECT,
            subject_digest=self.base['digest'], decision='revoke', expected_sequence=view.review.project_sequence,
            request_id=str(uuid4()), reason='Synthetic independent revocation'),
            self.workspace.baseline.local_context(prior.PROJECT))

    def test_revocation_before_launch_denies_without_send(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        self.revoke_baseline()
        self.code('MODEL_BASELINE_AUTHORITY_CHANGED', lambda: self.simulate())
        self.assertEqual('reserved', self.service.inspect(self.request_id)['state']['status'])

    def test_actual_m0_revocation_waits_through_launch_commit(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        launcher = self.child('guarded-launch')
        self.assertEqual('GUARDED', launcher.stdout.readline().strip())
        revoker = subprocess.Popen([sys.executable, '-B', str(HELPER.with_name('m4_process_helper.py')),
            'revoke', 'm0', str(self.workspace.root), prior.PROJECT, self.base['digest'], 'long_writer'],
            cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        def cleanup():
            if revoker.poll() is None:
                revoker.kill()
            revoker.communicate(timeout=15)
        self.addCleanup(cleanup)
        self.assertEqual('before_commit', json.loads(revoker.stdout.readline())['stage'])
        revoker.stdin.write('commit\n'); revoker.stdin.flush()
        self.assertEqual('enter_commit', json.loads(revoker.stdout.readline())['stage'])
        launcher.stdin.write('commit\n'); launcher.stdin.flush()
        launched = json.loads(launcher.stdout.readline())
        _, stderr = launcher.communicate(timeout=20)
        self.assertEqual(0, launcher.returncode, stderr)
        stdout, stderr = revoker.communicate(timeout=20)
        self.assertEqual(0, revoker.returncode, stderr)
        revoked = json.loads(stdout)
        self.assertEqual('committed', revoked['stage'])
        self.assertGreater(revoked['time'], launched['time'])
        self.assertEqual('launch_committed', self.service.inspect(self.request_id)['state']['status'])
        self.assertEqual('uncertain', self.simulate(lambda request: self.fail('redispatch'))['state']['status'])

    def test_revoked_baseline_cannot_be_reapproved_to_revive_grant(self):
        self.create()
        self.revoke_baseline()
        from app.baseline_contracts import M0Error
        with self.assertRaises(M0Error) as caught:
            self.review('baseline')
        self.assertEqual('INVALID_TRANSITION', caught.exception.code)
        self.code('MODEL_BASELINE_AUTHORITY_CHANGED', lambda: self.simulate())

    def test_cancel_before_reservation_is_durable_and_denies(self):
        self.create()
        self.service.stop(self.request_id, str(uuid4()), self.context)
        self.code('MODEL_CANCEL_REQUESTED', lambda: self.simulate())

    def test_cancel_reserved_releases_only_proven_unsent_resources(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        self.service.stop(self.request_id, str(uuid4()), self.context)
        state = self.simulate()['state']
        self.assertEqual('cancelled', state['status'])
        self.assertEqual(UsageV1().model_dump(), state['held'])

    def test_backward_clock_denies_admission_but_preserves_cancellation(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        with patch('app.core.model_effects.now', return_value='2000-01-01T00:00:00.000000Z'):
            self.code('MODEL_CLOCK_UNSAFE', lambda: self.service.launch(self.request_id, str(uuid4()), self.context))
            self.service.stop(self.request_id, str(uuid4()), self.context)
        self.assertEqual('cancelled', self.service.inspect(self.request_id)['state']['status'])

    def test_process_crash_before_launch_allows_one_explicit_original_send(self):
        self.create()
        process = self.child('crash-before')
        stdout, stderr = process.communicate(timeout=20)
        self.assertEqual(75, process.returncode, stderr)
        self.assertEqual('reserved', self.service.inspect(self.request_id)['state']['status'])
        calls = []
        raw = Path(self.response).read_bytes()
        self.simulate(lambda request: calls.append(request) or httpx.Response(200, content=raw))
        self.assertEqual(1, len(calls))

    def test_process_crash_after_launch_never_redispatches(self):
        self.create()
        process = self.child('crash-after')
        _, stderr = process.communicate(timeout=20)
        self.assertEqual(75, process.returncode, stderr)
        result = self.simulate(lambda request: self.fail('redispatch'))
        self.assertEqual('uncertain', result['state']['status'])
        self.assertEqual(1000000, result['state']['held']['cost_microunits'])
        self.assertEqual(1, result['state']['consumed']['model_calls'])
        self.assertEqual('uncertain', self.simulate(lambda request: self.fail('redispatch'))['state']['status'])

    def test_response_persists_before_outcome_and_registration_process_crash(self):
        self.create()
        process = self.child('crash-response')
        _, stderr = process.communicate(timeout=20)
        self.assertEqual(75, process.returncode, stderr)
        self.assertEqual(0, len(self.workspace.reviews.snapshot().subjects))
        with closing(sqlite3.connect(self.service.path)) as con:
            self.assertEqual(Path(self.response).read_bytes(), con.execute('SELECT body FROM receipts').fetchone()[0])
        self.simulate(lambda request: self.fail('redispatch'))
        result = self.flow.simulate_model_effect(self.request_id, self.response)
        self.assertEqual('plan_review_required', result['stage'])

    def test_process_crash_after_outcome_reuses_candidate_without_http(self):
        self.create()
        process = self.child('crash-outcome')
        _, stderr = process.communicate(timeout=20)
        self.assertEqual(75, process.returncode, stderr)
        self.simulate(lambda request: self.fail('redispatch'))
        result = self.flow.simulate_model_effect(self.request_id, self.response)
        self.assertFalse(result['plan_review']['plan_review_effective'])

    def test_graph_process_exit_after_registration_resumes_same_candidate(self):
        self.create()
        process = self.child('crash-registration')
        _, stderr = process.communicate(timeout=20)
        self.assertEqual(75, process.returncode, stderr)
        self.assertEqual(1, len(self.workspace.reviews.snapshot().subjects))
        with patch.object(GroqOneShotTransport, 'simulate', side_effect=AssertionError('redispatch')):
            result = ProductWorkflow(ProductWorkspace(self.workspace.root)).resume()
        self.assertEqual('plan_review_required', result['stage'])
        self.assertFalse(result['plan_review']['plan_review_effective'])
        self.assertEqual(1, len(self.workspace.reviews.snapshot().subjects))

    def test_unknown_launch_commit_acknowledgement_never_sends(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        def fault(stage):
            if stage == 'committed':
                raise RuntimeError('Lost acknowledgement')
        with patch.object(self.service, '_checkpoint', side_effect=fault):
            self.code('MODEL_COMMIT_OUTCOME_UNKNOWN', lambda: self.service.launch(
                self.request_id, str(uuid4()), self.context))
        self.assertEqual('launch_committed', self.service.inspect(self.request_id)['state']['status'])
        self.assertEqual('uncertain', self.simulate(lambda request: self.fail('redispatch'))['state']['status'])

    def test_inflight_cancel_and_revoke_reach_ledger_without_operator_lock(self):
        for revoke in (False, True):
            with self.subTest(revoke=revoke):
                if revoke:
                    # New isolated project: the first request consumed its one-call budget.
                    self.workspace = ProductWorkspace.initialize(self.root/'revoke-project','Fixture reviewer',prior.PROJECT)
                    self.flow = ProductWorkflow(self.workspace)
                self.create()
                process = self.child('inflight')
                self.assertEqual('INFLIGHT', process.stdout.readline().strip())
                args = [sys.executable, '-B', '-m', 'app.product_cli', '--workspace', str(self.workspace.root),
                    'revoke-model-effect' if revoke else 'cancel-model-effect', '--request-id', self.request_id,
                    '--command-id', str(uuid4())]
                cancelled = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=20)
                self.assertEqual(0, cancelled.returncode, cancelled.stdout+cancelled.stderr)
                self.assertIsNone(process.poll())
                self.assertEqual(1000000, json.loads(cancelled.stdout)['state']['held']['cost_microunits'])
                process.stdin.write('finish\n'); process.stdin.flush()
                stdout, stderr = process.communicate(timeout=20)
                self.assertEqual(0, process.returncode, stderr)
                self.assertEqual('cancelled', json.loads(stdout)['status'])
                self.assertEqual(0, len(self.workspace.reviews.snapshot().subjects))

    def test_timeout_and_missing_usage_hold_unknown_dimensions(self):
        self.create()
        result = self.simulate(lambda request: (_ for _ in ()).throw(httpx.ReadTimeout('SYNTHETIC_SECRET')))
        self.assertEqual('uncertain', result['state']['status'])
        self.assertEqual(16384, result['state']['held']['input_tokens'])
        self.assertEqual(1000000, result['state']['held']['cost_microunits'])
        self.assertNotIn('SYNTHETIC_SECRET', json.dumps(result))

    def test_missing_usage_remains_unknown_despite_valid_candidate(self):
        self.create()
        raw = proposal_bytes(envelope(scenario_proposal(self.base), usage=False))
        state = self.simulate(lambda request: httpx.Response(200, content=raw))['state']
        self.assertEqual('candidate', state['status'])
        self.assertIsNone(state['usage']['input_tokens'])
        self.assertEqual(16384, state['held']['input_tokens'])

    def cost_receipt(self, amount):
        state = self.service.inspect(self.request_id)['state']
        return proposal_bytes(dict(schema_version=1, request_id=self.request_id,
            response_digest=state['usage']['response_digest'] or 'sha256:'+'0'*64,
            cost_microusd=amount, currency='USD', provenance='synthetic_settlement_receipt'))

    def test_known_synthetic_cost_settles_monotonically_and_replays(self):
        self.create()
        self.simulate()
        command = str(uuid4())
        raw = self.cost_receipt(6)
        self.service.settle_cost(self.request_id, raw, command, self.context)
        before = self.service.inspect(self.request_id)
        self.service.settle_cost(self.request_id, raw, command, self.context)
        after = self.service.inspect(self.request_id)
        self.assertEqual(before, after)
        self.assertEqual(6, after['state']['consumed']['cost_microunits'])
        self.assertEqual(0, after['state']['held']['cost_microunits'])
        self.assertEqual(6, after['state']['usage']['settled_cost_microusd'])
        self.assertIsNone(after['state']['usage']['billed_cost_microusd'])
        self.code('MODEL_SETTLEMENT_CONFLICT', lambda: self.service.settle_cost(
            self.request_id, self.cost_receipt(5), str(uuid4()), self.context))

    def test_changed_or_operational_cost_receipt_cannot_release_hold(self):
        self.create()
        self.simulate()
        wrong = json.loads(self.cost_receipt(6)); wrong['response_digest']='sha256:'+'0'*64
        self.code('MODEL_COST_EVIDENCE_REQUIRED', lambda: self.service.settle_cost(
            self.request_id, proposal_bytes(wrong), str(uuid4()), self.context))
        wrong['provenance']='provider_invoice'
        self.code('INVALID_PROPOSAL_INPUT', lambda: self.service.settle_cost(
            self.request_id, proposal_bytes(wrong), str(uuid4()), self.context))
        self.assertEqual(1000000, self.service.inspect(self.request_id)['state']['held']['cost_microunits'])

    def test_unknown_send_cost_receipt_is_not_stop_or_release_proof(self):
        self.create()
        self.simulate(lambda request: (_ for _ in ()).throw(httpx.ReadTimeout('fixture')))
        self.code('MODEL_COST_EVIDENCE_REQUIRED', lambda: self.service.settle_cost(
            self.request_id, self.cost_receipt(6), str(uuid4()), self.context))
        self.assertEqual(1000000, self.service.inspect(self.request_id)['state']['held']['cost_microunits'])

    def test_cost_overrun_is_recorded_and_denies_future_reservation(self):
        self.create()
        second = self.prepare(); self.authorize(second)
        self.simulate()
        self.service.settle_cost(self.request_id, self.cost_receipt(1000001), str(uuid4()), self.context)
        state = self.service.inspect(self.request_id)['state']
        self.assertEqual('MODEL_COST_OVERRUN', state['code'])
        self.assertEqual(1000001, state['consumed']['cost_microunits'])
        self.assertEqual('failed', state['status'])
        self.code('BUDGET_EXHAUSTED', lambda: self.service.reserve(second, str(uuid4()), self.context))

    def test_cost_overrun_also_fences_previously_reserved_request(self):
        self.base = self.baseline()
        caps = budget(); caps['caps'].update(model_calls=2, input_tokens=32768, output_tokens=16384, runtime_ms=120000)
        self.service = ModelEffects.initialize(self.workspace, caps)
        self.context = self.service.operator_context()
        bounded_policy = policy(); bounded_policy['max_cost_microusd']=500000
        self.policy_path = self.write('half-budget-policy.json', bounded_policy)
        self.request_id = self.prepare(); self.authorize(self.request_id)
        second = self.prepare(); self.authorize(second)
        self.response = self.write('http-response.json', envelope(scenario_proposal(self.base)))
        self.service.reserve(second, str(uuid4()), self.context)
        self.simulate()
        self.service.settle_cost(self.request_id, self.cost_receipt(500001), str(uuid4()), self.context)
        # Cancellation may change the displayed code; it cannot erase an overrun.
        self.service.stop(self.request_id, str(uuid4()), self.context)
        self.code('BUDGET_EXHAUSTED', lambda: self.service.launch(second, str(uuid4()), self.context))
        self.assertEqual('reserved', self.service.inspect(second)['state']['status'])

    def test_malformed_response_and_oracle_change_never_approve_plan(self):
        self.create()
        state = self.simulate(lambda request: httpx.Response(200, content=b'{invalid'))['state']
        self.assertEqual('failed', state['status'])
        self.assertIsNone(state['candidate_digest'])
        self.assertEqual(0, len(self.workspace.reviews.snapshot().subjects))

    def test_replay_command_conflict_request_conflict_and_ordered_immutable_audit(self):
        self.create()
        command_id = str(uuid4())
        self.service.reserve(self.request_id, command_id, self.context)
        before = self.service.inspect(self.request_id)['events']
        self.service.reserve(self.request_id, command_id, self.context)
        self.assertEqual(before, self.service.inspect(self.request_id)['events'])
        self.code('MODEL_COMMAND_CONFLICT', lambda: self.service.stop(self.request_id, command_id, self.context))
        events = self.service.inspect(self.request_id)['events']
        self.assertEqual(list(range(1,len(events)+1)), [e['sequence'] for e in events])
        with closing(sqlite3.connect(self.service.path)) as con:
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute('DELETE FROM events')

    def test_duplicate_request_after_success_never_sends_or_duplicates_plan(self):
        self.create()
        first = self.flow.simulate_model_effect(self.request_id, self.response)
        self.simulate(lambda request: self.fail('duplicate send'))
        second = self.flow.simulate_model_effect(self.request_id, self.response)
        self.assertEqual(first['plan_digest'], second['plan_digest'])
        self.assertEqual(1, len(self.workspace.reviews.snapshot().subjects))

    def test_request_policy_change_and_reused_grant_id_are_denied(self):
        self.create()
        altered = policy(); altered['model_id'] = 'different-exact-model'
        changed = self.write('changed-policy.json', altered)
        self.code('MODEL_REQUEST_CONFLICT', lambda: self.flow.prepare_model_effect(changed, self.request_id, str(uuid4())))
        second = self.prepare()
        original_grant = self.service.inspect(self.request_id)['grant']
        subject = self.service.inspect(second)['request']['disclosure_digest']
        self.code('MODEL_GRANT_CONFLICT', lambda: self.service.grant(second, original_grant['grant_id'],
            expiry(1800), subject, str(uuid4()), self.context))

    def test_malformed_scenario_oracle_retains_usage_and_no_candidate(self):
        self.create()
        proposed = scenario_proposal(self.base)
        proposed['scenarios'][0]['criterion_expected_outcome'] = 'Invented oracle'
        raw = proposal_bytes(envelope(proposed))
        state = self.simulate(lambda request: httpx.Response(200, content=raw))['state']
        self.assertEqual('failed', state['status'])
        self.assertIsNone(state['candidate_digest'])
        self.assertEqual(140, state['usage']['input_tokens'])
        self.assertEqual(1000000, state['held']['cost_microunits'])

    def test_oversized_http_reply_is_durable_without_candidate(self):
        self.create()
        state = self.simulate(lambda request: httpx.Response(200, content=b'x'*262145))['state']
        self.assertEqual('PROVIDER_OUTPUT_LIMIT', state['code'])
        self.assertEqual('uncertain', state['status'])
        self.assertIsNone(state['candidate_digest'])
        self.assertEqual(1000000, state['held']['cost_microunits'])

    def test_singleton_ledger_and_foreign_operator_are_rejected(self):
        self.create()
        self.code('MODEL_STORE_EXISTS', lambda: ModelEffects.initialize(self.workspace, budget()))
        other = ModelEffects(ProductWorkspace(self.workspace.root))
        self.code('MODEL_OPERATOR_REQUIRED', lambda: other.reserve(self.request_id, str(uuid4()), self.context))

    def test_stale_owner_receipt_cannot_release_holds(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        launch, original = self.service.launch(self.request_id, str(uuid4()), self.context)
        self.assertTrue(original)
        self.service.recover(self.request_id, str(uuid4()), self.context)
        from app.core.groq_proposal_transport import HTTPObservation
        self.code('MODEL_STALE_OWNER', lambda: self.service._receipt(self.request_id, launch['owner_epoch'],
            HTTPObservation(Path(self.response).read_bytes(), 'HTTP_RESPONSE_RECEIVED', 1), self.context))
        self.assertEqual(1000000, self.service.inspect(self.request_id)['state']['held']['cost_microunits'])


class GroqTransportTests(unittest.TestCase):
    def setUp(self):
        self.policy = ProposalProviderPolicyV1.model_validate(policy())
        self.transport = GroqOneShotTransport()
        self.wire = proposal_bytes(dict(model=self.policy.model_id, stream=False, n=1,
            max_completion_tokens=self.policy.max_output_tokens))

    def test_exact_endpoint_no_auth_proxy_redirect_or_retry(self):
        seen = []
        def handler(request):
            seen.append(request)
            self.assertEqual(GroqProposalAdapter.endpoint, str(request.url))
            self.assertNotIn('authorization', request.headers)
            return httpx.Response(302, headers={'location':'https://forbidden.invalid'})
        with asyncio.Runner() as runner:
            runner.get_loop()
            with patch('app.core.groq_proposal_transport.asyncio.run', side_effect=runner.run), \
                    patch.object(socket.socket, 'connect', side_effect=AssertionError('network')), \
                    patch.dict(os.environ, {'HTTPS_PROXY':'http://invalid.invalid'}):
                result = self.transport.simulate(self.policy, self.wire, httpx.MockTransport(handler))
        self.assertEqual('PROVIDER_REDIRECT_DENIED', result.code)
        self.assertEqual(1, len(seen))

    def test_oversized_response_is_bounded(self):
        class Chunks(httpx.AsyncByteStream):
            async def __aiter__(self):
                for _ in range(5):
                    yield b'x'*65536
        result = self.transport.simulate(self.policy, self.wire,
            httpx.MockTransport(lambda request: httpx.Response(200, stream=Chunks())))
        self.assertEqual('PROVIDER_OUTPUT_LIMIT', result.code)
        self.assertIsNone(result.body)

    def test_overall_deadline_and_safe_errors(self):
        async def blocked(request):
            await asyncio.Event().wait()
        result = self.transport.simulate(self.policy, self.wire, httpx.MockTransport(blocked), overall_seconds=.01)
        self.assertEqual('PROVIDER_TIMEOUT_UNKNOWN', result.code)
        self.assertIsNone(result.body)

    def test_rate_limit_rejection_and_compression_never_retry(self):
        for status, headers, expected in ((429,{},'PROVIDER_RATE_LIMITED'),
                (401,{},'PROVIDER_AUTH_REJECTED'), (503,{},'PROVIDER_HTTP_REJECTED'),
                (200,{'content-encoding':'gzip'},'PROVIDER_ENCODING_DENIED')):
            calls = []
            result = self.transport.simulate(self.policy, self.wire, httpx.MockTransport(
                lambda request: calls.append(request) or httpx.Response(status, headers=headers)))
            self.assertEqual(expected, result.code)
            self.assertEqual(1, len(calls))


if __name__ == '__main__':
    unittest.main()
