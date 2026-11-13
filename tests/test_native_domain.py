"""Native qualification with synthetic tokenizer, fake secrets and mock HTTP only."""
import json,socket,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
import httpx
from app.core.context_engineering import assemble_context
from app.core.context_model_tasks import native_domain_wire
from app.core.domain_understanding import DomainUnderstanding
from app.core.domain_evidence import deterministic_proposal
from app.core.generation_proposal import proposal_bytes
from app.core.model_effects import OperationalModelEffects
from app.core.groq_proposal_transport import FixtureSecretResolver,GroqOneShotTransport
from app.generation_contracts import GenerationError
from app.product_contracts import ProductError
from domain_support import make_task,write_json,atom
from native_model_support import make_assets,native_budget,review_evidence
from model_effect_boundary_support import deployment,policy,budget
from test_model_effects import expiry
from provider_proposal_support import envelope


class NativeDomainTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        source={'description':['Actor auditor is a reviewer.','Entity document uses integer identifiers.']}
        obligations=[dict(obligation_id='actor',atom=atom('actor','auditor','role','reviewer'),epistemic='explicit',supporting_quotes=['Actor auditor is a reviewer.'],conflicting_quotes=[])]
        self.data=make_task(self.root,source=source,policy=dict(schema_version=1,provenance='Independent small native qualification task',obligations=obligations),
            models=[dict(provider_id='groq',model_id=deployment()['model_id'],deployment_id=deployment()['deployment_id'],context_tokens=32768,input_tokens=28000,output_tokens=2048,framing_reserve=2048)])
        self.workspace=self.data['workspace'];self.flow=self.data['flow']
        self.service=OperationalModelEffects.initialize(self.workspace,budget(),deployment=deployment());self.context=self.service.operator_context()
        self.domain=DomainUnderstanding(self.workspace);self.manifest=assemble_context(self.workspace.baseline,self.data['request'],self.data['tasks'].documents(self.data['request']),workspace=self.workspace)
        self.evidence=self.domain.evidence(self.manifest);self.wire=native_domain_wire(policy(),self.manifest,self.evidence)
        self.pins=make_assets(self.workspace,self.wire);self.rid=str(uuid4())
        def write(name,data):return write_json(self.root/name,data)
        self.flow.prepare_native_domain(write('request.json',self.data['request']),write('policy.json',policy()),write('pins.json',self.pins),self.rid,str(uuid4()))

    def authorize_fixture(self):
        self.service.authorize_fixture_deployment(self.rid,str(uuid4()),native_budget(),review_evidence(),str(uuid4()),self.context)
        digest=self.service.inspect(self.rid)['request']['disclosure_digest']
        self.service.grant_native(self.rid,str(uuid4()),expiry(1800),digest,str(uuid4()),self.context)

    def test_preparation_is_inert_and_no_grant_cannot_resolve_a_key(self):
        current=self.service.inspect(self.rid);self.assertIsNone(current['grant']);self.assertIsNone(current['state'])
        self.assertEqual('domain_analysis_v1',current['request']['task_profile'])
        resolver=FixtureSecretResolver('NATIVE_DOMAIN_TEST_SECRET_ONLY')
        with self.assertRaises(GenerationError):self.service.simulate_native(self.rid,httpx.MockTransport(lambda _:self.fail('NO_SEND')),resolver,self.context)
        self.assertEqual(0,resolver.calls)

    def test_native_response_custody_assessment_hold_and_no_send_replay(self):
        self.authorize_fixture();candidate=deterministic_proposal(self.manifest,self.evidence)
        raw=proposal_bytes(envelope(candidate.model_dump(mode='json'),model=deployment()['model_id']))
        sends=[];resolver=FixtureSecretResolver('NATIVE_DOMAIN_TEST_SECRET_ONLY')
        def handler(request):sends.append(request.content);return httpx.Response(200,content=raw)
        # Windows Proactor initializes a local socketpair. Deny the actual native
        # HTTP backend instead, while retaining exact MockTransport admission.
        with patch.object(GroqOneShotTransport,'_native_transport',side_effect=AssertionError('NO_NATIVE_HTTP')) as native:
            result=self.service.simulate_native(self.rid,httpx.MockTransport(handler),resolver,self.context)
            replay=self.service.simulate_native(self.rid,httpx.MockTransport(lambda _:self.fail('REPLAY_SEND')),resolver,self.context)
        native.assert_not_called()
        self.assertEqual(1,len(sends));self.assertEqual(1,resolver.calls);self.assertEqual(self.wire,sends[0])
        self.assertEqual('candidate',result['state']['status']);self.assertEqual(result['state'],replay['state'])
        self.assertEqual(10000,result['state']['held']['cost_microunits']);self.assertEqual(raw,self.workspace.get(result['state']['usage']['response_digest']))
        inspected=self.domain.inspect(result['state']['candidate_digest']);self.assertEqual('native_fixture_response',inspected['receipt']['origin'])
        self.assertTrue(all(v['confidence']=='model_self_report_unqualified' for v in inspected['receipt']['evaluation']['verdicts'].values()))
        self.assertIsNone(self.flow.status().get('plan_digest'))
        with self.flow.session() as (graph,_):cursor=self.flow._cursor(graph)
        with self.assertRaises(GenerationError) as error:self.service.register(cursor,self.rid)
        self.assertEqual('DOMAIN_CANNOT_REGISTER_SCENARIOS',error.exception.code)

    def test_task_revocation_denies_before_secret_or_transport(self):
        self.authorize_fixture();self.data['tasks'].revoke(self.data['request'],'Revoke qualification task',self.workspace.reviews.local_context())
        resolver=FixtureSecretResolver('NATIVE_DOMAIN_TEST_SECRET_ONLY')
        with self.assertRaises(GenerationError):self.service.simulate_native(self.rid,httpx.MockTransport(lambda _:self.fail('REVOKED_SEND')),resolver,self.context)
        self.assertEqual(0,resolver.calls)

    def test_unsupported_native_output_is_terminal_with_original_custody(self):
        self.authorize_fixture();value=deterministic_proposal(self.manifest,self.evidence).model_dump(mode='json');value['application_id']='foreign'
        raw=proposal_bytes(envelope(value,model=deployment()['model_id']));resolver=FixtureSecretResolver('NATIVE_DOMAIN_TEST_SECRET_ONLY')
        result=self.service.simulate_native(self.rid,httpx.MockTransport(lambda _:httpx.Response(200,content=raw)),resolver,self.context)
        self.assertEqual('failed',result['state']['status']);self.assertIsNone(result['state']['candidate_digest']);self.assertEqual(raw,self.workspace.get(result['state']['usage']['response_digest']))
        self.assertEqual('DOMAIN_PROPOSAL_NOT_GROUNDED_OR_COMPLETE',result['state']['code'])

    def test_native_policy_cannot_switch_the_reviewed_model_scope(self):
        p=policy();p['deployment_id']=str(uuid4())
        with self.assertRaises(GenerationError) as error:native_domain_wire(p,self.manifest,self.evidence)
        self.assertEqual('CONTEXT_MODEL_BINDING_MISMATCH',error.exception.code)

    def test_trial_packet_binds_exact_wire_and_issues_no_native_grant(self):
        from app.core.domain_trial import prepare_trial_packet
        from app.core.context_engineering import manifest_digest
        from app.core.generation_proposal import proposal_digest
        import shutil
        out=Path(__file__).resolve().parents[1]/'tmp'/('trial-packet-test-'+str(uuid4()))
        self.addCleanup(lambda:shutil.rmtree(out) if out.exists() else None)
        with self.flow.session() as (graph,_):cursor=self.flow._cursor(graph)
        result=prepare_trial_packet(self.workspace,cursor,self.data['request'],policy(),out,self.pins)
        packet=result['packet'];self.assertEqual('BLOCKED_NO_SEND',packet['status']);self.assertFalse(packet['inference_authorized'])
        self.assertEqual(0,packet['grant_count']);self.assertEqual(0,packet['native_authority_count'])
        self.assertEqual(proposal_digest((out/'model-request.json').read_bytes()),packet['wire_digest'])
        wire=(out/'model-request.json').read_text()
        self.assertNotIn('"obligation_id"',wire);self.assertNotIn('Independent small native qualification task',wire)
        visible=json.loads(json.loads(wire)['messages'][1]['content'])
        self.assertNotIn('assessment_policy',visible);self.assertNotIn('obligations',visible)
        self.assertEqual(manifest_digest(self.manifest),packet['manifest_digest'])
