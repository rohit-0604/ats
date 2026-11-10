"""Grounding/independent evidence checks on synthetic fixtures, no provider effects."""
import copy,json,unittest
import test_native_model_tasks as fixtures
from app.core.scenario_grounding import grounded_wire
from app.core.scenario_evaluation import assess_design
from app.core.generation_proposal import GroqProposalAdapter
from app.generation_contracts import ProposalProviderPolicyV1
from model_effect_boundary_support import policy
from provider_proposal_support import scenario_proposal


class GroundingTests(unittest.TestCase):
    setUp=fixtures.NativeTaskTests.setUp
    write=fixtures.NativeTaskTests.write
    baseline=fixtures.NativeTaskTests.baseline
    review=fixtures.NativeTaskTests.review
    code=fixtures.NativeTaskTests.code

    def inputs(self):
        data=self.baseline();base=self.workspace.snapshot(data['digest']);ids=[c.criterion_id for c in base.criteria]
        ground=dict(schema_version=1,project_id=base.project_id,baseline_digest=base.digest,selected_criterion_ids=ids,
            unselected_criterion_ids=[],source_references=['Pinned fixture'],application_facts=['UI unresolved'],sanitized_observations=['No actual execution'])
        rules=dict(schema_version=1,baseline_digest=base.digest,provenance='Independent pre-output fixture expectations',
            behaviors=[dict(behavior_id='explicit-oracle',criterion_id=ids[0],description='Explicit subtotal checks',all_groups=[['3998'],['1999']])],
            unsupported_literals=['data-testid','xpath='])
        return base,ground,rules,scenario_proposal(data)

    def test_grounding_is_compact_partitioned_and_retains_exact_oracles(self):
        base,ground,_,_=self.inputs();raw=grounded_wire(GroqProposalAdapter(ProposalProviderPolicyV1.model_validate(policy())),base,ground)
        data=json.loads(json.loads(raw)['messages'][1]['content'])
        self.assertEqual([c.expected_outcome for c in base.criteria],[c['expected_outcome'] for c in data['criteria']])
        ground['unselected_criterion_ids']=[ground['selected_criterion_ids'][0]]
        self.code('SCENARIO_GROUNDING_IDENTITY_MISMATCH',lambda:grounded_wire(GroqProposalAdapter(ProposalProviderPolicyV1.model_validate(policy())),base,ground))

    def test_observed_provider_secret_shapes_are_denied_before_wire_creation(self):
        base,ground,_,_=self.inputs();ground['sanitized_observations']=['gsk_'+'A'*24]
        self.code('SCENARIO_GROUNDING_SECRET_DENIED',lambda:grounded_wire(GroqProposalAdapter(ProposalProviderPolicyV1.model_validate(policy())),base,ground))

    def test_copied_oracle_alone_cannot_count_as_behavior_evidence(self):
        base,ground,rules,proposal=self.inputs()
        for s in proposal['scenarios']:s['steps']=['Exercise behavior'];s['preconditions']=[]
        result=assess_design(proposal,base,ground,rules)
        self.assertEqual(0,result['behavior_text_evidence_count']);self.assertEqual([],result['oracle_mismatch_scenario_ids'])
        self.assertFalse(result['approval_issued']);self.assertFalse(result['execution_performed'])

    def test_unselected_and_missing_selected_are_separate_and_duplicates_visible(self):
        base,ground,rules,proposal=self.inputs();other=ground['selected_criterion_ids'].pop()
        ground['unselected_criterion_ids']=[other]
        rules['behaviors'][0]['criterion_id']=ground['selected_criterion_ids'][0]
        repeated=copy.deepcopy(proposal['scenarios'][0]);repeated['scenario_key']+='-duplicate';proposal['scenarios'].append(repeated)
        result=assess_design(proposal,base,ground,rules)
        self.assertEqual([],result['missing_selected_criterion_ids']);self.assertEqual([other],result['unselected_criteria_with_scenarios'])
        self.assertEqual(1,len(result['exact_duplicate_scenario_pairs']))
