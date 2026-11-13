"""Independent task-admission negatives; synthetic reviews, never actual effects."""
import copy,json,socket,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from app.adapters.context_sources import profile_inputs,application_documents
from app.core.context_engineering import assemble_context,manifest_digest
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.task_context import TaskContextService,source_set_digest
from app.core.model_routing import RoutedModelEffects,command_id
from app.task_context_contracts import ContextRequestV2,TaskContextBindingV1
from app.product_contracts import ProductError
from app.baseline_contracts import M0Error
from app.plan_contracts import PlanError
from context_support import request_for,uid
from test_model_effects import expiry
from test_model_routing import routing_policy
from model_effect_boundary_support import budget as qualification_budget
import test_context_workflow as workflow_tests

ROOT=Path(__file__).resolve().parents[1]


class TaskContextBindingTests(unittest.TestCase):
    write=workflow_tests.ContextWorkflowTests.write
    proposal=workflow_tests.ContextWorkflowTests.proposal
    grant=workflow_tests.ContextWorkflowTests.grant
    run_response=workflow_tests.ContextWorkflowTests.run_response

    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.count=0;self.calls=0;self.sent=[]

    def workspace_for(self,profiles=('realworld-article-v1',),keys=('create',),budget=16000,generic=False):
        drafts=[];selected=[];applications={}
        for profile,key in zip(profiles,keys):
            draft,cases=profile_inputs(profile);drafts.append(copy.deepcopy(draft))
            criterion=next(c['criterion_id'] for c in cases['cases'] if c['case_key']==key)
            applications[profile]=(criterion,);selected.append(criterion)
        draft=drafts[0]
        for more in drafts[1:]:
            for collection in ('sources','requirements','criteria'):draft[collection].extend(more[collection])
        draft['project_id']=str(uuid4())
        if generic:
            criterion=next(c for c in draft['criteria'] if c['criterion_id']==selected[0])
            criterion.update(action='Describe a proposed manual note workflow.',expected_outcome='The note design remains unexecuted until separately reviewed.',origin='human_authored',preconditions=[])
            req=next(r for r in draft['requirements'] if r['requirement_id']==criterion['requirement_id'])
            req.update(description='Synthetic requirements-only manual note design.',dependency_ids=[])
            draft['criteria']=[criterion];draft['requirements']=[req]
            if 'source_ids' in req:req['source_ids']=list(criterion['source_ids'])
            draft['sources']=[s for s in draft['sources'] if s['evidence_id'] in criterion['source_ids']]
            for s in draft['sources']:
                s.update(reference='fixture://manual-note-policy',excerpt='Only the reviewed note policy is needed; no application contracts or execution are requested.')
        source=proposal_bytes(dict(purpose='Public-input fixture copy; not actual application authority',
            policy='Only a manual note design; no application contracts or execution.' if generic else None))
        for s in draft['sources']:
            if s['kind']=='document':s['content_digest']=proposal_digest(source)
        self.count+=1
        self.workspace=ProductWorkspace.initialize(self.root/('project-'+str(self.count)),'Explicit temporary task reviewer',draft['project_id'])
        self.flow=ProductWorkflow(self.workspace);(self.root/'source.json').write_bytes(source)
        self.flow.import_requirements(str(self.root/'source.json'),self.write('baseline.json',draft))
        status=self.flow.status()
        self.flow.review('baseline',dict(schema_version=1,project_id=draft['project_id'],subject_digest=status['baseline_digest'],decision='approve',
            reason='Synthetic fixture M0 approval only',expected_sequence=status['baseline_review']['project_sequence'],request_id=str(uuid4())))
        self.snapshot=self.workspace.snapshot(self.flow.status()['baseline_digest'])
        self.template,_=request_for(self.snapshot,profiles[0],selected,budget)
        self.template=self.template.model_copy(update={'task_id':str(uuid4())})
        if len(profiles)>1 or generic:self.template=self.template.model_copy(update={'subject':self.template.subject.model_copy(update={'application_id':'explicit-task-scope'})})
        self.applications=applications;self.task=TaskContextService(self.workspace)
        return self.template

    def approve(self,*,source_free=None,build_digest=None):
        self.prepared=self.task.prepare(self.template,None if source_free else self.applications,source_free=source_free,build_digest=build_digest)
        self.reviewed=self.task.review(self.prepared['binding'],self.prepared['binding_digest'],str(uuid4()),self.prepared['baseline_project_sequence'],
            expiry(),'Explicit exact fixture task/source/disclosure review',self.workspace.reviews.local_context())
        self.req=ContextRequestV2.model_validate(self.reviewed['request']);self.docs=self.task.documents(self.req)
        return self.req

    def assemble(self,request=None,documents=None):
        return assemble_context(self.workspace.baseline,request or self.req,self.docs if documents is None else documents,workspace=self.workspace)

    def denied(self,code,call):
        with self.assertRaises(ProductError) as e:call()
        self.assertEqual(code,e.exception.code)

    def route(self):
        self.service=RoutedModelEffects.initialize(self.workspace,qualification_budget(),deployment=dict(schema_version=2,profile='routing_fixture_v1'))
        self.policy=routing_policy();self.policy.update(chain=['primary'],deployments=self.policy['deployments'][:1],max_attempts=1)
        self.policy['capabilities']['input_tokens']=self.req.models[0].input_tokens
        self.rid=str(uuid4())
        return self.flow.prepare_scenario_context(self.write('request.json',self.req),policy_path=self.write('policy.json',self.policy),route_id=self.rid)

    def test_correct_realworld_and_vikunja_bindings_preserve_original_oracles(self):
        for profile,key in [('realworld-article-v1','create'),('vikunja-task-v1','task')]:
            self.workspace_for((profile,),(key,));self.approve();m=self.assemble()
            self.assertEqual('ready',m.status);self.assertEqual(2,m.schema_version)
            self.assertEqual(self.req.task_binding_digest,m.task_binding_digest)
            expected={c.criterion_id:c.expected_outcome for c in self.snapshot.criteria if c.criterion_id in self.req.selected_criterion_ids}
            self.assertEqual(expected,{r['criterion_id']:r['expected_outcome'] for r in json.loads(m.model_visible_context)['approved_business']['criteria']})
            self.assertFalse(m.execution_authorized);self.assertFalse(m.approval_issued)
            self.assertEqual(proposal_bytes(m),proposal_bytes(self.assemble(documents=list(reversed(self.docs)))))

    def test_original_n01_fixture_is_rejected_without_a_task_review(self):
        before=json.loads((ROOT/'tests/fixtures/context/n01-before.json').read_text())
        self.assertEqual('ready',before['status']);self.assertEqual(['op_register'],before['selected_sources'])
        self.assertEqual([],before['required_sources']);self.assertTrue(before['oracle_unchanged'])
        self.workspace_for()
        wrong=self.template.model_copy(update=dict(subject=self.template.subject.model_copy(update={'application_id':'vikunja-task-v1'}),source_pins=(),exact_source_ids=(),required_source_ids=()))
        self.denied('CONTEXT_TASK_BINDING_REQUIRED',lambda:self.assemble(wrong,application_documents('vikunja-task-v1',wrong.subject)))
        self.denied('TASK_CRITERION_PROFILE_MISMATCH',lambda:self.task.prepare(wrong))
        self.assertFalse(list(self.workspace.root.glob('context-task-review-*')))

    def test_reviewed_realworld_task_cannot_switch_application_profile(self):
        self.workspace_for();self.approve()
        wrong=self.req.model_copy(update={'subject':self.req.subject.model_copy(update={'application_id':'vikunja-task-v1'})})
        self.denied('TASK_REQUEST_SCOPE_MISMATCH',lambda:self.assemble(wrong))

    def test_missing_required_inventory_cannot_be_reviewed_or_admitted(self):
        self.workspace_for();self.approve()
        wrong=self.req.model_copy(update={'required_source_ids':()})
        self.denied('TASK_REQUEST_SCOPE_MISMATCH',lambda:self.assemble(wrong))
        bad=TaskContextBindingV1.model_validate(self.prepared['binding'])
        bad=bad.model_copy(update={'request':bad.request.model_copy(update={'required_source_ids':()})})
        self.denied('TASK_SOURCE_SET_MISMATCH',lambda:self.task.review(bad,proposal_digest(proposal_bytes(bad)),str(uuid4()),1,expiry(),'Not a valid review',self.workspace.reviews.local_context()))

    def test_absent_mandatory_evidence_is_partial_and_cannot_seal_a_route(self):
        self.workspace_for();self.approve()
        docs=[d for d in self.docs if d.source_id!='op_login']
        m=self.assemble(documents=docs);self.assertEqual('partial',m.status)
        self.assertTrue(any('op_login' in x for x in m.unresolved))
        self.service=RoutedModelEffects.initialize(self.workspace,qualification_budget(),deployment=dict(schema_version=2,profile='routing_fixture_v1'))
        policy=routing_policy();policy.update(chain=['primary'],deployments=policy['deployments'][:1],max_attempts=1)
        self.denied('CONTEXT_NOT_READY',lambda:self.service.prepare_context_route(self._cursor(),policy,str(uuid4()),self.req,docs,self.service.operator_context()))

    def _cursor(self):
        with self.flow.session() as (graph,_):return self.flow._cursor(graph)

    def test_multi_application_task_namespaces_sources_and_uses_existing_m1_graph(self):
        self.workspace_for(('realworld-article-v1','vikunja-task-v1'),('create','task'),30000)
        self.approve();m=self.assemble();self.assertEqual('ready',m.status)
        sources={s.source_id for s in m.selected_spans}
        self.assertTrue(any(s.startswith('realworld-article-v1.') for s in sources))
        self.assertTrue(any(s.startswith('vikunja-task-v1.') for s in sources))
        self.route();self.grant();result,raw=self.run_response(self.proposal())
        self.assertEqual('plan_review_required',result['stage']);self.assertEqual(1,self.calls)
        self.assertFalse(result['plan_review']['plan_review_effective'])

    def test_revoked_and_expired_task_authority_deny_context_and_route(self):
        self.workspace_for();self.approve();self.route();self.grant()
        with patch('app.core.task_context.now',return_value=expiry(7200)):
            self.denied('TASK_AUTHORITY_EXPIRED_OR_CLOCK_UNSAFE',lambda:self.assemble())
        self.task.revoke(self.req,'Explicit fixture task revocation',self.workspace.reviews.local_context())
        self.denied('TASK_AUTHORITY_REVOKED',lambda:self.assemble())
        result,_=self.run_response(self.proposal())
        self.assertEqual('TASK_AUTHORITY_REVOKED',result['routing']['result']['outcome']);self.assertEqual(0,self.calls)

    def test_m0_reapproval_does_not_resurrect_stale_task_authority(self):
        self.workspace_for();self.approve()
        status=self.flow.status()
        command=dict(schema_version=1,project_id=self.snapshot.project_id,subject_digest=self.snapshot.digest,decision='revoke',
            reason='Explicit fixture decision',expected_sequence=status['baseline_review']['project_sequence'],request_id=str(uuid4()))
        self.flow.review('baseline',command)
        command.update(decision='approve',expected_sequence=self.flow.status()['baseline_review']['project_sequence'],request_id=str(uuid4()))
        with self.assertRaises(M0Error) as error:
            self.workspace.baseline.record_review(command,self.workspace.baseline.local_context(self.snapshot.project_id))
        self.assertEqual('INVALID_TRANSITION',error.exception.code)
        self.denied('TASK_BASELINE_NOT_ACTIVE',lambda:self.assemble())

    def test_wrong_revision_or_source_set_cannot_be_reviewed(self):
        self.workspace_for();prepared=self.task.prepare(self.template,self.applications)
        binding=TaskContextBindingV1.model_validate(prepared['binding'])
        for bad,code in [(binding.model_copy(update={'applications':(binding.applications[0].model_copy(update={'profile_revision':'obsolete'}),)}),'TASK_PROFILE_OR_GROUNDING_CHANGED'),
                         (binding.model_copy(update={'source_set_digest':proposal_digest(b'forged set')}),'TASK_SOURCE_SET_MISMATCH')]:
            self.denied(code,lambda:self.task.review(bad,proposal_digest(proposal_bytes(bad)),str(uuid4()),1,expiry(),'Invalid fixture binding',self.workspace.reviews.local_context()))

    def test_wrong_task_build_environment_actor_resource_and_criteria_deny(self):
        self.workspace_for();self.approve(build_digest=proposal_digest(b'fixture build'))
        cases=[{'task_id':str(uuid4())},{'build_digest':proposal_digest(b'other build')},
            {'subject':self.req.subject.model_copy(update={'environment_id':'other'})},
            {'subject':self.req.subject.model_copy(update={'tenant_id':'other'})},
            {'subject':self.req.subject.model_copy(update={'actor_ids':('unreviewed_actor',)})},
            {'subject':self.req.subject.model_copy(update={'resource_ids':('unreviewed_resource',)})},
            {'selected_criterion_ids':(str(uuid4()),)}]
        for change in cases:
            with self.subTest(change=tuple(change)):
                with self.assertRaises(ProductError):self.assemble(self.req.model_copy(update=change))
        bad=self.template.model_copy(update={'subject':self.template.subject.model_copy(update={'actor_ids':('unknown',)})})
        self.denied('TASK_IDENTITY_SCOPE_UNSUPPORTED',lambda:self.task.prepare(bad,self.applications))
        bad=self.template.model_copy(update={'subject':self.template.subject.model_copy(update={'resource_ids':('unknown',)})})
        self.denied('TASK_IDENTITY_SCOPE_UNSUPPORTED',lambda:self.task.prepare(bad,self.applications))
        for invalid in ([],{'realworld-article-v1':'not-a-criterion-list'},{42:self.template.selected_criterion_ids}):
            self.denied('TASK_APPLICATION_SCOPE_INVALID',lambda:self.task.prepare(self.template,invalid))

    def test_changed_or_extra_source_bytes_revision_and_classification_deny(self):
        self.workspace_for();self.approve()
        for update in ({'text':'modified source'},{'revision':'other'},{'classification':'runtime_secret'},
                       {'subject':self.docs[0].subject.model_copy(update={'actor_ids':('foreign',)})}):
            with self.subTest(update=tuple(update)):
                doc=self.docs[0].model_copy(update=update)
                self.denied('TASK_SOURCE_CONTENT_CHANGED',lambda:self.assemble(documents=[doc,*self.docs[1:]]))
        extra=self.docs[0].model_copy(update={'source_id':'unreviewed_fragment'})
        self.denied('TASK_SOURCE_CONTENT_CHANGED',lambda:self.assemble(documents=[*self.docs,extra]))

    def test_explicit_source_free_task_needs_reviewed_baseline_evidence(self):
        self.workspace_for(generic=True)
        evidence=next(c.source_ids for c in self.snapshot.criteria if c.criterion_id in self.template.selected_criterion_ids)
        self.denied('TASK_SOURCE_FREE_EVIDENCE_REQUIRED',lambda:self.task.prepare(self.template,source_free=dict(reason='Unwitnessed assertion',baseline_source_ids=[str(uuid4())])))
        self.approve(source_free=dict(reason='Only the approved manual note requirement is needed; no application sources or executable mechanics.',baseline_source_ids=evidence))
        m=self.assemble();self.assertEqual('ready',m.status);self.assertFalse(m.selected_spans)
        self.assertFalse(m.approval_issued);self.assertFalse(m.execution_authorized)

    def test_exact_review_sequence_digest_context_and_identity_are_required(self):
        self.workspace_for();prepared=self.task.prepare(self.template,self.applications)
        args=[prepared['binding'],prepared['binding_digest'],str(uuid4()),1,expiry(),'Explicit fixture review',self.workspace.reviews.local_context()]
        for index,value,code in [(1,proposal_digest(b'wrong'),'TASK_REVIEW_DIGEST_MISMATCH'),(3,0,'TASK_REVIEW_SEQUENCE_STALE'),
                                 (4,expiry(172800),'TASK_REVIEW_EXPIRY_INVALID'),(6,None,'TASK_LOCAL_OPERATOR_REQUIRED')]:
            altered=list(args);altered[index]=value
            self.denied(code,lambda:self.task.review(*altered))
        self.assertFalse(list(self.workspace.root.glob('context-task-review-*')))

    def test_tampered_review_and_sealed_context_deny_before_dispatch(self):
        self.workspace_for();self.approve();prepared=self.route();self.grant()
        path=self.task._path(self.req.task_id);raw=path.read_bytes();path.write_bytes(raw+b' ')
        self.denied('TASK_REVIEW_INTEGRITY_ERROR',lambda:self.assemble());path.write_bytes(raw)
        digest=prepared['route']['context_bundle_digest'];path=self.workspace.path(digest[7:]+'.json');path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(ProductError):self.run_response(self.proposal())
        self.assertEqual(0,self.calls)

    def test_changed_registered_profile_is_revalidated_before_dispatch(self):
        self.workspace_for();self.approve();self.route();self.grant()
        from app.adapters import context_sources
        original=context_sources.load_profile
        with patch.object(context_sources,'load_profile',side_effect=lambda key:original(key).model_copy(update={'revision':'new-pinned-revision'})):
            result,_=self.run_response(self.proposal())
        self.assertEqual('TASK_PROFILE_OR_GROUNDING_CHANGED',result['routing']['result']['outcome'])
        self.assertEqual(0,self.calls)

    def test_revocation_during_retrieval_is_rechecked_before_sealing(self):
        self.workspace_for();self.approve()
        from app.core import context_engineering
        original=context_engineering._retrieve_context_v1
        def revoke_after_retrieval(*args,**kwargs):
            result=original(*args,**kwargs)
            self.task.revoke(self.req,'Fixture revocation at seal boundary',self.workspace.reviews.local_context())
            return result
        with patch.object(context_engineering,'_retrieve_context_v1',side_effect=revoke_after_retrieval):
            self.denied('TASK_AUTHORITY_REVOKED',lambda:self.assemble())

    def test_expiry_during_wire_packing_denies_route_publication(self):
        self.workspace_for();self.approve()
        original=RoutedModelEffects._prepare_route
        def expire_at_publication(service,*args,**kwargs):
            with patch('app.core.task_context.now',return_value=expiry(7200)):
                return original(service,*args,**kwargs)
        with patch.object(RoutedModelEffects,'_prepare_route',new=expire_at_publication):
            self.denied('TASK_AUTHORITY_EXPIRED_OR_CLOCK_UNSAFE',self.route)
        self.denied('ROUTE_REQUIRED',lambda:self.service.route(self.rid))
        self.assertEqual(0,self.calls)

    def test_terminal_replay_after_revocation_has_zero_new_sends_and_preserves_hold(self):
        self.workspace_for();self.approve();self.route();self.grant();result,raw=self.run_response(self.proposal())
        self.task.revoke(self.req,'No additional generation allowed',self.workspace.reviews.local_context())
        with patch.object(socket.socket,'connect',side_effect=AssertionError('NO_NETWORK')):
            replay=self.service.run_route(self.rid,{}, {},self.service.operator_context())
        self.assertEqual(1,self.calls);self.assertEqual(result['routing']['result'],replay['result'])
        self.assertEqual(10000,replay['attempts'][0]['state']['held']['cost_microunits'])
        self.assertEqual(raw,self.workspace.get(replay['attempts'][0]['state']['usage']['response_digest']))

    def test_witness_seam_is_exact_non_authorizing_and_revocation_sensitive(self):
        self.workspace_for();self.approve();m=self.assemble()
        witnesses=self.task.witnesses(m);self.assertTrue(witnesses)
        self.assertTrue(all(w.task_binding_digest==self.req.task_binding_digest and w.manifest_digest==manifest_digest(m) for w in witnesses))
        self.assertEqual(proposal_bytes(m),self.workspace.get(witnesses[0].manifest_digest))
        self.assertEqual(witnesses[0],self.task.verify_witness(witnesses[0]))
        self.denied('TASK_WITNESS_MISMATCH',lambda:self.task.verify_witness(witnesses[0].model_copy(update={'source_id':'unwitnessed'})))
        self.task.revoke(self.req,'Fixture revocation',self.workspace.reviews.local_context())
        self.denied('TASK_AUTHORITY_REVOKED',lambda:self.task.witnesses(m))

    def test_v2_does_not_accept_wrong_versions_or_unknown_fields(self):
        self.workspace_for();self.approve()
        for change in ({'schema_version':1},{'schema_version':2.0},{'unreviewed_override':True}):
            data=self.req.model_dump(mode='json');data.update(change)
            with self.assertRaises(PlanError):ContextRequestV2.model_validate(data)

    def test_cli_prepare_review_restart_assembly_and_revocation(self):
        self.workspace_for()
        template=self.write('template.json',self.template);selections=self.write('applications.json',self.applications)
        binding=self.root/'binding.json';request=self.root/'bound-request.json';manifest=self.root/'manifest.json'
        def cli(*args):
            p=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(self.workspace.root),*args],cwd=ROOT,capture_output=True,text=True,timeout=40)
            self.assertEqual(0,p.returncode,p.stderr+p.stdout)
            return json.loads(p.stdout)
        prepared=cli('prepare-context-task','--request',template,'--applications',selections,'--output',str(binding))
        cli('review-context-task','--binding',str(binding),'--expected-digest',prepared['binding_digest'],'--review-id',str(uuid4()),
            '--expected-m0-sequence',str(prepared['baseline_project_sequence']),'--expires-at',expiry(),
            '--reason','Explicit temporary CLI fixture review','--output',str(request))
        self.req=ContextRequestV2.model_validate(json.loads(request.read_text()));self.docs=self.task.documents(self.req)
        cli('assemble-scenario-context','--request',str(request),'--output',str(manifest))
        self.assertEqual(proposal_bytes(self.assemble()),proposal_bytes(json.loads(manifest.read_text())))
        cli('revoke-context-task','--request',str(request),'--reason','Explicit fixture revocation')
        self.denied('TASK_AUTHORITY_REVOKED',lambda:self.assemble())
        self.assertEqual(0,self.calls)
