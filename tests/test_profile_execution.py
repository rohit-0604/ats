"""Offline denials for configured execution; no containers, targets or provider calls."""
import copy,json,tempfile,time,unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from app.profile_execution_contracts import ProfileTargetV1,ProfileExecutionPacketV3
from app.core.profile_api_execution import ProfileAPIExecution,_ProfileRun,IMAGE
from app.core.profile_api_runtime import target_for,verify_worker_record
from app.core.selected_api_results import profile_host_issues
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.scenario_design import DesignStepV1
from app.product_contracts import ProductError


def packet():
    profile,target=target_for('pocketbase-users-v1');rid=str(uuid4());prefix='ats-profile-'+rid[:12]
    return ProfileExecutionPacketV3(schema_version=3,profile='owned-profile-api-worker-v3',project_id=str(uuid4()),run_id=rid,attempt_id=str(uuid4()),fixture_id=str(uuid4()),
        baseline_digest='sha256:'+'a'*64,plan_digest='sha256:'+'b'*64,selection_digest='sha256:'+'c'*64,package_digest='sha256:'+'d'*64,
        m0_project_sequence=1,m0_approval_sequence=1,m1_approval_sequence=1,m2_approval_sequence=2,image_digest=IMAGE,target_name=prefix+'-target',worker_name=prefix+'-worker',initializer_name=prefix+'-initializer',data_volume=prefix+'-data',runtime_volume=prefix+'-runtime',origin='http://api-target:8090',runtime_digest='sha256:'+'e'*64,assets_digest='sha256:'+'f'*64,qualification_digest='sha256:'+'1'*64,target_configuration_digest=proposal_digest(proposal_bytes(target)),program_digest='sha256:'+'2'*64,application_profile_id=profile.profile_id,application_profile_digest=target.application_profile_digest,request_ceiling=8,setup_requests=0,functional_requests=8,seconds=240,cpu_per_container=1,memory_per_container=1073741824,pids_per_container=128,no_retry=True,preserve_volumes=True,synthetic_identities_only=True,dependency_layout='local_archive')


class ProfileExecutionDenials(unittest.TestCase):
    def test_qualification_source_hash_format_admits_exact_bytes_and_rejects_changes(self):
        import hashlib,importlib.util
        script=Path(__file__).resolve().parents[1]/'scripts/qualify_profile_api.py'
        spec=importlib.util.spec_from_file_location('profile_sources_test',script);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'reviewed.py';path.write_bytes(b'controlled source')
            packet={'source_hashes':{'reviewed.py':hashlib.sha256(path.read_bytes()).hexdigest()}}
            with patch.object(module,'ROOT',root),patch.object(module,'docker',side_effect=AssertionError('NO_DOCKER')) as calls:
                module.verify_reviewed_sources(packet)
                path.write_bytes(b'changed source')
                with self.assertRaises(ProductError):module.verify_reviewed_sources(packet)
                self.assertEqual(0,calls.call_count)

    def test_qualification_requires_actual_exact_packet_approval_before_docker(self):
        import importlib.util
        script=Path(__file__).resolve().parents[1]/'scripts/qualify_profile_api.py'
        spec=importlib.util.spec_from_file_location('profile_qualification_test',script);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'packet.json';a=Path(tmp)/'approval.json';p.write_text('{}');a.write_text('{}')
            with patch.object(module,'docker',side_effect=AssertionError('NO_DOCKER')) as calls:
                with self.assertRaises(ProductError):module.run(p,a)
                self.assertEqual(0,calls.call_count)

    def test_archive_cannot_replace_verified_dependencies_or_contain_links(self):
        import hashlib,io,tarfile
        from app.core.profile_api_runtime import ROOT,verify_runtime,digest_file
        _,original=target_for('pocketbase-users-v1')
        with tempfile.TemporaryDirectory(dir=ROOT/'artifacts',prefix='profile-unit-') as tmp:
            root=Path(tmp);assets=root/'assets';assets.mkdir();(assets/'package').mkdir();deps=root/'node_modules';deps.mkdir();(deps/'module.js').write_bytes(b'original')
            program=root/'target';program.write_bytes(b'controlled fixture; never executable')
            target=ProfileTargetV1.model_validate(dict(original.model_dump(mode='json'),program_path=program.relative_to(ROOT).as_posix()))
            package=SimpleNamespace(digest='sha256:'+'a'*64,payloads=[])
            for kind in ['good','changed_bytes','symlink']:
                with tarfile.open(assets/'runtime.tar','w') as archive:
                    member=tarfile.TarInfo('module.js');member.uid=0;member.mode=0o444
                    raw=b'changed' if kind=='changed_bytes' else b'original'
                    if kind=='symlink':member.type=tarfile.SYMTYPE;member.linkname='/host/secret';archive.addfile(member)
                    else:member.size=len(raw);archive.addfile(member,io.BytesIO(raw))
                manifest=dict(package_digest=package.digest,application_profile_id=target.application_profile_id,target_configuration_digest=proposal_digest(proposal_bytes(target)),program_digest=digest_file(program),dependency_source=deps.relative_to(ROOT).as_posix(),dependency_files={'module.js':digest_file(deps/'module.js')},files={'runtime.tar':digest_file(assets/'runtime.tar')})
                (assets/'runtime-manifest.json').write_bytes(proposal_bytes(manifest))
                with patch('app.core.profile_api_runtime.target_for',return_value=(None,target)):
                    if kind=='good':self.assertEqual(manifest,verify_runtime(assets,package))
                    else:
                        with self.subTest(kind=kind),self.assertRaises(ProductError):verify_runtime(assets,package)

    def test_packet_names_scope_identity_and_literal_controls_cannot_be_extended(self):
        good=packet().model_dump(mode='json')
        for field,value in [('worker_name','foreign'),('runtime_volume','foreign'),('no_retry',False),('request_ceiling',9),('origin','http://outside:8090'),('image_digest','sha256:'+'0'*64)]:
            raw=dict(good);raw[field]=value
            with self.subTest(field=field),self.assertRaises(Exception):ProfileExecutionPacketV3.model_validate(raw)

    def test_target_configuration_rejects_foreign_download_paths_and_sql_identifiers(self):
        _,target=target_for('pocketbase-users-v1');good=target.model_dump(mode='json')
        for field,value in [('archive_url','https://foreign.invalid/app.zip'),('program_path','../secret'),('database','../secret.db'),('archive_member','../app')]:
            raw=copy.deepcopy(good);raw[field]=value
            with self.subTest(field=field),self.assertRaises(Exception):ProfileTargetV1.model_validate(raw)
        raw=copy.deepcopy(good);raw['tables'][0]['name']='users; DROP TABLE users'
        with self.assertRaises(Exception):ProfileTargetV1.model_validate(raw)

    def test_consumed_claim_denies_before_any_container_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=packet();(root/('api-claim-'+p.run_id+'.json')).write_text('{}')
            service=ProfileAPIExecution(SimpleNamespace(path=lambda name:root/name));service.packet=lambda d:p
            with patch('app.core.profile_api_execution.docker',side_effect=AssertionError('NO_DOCKER')) as mock:
                with self.assertRaises(ProductError) as error:service.execute('controlled')
                self.assertEqual('API_RUN_UNCERTAIN_NO_RESEND',error.exception.code);self.assertEqual(0,mock.call_count)

    def test_actor_resource_and_extra_protocol_fields_deny_before_send(self):
        run=object.__new__(_ProfileRun);run.calls=[]
        run.steps=[SimpleNamespace(operation='read',actor='a',session='a_session',resource='a_record',payload={})]
        run.ops={'read':SimpleNamespace(method='GET',route='/api/collections/users/records/{resource}')};run.profile=SimpleNamespace(authorization_scheme='Bearer')
        run.captures={'a_record':'record_a','a_session':'private_a','b_session':'private_b'};run.values={}
        good=dict(kind='request',id=1,method='GET',path='/api/collections/users/records/record_a',authorization='Bearer private_a',body={})
        with patch.object(run,'send',side_effect=AssertionError('NO_SEND')) as send:
            for change in [dict(authorization='Bearer private_b'),dict(path='/foreign'),dict(method='DELETE'),dict(id=True),dict(extra='unreviewed')]:
                with self.subTest(change=change),self.assertRaises(ProductError):run.handle(dict(good,**change))
            run.captures['a_record']=True
            with self.assertRaises(ProductError):run.handle(good)
            self.assertEqual(0,send.call_count)

    def test_boolean_only_qualification_or_missing_negative_results_cannot_pass(self):
        for mode in ['boundary','pipe','pipe_limits','typecheck','good','fail','interrupted']:
            with self.subTest(mode=mode),self.assertRaises(ProductError):verify_worker_record(mode,{'mode':'qualify_'+mode,'ok':True},7,8,5)
        good=dict(mode='qualify_good',requests=8,exit={'code':0},report={'stats':{'expected':7}},protocol_failed=False)
        verify_worker_record('good',good,7,8,5)
        with self.assertRaises(ProductError):verify_worker_record('good',dict(good,requests=7),7,8,5)

    def test_native_pass_cannot_override_uncertainty_or_configuration_dataset_oracle(self):
        p=packet();profile,target=target_for(p.application_profile_id)
        env=dict(schema_version=3,application_profile_id=p.application_profile_id,application_profile_digest=p.application_profile_digest,origin=p.origin)
        import base64
        package=SimpleNamespace(digest=p.package_digest,payloads=[SimpleNamespace(path='data/environment.proposed.json',content_base64=base64.b64encode(proposal_bytes(env)).decode())])
        result=SimpleNamespace(pairs=[SimpleNamespace(final_outcome='passed',scenario_id='s',test_id='t')]);counts={'s':8}
        dataset=dict(integrity='ok',table_counts={'users':0},ids={'users':[]})
        receipt=dict(environment=p.model_dump(mode='json'),run_id=p.run_id,attempt_id=p.attempt_id,calls=[dict(ordinal=i+1,scenario_id='s',checks=[dict(passed=True)]) for i in range(8)],attempted_requests=8,uncertain_requests=[],initial_dataset=dataset,final_dataset=copy.deepcopy(dataset),dataset_quality='quiescent_after_runner_report')
        self.assertEqual([],profile_host_issues(receipt,result,counts,package))
        changed=copy.deepcopy(receipt);changed['final_dataset']['table_counts']['users']=1;changed['expected_final_counts']={'users':1}
        self.assertIn('FINAL_DATASET_CONFLICT',profile_host_issues(changed,result,counts,package))
        changed=copy.deepcopy(receipt);changed['calls'][4]['checks']=[];changed['uncertain_requests']=[5]
        issues=profile_host_issues(changed,result,counts,package);self.assertIn('HOST_TRANSCRIPT_INTEGRITY',issues);self.assertIn('RUNNER_PASS_WITHOUT_HOST_SUPPORT:t',issues)

    def test_identity_capture_collision_is_a_failed_host_check(self):
        run=object.__new__(_ProfileRun);profile,target=target_for('pocketbase-users-v1');run.profile=profile
        run.s=SimpleNamespace(workspace=SimpleNamespace(baseline=None,reviews=None));run.p=SimpleNamespace(request_ceiling=8,seconds=240)
        run.started=time.monotonic();run.check=lambda:None;run.save=lambda *args:None;run.dispatches=0;run.calls=[];run.secrets=[];run.blocked=False
        run.captures={'b_record':'same_record'};run.values={};run.step_owners=['s'];run.container_ids={'target':'fixture'}
        run.binding_types={b.key:b.scalar for b in profile.bindings};run.design_bindings={'a_record':SimpleNamespace(key='a_record',purpose='authentication_identity',actor='a'),'b_record':SimpleNamespace(key='b_record',purpose='authentication_identity',actor='b')}
        step=DesignStepV1(operation='register',actor='a',session=None,resource=None,payload={},status=200,checks=[dict(path='id',operator='nonempty',value=None)],saves={'a_record':'id'})
        with patch('app.core.profile_api_execution.authority_guards',return_value=nullcontext()),patch('app.core.profile_api_execution.docker',return_value=proposal_bytes(dict(status=200,body='{"id":"same_record"}'))):run.send({'method':'POST','path':'/api/collections/users/records','authorization':None,'body':{}},step)
        self.assertTrue(run.blocked);self.assertNotIn('a_record',run.captures)
        self.assertFalse(run.calls[0]['checks'][-1]['passed'])

    def test_worker_metadata_rejects_command_privilege_mount_and_volume_changes(self):
        run=object.__new__(_ProfileRun);run.p=packet();run.runtime_base=Path('artifacts/fixture-runtime').absolute();run.manifest={'typescript_source':'tmp/fixture/typescript','dependency_source':'tmp/fixture/runtime/node_modules'};run.container_ids={'worker':'a'*64}
        expected=run.mounts('worker');mounts=[dict(Destination=d,Type=k,Source=str(s),Name=s if k=='volume' else None,RW=not ro) for d,(k,s,ro) in expected.items()]
        h=dict(NetworkMode='none',ReadonlyRootfs=True,CapDrop=['ALL'],CapAdd=None,Privileged=False,PidMode='',IpcMode='private',SecurityOpt=['no-new-privileges'],PortBindings={},PublishAllPorts=False,Memory=1073741824,MemorySwap=1073741824,PidsLimit=128,NanoCpus=1000000000,LogConfig={'Type':'none'},Mounts=[dict(Type='volume',Target=d,VolumeOptions={'NoCopy':True}) for d,(k,_,_) in expected.items() if k=='volume'])
        value=dict(Id='a'*64,Image=IMAGE,HostConfig=h,Config=dict(User='1000:1000',Entrypoint=['/usr/local/bin/node'],Cmd=['/opt/supervisor.mjs','live'],Labels={'ats.run':run.p.run_id,'ats.role':'worker'}),NetworkSettings={'Ports':{}},Mounts=mounts,State={'Running':False,'ExitCode':0,'StartedAt':'zero','FinishedAt':'zero'},Created='fixture')
        with patch('app.core.profile_api_execution.docker',return_value=proposal_bytes([value])):self.assertFalse(run.inspect('a'*64)['running'])
        changes=[lambda v:v['HostConfig'].update(CapAdd=['NET_RAW']),lambda v:v['Mounts'][0].update(RW=True),lambda v:v['Mounts'][0].update(Source='foreign'),lambda v:v['Config'].update(Cmd=['/foreign']),lambda v:v['Config'].update(User='0:0'),lambda v:v['HostConfig']['Mounts'][0]['VolumeOptions'].update(NoCopy=False)]
        for change in changes:
            bad=copy.deepcopy(value);change(bad)
            with patch('app.core.profile_api_execution.docker',return_value=proposal_bytes([bad])),self.assertRaises(ProductError):run.inspect('a'*64)
