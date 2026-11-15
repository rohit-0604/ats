"""One separately authorized disposable Vikunja run using existing ATS custody.

The scratch application joins a trusted, bounded private PID/network anchor.
Generated code stays in a separate nonroot network-none worker. No installation,
provider access, retry or arbitrary target/plugin is supported by this adapter.
"""
import hashlib,json,os,queue,re,secrets,subprocess,threading,time
from pathlib import Path
from uuid import uuid4
from app.adapters.realworld_execution import APIExecution,_Run,docker,verify_runtime_assets,qualification_assets,PACKAGE_BOUND_QUALIFICATION
from app.adapters.vikunja_runtime import ROOT,WORKER_IMAGE,TARGET_IMAGE,worker_assets_digest,verify_worker_qualification
from app.vikunja_execution_contracts import VikunjaExecutionPacketV2
from app.core.baseline_files import read_bounded,write_export,validate_path
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.lifecycle_service import authority_guards
from app.core import package_review_service as reviews
from app.selected_artifact_contracts import parse_package
from app.artifact_contracts import decode_payload
from app.product_contracts import ProductError

SCRIPTS=ROOT/'app/adapters/vikunja_worker'
ARTIFACT_ROOT=ROOT/'tmp/vikunja-run-20261115'


def exact_mount_source(actual,expected):
    """Accept only the exact host path or Docker Desktop's equivalent drive map."""
    expected=str(expected.resolve()).replace('\\','/').lower()
    allowed={expected}
    if re.fullmatch(r'[a-z]:/.*',expected):allowed.add('/run/desktop/mnt/host/'+expected[0]+expected[2:])
    return isinstance(actual,str) and actual.replace('\\','/').lower() in allowed


def host_assets_digest():
    files=[ROOT/p for p in ('app/adapters/vikunja_execution.py','app/vikunja_execution_contracts.py',
        'app/adapters/vikunja_results.py','app/adapters/vikunja_runtime.py','app/adapters/realworld_execution.py',
        'app/core/selected_api_results.py','app/core/lifecycle_service.py','app/core/api_execution.py','app/core/product_workflow.py')]
    files+=list(SCRIPTS.glob('*.mjs'))
    return proposal_digest(proposal_bytes({p.relative_to(ROOT).as_posix():proposal_digest(read_bounded(p)) for p in files}))


class VikunjaExecution(APIExecution):
    environment_schema_version=2
    def authority(self,p):
        package=super().authority(p)
        environment=json.loads(next(decode_payload(x.content_base64) for x in package.payloads if x.path=='data/environment.proposed.json'))
        if environment.get('schema_version')!=2 or environment.get('application_profile_id')!='vikunja-task-v1' or environment.get('build_digest')!=TARGET_IMAGE:
            raise ProductError('VIKUNJA_PACKAGE_PROFILE')
        return package

    def prepare(self,qualification_path,package_digest):
        q=json.loads(read_bounded(qualification_path))
        if (not q.get('qualified') or q.get('source')!='host_observed_controlled_qualification' or q.get('profile')!=PACKAGE_BOUND_QUALIFICATION
            or q.get('image_digest')!=WORKER_IMAGE or q.get('package_digest')!=package_digest or q.get('assets_digest')!=worker_assets_digest()):
            raise ProductError('VIKUNJA_QUALIFICATION_REQUIRED')
        verify_worker_qualification(q)
        r=reviews.assess_package_review(self.workspace.reviews,self.workspace.baseline,package_digest)
        if not r.package_review_effective:raise ProductError('API_PACKAGE_NOT_REVIEWED')
        package=parse_package(self.workspace.reviews.export_subject('package',package_digest));verify_runtime_assets(q,package,q['runtime_digest'])
        rid=str(uuid4());name='ats-vik-'+rid[:12]
        packet=VikunjaExecutionPacketV2(schema_version=2,profile='owned-vikunja-api-worker-v2',project_id=r.subject.project_id,
            run_id=rid,attempt_id=str(uuid4()),fixture_id=str(uuid4()),baseline_digest=r.subject.baseline_digest,plan_digest=r.subject.plan_digest,
            selection_digest=package.qualification.selection_digest,package_digest=package.digest,m0_project_sequence=r.baseline_review.project_sequence,
            m0_approval_sequence=r.baseline_approval_sequence,m1_approval_sequence=r.parent_plan_approval_sequence,m2_approval_sequence=r.latest_decision_sequence,
            image_digest=WORKER_IMAGE,target_image_digest=TARGET_IMAGE,host_assets_digest=host_assets_digest(),
            initializer_name=name+'-initializer',anchor_name=name+'-anchor',target_name=name+'-target',worker_name=name+'-worker',data_volume=name+'-data',
            origin='http://vikunja-api:3456',transport='private-pid-network-anchor-loopback-v1',runtime_digest=q['runtime_digest'],assets_digest=q['assets_digest'],
            qualification_digest=proposal_digest(proposal_bytes(q)),request_ceiling=14,setup_requests=2,functional_requests=12,seconds=240,cpu_per_container=1,
            memory_per_container=1073741824,pids_per_container=128,no_retry=True,preserve_volumes=True,synthetic_identities_only=True,
            mutations=('register_a','register_b','login_a','login_b','create_project','create_task','deny_b_rename','owner_delete_task','owner_delete_project'))
        self.authority(packet)
        validate_path(ARTIFACT_ROOT.parent/(ARTIFACT_ROOT.name+'.probe'));ARTIFACT_ROOT.mkdir(exist_ok=True)
        validate_path(ARTIFACT_ROOT/'containment.probe')
        raw=proposal_bytes(packet);digest=proposal_digest(raw);write_export(self._path('api-packet-'+digest[7:]+'.json'),raw)
        write_export(self._path('api-qualification-'+rid+'.json'),proposal_bytes(q));return packet,digest

    def packet(self,digest):
        if not re.fullmatch(r'sha256:[a-f0-9]{64}',digest):raise ProductError('API_INVALID_PACKET')
        raw=read_bounded(self._path('api-packet-'+digest[7:]+'.json'))
        if proposal_digest(raw)!=digest:raise ProductError('API_PACKET_INTEGRITY')
        return VikunjaExecutionPacketV2.model_validate_json(raw)

    def verify_assets(self,p):
        if host_assets_digest()!=p.host_assets_digest or worker_assets_digest()!=p.assets_digest:raise ProductError('API_ASSET_CHANGED')
        q=json.loads(read_bounded(self._path('api-qualification-'+p.run_id+'.json')))
        if proposal_digest(proposal_bytes(q))!=p.qualification_digest or not q.get('qualified'):raise ProductError('API_QUALIFICATION_CHANGED')
        verify_worker_qualification(q)
        if (q.get('package_digest'),q.get('runtime_digest'),q.get('assets_digest'))!=(p.package_digest,p.runtime_digest,p.assets_digest):raise ProductError('API_QUALIFICATION_SUBJECT_CHANGED')
        verify_runtime_assets(q,self.authority(p),p.runtime_digest);return q

    def execute(self,digest):
        p=self.packet(digest)
        if self._path('api-result-'+p.run_id+'.json').exists():return self.replay(digest)
        if self._path('api-claim-'+p.run_id+'.json').exists():raise ProductError('API_RUN_UNCERTAIN_NO_RESEND')
        grant=json.loads(read_bounded(self._path('api-authority-'+p.run_id+'.json')))
        if (grant['packet_digest']!=digest or grant['run_id']!=p.run_id or grant['review_store_id']!=self.workspace.binding.review_store_id or grant['expires_at_epoch']<=time.time()):raise ProductError('API_EXECUTION_GRANT_REQUIRED')
        with authority_guards(self.workspace.baseline,self.workspace.reviews):
            package=self.authority(p);self.verify_assets(p)
            write_export(self._path('api-claim-'+p.run_id+'.json'),proposal_bytes(dict(packet_digest=digest,run_id=p.run_id,started_epoch=time.time(),rule='One use; no retry after claim.')))
        return _VikunjaRun(self,p,package,digest).run()

    def recover(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('API_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest)
        if not self._path('api-claim-'+p.run_id+'.json').exists():raise ProductError('API_NOT_CLAIMED')
        if self._path('api-recovery-'+p.run_id+'.json').exists():return self.replay(digest)
        if self._path('api-result-'+p.run_id+'.json').exists() and self.replay(digest).get('failure')!='API_STOP_UNCONFIRMED':return self.replay(digest)
        self.cancel(digest,context);view=object.__new__(_VikunjaRun);view.p=p;view.container_ids={};stopped=[]
        view.runtime_base=qualification_assets(json.loads(read_bounded(self._path('api-qualification-'+p.run_id+'.json'))))[0]
        for role in ('anchor','target','worker','initializer'):
            raw=docker(['container','inspect','--format','{{.Id}}',getattr(p,role+'_name')],missing=True)
            if raw:view.container_ids[role]=raw.decode().strip()
        for role in ('worker','target','anchor','initializer'):
            if role in view.container_ids:
                identifier=view.container_ids[role];view.inspect(identifier)
                docker(['stop','--time','5',identifier],seconds=10);observed=view.inspect(identifier)
                if observed['running']:raise ProductError('API_STOP_UNCONFIRMED')
                stopped.append(dict(role=role,**observed))
        record=dict(packet_digest=digest,run_id=p.run_id,execution='uncertain_stopped',stopped=stopped,rule='No HTTP, cleanup, resend or pass inferred.')
        write_export(self._path('api-recovery-'+p.run_id+'.json'),proposal_bytes(record));return record


class _VikunjaRun(_Run):
    artifact_root=ARTIFACT_ROOT

    def __init__(self,*args):
        super().__init__(*args)
        self.created_roles=set()

    def check(self):
        if time.monotonic()-self.started>self.p.seconds:raise ProductError('API_DEADLINE')
        if self.s._path('api-cancel-'+self.p.run_id+'.json').exists():raise ProductError('API_CANCELLED')
        if self.blocked:raise ProductError('API_UNCERTAIN_NO_FURTHER_SEND')
        if host_assets_digest()!=self.p.host_assets_digest or worker_assets_digest()!=self.p.assets_digest:raise ProductError('API_ASSET_CHANGED')
        grant=json.loads(read_bounded(self.s._path('api-authority-'+self.p.run_id+'.json')))
        if grant['packet_digest']!=self.digest or grant['expires_at_epoch']<=time.time():raise ProductError('API_EXECUTION_GRANT_EXPIRED')
        self.s.authority(self.p)

    def inspect(self,identifier):
        v=json.loads(docker(['inspect',identifier]))[0];h=v['HostConfig'];role=next(k for k,x in self.container_ids.items() if x==identifier)
        anchor=self.container_ids.get('anchor');target=role=='target';init=role=='initializer'
        if (v['Image']!=(TARGET_IMAGE if target else WORKER_IMAGE) or v['Name']!='/'+getattr(self.p,role+'_name')
            or v['Config']['Labels'].get('ats.run')!=self.p.run_id or h['NetworkMode']!=('container:'+anchor if target else 'none')
            or h['PidMode']!=('container:'+anchor if target else '') or not h['ReadonlyRootfs'] or h['Privileged']
            or h['Memory']!=1073741824 or h['MemorySwap']!=1073741824 or h['PidsLimit']!=128 or h['NanoCpus']!=1000000000
            or h['CapDrop']!=['ALL'] or {x.removeprefix('CAP_') for x in h.get('CapAdd') or []}!=({'CHOWN'} if init else set())
            or not any(x.startswith('no-new-privileges') for x in h['SecurityOpt']) or h['LogConfig']['Type']!='none'
            or v['Config']['User']!=('0:0' if init else '1000:1000') or h.get('PortBindings') or h.get('PublishAllPorts')
            or any(v['NetworkSettings'].get('Ports',{}).values())):raise ProductError('VIKUNJA_CONTAINER_POLICY')
        allowed={'/db'} if target else {'/data','/opt/provision.mjs'} if init else {'/data','/opt/pipe.mjs','/opt/state.mjs','/opt/anchor.mjs'} if role=='anchor' else {'/work/package','/work/package/node_modules','/opt/supervisor.mjs'}
        mounts=[m for m in v['Mounts'] if m['Type']!='tmpfs']
        if {m['Destination'] for m in mounts}!=allowed:raise ProductError('API_UNAPPROVED_MOUNT')
        for m in mounts:
            if m['Type']=='bind' and m['RW']:raise ProductError('API_WRITABLE_HOST_MOUNT')
            if m['Type']=='volume' and (m.get('Name')!=self.p.data_volume or m['RW']!=(role in ('target','initializer'))):raise ProductError('API_VOLUME_IDENTITY')
        declared_volumes=[m for m in h.get('Mounts',[]) if m['Type']=='volume']
        if len(declared_volumes)!=(0 if role=='worker' else 1) or any(m.get('Source')!=self.p.data_volume or m.get('VolumeOptions',{}).get('NoCopy') is not True for m in declared_volumes):raise ProductError('VIKUNJA_VOLUME_COPY_DENIED')
        sources={} if target else {'/opt/provision.mjs':SCRIPTS/'provision.mjs'} if init else {f'/opt/{n}.mjs':SCRIPTS/(n+'.mjs') for n in ('pipe','state','anchor')} if role=='anchor' else {'/work/package':self.runtime_base/'package','/work/package/node_modules':self.runtime_base/'runtime/node_modules','/opt/supervisor.mjs':SCRIPTS/'supervisor.mjs'}
        configured={m['Target']:m for m in h.get('Mounts',[]) if m['Type']=='bind'}
        if set(configured)!=set(sources) or any(configured[dest].get('ReadOnly') is not True or not exact_mount_source(configured[dest].get('Source'),source) for dest,source in sources.items()):raise ProductError('API_UNAPPROVED_MOUNT')
        entry=['/app/vikunja/vikunja'] if target else ['/usr/local/bin/node']
        command=[] if target else ['/opt/'+('provision' if init else 'anchor' if role=='anchor' else 'supervisor')+'.mjs']+(['live'] if role=='worker' else [])
        if v['Config']['Entrypoint']!=entry or (v['Config'].get('Cmd') or [])!=command:raise ProductError('VIKUNJA_CONTAINER_COMMAND')
        return dict(id=v['Id'],role=role,image=v['Image'],network=h['NetworkMode'],pid_mode=h['PidMode'],readonly=True,pids=128,memory=1073741824,cpu=1,capabilities=['CHOWN'] if init else [],log_driver='none',running=v['State']['Running'],exit_code=v['State']['ExitCode'])

    def create(self,role,args):
        self.check();self.created_roles.add(role)
        raw=docker(['create','--name',getattr(self.p,role+'_name'),*args],seconds=20);identifier=raw.decode().strip()
        if not re.fullmatch('[a-f0-9]{64}',identifier):raise ProductError('API_CONTAINER_ID')
        self.container_ids[role]=identifier;self.save(role+'-created.json',self.inspect(identifier));return identifier

    def dataset(self):
        return json.loads(docker(['exec','--user','1000:1000',self.container_ids['anchor'],'bun','/opt/state.mjs'],seconds=8))

    def send(self,request,step=None):
        with authority_guards(self.s.workspace.baseline,self.s.workspace.reviews):
            self.check()
            if self.dispatches>=14:raise ProductError('API_REQUEST_BUDGET')
            n=self.dispatches+1;write_export(self.dir/f'call-{n:02}.claim.json',proposal_bytes(dict(ordinal=n,method=request['method'],path=request['path'],effect='read' if request['method']=='GET' else 'state-changing',unknown_until_receipt=True)));self.dispatches=n;started=time.monotonic()
            raw=docker(['exec','-i','--user','1000:1000',self.container_ids['anchor'],'node','/opt/pipe.mjs'],private=proposal_bytes(request),seconds=min(12,self.p.seconds-(time.monotonic()-self.started)))
            response=json.loads(raw);body=json.loads(response['body']) if response['body'] else None
            token=self.field(body,'token')
            if isinstance(token,str) and token:self.secrets.append(token)
            checks=[]
            if step:
                checks=[dict(kind='status',expected=step.status,observed=response['status'],passed=type(response['status']) is int and response['status']==step.status)]
                for c in step.checks:
                    actual=self.field(body,c.path);expected=self.resolve(c.value)
                    valid=(type(actual) is type(expected) and actual==expected) if c.operator=='eq' else isinstance(actual,str) and bool(actual) if c.operator=='nonempty' else type(actual) is int and actual>0 if c.operator=='positive_integer' else actual is None if c.operator=='absent' else isinstance(actual,(str,list)) and expected is not None and expected in actual
                    checks.append(dict(path=c.path,operator=c.operator,expected=True if c.operator in ('nonempty','positive_integer') else expected,observed=bool(actual) if c.operator=='nonempty' else actual,passed=bool(valid)))
                if all(c['passed'] for c in checks):
                    for alias,path in step.saves.items():
                        value=self.field(body,path);valid=isinstance(value,str) and bool(value) if alias.endswith('_session') else type(value) is int and value>0
                        if not valid or alias in self.captures:self.blocked=True
                        else:self.captures[alias]=value
                else:self.blocked=True
            receipt=dict(ordinal=n,method=request['method'],path=request['path'],status=response['status'],checks=checks,transport_ms=round((time.monotonic()-started)*1000,3),response_bytes=len(response['body'].encode()),actor=step.actor if step else 'synthetic_provisioning',session_bound=bool(step.session) if step else False,scenario_id=self.step_owners[n-3] if step else None)
            self.calls.append(receipt);self.save(f'call-{n:02}.receipt.json',receipt);return response,body

    def handle(self,value):
        n=len(self.calls)-2
        if value.get('kind')!='request' or value.get('id')!=n+1 or n>=12:raise ProductError('API_PROTOCOL_SEQUENCE')
        step=self.steps[n];op=self.ops[step.operation]
        if step.resource and (type(self.captures.get(step.resource)) is not int or self.captures[step.resource]<=0):raise ProductError('VIKUNJA_RESOURCE_TYPE')
        expected=dict(method=op.method,path=op.route.replace('{resource}',str(self.captures[step.resource])) if step.resource else op.route,authorization='Bearer '+self.captures[step.session] if step.session else None,body=self.resolve(step.payload))
        if {k:value.get(k) for k in expected}!=expected:raise ProductError('API_ACTOR_OPERATION_BINDING_DENIED')
        response,_=self.send(expected,step);return dict(kind='response',id=value['id'],**response)

    def run(self):
        native=None;initial=None;final=None;failure=None
        try:
            for role in ('initializer','anchor','target','worker'):
                if docker(['container','inspect',getattr(self.p,role+'_name')],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
            if docker(['volume','inspect',self.p.data_volume],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
            self.check();docker(['volume','create','--label','ats.run='+self.p.run_id,self.p.data_volume])
            init=self.create('initializer',[*self.options(),'--user','0:0','--cap-add','CHOWN','--mount',f'type=volume,source={self.p.data_volume},target=/data,volume-nocopy','--mount',f'type=bind,source={SCRIPTS/"provision.mjs"},target=/opt/provision.mjs,readonly','--entrypoint','/usr/local/bin/node',WORKER_IMAGE,'/opt/provision.mjs'])
            self.check();provision=json.loads(docker(['start','--attach',init],seconds=15));self.save('volume-provision.json',provision)
            if provision!={'fresh_volume':True,'uid':1000,'host_files_touched':False} or self.inspect(init)['exit_code']!=0:raise ProductError('VIKUNJA_VOLUME_PROVISION')
            mounts=['--mount',f'type=volume,source={self.p.data_volume},target=/data,readonly,volume-nocopy']
            for name in ('pipe','state','anchor'):mounts+=['--mount',f'type=bind,source={SCRIPTS/(name+".mjs")},target=/opt/{name}.mjs,readonly']
            anchor=self.create('anchor',[*self.options(),'--user','1000:1000',*mounts,'--entrypoint','/usr/local/bin/node',WORKER_IMAGE,'/opt/anchor.mjs']);self.check();docker(['start',anchor])
            jwt=secrets.token_hex(32);self.secrets.append(jwt)
            settings={'DATABASE_TYPE':'sqlite','DATABASE_PATH':'/db/vikunja.db','FILES_BASEPATH':'/db/files','SERVICE_INTERFACE':'127.0.0.1:3456','SERVICE_ROOTPATH':'/db/','SERVICE_PUBLICURL':'http://vikunja-api:3456/','SERVICE_ENABLEREGISTRATION':'true','SERVICE_ENABLECALDAV':'false','SERVICE_ENABLETASKATTACHMENTS':'false','SERVICE_ENABLEEMAILREMINDERS':'false','AUTH_LOCAL_ENABLED':'true','MAILER_ENABLED':'false','LOG_ENABLED':'false','SERVICE_JWTSECRET':jwt}
            env=[]
            for k,v in settings.items():env+=['--env','VIKUNJA_'+k+'='+v]
            options=self.options();options[options.index('--network')+1]='container:'+anchor
            target=self.create('target',[*options,'--pid','container:'+anchor,'--user','1000:1000','--mount',f'type=volume,source={self.p.data_volume},target=/db,volume-nocopy',*env,'--entrypoint','/app/vikunja/vikunja',TARGET_IMAGE])
            self.check();docker(['start',target]);ready=json.loads(docker(['exec','--user','1000:1000',anchor,'node','/opt/pipe.mjs','ready'],seconds=15))
            if not ready.get('ready'):raise ProductError('API_TARGET_NOT_READY')
            version=docker(['exec',target,'/app/vikunja/vikunja','version'],seconds=5).decode().strip()
            self.save('target-version.json',dict(version=version,source_build_attestation=False))
            if not re.search(r'\bv?0\.24\.6\b',version):raise ProductError('VIKUNJA_VERSION_MISMATCH')
            empty=self.dataset();self.save('initial-empty-dataset.json',empty)
            if empty.get('integrity')!='ok' or empty.get('table_counts')!={'users':0,'projects':0,'tasks':0}:raise ProductError('API_DATASET_NOT_FRESH')
            suffix=self.p.run_id.replace('-','')[:12];self.values=dict(a_username='ats_'+suffix+'_a',a_password=secrets.token_hex(24),b_username='ats_'+suffix+'_b',b_password=secrets.token_hex(24),project_title='ATS project '+suffix,task_title='Original task '+suffix,changed_title='Denied title '+suffix,root_parent_id=0)
            self.secrets += [self.values['a_password'],self.values['b_password']]
            for actor in ('a','b'):
                email=self.values[actor+'_username']+'@fixture.invalid';self.secrets.append(email)
                response,body=self.send(dict(method='POST',path='/api/v1/register',authorization=None,body=dict(username=self.values[actor+'_username'],password=self.values[actor+'_password'],email=email)))
                if response['status']!=200 or self.field(body,'username')!=self.values[actor+'_username']:raise ProductError('API_SETUP_FAILED')
            initial=self.dataset();self.save('provisioned-dataset.json',initial)
            if initial.get('integrity')!='ok' or initial['table_counts']['users']!=2 or initial['table_counts']['tasks']!=0:raise ProductError('API_FIXTURE_IDENTITY_FAILED')
            base=self.runtime_base;args=['run','-i','--name',self.p.worker_name,*self.options(),'--user','1000:1000','--add-host','vikunja-api:127.0.0.1','--tmpfs','/run/ats-api:rw,noexec,nosuid,nodev,size=1m,uid=1000,gid=1000,mode=0700']
            for source,path in ((base/'package','/work/package'),(base/'runtime/node_modules','/work/package/node_modules'),(SCRIPTS/'supervisor.mjs','/opt/supervisor.mjs')):args+=['--mount',f'type=bind,source={source},target={path},readonly']
            args+=['--entrypoint','/usr/local/bin/node',WORKER_IMAGE,'/opt/supervisor.mjs','live']
            environment={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP','USERPROFILE')};environment['DOCKER_HOST']='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
            self.check();self.created_roles.add('worker');self.worker=subprocess.Popen(['docker',*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=environment)
            self.worker.stdin.write(proposal_bytes(dict(kind='input',run_id=self.p.run_id,fixture_id=self.p.fixture_id,origin=self.p.origin,values=self.values))+b'\n');self.worker.stdin.flush()
            messages=queue.Queue(maxsize=2)
            def read():
                try:
                    while True:
                        raw=self.worker.stdout.readline(2*1024*1024+1)
                        if not raw or len(raw)>2*1024*1024:messages.put(None);break
                        messages.put(json.loads(raw))
                except Exception:messages.put(None)
            threading.Thread(target=read,daemon=True).start()
            while True:
                if not self.blocked:self.check()
                if time.monotonic()-self.started>240 or self.s._path('api-cancel-'+self.p.run_id+'.json').exists():raise ProductError('API_CANCELLED_OR_DEADLINE')
                try:value=messages.get(timeout=1)
                except queue.Empty:continue
                if value is None:raise ProductError('API_WORKER_UNCERTAIN')
                if value.get('kind')=='result':native=value;break
                if 'worker' not in self.container_ids:
                    self.container_ids['worker']=docker(['inspect','--format','{{.Id}}',self.p.worker_name]).decode().strip();self.save('worker-running.json',self.inspect(self.container_ids['worker']))
                    sample=docker(['stats','--no-stream','--format','{{json .}}',self.container_ids['worker'],target,anchor],seconds=10)
                    self.stats=[dict(source='host_docker_stats_single_sample',**json.loads(line)) for line in sample.splitlines()]
                reply=self.handle(value);self.worker.stdin.write(proposal_bytes(reply)+b'\n');self.worker.stdin.flush()
            self.worker.stdin.close();self.worker.wait(timeout=10)
            if native.get('interrupted') or native['exit']['code'] is None:failure='API_WORKER_INTERRUPTED'
            final=self.dataset();self.save('final-dataset.json',final)
        except Exception as exc:failure=getattr(exc,'code','API_UNCERTAIN_FAILURE')
        finally:
            for role in ('worker','target','anchor','initializer'):
                if role not in self.created_roles:continue
                try:
                    identifier=self.container_ids.get(role)
                    if not identifier:
                        raw=docker(['container','inspect','--format','{{.Id}}',getattr(self.p,role+'_name')],missing=True)
                        if raw:identifier=raw.decode().strip();self.container_ids[role]=identifier
                    if identifier:
                        self.inspect(identifier);docker(['stop','--time','5',identifier],seconds=10);observed=self.inspect(identifier)
                        if observed['running']:raise ProductError('API_STOP_UNCONFIRMED')
                        self.save(role+'-stopped.json',observed)
                    if role=='worker' and final is None and self.container_ids.get('target'):
                        final=self.dataset();self.save('last-observed-dataset.json',final)
                except Exception:failure=failure or 'API_STOP_UNCONFIRMED'
            if self.worker and self.worker.poll() is None:self.worker.kill();self.worker.wait(timeout=5)
        elapsed=round((time.monotonic()-self.started)*1000,3)
        receipt=dict(schema_version=1,profile=self.p.profile,source='owned_vikunja_worker',run_id=self.p.run_id,attempt_id=self.p.attempt_id,baseline_digest=self.p.baseline_digest,plan_digest=self.p.plan_digest,selection_digest=self.p.selection_digest,package_digest=self.p.package_digest,packet_digest=self.digest,environment=self.p.model_dump(mode='json'),container_ids=self.container_ids,calls=self.calls,initial_dataset=initial,final_dataset=final,elapsed_ms=elapsed,dataset_quality='quiescent_after_runner_report' if native and not failure else 'last_observed_uncertain',resource_samples=self.stats,worker_measurements={k:native.get(k) for k in ('elapsed_ms','stdout_bytes','stderr_bytes','node_version')} if native else None,termination=dict(status='completed' if native and not failure else 'infrastructure_failed',exit_code=native['exit']['code'] if native and not failure else None),failure=failure,attempted_requests=self.dispatches,uncertain_requests=[n for n in range(1,self.dispatches+1) if not (self.dir/f'call-{n:02}.receipt.json').exists()],assurance_limits='Scoped Docker/private namespace isolation, not a VM escape or production security attestation.')
        self.save('worker-receipt.json',receipt)
        if native and native.get('report'):
            raw=proposal_bytes(native['report']);self.assert_private_free(raw);write_export(self.dir/'playwright.json',raw)
            from app.core.selected_api_results import reconcile_selected_api,render_report
            try:
                report=reconcile_selected_api(read_bounded(self.s.workspace.path('baseline-'+self.p.baseline_digest[7:]+'.json')),self.s.workspace.reviews.export_subject('plan',self.p.plan_digest),self.s.workspace.reviews.export_subject('package',self.p.package_digest),raw,receipt)
                self.save('report.json',report);write_export(self.dir/'REPORT.md',render_report(report));report_raw=proposal_bytes(report)
            except Exception as exc:
                failure='API_M3_INGESTION_FAILED';report_raw=proposal_bytes(dict(profile='selected-api-blocked-v1',receipt=receipt,failure=failure,code=getattr(exc,'code','UNKNOWN_M3_ERROR')));write_export(self.dir/'report.json',report_raw)
        else:
            report_raw=proposal_bytes(dict(profile='selected-api-blocked-v1',receipt=receipt,tests='Native evidence unavailable; no passes inferred.'));write_export(self.dir/'report.json',report_raw)
        name='api-report-'+self.p.run_id+'.json';write_export(self.s._path(name),report_raw)
        result=dict(packet_digest=self.digest,run_id=self.p.run_id,report_file=name,report_digest=proposal_digest(report_raw),evidence_directory=str(self.dir),failure=failure,requests=self.dispatches,execution='finished' if native and not failure else 'blocked')
        write_export(self.s._path('api-result-'+self.p.run_id+'.json'),proposal_bytes(result));return result
