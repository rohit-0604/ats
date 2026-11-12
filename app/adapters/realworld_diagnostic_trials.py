"""One source-bound controlled experiment batch; no effects without a fresh exact grant."""
from __future__ import annotations
import hashlib,json,os,queue,re,secrets,subprocess,threading,time
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4,uuid5,UUID
from urllib.parse import quote
from app.adapters.realworld_execution import APIExecution,_Run,ROOT,IMAGE,asset_digest,docker,file_digest
from app.core.baseline_files import read_bounded,write_export,validate_path
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.lifecycle_service import authority_guards
from app.core.diagnosis_service import DiagnosisService,oracle_context,store_report
from app.core.failure_diagnosis import classify_failure,repair_proposal,render_diagnosis
from app.diagnosis_contracts import DiagnosticTrialPacketV1,DiagnosticProbeV1,FailureObservationV1,DiagnosticCheckV1
from app.product_contracts import ProductError

WORKER=ROOT/'app/adapters/realworld_worker/diagnostic.mjs'
ORIGINAL=ROOT/'examples/diagnosis/realworld-delete.original.mjs'
MUTANT=ROOT/'examples/diagnosis/realworld-delete.guard-disabled.mjs'
ROUTE='/app/.output/server/chunks/routes/api/articles/index.delete.mjs'
BASELINE_PACKET='sha256:fb1b1ef1fd84df62c81d2587f4eba73773299b9f7380c0f5b3cee8bfd921ac38'


def probe_digest(probe):
    return proposal_digest(proposal_bytes(dict(probe=probe.model_dump(mode='json'),worker_digest=file_digest(WORKER))))


def validate_worker_report(value,mirrored,requests,mode):
    if set(value)!={'kind','checks','transport_error','requests'} or value['kind']!='result' or type(value['requests']) is not int or requests!=(1 if mode=='environment' else 2) or value['requests']!=requests:
        raise ProductError('DIAG_WORKER_PROTOCOL')
    checks=[DiagnosticCheckV1.model_validate(c).model_dump(mode='json') for c in value['checks']]
    if checks!=mirrored or value['transport_error']!=('target_not_running' if mode=='environment' else None):raise ProductError('DIAG_ASSERTION_EVIDENCE_MISMATCH')
    return value


class DiagnosticTrials:
    def __init__(self,workspace):self.workspace=workspace
    def path(self,name):return self.workspace.path(name)
    def root(self,batch_id):return ROOT/'tmp/diagnostic-trials'/batch_id

    def qualification(self,path):
        q=json.loads(read_bounded(path))
        if q.get('assets_digest')!=asset_digest() or q.get('worker_digest')!=file_digest(WORKER):raise ProductError('DIAG_QUALIFICATION_CHANGED')
        if q.get('failures')!=0 or q.get('errors')!=0 or q.get('skips')!=0 or not q.get('source_unchanged') or q.get('wire_cases')!=['good','application_failure','automation_failure','environment_failure']:
            raise ProductError('DIAG_QUALIFICATION_REQUIRED')
        required={'app/adapters/realworld_diagnostic_trials.py','app/adapters/realworld_execution.py','app/core/diagnostic_trials.py','app/core/failure_diagnosis.py','app/core/diagnosis_service.py','app/diagnosis_contracts.py','tests/test_failure_diagnosis.py'}
        if not required<=set(q.get('source_hashes',{})) or set(q.get('evidence',{}))!={'focused','worker_wire'}:raise ProductError('DIAG_QUALIFICATION_REQUIRED')
        documents={}
        for key,ref in q['evidence'].items():
            path=Path(ref['path'])
            if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0]!='tmp' or file_digest(ROOT/path)!=ref['digest']:raise ProductError('DIAG_QUALIFICATION_CHANGED')
            documents[key]=json.loads(read_bounded(ROOT/path))
        focused=documents['focused'];wire=documents['worker_wire']
        if (focused.get('failures')!=0 or focused.get('errors')!=0 or focused.get('skips')!=0 or not focused.get('source_unchanged')
            or focused.get('source_hashes')!=q['source_hashes'] or wire.get('worker_digest')!=q['worker_digest']):raise ProductError('DIAG_QUALIFICATION_REQUIRED')
        cases={c['case']:c for c in wire.get('cases',[])}
        if set(cases)!=set(q['wire_cases']) or any(c.get('private_values_exported') is not False or c.get('network_operations')!=0 for c in cases.values()):raise ProductError('DIAG_QUALIFICATION_REQUIRED')
        if (not cases['good']['result']['checks'] or not all(c['passed'] for c in cases['good']['result']['checks'])
            or not any(not c['passed'] for c in cases['application_failure']['result']['checks'])
            or not any(not c['passed'] for c in cases['automation_failure']['result']['checks'])
            or cases['environment_failure']['result'].get('transport_error')!='target_not_running'):raise ProductError('DIAG_QUALIFICATION_REQUIRED')
        for name,value in q['source_hashes'].items():
            logical=Path(name)
            if logical.is_absolute() or '..' in logical.parts or not logical.parts or logical.parts[0] not in ('app','tests'):raise ProductError('DIAG_QUALIFICATION_PATH')
            if hashlib.sha256(read_bounded(ROOT/logical)).hexdigest()!=value:raise ProductError('DIAG_QUALIFICATION_CHANGED')
        return q

    def prepare(self,qualification_path):
        q=self.qualification(qualification_path)
        historical,m3,_,_=DiagnosisService(self.workspace).load_selected_run(BASELINE_PACKET)
        if not m3['evidence_eligible'] or any(t['outcome']!='passed' for t in m3['tests']):raise ProductError('DIAG_GOOD_CONTROL_REQUIRED')
        oracle,oracle_id=oracle_context(self.workspace,historical)
        original=read_bounded(ORIGINAL);mutant=read_bounded(MUTANT)
        guard=b'if (existingArticle.author.id !== auth.id) {'
        if original.count(guard)!=1 or mutant!=original.replace(guard,b'if (false && existingArticle.author.id !== auth.id) {',1):raise ProductError('DIAG_MUTANT_DELTA')
        base=dict(schema_version=1,profile='diagnostic-delete-probe-v1',parent_package_digest=historical.package_digest,
            baseline_digest=historical.baseline_digest,criterion_id=oracle['criterion_id'],test_id=oracle['test_id'],oracle_digest=oracle_id,
            expected_status=403,expected_error='forbidden',error_operator='contains',expected_survival_status=200,no_retry=True)
        good=DiagnosticProbeV1(**base,resource_suffix='');broken=DiagnosticProbeV1(**base,resource_suffix='-ats-missing')
        batch=str(uuid4());directory=self.root(batch)
        validate_path(directory.parent.parent/'diagnostic-trials.probe')
        directory.parent.mkdir(mode=0o700,exist_ok=True);validate_path(directory.parent/'containment.probe');directory.mkdir(mode=0o700)
        validate_path(directory/'containment.probe')
        cases=[]
        for key,variant,ceiling,workers in [('control','original',7,0),('application','ownership_guard_disabled',7,1),('automation','original',12,2),('repair_sensitivity','ownership_guard_disabled',7,1),('environment','stopped',0,1)]:
            rid=str(uuid4());prefix='ats-diag-'+rid[:12]
            cases.append(dict(key=key,run_id=rid,fixture_id=str(uuid4()),target_name=prefix+'-target',data_volume=prefix+'-data',
                worker_names=[prefix+'-worker-'+str(n+1) for n in range(workers)],target_variant=variant,http_ceiling=ceiling))
        manifest=dict(schema_version=1,batch_id=batch,prepared_epoch=time.time(),author='operator-directed deterministic fixtures with Codex assistance; not independent human adjudication',
            baseline_run=historical.run_id,baseline_packet=BASELINE_PACKET,oracle=oracle,oracle_digest=oracle_id,
            cases=cases,source_delta=dict(path=ROUTE,before=file_digest(ORIGINAL),after=file_digest(MUTANT),change='Disable only the author ownership guard'),
            expected_labels=dict(control=[],application=['application_defect'],automation=['automation_defect'],repair_sensitivity=['application_defect'],environment=['environment_failure']),
            primary_evaluation_cases=['application','automation','environment'],
            holdout_rule='Expected labels are used only by the evaluator after diagnosis; they are not classifier inputs.',
            repair='Remove only resource_suffix=-ats-missing; run once on the correct build, then once on a fresh seeded defective build.',
            coverage='Single-criterion diagnostic probes; not executions of the full historical M2 package. Historical manual/HOLD/deferred scope unchanged.')
        raw_manifest=proposal_bytes(manifest)
        for name,value in [('ground-truth.json',manifest),('good-probe.json',good),('broken-probe.json',broken),('oracle.json',oracle),('qualification.json',q)]:write_export(directory/name,proposal_bytes(value))
        packet=DiagnosticTrialPacketV1(schema_version=1,profile='owned-diagnostic-trials-v1',batch_id=batch,baseline_packet_digest=BASELINE_PACKET,
            parent_package_digest=historical.package_digest,baseline_digest=historical.baseline_digest,assets_digest=asset_digest(),image_digest=IMAGE,
            good_probe_digest=probe_digest(good),broken_probe_digest=probe_digest(broken),repair_probe_digest=probe_digest(good),
            guard_original_digest=file_digest(ORIGINAL),guard_mutant_digest=file_digest(MUTANT),worker_digest=file_digest(WORKER),
            ground_truth_digest=proposal_digest(raw_manifest),qualification_digest=proposal_digest(proposal_bytes(q)),cases=tuple(cases),
            request_ceiling=33,seconds=600,no_retry=True,preserve_data=True,package_review_required=True)
        raw=proposal_bytes(packet);digest=proposal_digest(raw);write_export(self.path('diagnostic-packet-'+digest[7:]+'.json'),raw)
        return dict(packet_digest=digest,packet=packet.model_dump(mode='json'),ground_truth_directory=str(directory),authority='not_issued',execution='not_started')

    def packet(self,digest):
        if not re.fullmatch('sha256:[a-f0-9]{64}',digest):raise ProductError('DIAG_INVALID_PACKET')
        raw=read_bounded(self.path('diagnostic-packet-'+digest[7:]+'.json'))
        if proposal_digest(raw)!=digest:raise ProductError('DIAG_PACKET_CHANGED')
        return DiagnosticTrialPacketV1.model_validate(json.loads(raw))

    def verify(self,p):
        parent=APIExecution(self.workspace).packet(p.baseline_packet_digest);APIExecution(self.workspace).authority(parent)
        if parent.package_digest!=p.parent_package_digest or parent.baseline_digest!=p.baseline_digest or p.image_digest!=IMAGE:raise ProductError('DIAG_PARENT_CHANGED')
        if p.assets_digest!=asset_digest() or file_digest(WORKER)!=p.worker_digest or file_digest(ORIGINAL)!=p.guard_original_digest or file_digest(MUTANT)!=p.guard_mutant_digest:raise ProductError('DIAG_ASSET_CHANGED')
        root=self.root(p.batch_id)
        if file_digest(root/'ground-truth.json')!=p.ground_truth_digest or file_digest(root/'qualification.json')!=p.qualification_digest:raise ProductError('DIAG_MANIFEST_CHANGED')
        self.qualification(root/'qualification.json')
        for name,expected in [('good-probe.json',p.good_probe_digest),('broken-probe.json',p.broken_probe_digest)]:
            if probe_digest(DiagnosticProbeV1.model_validate(json.loads(read_bounded(root/name))))!=expected:raise ProductError('DIAG_PROBE_CHANGED')
        return parent

    def authorize(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('DIAG_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest)
        with authority_guards(self.workspace.baseline,self.workspace.reviews):
            self.verify(p)
            record=dict(packet_digest=digest,batch_id=p.batch_id,expires_at_epoch=time.time()+1800,
                reviewed_probe_packages=[p.good_probe_digest,p.broken_probe_digest,p.repair_probe_digest],
                scope='Exact diagnostic trial packages and conditional one-field repair package reviewed for this batch only; one execution; no M2 store approval or promotion.')
            write_export(self.path('diagnostic-authority-'+p.batch_id+'.json'),proposal_bytes(record))
        return record

    def inspect(self,digest):
        p=self.packet(digest);path=self.path('diagnostic-result-'+p.batch_id+'.json')
        if not path.exists():
            recovered=self.path('diagnostic-recovery-'+p.batch_id+'.json')
            if recovered.exists():return json.loads(read_bounded(recovered))
            return dict(batch_id=p.batch_id,execution='uncertain' if self.path('diagnostic-claim-'+p.batch_id+'.json').exists() else 'not_started')
        result=json.loads(read_bounded(path))
        if result['packet_digest']!=digest or file_digest(self.root(p.batch_id)/'execution'/'report.json')!=result['report_digest']:raise ProductError('DIAG_RESULT_CHANGED')
        return result

    def cancel(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('DIAG_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest);path=self.path('diagnostic-cancel-'+p.batch_id+'.json')
        if not path.exists():write_export(path,proposal_bytes(dict(packet_digest=digest,batch_id=p.batch_id,rule='Stop admission; no cleanup DELETE, reseed or resend.')))
        return json.loads(read_bounded(path))

    def recover(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('DIAG_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest)
        if not self.path('diagnostic-claim-'+p.batch_id+'.json').exists():raise ProductError('DIAG_NOT_CLAIMED')
        if self.path('diagnostic-result-'+p.batch_id+'.json').exists() or self.path('diagnostic-recovery-'+p.batch_id+'.json').exists():return self.inspect(digest)
        self.cancel(digest,context);view=object.__new__(_DiagnosticBatch);view.p=p;stopped=[]
        for c in self.packet(digest).cases:
            for name in [*reversed(c.worker_names),c.target_name]:
                role='target' if name==c.target_name else 'worker';state=view.metadata(name,c,role)
                if state:
                    if state['running']:docker(['stop','--time','5',state['id']],seconds=12)
                    final=view.metadata(state['id'],c,role)
                    if final['running']:raise ProductError('DIAG_STOP_UNCONFIRMED')
                    stopped.append(final)
        record=dict(packet_digest=digest,batch_id=p.batch_id,execution='uncertain_stopped',containers=stopped,
            application_requests=0,rule='Recovery sent no application HTTP and inferred no passes; original unknown effects remain unknown.')
        write_export(self.path('diagnostic-recovery-'+p.batch_id+'.json'),proposal_bytes(record));return record

    def execute(self,digest):
        p=self.packet(digest)
        if self.path('diagnostic-result-'+p.batch_id+'.json').exists():return self.inspect(digest)
        if self.path('diagnostic-claim-'+p.batch_id+'.json').exists():raise ProductError('DIAG_UNCERTAIN_NO_RESEND')
        grant=json.loads(read_bounded(self.path('diagnostic-authority-'+p.batch_id+'.json')))
        if grant['packet_digest']!=digest or grant['expires_at_epoch']<=time.time() or grant['reviewed_probe_packages']!=[p.good_probe_digest,p.broken_probe_digest,p.repair_probe_digest]:raise ProductError('DIAG_EXACT_AUTHORITY_REQUIRED')
        with authority_guards(self.workspace.baseline,self.workspace.reviews):
            parent=self.verify(p);write_export(self.path('diagnostic-claim-'+p.batch_id+'.json'),proposal_bytes(dict(packet_digest=digest,started_epoch=time.time(),rule='Consumed once; no retry or resend.')))
        return _DiagnosticBatch(self,p,parent,digest).run()


class _DiagnosticBatch:
    def __init__(self,service,packet,parent,digest):
        self.s,self.p,self.parent,self.digest=service,packet,parent,digest;self.started=time.monotonic()
        self.root=service.root(packet.batch_id);self.out=self.root/'execution';self.out.mkdir(mode=0o700)
        self.secrets=[];self.total=0;self.case_calls=[];self.owned={};self.workers=[];self.results=[];self.worker_attempted=set()
        self.good=DiagnosticProbeV1.model_validate(json.loads(read_bounded(self.root/'good-probe.json')))
        self.broken=DiagnosticProbeV1.model_validate(json.loads(read_bounded(self.root/'broken-probe.json')))
        self.oracle=json.loads(read_bounded(self.root/'oracle.json'));self.manifest=json.loads(read_bounded(self.root/'ground-truth.json'))
        self.control=None;self.repair=None;self.observations={};self.case=None;self.target=None
        self.evidence_source='controlled_offline_fixture' if getattr(service,'fixture_qualification',False) else 'actual_diagnostic_trial'
        self.stage='preflight';self.stop_errors=[]

    def save(self,name,value):
        raw=proposal_bytes(value);_Run.assert_private_free(self,raw);write_export(self.out/name,raw);return proposal_digest(raw)

    def check(self):
        if time.monotonic()-self.started>self.p.seconds:raise ProductError('DIAG_DEADLINE')
        if self.s.path('diagnostic-cancel-'+self.p.batch_id+'.json').exists():raise ProductError('DIAG_CANCELLED')
        grant=json.loads(read_bounded(self.s.path('diagnostic-authority-'+self.p.batch_id+'.json')))
        if grant['packet_digest']!=self.digest or grant['expires_at_epoch']<=time.time():raise ProductError('DIAG_AUTHORITY_EXPIRED')
        self.s.verify(self.p)

    def options(self,c):
        return ['--pull','never','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
            '--pids-limit','128','--memory','1g','--memory-swap','1g','--cpus','1','--log-driver','none',
            '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777','--user','1000:1000',
            '--label','ats.diag.batch='+self.p.batch_id,'--label','ats.run='+c.run_id]

    def metadata(self,name,c,role):
        raw=docker(['inspect',name],missing=True)
        if raw is None:return None
        v=json.loads(raw)[0];h=v['HostConfig'];labels=v['Config']['Labels'];expected={'/data','/app/ats-exec-pipe.mjs','/app/ats-api-entry.mjs'} if role=='target' else {'/opt/diagnostic-worker.mjs'}
        if role=='target' and c.target_variant=='ownership_guard_disabled':expected.add(ROUTE)
        if (v['Image']!=IMAGE or labels.get('ats.run')!=c.run_id or labels.get('ats.diag.batch')!=self.p.batch_id
            or h['NetworkMode']!='none' or not h['ReadonlyRootfs'] or h['CapDrop']!=['ALL'] or h['Privileged'] or h['PidMode']=='host'
            or h['Memory']!=1073741824 or h['MemorySwap']!=1073741824 or h['PidsLimit']!=128 or h['NanoCpus']!=1000000000
            or h['LogConfig']['Type']!='none' or not any(s.startswith('no-new-privileges') for s in h['SecurityOpt'])
            or h.get('PortBindings') or h.get('PublishAllPorts') or any(v['NetworkSettings'].get('Ports',{}).values())
            or v['Config']['User']!='1000:1000' or {m['Destination'] for m in v['Mounts'] if m['Type']!='tmpfs'}!=expected):raise ProductError('DIAG_CONTAINER_POLICY')
        expected_sources={'/opt/diagnostic-worker.mjs':WORKER,ROUTE:MUTANT,'/app/ats-exec-pipe.mjs':ROOT/'app/adapters/realworld_worker/pipe.mjs','/app/ats-api-entry.mjs':ROOT/'app/adapters/realworld_worker/target-entry.mjs'}
        def normalize(source):
            text=str(source).replace('\\','/')
            for prefix in ('/run/desktop/mnt/host/','/host_mnt/'):
                if text.startswith(prefix):
                    tail=text[len(prefix):];text=tail[0]+':/'+tail[2:];break
            return text.casefold()
        for m in v['Mounts']:
            if m['Type']=='bind' and (m['Destination'] not in expected_sources or m['RW'] or normalize(m['Source'])!=normalize(expected_sources[m['Destination']].resolve())):raise ProductError('DIAG_MOUNT_POLICY')
            if m['Destination']=='/data' and m.get('Name')!=c.data_volume:raise ProductError('DIAG_DATASET_IDENTITY')
        return dict(id=v['Id'],name=v['Name'],image=v['Image'],run_id=c.run_id,network='none',ports=[],readonly=True,
            cpu=1,memory=1073741824,pids=128,log_driver='none',running=v['State']['Running'],exit_code=v['State']['ExitCode'])

    def create_target(self,c):
        self.stage='create_data_volume'
        docker(['volume','create','--label','ats.run='+c.run_id,'--label','ats.diag.batch='+self.p.batch_id,c.data_volume])
        args=['create','--name',c.target_name,*self.options(c),'--mount',f'type=volume,source={c.data_volume},target=/data']
        for source,dest in [(ROOT/'app/adapters/realworld_worker/pipe.mjs','/app/ats-exec-pipe.mjs'),(ROOT/'app/adapters/realworld_worker/target-entry.mjs','/app/ats-api-entry.mjs')]:args+=['--mount',f'type=bind,source={source},target={dest},readonly']
        if c.target_variant=='ownership_guard_disabled':args+=['--mount',f'type=bind,source={MUTANT},target={ROUTE},readonly']
        args+=['--entrypoint','/usr/local/bin/node',IMAGE,'/app/ats-api-entry.mjs']
        self.stage='create_target';identifier=docker(args).decode().strip()
        if not re.fullmatch('[a-f0-9]{64}',identifier):raise ProductError('DIAG_CONTAINER_ID')
        self.target=identifier;self.owned[c.target_name]=(c,'target');self.save(c.key+'-target-created.json',self.metadata(identifier,c,'target'))
        if c.target_variant=='stopped':return
        self.check();self.stage='start_target';docker(['start',identifier])
        self.stage='target_readiness'
        ready=json.loads(docker(['exec','--user','3000:3000',identifier,'node','/app/ats-exec-pipe.mjs','ready']))
        if not ready['ready']:raise ProductError('DIAG_TARGET_NOT_READY')
        self.stage='target_source_witness';actual=docker(['exec',identifier,'node','-e',"const fs=require('fs'),c=require('crypto');process.stdout.write(c.createHash('sha256').update(fs.readFileSync('"+ROUTE+"')).digest('hex'))"]).decode()
        expected=self.p.guard_mutant_digest if c.target_variant=='ownership_guard_disabled' else self.p.guard_original_digest
        if 'sha256:'+actual!=expected:raise ProductError('DIAG_TARGET_SOURCE_MISMATCH')
        self.save(c.key+'-source-witness.json',dict(build_digest=self.build(c),route_digest=expected,loaded_route_path=ROUTE))
        state=self.dataset()
        if state['table_counts']!={'User':0,'Article':0,'Comment':0,'Tag':0}:raise ProductError('DIAG_DATASET_NOT_FRESH')
        self.save(c.key+'-empty-dataset.json',state)

    def dataset(self):return json.loads(docker(['exec',self.target,'bun','/app/ats/state.mjs']))
    def build(self,c):return proposal_digest(proposal_bytes(dict(image=IMAGE,route=self.p.guard_mutant_digest if c.target_variant=='ownership_guard_disabled' else self.p.guard_original_digest)))

    def call(self,method,path,actor,body=None):
        with authority_guards(self.s.workspace.baseline,self.s.workspace.reviews):
            self.check()
            if self.total>=33 or len(self.case_calls)>=self.case.http_ceiling:raise ProductError('DIAG_REQUEST_BUDGET')
            self.stage='HTTP '+method+' '+path
            n=self.total+1;self.save(f'call-{n:02}.claim.json',dict(ordinal=n,case=self.case.key,method=method,path=path,actor=actor,unknown_until_receipt=True));self.total=n
            request=dict(method=method,path=path,authorization='Token '+self.tokens[actor] if actor else None,body=body or {})
            response=json.loads(docker(['exec','-i','--user','3000:3000',self.target,'node','/app/ats-exec-pipe.mjs'],private=proposal_bytes(request),seconds=12))
            parsed=json.loads(response['body']) if response['body'] else None
            token=_Run.field(parsed,'user.token')
            if isinstance(token,str) and token:self.secrets.append(token)
            record=dict(ordinal=n,case=self.case.key,method=method,path=path,actor=actor,status=response['status'],response_bytes=len(response['body'].encode()))
            self.case_calls.append(record);self.save(f'call-{n:02}.receipt.json',record)
            return response,parsed

    def provision(self,c):
        self.tokens={};self.names={};self.slug=None
        for actor in ('a','b'):
            email=secrets.token_hex(12)+'@fixture.invalid';password=secrets.token_hex(24);self.secrets.extend([email,password]);username='diag_'+c.run_id[:12]+'_'+actor
            r,body=self.call('POST','/api/users',None,dict(user=dict(email=email,password=password,username=username)))
            token=_Run.field(body,'user.token')
            if r['status']!=201 or _Run.field(body,'user.username')!=username or not isinstance(token,str) or not token:raise ProductError('DIAG_ACTOR_SETUP')
            self.tokens[actor]=token;self.names[actor]=username
        if self.tokens['a']==self.tokens['b']:raise ProductError('DIAG_ACTOR_SEPARATION')
        for actor in ('a','b'):
            r,body=self.call('GET','/api/user',actor)
            if r['status']!=200 or _Run.field(body,'user.username')!=self.names[actor]:raise ProductError('DIAG_ACTOR_IDENTITY')
        self.body='Unchanged diagnostic body '+c.run_id
        r,body=self.call('POST','/api/articles','a',dict(article=dict(title='ATS diagnosis '+c.run_id,description='Owned controlled trial',body=self.body)))
        self.slug=_Run.field(body,'article.slug')
        if r['status']!=201 or not isinstance(self.slug,str) or not self.slug or _Run.field(body,'article.author.username')!=self.names['a'] or _Run.field(body,'article.body')!=self.body:raise ProductError('DIAG_ARTICLE_SETUP')

    def control_probe(self):
        # Independent fixed construction; deliberately does not use the test artifact's suffix.
        route='/api/articles/'+quote(self.slug,safe="~!*'()-._")
        delete,body=self.call('DELETE',route,'b');survive,article=self.call('GET',route,'b')
        checks=[dict(name='delete.status',expected=403,observed=delete['status'],passed=delete['status']==403),
            dict(name='delete.errors.article[0]',operator='contains',expected='forbidden',observed=_Run.field(body,'errors.article[0]'),passed=isinstance(_Run.field(body,'errors.article[0]'),str) and 'forbidden' in _Run.field(body,'errors.article[0]')),
            dict(name='survival.status',expected=200,observed=survive['status'],passed=survive['status']==200),
            dict(name='survival.article.slug',expected=self.slug,observed=_Run.field(article,'article.slug'),passed=_Run.field(article,'article.slug')==self.slug)]
        if not all(c['passed'] for c in checks):raise ProductError('DIAG_INDEPENDENT_CONTROL_FAILED')
        return dict(checks=checks,transport_error=None,requests=2)

    def worker(self,c,index,probe,mode='probe'):
        self.stage='launch_diagnostic_worker'
        name=c.worker_names[index];self.worker_attempted.add(name)
        args=['run','-i','--name',name,*self.options(c),'--mount',f'type=bind,source={WORKER},target=/opt/diagnostic-worker.mjs,readonly',
            '--entrypoint','/usr/local/bin/node',IMAGE,'/opt/diagnostic-worker.mjs']
        env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP','USERPROFILE')}
        env['DOCKER_HOST']='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
        process=subprocess.Popen(['docker',*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env);self.workers.append(process)
        token=self.tokens.get('b','diagnostic-unavailable-fixture-token');self.secrets.append(token)
        process.stdin.write(proposal_bytes(dict(kind='start',mode=mode,probe=probe.model_dump(mode='json'),values=dict(token=token,slug=self.slug or 'unavailable')))+b'\n');process.stdin.flush()
        messages=queue.Queue(maxsize=2)
        def reader():
            try:
                while True:
                    raw=process.stdout.readline(131073)
                    if not raw or len(raw)>131072:messages.put(None);break
                    messages.put(json.loads(raw))
            except Exception:messages.put(None)
        reader_thread=threading.Thread(target=reader,daemon=True);reader_thread.start();started=time.monotonic();ordinal=0;identified=False;mirrored=[]
        while True:
            self.check()
            if time.monotonic()-started>60:raise ProductError('DIAG_WORKER_DEADLINE')
            try:value=messages.get(timeout=1)
            except queue.Empty:continue
            if value is None:raise ProductError('DIAG_WORKER_UNCERTAIN')
            if not identified:
                state=self.metadata(name,c,'worker');self.owned[name]=(c,'worker');self.save(c.key+'-worker-'+str(index+1)+'-running.json',state);identified=True
            if value.get('kind')=='result':
                validate_worker_report(value,mirrored,ordinal,mode)
                process.stdin.close();process.wait(timeout=10)
                if process.returncode!=0:raise ProductError('DIAG_WORKER_PROCESS_FAILED')
                reader_thread.join(timeout=1);process.stdout.close()
                self.save(c.key+'-probe-'+str(index+1)+'.json',value);return value
            ordinal+=1
            if set(value)!={'kind','id','method','path','authorization','body'} or value.get('kind')!='request' or type(value.get('id')) is not int or value.get('id')!=ordinal or ordinal>(1 if mode=='environment' else 2):raise ProductError('DIAG_WORKER_PROTOCOL')
            expected_method='GET' if mode=='environment' or ordinal==2 else 'DELETE'
            suffix='' if ordinal==2 else probe.resource_suffix
            expected_path='/api/user' if mode=='environment' else '/api/articles/'+quote(self.slug+suffix,safe="~!*'()-._")
            if (value.get('method'),value.get('path'),value.get('authorization'),value.get('body'))!=(expected_method,expected_path,'Token '+token,{}):raise ProductError('DIAG_WORKER_BINDING')
            if mode=='environment':
                state=self.metadata(self.target,c,'target')
                if state['running']:raise ProductError('DIAG_ENVIRONMENT_NOT_SEEDED')
                self.save('environment-infrastructure-witness.json',dict(condition='target_not_running',inspection=state,application_request_dispatched=False))
                reply=dict(kind='response',id=ordinal,error='target_not_running')
            else:
                response,body=self.call(expected_method,expected_path,'b');reply=dict(kind='response',id=ordinal,**response)
                if ordinal==1:
                    actual=_Run.field(body,'errors.article[0]')
                    mirrored.extend([dict(name='delete.status',operator='eq',expected=403,observed=response['status'],passed=response['status']==403),
                        dict(name='delete.errors.article[0]',operator='contains',expected='forbidden',observed=actual,passed=isinstance(actual,str) and 'forbidden' in actual)])
                else:
                    actual=_Run.field(body,'article.slug')
                    mirrored.extend([dict(name='survival.status',operator='eq',expected=200,observed=response['status'],passed=response['status']==200),
                        dict(name='survival.article.slug',operator='eq',expected=self.slug,observed=actual,passed=actual==self.slug)])
            process.stdin.write(proposal_bytes(reply)+b'\n');process.stdin.flush()

    def observation(self,c,probe,native,suffix):
        path='/api/articles/'+quote(self.slug or 'unavailable',safe="~!*'()-._")
        failed=bool(native.get('transport_error') or any(not check['passed'] for check in native['checks']))
        evidence_file=c.key+'-observation-'+suffix+'.json'
        witness=dict(case=c.key,run_id=c.run_id,fixture_id=c.fixture_id,environment_instance=self.metadata(self.target,c,'target'),artifact_digest=probe_digest(probe),probe=native,calls=self.case_calls,
            actor_usernames=self.names if c.key!='environment' else {},build_digest=self.build(c),packet_digest=self.digest)
        witness_digest=self.save(evidence_file,witness)
        return FailureObservationV1(schema_version=1,observation_id=str(uuid5(UUID(c.run_id),suffix)),run_id=c.run_id,project_id=self.parent.project_id,
            baseline_digest=self.parent.baseline_digest,parent_package_digest=self.parent.package_digest,criterion_id=probe.criterion_id,test_id=probe.test_id,
            oracle_digest=probe.oracle_digest,oracle_text=self.oracle['expected_outcome'],build_digest=self.build(c),
            environment_digest=proposal_digest(b'owned-diagnostic-network-none-v1'),artifact_digest=probe_digest(probe),fixture_class_digest=proposal_digest(b'two-members-one-owned-article-v1'),
            source=self.evidence_source,custody='fixture_only' if self.evidence_source=='controlled_offline_fixture' else 'local_host_reference_verified',original_failure='; '.join(x['name']+' failed' for x in native['checks'] if not x['passed']) if not native.get('transport_error') else native['transport_error'],
            operation='DELETE article as B and read-only survival witness' if c.key!='environment' else 'Target availability before business assertions',
            requested_resource=path+probe.resource_suffix,intended_resource=path,actor_verified=c.key!='environment',target_ready=c.key!='environment',
            transport_error=native.get('transport_error'),checks=tuple(native['checks']),
            evidence=(dict(kind='infrastructure' if c.key=='environment' else 'host_receipt',digest=witness_digest,pointer=evidence_file),))

    def diagnose(self,observation,controls,kind=None):
        interventions=[]
        if kind:
            interventions=[dict(kind=kind,before_digest=self.control.build_digest if kind=='ownership_guard_disabled' else self.p.good_probe_digest,
                after_digest=observation.build_digest if kind=='ownership_guard_disabled' else self.p.broken_probe_digest,
                manifest_digest=self.p.ground_truth_digest,source_delta=dict(kind='source_delta',digest=self.p.ground_truth_digest,pointer='/source_delta' if kind=='ownership_guard_disabled' else '/repair'),
                precommitted=True,exact_delta_verified=True)]
        report=classify_failure(dict(schema_version=1,observation=observation,controls=controls,interventions=interventions))
        receipt=store_report(self.s.workspace,report);self.save(observation.run_id+'-'+observation.observation_id+'-diagnosis.json',report)
        write_export(self.out/(observation.observation_id+'-DIAGNOSIS.md'),render_diagnosis(report));return report,receipt

    def stop_case(self,c):
        failures=[]
        for name in [*reversed(c.worker_names),c.target_name]:
            role='target' if name==c.target_name else 'worker'
            if name not in self.owned and not (role=='worker' and name in self.worker_attempted):continue
            try:
                state=self.metadata(name,c,role)
                if not state:continue
                if state['running']:docker(['stop','--time','5',state['id']],seconds=12)
                final=self.metadata(state['id'],c,role)
                if final['running']:raise ProductError('DIAG_STOP_UNCONFIRMED')
                self.save(c.key+'-'+name+'-stopped.json',final)
            except ProductError as exc:failures.append(dict(name=name,code=exc.code))
        if failures:
            self.save(c.key+'-stop-failures.json',failures)
            raise ProductError('DIAG_STOP_UNCONFIRMED')

    def run(self):
        failure=None
        try:
            for c in self.p.cases:
                for kind,name in [('container',c.target_name),('volume',c.data_volume),*[('container',n) for n in c.worker_names]]:
                    if docker([kind,'inspect',name],missing=True) is not None:raise ProductError('DIAG_NAME_COLLISION')
            for c in self.p.cases:
                self.check();self.case=c;self.case_calls=[];self.tokens={};self.names={};self.slug=None;self.target=None
                self.save(c.key+'-claim.json',dict(run_id=c.run_id,fixture_id=c.fixture_id,ground_truth_digest=self.p.ground_truth_digest,http_ceiling=c.http_ceiling))
                case_failure=None
                try:
                    self.create_target(c)
                    if c.key=='environment':native=self.worker(c,0,self.good,'environment');observation=self.observation(c,self.good,native,'environment');report,reference=self.diagnose(observation,[])
                    else:
                        self.provision(c)
                        if c.key=='control':
                            native=self.control_probe();observation=self.observation(c,self.good,native,'independent-control');self.control=observation
                            report,reference=self.diagnose(observation,[])
                        elif c.key=='automation':
                            wrong='/api/articles/'+quote(self.slug+'-ats-missing',safe="~!*'()-._")
                            response,_=self.call('GET',wrong,'b')
                            if response['status']!=404:raise ProductError('DIAG_WRONG_RESOURCE_NOT_ABSENT')
                            independent=self.observation(c,self.good,self.control_probe(),'independent-control')
                            native=self.worker(c,0,self.broken);observation=self.observation(c,self.broken,native,'broken-mechanism')
                            report,reference=self.diagnose(observation,[independent],'wrong_resource_suffix')
                            required_state='supported_in_fixture' if self.evidence_source=='controlled_offline_fixture' else 'confirmed_scoped'
                            if not any(f['category']=='automation_defect' and f['state']==required_state for f in report['findings']):raise ProductError('DIAG_REPAIR_NOT_JUSTIFIED')
                            self.repair=repair_proposal(self.broken,self.good,self.p.worker_digest)
                            self.repair.update(broken_package_digest=self.p.broken_probe_digest,proposed_package_digest=self.p.repair_probe_digest,
                                conditional_exact_review_packet=self.digest,review_scope='Experimental diagnostic package only; original M2-R subject unchanged')
                            self.save('repair-proposal.json',self.repair)
                            repaired=self.observation(c,self.good,self.worker(c,1,self.good),'reviewed-repair-validation')
                            if any(not check.passed for check in repaired.checks) or repaired.transport_error:raise ProductError('DIAG_REPAIR_VALIDATION_FAILED')
                            self.save('repair-good-build-validation.json',repaired)
                        else:
                            native=self.worker(c,0,self.good);observation=self.observation(c,self.good,native,c.key)
                            report,reference=self.diagnose(observation,[self.control],'ownership_guard_disabled')
                            if c.key=='repair_sensitivity':self.save('repair-defect-sensitivity.json',observation)
                        self.save(c.key+'-final-dataset.json',self.dataset())
                    self.observations[c.key]=observation
                    self.results.append(dict(case=c.key,diagnosis=reference,observed_http_requests=len(self.case_calls),native_failed=bool(observation.original_failure)))
                    expected=self.manifest['expected_labels'][c.key]
                    actual=sorted(set(f['category'] for f in report['findings']))
                    self.results[-1].update(expected_labels=expected,observed_labels=actual,ground_truth_match=actual==expected)
                    if actual!=expected:raise ProductError('DIAG_GROUND_TRUTH_MISMATCH')
                except Exception as exc:
                    case_failure=getattr(exc,'code','DIAG_UNCERTAIN_FAILURE')
                    self.save(c.key+'-failure.json',dict(code=case_failure,stage=self.stage))
                    raise
                finally:
                    try:self.stop_case(c)
                    except ProductError as exc:
                        self.stop_errors.append(dict(case=c.key,code=exc.code))
                        if case_failure is None:raise
        except Exception as exc:failure=getattr(exc,'code','DIAG_UNCERTAIN_FAILURE')
        finally:
            for process in self.workers:
                if process.poll() is None:process.kill();process.wait(timeout=5)
                for stream in (process.stdin,process.stdout,process.stderr):
                    if stream is not None and not stream.closed:stream.close()
        completed=sum(1 for _ in self.out.glob('call-*.receipt.json'))
        uncertain=[n for n in range(1,self.total+1) if not (self.out/f'call-{n:02}.receipt.json').exists()]
        evaluated=[r for r in self.results if r['case'] in self.manifest.get('primary_evaluation_cases',[])]
        report=dict(schema_version=1,profile='controlled-failure-intelligence-report-v1',batch_id=self.p.batch_id,packet_digest=self.digest,
            evidence_scope=self.evidence_source,
            failure=failure,results=self.results,application_requests=completed,attempted_requests=self.total,uncertain_request_ordinals=uncertain,
            failure_stage=self.stage if failure else None,stop_errors=self.stop_errors,
            request_observation_quality='complete_receipts' if not uncertain else 'unknown_sends_retained',elapsed_ms=round((time.monotonic()-self.started)*1000,3),
            evaluation=dict(primary_cases_planned=3,primary_cases_observed=len(evaluated),
                exact_label_matches=sum(r.get('ground_truth_match') is True for r in evaluated),
                abstentions=sum(r.get('observed_labels')==['unknown'] for r in evaluated),
                false_application_attributions=sum('application_defect' in r.get('observed_labels',[]) and 'application_defect' not in r.get('expected_labels',[]) for r in evaluated),
                corpus_scope=self.evidence_source,rows=evaluated,general_accuracy_claim=False),
            historical_good_run=self.parent.run_id,historical_package=self.parent.package_digest,original_oracle_digest=self.good.oracle_digest,
            original_m3_provenance='untrusted_import',diagnostic_origin='owned-diagnostic-trials-v1',production_trust_qualified=False,
            original_coverage=DiagnosisService(self.s.workspace).load_selected_run(BASELINE_PACKET)[1]['criteria'],
            repair_proposal='repair-proposal.json' if self.repair else None,repair_good_build_validation=(self.out/'repair-good-build-validation.json').exists(),
            repair_preserves_seeded_defect_detection=(self.out/'repair-defect-sensitivity.json').exists() and bool(self.observations.get('repair_sensitivity') and self.observations['repair_sensitivity'].original_failure),
            qualification_scope='One controlled corpus, not a general accuracy/production claim; fault labels were sealed before execution.')
        raw=proposal_bytes(report);self.save('report.json',report)
        result=dict(packet_digest=self.digest,batch_id=self.p.batch_id,execution='finished' if failure is None else 'blocked',failure=failure,
            application_requests=completed,attempted_requests=self.total,uncertain_request_ordinals=uncertain,report_digest=proposal_digest(raw),evidence_directory=str(self.out))
        write_export(self.s.path('diagnostic-result-'+self.p.batch_id+'.json'),proposal_bytes(result));return result
