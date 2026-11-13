"""Synthetic reviewed copies only; never opens the original project or its grants."""
import json
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL

from app.adapters.context_sources import profile_inputs,application_documents,bind_application_request
from app.baseline_contracts import ReviewCommandV1
from app.context_contracts import ContextRequestV1,ContextSubjectV1
from app.core.baseline_review import freeze_baseline,validate_draft
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.review_store import ReviewStore

ROOT=Path(__file__).resolve().parents[1]
uid=lambda value:str(uuid5(NAMESPACE_URL,'ats/context-fixture/'+value))


def reviewed_store(folder,profile):
    draft,expectations=profile_inputs(profile)
    draft['project_id']=uid(profile)
    snapshot=freeze_baseline(validate_draft(proposal_bytes(draft)))
    path=Path(folder)/(profile+'.sqlite3');ReviewStore.initialize(path);store=ReviewStore(path)
    store.create_project(snapshot.project_id,'Explicit offline fixture reviewer')
    store.store_snapshot(snapshot)
    command=ReviewCommandV1(schema_version=1,project_id=snapshot.project_id,subject_digest=snapshot.digest,
        decision='approve',expected_sequence=0,request_id=uid(profile+'/review'),reason='Controlled fixture approval, not actual application approval')
    store.record_review(command,store.local_context(snapshot.project_id))
    return store,snapshot,{r['case_key']:r['criterion_id'] for r in expectations['cases']}


def request_for(snapshot,profile,selected,budget=16000):
    subject=ContextSubjectV1(project_id=snapshot.project_id,application_id=profile,environment_id='offline-fixture',
        tenant_id='fixture-tenant',actor_ids=['a','b'],resource_ids=['owned-resource'])
    req=ContextRequestV1(schema_version=1,task_id=uid(profile+'/task'),task_type='scenario_generation',subject=subject,
        baseline_digest=snapshot.digest,selected_criterion_ids=selected,source_pins=[],exact_source_ids=[],required_source_ids=[],
        verified_evidence_digests=[],allowed_data_classes=['public_synthetic'],as_of='2026-11-13T00:00:00.000000Z',max_age_seconds=2592000,
        models=[dict(provider_id='fixture-alpha',model_id='alpha-20261112',deployment_id='primary',context_tokens=32768,
                     input_tokens=budget,output_tokens=2000,framing_reserve=2048)])
    documents=application_documents(profile,subject)
    return bind_application_request(req,documents),documents


def reviewed_task(workspace,request,applications=None,*,source_free=None,build_digest=None,expires_at=None):
    """Explicit temporary-fixture review. Never used by product admission itself."""
    from app.core.task_context import TaskContextService
    from app.task_context_contracts import ContextRequestV2
    from datetime import datetime,timedelta,timezone
    from uuid import uuid4
    service=TaskContextService(workspace)
    request=request.model_copy(update={'task_id':str(uuid4())})
    prepared=service.prepare(request,applications,source_free=source_free,build_digest=build_digest)
    expires_at=expires_at or (datetime.now(timezone.utc)+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    result=service.review(prepared['binding'],prepared['binding_digest'],str(uuid4()),prepared['baseline_project_sequence'],
        expires_at,'Explicit review of isolated fixture task only',workspace.reviews.local_context())
    return ContextRequestV2.model_validate(result['request']),service.documents(result['request'])
