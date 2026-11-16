"""One operator-approved finite synthetic qualification; never starts an application.

Exact names, package, code hashes, assets and deadlines come from the reviewed
packet. Each mode gets a fresh claim. Any failure consumes this pass; no retry.
"""
import argparse,hashlib,json,sys,time
import re
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.core.baseline_files import read_bounded,validate_path,write_export
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.product_workspace import ProductWorkspace
from app.core.package_review_service import assess_package_review
from app.core.profile_api_execution import _ProfileRun
from app.core.profile_api_runtime import IMAGE,digest_file,host_assets_digest,verify_runtime,verify_worker_record
from app.adapters.realworld_execution import docker
from app.selected_artifact_contracts import parse_package
from app.product_contracts import ProductError


def verify_reviewed_sources(packet):
    for name,digest in packet['source_hashes'].items():
        if not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest) or digest_file(ROOT/name)!='sha256:'+digest:
            raise ProductError('API_ASSET_CHANGED')


def run(packet_path,approval_path):
    raw=read_bounded(packet_path);packet=json.loads(raw);approval=json.loads(read_bounded(approval_path))
    if (approval.get('provenance')!='actual_user_reply_in_conversation' or approval.get('packet_digest')!=proposal_digest(raw)
            or approval.get('answer')!=packet.get('approval_answer','Approve package and bounded worker qualification')):
        raise ProductError('API_LOCAL_OPERATOR_REQUIRED')
    out=ROOT/packet['evidence_directory'];validate_path(out.parent/(out.name+'.probe'))
    if not out.resolve().is_relative_to(ROOT/'artifacts'):raise ProductError('API_QUALIFICATION_PATH')
    if out.exists():raise ProductError('API_RUN_UNCERTAIN_NO_RESEND')
    # validate_path requires existing parents; the packet's parent is prepared
    # before review, and this exact output directory must still be absent.
    verify_reviewed_sources(packet)
    if host_assets_digest()!=packet['assets_digest'] or packet['expires_at_epoch']<=time.time():raise ProductError('API_EXECUTION_GRANT_EXPIRED')
    w=ProductWorkspace(ROOT/packet['workspace']);package=parse_package(w.reviews.export_subject('package',packet['package_digest']))
    runtime=ROOT/packet['assets_directory'];manifest=verify_runtime(runtime,package)
    if digest_file(runtime/'runtime-manifest.json')!=packet['runtime_digest']:raise ProductError('API_RUNTIME_CHANGED')
    out.mkdir();write_export(out/'pass.claim.json',proposal_bytes(dict(packet_digest=proposal_digest(raw),approval=approval,started_epoch=time.time(),no_retry=True)))
    began=time.monotonic();records={};current=None
    def admit():
        if time.monotonic()-began>900 or time.time()>=packet['expires_at_epoch']:raise ProductError('API_DEADLINE')
        if host_assets_digest()!=packet['assets_digest']:raise ProductError('API_ASSET_CHANGED')
        r=assess_package_review(w.reviews,w.baseline,package.digest)
        if not r.package_review_effective or r.latest_decision_sequence!=packet['package_approval_sequence']:raise ProductError('API_EXECUTION_AUTHORITY_CHANGED')
    def view(scope,mode=None):
        v=object.__new__(_ProfileRun);v.p=SimpleNamespace(**scope);v.s=SimpleNamespace(workspace=w)
        v.runtime_base=runtime;v.manifest=manifest;v.container_ids={};v.secrets=[];v.creation_attempted=set();v.check=admit
        v.dir=out/(scope['worker_name'] if mode else 'initializer');v.dir.mkdir()
        v.worker_mode='qualify_'+mode if mode else 'live'
        return v
    def stop(v,role,identifier):
        v.inspect(identifier);docker(['stop','--time','5',identifier],seconds=10);state=v.inspect(identifier)
        if state['running']:raise ProductError('API_STOP_UNCONFIRMED')
        return state
    try:
        admit()
        init=view(packet['initializer'])
        # This program has no call to create('target') or an application binary.
        for name in (init.p.data_volume,init.p.runtime_volume):
            if docker(['volume','inspect',name],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
            docker(['volume','create','--label','ats.run='+init.p.run_id,name])
        if docker(['container','inspect',init.p.initializer_name],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
        current=(init,'initializer',None);identifier=init.create('initializer');current=(init,'initializer',identifier)
        prepared=json.loads(docker(['start','--attach',identifier],seconds=30))
        if prepared!={'fresh_volume':True,'uid':1000,'runtime_materialized':True,'host_files_touched':False} or init.inspect(identifier)['exit_code']!=0:raise ProductError('PROFILE_VOLUME_PROVISION_FAILED')
        write_export(out/'runtime-volume.json',proposal_bytes(dict(result=prepared,state=stop(init,'initializer',identifier))));current=None
        for item in packet['workers']:
            admit();key=item['key'];mode=item['mode'];v=view(item['scope'],mode)
            if docker(['container','inspect',v.p.worker_name],missing=True) is not None:raise ProductError('API_RESOURCE_ALREADY_EXISTS')
            grant=dict(grant_id=str(uuid4()),scope='synthetic_worker_only',mode=mode,container=v.p.worker_name,
                package_digest=package.digest,packet_digest=proposal_digest(raw),expires_at_epoch=packet['expires_at_epoch'],attempts=1)
            write_export(out/(key+'-authority.json'),proposal_bytes(grant))
            write_export(out/(key+'-claim.json'),proposal_bytes(dict(grant_id=grant['grant_id'],no_retry=True)))
            current=(v,'worker',None);identifier=v.create('worker');current=(v,'worker',identifier);start=time.perf_counter()
            remaining=min(180,900-(time.monotonic()-began),packet['expires_at_epoch']-time.time())
            if remaining<=0:raise ProductError('API_DEADLINE')
            messages=[json.loads(line) for line in docker(['start','--attach',identifier],seconds=remaining).splitlines()]
            results=[value for value in messages if value.get('kind')=='result']
            if len(results)!=1:raise ProductError('API_WORKER_UNCERTAIN')
            record=results[0];state=stop(v,'worker',identifier);current=None
            admit()
            record.update(package_digest=package.digest,runtime_digest=packet['runtime_digest'],assets_digest=packet['assets_digest'],
                dependency_layout=v.p.dependency_layout,host_wall_seconds=round(time.perf_counter()-start,6),container=state)
            write_export(out/(key+'.json'),proposal_bytes(record))
            verify_worker_record(mode,record,packet['test_count'],packet['functional_requests'],packet['interruption_ordinal'])
            records[key]=digest_file(out/(key+'.json'))
            print(json.dumps(dict(mode=key,qualified=True,native_exit=record.get('exit',{}).get('code'),requests=record.get('requests'),seconds=record['host_wall_seconds'])),flush=True)
        q=dict(schema_version=1,source='host_observed_controlled_profile_qualification',qualified=True,
            package_digest=package.digest,runtime_digest=packet['runtime_digest'],assets_digest=packet['assets_digest'],
            assets_directory=packet['assets_directory'],evidence_directory=out.relative_to(ROOT).as_posix(),
            test_count=packet['test_count'],functional_requests=packet['functional_requests'],interruption_ordinal=packet['interruption_ordinal'],
            selected_layout='bind',records=records,wall_seconds=round(time.monotonic()-began,3))
        write_export(out/'qualification.json',proposal_bytes(q));return q
    except Exception as exc:
        record=dict(code=getattr(exc,'code','QUALIFICATION_UNCERTAIN'),records=records,no_retry=True)
        if current:
            v,role,identifier=current
            try:
                if identifier:record['stopped']=stop(v,role,identifier)
                else:record['stop_confirmation']='unknown; exact bounded recovery required'
            except Exception:record['stop_confirmation']='unknown; exact bounded recovery required'
        write_export(out/'failure.json',proposal_bytes(record));raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--packet',required=True);parser.add_argument('--approval',required=True)
    args=parser.parse_args();print(json.dumps(run(args.packet,args.approval)))
