"""Actual stores/graph plus independently authored designs; no live/provider effects."""
import copy,json,subprocess,unittest
from pathlib import Path
from uuid import uuid4
from unittest.mock import patch
import test_native_model_tasks as native
from selected_design_support import inputs
from provider_proposal_support import envelope
from app.core.scenario_design import structured_candidate,assess_structured_design
from app.core.selected_plan_policy import prepare_plan
from app.selected_plan_contracts import parse_plan_draft,parse_plan,SelectedPlanV1
from app.plan_contracts import parse_plan_draft as legacy_parse,canonical_plan_bytes,PlanError
from app.core.generation_proposal import proposal_bytes,GenerationInputV1
from app.core.product_workflow import ProductWorkflow
from app.core.product_workspace import ProductWorkspace
from app.core import package_review_service as reviews
from app.review_contracts import ReviewError
from app.product_contracts import ProductError


class SelectedDesignTests(unittest.TestCase):
    setUp=native.NativeTaskTests.setUp
    write=native.NativeTaskTests.write
    baseline=native.NativeTaskTests.baseline
    review=native.NativeTaskTests.review
    code=native.NativeTaskTests.code

    def setup_design(self):
        self.base=self.workspace.snapshot(self.baseline()['digest'])
        self.g,self.p=inputs(self.base)

    def submit(self):
        raw=structured_candidate(self.p,self.base,self.g)
        return self.flow.submit_scenarios(self.write('selected-plan.json',json.loads(raw)))

    def findings(self):
        return assess_structured_design(self.p,self.base,self.g)

    def test_partial_plan_can_be_reviewed_without_hiding_full_denominator(self):
        self.setup_design();status=self.submit()
        a=status['plan_review']['plan_assessment']
        self.assertEqual(('ready_for_selected_review',2,1,1),(a['disposition'],a['total_criteria'],a['selected_criteria'],a['unselected_criteria']))
        self.assertEqual('pending',status['plan_review']['raw_status'])
        approved=self.review('plan')
        self.assertTrue(approved['plan_review']['plan_review_effective'])
        self.assertEqual('reviewed_for_selected_design',approved['plan_review']['disposition'])
        self.assertEqual('disabled',approved['execution'])
        reopened=ProductWorkflow(ProductWorkspace(self.workspace.root))
        self.assertEqual(status['plan_digest'],reopened.resume()['plan_digest'])
        self.assertTrue(reopened.status()['plan_review']['plan_review_effective'])

    def test_legacy_full_plan_still_blocks_and_old_parsers_deny_new_profile(self):
        self.setup_design();raw=structured_candidate(self.p,self.base,self.g)
        with self.assertRaises(PlanError):legacy_parse(raw)
        plain=json.loads(raw)
        for k in ('review_profile','selection','design'):plain.pop(k)
        _,assessment=prepare_plan(self.workspace.baseline,legacy_parse(proposal_bytes(plain)))
        self.assertEqual('blocked',assessment.disposition)
        self.assertIn('CRITERION_UNPLANNED',[i.code for i in assessment.issues])

    def test_invalid_envelope_never_counts_even_with_expected_status_or_oracle(self):
        self.setup_design();self.p['scenarios'][0]['steps'][0]['payload']={'value':'$value'}
        result=self.findings();self.assertEqual(0,result['valid_obligations'])
        self.assertIn('INVALID_PAYLOAD_SHAPE',[f['code'] for f in result['findings']])
        self.assertEqual('blocked',self.submit()['plan_review']['plan_assessment']['disposition'])
        with self.assertRaises(ReviewError) as error:self.review('plan')
        self.assertEqual('NOT_APPROVABLE',error.exception.code)

    def test_literal_dotted_json_keys_and_collisions_cannot_fake_envelopes(self):
        self.setup_design()
        for payload in ({'item.value':'$value'},{'item':{'value':'$value'},'item.value':'$value'}):
            self.p['scenarios'][0]['steps'][0]['payload']=payload
            result=self.findings()
            self.assertIn('INVALID_PAYLOAD_SHAPE',[f['code'] for f in result['findings']])
            self.assertEqual(0,result['valid_obligations'])

    def test_api_cannot_satisfy_manual_ui_selection(self):
        self.setup_design();self.g['selection']['criteria'][0]['handling']='manual'
        self.g['obligations'][0].update(evidence='manual',sequence=[])
        self.assertIn('EVIDENCE_MODE_MISMATCH',[f['code'] for f in self.findings()['findings']])

    def test_explicit_manual_unresolved_design_is_never_automation(self):
        self.setup_design();self.g['selection']['criteria'][0]['handling']='manual'
        self.g['obligations'][0].update(evidence='manual',sequence=[])
        self.p['scenarios'][0].update(evidence='manual',steps=[],manual_checks=['Observe approved behavior'],unresolved=['UI/DOM contract unavailable'])
        status=self.submit();self.assertEqual(1,status['plan_review']['plan_assessment']['manual_criteria'])
        self.assertEqual(0,status['plan_review']['plan_assessment']['automated_criteria'])
        self.assertEqual([],self.findings()['findings'])

    def test_cross_actor_session_and_wrong_capture_are_denied(self):
        self.setup_design();step=self.p['scenarios'][0]['steps'][0];step['session']='session_b'
        self.assertIn('INVALID_OR_UNAVAILABLE_BINDING',[f['code'] for f in self.findings()['findings']])
        step['session']='session_a';step['saves']={'item_id':'item.value'}
        self.assertIn('INVALID_CAPTURE',[f['code'] for f in self.findings()['findings']])

    def test_payload_binding_purpose_and_missing_auth_are_denied(self):
        self.setup_design();self.g['bindings'][0]['purpose']='original'
        self.g['operations'][0]['fields'][0]['purpose']='replacement'
        self.assertIn('PAYLOAD_BINDING_PURPOSE_MISMATCH',[f['code'] for f in self.findings()['findings']])
        self.p['scenarios'][0]['steps'][0]['session']=None
        self.assertIn('INVALID_OR_UNAVAILABLE_BINDING',[f['code'] for f in self.findings()['findings']])

    def test_cleanup_requires_all_consumers_and_exact_resource_owner(self):
        self.setup_design()
        self.g['operations'].append(dict(key='cleanup',method='DELETE',route='/fixture/items/{resource}',
            authentication='token',fields=[],response_paths={'204':[]},effect='delete',source='Fixture'))
        cleanup=copy.deepcopy(self.p['scenarios'][0]);cleanup.update(scenario_key='cleanup_item',after=[])
        cleanup['steps']=[dict(operation='cleanup',actor='a',session='session_a',resource='item_id',
            payload={},status=204,checks=[],saves={})]
        self.p['scenarios'].append(cleanup)
        self.assertIn('CLEANUP_BEFORE_CONSUMERS',[f['code'] for f in self.findings()['findings']])
        cleanup['after']=['create_item']
        self.assertEqual([],self.findings()['findings'])

    def test_invalid_setup_captures_cannot_prove_dependent_coverage(self):
        self.setup_design();self.g['operations'].append(dict(key='read',method='GET',route='/fixture/items/{resource}',
            authentication='token',fields=[],response_paths={'200':['item.value']},effect='read',source='Fixture'))
        dependent=copy.deepcopy(self.p['scenarios'][0]);dependent.update(scenario_key='read_item',after=['create_item'])
        dependent['steps']=[dict(operation='read',actor='a',session='session_a',resource='item_id',payload={},
            status=200,checks=[],saves={})]
        self.p['scenarios'].append(dependent)
        self.p['scenarios'][0]['steps'][0]['payload']={'wrong':'$value'}
        self.assertIn('INVALID_PREDECESSOR',[f['code'] for f in self.findings()['findings']])

    def test_dependency_cycles_and_missing_producers_are_denied(self):
        self.setup_design();self.p['scenarios'][0]['after']=['create_item']
        self.assertIn('DEPENDENCY_CYCLE',[f['code'] for f in self.findings()['findings']])
        self.p['scenarios'][0]['after']=['unknown_setup']
        self.assertIn('UNKNOWN_PREDECESSOR',[f['code'] for f in self.findings()['findings']])

    def test_selection_revision_and_m0_revocation_do_not_inherit_review(self):
        self.setup_design();first=self.submit();self.review('plan')
        self.g['selection']['criteria'][1]['rationale']='New explicit selection revision'
        second=self.submit();self.assertNotEqual(first['plan_digest'],second['plan_digest'])
        self.assertFalse(second['plan_review']['plan_review_effective']);self.assertEqual('pending',second['plan_review']['raw_status'])
        previous=reviews.assess_plan_review(self.workspace.reviews,self.workspace.baseline,first['plan_digest'])
        self.assertEqual('approved',previous.raw_status)
        self.assertFalse(previous.plan_review_effective);self.assertIn('SELECTION_CHANGED',previous.blockers)
        self.review('baseline','revoke')
        a=self.flow.status()['plan_review']['plan_assessment']
        self.assertIn('SELECTION_BASELINE_APPROVAL_CHANGED',[f['code'] for f in a['findings']])

    def test_exact_m0_approval_sequence_is_required(self):
        self.setup_design();self.g['selection']['baseline_approval_sequence']=99
        status=self.submit()
        self.assertIn('SELECTION_BASELINE_APPROVAL_CHANGED',[f['code'] for f in status['plan_review']['plan_assessment']['findings']])

    def test_selected_policy_rejects_cross_subject_m0_inspection(self):
        self.setup_design();self.submit()
        with self.flow.session() as (graph,_):plan=self.workspace.plan(self.flow._cursor(graph))
        inspection=self.workspace.baseline.inspect(self.base.project_id,self.base.digest)
        foreign=inspection.review.model_copy(update={'project_id':str(uuid4()),'subject_digest':'sha256:'+'f'*64})
        forged=inspection.model_copy(update={'review':foreign})
        from app.core.selected_plan_policy import assess_plan
        with self.assertRaises(PlanError) as error:assess_plan(plan,forged)
        self.assertEqual('AUTHORITY_MISMATCH',error.exception.code)

    def test_restored_selection_on_new_pending_subject_cannot_resurrect_old_approval(self):
        self.setup_design();original_ground=copy.deepcopy(self.g)
        original=self.submit();self.review('plan')
        raw=self.workspace.reviews.export_subject('plan',original['plan_digest'])
        self.g['selection']['criteria'][1]['rationale']='Different proposed selection revision'
        self.submit()
        self.g=original_ground;self.p['scenarios'][0]['title']='New proposal restoring earlier selection'
        latest=self.submit();self.assertEqual('pending',latest['plan_review']['raw_status'])
        reviews.register_plan(self.workspace.reviews,self.workspace.baseline,raw)
        historical=reviews.assess_plan_review(self.workspace.reviews,self.workspace.baseline,original['plan_digest'])
        self.assertEqual('approved',historical.raw_status)
        self.assertFalse(historical.plan_review_effective)
        self.assertIn('SELECTION_CHANGED',historical.blockers)

    def test_direct_m2_and_generation_interfaces_cannot_accept_selected_design(self):
        self.setup_design();self.submit();self.review('plan')
        with self.flow.session() as (graph,_):cursor=self.flow._cursor(graph)
        plan=self.workspace.plan(cursor)
        with self.assertRaises(ProductError) as error:self.workspace.submit_package(cursor,b'{}')
        self.assertEqual('SELECTED_DESIGN_M2_UNQUALIFIED',error.exception.code)
        with self.assertRaises(Exception):GenerationInputV1(schema_version=1,baseline=self.base,plan=plan)
        from app.core.artifact_policy import checked_plan
        with self.assertRaises(Exception):checked_plan(plan)

    def test_unselected_scenario_or_selection_partition_forgery_is_denied(self):
        self.setup_design();self.g['selected_criterion_ids'].append(self.g['unselected_criterion_ids'][0])
        self.code('SCENARIO_DESIGN_GROUNDING_MISMATCH',self.findings)


class StructuredNativeTests(unittest.TestCase):
    setUp=native.NativeTaskTests.setUp
    write=native.NativeTaskTests.write
    baseline=native.NativeTaskTests.baseline
    review=native.NativeTaskTests.review
    code=native.NativeTaskTests.code
    create=native.NativeTaskTests.create
    authorize=native.NativeTaskTests.authorize
    simulate=native.NativeTaskTests.simulate
    issue=native.NativeTaskTests.issue

    def test_stale_selection_sequence_cannot_prepare_native_request(self):
        self.create();self.simulate();base=self.workspace.snapshot(self.base['digest']);g,_=inputs(base)
        g['selection']['baseline_approval_sequence']=99;rid=str(uuid4())
        self.code('MODEL_BASELINE_AUTHORITY_CHANGED',lambda:self.flow.prepare_native_scenario(
            self.policy_path,self.pins_path,rid,str(uuid4()),self.write('stale-grounding.json',g)))
        with self.service._open() as con:self.assertEqual(0,con.execute('SELECT COUNT(*) FROM requests WHERE request_id=?',(rid,)).fetchone()[0])

    def test_structured_native_candidate_and_fresh_workflow_replay_have_no_resend(self):
        self.create();self.simulate()
        base=self.workspace.snapshot(self.base['digest']);g,p=inputs(base)
        from model_effect_boundary_support import policy
        settings=policy();settings.update(max_output_tokens=3500,max_total_tokens=7596)
        rid=str(uuid4())
        self.flow.prepare_native_scenario(self.write('structured-policy.json',settings),self.pins_path,rid,str(uuid4()),self.write('grounding.json',g))
        self.issue(rid)
        response=self.write('structured-response.json',envelope(p,model='openai/gpt-oss-20b'))
        result=self.flow.simulate_native_scenario(rid,response)
        self.assertEqual('candidate',result['model_effect']['state']['status'])
        self.assertEqual('pending',result['plan_review']['raw_status'])
        self.assertEqual('ready_for_selected_review',result['plan_review']['plan_assessment']['disposition'])
        with patch('app.core.groq_proposal_transport.FixtureSecretResolver._read',side_effect=AssertionError('REPLAY_SECRET_LOOKUP')):
            replay=ProductWorkflow(ProductWorkspace(self.workspace.root)).simulate_native_scenario(rid,response)
        self.assertEqual(result['plan_digest'],replay['plan_digest'])
        self.assertEqual(1,replay['model_effect']['state']['consumed']['model_calls'])
