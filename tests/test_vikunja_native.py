"""Controlled V2/graph integration for Vikunja; no genuine output or real sends."""
import json,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
import httpx
from vikunja_support import fixture,ROOT
from test_native_routing import profile,envelope
from native_model_support import make_assets
from test_model_effects import expiry
from app.context_contracts import ContextRequestV1
from app.task_context_contracts import ContextRequestV2
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.task_context import TaskContextService
from app.core.native_routing import NativeRoutedEffects
from app.core.native_providers import NativeProviderTransport,make_wire
from app.core.groq_proposal_transport import FixtureSecretResolver
from app.core.dependency_planning import messages
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.native_routing_contracts import NativeDeployment,NativeRegistry,ExperimentBudget


class VikunjaNative(unittest.TestCase):
    def test_actual_source_bundle_to_mock_intent_pending_m1_and_zero_send_replay(self):
        self.run_fixture('source_grounded_dependencies_v2')

    def test_constrained_reference_wire_uses_same_v2_grant_and_review_mechanisms(self):
        wire=self.run_fixture('source_grounded_dependencies_v3')
        self.assertEqual('json_schema',json.loads(wire)['response_format']['type'])

    def run_fixture(self,planning_profile):
        base,binding,value=fixture()
        binding['profile']=planning_profile
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);w=ProductWorkspace.initialize(root/'project','Controlled fixture only',base.project_id);flow=ProductWorkflow(w)
            draft=root/'draft.json';draft.write_bytes(proposal_bytes(base.model_dump(mode='json',exclude={'digest'})))
            status=flow.import_requirements(str(ROOT/'examples/applications/vikunja/source-bundle.reviewed.json'),str(draft))
            flow.review('baseline',dict(schema_version=1,project_id=base.project_id,subject_digest=base.digest,decision='approve',expected_sequence=0,request_id=str(uuid4()),reason='Controlled fixture only; no live authority'))
            p=profile();p.update(context_tokens=131072,input_tokens=32768,output_tokens=2048,max_input_bytes=131072,deadline_seconds=3)
            wire=make_wire(NativeDeployment.model_validate(p),messages(binding,base,p['model_id'],p['output_tokens']))
            pins=make_assets(w,wire);p.update(tokenizer_digest=pins['tokenizer_digest'],framing_digest=pins['framing_digest'])
            registry=NativeRegistry(deployments=[p]);stamp=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
            request=ContextRequestV1(schema_version=1,task_id=str(uuid4()),task_type='scenario_generation',
                subject=dict(project_id=base.project_id,application_id='vikunja-task-v1',environment_id='fixture',tenant_id='fixture',actor_ids=['a','b'],resource_ids=['owned-resource']),
                baseline_digest=base.digest,selected_criterion_ids=[c.criterion_id for c in base.criteria],source_pins=[],exact_source_ids=[],required_source_ids=[],verified_evidence_digests=[],
                allowed_data_classes=['public_synthetic'],as_of=stamp,max_age_seconds=2592000,chunk_bytes=4096,
                models=[dict(provider_id=p['provider_id'],model_id=p['model_id'],deployment_id=p['deployment_id'],context_tokens=131072,input_tokens=120000,output_tokens=2048,framing_reserve=48)])
            tasks=TaskContextService(w);pending=tasks.prepare(request)
            self.assertEqual(4,len(pending['binding']['request']['source_pins']))
            reviewed=tasks.review(pending['binding'],pending['binding_digest'],str(uuid4()),1,expiry(1800),'Controlled task disclosure only',w.reviews.local_context())
            request=ContextRequestV2.model_validate(reviewed['request'])
            budget=ExperimentBudget(caps=dict(model_calls=1,input_tokens=32768,output_tokens=2048,runtime_ms=10000,cost_microunits=10000),expires_at=expiry(1800))
            service=NativeRoutedEffects.initialize(w,budget,deployment=registry);context=service.operator_context()
            service.authorize_experiment(dict(schema_version=2,authorization_id=str(uuid4()),source_request_digest=proposal_digest(b'Controlled fixture only'),
                registry_digest=service.registry_digest,budget_digest=proposal_digest(proposal_bytes(budget)),expires_at=budget.expires_at,max_calls=1,max_combined_tokens=34816,domain='fixture_native_routing'),context)
            sent=[];resolver=FixtureSecretResolver('ATS_SYNTHETIC_ONLY')
            with flow.session() as (graph,_):cursor=flow._cursor(graph)
            def handler(request):sent.append(request.content);return httpx.Response(200,content=envelope(value))
            with patch.object(NativeProviderTransport,'_native_transport',side_effect=AssertionError('NO_REAL_HTTP')):
                result=service.run_task(cursor,request,'scenarios',context,credential_availability={p['deployment_id']:True},intent_grounding=binding,
                    mocks={p['deployment_id']:httpx.MockTransport(handler)},resolvers={p['deployment_id']:resolver})
            self.assertEqual(1,len(sent));self.assertEqual(1,len(result['attempts']))
            attempt=result['attempts'][0];self.assertEqual('candidate',attempt['state']['status'])
            raw=json.loads(w.get(attempt['state']['candidate_digest']));self.assertEqual(value,raw['design']['intent'])
            status=flow.register_native_scenarios(attempt['request']['request_id']);self.assertEqual('pending',status['plan_review']['raw_status'])
            self.assertFalse(status['plan_review']['plan_review_effective'])
            with patch.object(NativeProviderTransport,'admitted',side_effect=AssertionError('NO_REPLAY_SEND')):
                replay=service.run_task(None,request,'scenarios',context,credential_availability={},intent_grounding=binding)
            self.assertTrue(replay['replay']);self.assertEqual(1,resolver.calls)
            return sent[0]


if __name__=='__main__':unittest.main()
