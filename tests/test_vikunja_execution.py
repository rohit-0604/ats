"""Offline authority, scalar, no-resend and synthetic M3 integration checks."""
import copy,json,tempfile,unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from app.baseline_contracts import BaselineSnapshotV1,canonical_bytes
from app.selected_plan_contracts import parse_plan
from app.plan_contracts import canonical_plan_bytes
from app.core.selected_api_compiler import build_candidate
from app.selected_artifact_contracts import SelectedApiPackageV1,selected_digest,canonical_package_bytes
from app.core.scenario_intent import resolve_design_evidence
from app.core.generation_proposal import proposal_bytes
from app.core.application_adapters import profile_digest
from app.adapters.application_profiles import load_profile
from app.adapters.vikunja_execution import VikunjaExecution,_VikunjaRun
from app.adapters.vikunja_runtime import TARGET_IMAGE
from app.core.selected_api_results import reconcile_selected_api
from app.core.scenario_design import DesignStepV1
from app.product_contracts import ProductError

ROOT=Path(__file__).resolve().parents[1]


class VikunjaExecutionChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=BaselineSnapshotV1.model_validate_json((ROOT/'examples/applications/vikunja/baseline.reviewed.json').read_bytes())
        cls.plan=parse_plan((ROOT/'examples/applications/vikunja/m1-plan.reviewed.json').read_bytes())
        environment=dict(schema_version=2,environment_ref='disposable-vikunja-v0246',origin='http://vikunja-api:3456',build_digest=TARGET_IMAGE,status='proposed_not_authorized',application_profile_id='vikunja-task-v1',application_profile_digest=profile_digest(load_profile('vikunja-task-v1')))
        review=SimpleNamespace(plan_review_effective=True,baseline_approval_sequence=1,plan_approval_sequence=1)
        c=build_candidate(cls.plan,cls.base,review,proposal_bytes(environment));cls.package=SelectedApiPackageV1.model_validate(dict(**c.model_dump(mode='python'),digest=selected_digest(c.qualification,c.artifact)))
        assert cls.package.digest=='sha256:57a9d6524b47364d0296ee432c8523801b1f8ed7f00e4f8019a2341ecbd11093'
        cls.evidence=resolve_design_evidence(cls.plan.design,cls.base)

    def receipt(self):
        ids={s.scenario_key:s.scenario_id for s in self.plan.scenarios};rows={s.scenario_key:s for s in self.evidence.proposal.scenarios};pending=set(rows);order=[]
        while pending:
            ready=sorted(k for k in pending if not set(rows[k].after)&pending);order+=ready;pending.difference_update(ready)
        calls=[dict(ordinal=i+1,scenario_id=None,checks=[]) for i in range(2)]
        for key in order:
            for step in rows[key].steps:calls.append(dict(ordinal=len(calls)+1,scenario_id=ids[key],checks=[dict(passed=True)]))
        dataset=dict(integrity='ok',table_counts={'users':2,'projects':2,'tasks':0},ids={'projects':[1,2],'tasks':[]})
        return dict(source='owned_vikunja_worker',run_id=str(uuid4()),attempt_id=str(uuid4()),baseline_digest=self.base.digest,plan_digest=self.plan.digest,selection_digest=self.package.qualification.selection_digest,package_digest=self.package.digest,termination=dict(status='completed',exit_code=0),environment={'profile':'owned-vikunja-api-worker-v2'},calls=calls,attempted_requests=14,uncertain_requests=[],initial_dataset=dataset,final_dataset=copy.deepcopy(dataset),dataset_quality='quiescent_after_runner_report')

    def reconcile(self,receipt):
        return reconcile_selected_api(canonical_bytes(self.base),canonical_plan_bytes(self.plan),canonical_package_bytes(self.package),(ROOT/'tests/fixtures/results/vikunja-api-synthetic-good.json').read_bytes(),receipt)

    def test_synthetic_native_ids_reconcile_all_five_criteria_without_realworld_tables(self):
        result=self.reconcile(self.receipt());self.assertTrue(result['evidence_eligible']);self.assertEqual(6,len(result['tests']));self.assertTrue(all(c['status']=='passed' for c in result['criteria']))
        self.assertFalse(result['execution_authorized'])

    def test_missing_host_check_uncertainty_or_changed_inbox_ids_prevents_pass_credit(self):
        for field in ('calls','uncertain','ids'):
            r=self.receipt()
            if field=='calls':r['calls'][8]['checks']=[]
            elif field=='uncertain':r['uncertain_requests']=[9]
            else:r['final_dataset']['ids']['projects']=[1,3]
            result=self.reconcile(r)
            with self.subTest(field=field):self.assertFalse(result['evidence_eligible']);self.assertFalse(any(c['status']=='passed' for c in result['criteria']))

    def test_actor_and_integer_resource_are_checked_before_any_private_pipe(self):
        run=object.__new__(_VikunjaRun);run.calls=[{},{}];run.steps=[SimpleNamespace(operation='read_task',session='a_session',resource='task_id',payload={},actor='a')];run.ops={'read_task':SimpleNamespace(method='GET',route='/api/v1/tasks/{resource}')};run.captures={'task_id':52,'a_session':'private_a','b_session':'private_b'};run.values={}
        with patch.object(run,'send',side_effect=AssertionError('NO_SEND')) as send:
            for request in [dict(kind='request',id=1,method='GET',path='/api/v1/tasks/52',authorization='Bearer private_b',body={}),dict(kind='request',id=1,method='DELETE',path='/api/v1/tasks/52',authorization='Bearer private_a',body={})]:
                with self.assertRaises(ProductError):run.handle(request)
            run.captures['task_id']='52'
            with self.assertRaises(ProductError):run.handle(dict(kind='request',id=1))
            self.assertEqual(0,send.call_count)

    def test_boolean_resource_response_is_not_an_integer_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=object.__new__(_VikunjaRun);run.s=SimpleNamespace(workspace=SimpleNamespace(baseline=None,reviews=None));run.check=lambda:None;run.p=SimpleNamespace(seconds=240);run.started=__import__('time').monotonic();run.dir=Path(tmp);run.dispatches=2;run.calls=[];run.secrets=[];run.captures={};run.values={};run.blocked=False;run.step_owners=['fixture'];run.container_ids={'anchor':'fixture'};run.save=lambda *args:None
            step=DesignStepV1(operation='create_project',actor='a',session='a_session',resource=None,payload={},status=201,checks=[dict(path='id',operator='positive_integer',value=None)],saves={'project_id':'id'})
            response=proposal_bytes(dict(status=201,body='{"id":true}'))
            with patch('app.adapters.vikunja_execution.authority_guards',return_value=nullcontext()),patch('app.adapters.vikunja_execution.docker',return_value=response):run.send(dict(method='PUT',path='/api/v1/projects'),step)
            self.assertTrue(run.blocked);self.assertEqual({},run.captures)

    def test_consumed_claim_never_redispatches(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);rid=str(uuid4());(root/('api-claim-'+rid+'.json')).write_text('{}');service=VikunjaExecution(SimpleNamespace(path=lambda n:root/n));service.packet=lambda d:SimpleNamespace(run_id=rid)
            with patch('app.adapters.vikunja_execution.docker',side_effect=AssertionError('NO_DOCKER')) as docker:
                with self.assertRaises(ProductError):service.execute('fixture')
                self.assertEqual(0,docker.call_count)

    def test_preexisting_resource_is_never_adopted_or_stopped(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=object.__new__(_VikunjaRun);run.p=SimpleNamespace(initializer_name='fixture-init',anchor_name='fixture-anchor',target_name='fixture-target',worker_name='fixture-worker',run_id=str(uuid4()),attempt_id=str(uuid4()),baseline_digest='fixture',plan_digest='fixture',selection_digest='fixture',package_digest='fixture',profile='owned-vikunja-api-worker-v2',model_dump=lambda **k:{});run.digest='fixture';run.started=__import__('time').monotonic();run.s=SimpleNamespace(_path=lambda n:Path(tmp)/n);run.calls=[];run.dispatches=0;run.container_ids={};run.created_roles=set();run.worker=None;run.stats=[];run.secrets=[];run.dir=Path(tmp);run.save=lambda *args:None
            with patch('app.adapters.vikunja_execution.docker',return_value=b'[]') as docker:result=run.run()
            self.assertEqual('API_RESOURCE_ALREADY_EXISTS',result['failure']);self.assertEqual(1,docker.call_count);self.assertEqual(['container','inspect','fixture-init'],docker.call_args.args[0])

    def test_dispatch_is_static_and_a_selected_adapter_cannot_issue_authority(self):
        from app.core.api_execution import for_package,for_packet
        from app.core.generation_proposal import proposal_digest
        service=for_package(SimpleNamespace(),self.package);self.assertIsInstance(service,VikunjaExecution)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);workspace=SimpleNamespace(path=lambda n:root/n)
            raw=proposal_bytes({'profile':'unregistered-plugin'});digest=proposal_digest(raw);(root/('api-packet-'+digest[7:]+'.json')).write_bytes(raw)
            with patch('app.adapters.vikunja_execution.docker',side_effect=AssertionError('NO_DOCKER')) as docker:
                with self.assertRaises(ProductError):for_packet(workspace,digest)
                with self.assertRaises(ProductError):for_packet(workspace,'../../other')
                self.assertEqual(0,docker.call_count)

    def test_additive_packet_version_and_names_do_not_weaken_legacy_v1(self):
        from app.vikunja_execution_contracts import VikunjaExecutionPacketV2
        from app.api_execution_contracts import APIExecutionPacketV1
        from app.plan_contracts import PlanError
        old=json.loads((ROOT/'docs/realworld/api-execution-20261110/operation.proposed.json').read_bytes())['packet']
        data=dict(old,schema_version=2,profile='owned-vikunja-api-worker-v2',origin='http://vikunja-api:3456',transport='private-pid-network-anchor-loopback-v1',request_ceiling=14,functional_requests=12,target_image_digest=TARGET_IMAGE,host_assets_digest='sha256:'+'a'*64,
            mutations=['register_a','register_b','login_a','login_b','create_project','create_task','deny_b_rename','owner_delete_task','owner_delete_project'])
        prefix='ats-vik-'+data['run_id'][:12]
        for role in ('initializer','anchor','target','worker'):data[role+'_name']=prefix+'-'+role
        data['data_volume']=prefix+'-data'
        self.assertEqual(2,VikunjaExecutionPacketV2.model_validate(data).schema_version)
        with self.assertRaises(PlanError):APIExecutionPacketV1.model_validate(data)
        for key,value in [('schema_version',True),('worker_name','foreign'),('request_ceiling',15)]:
            with self.subTest(key=key),self.assertRaises((PlanError,ProductError)):VikunjaExecutionPacketV2.model_validate(dict(data,**{key:value}))

    def test_initializer_canonical_capability_and_desktop_mount_map_are_exact(self):
        from app.adapters.vikunja_execution import SCRIPTS
        from app.adapters.vikunja_runtime import WORKER_IMAGE
        run=object.__new__(_VikunjaRun);run.p=SimpleNamespace(initializer_name='fixture-init',run_id='fixture-run',data_volume='fixture-data');run.container_ids={'initializer':'fixture-id'}
        source=str((SCRIPTS/'provision.mjs').resolve()).replace('\\','/');mapped='/run/desktop/mnt/host/'+source[0].lower()+source[2:]
        host=dict(NetworkMode='none',PidMode='',ReadonlyRootfs=True,Privileged=False,Memory=1073741824,MemorySwap=1073741824,PidsLimit=128,NanoCpus=1000000000,CapDrop=['ALL'],CapAdd=['CAP_CHOWN'],SecurityOpt=['no-new-privileges'],LogConfig={'Type':'none'},PortBindings={},PublishAllPorts=False,Mounts=[dict(Type='bind',Target='/opt/provision.mjs',Source=mapped,ReadOnly=True)])
        host['Mounts'].append(dict(Type='volume',Source='fixture-data',Target='/data',VolumeOptions={'NoCopy':True}))
        value=dict(Id='fixture-id',Image=WORKER_IMAGE,Name='/fixture-init',Config=dict(Labels={'ats.run':'fixture-run'},User='0:0',Entrypoint=['/usr/local/bin/node'],Cmd=['/opt/provision.mjs']),HostConfig=host,NetworkSettings={'Ports':{}},State={'Running':False,'ExitCode':0},Mounts=[dict(Type='volume',Destination='/data',Name='fixture-data',RW=True),dict(Type='bind',Destination='/opt/provision.mjs',RW=False)])
        with patch('app.adapters.vikunja_execution.docker',return_value=proposal_bytes([value])):self.assertEqual(['CHOWN'],run.inspect('fixture-id')['capabilities'])
        for change in ('capability','source','writable','copy'):
            bad=copy.deepcopy(value)
            if change=='capability':bad['HostConfig']['CapAdd'].append('CAP_SYS_ADMIN')
            elif change=='source':bad['HostConfig']['Mounts'][0]['Source']+='.foreign'
            elif change=='writable':bad['HostConfig']['Mounts'][0]['ReadOnly']=False
            else:bad['HostConfig']['Mounts'][1]['VolumeOptions']['NoCopy']=False
            with self.subTest(change=change),patch('app.adapters.vikunja_execution.docker',return_value=proposal_bytes([bad])),self.assertRaises(ProductError):run.inspect('fixture-id')
