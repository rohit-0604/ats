"""Independent numeric examples and real-store review/replay guards; no model calls."""
import copy
import json
from pathlib import Path
import unittest
from uuid import uuid4

from app.baseline_contracts import canonical_bytes
from app.core.baseline_review import freeze_baseline,validate_draft
from app.core.generation_proposal import GroqProposalAdapter,proposal_bytes,proposal_digest,decode_provider_json
from app.core.plan_policy import freeze_plan
from app.core.scenario_coverage import (plan_integer_coverage,operator_revision,assess_coverage,
    validate_inventory,CoverageMappingV1)
from app.generation_contracts import ProposalProviderPolicyV1,GenerationError
from app.plan_contracts import ScenarioPlanDraftV1,scenario_id
from app.product_contracts import ProductError
from model_effect_boundary_support import policy
import test_product_workflow as product_fixture

FILES=Path(__file__).parent/'fixtures/product'
def data(name):return json.loads((FILES/name).read_bytes())


class ScenarioCoverageTests(unittest.TestCase):
    def setUp(self):
        self.baseline=freeze_baseline(validate_draft((FILES/'cart_baseline_draft.json').read_bytes()))
        self.facts=data('cart_design_facts.json')
        self.inventory=plan_integer_coverage(self.facts,self.baseline)
        self.draft=operator_revision(self.inventory,self.baseline)
        self.plan=freeze_plan(self.draft,self.baseline)
        self.adapter=GroqProposalAdapter(ProposalProviderPolicyV1.model_validate(policy()))

    def fixture(self):
        f=product_fixture.ProductWorkflowTests('runTest');f.setUp();self.addCleanup(f.doCleanups);f.baseline_reviewed();return f

    def altered(self,mutate):
        value=self.draft.model_dump(mode='json');mutate(value)
        return freeze_plan(ScenarioPlanDraftV1.model_validate(value),self.baseline)

    def proposal(self):
        oracles={c.criterion_id:c.expected_outcome for c in self.baseline.criteria}
        return dict(schema_version=1,dispositions=[d.model_dump(mode='json') for d in self.draft.dispositions],
            scenarios=[dict(**{k:v for k,v in s.model_dump(mode='json').items() if k!='scenario_id'},
                criterion_expected_outcome=oracles[s.criterion_id]) for s in self.draft.scenarios])

    def test_five_independent_values_invariants_and_unresolved_ui(self):
        expected={'quantity-1':'Verify subtotal_cents equals 1999.',
            'quantity-2':'Verify subtotal_cents equals 3998.','quantity-5':'Verify subtotal_cents equals 9995.',
            'quantity-0':'Verify subtotal_cents remains 3998.','quantity-6':'Verify subtotal_cents remains 3998.'}
        self.assertEqual(set(expected),{c.case_id for c in self.inventory.cases})
        for case in self.inventory.cases:
            self.assertIn(expected[case.case_id],case.assertions)
            self.assertIn('Verify unit_price_cents remains 1999.',case.assertions)
            self.assertIn('UI/DOM contract unresolved; do not invent interactions.',case.preconditions)
        a=assess_coverage(self.plan,self.inventory,self.baseline)
        self.assertEqual((5,5),(a['fully_specified_behaviors']['covered'],a['fully_specified_behaviors']['total']))
        self.assertEqual({'covered':4,'total':4},a['boundary_presence'])
        self.assertEqual({'covered':2,'total':2},a['branch_presence'])
        self.assertFalse(a['approval_authorized']);self.assertFalse(a['execution_authorized'])

    def test_different_domain_and_numbers_are_not_cart_hardcoded(self):
        raw=data('cart_baseline_draft.json');valid,invalid=raw['criteria']
        valid.update(action='Submit units from 3 through 9.',expected_outcome='Total is units multiplied by 7; units 6 totals 42.',
            preconditions=['The unit rate is 7 points.'])
        invalid.update(action='Submit units 2 or 10.',preconditions=['Prior units 6 and total 42.'],
            expected_outcome='Show validation; retain units 6 and total 42.')
        raw['requirements'][0].update(title='Unit allocation',description='An operator updates units without changing the unit rate.')
        raw['sources'][0].update(reference='units-source.json',excerpt=raw['requirements'][0]['description'],
            content_digest=proposal_digest(b'Independent synthetic units: 3..9, rate 7, example 6/42; invalid 2/10 retain 6/42.'))
        baseline=freeze_baseline(validate_draft(canonical_bytes(raw)))
        facts=dict(self.facts,baseline_digest=baseline.digest,input_field='units',unit_field='unit_rate',total_field='total_points',
            minimum=3,maximum=9,representative_values=[6],invalid_values=[2,10],unit_value=7,retained_input=6,retained_total=42)
        inventory=plan_integer_coverage(facts,baseline)
        self.assertEqual({'units-3','units-6','units-9','units-2','units-10'},{c.case_id for c in inventory.cases})
        expected=['Verify total_points equals 21.','Verify total_points equals 42.','Verify total_points equals 63.',
                  'Verify total_points remains 42.','Verify total_points remains 42.']
        self.assertEqual(expected,[c.assertions[-2] for c in inventory.cases])

    def test_wrong_source_values_retention_and_scope_fail_closed(self):
        for changes in ({'minimum':3},{'unit_value':1000,'retained_total':2000},
                        {'retained_total':9999},{'baseline_digest':'sha256:'+'0'*64}):
            with self.assertRaises(GenerationError):plan_integer_coverage(dict(self.facts,**changes),self.baseline)
        forged=self.inventory.model_dump(mode='json');forged['cases'][0]['assertions'][0]='Verify anything.'
        with self.assertRaises(GenerationError):validate_inventory(forged,self.baseline)

    def test_initial_inventory_cannot_omit_invalid_boundary(self):
        with self.assertRaises(GenerationError) as error:
            plan_integer_coverage(dict(self.facts,invalid_values=[0]),self.baseline)
        self.assertEqual('COVERAGE_BOUNDARIES_MISSING',error.exception.code)

    def test_numeric_occurrence_cannot_substitute_quantity_for_unit_price(self):
        with self.assertRaises(GenerationError) as error:
            plan_integer_coverage(dict(self.facts,unit_value=1,retained_total=2),self.baseline)
        self.assertEqual('COVERAGE_FACT_NOT_WITNESSED',error.exception.code)
        # When an example shares the prior quantity, reject ambiguous unit witnesses.
        raw=data('cart_baseline_draft.json');raw['criteria'][0]['expected_outcome']='The subtotal equals quantity multiplied by 1999 US cents; quantity 1 totals 1999.'
        baseline=freeze_baseline(validate_draft(canonical_bytes(raw)))
        facts=dict(self.facts,baseline_digest=baseline.digest,representative_values=[1],unit_value=1,retained_total=2)
        with self.assertRaises(GenerationError):plan_integer_coverage(facts,baseline)

    def test_missing_cases_invariant_wrong_oracle_and_ui_steps_are_not_eligible(self):
        def omit(value):value['scenarios']=[s for s in value['scenarios'] if s['scenario_key'] in ('quantity-2','quantity-0')]
        partial=self.altered(omit);a=assess_coverage(partial,self.inventory,self.baseline)
        self.assertEqual({'covered':2,'total':5},a['case_presence']);self.assertFalse(a['approval_eligible'])
        for mutate in (lambda d:d['scenarios'][0]['steps'].pop(),
                       lambda d:d['scenarios'][0]['steps'].append('Click Update button.'),
                       lambda d:d['scenarios'][0]['preconditions'].append('An administrator is logged in.')):
            self.assertFalse(assess_coverage(self.altered(mutate),self.inventory,self.baseline)['approval_eligible'])
        proposal=self.proposal();proposal['scenarios'][0]['criterion_expected_outcome']='An invented oracle.'
        with self.assertRaises(GenerationError):self.adapter.covered_scenario_candidate(proposal,self.baseline,self.inventory)

    def test_duplicate_unmapped_scenario_and_title_matching_cannot_fake_coverage(self):
        def extra(d):
            s=copy.deepcopy(d['scenarios'][0]);s.update(scenario_key='duplicate',scenario_id=scenario_id(d['project_id'],s['criterion_id'],'duplicate'));d['scenarios'].append(s)
        a=assess_coverage(self.altered(extra),self.inventory,self.baseline)
        self.assertEqual(1,a['duplicate_scenarios']);self.assertFalse(a['approval_eligible'])
        def rename(d):
            s=d['scenarios'][0];s.update(title=s['scenario_key'],scenario_key='unmapped',scenario_id=scenario_id(d['project_id'],s['criterion_id'],'unmapped'))
        self.assertEqual(4,assess_coverage(self.altered(rename),self.inventory,self.baseline)['case_presence']['covered'])

    def test_new_prompt_inventory_and_candidate_check_preserve_original_wire(self):
        old=decode_provider_json(self.adapter.prepare('scenarios',self.baseline));old.update(reasoning_effort='low',include_reasoning=False)
        self.assertEqual('sha256:95b8b6bf63b888e9821b5964f2498c3764eb339b83218759b82d4df585e760ab',proposal_digest(proposal_bytes(old)))
        wire=decode_provider_json(self.adapter.prepare_covered_scenarios(self.baseline,self.inventory))
        user=decode_provider_json(wire['messages'][1]['content'].encode())
        self.assertEqual(5,len(user['coverage_cases']));self.assertIn('EVERY',wire['messages'][0]['content'])
        self.assertIn('UI/DOM details are unresolved',wire['messages'][0]['content'])
        self.assertEqual(5,len(decode_provider_json(self.adapter.covered_scenario_candidate(self.proposal(),self.baseline,self.inventory))['scenarios']))
        partial=self.proposal();partial['scenarios']=[s for s in partial['scenarios'] if s['scenario_key'] in ('quantity-2','quantity-0')]
        # Existing structural validation accepts it; the explicit covered path must not.
        self.adapter.candidate('scenarios',partial,self.baseline)
        with self.assertRaises(GenerationError) as error:self.adapter.covered_scenario_candidate(partial,self.baseline,self.inventory)
        self.assertEqual('SCENARIO_COVERAGE_INCOMPLETE',error.exception.code)

    def test_operator_workflow_coverage_and_restart_stay_pending(self):
        f=self.fixture();inventory=f.write('inventory.json',self.inventory.model_dump(mode='json'))
        f.flow.register_scenario_coverage(inventory)
        result=f.flow.submit_scenarios(f.write('revision.json',self.draft.model_dump(mode='json')))
        self.assertEqual('plan_review_required',result['stage']);self.assertTrue(result['scenario_coverage']['approval_eligible'])
        self.assertFalse(result['plan_review']['plan_review_effective'])
        self.assertEqual(result['plan_digest'],f.flow.resume()['plan_digest'])
        self.assertEqual(result['plan_digest'],f.flow.submit_scenarios(str(f.root/'revision.json'))['plan_digest'])

    def test_incomplete_profile_blocks_review_without_recording_a_decision(self):
        f=self.fixture();partial=self.draft.model_dump(mode='json');partial['scenarios']=[s for s in partial['scenarios'] if s['scenario_key'] in ('quantity-2','quantity-0')]
        f.flow.submit_scenarios(f.write('partial.json',partial));f.flow.register_scenario_coverage(f.write('inventory.json',self.inventory.model_dump(mode='json')))
        before=f.workspace.reviews.snapshot().sequence
        with self.assertRaises(ProductError) as error:f.flow.review('plan',f.plan_command())
        self.assertEqual('SCENARIO_COVERAGE_INCOMPLETE',error.exception.code)
        self.assertEqual(before,f.workspace.reviews.snapshot().sequence)

    def test_pending_review_intent_cannot_bypass_later_inventory_on_resume(self):
        f=self.fixture();partial=self.draft.model_dump(mode='json');partial['scenarios']=[s for s in partial['scenarios'] if s['scenario_key'] in ('quantity-2','quantity-0')]
        f.flow.submit_scenarios(f.write('partial.json',partial))
        with f.flow.session() as (graph,_):cursor=f.flow._cursor(graph)
        pending=f.workspace.request(cursor,'plan',f.plan_command())
        f.workspace.register_scenario_coverage(cursor,self.inventory)
        with self.assertRaises(ProductError):f.workspace.apply_request(pending)
        self.assertEqual(0,f.workspace.reviews.snapshot().sequence)

    def test_inventory_cannot_be_weakened_or_mapping_forged(self):
        f=self.fixture();f.flow.submit_scenarios(f.write('revision.json',self.draft.model_dump(mode='json')))
        f.flow.register_scenario_coverage(f.write('inventory.json',self.inventory.model_dump(mode='json')))
        # Even a consistent alias refinement cannot silently replace the pinned inventory.
        different=plan_integer_coverage(dict(self.facts,unit_field='price_cents'),self.baseline)
        with self.assertRaises(ProductError) as error:f.flow.register_scenario_coverage(f.write('different.json',different.model_dump(mode='json')))
        self.assertEqual('COVERAGE_INVENTORY_CONFLICT',error.exception.code)
        mapping=CoverageMappingV1(schema_version=1,project_id=self.baseline.project_id,baseline_digest=self.baseline.digest,
            plan_digest=self.plan.digest,assignments={'quantity-1':self.plan.scenarios[1].scenario_id,'quantity-2':self.plan.scenarios[1].scenario_id})
        with self.assertRaises(GenerationError):assess_coverage(self.plan,self.inventory,self.baseline,mapping)

    def test_complete_coverage_is_only_a_prerequisite_not_approval(self):
        f=self.fixture();f.flow.register_scenario_coverage(f.write('inventory.json',self.inventory.model_dump(mode='json')))
        result=f.flow.submit_scenarios(f.write('revision.json',self.draft.model_dump(mode='json')))
        self.assertFalse(result['plan_review']['plan_review_effective'])
        # Only this isolated fixture's explicit review action creates an effective decision.
        self.assertTrue(f.flow.review('plan',f.plan_command())['plan_review']['plan_review_effective'])
