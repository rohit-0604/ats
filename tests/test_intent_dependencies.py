"""Generic producer inference counterexamples, independent of RealWorld actors/routes."""
import copy,json,unittest
from pathlib import Path
from uuid import uuid4
from app.core.baseline_review import freeze_baseline,validate_draft
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.intent_dependencies import compile_intent_dependencies
from app.core.scenario_intent import intent_candidate_dependencies,resolve_design_evidence
from app.generation_contracts import GenerationError

ROOT=Path(__file__).resolve().parents[1]


def shared_record_fixture(reader='auditor',owner='custodian'):
    project,source=str(uuid4()),str(uuid4());criteria={k:str(uuid4()) for k in ('login','create_custodian','create_auditor','read')}
    requirement=str(uuid4());evidence=dict(evidence_id=source,kind='document',reference='fixture://shared-record-contract',
        content_digest=proposal_digest(b'Independent synthetic shared-record contract'),excerpt='Explicit shared read permission and preserved record state, synthetic only')
    rows=[dict(criterion_id=c,requirement_id=requirement,preconditions=[],action=k,expected_outcome=k+' follows exact reviewed contract',
        origin='human_authored',clarity='specified',unresolved_reason=None,automation_support='supported',support_reason=None,source_ids=[source]) for k,c in criteria.items()]
    base=freeze_baseline(validate_draft(proposal_bytes(dict(schema_version=1,project_id=project,parent_digest=None,sources=[evidence],
        requirements=[dict(requirement_id=requirement,title='Shared record behavior',description='Explicit cross-owner sharing and identity prerequisites',source_ids=[source],dependency_ids=[],legacy=None)],criteria=rows))))
    nonempty=lambda path:dict(path=path,operator='nonempty',value=None)
    operations=[dict(key=k,method=method,route=route,authentication=auth,fields=[],response_paths=paths,effect=effect,source='Synthetic reviewed contract')
        for k,method,route,auth,paths,effect in [('authenticate','POST','/sessions','none',{'200':['session.token']},'authenticate'),
            ('create','POST','/records','token',{'201':['record.id']},'create'),('read','GET','/records/{resource}','token',{'200':['record.owner','record.state']},'read')]]
    request=lambda key,op,actor,session,resource=None,saves=None:dict(key=key,operation=op,actor=actor,session=session,resource=resource,payload={},saves=saves or {},source='Synthetic reviewed binding')
    requests=[request('login_request','authenticate','auditor',None,saves={'auditor_session':'session.token'}),
        request('create_custodian_request','create','custodian','custodian_session',saves={'custodian_record':'record.id'}),
        request('create_auditor_request','create','auditor','auditor_session',saves={'auditor_record':'record.id'}),
        request('read_target','read',reader,reader+'_session',owner+'_record'),
        request('read_other','read',reader,reader+'_session',('auditor' if owner=='custodian' else 'custodian')+'_record')]
    specs=[('login_observation','login','authenticate','auditor',None,200,[nonempty('session.token')]),
        ('create_custodian_observation','create_custodian','create','custodian',None,201,[nonempty('record.id')]),
        ('create_auditor_observation','create_auditor','create','auditor',None,201,[nonempty('record.id')]),
        ('owner_observation','read','read',reader,owner,200,[dict(path='record.owner',operator='eq',value=owner)]),
        ('state_observation','read','read',reader,owner,200,[dict(path='record.state',operator='eq',value='$original_state')])]
    oracles=[dict(key=key,criterion_id=criteria[c],operation=op,actor=actor,resource_owner=resource_owner,status=status,checks=checks,source='Synthetic reviewed oracle')
        for key,c,op,actor,resource_owner,status,checks in specs]
    obligations=[dict(key=k,criterion_id=c,evidence='api',requires=[],sequence=[{f:o[f] for f in ('operation','actor','resource_owner','status','checks')} for o in oracles if o['criterion_id']==c]) for k,c in criteria.items()]
    ground=dict(schema_version=1,project_id=project,baseline_digest=base.digest,selected_criterion_ids=sorted(criteria.values()),unselected_criterion_ids=[],
        source_references=['Independent synthetic shared-record contract'],application_facts=['The reader is explicitly permitted to read the other actor owned record; no RealWorld permission inference'],sanitized_observations=[],
        design_profile='intent_binding_v1',selection=dict(schema_version=1,project_id=project,baseline_digest=base.digest,baseline_approval_sequence=1,source_revision_digest=proposal_digest(b'synthetic revision'),
            criteria=[dict(criterion_id=c,scope='selected',handling='automated',rationale='Explicit synthetic scope') for c in sorted(criteria.values())]),
        bindings=[dict(key='custodian_session',kind='session',actor='custodian',initial=True,capture_path=None),
            dict(key='auditor_session',kind='session',actor='auditor',initial=False,capture_path='session.token'),
            dict(key='custodian_record',kind='resource',actor='custodian',initial=False,capture_path='record.id'),
            dict(key='auditor_record',kind='resource',actor='auditor',initial=False,capture_path='record.id'),
            dict(key='original_state',kind='value',actor=None,initial=True,capture_path=None)],
        operations=operations,obligations=obligations,request_bindings=requests,oracle_bindings=oracles,manual_bindings=[],case_types={c:['positive'] for c in criteria.values()})
    request_keys={'login':'login_request','create_custodian':'create_custodian_request','create_auditor':'create_auditor_request','read':'read_target'}
    intent=dict(schema_version=1,scenarios=[dict(criterion_id=c,requirement_id=requirement,scenario_key=k,purpose='Observe '+k,test_type='positive',evidence='api',preconditions=[],after=[],
        actions=[dict(request=request_keys[k],oracle=o['key']) for o in oracles if o['criterion_id']==c],manual=[]) for k,c in criteria.items()])
    return base,ground,intent


class DependencyTests(unittest.TestCase):
    def test_shared_cross_owner_record_derives_unique_producers_without_changing_actions(self):
        base,g,value=shared_record_fixture();before=proposal_bytes(value)
        proposal,trace=compile_intent_dependencies(value,base,g)
        self.assertEqual(before,proposal_bytes(value))
        self.assertEqual({'create_custodian','login'},set(next(s for s in proposal.scenarios if s.scenario_key=='read').after))
        self.assertEqual(['login'],trace['inferred_dependencies']['create_auditor'])
        self.assertEqual(4,trace['assessment']['valid_obligations'])
        self.assertEqual(200,next(s for s in proposal.scenarios if s.scenario_key=='read').steps[0].status)

    def test_reversed_actor_resource_relationship_uses_resource_producer_not_hardcoded_actor(self):
        base,g,value=shared_record_fixture(reader='custodian',owner='auditor')
        proposal,trace=compile_intent_dependencies(value,base,g)
        read=next(s for s in proposal.scenarios if s.scenario_key=='read')
        self.assertEqual(('custodian','auditor_record'),(read.steps[0].actor,read.steps[0].resource))
        self.assertEqual(('create_auditor',),read.after)
        self.assertEqual(['login'],trace['inferred_dependencies']['create_auditor'])

    def test_missing_observation_wrong_resource_and_wrong_oracle_still_fail(self):
        base,g,value=shared_record_fixture()
        for change in (lambda r:r['actions'].pop(),lambda r:r['actions'][0].update(request='read_other'),lambda r:r['actions'][0].update(oracle='login_observation')):
            bad=copy.deepcopy(value);change(bad['scenarios'][-1])
            with self.assertRaises(GenerationError):compile_intent_dependencies(bad,base,g)

    def test_missing_ambiguous_and_future_same_scenario_producers_are_not_invented(self):
        base,g,value=shared_record_fixture()
        missing=copy.deepcopy(value);missing['scenarios'].pop(0)
        duplicate=copy.deepcopy(value);duplicate['scenarios'].append(dict(copy.deepcopy(value['scenarios'][0]),scenario_key='duplicate_login'))
        future=copy.deepcopy(value);future['scenarios'][0]['actions'].insert(0,dict(request='read_target',oracle='owner_observation'))
        for bad in (missing,duplicate,future):
            with self.assertRaises(GenerationError):compile_intent_dependencies(bad,base,g)

    def test_authored_unknown_edges_and_cycles_are_preserved_as_errors(self):
        base,g,value=shared_record_fixture()
        for after in (['foreign'],['read']):
            bad=copy.deepcopy(value);bad['scenarios'][0]['after']=after
            with self.assertRaises(GenerationError):compile_intent_dependencies(bad,base,g)

    def test_v2_persisted_projection_and_inferred_edge_forgery_are_rejected(self):
        base,g,value=shared_record_fixture();candidate=json.loads(intent_candidate_dependencies(value,base,g))
        self.assertEqual(value,candidate['design']['intent'])
        resolve_design_evidence(candidate['design'],base)
        for change in (lambda d:d['inferred_dependencies'].clear(),lambda d:d['proposal']['scenarios'][-1]['steps'].pop()):
            bad=copy.deepcopy(candidate['design']);change(bad)
            with self.assertRaises(GenerationError):resolve_design_evidence(bad,base)


class RealWorldBoundaryTests(unittest.TestCase):
    def setUp(self):
        from app.core.scenario_focus import FOCUS,SOURCE_PLAN
        self.base=freeze_baseline(validate_draft((ROOT/'examples/realworld/article-ownership/baseline.draft.json').read_bytes()))
        self.binding=dict(profile='reviewed_fixture_dependencies_v2',criterion_id=FOCUS,source_plan_digest=SOURCE_PLAN)
        plan=json.loads((ROOT/'docs/realworld/operator-m1-20261110/plan.json').read_bytes())
        row=copy.deepcopy(next(s for s in plan['design']['intent']['scenarios'] if s['criterion_id']==FOCUS));row['after']=[]
        self.value=dict(schema_version=1,scenarios=[row])

    def test_compiler_derives_auth_resource_edges_and_retains_exact_raw_model_row(self):
        from app.core.scenario_focus import focus_candidate
        raw,report=focus_candidate(self.value,self.base,self.binding);candidate=json.loads(raw)
        self.assertEqual(self.value['scenarios'][0],next(s for s in candidate['design']['intent']['scenarios'] if s['criterion_id']==self.binding['criterion_id']))
        self.assertTrue(report['evaluation']['inferred_dependencies'])
        row=next(s for s in candidate['design']['proposal']['scenarios'] if s['criterion_id']==self.binding['criterion_id'])
        self.assertEqual([403,200],[s['status'] for s in row['steps']]);self.assertEqual('$body',row['steps'][1]['checks'][0]['value'])

    def test_genuine_previous_model_omission_remains_rejected_under_v2(self):
        from app.core.scenario_focus import focus_candidate
        actual=json.loads((ROOT/'examples/model-routing/groq-realworld.public.json').read_bytes())['original_model_intent']
        with self.assertRaises(GenerationError) as error:focus_candidate(actual,self.base,self.binding)
        self.assertIn('INTENT_SEQUENCE_MISMATCH',[f['code'] for f in error.exception.findings])

    def test_v1_requires_its_original_dependencies_and_v2_prompt_requires_all_business_observations(self):
        from app.core.scenario_focus import focus_candidate,focus_messages
        with self.assertRaises(GenerationError):focus_candidate(self.value,self.base,dict(self.binding,profile='reviewed_fixture_focus_v1'))
        visible=json.loads(focus_messages(self.binding,self.base)[1]['content'])
        self.assertEqual(2,len(visible['required_business_obligations'][0]['sequence']))

    def test_cleanup_dependencies_are_derived_and_explicit_reverse_order_is_rejected(self):
        plan=json.loads((ROOT/'docs/realworld/operator-m1-20261110/plan.json').read_bytes())
        value=copy.deepcopy(plan['design']['intent']);ground=plan['design']['grounding']
        cleanup=next(s for s in value['scenarios'] if s['scenario_key']=='owner_cleanup_and_absence');cleanup['after']=[]
        proposal,trace=compile_intent_dependencies(value,self.base,ground)
        self.assertTrue(trace['inferred_dependencies']['owner_cleanup_and_absence'])
        self.assertEqual([204,404],[s.status for s in next(s for s in proposal.scenarios if s.scenario_key=='owner_cleanup_and_absence').steps])
        bad=copy.deepcopy(value);next(s for s in bad['scenarios'] if s['scenario_key']=='deny_update_retain_body')['after'].append('owner_cleanup_and_absence')
        with self.assertRaises(GenerationError):compile_intent_dependencies(bad,self.base,ground)


class NativeDependencyIntegration(unittest.TestCase):
    def test_native_v2_retains_model_authorship_pending_review_and_exact_api_compilation(self):
        from test_product_delivery import NativeIntentProduct
        from app.core.task_context import TaskContextService
        from app.task_context_contracts import ContextRequestV2
        from app.core.scenario_focus import FOCUS,SOURCE_PLAN
        from test_model_effects import expiry
        from unittest.mock import patch
        from app.core.native_providers import NativeProviderTransport
        from app.artifact_contracts import decode_payload
        fixture=NativeIntentProduct();fixture.setUp();self.addCleanup(fixture.doCleanups)
        template=fixture.request.model_dump(mode='json')
        for k in ('task_binding_digest','task_review_id','task_review_digest','build_digest'):template.pop(k,None)
        template.update(schema_version=1,task_id=str(uuid4()),selected_criterion_ids=[FOCUS])
        tasks=TaskContextService(fixture.w);pending=tasks.prepare(template)
        reviewed=tasks.review(pending['binding'],pending['binding_digest'],str(uuid4()),pending['baseline_project_sequence'],expiry(1800),'Controlled V2 task only',fixture.w.reviews.local_context())
        fixture.request=ContextRequestV2.model_validate(reviewed['request'])
        fixture.g=dict(profile='reviewed_fixture_dependencies_v2',criterion_id=FOCUS,source_plan_digest=SOURCE_PLAN)
        plan=json.loads((ROOT/'docs/realworld/operator-m1-20261110/plan.json').read_bytes())
        row=copy.deepcopy(next(s for s in plan['design']['intent']['scenarios'] if s['criterion_id']==FOCUS));row['after']=[]
        fixture.value=dict(schema_version=1,scenarios=[row])
        result=fixture.run_route();attempt=result['attempts'][0]
        self.assertEqual('candidate',attempt['state']['status']);self.assertEqual(1,len(fixture.sent))
        candidate=json.loads(fixture.w.get(attempt['state']['candidate_digest']))
        self.assertEqual(row,next(s for s in candidate['design']['intent']['scenarios'] if s['criterion_id']==FOCUS))
        self.assertEqual('intent_dependencies_v2',candidate['design']['evidence_profile'])
        status=fixture.flow.register_native_scenarios(attempt['request']['request_id'])
        self.assertFalse(status['plan_review']['plan_review_effective']);self.assertFalse(status['execution_authorized'])
        with patch.object(NativeProviderTransport,'admitted',side_effect=AssertionError('REPLAY_SEND')):
            replay=fixture.service.run_task(None,fixture.request,'scenarios',fixture.context,credential_availability={},intent_grounding=fixture.g)
        self.assertTrue(replay['replay']);self.assertEqual(1,fixture.resolver.calls)
        # Fixture-only human review proves compatibility; it is not real operator
        # approval or execution authority for the genuine experiment.
        status=fixture.flow.review('plan',dict(schema_version=1,project_id=status['project_id'],subject_digest=status['plan_digest'],kind='plan',decision='approve',
            request_id=str(uuid4()),note='Controlled whole-plan approval only',expected_sequence=status['plan_review']['review_sequence'],
            expected_m0_sequence=status['baseline_review']['project_sequence']))
        self.assertTrue(status['plan_review']['plan_review_effective'])
        env=fixture.root/'environment.json';env.write_bytes(proposal_bytes(dict(schema_version=1,environment_ref='fixture-only',origin='http://fixture.invalid',
            build_digest=proposal_digest(b'controlled build'),status='proposed_not_authorized')))
        output=fixture.root/'compiled.json';compiled=fixture.flow.compile_api_package(str(env),str(output))
        self.assertEqual(6,compiled['tests']);package=json.loads(output.read_bytes())
        source=decode_payload(next(p for p in package['artifact']['payloads'] if p['path']=='specs/ownership.spec.ts')['content_base64'])
        self.assertIn(b'.status).toBe(403)',source);self.assertIn(b'forbidden',source);self.assertIn(b'api.value("body")',source)
        self.assertEqual('disabled',fixture.flow.status()['execution'])
