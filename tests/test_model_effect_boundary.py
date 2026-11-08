"""Failure-oriented V2 tests; author verification, not an independent attestation."""
import asyncio
from contextlib import closing
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import sys
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
import test_model_effects as v1
from model_effect_boundary_support import budget, deployment, policy
from provider_proposal_support import envelope, scenario_proposal
from app.core.generation_proposal import proposal_bytes
from app.core.groq_proposal_transport import HTTPObservation, GroqOneShotTransport, _LivePermit
from app.core.model_effects import OperationalModelEffects, ModelEffects, ADMISSION_EVENTS, CLOSING_QUOTAS
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.generation_contracts import GenerationError

ROOT = Path(__file__).resolve().parents[1]
HELPER = Path(__file__).with_name('model_effect_boundary_process.py')


class BoundaryTests(unittest.TestCase):
    setUp = v1.ModelEffectsTests.setUp
    write = v1.ModelEffectsTests.write
    baseline = v1.ModelEffectsTests.baseline
    review = v1.ModelEffectsTests.review
    code = v1.ModelEffectsTests.code
    authorize = v1.ModelEffectsTests.authorize
    revoke_baseline = v1.ModelEffectsTests.revoke_baseline
    test_actual_m0_revocation_waits_through_v2_launch_commit = v1.ModelEffectsTests.test_actual_m0_revocation_waits_through_launch_commit

    def create(self, *, grant=True):
        self.base = self.baseline()
        self.v1 = ModelEffects.initialize(self.workspace, v1.budget())
        self.v1_bytes = self.v1.path.read_bytes()
        self.service = OperationalModelEffects.initialize(self.workspace, budget(), deployment=deployment())
        self.context = self.service.operator_context()
        self.policy_path = self.write('v2-policy.json', policy())
        self.request_id = self.prepare()
        response = envelope(scenario_proposal(self.base), model=deployment()['model_id'])
        response['usage']['completion_tokens_details'] = dict(reasoning_tokens=12)
        self.response = self.write('v2-response.json', response)
        if grant:
            self.authorize(self.request_id)

    def prepare(self):
        rid = str(uuid4())
        self.flow.prepare_model_effect(self.policy_path, rid, str(uuid4()), operational=True)
        return rid

    def simulate(self, handler=None):
        raw = Path(self.response).read_bytes()
        return self.service.simulate(self.request_id, httpx.MockTransport(handler or (
            lambda _: httpx.Response(200, content=raw))), self.context)

    def child(self, operation, rid=None):
        process = subprocess.Popen([sys.executable, '-B', str(HELPER), operation,
            str(self.workspace.root), rid or self.request_id, self.response], cwd=ROOT,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        def cleanup():
            if process.poll() is None:
                process.kill()
            process.communicate(timeout=15)
        self.addCleanup(cleanup)
        return process

    def test_same_project_v2_pending_review_restart_and_v1_unchanged(self):
        self.create()
        binding = self.workspace.path('project.json').read_bytes()
        checkpoints = self.flow.list_checkpoints()['checkpoints']
        result = self.flow.simulate_model_effect(self.request_id, self.response, operational=True)
        self.assertEqual('plan_review_required', result['stage'])
        self.assertFalse(result['plan_review']['plan_review_effective'])
        state = result['model_effect']['state']
        self.assertEqual('operational_http_mock', state['usage']['provenance'])
        self.assertEqual((140,54,12), (state['usage']['input_tokens'],state['usage']['output_tokens'],state['usage']['reasoning_tokens']))
        self.assertIsNone(state['usage']['billed_cost_microusd'])
        self.assertEqual(10000, state['held']['cost_microunits'])
        resumed = ProductWorkflow(ProductWorkspace(self.workspace.root)).resume()
        self.assertEqual(result['plan_digest'], resumed['plan_digest'])
        self.assertEqual(binding, self.workspace.path('project.json').read_bytes())
        self.assertEqual(self.v1_bytes, self.v1.path.read_bytes())
        self.assertTrue({c['checkpoint_id'] for c in checkpoints} <= {
            c['checkpoint_id'] for c in self.flow.list_checkpoints()['checkpoints']})
        self.assertFalse(list(self.workspace.root.rglob('*.ts')))

    def test_exact_prepared_wire_profile_and_unqualified_tokenization(self):
        self.create()
        state = self.service.inspect(self.request_id)
        wire = state['prepared_wire']
        self.assertEqual(deployment()['model_id'], wire['model'])
        self.assertEqual({'type':'json_object'}, wire['response_format'])
        self.assertEqual((2048,False,'low',False), (wire['max_completion_tokens'],wire['stream'],
            wire['reasoning_effort'],wire['include_reasoning']))
        self.assertEqual('unqualified', state['token_qualification'])
        self.assertNotIn('tools', wire)

    def fill_audit(self, count):
        with closing(sqlite3.connect(self.service.path)) as con:
            used = con.execute('SELECT count(*) FROM events').fetchone()[0]
            template = json.loads(con.execute('SELECT content FROM events LIMIT 1').fetchone()[0])
            for sequence in range(used+1, count+1):
                template.update(sequence=sequence, command_id=str(uuid4()))
                con.execute('INSERT INTO events VALUES(?,?)',(sequence,proposal_bytes(template)))
            con.commit()

    def test_headroom_denies_new_launch_but_closing_operations_remain(self):
        self.create()
        self.service.reserve(self.request_id, str(uuid4()), self.context)
        self.fill_audit(ADMISSION_EVENTS)
        self.code('MODEL_LEDGER_LIMIT', lambda: self.service.launch(self.request_id,str(uuid4()),self.context))
        self.service.stop(self.request_id,str(uuid4()),self.context)
        self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
        self.service.recover(self.request_id,str(uuid4()),self.context)
        self.assertEqual('cancelled',self.service.inspect(self.request_id)['state']['status'])

    def test_cancel_quota_cannot_consume_receipt_or_settlement_headroom(self):
        self.create()
        self.service.reserve(self.request_id,str(uuid4()),self.context)
        launch,_ = self.service.launch(self.request_id,str(uuid4()),self.context)
        self.fill_audit(ADMISSION_EVENTS)
        for _ in range(CLOSING_QUOTAS['cancel']):
            self.service.stop(self.request_id,str(uuid4()),self.context)
        self.code('MODEL_CLOSING_QUOTA_EXHAUSTED',lambda:self.service.stop(self.request_id,str(uuid4()),self.context))
        self.service._receipt(self.request_id,launch['owner_epoch'],HTTPObservation(
            Path(self.response).read_bytes(),'HTTP_RESPONSE_RECEIVED',1),self.context)
        self.service._finish(self.request_id,self.context)
        self.assertEqual(140,self.service.inspect(self.request_id)['state']['usage']['input_tokens'])

    def test_usage_and_correlation_survive_baseline_revocation(self):
        self.create()
        self.service.reserve(self.request_id,str(uuid4()),self.context)
        launch,_ = self.service.launch(self.request_id,str(uuid4()),self.context)
        self.service._receipt(self.request_id,launch['owner_epoch'],HTTPObservation(
            Path(self.response).read_bytes(),'HTTP_RESPONSE_RECEIVED',1),self.context)
        self.revoke_baseline()
        self.service._finish(self.request_id,self.context)
        state = self.service.inspect(self.request_id)['state']
        self.assertEqual('MODEL_BASELINE_AUTHORITY_CHANGED',state['code'])
        self.assertEqual(140,state['usage']['input_tokens'])
        self.assertEqual('chatcmpl-fixture-1',state['usage']['provider_request_id'])
        self.assertIsNone(state['candidate_digest'])

    def test_actual_elapsed_and_token_overrun_are_preserved(self):
        self.create()
        self.service.reserve(self.request_id,str(uuid4()),self.context)
        launch,_ = self.service.launch(self.request_id,str(uuid4()),self.context)
        raw = json.loads(Path(self.response).read_bytes())
        raw['usage'].update(prompt_tokens=4097,total_tokens=4151)
        self.service._receipt(self.request_id,launch['owner_epoch'],HTTPObservation(
            proposal_bytes(raw),'HTTP_RESPONSE_RECEIVED',30001),self.context)
        self.service._finish(self.request_id,self.context)
        state=self.service.inspect(self.request_id)['state']
        self.assertEqual('MODEL_RESOURCE_OVERRUN',state['code'])
        self.assertEqual((4097,30001),(state['consumed']['input_tokens'],state['consumed']['runtime_ms']))
        self.assertIsNone(state['candidate_digest'])

    def test_total_or_reasoning_overrun_fence_survives_cancel(self):
        for dimension in ('total_tokens','reasoning_tokens'):
            with self.subTest(dimension=dimension):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/dimension,'Overrun fixture',v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create()
                raw=json.loads(Path(self.response).read_bytes())
                if dimension=='total_tokens':
                    raw['usage']['total_tokens']=6145
                else:
                    raw['usage']['completion_tokens_details']['reasoning_tokens']=2049
                self.simulate(lambda _:httpx.Response(200,content=proposal_bytes(raw)))
                self.service.stop(self.request_id,str(uuid4()),self.context)
                with self.service._open() as con:
                    self.code('BUDGET_EXHAUSTED',lambda:self.service._budget_states(con,self.service._metadata(con)))
                state=self.service.inspect(self.request_id)['state']
                self.assertEqual((140,54),(state['consumed']['input_tokens'],state['consumed']['output_tokens']))
                self.assertIsNone(state['candidate_digest'])

    def test_late_receipt_quarantine_never_releases_holds_or_registers(self):
        self.create()
        self.service.reserve(self.request_id,str(uuid4()),self.context)
        launch,_ = self.service.launch(self.request_id,str(uuid4()),self.context)
        self.service.recover(self.request_id,str(uuid4()),self.context)
        before=self.service.inspect(self.request_id)['state']['held']
        self.code('MODEL_STALE_OWNER',lambda:self.service._receipt(self.request_id,launch['owner_epoch'],HTTPObservation(
            Path(self.response).read_bytes(),'HTTP_RESPONSE_RECEIVED',30001),self.context))
        state=self.service.inspect(self.request_id)['state']
        self.assertEqual('uncertain',state['status'])
        self.assertEqual(before,state['held'])
        self.assertEqual(30001,state['consumed']['runtime_ms'])
        with self.service._open() as con:
            results=[json.loads(r[0]) for r in con.execute('SELECT result FROM commands')]
        quarantine=next(r for r in results if r.get('quarantined'))
        self.assertTrue(quarantine['resource_overrun'])
        self.assertEqual('MODEL_RESOURCE_OVERRUN',state['code'])
        self.assertEqual(140,quarantine['usage']['input_tokens'])
        self.assertEqual(Path(self.response).read_bytes(),self.workspace.get(quarantine['evidence_digest']))
        self.assertIsNone(state['candidate_digest'])

    def test_process_revocation_before_registration_claim_blocks_selection(self):
        self.create(); self.simulate()
        child=self.child('register-before')
        self.assertEqual('BARRIER',child.stdout.readline().strip())
        self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
        child.stdin.write('go\n');child.stdin.flush()
        out,err=child.communicate(timeout=20)
        self.assertEqual(0,child.returncode,err)
        self.assertIsNone(json.loads(out)['plan_digest'])
        self.assertEqual(0,len(self.workspace.reviews.snapshot().subjects))

    def test_process_revocation_after_registration_claim_finishes_same_plan(self):
        self.create(); self.simulate()
        child=self.child('register-after')
        self.assertEqual('BARRIER',child.stdout.readline().strip())
        self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
        child.stdin.write('go\n');child.stdin.flush()
        out,err=child.communicate(timeout=20)
        self.assertEqual(0,child.returncode,err)
        self.assertEqual('plan_review_required',json.loads(out)['stage'])
        self.assertEqual(1,len(self.workspace.reviews.snapshot().subjects))
        self.assertFalse(self.flow.status()['plan_review']['plan_review_effective'])

    def test_two_real_processes_race_for_one_v2_budget(self):
        self.create()
        second=self.prepare();self.authorize(second)
        children=[self.child('reserve',rid) for rid in (self.request_id,second)]
        for child in children:
            self.assertEqual('READY',child.stdout.readline().strip())
        for child in children:
            child.stdin.write('go\n');child.stdin.flush()
        results=[]
        for child in children:
            out,err=child.communicate(timeout=20)
            self.assertEqual(0,child.returncode,err);results.append(out.strip())
        self.assertCountEqual(['OK','BUDGET_EXHAUSTED'],results)

    def test_process_cancellation_during_mock_http_needs_no_operator_lock(self):
        self.create()
        child=self.child('inflight')
        self.assertEqual('INFLIGHT',child.stdout.readline().strip())
        self.service.stop(self.request_id,str(uuid4()),self.context)
        out,err=child.communicate(timeout=20)
        self.assertEqual(0,child.returncode,err)
        state=json.loads(out)
        self.assertEqual('cancelled',state['status'])
        self.assertEqual((4096,2048,10000),(state['held']['input_tokens'],state['held']['output_tokens'],state['held']['cost_microunits']))

    def test_process_crashes_around_launch_receipt_and_registration(self):
        for stage in ('crash-before','crash-after','crash-receipt','crash-claim','crash-registration'):
            with self.subTest(stage=stage):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/stage,'Crash fixture',v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create()
                child=self.child(stage)
                _,err=child.communicate(timeout=20)
                self.assertEqual(75,child.returncode,err)
                if stage == 'crash-before':
                    self.assertEqual('candidate',self.simulate()['state']['status'])
                elif stage == 'crash-after':
                    self.assertEqual('uncertain',self.simulate(lambda _:self.fail('redispatch'))['state']['status'])
                    self.assertEqual(10000,self.service.inspect(self.request_id)['state']['held']['cost_microunits'])
                else:
                    if stage == 'crash-receipt':
                        self.simulate(lambda _:self.fail('redispatch'))
                        result=self.flow.simulate_model_effect(self.request_id,self.response,operational=True)
                    else:
                        self.service.stop(self.request_id,str(uuid4()),self.context,revoke=True)
                        result=ProductWorkflow(ProductWorkspace(self.workspace.root)).resume()
                    self.assertEqual('plan_review_required',result['stage'])
                    self.assertFalse(result['plan_review']['plan_review_effective'])
                    self.assertEqual(1,len(self.workspace.reviews.snapshot().subjects))

    def test_live_sends_forged_permits_and_resolver_never_access_credentials(self):
        self.create()
        transport=GroqOneShotTransport()
        with patch.object(transport,'_resolve_credential',side_effect=AssertionError('credential access')), \
                patch.object(socket.socket,'connect',side_effect=AssertionError('network')):
            self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:self.service.send(self.request_id,self.context))
            self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:transport.send(grant=self.service.inspect(self.request_id)['grant'],enabled=True))
            request=self.service.inspect(self.request_id)['request']
            self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:transport._send_admitted(_LivePermit(),
                request['policy'],self.workspace.get(request['wire_digest']),request['policy']['secret_ref']))
            self.code('LIVE_OPERATION_NOT_AUTHORIZED',lambda:transport._send_admitted(_LivePermit(),{},None,None))
            self.code('CREDENTIAL_RESOLUTION_NOT_AUTHORIZED',lambda:GroqOneShotTransport._resolve_credential(str(uuid4())))

    def test_no_synthetic_grant_or_cost_receipt_authorizes_v2(self):
        self.create(grant=False)
        self.code('MODEL_GRANT_REQUIRED',lambda:self.simulate())
        self.code('MODEL_OPERATOR_REQUIRED',lambda:self.service.reserve(self.request_id,str(uuid4()),self.v1.operator_context()))
        self.code('OPERATIONAL_COST_EVIDENCE_UNQUALIFIED',lambda:self.service.settle_cost(
            self.request_id,b'{}',str(uuid4()),self.context))
        self.assertIsNone(self.service.inspect(self.request_id)['state'])

    def test_v1_v2_requests_and_grant_documents_are_not_interchangeable(self):
        from app.model_effect_contracts import ModelRequestV1, ModelGrantV2
        self.create()
        request=self.service.inspect(self.request_id)['request']
        self.code('INVALID_PROPOSAL_INPUT',lambda:ModelRequestV1.model_validate(request))
        raw=dict(schema_version=1,grant_id=str(uuid4()),request_id=self.request_id,
            request_digest='sha256:'+'0'*64,disclosure_digest='sha256:'+'0'*64,
            expires_at=v1.expiry(),domain='synthetic_http_qualification')
        self.code('MODEL_DOMAIN_MISMATCH',lambda:ModelGrantV2.model_validate(raw))

    def test_existing_v1_grants_receipts_and_balance_survive_v2_operations(self):
        self.create()
        with self.flow.session() as (graph,_):
            cursor=self.flow._cursor(graph)
        rid=str(uuid4());ctx=self.v1.operator_context()
        request=self.v1.prepare(cursor,v1.policy(),rid,str(uuid4()),ctx)
        self.v1.grant(rid,str(uuid4()),v1.expiry(1800),request.disclosure_digest,str(uuid4()),ctx)
        raw=proposal_bytes(envelope(scenario_proposal(self.base)))
        self.v1.simulate(rid,httpx.MockTransport(lambda _:httpx.Response(200,content=raw)),ctx)
        before=self.v1.path.read_bytes()
        sidecar=self.workspace.path('model-effects.json').read_bytes()
        self.simulate()
        self.assertEqual(before,self.v1.path.read_bytes())
        self.assertEqual(sidecar,self.workspace.path('model-effects.json').read_bytes())
        self.assertEqual(1000000,self.v1.inspect(rid)['state']['held']['cost_microunits'])

    def test_v2_fake_http_ignores_proxy_and_tracing_and_never_retries(self):
        self.create()
        calls=[];configs=[]
        original=httpx.AsyncClient
        def client(*args,**kwargs):
            configs.append(kwargs)
            return original(*args,**kwargs)
        def handler(request):
            calls.append(request)
            self.assertEqual(deployment()['endpoint'],str(request.url))
            self.assertNotIn('authorization',request.headers)
            return httpx.Response(307,headers={'location':'https://forbidden.invalid'})
        with asyncio.Runner() as runner:
            runner.get_loop()
            with patch('app.core.groq_proposal_transport.asyncio.run',side_effect=runner.run), \
                    patch('app.core.groq_proposal_transport.httpx.AsyncClient',side_effect=client), \
                    patch.object(socket.socket,'connect',side_effect=AssertionError('external connect')), \
                    patch.dict(os.environ,{'HTTPS_PROXY':'http://forbidden.invalid','LANGSMITH_TRACING':'true',
                        'OTEL_EXPORTER_OTLP_ENDPOINT':'http://forbidden.invalid'}):
                state=self.simulate(handler)['state']
        self.assertEqual(1,len(calls))
        self.assertEqual('PROVIDER_REDIRECT_DENIED',state['code'])
        self.assertTrue(configs[0]['verify'])
        self.assertFalse(configs[0]['trust_env'])
        self.assertFalse(configs[0]['follow_redirects'])
        self.assertEqual((5,10,5,5),(configs[0]['timeout'].connect,configs[0]['timeout'].read,
            configs[0]['timeout'].write,configs[0]['timeout'].pool))

    def test_singleton_v2_and_caller_live_attestations_rejected(self):
        self.create()
        self.code('MODEL_STORE_EXISTS',lambda:OperationalModelEffects.initialize(self.workspace,budget(),deployment=deployment()))
        altered=deployment();altered['qualification']='reviewed_operational'
        self.code('INVALID_PROPOSAL_INPUT',lambda:OperationalModelEffects._initial_metadata(altered))
        self.assertEqual(self.v1_bytes,self.v1.path.read_bytes())

    def test_underpriced_or_wider_policy_is_rejected_before_prepare(self):
        self.create()
        for field,value in (('max_input_tokens',4097),('max_output_bytes',32769),('max_input_bytes',16385),
                ('deadline_seconds',31),('max_cost_microusd',10001),('input_microusd_per_million',0),('model_id','other-model')):
            altered=policy();altered[field]=value
            path=self.write('altered.json',altered)
            with self.assertRaises(GenerationError):
                self.flow.prepare_model_effect(path,str(uuid4()),str(uuid4()),operational=True)

    def test_sanitized_http_error_evidence_and_correlation_survive(self):
        self.create()
        state=self.simulate(lambda _:httpx.Response(429,json=dict(id='chatcmpl-safe-123',error=dict(
            code='rate_limit_exceeded',message='SYNTHETIC_SECRET',authorization='SYNTHETIC_SECRET')),
            headers={'authorization':'SYNTHETIC_SECRET'}))['state']
        self.assertEqual('PROVIDER_RATE_LIMITED',state['code'])
        self.assertEqual('chatcmpl-safe-123',state['usage']['provider_request_id'])
        self.assertIsNone(state['candidate_digest'])
        for path in self.workspace.root.rglob('*'):
            if path.is_file():
                self.assertNotIn(b'SYNTHETIC_SECRET',path.read_bytes())

    def test_http_error_keeps_validated_usage_and_alphanumeric_request_id(self):
        self.create()
        state=self.simulate(lambda _:httpx.Response(429,json=dict(error=dict(code='rate_limit_exceeded'),
            usage=dict(prompt_tokens=140,completion_tokens=54,total_tokens=194,
                completion_tokens_details=dict(reasoning_tokens=12,unsafe='SYNTHETIC_SECRET'),
                unsafe='SYNTHETIC_SECRET')),headers={'x-request-id':'req_01jexample123'}))['state']
        self.assertEqual('PROVIDER_RATE_LIMITED',state['code'])
        self.assertEqual((140,54,12),(state['usage']['input_tokens'],state['usage']['output_tokens'],state['usage']['reasoning_tokens']))
        self.assertEqual('req_01jexample123',state['usage']['provider_request_id'])
        self.assertIsNone(state['candidate_digest'])
        self.assertEqual(10000,state['held']['cost_microunits'])
        for path in self.workspace.root.rglob('*'):
            if path.is_file():
                self.assertNotIn(b'SYNTHETIC_SECRET',path.read_bytes())

    def test_unknown_error_codes_correlation_and_exception_text_are_not_persisted(self):
        self.create()
        state=self.simulate(lambda _:httpx.Response(500,json=dict(id='chatcmpl-SYNTHETIC_SECRET',
            error=dict(code='SYNTHETIC_SECRET',message='SYNTHETIC_SECRET'))))['state']
        self.assertEqual('PROVIDER_HTTP_REJECTED',state['code'])
        self.assertIsNone(state['usage']['provider_request_id'])
        for path in self.workspace.root.rglob('*'):
            if path.is_file():
                self.assertNotIn(b'SYNTHETIC_SECRET',path.read_bytes())

    def test_oversized_success_and_error_envelopes_stay_bounded(self):
        for status in (200,500):
            with self.subTest(status=status):
                if hasattr(self,'service'):
                    self.workspace=ProductWorkspace.initialize(self.root/str(status),'Oversize fixture',v1.prior.PROJECT)
                    self.flow=ProductWorkflow(self.workspace)
                self.create()
                state=self.simulate(lambda _:httpx.Response(status,content=b'x'*65537))['state']
                self.assertEqual('PROVIDER_OUTPUT_LIMIT',state['code'])
                self.assertIsNone(state['candidate_digest'])
                self.assertEqual(10000,state['held']['cost_microunits'])

    def test_oversized_content_retains_usage_and_requires_no_review(self):
        self.create()
        response=envelope({},model=deployment()['model_id'])
        response['choices'][0]['message']['content']='x'*32769
        state=self.simulate(lambda _:httpx.Response(200,content=proposal_bytes(response)))['state']
        self.assertEqual('PROVIDER_OUTPUT_LIMIT',state['code'])
        self.assertEqual(140,state['usage']['input_tokens'])
        self.assertEqual(0,len(self.workspace.reviews.snapshot().subjects))

    def test_missing_usage_never_becomes_zero_or_releases_money(self):
        self.create()
        raw=proposal_bytes(envelope(scenario_proposal(self.base),usage=False,model=deployment()['model_id']))
        state=self.simulate(lambda _:httpx.Response(200,content=raw))['state']
        self.assertIsNone(state['usage']['input_tokens'])
        self.assertEqual((4096,2048,10000),(state['held']['input_tokens'],state['held']['output_tokens'],state['held']['cost_microunits']))


if __name__ == '__main__':
    unittest.main()
