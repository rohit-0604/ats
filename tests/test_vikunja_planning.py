"""Source/actor/number/dependency counterexamples; no inference or target traffic."""
import copy,json,unittest
from types import SimpleNamespace
from app.core.dependency_planning import candidate,messages
from app.core.scenario_intent import resolve_design_evidence
from app.core.context_model_tasks import validate_context_intent
from app.core.intent_dependencies import compile_intent_dependencies
from app.generation_contracts import GenerationError
from vikunja_support import fixture


class VikunjaPlanning(unittest.TestCase):
    def setUp(self):self.base,self.binding,self.intent=fixture()

    def test_all_business_rows_preserved_and_project_task_dependencies_derived(self):
        before=copy.deepcopy(self.intent);raw,assessment=candidate(self.intent,self.base,self.binding);draft=json.loads(raw)
        self.assertEqual(before,self.intent);self.assertEqual(before,draft['design']['intent'])
        self.assertFalse(assessment['approval_issued']);self.assertEqual('intent_dependencies_v2',draft['design']['evidence_profile'])
        evidence=resolve_design_evidence(draft['design'],self.base)
        denial=next(s for s in evidence.proposal.scenarios if s.scenario_key=='deny_rename_retain_title')
        self.assertEqual(['b','a'],[s.actor for s in denial.steps]);self.assertEqual([403,200],[s.status for s in denial.steps])
        self.assertEqual(['task_id','task_id'],[s.resource for s in denial.steps])
        self.assertEqual({'authenticate_actors','create_and_read_task'},set(denial.after))
        cleanup=next(s for s in evidence.proposal.scenarios if s.scenario_key=='owner_cleanup')
        self.assertIn('deny_rename_retain_title',cleanup.after)

    def test_unrelated_reader_or_missing_retained_title_is_rejected(self):
        missing=copy.deepcopy(self.intent);missing['scenarios'][3]['actions'].pop()
        with self.assertRaises(GenerationError):candidate(missing,self.base,self.binding)
        wrong=copy.deepcopy(self.binding)
        request=next(r for r in wrong['grounding']['request_bindings'] if r['key']=='owner_reread');request.update(actor='b',session='b_session')
        with self.assertRaises(GenerationError):candidate(self.intent,self.base,wrong)

    def test_integer_and_original_title_oracles_cannot_be_silently_dropped(self):
        forged=copy.deepcopy(self.binding)
        oracle=next(o for o in forged['grounding']['oracle_bindings'] if o['key']=='create_project_observation');oracle['checks']=oracle['checks'][1:]
        with self.assertRaises(GenerationError):candidate(self.intent,self.base,forged)
        forged=copy.deepcopy(self.binding)
        oracle=next(o for o in forged['grounding']['oracle_bindings'] if o['key']=='owner_reread_observation');oracle['checks'][-1]['value']='$changed_title'
        with self.assertRaises(GenerationError):candidate(self.intent,self.base,forged)

    def test_business_cleanup_order_is_required_even_when_edges_can_be_derived(self):
        changed=copy.deepcopy(self.intent);changed['scenarios'][-1]['actions'].reverse()
        with self.assertRaises(GenerationError):candidate(changed,self.base,self.binding)

    def test_persisted_raw_intent_or_inferred_edges_cannot_be_relabelled(self):
        raw,_=candidate(self.intent,self.base,self.binding);design=json.loads(raw)['design']
        altered=copy.deepcopy(design);altered['inferred_dependencies']={}
        with self.assertRaises(GenerationError):resolve_design_evidence(altered,self.base)

    def test_generic_activation_checks_scope_and_projects_full_obligations(self):
        request=SimpleNamespace(task_type='scenario_generation',selected_criterion_ids=[c.criterion_id for c in self.base.criteria],baseline_digest=self.base.digest)
        self.assertEqual(self.binding,validate_context_intent(self.binding,self.base,request))
        request.selected_criterion_ids=request.selected_criterion_ids[:-1]
        with self.assertRaises(GenerationError):validate_context_intent(self.binding,self.base,request)
        wire=messages(self.binding,self.base,'fixture-model',2048);catalog=json.loads(wire[1]['content'])
        self.assertEqual(6,len(catalog['required_observations']));self.assertIn('after:[]',wire[0]['content'])

    def test_prompt_pairs_namespaces_but_invalid_model_oracle_is_not_repaired(self):
        wire=messages(self.binding,self.base,'fixture-model',2048);catalog=json.loads(wire[1]['content'])
        self.assertIn(dict(request='read_created_task',oracle='read_created_task_observation'),catalog['paired_action_references'])
        self.assertNotIn(dict(request='read_created_task',oracle='read_created_task'),catalog['paired_action_references'])
        bad=copy.deepcopy(self.intent);bad['scenarios'][2]['actions'][1]['oracle']='read_created_task'
        with self.assertRaises(GenerationError):candidate(bad,self.base,self.binding)

    def test_new_paired_catalog_changes_only_labels_and_preserves_business_rejections(self):
        from app.adapters.vikunja_scenario import paired_reference_grounding
        paired=paired_reference_grounding(self.base,1)
        restored=copy.deepcopy(paired)
        for oracle in restored['grounding']['oracle_bindings']:oracle['key']+='_observation'
        self.assertEqual(self.binding,restored)
        fixture=copy.deepcopy(self.intent)  # Operator-authored fixture only.
        for row in fixture['scenarios']:
            for action in row['actions']:action['oracle']=action['request']
        raw,_=candidate(fixture,self.base,paired)
        self.assertEqual(fixture,json.loads(raw)['design']['intent'])
        missing=copy.deepcopy(fixture);missing['scenarios'][3]['actions'].pop()
        with self.assertRaises(GenerationError):candidate(missing,self.base,paired)
        wrong=copy.deepcopy(fixture);wrong['scenarios'][3]['actions'][0]['oracle']='owner_reread'
        with self.assertRaises(GenerationError):candidate(wrong,self.base,paired)


if __name__=='__main__':unittest.main()
