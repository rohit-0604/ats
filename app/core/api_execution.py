"""Compatibility entry for the explicitly qualified owned application profile.

This family is not a generic worker. New applications use application_adapters;
its offline profiles cannot obtain execution authority from this entry point.
"""
from app.adapters.realworld_execution import (
    APIExecution, IMAGE, ROOT, _Run, asset_digest, docker, file_digest,
    verify_qualification_evidence,
)


def for_package(workspace,package):
    """Select only a statically registered execution adapter; issues no grant."""
    import json
    from app.artifact_contracts import decode_payload
    from app.product_contracts import ProductError
    environment=json.loads(next(decode_payload(p.content_base64) for p in package.payloads if p.path=='data/environment.proposed.json'))
    if environment.get('schema_version')==1:return APIExecution(workspace)
    if environment.get('schema_version')==3:
        from app.core.profile_api_execution import ProfileAPIExecution
        return ProfileAPIExecution(workspace)
    if environment.get('schema_version')==2 and environment.get('application_profile_id')=='vikunja-task-v1':
        from app.adapters.vikunja_execution import VikunjaExecution
        return VikunjaExecution(workspace)
    raise ProductError('APPLICATION_EXECUTION_UNSUPPORTED')


def for_packet(workspace,digest):
    import json,re
    from app.core.baseline_files import read_bounded
    from app.core.generation_proposal import proposal_digest
    from app.product_contracts import ProductError
    if not re.fullmatch(r'sha256:[a-f0-9]{64}',digest):raise ProductError('API_INVALID_PACKET')
    raw=read_bounded(workspace.path('api-packet-'+digest[7:]+'.json'))
    if proposal_digest(raw)!=digest:raise ProductError('API_PACKET_INTEGRITY')
    profile=json.loads(raw).get('profile')
    if profile=='owned-selected-api-worker-v1':return APIExecution(workspace)
    if profile=='owned-profile-api-worker-v3':
        from app.core.profile_api_execution import ProfileAPIExecution
        return ProfileAPIExecution(workspace)
    if profile=='owned-vikunja-api-worker-v2':
        from app.adapters.vikunja_execution import VikunjaExecution
        return VikunjaExecution(workspace)
    raise ProductError('APPLICATION_EXECUTION_UNSUPPORTED')
