"""Controlled configuration checks, never genuine AI output or execution authority."""
import copy,json,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app.core.baseline_review import freeze_baseline,validate_draft
from app.core.generation_proposal import proposal_bytes
from app.core.dependency_planning import candidate
from app.core.intent_dependencies import compile_intent_dependencies
from app.selected_plan_contracts import parse_plan_draft
from app.core.selected_api_compiler import build_candidate
from app.adapters.application_profiles import load_profile
from app.core.application_adapters import profile_digest
from app.application_adapter_contracts import ApplicationProfileV1
from app.generation_contracts import GenerationError
from app.artifact_contracts import ArtifactError

ROOT=Path(__file__).resolve().parents[1]
CONFIG=ROOT/'examples/applications/pocketbase-users-v1'


def configured_fixture():
    baseline=freeze_baseline(validate_draft((CONFIG/'baseline.draft.json').read_bytes()))
    binding=json.loads((CONFIG/'intent-grounding.json').read_bytes());g=binding['grounding']
    criteria={c.criterion_id:c for c in baseline.criteria}
    intent=dict(schema_version=1,scenarios=[dict(criterion_id=o['criterion_id'],requirement_id=criteria[o['criterion_id']].requirement_id,
        scenario_key=o['key'],purpose='Controlled offline '+o['key'],test_type='negative' if 'denied' in o['key'] else 'positive',
        evidence='api',preconditions=['Synthetic configuration fixture; not AI output'],after=[],
        actions=[dict(request=r['key'],oracle=r['key']) for expected in o['sequence']
            for r in g['oracle_bindings'] if all(r[k]==expected[k] for k in ('operation','actor','resource_owner','status','checks')) and r['criterion_id']==o['criterion_id']],manual=[])
        for o in g['obligations']])
    return baseline,binding,intent


class ProfileOnboarding(unittest.TestCase):
    def setUp(self):self.base,self.binding,self.intent=configured_fixture()

    def test_observation_identity_and_session_lifetimes_are_mechanical_edges(self):
        _,trace=compile_intent_dependencies(self.intent,self.base,self.binding['grounding'])
        edges=trace['inferred_dependencies']
        self.assertIn('register_a',edges['login_a']);self.assertIn('register_b',edges['login_b'])
        self.assertIn('denied_update_preserves_account',edges['cleanup_a'])
        self.assertIn('denied_update_preserves_account',edges['cleanup_b'])
        self.assertEqual([],self.intent['scenarios'][0]['after'])

    def test_missing_observation_or_swapped_actor_is_rejected(self):
        for change in ['observation','actor']:
            value=copy.deepcopy(self.intent);row=next(s for s in value['scenarios'] if s['scenario_key']=='denied_update_preserves_account')
            if change=='observation':row['actions'].pop()
            else:row['actions'][0]={'request':'owner_reread','oracle':'deny_rename'}
            with self.subTest(change=change),self.assertRaises(GenerationError):candidate(value,self.base,self.binding)

    def test_unregistered_config_path_and_source_tamper_are_denied(self):
        for key in ['../pocketbase-users-v1','C:/foreign','unknown-profile']:
            with self.subTest(key=key),self.assertRaises(Exception):load_profile(key)
        profile=load_profile('pocketbase-users-v1')
        self.assertEqual('Bearer',profile.authorization_scheme)

    def test_profile_environment_compiles_without_named_adapter(self):
        raw,_=candidate(self.intent,self.base,self.binding);plan=parse_plan_draft(raw)
        # Build_candidate needs a frozen plan; the offline parent is a controlled fixture.
        from app.selected_plan_contracts import SelectedPlanV1
        from app.plan_contracts import plan_digest
        plan=SelectedPlanV1.model_validate(dict(**plan.model_dump(mode='python'),digest=plan_digest(plan)))
        profile=load_profile('pocketbase-users-v1')
        env=dict(schema_version=3,environment_ref='controlled-fixture',origin='http://api-target:8090',
            build_digest='sha256:'+'a'*64,status='proposed_not_authorized',application_profile_id=profile.profile_id,
            application_profile_digest=profile_digest(profile))
        review=SimpleNamespace(plan_review_effective=True,baseline_approval_sequence=1,plan_approval_sequence=1)
        package=build_candidate(plan,self.base,review,proposal_bytes(env))
        self.assertEqual(7,len(package.manifest.tests))
        env['application_profile_digest']='sha256:'+'b'*64
        with self.assertRaises(ArtifactError):build_candidate(plan,self.base,review,proposal_bytes(env))

    def test_configured_context_binds_exact_source_actor_resource_and_obligations(self):
        from app.context_contracts import ContextRequestV1
        from app.adapters.context_sources import task_source_plan
        from app.core.context_engineering import sensitive_content
        from uuid import uuid4
        request=ContextRequestV1.model_validate(dict(schema_version=1,task_id=str(uuid4()),task_type='scenario_generation',
            subject=dict(project_id=self.base.project_id,application_id='pocketbase-users-v1',environment_id='fixture',tenant_id='fixture',actor_ids=['a','b'],resource_ids=['a_record','b_record']),
            baseline_digest=self.base.digest,selected_criterion_ids=[c.criterion_id for c in self.base.criteria],source_pins=[],exact_source_ids=[],required_source_ids=[],verified_evidence_digests=[],
            allowed_data_classes=['public_synthetic'],as_of='2026-11-16T15:00:00.000000Z',max_age_seconds=86400,chunk_bytes=4096,
            models=[dict(provider_id='fixture',model_id='fixture',deployment_id='fixture',context_tokens=16000,input_tokens=14000,output_tokens=1000,framing_reserve=32)]))
        apps,rows,docs=task_source_plan(self.base,request,{'pocketbase-users-v1':request.selected_criterion_ids})
        self.assertEqual(4,len(rows));self.assertEqual(1,len(docs));self.assertFalse(sensitive_content(docs[0]))
        changed=request.model_copy(update={'subject':request.subject.model_copy(update={'actor_ids':['a','c']})})
        with self.assertRaises(Exception):task_source_plan(self.base,changed,{'pocketbase-users-v1':request.selected_criterion_ids})
