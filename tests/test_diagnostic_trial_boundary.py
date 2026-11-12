"""Controller qualification with a fake daemon and actual fixed Node IPC worker.

No application HTTP or real Docker operation is performed. Not defect-detection proof.
"""
import hashlib,json,os,subprocess,tempfile,time,unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from app.core.diagnostic_trials import _DiagnosticBatch,WORKER,ORIGINAL,MUTANT,ROUTE,IMAGE,probe_digest
from app.diagnosis_contracts import DiagnosticTrialPacketV1
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.api_execution import asset_digest,file_digest
from app.product_contracts import ProductError
from test_failure_diagnosis import probe,GOOD,BASELINE,PROJECT,ARTIFACT


class FakeDaemon:
    def __init__(self):self.containers={};self.volumes=set();self.http=0;self.operations=[]
    def container(self,name):
        return next((v for v in self.containers.values() if name in (v['Id'],v['Name'].lstrip('/'))),None)
    def invoke(self,args,private=None,missing=False,**kwargs):
        self.operations.append(args)
        if args[:2]==['volume','inspect']:return b'{}' if args[-1] in self.volumes else None
        if args[:2]==['container','inspect'] or args[0]=='inspect':
            v=self.container(args[-1]);return proposal_bytes([v]) if v else None
        if args[:2]==['volume','create']:self.volumes.add(args[-1]);return args[-1].encode()
        if args[0] in ('create','run'):
            for option,value in [('--pull','never'),('--network','none'),('--cap-drop','ALL'),('--security-opt','no-new-privileges'),('--pids-limit','128'),('--memory','1g'),('--memory-swap','1g'),('--cpus','1'),('--log-driver','none'),('--user','1000:1000')]:
                assert args[args.index(option)+1]==value
            assert '--read-only' in args
            name=args[args.index('--name')+1];identifier=hashlib.sha256(name.encode()).hexdigest();labels={};mounts=[]
            for n,a in enumerate(args):
                if a=='--label':key,value=args[n+1].split('=',1);labels[key]=value
                if a=='--mount':
                    bits={x.split('=',1)[0]:x.split('=',1)[1] for x in args[n+1].split(',') if '=' in x}
                    mounts.append(dict(Type=bits['type'],Source=bits['source'],Destination=bits['target'],RW='readonly' not in args[n+1],Name=bits['source'] if bits['type']=='volume' else ''))
            self.containers[name]=dict(Id=identifier,Name='/'+name,Image=IMAGE,Config=dict(User='1000:1000',Labels=labels),
                HostConfig=dict(NetworkMode='none',ReadonlyRootfs=True,CapDrop=['ALL'],Privileged=False,PidMode='',Memory=1073741824,MemorySwap=1073741824,
                    PidsLimit=128,NanoCpus=1000000000,LogConfig={'Type':'none'},SecurityOpt=['no-new-privileges'],PortBindings={},PublishAllPorts=False),
                NetworkSettings={'Ports':{}},State=dict(Running=args[0]=='run',ExitCode=0),Mounts=mounts,actors={},article=None,mutant=any(m['Destination']==ROUTE for m in mounts))
            return identifier.encode()
        if args[0] in ('start','stop'):
            v=self.container(args[-1]);assert v;v['State']['Running']=args[0]=='start';return v['Id'].encode()
        if args[0]=='exec':
            target=next(a for a in args if self.container(a));v=self.container(target);assert v['State']['Running']
            if args[-1]=='ready':return b'{"ready":true}'
            if args[-1]=='/app/ats/state.mjs':return proposal_bytes(dict(integrity='ok',table_counts=dict(User=len(v['actors']),Article=int(v['article'] is not None),Comment=0,Tag=0),database_bytes_exported=False))
            if '-e' in args:return file_digest(MUTANT if v['mutant'] else ORIGINAL)[7:].encode()
            assert private is not None;self.http+=1;request=json.loads(private)
            path,method=request['path'],request['method'];body=request['body'];status=200;response=None
            auth=request.get('authorization');actor=next((name for name,data in v['actors'].items() if auth=='Token '+data['token']),None)
            if path=='/api/users':
                username=body['user']['username'];v['actors'][username]=dict(token='private-fake-session-'+username);status=201;response={'user':{'username':username,'token':v['actors'][username]['token']}}
            elif path=='/api/user':assert actor;response={'user':{'username':actor}}
            elif path=='/api/articles':
                assert actor;v['article']={**body['article'],'slug':'returned-'+v['Id'][:12],'author':{'username':actor}};status=201;response={'article':v['article']}
            elif not v['article'] or path!='/api/articles/'+v['article']['slug']:
                status=404;response={'errors':{'article':['not found']}}
            elif method=='GET':response={'article':v['article']}
            elif method=='DELETE':
                if actor!=v['article']['author']['username'] and not v['mutant']:status=403;response={'errors':{'article':['forbidden']}}
                else:status=204;v['article']=None
            else:raise AssertionError('Unexpected fake HTTP operation')
            return proposal_bytes(dict(status=status,body=json.dumps(response) if response is not None else ''))
        raise AssertionError('Unsupported fake Docker effect')


class DiagnosticBatchQualification(unittest.TestCase):
    def setup_batch(self,root):
        prepared=root/'prepared';prepared.mkdir();project=root/'project';project.mkdir();bid=str(uuid4());cases=[]
        for key,variant,cap,workers in [('control','original',7,0),('application','ownership_guard_disabled',7,1),('automation','original',12,2),('repair_sensitivity','ownership_guard_disabled',7,1),('environment','stopped',0,1)]:
            rid=str(uuid4());prefix='ats-diag-'+rid[:12]
            cases.append(dict(key=key,run_id=rid,fixture_id=str(uuid4()),target_name=prefix+'-target',data_volume=prefix+'-data',worker_names=[prefix+'-worker-'+str(n+1) for n in range(workers)],target_variant=variant,http_ceiling=cap))
        good=probe();bad=probe('-ats-missing')
        p=DiagnosticTrialPacketV1(schema_version=1,profile='owned-diagnostic-trials-v1',batch_id=bid,baseline_packet_digest=GOOD,parent_package_digest=ARTIFACT,
            baseline_digest=BASELINE,assets_digest=asset_digest(),image_digest=IMAGE,good_probe_digest=probe_digest(good),broken_probe_digest=probe_digest(bad),repair_probe_digest=probe_digest(good),
            guard_original_digest=file_digest(ORIGINAL),guard_mutant_digest=file_digest(MUTANT),worker_digest=file_digest(WORKER),ground_truth_digest=GOOD,qualification_digest=GOOD,
            cases=cases,request_ceiling=33,seconds=600,no_retry=True,preserve_data=True,package_review_required=True)
        manifest=dict(expected_labels=dict(control=[],application=['application_defect'],automation=['automation_defect'],repair_sensitivity=['application_defect'],environment=['environment_failure']),primary_evaluation_cases=['application','automation','environment'])
        for name,value in [('good-probe.json',good),('broken-probe.json',bad),('oracle.json',{'expected_outcome':'B DELETE forbidden; article survives.'}),('ground-truth.json',manifest)]:
            (prepared/name).write_bytes(proposal_bytes(value))
        parent=SimpleNamespace(project_id=PROJECT,baseline_digest=BASELINE,package_digest=ARTIFACT,run_id=str(uuid4()))
        service=SimpleNamespace(root=lambda _:prepared,path=lambda name:project/name,verify=lambda _:parent,fixture_qualification=True,
            workspace=SimpleNamespace(path=lambda name:project/name,baseline=None,reviews=None))
        service.path('diagnostic-authority-'+bid+'.json').write_bytes(proposal_bytes(dict(packet_digest=GOOD,expires_at_epoch=time.time()+1800)))
        return _DiagnosticBatch(service,p,parent,GOOD),p

    def exercise(self,batch,daemon):
        real_popen=subprocess.Popen
        def worker_process(args,**kwargs):
            assert args[:2]==['docker','run'];daemon.invoke(args[1:])
            return real_popen(['node',str(WORKER)],**kwargs)
        with patch('app.adapters.realworld_diagnostic_trials.docker',side_effect=daemon.invoke),patch('app.adapters.realworld_diagnostic_trials.subprocess.Popen',side_effect=worker_process),\
             patch('app.adapters.realworld_diagnostic_trials.authority_guards',return_value=nullcontext()),\
             patch('app.core.diagnosis_service.DiagnosisService.load_selected_run',return_value=(None,{'criteria':[]},GOOD,GOOD)):
            return batch.run()

    def test_complete_fake_batch_enforces33_requests_and_preserves_the_oracle(self):
        with tempfile.TemporaryDirectory() as folder:
            batch,p=self.setup_batch(Path(folder));daemon=FakeDaemon();result=self.exercise(batch,daemon)
            self.assertIsNone(result['failure']);self.assertEqual('finished',result['execution']);self.assertEqual(33,daemon.http)
            report=json.loads((batch.out/'report.json').read_bytes());self.assertEqual('controlled_offline_fixture',report['evidence_scope'])
            self.assertTrue(report['repair_good_build_validation']);self.assertTrue(report['repair_preserves_seeded_defect_detection'])
            proposal=json.loads((batch.out/'repair-proposal.json').read_bytes());self.assertEqual(['resource_suffix'],proposal['changed_fields'])
            self.assertTrue(proposal['requires_new_exact_package_review']);self.assertTrue(all(not c['State']['Running'] for c in daemon.containers.values()))
            self.assertEqual(5,len(daemon.volumes));self.assertEqual([7,7,12,7,0],[r['observed_http_requests'] for r in report['results']])
    def test_collision_stops_before_mutations_and_never_stops_foreign_resource(self):
        with tempfile.TemporaryDirectory() as folder:
            batch,p=self.setup_batch(Path(folder));daemon=FakeDaemon();name=p.cases[0].target_name
            daemon.containers[name]={'Id':'1'*64,'Name':'/'+name,'State':{'Running':False}}
            result=self.exercise(batch,daemon)
            self.assertEqual('DIAG_NAME_COLLISION',result['failure']);self.assertEqual(0,daemon.http)
            self.assertFalse(any(a[0] in ('stop','start','create','run') or a[:2]==['volume','create'] for a in daemon.operations))

    def test_unknown_send_is_retained_without_resend(self):
        with tempfile.TemporaryDirectory() as folder:
            batch,p=self.setup_batch(Path(folder));daemon=FakeDaemon();original=daemon.invoke
            def uncertain(args,**kwargs):
                if args[0]=='exec' and kwargs.get('private') is not None:raise ProductError('API_PROCESS_UNCERTAIN')
                return original(args,**kwargs)
            with patch.object(daemon,'invoke',side_effect=uncertain):result=self.exercise(batch,daemon)
            self.assertEqual('API_PROCESS_UNCERTAIN',result['failure']);self.assertEqual(0,result['application_requests'])
            self.assertEqual([1],result['uncertain_request_ordinals']);self.assertEqual(1,result['attempted_requests'])
            self.assertTrue(all(not c['State']['Running'] for c in daemon.containers.values()))

    def test_foreign_worker_does_not_prevent_stopping_owned_target(self):
        with tempfile.TemporaryDirectory() as folder:
            batch,p=self.setup_batch(Path(folder));c=p.cases[1];target='owned-target-id';worker=c.worker_names[0]
            batch.owned[c.target_name]=(c,'target');batch.worker_attempted.add(worker);stopped=[]
            def metadata(name,case,role):
                if role=='worker':raise ProductError('DIAG_CONTAINER_POLICY')
                return dict(id=target,running=not stopped)
            batch.metadata=metadata
            with patch('app.adapters.realworld_diagnostic_trials.docker',side_effect=lambda args,**kw:stopped.append(args[-1])),self.assertRaises(ProductError):batch.stop_case(c)
            self.assertEqual([target],stopped)


if __name__=='__main__':unittest.main()
