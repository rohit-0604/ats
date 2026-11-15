"""Source-backed and adversarial intent binding; no provider/target execution."""
import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from uuid import uuid4

import test_native_model_tasks as native
from selected_design_support import inputs
from model_effect_boundary_support import policy
from provider_proposal_support import envelope
from app.core.baseline_review import freeze_baseline, validate_draft
from app.core.generation_proposal import proposal_bytes, GroqProposalAdapter
from app.core.scenario_intent import (
    compile_intent, intent_candidate, intent_wire, validate_intent_grounding,
    resolve_design_evidence,
)
from app.generation_contracts import GenerationError, ProposalProviderPolicyV1
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT/'docs/realworld/scenario-intent-20261110'


class SourceBackedIntentTests(unittest.TestCase):
    def setUp(self):
        self.base = freeze_baseline(validate_draft((ROOT/'examples/realworld/article-ownership/baseline.draft.json').read_bytes()))
        self.g = json.loads((EXAMPLES/'grounding.json').read_bytes())
        self.p = json.loads((EXAMPLES/'operator-example.json').read_bytes())

    def scenario(self, key):
        return next(s for s in self.p['scenarios'] if s['scenario_key'] == key)

    def rejected(self, code):
        with self.assertRaises(GenerationError) as caught:
            compile_intent(self.p, self.base, self.g)
        self.assertEqual('INTENT_DESIGN_REJECTED', caught.exception.code)
        self.assertIn(code, [f['code'] for f in caught.exception.findings])

    def test_source_example_binds_envelopes_both_sessions_slug_and_exact_oracles(self):
        before = proposal_bytes(self.p)
        proposal, trace = compile_intent(self.p,self.base,self.g)
        self.assertEqual(before,proposal_bytes(self.p))
        self.assertEqual((8,8), (trace['assessment']['valid_obligations'],trace['assessment']['total_obligations']))
        self.assertEqual((7,2),(trace['assessment']['selected_criteria'],trace['assessment']['unselected_criteria']))
        self.assertEqual(0, trace['operator_corrections'])
        by_key = {s.scenario_key:s for s in proposal.scenarios}
        self.assertEqual({'article':{'title':'$title','description':'$description','body':'$body'}},
                         by_key['create_bound_article'].steps[0].payload)
        for actor in ('a','b'):
            step = by_key['authenticate_'+actor].steps[0]
            self.assertEqual({'user': {'email':'$'+actor+'_email','password':'$'+actor+'_password'}},step.payload)
            self.assertEqual({actor+'_session':'user.token'},step.saves)
            self.assertEqual(actor+'_session',by_key['authenticate_'+actor].steps[1].session)
        self.assertEqual({'article_slug':'article.slug'},by_key['create_bound_article'].steps[0].saves)
        for key in ('deny_update_retain_body','deny_delete_article_survives'):
            steps = by_key[key].steps
            self.assertEqual((403,200),(steps[0].status,steps[1].status))
            self.assertEqual(('article_slug','article_slug'),(steps[0].resource,steps[1].resource))
            self.assertEqual('forbidden',steps[0].checks[0].value)
        self.assertEqual('$body',by_key['deny_update_retain_body'].steps[1].checks[0].value)

    def test_model_cannot_supply_payload_or_dotted_keys(self):
        action=self.scenario('create_bound_article')['actions'][0]
        for extra in ('payload','status','checks','saves','session','route','execution_authorized'):
            with self.subTest(extra=extra):
                action[extra]={'article.body':'malformed'}
                with self.assertRaises(GenerationError):compile_intent(self.p,self.base,self.g)
                action.pop(extra)

    def test_dotted_or_flat_template_is_rejected_in_trusted_contract_too(self):
        row=next(r for r in self.g['request_bindings'] if r['key']=='create_a')
        for bad in ({'article.title':'$title'},{'title':'$title'}, {'article':{'title':'$title'},'article.title':'$title'}):
            row['payload']=bad
            with self.assertRaises(GenerationError) as caught:validate_intent_grounding(self.g,self.base)
            self.assertEqual('INTENT_CONTRACT_INVALID',caught.exception.code)

    def test_missing_actor_b_authentication_is_not_supplemented(self):
        self.p['scenarios'].remove(self.scenario('authenticate_b'))
        for s in self.p['scenarios']:
            s['after']=[k for k in s['after'] if k!='authenticate_b']
        self.rejected('INVALID_OR_UNAVAILABLE_BINDING')

    def test_missing_controls_criterion_cannot_be_reclassified_unselected(self):
        self.p['scenarios'].remove(self.scenario('nonowner_controls_design'))
        self.rejected('INTENT_SELECTED_CRITERIA_MISSING')
        self.p['selection']={'selected':False}
        with self.assertRaises(GenerationError):compile_intent(self.p,self.base,self.g)

    def test_wrong_requirement_reference_and_unselected_boundary_are_rejected(self):
        s=self.scenario('create_bound_article')
        s['requirement_id']=str(uuid4())
        self.rejected('INTENT_REFERENCE_MISMATCH')
        s['criterion_id']=self.g['unselected_criterion_ids'][0]
        s['test_type']='boundary'
        self.rejected('INTENT_REFERENCE_MISMATCH')

    def test_wrong_request_or_oracle_meaning_is_rejected(self):
        action=self.scenario('deny_update_retain_body')['actions'][0]
        action['request']='delete_b'
        self.rejected('INTENT_BEHAVIOR_MISMATCH')
        action.update(request='update_b',oracle='create_bound_article_1')
        self.rejected('INTENT_BEHAVIOR_MISMATCH')

    def test_altered403_in_oracle_catalog_fails_exact_obligation_binding(self):
        oracle=next(o for o in self.g['oracle_bindings'] if o['key']=='deny_update_retain_body_1')
        oracle['status']=200
        with self.assertRaises(GenerationError) as caught:compile_intent(self.p,self.base,self.g)
        self.assertEqual('INTENT_CONTRACT_INVALID',caught.exception.code)

    def test_uncreated_resource_or_missing_predecessor_is_denied(self):
        self.scenario('deny_update_retain_body')['after']=['authenticate_b']
        self.rejected('INVALID_OR_UNAVAILABLE_BINDING')

    def test_cleanup_order_is_rejected_not_repaired(self):
        self.scenario('owner_cleanup_and_absence')['after']=['create_bound_article']
        before=proposal_bytes(self.p)
        self.rejected('CLEANUP_BEFORE_CONSUMERS')
        self.assertEqual(before,proposal_bytes(self.p))

    def test_cycles_unknown_refs_and_contradictory_extra_actions_are_denied(self):
        s=self.scenario('owner_cleanup_and_absence')
        s['after'].append('owner_cleanup_and_absence')
        self.rejected('DEPENDENCY_CYCLE')
        s['after'].pop()
        s['actions'].reverse()
        self.rejected('INTENT_SEQUENCE_MISMATCH')
        s['actions'][0]['request']='unreviewed_url'
        self.rejected('INTENT_UNKNOWN_BINDING')

    def test_manual_checks_are_explicit_unresolved_and_api_cannot_replace_ui(self):
        proposal,_=compile_intent(self.p,self.base,self.g)
        manual=[s for s in proposal.scenarios if s.evidence=='manual']
        self.assertEqual(2,len(manual))
        self.assertTrue(all(s.manual_checks and s.unresolved and not s.steps for s in manual))
        s=self.scenario('nonowner_controls_design')
        s['manual']=[]
        self.rejected('INTENT_EVIDENCE_MISMATCH')
        s.update(evidence='api',actions=[{'request':'read_b','oracle':'deny_delete_article_survives_2'}])
        self.rejected('EVIDENCE_MODE_MISMATCH')

    def test_compiled_projection_cannot_be_changed_under_original_intent(self):
        raw=intent_candidate(self.p,self.base,self.g)
        draft=json.loads(raw)
        self.assertEqual(self.p,draft['design']['intent'])
        self.assertEqual(self.p['scenarios'][0]['preconditions'][0],draft['scenarios'][0]['preconditions'][0])
        draft['design']['proposal']['scenarios'][0]['steps'][0]['status']=201
        with self.assertRaises(GenerationError) as caught:resolve_design_evidence(draft['design'],self.base)
        self.assertEqual('INTENT_COMPILATION_MISMATCH',caught.exception.code)

    def test_previous_actual_outputs_are_not_silently_converted_to_intent(self):
        for folder in ('scenarios-20261110','scenario-revision-20261110'):
            raw=(ROOT/'docs/realworld'/folder/'actual-proposal.json').read_bytes()
            with self.assertRaises(GenerationError):compile_intent(json.loads(raw),self.base,self.g)
            self.assertEqual(raw,(ROOT/'docs/realworld'/folder/'actual-proposal.json').read_bytes())

    def test_blank_or_oversized_purpose_and_blank_preconditions_fail_raw_schema(self):
        original=copy.deepcopy(self.p)
        for update in ({'purpose':'x'*513},{'purpose':' '},{'preconditions':[' ']}):
            self.p=copy.deepcopy(original)
            self.p['scenarios'][0].update(update)
            with self.assertRaises(GenerationError):intent_candidate(self.p,self.base,self.g)

    def test_wire_preserves_scope_and_relations_without_model_payload_generation(self):
        settings=policy();settings.update(max_output_tokens=3500,max_total_tokens=7596)
        wire=json.loads(intent_wire(GroqProposalAdapter(ProposalProviderPolicyV1.model_validate(settings)),self.base,self.g))
        data=json.loads(wire['messages'][1]['content'])
        self.assertEqual((9,2),(len(data['criteria']),sum(c['handling']=='unselected' for c in data['criteria'])))
        self.assertEqual(['login','b',None,None,['b_session']],data['requests']['login_b'])
        self.assertEqual('b_session',data['requests']['current_b'][2])
        self.assertNotIn('payload',data)
        self.assertNotIn('selectors',data)
        proposal,trace=compile_intent(self.p,self.base,self.g)
        self.assertEqual(2,sum('manual_ref' in row for row in trace['actions']))


def fixture_intent(base):
    g,p=inputs(base)
    s=p['scenarios'][0];step=s['steps'][0]
    g.update(design_profile='intent_binding_v1',
        request_bindings=[dict(key='create_a',**{k:step[k] for k in ('operation','actor','session','resource','payload','saves')},source='Synthetic fixture')],
        oracle_bindings=[dict(key='created',criterion_id=s['criterion_id'],
            operation=step['operation'],actor='a',resource_owner=None,status=201,checks=step['checks'],source='Synthetic fixture')],
        manual_bindings=[],case_types={s['criterion_id']:['positive']})
    intent=dict(schema_version=1,scenarios=[dict(criterion_id=s['criterion_id'],requirement_id=base.criteria[0].requirement_id,
        scenario_key=s['scenario_key'],purpose=s['title'],test_type='positive',evidence='api',preconditions=[],after=[],
        actions=[dict(request='create_a',oracle='created')],manual=[])])
    return g,intent


class IntentIntegrationTests(unittest.TestCase):
    setUp=native.NativeTaskTests.setUp
    write=native.NativeTaskTests.write
    baseline=native.NativeTaskTests.baseline
    review=native.NativeTaskTests.review
    code=native.NativeTaskTests.code
    create=native.NativeTaskTests.create
    authorize=native.NativeTaskTests.authorize
    simulate=native.NativeTaskTests.simulate
    issue=native.NativeTaskTests.issue

    def setup_intent(self):
        self.base=self.workspace.snapshot(self.baseline()['digest'])
        self.g,self.p=fixture_intent(self.base)

    def submit(self):
        return self.flow.submit_scenarios(self.write('intent-plan.json',json.loads(intent_candidate(self.p,self.base,self.g))))

    def test_pending_review_restart_explicit_review_revocation_and_m2_denial(self):
        self.setup_intent();status=self.submit()
        self.assertEqual('pending',status['plan_review']['raw_status'])
        self.assertEqual('ready_for_selected_review',status['plan_review']['plan_assessment']['disposition'])
        self.assertFalse(status['plan_review']['plan_review_effective'])
        self.assertEqual('disabled',status['execution'])
        self.assertEqual(status['plan_digest'],ProductWorkflow(ProductWorkspace(self.workspace.root)).resume()['plan_digest'])
        approved=self.review('plan')  # Fixture-only explicit local operator decision.
        self.assertTrue(approved['plan_review']['plan_review_effective'])
        self.assertIn('SELECTED_API_PACKAGE_REQUIRED',approved['blockers'])
        self.assertEqual('blocked',approved['generation'])
        self.assertEqual('disabled',approved['execution'])
        self.review('baseline','revoke')
        self.assertFalse(self.flow.status()['plan_review']['plan_review_effective'])

    def test_native_fixture_compiles_then_replay_never_sends_or_looks_up_key(self):
        self.create();self.simulate()
        base=self.workspace.snapshot(self.base['digest']);g,p=fixture_intent(base)
        settings=policy();settings.update(max_output_tokens=3500,max_total_tokens=7596)
        rid=str(uuid4())
        self.flow.prepare_native_scenario(self.write('intent-policy.json',settings),self.pins_path,rid,str(uuid4()),self.write('grounding.json',g))
        self.issue(rid)
        response=self.write('intent-response.json',envelope(p,model='openai/gpt-oss-20b'))
        result=self.flow.simulate_native_scenario(rid,response)
        self.assertEqual('candidate',result['model_effect']['state']['status'])
        self.assertEqual('pending',result['plan_review']['raw_status'])
        with patch('app.core.groq_proposal_transport.FixtureSecretResolver._read',side_effect=AssertionError('REPLAY_LOOKUP')):
            replay=ProductWorkflow(ProductWorkspace(self.workspace.root)).simulate_native_scenario(rid,response)
        self.assertEqual(result['plan_digest'],replay['plan_digest'])
        self.assertEqual(1,replay['model_effect']['state']['consumed']['model_calls'])

    def test_stale_m0_cannot_prepare_intent_task(self):
        self.create();self.simulate()
        g,_=fixture_intent(self.workspace.snapshot(self.base['digest']))
        g['selection']['baseline_approval_sequence']=99
        self.code('MODEL_BASELINE_AUTHORITY_CHANGED',lambda:self.flow.prepare_native_scenario(
            self.policy_path,self.pins_path,str(uuid4()),str(uuid4()),self.write('stale-intent.json',g)))

    def test_oversized_model_purpose_is_durably_rejected_and_holds_preserved(self):
        self.create();self.simulate()
        base=self.workspace.snapshot(self.base['digest']);g,p=fixture_intent(base)
        p['scenarios'][0]['purpose']='x'*513
        settings=policy();settings.update(max_output_tokens=3500,max_total_tokens=7596)
        rid=str(uuid4())
        self.flow.prepare_native_scenario(self.write('intent-policy.json',settings),self.pins_path,rid,str(uuid4()),self.write('grounding.json',g))
        self.issue(rid)
        result=self.flow.simulate_native_scenario(rid,self.write('oversized-response.json',envelope(p,model='openai/gpt-oss-20b')))
        state=result['model_effect']['state']
        self.assertEqual(('failed','INVALID_PROPOSAL_INPUT'),(state['status'],state['code']))
        self.assertEqual(1,state['consumed']['model_calls'])
        self.assertEqual(10000,state['held']['cost_microunits'])

    def test_schema_valid_wrong_intent_is_durable_failure_without_plan_replacement(self):
        self.create();self.simulate()
        self.flow.simulate_native_scenario(self.request_id,self.response)
        base=self.workspace.snapshot(self.base['digest']);g,p=fixture_intent(base)
        prior=self.flow.status()['plan_digest']
        p['scenarios'][0]['actions'][0]['request']='not_reviewed'
        settings=policy();settings.update(max_output_tokens=3500,max_total_tokens=7596)
        rid=str(uuid4())
        self.flow.prepare_native_scenario(self.write('intent-policy.json',settings),self.pins_path,rid,str(uuid4()),self.write('grounding.json',g))
        self.issue(rid)
        result=self.flow.simulate_native_scenario(rid,self.write('bad-intent-response.json',envelope(p,model='openai/gpt-oss-20b')))
        self.assertEqual(('failed','INTENT_DESIGN_REJECTED'),(result['model_effect']['state']['status'],result['model_effect']['state']['code']))
        self.assertEqual(prior,result['plan_digest'])
        self.assertEqual(10000,result['model_effect']['state']['held']['cost_microunits'])
