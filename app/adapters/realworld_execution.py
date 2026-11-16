"""One exact owned API operation, immutable custody and selected M3 handoff.

Reuses M0/M2-R authority guards, M2 bytes, M4 usage accounting and M3 accounting.
This new family never changes old synthetic/guest dispatchers or grants.
"""
from __future__ import annotations
import base64,hashlib,json,os,queue,re,secrets,subprocess,threading,time
from pathlib import Path
from uuid import uuid4
from app.api_execution_contracts import APIExecutionPacketV1
from app.core.baseline_files import read_bounded,write_export,validate_path
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.lifecycle_service import authority_guards
from app.core.lifecycle_policy import sum_usage
from app.lifecycle_contracts import UsageV1
from app.core import package_review_service as reviews
from app.selected_artifact_contracts import parse_package
from app.core.scenario_intent import resolve_design_evidence
from app.product_contracts import ProductError

IMAGE='sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b'
ROOT=Path(__file__).resolve().parents[2]

def file_digest(path):return proposal_digest(read_bounded(path))

def asset_digest():
    paths=list((ROOT/'app').rglob('*.py'))+list((ROOT/'app/adapters/realworld_worker').glob('*.mjs'))+list((ROOT/'app/templates').rglob('*.txt'))
    paths += [ROOT/'playwright_project/package.json',ROOT/'playwright_project/package-lock.json']
    return proposal_digest(proposal_bytes({p.relative_to(ROOT).as_posix():file_digest(p) for p in sorted(paths)}))

PACKAGE_BOUND_QUALIFICATION='package-bound-api-qualification-v2'


def qualification_directory(q):
    directory=q.get('evidence_directory','tmp/api-run-20261110')
    if not isinstance(directory,str):raise ProductError('API_QUALIFICATION_PATH')
    logical=Path(directory)
    if logical.is_absolute() or '..' in logical.parts or not logical.parts or logical.parts[0]!='tmp':raise ProductError('API_QUALIFICATION_PATH')
    base=(ROOT/logical).resolve()
    if not base.is_relative_to((ROOT/'tmp').resolve()):raise ProductError('API_QUALIFICATION_PATH')
    validate_path(ROOT/logical/'containment.probe')
    return base


def qualification_assets(q):
    # Historical packets keep their paths. New packets bind fresh assets beside
    # their exact-package evidence; they cannot relabel historical mode results.
    if q.get('profile')==PACKAGE_BOUND_QUALIFICATION:
        directory=qualification_directory(q)
        return directory/'qualification',directory/'runtime-manifest.json'
    if q.get('profile') not in (None,'owned-selected-api-worker-v1'):
        raise ProductError('API_QUALIFICATION_PROFILE')
    return ROOT/'tmp/api-run-20261110/qualification',ROOT/'tmp/api-run-20261110/runtime-manifest.json'


def verify_runtime_assets(q,package,expected_digest):
    base,manifest_path=qualification_assets(q)
    if file_digest(manifest_path)!=expected_digest:raise ProductError('API_RUNTIME_CHANGED')
    manifest=json.loads(read_bounded(manifest_path))
    if {path.relative_to(base).as_posix() for path in base.rglob('*') if path.is_file()}!=set(manifest['files']):
        raise ProductError('API_RUNTIME_INVENTORY_CHANGED')
    for name,expected in manifest['files'].items():
        logical=Path(name)
        if logical.is_absolute() or '..' in logical.parts:raise ProductError('API_RUNTIME_PATH')
        path=validate_path(base/logical,exists=True)
        if not path.is_relative_to(base.resolve()):raise ProductError('API_RUNTIME_PATH')
        if hashlib.sha256(path.read_bytes()).hexdigest()!=expected:raise ProductError('API_RUNTIME_CHANGED')
    # A self-consistent runtime manifest alone cannot bind the mounted code to
    # the approved package. Compare every payload and reject additional files.
    from app.artifact_contracts import decode_payload
    expected={payload.path:decode_payload(payload.content_base64) for payload in package.payloads}
    actual={path.relative_to(base/'package').as_posix() for path in (base/'package').rglob('*') if path.is_file()}
    if actual!=set(expected):raise ProductError('API_MOUNTED_PACKAGE_CHANGED')
    for name,raw in expected.items():
        if read_bounded(base/'package'/name)!=raw:raise ProductError('API_MOUNTED_PACKAGE_CHANGED')
    return base


def verify_qualification_evidence(q):
    modes=('typecheck','boundary','pipe','pipe_limits','list','good','fail','interrupted')
    required={'qualification-'+mode+'.json' for mode in modes}|{'metadata-preflight.json','focused-verification.json'}
    if set(q.get('evidence_digests',{}))!=required:raise ProductError('API_QUALIFICATION_INCOMPLETE')
    base=qualification_directory(q)
    for name,digest in q['evidence_digests'].items():
        if file_digest(base/name)!=digest:raise ProductError('API_QUALIFICATION_EVIDENCE_CHANGED')
    for mode in modes:
        record=json.loads(read_bounded(base/('qualification-'+mode+'.json')))
        if q.get('profile')==PACKAGE_BOUND_QUALIFICATION and any(
            not q.get(key) or record.get(key)!=q[key] for key in ('package_digest','runtime_digest','assets_digest')):
            raise ProductError('API_QUALIFICATION_SUBJECT_CHANGED')
        if record.get('mode')!='qualify_'+mode:raise ProductError('API_QUALIFICATION_MODE')
        if mode in ('typecheck','list') and (record['requests'] or record['exit']['code']!=0):raise ProductError('API_QUALIFICATION_FAILED')
        if mode in ('boundary','pipe','pipe_limits') and not record['ok']:raise ProductError('API_QUALIFICATION_FAILED')
        if mode=='good' and (record['requests']!=11 or record['exit']['code']!=0 or record['report']['stats']['expected']!=6):raise ProductError('API_QUALIFICATION_FAILED')
        if mode=='fail' and (record['requests']!=6 or record['exit']['code']!=1 or record['report']['stats']['skipped']!=2):raise ProductError('API_QUALIFICATION_FAILED')
        if mode=='interrupted' and (record['requests']!=6 or not record['interrupted'] or record['exit']['code']==0):raise ProductError('API_QUALIFICATION_FAILED')
    focused=json.loads(read_bounded(base/'focused-verification.json'))
    if focused['failures'] or focused['errors'] or focused['skips'] or not focused['source_unchanged']:raise ProductError('API_QUALIFICATION_FAILED')

def _missing_resource(args,stderr):
    """Accept only an explicit absence of the exact inspected Docker resource."""
    if not args:return False
    name=args[-1].encode()
    message=stderr.strip()
    if args[:2]==['volume','inspect']:
        return message==b'Error response from daemon: get '+name+b': no such volume'
    if args[:2]==['container','inspect'] or args[0]=='inspect':
        return message in (
            b'Error response from daemon: No such container: '+name,
            b'Error: No such object: '+name,
        )
    return False


def docker(args,*,private=None,seconds=15,missing=False):
    environment={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP','USERPROFILE')}
    environment['DOCKER_HOST']='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
    try:
        p=subprocess.run(['docker',*args],input=private,capture_output=True,timeout=seconds,env=environment)
        if p.returncode:
            if missing and _missing_resource(args,p.stderr):return None
            raise ProductError('API_DOCKER_OPERATION_FAILED')
        if len(p.stdout)>2*1024*1024:raise ProductError('API_OUTPUT_LIMIT')
        return p.stdout
    except (OSError,subprocess.TimeoutExpired):raise ProductError('API_PROCESS_UNCERTAIN') from None


class APIExecution:
    def __init__(self,workspace):self.workspace=workspace

    def _path(self,name):return self.workspace.path(name)

    def authority(self,p):
        r=reviews.assess_package_review(self.workspace.reviews,self.workspace.baseline,p.package_digest)
        if (not r.package_review_effective or r.subject.project_id!=p.project_id or r.subject.plan_digest!=p.plan_digest
            or r.subject.baseline_digest!=p.baseline_digest or r.baseline_review.project_sequence!=p.m0_project_sequence
            or r.baseline_approval_sequence!=p.m0_approval_sequence
            or r.parent_plan_approval_sequence!=p.m1_approval_sequence or r.latest_decision_sequence!=p.m2_approval_sequence):
            raise ProductError('API_EXECUTION_AUTHORITY_CHANGED')
        package=parse_package(self.workspace.reviews.export_subject('package',p.package_digest))
        if package.qualification.selection_digest!=p.selection_digest:raise ProductError('API_SELECTION_CHANGED')
        from app.artifact_contracts import decode_payload
        environment=json.loads(next(decode_payload(x.content_base64) for x in package.payloads if x.path=='data/environment.proposed.json'))
        if environment.get('schema_version')!=getattr(self,'environment_schema_version',1):raise ProductError('API_APPLICATION_PROFILE_MISMATCH')
        return package

    def prepare(self,qualification_path,package_digest):
        from app.selected_plan_contracts import parse_plan
        q=json.loads(read_bounded(qualification_path))
        if (not q.get('qualified') or q.get('assets_digest')!=asset_digest()
            or q.get('package_digest')!=package_digest or q.get('source')!='host_observed_controlled_qualification'):
            raise ProductError('API_QUALIFICATION_REQUIRED')
        verify_qualification_evidence(q)
        view=self.workspace.reviews.snapshot()
        current=view.subject('package',package_digest)
        r=reviews.assess_package_review(self.workspace.reviews,self.workspace.baseline,current.subject.subject_digest)
        if not r.package_review_effective:raise ProductError('API_PACKAGE_NOT_REVIEWED')
        package=parse_package(current.canonical_content)
        verify_runtime_assets(q,package,q['runtime_digest'])
        rid=str(uuid4());name='ats-api-'+rid[:12]
        p=APIExecutionPacketV1(schema_version=1,profile='owned-selected-api-worker-v1',project_id=r.subject.project_id,
            run_id=rid,attempt_id=str(uuid4()),fixture_id=str(uuid4()),baseline_digest=r.subject.baseline_digest,
            plan_digest=r.subject.plan_digest,selection_digest=package.qualification.selection_digest,package_digest=package.digest,
            m0_project_sequence=r.baseline_review.project_sequence,m0_approval_sequence=r.baseline_approval_sequence,
            m1_approval_sequence=r.parent_plan_approval_sequence,m2_approval_sequence=r.latest_decision_sequence,
            image_digest=IMAGE,target_name=name+'-target',worker_name=name+'-worker',data_volume=name+'-data',
            origin='http://realworld-api:3000',transport='network-none-loopback-private-docker-exec-v1',
            runtime_digest=q['runtime_digest'],assets_digest=q['assets_digest'],qualification_digest=proposal_digest(proposal_bytes(q)),
            request_ceiling=13,setup_requests=2,functional_requests=11,seconds=240,cpu_per_container=1,
            memory_per_container=1073741824,pids_per_container=128,no_retry=True,preserve_volumes=True,synthetic_identities_only=True,
            mutations=('register_a','register_b','login_a','login_b','create_article','deny_b_delete','deny_b_update','owner_delete'))
        raw=proposal_bytes(p);digest=proposal_digest(raw)
        write_export(self._path('api-packet-'+digest[7:]+'.json'),raw)
        write_export(self._path('api-qualification-'+p.run_id+'.json'),proposal_bytes(q))
        return p,digest

    def authorize(self,digest,context):
        # Only the explicit trusted operator command calls this after exact consent.
        if context!=self.workspace.reviews.local_context():raise ProductError('API_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest)
        with authority_guards(self.workspace.baseline,self.workspace.reviews):
            self.authority(p);self.verify_assets(p)
            path=self._path('api-authority-'+p.run_id+'.json')
            raw=proposal_bytes(dict(profile=p.profile,packet_digest=digest,run_id=p.run_id,
                review_store_id=context.store_id,scope='one setup, one functional run, bounded inspection and stop; no resend',
                expires_at_epoch=time.time()+1800))
            write_export(path,raw)
        return json.loads(raw)

    def packet(self,digest):
        if not re.fullmatch(r'sha256:[a-f0-9]{64}',digest):raise ProductError('API_INVALID_PACKET')
        raw=read_bounded(self._path('api-packet-'+digest[7:]+'.json'))
        if proposal_digest(raw)!=digest:raise ProductError('API_PACKET_INTEGRITY')
        return APIExecutionPacketV1.model_validate(json.loads(raw))

    def verify_assets(self,p):
        if asset_digest()!=p.assets_digest:raise ProductError('API_ASSET_CHANGED')
        q=json.loads(read_bounded(self._path('api-qualification-'+p.run_id+'.json')))
        if proposal_digest(proposal_bytes(q))!=p.qualification_digest or not q['qualified']:raise ProductError('API_QUALIFICATION_CHANGED')
        verify_qualification_evidence(q)
        if q.get('package_digest')!=p.package_digest or q.get('runtime_digest')!=p.runtime_digest or q.get('assets_digest')!=p.assets_digest:
            raise ProductError('API_QUALIFICATION_SUBJECT_CHANGED')
        package=parse_package(self.workspace.reviews.export_subject('package',p.package_digest))
        verify_runtime_assets(q,package,p.runtime_digest)
        return q

    def replay(self,digest):
        p=self.packet(digest)
        result_path=self._path('api-result-'+p.run_id+'.json')
        if not result_path.exists():
            recovery=self._path('api-recovery-'+p.run_id+'.json')
            if recovery.exists():return json.loads(read_bounded(recovery))
            return dict(packet_digest=digest,run_id=p.run_id,
                execution='uncertain' if self._path('api-claim-'+p.run_id+'.json').exists() else 'not_started',
                rule='Inspection never dispatches; a consumed claim without results cannot be retried.')
        result=json.loads(read_bounded(result_path))
        if result['packet_digest']!=digest:raise ProductError('API_RESULT_INTEGRITY')
        report=read_bounded(self._path(result['report_file']))
        if proposal_digest(report)!=result['report_digest']:raise ProductError('API_RESULT_INTEGRITY')
        return result

    def cancel(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('API_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest);path=self._path('api-cancel-'+p.run_id+'.json')
        if path.exists():return json.loads(read_bounded(path))
        record=dict(packet_digest=digest,run_id=p.run_id,requested_at_epoch=time.time(),
            rule='Stop admission and processes; dispatched mutations may remain uncertain. No cleanup DELETE or resend.')
        write_export(path,proposal_bytes(record));return record

    def recover(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('API_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest)
        if not self._path('api-claim-'+p.run_id+'.json').exists():raise ProductError('API_NOT_CLAIMED')
        if self._path('api-recovery-'+p.run_id+'.json').exists():return self.replay(digest)
        if self._path('api-result-'+p.run_id+'.json').exists():
            cached=self.replay(digest)
            if cached.get('failure')!='API_STOP_UNCONFIRMED':return cached
        self.cancel(digest,context)
        view=object.__new__(_Run);view.p=p;view.container_ids={};stopped=[]
        for role,name in [('target',p.target_name),('worker',p.worker_name)]:
            raw=docker(['inspect','--format','{{.Id}}',name],missing=True)
            if raw:view.container_ids[role]=raw.decode().strip()
        for role in ('worker','target'):
            identifier=view.container_ids.get(role)
            if identifier:
                view.inspect(identifier)  # Exact run label/image/mount policy before stop.
                docker(['stop','--time','5',identifier],seconds=10)
                observed=view.inspect(identifier)
                if observed['running']:raise ProductError('API_STOP_UNCONFIRMED')
                stopped.append(dict(role=role,**observed))
        record=dict(packet_digest=digest,run_id=p.run_id,execution='uncertain_stopped',stopped=stopped,
            rule='No application HTTP, reseeding, deletion, retry or passing result inferred; original claim/evidence retained.')
        write_export(self._path('api-recovery-'+p.run_id+'.json'),proposal_bytes(record));return record

    def execute(self,digest):
        p=self.packet(digest)
        if self._path('api-result-'+p.run_id+'.json').exists():return self.replay(digest)
        if self._path('api-claim-'+p.run_id+'.json').exists():raise ProductError('API_RUN_UNCERTAIN_NO_RESEND')
        authority=json.loads(read_bounded(self._path('api-authority-'+p.run_id+'.json')))
        if (authority['packet_digest']!=digest or authority['run_id']!=p.run_id
            or authority['review_store_id']!=self.workspace.binding.review_store_id
            or authority['expires_at_epoch']<=time.time()):raise ProductError('API_EXECUTION_GRANT_REQUIRED')
        with authority_guards(self.workspace.baseline,self.workspace.reviews):
            package=self.authority(p);self.verify_assets(p)
            write_export(self._path('api-claim-'+p.run_id+'.json'),proposal_bytes(dict(packet_digest=digest,run_id=p.run_id,
                started_epoch=time.time(),rule='Single use; a claim without a result is uncertain and must never resend.')))
        return self._run(p,package,digest)

    def _run(self,p,package,digest):return _Run(self,p,package,digest).run()


class _Run:
    def __init__(self,service,p,package,digest):
        self.s,self.p,self.package,self.digest=service,p,package,digest
        self.runtime_base,_=qualification_assets(service.verify_assets(p))
        self.started=time.monotonic();self.calls=[];self.dispatches=0;self.container_ids={};self.values={};self.secrets=[];self.captures={}
        self.private_root=getattr(self,'artifact_root',ROOT/'tmp/api-run-20261110');self.worker=None;self.blocked=False;self.stats=[]
        validate_path(self.private_root/'containment.probe')
        self.dir=self.private_root/p.run_id
        if not self.dir.resolve().is_relative_to(self.private_root.resolve()) or not self.private_root.resolve().is_relative_to(ROOT.resolve()):raise ProductError('API_ARTIFACT_PATH')
        self.dir.mkdir(mode=0o700);validate_path(self.dir/'receipt.probe')
        self.load_design()

    def load_design(self):
        service,p=self.s,self.p
        from app.selected_plan_contracts import parse_plan
        parent=parse_plan(service.workspace.reviews.export_subject('plan',p.plan_digest))
        evidence=resolve_design_evidence(parent.design,service.workspace.snapshot(p.baseline_digest))
        scenarios={x.scenario_key:x for x in evidence.proposal.scenarios if x.evidence=='api'}
        pending=set(scenarios);order=[]
        while pending:
            ready=sorted(k for k in pending if not set(scenarios[k].after)&pending)
            if not ready:raise ProductError('API_DAG_INVALID')
            order+=ready;pending.difference_update(ready)
        self.steps=[step for key in order for step in scenarios[key].steps]
        scenario_ids={s.scenario_key:s.scenario_id for s in parent.scenarios}
        self.step_owners=[scenario_ids[key] for key in order for step in scenarios[key].steps]
        self.ops={op.key:op for op in evidence.grounding.operations}
        self.design_bindings={b.key:b for b in evidence.grounding.bindings}

    def save(self,name,value):
        raw=proposal_bytes(value);self.assert_private_free(raw)
        write_export(self.dir/name,raw);return proposal_digest(raw)

    def assert_private_free(self,raw):
        from urllib.parse import quote
        for value in self.secrets:
            for encoded in (value.encode(),base64.b64encode(value.encode()),value.encode().hex().encode(),quote(value,safe='').encode()):
                if encoded in raw:raise ProductError('API_PRIVATE_EVIDENCE_REJECTED')
        def walk(value):
            if isinstance(value,dict):
                for item in value.values():walk(item)
            elif isinstance(value,list):
                for item in value:walk(item)
            elif isinstance(value,str) and len(value)<=2*1024*1024:
                try:decoded=base64.b64decode(value,validate=True)
                except (ValueError,TypeError):return
                for secret in self.secrets:
                    if secret.encode() in decoded:raise ProductError('API_PRIVATE_EVIDENCE_REJECTED')
        try:document=json.loads(raw)
        except (ValueError,UnicodeError):document=None
        walk(document)

    def check(self):
        if time.monotonic()-self.started>self.p.seconds:raise ProductError('API_DEADLINE')
        if self.s._path('api-cancel-'+self.p.run_id+'.json').exists():raise ProductError('API_CANCELLED')
        if self.blocked:raise ProductError('API_UNCERTAIN_NO_FURTHER_SEND')
        if asset_digest()!=self.p.assets_digest:raise ProductError('API_ASSET_CHANGED')
        grant=json.loads(read_bounded(self.s._path('api-authority-'+self.p.run_id+'.json')))
        if grant['packet_digest']!=self.digest or grant['expires_at_epoch']<=time.time():raise ProductError('API_EXECUTION_GRANT_EXPIRED')
        self.s.authority(self.p)

    def inspect(self,identifier):
        value=json.loads(docker(['inspect',identifier]))[0]
        if (value['Image']!=self.p.image_digest or value['HostConfig']['NetworkMode']!='none'
            or not value['HostConfig']['ReadonlyRootfs'] or value['HostConfig']['CapDrop']!=['ALL']
            or value['HostConfig']['Privileged'] or value['HostConfig']['PidMode']=='host'
            or value['HostConfig']['MemorySwap']!=self.p.memory_per_container
            or not any(s.startswith('no-new-privileges') for s in value['HostConfig']['SecurityOpt'])
            or value['Config']['User'] not in ('node','1000','1000:1000') or value['HostConfig'].get('PortBindings')
            or value['HostConfig'].get('PublishAllPorts')
            or any(value['NetworkSettings'].get('Ports',{}).values())
            or value['HostConfig']['Memory']!=self.p.memory_per_container or value['HostConfig']['PidsLimit']!=128
            or value['HostConfig']['NanoCpus']!=1000000000 or value['HostConfig']['LogConfig']['Type']!='none'
            or value['Config']['Labels'].get('ats.run')!=self.p.run_id):raise ProductError('API_CONTAINER_POLICY_MISMATCH')
        allowed={'/data','/app/ats-exec-pipe.mjs','/app/ats-api-entry.mjs'} if identifier==self.container_ids.get('target') else {'/work/package','/work/package/node_modules','/opt/supervisor.mjs'}
        if {m['Destination'] for m in value['Mounts'] if m['Type']!='tmpfs'}!=allowed:raise ProductError('API_UNAPPROVED_MOUNT')
        for mount in value['Mounts']:
            if mount['Type']=='bind' and mount['RW']:raise ProductError('API_WRITABLE_HOST_MOUNT')
            if mount['Destination']=='/data' and mount.get('Name')!=self.p.data_volume:raise ProductError('API_VOLUME_IDENTITY')
        return dict(id=value['Id'],image=value['Image'],network='none',readonly=True,pids=128,memory=1073741824,
            cpu=1,capabilities=[],log_driver='none',running=value['State']['Running'],exit_code=value['State']['ExitCode'])

    def options(self):return ['--pull','never','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
        '--pids-limit','128','--memory','1g','--memory-swap','1g','--cpus','1','--log-driver','none',
        '--label','ats.run='+self.p.run_id,'--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=128m,mode=1777']

    def resolve(self,value):
        if isinstance(value,str) and value.startswith('$'):return self.captures.get(value[1:],self.values.get(value[1:]))
        if isinstance(value,dict):return {k:self.resolve(v) for k,v in value.items()}
        if isinstance(value,list):return [self.resolve(v) for v in value]
        return value

    @staticmethod
    def field(body,path):
        value=body
        for key,index in re.findall(r'([A-Za-z_]\w*)|\[(\d+)\]',path):
            try:value=value[key] if key else value[int(index)]
            except (KeyError,TypeError,IndexError):return None
        return value

    def send(self,request,step=None):
        with authority_guards(self.s.workspace.baseline,self.s.workspace.reviews):
            self.check()
            if self.dispatches>=13:raise ProductError('API_REQUEST_BUDGET')
            n=self.dispatches+1
            write_export(self.dir/f'call-{n:02}.claim.json',proposal_bytes(dict(ordinal=n,method=request['method'],path=request['path'],
                effect='state-changing' if request['method']!='GET' else 'read',unknown_until_receipt=True)))
            self.dispatches=n
            started=time.monotonic()
            raw=docker(['exec','-i','--user','3000:3000',self.container_ids['target'],'node','/app/ats-exec-pipe.mjs'],
                private=proposal_bytes(request),seconds=min(12,self.p.seconds-(time.monotonic()-self.started)))
            response=json.loads(raw);body=json.loads(response['body']) if response['body'] else None
            for token in (self.field(body,'user.token'),):
                if isinstance(token,str) and token:self.secrets.append(token)
            checks=[]
            if step:
                checks.append(dict(kind='status',expected=step.status,observed=response['status'],passed=response['status']==step.status))
                for check in step.checks:
                    actual=self.field(body,check.path);expected=self.resolve(check.value)
                    valid=actual==expected if check.operator=='eq' else bool(actual) and isinstance(actual,str) if check.operator=='nonempty' else actual is None if check.operator=='absent' else expected in actual if isinstance(actual,(str,list)) and expected is not None else False
                    checks.append(dict(path=check.path,operator=check.operator,expected=True if check.operator=='nonempty' else expected,
                        observed=bool(actual) and isinstance(actual,str) if check.operator=='nonempty' else actual,passed=bool(valid)))
                if all(c['passed'] for c in checks):
                    for alias,path in step.saves.items():
                        value=self.field(body,path)
                        if not isinstance(value,str) or not value:self.blocked=True
                        else:self.captures[alias]=value
                else:self.blocked=True
            receipt=dict(ordinal=n,method=request['method'],path=request['path'],status=response['status'],checks=checks,
                transport_ms=round((time.monotonic()-started)*1000,3),response_bytes=len(response['body'].encode()),
                actor=step.actor if step else 'synthetic_provisioning',session_bound=step.session is not None if step else False,
                scenario_id=self.step_owners[n-3] if step else None)
            self.calls.append(receipt);self.save(f'call-{n:02}.receipt.json',receipt)
            return response,body

    def dataset(self):
        return json.loads(docker(['exec','--user','1000:1000',self.container_ids['target'],'bun','/app/ats/state.mjs']))

    def handle(self,value):
        n=len(self.calls)-2
        if value.get('kind')!='request' or value.get('id')!=n+1 or n>=11:raise ProductError('API_PROTOCOL_SEQUENCE')
        step=self.steps[n];op=self.ops[step.operation]
        from urllib.parse import quote
        path=op.route.replace('{resource}',quote(self.captures[step.resource],safe="~!*'()-._")) if step.resource else op.route
        expected=dict(method=op.method,path=path,authorization='Token '+self.captures[step.session] if step.session else None,
            body=self.resolve(step.payload))
        request={k:value.get(k) for k in expected}
        if request!=expected:raise ProductError('API_ACTOR_OPERATION_BINDING_DENIED')
        response,_=self.send(request,step)
        return dict(kind='response',id=value['id'],**response)

    def run(self):
        result=None;failure=None;initial=None;final=None;native=None
        try:
            for kind,name in [('container',self.p.target_name),('container',self.p.worker_name),('volume',self.p.data_volume)]:
                if docker([kind,'inspect',name],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
            self.check();docker(['volume','create','--label','ats.run='+self.p.run_id,self.p.data_volume])
            target=docker(['create','--name',self.p.target_name,*self.options(),
                '--mount',f'type=volume,source={self.p.data_volume},target=/data',
                '--mount',f'type=bind,source={ROOT/"app/adapters/realworld_worker/pipe.mjs"},target=/app/ats-exec-pipe.mjs,readonly',
                '--mount',f'type=bind,source={ROOT/"app/adapters/realworld_worker/target-entry.mjs"},target=/app/ats-api-entry.mjs,readonly',
                '--entrypoint','/usr/local/bin/node',self.p.image_digest,'/app/ats-api-entry.mjs']).decode().strip()
            if not re.fullmatch('[a-f0-9]{64}',target):raise ProductError('API_CONTAINER_ID')
            self.container_ids['target']=target;self.save('target-created.json',self.inspect(target))
            self.check();docker(['start',target]);ready=json.loads(docker(['exec','--user','3000:3000',target,'node','/app/ats-exec-pipe.mjs','ready']))
            if not ready['ready']:raise ProductError('API_TARGET_NOT_READY')
            empty=self.dataset()
            if empty['table_counts']!={'User':0,'Article':0,'Comment':0,'Tag':0}:raise ProductError('API_DATASET_NOT_FRESH')
            self.save('initial-empty-dataset.json',empty)
            suffix=self.p.run_id[:12]
            self.values=dict(a_email=secrets.token_hex(12)+'@fixture.invalid',a_password=secrets.token_hex(24),a_username='ats_'+suffix+'_a',
                b_email=secrets.token_hex(12)+'@fixture.invalid',b_password=secrets.token_hex(24),b_username='ats_'+suffix+'_b',
                title='ATS API '+self.p.run_id,description='Disposable approved API run',body='Synthetic body '+self.p.run_id,
                changed_body='Attempted nonowner change '+self.p.run_id)
            self.secrets += [self.values[k] for k in ('a_email','a_password','b_email','b_password')]
            for actor in ('a','b'):
                response,body=self.send(dict(method='POST',path='/api/users',authorization=None,
                    body=dict(user=dict(email=self.values[actor+'_email'],password=self.values[actor+'_password'],username=self.values[actor+'_username']))))
                if response['status']!=201 or self.field(body,'user.username')!=self.values[actor+'_username']:raise ProductError('API_SETUP_FAILED')
            initial=self.dataset();self.save('provisioned-dataset.json',initial)
            if initial['table_counts']!={'User':2,'Article':0,'Comment':0,'Tag':0}:raise ProductError('API_FIXTURE_IDENTITY_FAILED')
            base=self.runtime_base
            args=['run','-i','--name',self.p.worker_name,*self.options(),'--user','1000:1000','--add-host','realworld-api:127.0.0.1',
                '--tmpfs','/run/ats-api:rw,noexec,nosuid,nodev,size=1m,uid=1000,gid=1000,mode=0700']
            for source,target_path in [(base/'package','/work/package'),(base/'runtime/node_modules','/work/package/node_modules'),
                (ROOT/'app/adapters/realworld_worker/supervisor.mjs','/opt/supervisor.mjs')]:args+=['--mount',f'type=bind,source={source},target={target_path},readonly']
            args+=['--entrypoint','/usr/local/bin/node',self.p.image_digest,'/opt/supervisor.mjs','live']
            env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP','USERPROFILE')}
            env['DOCKER_HOST']='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
            self.check();self.worker=subprocess.Popen(['docker',*args],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env)
            self.worker.stdin.write(proposal_bytes(dict(kind='input',run_id=self.p.run_id,fixture_id=self.p.fixture_id,origin=self.p.origin,values=self.values))+b'\n');self.worker.stdin.flush()
            messages=queue.Queue(maxsize=2)
            def read():
                try:
                    while True:
                        line=self.worker.stdout.readline(2*1024*1024+1)
                        if not line:messages.put(None);break
                        if len(line)>2*1024*1024:messages.put(None);break
                        messages.put(json.loads(line))
                except Exception:messages.put(None)
            threading.Thread(target=read,daemon=True).start()
            while True:
                self.check() if not self.blocked else None
                if self.s._path('api-cancel-'+self.p.run_id+'.json').exists():raise ProductError('API_CANCELLED')
                if time.monotonic()-self.started>self.p.seconds:raise ProductError('API_DEADLINE')
                try:value=messages.get(timeout=1)
                except queue.Empty:continue
                if value is None:raise ProductError('API_WORKER_UNCERTAIN')
                if value.get('kind')=='result':native=value;break
                if 'worker' not in self.container_ids:
                    identifier=docker(['inspect','--format','{{.Id}}',self.p.worker_name]).decode().strip()
                    self.container_ids['worker']=identifier;self.save('worker-running.json',self.inspect(identifier))
                    samples=docker(['stats','--no-stream','--format','{{json .}}',identifier,self.container_ids['target']],seconds=10)
                    self.stats=[dict(source='host_docker_stats_single_sample',**json.loads(line)) for line in samples.splitlines()]
                reply=self.handle(value)
                self.worker.stdin.write(proposal_bytes(reply)+b'\n');self.worker.stdin.flush()
            self.worker.stdin.close();self.worker.wait(timeout=15)
            if native.get('interrupted') or native['exit']['code'] is None:failure='API_WORKER_INTERRUPTED'
            final=self.dataset();self.save('final-dataset.json',final)
        except Exception as exc:
            failure=getattr(exc,'code','API_UNCERTAIN_FAILURE')
        finally:
            for kind in ('worker','target'):
                identifier=self.container_ids.get(kind)
                if not identifier and kind=='worker' and self.worker is not None:
                    try:identifier=docker(['inspect','--format','{{.Id}}',self.p.worker_name],missing=True)
                    except ProductError:identifier=None
                    if identifier:
                        identifier=identifier.decode().strip()
                        try:self.inspect(identifier)  # Verify this run's ownership before adopting by name.
                        except ProductError:identifier=None
                        if identifier:self.container_ids[kind]=identifier
                if identifier:
                    try:
                        docker(['stop','--time','5',identifier],seconds=10)
                        observed=self.inspect(identifier)
                        if observed['running']:raise ProductError('API_STOP_UNCONFIRMED')
                        self.save(kind+'-stopped.json',observed)
                    except ProductError:failure=failure or 'API_STOP_UNCONFIRMED'
                if kind=='worker' and final is None and self.container_ids.get('target'):
                    try:
                        final=self.dataset();self.save('last-observed-dataset.json',final)
                    except ProductError:final=dict(observation='unavailable',quality='unknown')
            if self.worker and self.worker.poll() is None:self.worker.kill();self.worker.wait(timeout=5)
        elapsed=round((time.monotonic()-self.started)*1000,3)
        receipt=dict(schema_version=1,profile=self.p.profile,source='owned_realworld_worker',run_id=self.p.run_id,attempt_id=self.p.attempt_id,
            baseline_digest=self.p.baseline_digest,plan_digest=self.p.plan_digest,selection_digest=self.p.selection_digest,
            package_digest=self.p.package_digest,packet_digest=self.digest,environment=self.p.model_dump(mode='json'),
            container_ids=self.container_ids,calls=self.calls,initial_dataset=initial,final_dataset=final,elapsed_ms=elapsed,
            dataset_quality='quiescent_after_runner_report' if native and not failure else 'last_observed_uncertain',
            resource_samples=self.stats,worker_measurements={k:native.get(k) for k in ('elapsed_ms','stdout_bytes','stderr_bytes','node_version')} if native else None,
            assurance_limits='Scoped Docker namespace/process/transport qualification; not complete sandbox or VM-escape assurance.',
            termination=dict(status='completed' if native and not failure else 'infrastructure_failed',
                exit_code=native['exit']['code'] if native and not failure else None),failure=failure,
            attempted_requests=self.dispatches,uncertain_requests=[n for n in range(1,self.dispatches+1) if not (self.dir/f'call-{n:02}.receipt.json').exists()],
            usage=sum_usage((UsageV1(),UsageV1(runtime_ms=int(elapsed)))).model_dump(mode='json'))
        self.save('worker-receipt.json',receipt)
        if native and native.get('report'):
            raw=proposal_bytes(native['report']);self.assert_private_free(raw);write_export(self.dir/'playwright.json',raw)
            from app.core.selected_api_results import reconcile_selected_api,render_report
            try:
                report=reconcile_selected_api(read_bounded(self.s.workspace.path('baseline-'+self.p.baseline_digest[7:]+'.json')),
                    self.s.workspace.reviews.export_subject('plan',self.p.plan_digest),self.s.workspace.reviews.export_subject('package',self.p.package_digest),raw,receipt)
                self.save('report.json',report);write_export(self.dir/'REPORT.md',render_report(report))
                report_raw=proposal_bytes(report)
            except Exception as exc:
                failure='API_M3_INGESTION_FAILED'
                report_raw=proposal_bytes(dict(profile='selected-api-blocked-v1',receipt=receipt,
                    failure=failure,code=getattr(exc,'code','UNKNOWN_M3_ERROR'),runner_evidence='playwright.json retained unchanged; no passes inferred'))
                write_export(self.dir/'report.json',report_raw)
        else:
            report_raw=proposal_bytes(dict(profile='selected-api-blocked-v1',receipt=receipt,tests='Native runner evidence unavailable; no passes inferred.'))
            write_export(self.dir/'report.json',report_raw)
        # Publish the durable product reference only after immutable evidence exists.
        report_file='api-report-'+self.p.run_id+'.json';write_export(self.s._path(report_file),report_raw)
        result=dict(packet_digest=self.digest,run_id=self.p.run_id,report_file=report_file,report_digest=proposal_digest(report_raw),
            evidence_directory=str(self.dir),failure=failure,requests=self.dispatches,execution='finished' if native and not failure else 'blocked')
        write_export(self.s._path('api-result-'+self.p.run_id+'.json'),proposal_bytes(result));return result
