"""Configured V3 of the existing API lifecycle; no named application adapter.

Existing M0/M1/package reviews, local authority, single-use claims, private pipe,
isolated worker and M3 remain the product workflow. No provider effects occur here.
"""
import json,os,queue,re,secrets,subprocess,threading,time
from pathlib import Path
from uuid import uuid4
from app.adapters.realworld_execution import APIExecution,_Run,docker
from app.core.profile_api_runtime import ROOT,SCRIPTS,IMAGE,digest_file,host_assets_digest,target_for,verify_qualification
from app.profile_execution_contracts import ProfileExecutionPacketV3
from app.core.baseline_files import read_bounded,write_export,validate_path
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.lifecycle_service import authority_guards
from app.selected_artifact_contracts import parse_package
from app.artifact_contracts import decode_payload
from app.product_contracts import ProductError


def exact_mount_source(actual,expected):
    value=str(Path(expected).resolve()).replace('\\','/').lower();allowed={value}
    if re.fullmatch(r'[a-z]:/.*',value):allowed.add('/run/desktop/mnt/host/'+value[0]+value[2:])
    return isinstance(actual,str) and actual.replace('\\','/').lower() in allowed


class ProfileAPIExecution(APIExecution):
    environment_schema_version=3

    def authority(self,p):
        package=super().authority(p)
        environment=json.loads(next(decode_payload(x.content_base64) for x in package.payloads if x.path=='data/environment.proposed.json'))
        if (environment.get('application_profile_id'),environment.get('application_profile_digest'),environment.get('origin'))!=(p.application_profile_id,p.application_profile_digest,p.origin):
            raise ProductError('API_APPLICATION_PROFILE_MISMATCH')
        return package

    def prepare(self,qualification_path,package_digest):
        q=json.loads(read_bounded(qualification_path));package=parse_package(self.workspace.reviews.export_subject('package',package_digest))
        assets=verify_qualification(q,package);manifest=json.loads(read_bounded(assets/'runtime-manifest.json'))
        from app.core.package_review_service import assess_package_review
        r=assess_package_review(self.workspace.reviews,self.workspace.baseline,package_digest)
        if not r.package_review_effective:raise ProductError('API_PACKAGE_NOT_REVIEWED')
        profile,target=target_for(manifest['application_profile_id']);rid=str(uuid4());name='ats-profile-'+rid[:12]
        p=ProfileExecutionPacketV3(schema_version=3,profile='owned-profile-api-worker-v3',project_id=r.subject.project_id,
            run_id=rid,attempt_id=str(uuid4()),fixture_id=str(uuid4()),baseline_digest=r.subject.baseline_digest,plan_digest=r.subject.plan_digest,
            selection_digest=package.qualification.selection_digest,package_digest=package_digest,
            m0_project_sequence=r.baseline_review.project_sequence,m0_approval_sequence=r.baseline_approval_sequence,
            m1_approval_sequence=r.parent_plan_approval_sequence,m2_approval_sequence=r.latest_decision_sequence,
            image_digest=IMAGE,target_name=name+'-target',worker_name=name+'-worker',initializer_name=name+'-initializer',
            data_volume=name+'-data',runtime_volume=name+'-runtime',origin=f'http://api-target:{target.port}',
            runtime_digest=q['runtime_digest'],assets_digest=q['assets_digest'],qualification_digest=proposal_digest(proposal_bytes(q)),
            target_configuration_digest=manifest['target_configuration_digest'],program_digest=manifest['program_digest'],
            application_profile_id=profile.profile_id,application_profile_digest=target.application_profile_digest,
            request_ceiling=q['functional_requests'],setup_requests=0,functional_requests=q['functional_requests'],seconds=240,
            cpu_per_container=1,memory_per_container=1073741824,pids_per_container=128,no_retry=True,preserve_volumes=True,
            synthetic_identities_only=True,dependency_layout=q['selected_layout'])
        self.authority(p);raw=proposal_bytes(p);digest=proposal_digest(raw)
        write_export(self._path('api-packet-'+digest[7:]+'.json'),raw)
        write_export(self._path('api-qualification-'+rid+'.json'),proposal_bytes(q))
        return p,digest

    def packet(self,digest):
        if not re.fullmatch(r'sha256:[a-f0-9]{64}',digest):raise ProductError('API_INVALID_PACKET')
        raw=read_bounded(self._path('api-packet-'+digest[7:]+'.json'))
        if proposal_digest(raw)!=digest:raise ProductError('API_PACKET_INTEGRITY')
        return ProfileExecutionPacketV3.model_validate_json(raw)

    def verify_assets(self,p):
        if host_assets_digest()!=p.assets_digest:raise ProductError('API_ASSET_CHANGED')
        q=json.loads(read_bounded(self._path('api-qualification-'+p.run_id+'.json')))
        if (proposal_digest(proposal_bytes(q))!=p.qualification_digest or q.get('runtime_digest')!=p.runtime_digest
                or q.get('selected_layout')!=p.dependency_layout):raise ProductError('API_QUALIFICATION_CHANGED')
        directory=verify_qualification(q,self.authority(p));manifest=json.loads(read_bounded(directory/'runtime-manifest.json'))
        if (manifest['program_digest'],manifest['target_configuration_digest'])!=(p.program_digest,p.target_configuration_digest):
            raise ProductError('PROFILE_TARGET_CONFIGURATION_CHANGED')
        return q

    def _run(self,p,package,digest):return _ProfileRun(self,p,package,digest).run()

    def recover(self,digest,context):
        if context!=self.workspace.reviews.local_context():raise ProductError('API_LOCAL_OPERATOR_REQUIRED')
        p=self.packet(digest)
        if not self._path('api-claim-'+p.run_id+'.json').exists():raise ProductError('API_NOT_CLAIMED')
        if self._path('api-recovery-'+p.run_id+'.json').exists():return self.replay(digest)
        if self._path('api-result-'+p.run_id+'.json').exists() and self.replay(digest).get('failure')!='API_STOP_UNCONFIRMED':return self.replay(digest)
        self.cancel(digest,context);q=json.loads(read_bounded(self._path('api-qualification-'+p.run_id+'.json')))
        view=object.__new__(_ProfileRun);view.p=p;view.runtime_base=ROOT/q['assets_directory'];view.container_ids={};stopped=[]
        view.target=target_for(p.application_profile_id)[1]
        view.manifest=json.loads(read_bounded(view.runtime_base/'runtime-manifest.json'))
        for role in ('worker','target','initializer'):
            raw=docker(['container','inspect','--format','{{.Id}}',getattr(p,role+'_name')],missing=True)
            if raw:
                identifier=raw.decode().strip();view.container_ids[role]=identifier;view.inspect(identifier)
                docker(['stop','--time','5',identifier],seconds=10);observed=view.inspect(identifier)
                if observed['running']:raise ProductError('API_STOP_UNCONFIRMED')
                stopped.append(dict(role=role,**observed))
        record=dict(packet_digest=digest,run_id=p.run_id,execution='uncertain_stopped',stopped=stopped,rule='No target HTTP, deletion, retry or inferred pass.')
        write_export(self._path('api-recovery-'+p.run_id+'.json'),proposal_bytes(record));return record


class _ProfileRun(_Run):
    def __init__(self,service,p,package,digest):
        self.s,self.p,self.package,self.digest=service,p,package,digest
        q=service.verify_assets(p);self.runtime_base=ROOT/q['assets_directory'];self.manifest=json.loads(read_bounded(self.runtime_base/'runtime-manifest.json'))
        self.profile,self.target=target_for(p.application_profile_id)
        self.started=time.monotonic();self.calls=[];self.dispatches=0;self.container_ids={};self.values={};self.secrets=[];self.captures={}
        self.worker=None;self.blocked=False;self.stats=[];self.creation_attempted=set();self.phases={}
        parent=ROOT/'artifacts/api-runs';validate_path(parent.parent/(parent.name+'.probe'));parent.mkdir(exist_ok=True)
        self.dir=parent/p.run_id;validate_path(self.dir.parent/(self.dir.name+'.probe'));self.dir.mkdir();self.load_design()
        self.binding_types={b.key:b.scalar for b in self.profile.bindings}

    def check(self):
        if time.monotonic()-self.started>self.p.seconds:raise ProductError('API_DEADLINE')
        if self.s._path('api-cancel-'+self.p.run_id+'.json').exists():raise ProductError('API_CANCELLED')
        if self.blocked:raise ProductError('API_UNCERTAIN_NO_FURTHER_SEND')
        if host_assets_digest()!=self.p.assets_digest:raise ProductError('API_ASSET_CHANGED')
        grant=json.loads(read_bounded(self.s._path('api-authority-'+self.p.run_id+'.json')))
        if grant['packet_digest']!=self.digest or grant['expires_at_epoch']<=time.time():raise ProductError('API_EXECUTION_GRANT_EXPIRED')
        self.s.authority(self.p)

    def mounts(self,role):
        base=self.runtime_base
        result={'/data':('volume',self.p.data_volume,role!='target' and role!='initializer')}
        if role=='worker':
            result={'/work/package':('bind',base/'package',True),'/qual/typescript':('bind',ROOT/self.manifest['typescript_source'],True)}
            result['/work/package/node_modules']=('volume',self.p.runtime_volume,True) if self.p.dependency_layout=='local_archive' else ('bind',ROOT/self.manifest['dependency_source'],True)
            for name in ('supervisor.mjs','timing.cjs','timing-reporter.cjs','pipe.mjs'):result['/opt/'+name]=('bind',SCRIPTS/name,True)
            result['/opt/fixture.json']=('bind',base/'fixture.json',True)
        elif role=='target':
            for name in ('target.mjs','pipe.mjs','state.mjs'):result['/opt/'+name]=('bind',SCRIPTS/name,True)
            result['/opt/application']=('bind',ROOT/self.target.program_path,True)
        elif role=='initializer':
            result['/opt/provision.mjs']=('bind',SCRIPTS/'provision.mjs',True)
            if self.p.dependency_layout=='local_archive':
                result['/runtime']=('volume',self.p.runtime_volume,False);result['/opt/runtime.tar']=('bind',base/'runtime.tar',True)
        else:raise ProductError('API_CONTAINER_POLICY_MISMATCH')
        result['/opt/policy.json']=('bind',base/'policy.json',True)
        return result

    def inspect(self,identifier):
        v=json.loads(docker(['container','inspect',identifier]))[0];role=next((k for k,value in self.container_ids.items() if value==identifier),None)
        h=v['HostConfig'];added={s.removeprefix('CAP_') for s in h.get('CapAdd') or []}
        command={'target':['/opt/target.mjs'],'worker':['/opt/supervisor.mjs',getattr(self,'worker_mode','live')],
            'initializer':['/opt/provision.mjs',self.p.dependency_layout]}.get(role)
        if (role is None or v['Image']!=IMAGE or h['NetworkMode']!='none' or not h['ReadonlyRootfs'] or h['CapDrop']!=['ALL']
                or added!=({'CHOWN'} if role=='initializer' else set()) or h['Privileged'] or h['PidMode']
                or h.get('IpcMode')=='host' or not any(x.startswith('no-new-privileges') for x in h['SecurityOpt'])
                or v['Config']['User']!=('0:0' if role=='initializer' else '1000:1000')
                or v['Config'].get('Entrypoint')!=['/usr/local/bin/node'] or v['Config'].get('Cmd')!=command
                or h.get('PortBindings') or h.get('PublishAllPorts') or any(v['NetworkSettings'].get('Ports',{}).values())
                or h['Memory']!=1073741824 or h['MemorySwap']!=1073741824 or h['PidsLimit']!=128
                or h['NanoCpus']!=1000000000 or h['LogConfig']['Type']!='none'
                or v['Config']['Labels'].get('ats.run')!=self.p.run_id or v['Config']['Labels'].get('ats.role')!=role):
            raise ProductError('API_CONTAINER_POLICY_MISMATCH')
        mounts={m['Destination']:m for m in v['Mounts'] if m['Type']!='tmpfs'};expected=self.mounts(role)
        if set(mounts)!=set(expected):raise ProductError('API_UNAPPROVED_MOUNT')
        volume_options={m['Target']:m.get('VolumeOptions',{}) for m in h.get('Mounts',[]) if m['Type']=='volume'}
        for dest,(kind,source,readonly) in expected.items():
            m=mounts[dest]
            if m['Type']!=kind or type(m['RW']) is not bool or m['RW']!=(not readonly):raise ProductError('API_UNAPPROVED_MOUNT')
            if kind=='bind' and not exact_mount_source(m['Source'],source):raise ProductError('API_UNAPPROVED_MOUNT_SOURCE')
            if kind=='volume' and (m.get('Name')!=source or volume_options.get(dest,{}).get('NoCopy') is not True):raise ProductError('API_VOLUME_IDENTITY')
        return dict(id=v['Id'],role=role,image=v['Image'],network='none',readonly=True,user=v['Config']['User'],
            capabilities=sorted(added),memory=1073741824,pids=128,cpu=1,log_driver='none',running=v['State']['Running'],
            exit_code=v['State']['ExitCode'],created=v['Created'],started_at=v['State']['StartedAt'],finished_at=v['State']['FinishedAt'])

    def create(self,role):
        self.check();self.creation_attempted.add(role);self.save('create-'+role+'.claim.json',dict(role=role,name=getattr(self.p,role+'_name'),no_retry=True))
        args=['create','--name',getattr(self.p,role+'_name'),*self.options(),'--label','ats.role='+role,
            '--user','0:0' if role=='initializer' else '1000:1000']
        if role=='initializer':args+=['--cap-add','CHOWN']
        if role=='worker':args+=['--interactive','--add-host','api-target:127.0.0.1','--tmpfs','/run/ats-api:rw,noexec,nosuid,nodev,size=1m,uid=1000,gid=1000,mode=0700']
        for dest,(kind,source,readonly) in self.mounts(role).items():
            args+=['--mount',f'type={kind},source={source},target={dest}'+(',readonly' if readonly else '')+(',volume-nocopy' if kind=='volume' else '')]
        script={'target':'target.mjs','worker':'supervisor.mjs','initializer':'provision.mjs'}[role]
        args+=['--entrypoint','/usr/local/bin/node',IMAGE,'/opt/'+script]
        if role=='worker':args+=[getattr(self,'worker_mode','live')]
        if role=='initializer':args+=[self.p.dependency_layout]
        identifier=docker(args).decode().strip()
        if not re.fullmatch(r'[a-f0-9]{64}',identifier):raise ProductError('API_CONTAINER_ID')
        self.container_ids[role]=identifier;self.save(role+'-created.json',self.inspect(identifier));return identifier

    def dataset(self):
        raw=docker(['exec','--user','1000:1000',self.container_ids['target'],'bun','/opt/state.mjs'],seconds=10)
        value=json.loads(raw);self.assert_private_free(raw);return value

    def send(self,request,step):
        with authority_guards(self.s.workspace.baseline,self.s.workspace.reviews):
            self.check()
            if self.dispatches>=self.p.request_ceiling:raise ProductError('API_REQUEST_BUDGET')
            n=self.dispatches+1;self.save(f'call-{n:02}.claim.json',dict(ordinal=n,method=request['method'],path=request['path'],unknown_until_receipt=True));self.dispatches=n;start=time.monotonic()
            raw=docker(['exec','-i','--user','1000:1000',self.container_ids['target'],'node','/opt/pipe.mjs'],private=proposal_bytes(request),seconds=min(12,self.p.seconds-(time.monotonic()-self.started)))
            response=json.loads(raw);body=json.loads(response['body']) if response['body'] else None
            for b in self.profile.bindings:
                if b.kind=='session':
                    for path in step.saves.values():
                        value=self.field(body,path)
                        if b.key in step.saves and isinstance(value,str) and value:self.secrets.append(value)
            checks=[dict(kind='status',expected=step.status,observed=response['status'],passed=type(response['status']) is int and response['status']==step.status)]
            for c in step.checks:
                actual=self.field(body,c.path);expected=self.resolve(c.value)
                valid=(type(actual) is type(expected) and actual==expected) if c.operator=='eq' else isinstance(actual,str) and bool(actual) if c.operator=='nonempty' else type(actual) is int and 0<actual<=2**53-1 if c.operator=='positive_integer' else actual is None if c.operator=='absent' else isinstance(actual,(str,list)) and expected is not None and expected in actual
                checks.append(dict(path=c.path,operator=c.operator,expected=True if c.operator in ('nonempty','positive_integer') else expected,observed=bool(actual) if c.operator=='nonempty' else actual,passed=bool(valid)))
            if all(c['passed'] for c in checks):
                for alias,path in step.saves.items():
                    value=self.field(body,path);kind=self.binding_types[alias]
                    valid=type(value) is str and bool(value) and len(value)<=4096 if kind=='string' else type(value) is int and 0<value<=2**53-1
                    binding=next(b for b in self.profile.bindings if b.key==alias)
                    if binding.kind=='session' and value in self.captures.values():valid=False
                    design=self.design_bindings[alias]
                    if design.purpose=='authentication_identity' and any(
                            other.purpose==design.purpose and other.actor!=design.actor and self.captures.get(other.key)==value
                            for other in self.design_bindings.values()):valid=False
                    checks.append(dict(kind='capture_binding',binding=alias,expected=True,observed=bool(valid and alias not in self.captures),passed=bool(valid and alias not in self.captures)))
                    if not valid or alias in self.captures:self.blocked=True
                    else:self.captures[alias]=value
            else:self.blocked=True
            receipt=dict(ordinal=n,method=request['method'],path=request['path'],status=response['status'],checks=checks,
                transport_ms=round((time.monotonic()-start)*1000,3),response_bytes=len(response['body'].encode()),
                application_http_ms=response.get('application_http_ms'),
                actor=step.actor,session_bound=bool(step.session),scenario_id=self.step_owners[n-1])
            self.calls.append(receipt);self.save(f'call-{n:02}.receipt.json',receipt);return response

    def handle(self,value):
        n=len(self.calls)
        if value.get('kind')!='request' or type(value.get('id')) is not int or value['id']!=n+1 or n>=len(self.steps):raise ProductError('API_PROTOCOL_SEQUENCE')
        step=self.steps[n];op=self.ops[step.operation]
        if step.resource:
            resource=self.captures.get(step.resource)
            if not (type(resource) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,128}',resource) or type(resource) is int and 0<resource<=2**53-1):raise ProductError('PROFILE_RESOURCE_TYPE')
        expected=dict(method=op.method,path=op.route.replace('{resource}',str(self.captures[step.resource])) if step.resource else op.route,
            authorization=self.profile.authorization_scheme+' '+self.captures[step.session] if step.session else None,body=self.resolve(step.payload))
        if set(value)!={'kind','id',*expected} or {k:value.get(k) for k in expected}!=expected:raise ProductError('API_ACTOR_OPERATION_BINDING_DENIED')
        return dict(kind='response',id=value['id'],**self.send(expected,step))

    def run(self):
        native=initial=final=None;failure=None
        try:
            for role in ('initializer','target','worker'):
                if docker(['container','inspect',getattr(self.p,role+'_name')],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
            volumes=[self.p.data_volume]+([self.p.runtime_volume] if self.p.dependency_layout=='local_archive' else [])
            for name in volumes:
                if docker(['volume','inspect',name],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
                self.check();docker(['volume','create','--label','ats.run='+self.p.run_id,name])
            start=time.monotonic();initializer=self.create('initializer');self.check();provision=json.loads(docker(['start','--attach',initializer],seconds=30))
            if (provision.get('fresh_volume') is not True or provision.get('uid')!=1000 or provision.get('host_files_touched') is not False
                    or provision.get('runtime_materialized')!=(self.p.dependency_layout=='local_archive') or self.inspect(initializer)['exit_code']!=0):raise ProductError('PROFILE_VOLUME_PROVISION_FAILED')
            self.save('volume-provision.json',provision);self.phases['volume_preparation_ms']=(time.monotonic()-start)*1000
            start=time.monotonic();target=self.create('target');self.check();docker(['start',target]);self.phases['target_create_start_ms']=(time.monotonic()-start)*1000
            start=time.monotonic();ready=json.loads(docker(['exec','--user','1000:1000',target,'node','/opt/pipe.mjs','ready'],seconds=15));self.phases['application_readiness_ms']=(time.monotonic()-start)*1000
            if ready.get('ready') is not True:raise ProductError('API_TARGET_NOT_READY')
            initial=self.dataset();self.save('initial-dataset.json',initial)
            if initial.get('integrity')!='ok' or initial.get('table_counts')!={t.name:t.initial_count for t in self.target.tables}:raise ProductError('API_DATASET_NOT_FRESH')
            for key,spec in self.target.initial_values.items():
                self.values[key]=secrets.token_hex(24) if spec.kind=='random_secret' else secrets.token_hex(12)+'@fixture.invalid' if spec.kind=='random_email' else spec.value+' '+self.p.run_id[:12] if spec.kind=='run_label' else spec.value
            self.secrets += [self.values[b.key] for b in self.profile.bindings if b.kind=='credential' and b.key in self.values]
            worker=self.create('worker');self.check();start=time.monotonic()
            env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP','USERPROFILE')};env['DOCKER_HOST']='npipe:////./pipe/dockerDesktopLinuxEngine' if os.name=='nt' else 'unix:///var/run/docker.sock'
            self.worker=subprocess.Popen(['docker','start','--attach','--interactive',worker],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env)
            self.worker.stdin.write(proposal_bytes(dict(kind='input',run_id=self.p.run_id,fixture_id=self.p.fixture_id,origin=self.p.origin,values=self.values))+b'\n');self.worker.stdin.flush()
            messages=queue.Queue(maxsize=2)
            def reader():
                try:
                    while True:
                        line=self.worker.stdout.readline(2097153)
                        if not line or len(line)>2097152:messages.put(None);return
                        messages.put(json.loads(line))
                except Exception:messages.put(None)
            threading.Thread(target=reader,daemon=True).start()
            while True:
                if not self.blocked:self.check()
                if time.monotonic()-self.started>self.p.seconds:raise ProductError('API_DEADLINE')
                if self.s._path('api-cancel-'+self.p.run_id+'.json').exists():raise ProductError('API_CANCELLED')
                try:value=messages.get(timeout=1)
                except queue.Empty:continue
                if value is None:raise ProductError('API_WORKER_UNCERTAIN')
                if value.get('kind')=='ready':
                    self.phases['worker_startup_ms']=(time.monotonic()-start)*1000;self.phases['worker_setup_ms']=value['setup_ms']
                    self.save('worker-running.json',self.inspect(worker));continue
                if value.get('kind')=='result':native=value;break
                self.worker.stdin.write(proposal_bytes(self.handle(value))+b'\n');self.worker.stdin.flush()
            self.worker.stdin.close();self.worker.wait(timeout=15)
            if native.get('interrupted') or native.get('exit',{}).get('code') is None:failure='API_WORKER_INTERRUPTED'
            final=self.dataset();self.save('final-dataset.json',final)
        except Exception as exc:failure=getattr(exc,'code','API_UNCERTAIN_FAILURE')
        finally:
            start=time.monotonic()
            for role in ('worker','target','initializer'):
                identifier=self.container_ids.get(role)
                if identifier is None and role in self.creation_attempted:
                    try:
                        raw=docker(['container','inspect','--format','{{.Id}}',getattr(self.p,role+'_name')],missing=True)
                        if raw:
                            identifier=raw.decode().strip();self.container_ids[role]=identifier;self.inspect(identifier)
                    except ProductError:identifier=None;failure='API_STOP_UNCONFIRMED'
                if identifier:
                    try:
                        self.inspect(identifier);docker(['stop','--time','5',identifier],seconds=10);observed=self.inspect(identifier)
                        if observed['running']:raise ProductError('API_STOP_UNCONFIRMED')
                        self.save(role+'-stopped.json',observed)
                    except ProductError:failure='API_STOP_UNCONFIRMED'
            self.phases['shutdown_ms']=(time.monotonic()-start)*1000
        elapsed=round((time.monotonic()-self.started)*1000,3)
        receipt=dict(schema_version=3,profile=self.p.profile,source='owned_profile_api_worker',run_id=self.p.run_id,attempt_id=self.p.attempt_id,
            baseline_digest=self.p.baseline_digest,plan_digest=self.p.plan_digest,selection_digest=self.p.selection_digest,package_digest=self.p.package_digest,
            packet_digest=self.digest,environment=self.p.model_dump(mode='json'),container_ids=self.container_ids,calls=self.calls,
            initial_dataset=initial,final_dataset=final,expected_final_counts={t.name:t.final_count for t in self.target.tables},
            dataset_quality='quiescent_after_runner_report' if native and not failure else 'last_observed_uncertain',elapsed_ms=elapsed,
            phases=self.phases,worker_measurements={k:native.get(k) for k in ('elapsed_ms','worker_setup_ms','phases','request_timings','node_version')} if native else None,
            termination=dict(status='completed' if native and not failure else 'infrastructure_failed',exit_code=native['exit']['code'] if native and not failure else None),
            attempted_requests=self.dispatches,uncertain_requests=[i for i in range(1,self.dispatches+1) if not (self.dir/f'call-{i:02}.receipt.json').exists()],failure=failure,
            assurance_limits='Exact Docker process/network/filesystem controls, not production sandbox or independent security attestation.')
        self.save('worker-receipt.json',receipt)
        if native and native.get('report'):
            raw=proposal_bytes(native['report']);self.assert_private_free(raw);write_export(self.dir/'playwright.json',raw)
            from app.core.selected_api_results import reconcile_selected_api,render_report
            try:
                start=time.monotonic();report=reconcile_selected_api(read_bounded(self.s.workspace.path('baseline-'+self.p.baseline_digest[7:]+'.json')),
                    self.s.workspace.reviews.export_subject('plan',self.p.plan_digest),self.s.workspace.reviews.export_subject('package',self.p.package_digest),raw,receipt)
                self.save('report.json',report);write_export(self.dir/'REPORT.md',render_report(report));report_raw=proposal_bytes(report)
                self.save('m3-timing.json',dict(reconciliation_export_ms=(time.monotonic()-start)*1000))
            except Exception as exc:
                failure='API_M3_INGESTION_FAILED';report_raw=proposal_bytes(dict(profile='selected-api-blocked-v1',receipt=receipt,failure=failure,code=getattr(exc,'code','UNKNOWN_M3_ERROR')));write_export(self.dir/'report.json',report_raw)
        else:
            report_raw=proposal_bytes(dict(profile='selected-api-blocked-v1',receipt=receipt,tests='Native evidence unavailable; no pass inferred.'));write_export(self.dir/'report.json',report_raw)
        name='api-report-'+self.p.run_id+'.json';write_export(self.s._path(name),report_raw)
        result=dict(packet_digest=self.digest,run_id=self.p.run_id,report_file=name,report_digest=proposal_digest(report_raw),evidence_directory=str(self.dir),failure=failure,
            requests=self.dispatches,execution='finished' if native and not failure else 'blocked')
        write_export(self.s._path('api-result-'+self.p.run_id+'.json'),proposal_bytes(result));return result
