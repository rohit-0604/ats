"""Inert package mapping/type-profile checks; never executes generated modules."""
import copy,json,unittest
from types import SimpleNamespace
from vikunja_support import fixture
from app.core.dependency_planning import candidate
from app.selected_plan_contracts import parse_plan_draft,SelectedPlanV1
from app.plan_contracts import plan_digest
from app.core.selected_api_compiler import build_candidate
from app.selected_artifact_contracts import SelectedApiPackageV1,selected_digest
from app.core.selected_artifact_policy import validate_references
from app.adapters.application_profiles import load_profile
from app.core.application_adapters import profile_digest
from app.core.generation_proposal import proposal_bytes
from app.artifact_contracts import decode_payload,ArtifactError


class VikunjaPackage(unittest.TestCase):
    def setUp(self):
        self.base,binding,value=fixture();raw,_=candidate(value,self.base,binding);draft=parse_plan_draft(raw)
        self.plan=SelectedPlanV1.model_validate(dict(**draft.model_dump(mode='python'),digest=plan_digest(draft)))
        self.review=SimpleNamespace(plan_review_effective=True,baseline_approval_sequence=1,plan_approval_sequence=1)
        self.environment=dict(schema_version=2,environment_ref='fixture-only',origin='http://vikunja-api:3456',
            build_digest='sha256:751ee43b963fc13cf9f155236714956bc4022806efbfc075afa0000cbdca5691',status='proposed_not_authorized',
            application_profile_id='vikunja-task-v1',application_profile_digest=profile_digest(load_profile('vikunja-task-v1')))

    def test_bearer_integer_scope_and_every_business_assertion_are_emitted(self):
        c=build_candidate(self.plan,self.base,self.review,proposal_bytes(self.environment))
        package=SelectedApiPackageV1.model_validate(dict(**c.model_dump(mode='python'),digest=selected_digest(c.qualification,c.artifact)))
        validate_references(package,self.plan,self.base)
        files={p.path:decode_payload(p.content_base64) for p in package.payloads};spec=files['specs/api.spec.ts'].decode()
        bindings=json.loads(files['data/bindings.json']);self.assertEqual('Bearer',bindings['authorizationScheme'])
        self.assertEqual('positive_integer',bindings['scalars']['project_id']);self.assertEqual('positive_integer',bindings['scalars']['task_id'])
        self.assertIn('Number.isSafeInteger',spec);self.assertIn('api.value("task_title")',spec);self.assertIn('api.value("project_id")',spec)
        self.assertIn('.status).toBe(403)',spec);self.assertIn('.status).toBe(404)',spec)
        self.assertNotIn('/api/articles',spec);self.assertNotIn('Token ${',files['api/scoped-api.ts'].decode())
        self.assertEqual(12,bindings['requestLimit']);self.assertEqual(5,len(package.manifest.tests))
        self.assertTrue(all(t.spec_path=='specs/api.spec.ts' for t in package.manifest.tests))

    def test_profile_digest_origin_and_capture_wire_cannot_be_rebound(self):
        for field,value in [('application_profile_digest','sha256:'+'f'*64),('origin','http://realworld-api:3000')]:
            env=dict(self.environment);env[field]=value
            with self.subTest(field=field),self.assertRaises(ArtifactError):build_candidate(self.plan,self.base,self.review,proposal_bytes(env))

    def test_v1_cannot_silently_execute_the_new_positive_integer_operator(self):
        env={k:v for k,v in self.environment.items() if not k.startswith('application_profile')};env['schema_version']=1
        with self.assertRaises(ArtifactError):build_candidate(self.plan,self.base,self.review,proposal_bytes(env))


if __name__=='__main__':unittest.main()
