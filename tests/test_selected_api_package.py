"""Selected API package custody/review; no generated imports or target effects."""
import base64
import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import test_product_ai_proposals as prior
from selected_design_support import inputs
from app.core.scenario_design import structured_candidate
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core import package_review_service as reviews
from app.core.selected_api_compiler import build_candidate, response_path
from app.core.selected_artifact_policy import prepare_selected, validate_references
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.artifact_contracts import (
    ArtifactError, ArtifactPackageV1, manifest_digest, decode_payload,
    parse_artifact_candidate, parse_artifact_package, canonical_artifact_bytes,
)
from app.selected_artifact_contracts import (
    SelectedApiCandidateV1, SelectedApiPackageV1, canonical_package_bytes,
    parse_selected, selected_digest,
)
from app.product_contracts import ProductError
from app.review_contracts import ReviewError


class SelectedApiPackageTests(unittest.TestCase):
    setUp = prior.AIProposals.setUp
    write = prior.AIProposals.write
    baseline = prior.AIProposals.baseline
    review = prior.AIProposals.review

    def design(self, *, approve=True):
        self.base = self.workspace.snapshot(self.baseline()['digest'])
        g, p = inputs(self.base)
        other = self.base.criteria[1]
        for row in g['selection']['criteria']:
            if row['criterion_id'] == other.criterion_id:
                row.update(scope='selected', handling='manual', rationale='UI remains unresolved')
        g['selected_criterion_ids'].append(other.criterion_id)
        g['unselected_criterion_ids'] = []
        g['operations'].append(dict(key='delete', method='DELETE', route='/fixture/items/{resource}',
            authentication='token', fields=[], response_paths={'204':[]}, effect='delete', source='Controlled fixture'))
        g['obligations'].append(dict(key='manual_view', criterion_id=other.criterion_id, evidence='manual', sequence=[]))
        p['dispositions'][1] = dict(criterion_id=other.criterion_id, status='planned', reason=None)
        p['scenarios'].append(dict(criterion_id=other.criterion_id, scenario_key='manual_view', title='Manual view',
            evidence='manual', after=['create_item'], steps=[], manual_checks=['Observe approved view'],
            unresolved=['UI contract unavailable'], criterion_expected_outcome=other.expected_outcome))
        cleanup = copy.deepcopy(p['scenarios'][0])
        cleanup.update(scenario_key='cleanup', title='Owner cleanup', after=['create_item','manual_view'],
            steps=[dict(operation='delete', actor='a', session='session_a', resource='item_id', payload={}, status=204, checks=[], saves={})])
        p['scenarios'].append(cleanup)
        self.flow.submit_scenarios(self.write('plan.json',json.loads(structured_candidate(p,self.base,g))))
        if approve:
            self.review('plan')
        with self.flow.session() as (graph, _):
            self.cursor = self.flow._cursor(graph)
            self.plan = self.workspace.plan(self.cursor)
        self.environment = proposal_bytes(dict(schema_version=1, environment_ref='controlled-fixture',
            origin='http://127.0.0.1:40000',build_digest='sha256:'+'a'*64,status='proposed_not_authorized'))
        return reviews.assess_plan_review(self.workspace.reviews,self.workspace.baseline,self.plan.digest)

    def candidate(self):
        parent = self.design()
        self.c = build_candidate(self.plan,self.base,parent,self.environment)
        return self.c

    def submit(self, c=None):
        c = c or self.c
        return self.flow.propose_generation(self.write('package.json',json.loads(canonical_package_bytes(c))))

    def mutate(self, field, value):
        data = self.c.model_dump(mode='json')
        data['qualification'][field] = value
        return SelectedApiCandidateV1.model_validate(data)

    def test_complete_selected_package_is_pending_and_all_manual_rows_survive_restart(self):
        self.candidate()
        status = self.submit()
        self.assertEqual('package_review_required',status['stage'])
        self.assertEqual('pending',status['package_review']['raw_status'])
        self.assertFalse(status['package_review']['package_review_effective'])
        a = status['package_review']['artifact_assessment']
        self.assertEqual((3,2,1,2,2,0),(a['scenario_count'],a['mapped_scenario_count'],a['manual_hold_scenario_count'],
            a['total_criteria'],a['selected_criteria'],a['unselected_criteria']))
        self.assertEqual('disabled',status['execution'])
        review = self.review('package')
        self.assertTrue(review['package_review']['package_review_effective'])
        reopened = ProductWorkflow(ProductWorkspace(self.workspace.root))
        replay = reopened.resume()
        self.assertEqual(status['package_digest'],replay['package_digest'])
        self.assertTrue(replay['package_review']['package_review_effective'])
        self.assertFalse(list(self.workspace.root.rglob('*.ts')))

    def test_compile_command_requires_real_parent_review_and_does_not_register(self):
        self.design(approve=False)
        env = self.write('environment.json',json.loads(self.environment))
        output = self.root/'compiled.json'
        with self.assertRaises(ProductError) as error:
            self.flow.compile_api_package(env,str(output))
        self.assertEqual('PLAN_NOT_REVIEWED',error.exception.code)
        self.assertFalse(output.exists())
        self.review('plan')
        before = len(self.workspace.reviews.snapshot().subjects)
        result = self.flow.compile_api_package(env,str(output))
        self.assertEqual('deterministic_intent_compiler_v1',result['authorship'])
        self.assertEqual(before,len(self.workspace.reviews.snapshot().subjects))
        self.assertIsNone(self.flow.status().get('package_digest'))

    def test_compiler_preserves_assertions_and_never_adds_manual_automation(self):
        self.candidate()
        raw = decode_payload(next(p for p in self.c.payloads if p.path=='specs/ownership.spec.ts').content_base64)
        self.assertIn(b'expect(r0.status).toBe(201)',raw)
        self.assertIn(b'expect(r0.status).toBe(204)',raw)
        self.assertNotIn(b'test("manual_view"',raw)
        self.assertEqual(2,len(self.c.manifest.tests))
        for t in self.c.manifest.tests:
            for a in t.assertions:
                self.assertIn(b'expect(',raw[a.start_byte:a.end_byte])
        self.assertEqual(1,len(self.c.qualification.partitioned_edges))
        self.assertEqual(self.plan.digest,self.c.qualification.parent_plan_digest)

    def test_indexed_response_paths_are_compiled_without_changing_the_oracle(self):
        self.assertEqual('["errors", "article", 0]',response_path('errors.article[0]'))
        self.assertEqual('["article", "author", "username"]',response_path('article.author.username'))
        for value in ('errors.article[0]x','errors..article','errors[foo]','errors;throw 1'):
            with self.assertRaises(ArtifactError):
                response_path(value)

    def test_projection_cannot_hide_manual_row_or_silently_remove_cleanup_edge(self):
        self.candidate()
        for field,value in [('rows',[r.model_dump(mode='json') for r in self.c.qualification.rows if r.status=='api_mapped']),
                            ('partitioned_edges',[])]:
            changed = self.mutate(field,value)
            with self.assertRaises(ArtifactError):
                validate_references(changed,self.plan,self.base)

    def test_manual_substitution_and_false_denominator_are_denied(self):
        self.candidate()
        rows = [r.model_dump(mode='json') for r in self.c.qualification.rows]
        manual = next(r for r in rows if r['status']=='manual_hold')
        manual.update(status='api_mapped',fixture='api_instance',reason=None)
        for field,value in (('rows',rows), ('criterion_ids',[])):
            with self.assertRaises(ArtifactError):
                c = self.mutate(field,value)
                validate_references(c,self.plan,self.base)

    def test_old_m2_parsers_and_direct_untagged_intake_still_reject_selected_profile(self):
        self.candidate()
        with self.assertRaises(ArtifactError):
            parse_artifact_candidate(canonical_package_bytes(self.c))
        with self.assertRaises(ProductError) as error:
            self.workspace.submit_package(self.cursor,b'{}')
        self.assertEqual('SELECTED_DESIGN_M2_UNQUALIFIED',error.exception.code)

    def test_changed_parent_approval_cannot_inherit_package_approval(self):
        self.candidate();self.submit();self.review('package')
        self.review('plan')
        status = self.flow.status()['package_review']
        self.assertFalse(status['package_review_effective'])
        self.assertIn('PARENT_PLAN_APPROVAL_CHANGED',status['blockers'])
        with self.assertRaises(ReviewError) as error:
            self.review('package')
        self.assertEqual('STALE_AUTHORITY',error.exception.code)

    def test_parent_revocation_makes_existing_package_ineffective(self):
        self.candidate();self.submit();self.review('package')
        self.review('plan','revoke')
        status = self.flow.status()['package_review']
        self.assertEqual('approved',status['raw_status'])
        self.assertFalse(status['package_review_effective'])
        self.assertIn('PLAN_NOT_APPROVED',status['blockers'])

    def test_registration_rejects_pending_or_foreign_parent(self):
        self.candidate()
        package,_ = prepare_selected(self.workspace.baseline,self.workspace.reviews,canonical_package_bytes(self.c),self.plan)
        self.review('plan','revoke')
        with self.assertRaises(ReviewError) as error:
            reviews.register_package(self.workspace.reviews,self.workspace.baseline,canonical_package_bytes(package))
        self.assertEqual('PARENT_NOT_REVIEWED',error.exception.code)

    def test_initial_intake_rejects_missing_parent_review_without_changing_cursor(self):
        self.candidate()
        self.review('plan','revoke')
        with self.assertRaises(ArtifactError):
            prepare_selected(self.workspace.baseline,self.workspace.reviews,canonical_package_bytes(self.c),self.plan)
        self.assertIsNone(self.flow.status().get('package_digest'))

    def test_premature_cleanup_cycle_and_manual_resource_reuse_cannot_be_declared(self):
        self.candidate()
        rows = [r.model_dump(mode='json') for r in self.c.qualification.rows]
        cleanup = next(r for r in rows if r['status']=='api_mapped' and r['after'])
        for after in ([],[cleanup['scenario_id']]):
            changed = copy.deepcopy(rows)
            next(r for r in changed if r['scenario_id']==cleanup['scenario_id'])['after'] = after
            with self.assertRaises(ArtifactError):
                validate_references(self.mutate('rows',changed),self.plan,self.base)
        manual = next(r for r in rows if r['status']=='manual_hold')
        manual['fixture']='api_instance'
        with self.assertRaises(ArtifactError):
            validate_references(self.mutate('rows',rows),self.plan,self.base)

    def test_payload_oracle_rewrite_is_rejected_even_after_rehashing_all_declared_bytes(self):
        self.candidate()
        a = self.c.artifact.model_dump(mode='json')
        payload = next(p for p in a['payloads'] if p['path']=='specs/ownership.spec.ts')
        old = base64.b64decode(payload['content_base64'])
        changed = old.replace(b'toBe(201)',b'toBe(200)')
        self.assertNotEqual(old,changed)
        payload['content_base64'] = base64.b64encode(changed).decode()
        file = next(f for f in a['manifest']['files'] if f['path']==payload['path'])
        file.update(size_bytes=len(changed),digest=proposal_digest(changed))
        a.pop('digest')
        from app.artifact_contracts import ArtifactCandidateV1
        inner = ArtifactCandidateV1.model_validate(a)
        inner = ArtifactPackageV1.model_validate(dict(**inner.model_dump(mode='python'),digest=manifest_digest(inner.manifest)))
        c = self.c.model_copy(update={'artifact':inner})
        with self.assertRaises(ArtifactError) as error:
            validate_references(c,self.plan,self.base)
        self.assertEqual('INTEGRITY_ERROR',error.exception.code)

    def test_changed_fixture_environment_and_selection_are_bound_to_subject(self):
        self.candidate()
        first = selected_digest(self.c.qualification,self.c.artifact)
        for field in ('environment_proposal_digest','selection_digest','parent_plan_digest'):
            data = self.c.model_dump(mode='json')
            data['qualification'][field]='sha256:'+'f'*64
            with self.assertRaises(ArtifactError):
                c=SelectedApiCandidateV1.model_validate(data)
                validate_references(c,self.plan,self.base)
        changed = self.mutate('plan_approval_sequence',2)
        self.assertNotEqual(first,selected_digest(changed.qualification,changed.artifact))
        with self.assertRaises(ArtifactError):
            prepare_selected(self.workspace.baseline,self.workspace.reviews,canonical_package_bytes(changed),self.plan)

    def test_duplicate_keys_oversized_or_authority_claims_fail_closed(self):
        self.candidate()
        raw = canonical_package_bytes(self.c)
        with self.assertRaises(ArtifactError):
            parse_selected(raw.replace(b'"profile":',b'"profile":"selected_api_package_v1","profile":',1),frozen=False)
        for value in (True,1,'false'):
            with self.assertRaises(ArtifactError):
                self.mutate('execution_authorized',value)
        with self.assertRaises(ArtifactError):
            parse_selected(b' '* (8*1024*1024+1),frozen=False)

    def test_same_registration_replay_has_no_new_subject_or_decision(self):
        self.candidate();first=self.submit()
        before=self.workspace.reviews.snapshot().decisions
        subjects=len(self.workspace.reviews.snapshot().subjects)
        second=self.submit()
        self.assertEqual(first['package_digest'],second['package_digest'])
        self.assertEqual(before,self.workspace.reviews.snapshot().decisions)
        self.assertEqual(subjects,len(self.workspace.reviews.snapshot().subjects))

    def test_fresh_process_resume_preserves_pending_package(self):
        self.candidate();status=self.submit()
        script='from app.core.product_workflow import ProductWorkflow; from app.core.product_workspace import ProductWorkspace; import sys,json; s=ProductWorkflow(ProductWorkspace(sys.argv[1])).resume(); print(json.dumps({"package":s["package_digest"],"status":s["package_review"]["raw_status"],"execution":s["execution"]}))'
        child=subprocess.run([sys.executable,'-B','-c',script,str(self.workspace.root)],capture_output=True,text=True,timeout=30)
        self.assertEqual(0,child.returncode,child.stderr)
        self.assertEqual(dict(package=status['package_digest'],status='pending',execution='disabled'),json.loads(child.stdout))


if __name__=='__main__':
    unittest.main()
