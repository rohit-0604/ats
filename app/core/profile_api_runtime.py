"""Inert materialization and qualification checks for configured API packages.

No Docker/provider effects, application branches or executable plugins.
"""
import hashlib,io,json,tarfile
from pathlib import Path,PurePosixPath
from app.core.baseline_files import read_bounded,validate_path
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.profile_execution_contracts import ProfileTargetV1
from app.artifact_contracts import decode_payload
from app.product_contracts import ProductError

ROOT=Path(__file__).resolve().parents[2]
SCRIPTS=ROOT/'app/core/profile_worker'
IMAGE='sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b'
MODES=('typecheck','boundary','pipe','pipe_limits','list','good','fail','interrupted')


def digest_file(path):
    h=hashlib.sha256()
    with validate_path(path,exists=True).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return 'sha256:'+h.hexdigest()


def target_for(profile_id):
    from app.adapters.application_profiles import load_profile
    from app.core.application_adapters import profile_digest
    profile=load_profile(profile_id)
    target=ProfileTargetV1.model_validate_json(read_bounded(ROOT/'examples/applications'/profile_id/'target.json'))
    if (target.application_profile_id,target.application_profile_digest)!=(profile_id,profile_digest(profile)):
        raise ProductError('PROFILE_TARGET_CONFIGURATION_CHANGED')
    return profile,target


def host_assets_digest():
    names=['app/profile_execution_contracts.py','app/core/profile_api_runtime.py','app/core/profile_api_execution.py',
        'app/core/api_execution.py','app/core/selected_api_results.py','app/core/profile_api_material.py',
        'app/adapters/realworld_execution.py','app/core/lifecycle_service.py']
    files=[ROOT/name for name in names]+sorted(SCRIPTS.glob('*'))
    return proposal_digest(proposal_bytes({p.relative_to(ROOT).as_posix():digest_file(p) for p in files if p.is_file()}))


def prepare_runtime(package,plan,baseline,source_manifest,output):
    """Write fresh inert package/policy/archive; never collect or run generated code."""
    from app.core.scenario_intent import resolve_design_evidence
    from app.core.selected_artifact_policy import validate_references
    validate_references(package,plan,baseline)
    output=Path(output).absolute();validate_path(output.parent/(output.name+'.probe'))
    if output.exists() or not output.resolve().is_relative_to(ROOT/'artifacts'):
        raise ProductError('PROFILE_RUNTIME_OUTPUT_PATH')
    environment=json.loads(next(decode_payload(p.content_base64) for p in package.payloads if p.path=='data/environment.proposed.json'))
    if environment.get('schema_version')!=3:raise ProductError('APPLICATION_EXECUTION_UNSUPPORTED')
    profile,target=target_for(environment['application_profile_id'])
    if environment['origin']!=f'http://api-target:{target.port}' or environment['build_digest']!=target.archive_digest:
        raise ProductError('API_APPLICATION_PROFILE_MISMATCH')
    evidence=resolve_design_evidence(plan.design,baseline);rows={s.scenario_key:s for s in evidence.proposal.scenarios if s.evidence=='api'}
    pending=set(rows);order=[]
    while pending:
        ready=sorted(k for k in pending if not set(rows[k].after)&pending)
        if not ready:raise ProductError('API_DAG_INVALID')
        order+=ready;pending.difference_update(ready)
    steps=[s.model_dump(mode='json') for key in order for s in rows[key].steps]
    initial={b.key for b in evidence.grounding.bindings if b.initial}
    if initial!=set(target.initial_values):raise ProductError('PROFILE_INITIAL_VALUES_CHANGED')
    for b in evidence.grounding.bindings:
        if b.initial and b.kind=='credential' and target.initial_values[b.key].kind not in ('random_secret','random_email'):
            raise ProductError('PROFILE_CREDENTIAL_LITERAL_DENIED')
    manifest_path=validate_path(source_manifest,exists=True);prior=json.loads(read_bounded(manifest_path))
    source=manifest_path.parent/'qualification';members=[]
    for name,expected in sorted(prior['files'].items()):
        if not name.startswith('runtime/node_modules/'):continue
        rel=PurePosixPath(name.removeprefix('runtime/node_modules/'))
        if rel.is_absolute() or '..' in rel.parts or '\\' in name:raise ProductError('PROFILE_RUNTIME_MEMBER_DENIED')
        path=validate_path(source/name,exists=True)
        if path.stat().st_nlink!=1 or digest_file(path)!='sha256:'+expected:raise ProductError('API_RUNTIME_CHANGED')
        members.append((rel.as_posix(),path))
    if not members:raise ProductError('PROFILE_RUNTIME_EMPTY')
    output.mkdir();(output/'package').mkdir()
    for payload in package.payloads:
        path=output/'package'/payload.path
        if not path.resolve().is_relative_to(output/'package'):raise ProductError('API_MOUNTED_PACKAGE_CHANGED')
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(decode_payload(payload.content_base64))
    (output/'package/node_modules').mkdir()
    with tarfile.open(output/'runtime.tar','w',format=tarfile.USTAR_FORMAT) as archive:
        for name,path in members:
            raw=path.read_bytes();info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o444;info.uid=0;info.gid=0;info.mtime=0
            archive.addfile(info,io.BytesIO(raw))
    policy=dict(port=target.port,origin=environment['origin'],scheme=profile.authorization_scheme,
        operations=[dict(method=o.method,path=o.route,authentication=o.authentication) for o in evidence.grounding.operations],
        arguments=list(target.arguments),database=target.database,tables=[t.model_dump(mode='json') for t in target.tables],
        request_limit=len(steps),initial_keys=sorted(initial),private_keys=sorted(b.key for b in evidence.grounding.bindings if b.kind in ('credential','session')),
        runtime_archive_digest=digest_file(output/'runtime.tar'))
    for name,value in [('policy.json',policy),('fixture.json',dict(steps=steps,operations={o.key:o.model_dump(mode='json') for o in evidence.grounding.operations},bindings={b.key:b.model_dump(mode='json') for b in evidence.grounding.bindings}))]:
        with (output/name).open('xb') as stream:stream.write(proposal_bytes(value))
    assets=dict(schema_version=1,package_digest=package.digest,application_profile_id=profile.profile_id,
        target_configuration_digest=proposal_digest(proposal_bytes(target)),program_digest=digest_file(ROOT/target.program_path),
        dependency_source=str((source/'runtime/node_modules').relative_to(ROOT)),typescript_source=str((source/'typescript').relative_to(ROOT)),
        dependency_files={name:digest_file(path) for name,path in members},
        files={p.relative_to(output).as_posix():digest_file(p) for p in sorted(output.rglob('*')) if p.is_file()})
    with (output/'runtime-manifest.json').open('xb') as stream:stream.write(proposal_bytes(assets))
    return assets


def verify_runtime(directory,package):
    directory=Path(directory).resolve()
    if not directory.is_relative_to(ROOT/'artifacts'):raise ProductError('API_QUALIFICATION_PATH')
    manifest=json.loads(read_bounded(directory/'runtime-manifest.json'))
    actual={p.relative_to(directory).as_posix() for p in directory.rglob('*') if p.is_file()}-{'runtime-manifest.json'}
    if actual!=set(manifest['files']) or manifest['package_digest']!=package.digest:raise ProductError('API_RUNTIME_INVENTORY_CHANGED')
    for name,digest in manifest['files'].items():
        path=validate_path(directory/name,exists=True)
        if not path.is_relative_to(directory) or digest_file(path)!=digest:raise ProductError('API_RUNTIME_CHANGED')
    expected={p.path:decode_payload(p.content_base64) for p in package.payloads}
    if {p.relative_to(directory/'package').as_posix() for p in (directory/'package').rglob('*') if p.is_file()}!=set(expected):
        raise ProductError('API_MOUNTED_PACKAGE_CHANGED')
    if any((directory/'package'/name).read_bytes()!=raw for name,raw in expected.items()):raise ProductError('API_MOUNTED_PACKAGE_CHANGED')
    for name,digest in manifest['dependency_files'].items():
        logical=PurePosixPath(manifest['dependency_source'].replace('\\','/'))
        if logical.is_absolute() or '..' in logical.parts or logical.parts[0] not in ('tmp','artifacts') or logical.name!='node_modules':
            raise ProductError('PROFILE_RUNTIME_MEMBER_DENIED')
        path=validate_path(ROOT/manifest['dependency_source']/name,exists=True)
        if not path.is_relative_to((ROOT/manifest['dependency_source']).resolve()) or digest_file(path)!=digest:raise ProductError('API_RUNTIME_CHANGED')
    with tarfile.open(directory/'runtime.tar','r') as archive:
        if {m.name for m in archive.getmembers()}!=set(manifest['dependency_files']):raise ProductError('PROFILE_RUNTIME_MEMBER_DENIED')
        for member in archive.getmembers():
            if not member.isfile() or member.name.startswith('/') or '..' in PurePosixPath(member.name).parts or member.uid!=0 or member.mode!=0o444:
                raise ProductError('PROFILE_RUNTIME_MEMBER_DENIED')
            if proposal_digest(archive.extractfile(member).read())!=manifest['dependency_files'][member.name]:
                raise ProductError('API_RUNTIME_CHANGED')
    profile,target=target_for(manifest['application_profile_id'])
    if proposal_digest(proposal_bytes(target))!=manifest['target_configuration_digest'] or digest_file(ROOT/target.program_path)!=manifest['program_digest']:
        raise ProductError('PROFILE_TARGET_CONFIGURATION_CHANGED')
    return manifest


def verify_worker_record(mode,record,test_count,request_count,interruption_ordinal=None):
    if record.get('mode')!='qualify_'+mode:raise ProductError('API_QUALIFICATION_MODE')
    if mode=='boundary':
        names={'readonly_package','readonly_dependencies','nonroot','zero_capabilities','no_new_privileges','no_docker_socket','no_host_home','no_default_route','public_egress_denied','docker_bridge_denied'}
        valid=record.get('ok') is True and set(record.get('checks',{}))==names and all(record['checks'][n] is True for n in names) and record.get('requests')==0
    elif mode in ('pipe','pipe_limits'):valid=record.get('ok') is True and record.get('requests')==1 and record.get('raw_private_output_exported') is False
    elif mode in ('typecheck','list'):valid=record.get('requests')==0 and record.get('exit',{}).get('code')==0 and (mode!='typecheck' or not record.get('type_diagnostics'))
    elif mode=='good':valid=(record.get('requests')==request_count and record.get('exit',{}).get('code')==0 and record.get('report',{}).get('stats',{}).get('expected')==test_count and not record.get('protocol_failed'))
    elif mode=='fail':valid=record.get('requests')==1 and record.get('exit',{}).get('code')==1 and record.get('report',{}).get('stats',{}).get('unexpected')==1 and record.get('report',{}).get('stats',{}).get('skipped')==test_count-1
    elif mode=='interrupted':valid=interruption_ordinal is not None and record.get('requests')==interruption_ordinal and record.get('interrupted') is True and record.get('exit',{}).get('code')!=0
    else:valid=False
    if not valid:raise ProductError('API_QUALIFICATION_FAILED')


def verify_qualification(q,package):
    required={'archive-'+m for m in MODES}|{'bind-good','bind-boundary'}
    if (q.get('source')!='host_observed_controlled_profile_qualification' or q.get('qualified') is not True
            or q.get('package_digest')!=package.digest or q.get('assets_digest')!=host_assets_digest()
            or set(q.get('records',{}))!=required or q.get('selected_layout') not in ('bind','local_archive')):
        raise ProductError('API_QUALIFICATION_INCOMPLETE')
    directory=Path(q['evidence_directory'])
    if directory.is_absolute() or '..' in directory.parts or not (ROOT/directory).resolve().is_relative_to(ROOT/'artifacts'):
        raise ProductError('API_QUALIFICATION_PATH')
    for key,digest in q['records'].items():
        path=ROOT/directory/(key+'.json')
        if digest_file(path)!=digest:raise ProductError('API_QUALIFICATION_CHANGED')
        record=json.loads(read_bounded(path,2*1024*1024))
        if any(record.get(k)!=q.get(k) for k in ('package_digest','runtime_digest','assets_digest')):
            raise ProductError('API_QUALIFICATION_SUBJECT_CHANGED')
        if record.get('dependency_layout')!=('local_archive' if key.startswith('archive-') else 'bind'):
            raise ProductError('API_QUALIFICATION_SUBJECT_CHANGED')
        verify_worker_record(key.split('-',1)[1],record,q['test_count'],q['functional_requests'],q['interruption_ordinal'])
    assets=ROOT/q['assets_directory']
    if digest_file(assets/'runtime-manifest.json')!=q['runtime_digest']:raise ProductError('API_RUNTIME_CHANGED')
    verify_runtime(assets,package)
    fixture=json.loads(read_bounded(assets/'fixture.json'))
    interruption=next((i+1 for i,s in enumerate(fixture['steps']) if s['status']>=400),None)
    if q['interruption_ordinal']!=interruption or q['functional_requests']!=len(fixture['steps']) or q['test_count']!=len(package.manifest.tests):
        raise ProductError('API_QUALIFICATION_SUBJECT_CHANGED')
    return assets
