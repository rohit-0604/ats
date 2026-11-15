"""Same-boundary reuse must retain compilation, tamper rejection and exact rows."""
import copy,json,unittest
from unittest.mock import patch
from vikunja_support import fixture
from app.core.dependency_planning import candidate
from app.core.intent_dependencies import compile_intent_dependencies
from app.core.scenario_intent import render_design_evidence
from app.core.selected_plan_policy import validate_plan_references
from app.selected_plan_contracts import parse_plan_draft
from app.generation_contracts import GenerationError


class ResolutionReuse(unittest.TestCase):
    def setUp(self):
        self.baseline,binding,intent=fixture()
        raw,_=candidate(intent,self.baseline,binding)
        self.plan=parse_plan_draft(raw)

    def test_one_fresh_compilation_per_reference_validation(self):
        with patch('app.core.intent_dependencies.compile_intent_dependencies',wraps=compile_intent_dependencies) as compile:
            validate_plan_references(self.plan,self.baseline)
            self.assertEqual(1,compile.call_count)
            validate_plan_references(self.plan,self.baseline)
            self.assertEqual(2,compile.call_count)  # No cache across boundaries.

    def test_public_renderer_still_resolves_and_rejects_tampering(self):
        original=copy.deepcopy(self.plan.design)
        with patch('app.core.intent_dependencies.compile_intent_dependencies',wraps=compile_intent_dependencies) as compile:
            rows=render_design_evidence(original,self.baseline)
            self.assertEqual(1,compile.call_count)
        self.assertEqual(sorted(self.plan.model_dump(mode='json')['scenarios'],key=lambda r:r['scenario_id']),sorted(rows,key=lambda r:r['scenario_id']))
        altered=copy.deepcopy(original);altered['inferred_dependencies']={}
        with self.assertRaises(GenerationError):render_design_evidence(altered,self.baseline)

    def test_changed_observation_is_not_repaired_or_hidden_by_reuse(self):
        altered=self.plan.model_dump(mode='json')
        altered['design']['proposal']['scenarios'][0]['steps'][0]['status']=418
        plan=parse_plan_draft(json.dumps(altered).encode())
        with self.assertRaises(GenerationError):validate_plan_references(plan,self.baseline)
