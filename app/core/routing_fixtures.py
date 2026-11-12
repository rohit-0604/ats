"""Bounded data-only scripts for explicit offline CLI qualification."""
from typing import Annotated, Literal
from pydantic import Field, StrictInt, StrictStr
import httpx
from app.baseline_contracts import SourceKey
from app.generation_contracts import ProposalRecord, GenerationError
from app.core.generation_proposal import decode_provider_json
from app.core.routing_adapters import Availability


class ScriptedDeployment(ProposalRecord):
    deployment_id: SourceKey
    availability: Literal['available','unavailable','rate_limited']
    retry_after_seconds: Annotated[StrictInt, Field(ge=0,le=86400)] = 0
    fault: Literal['none','timeout','transport'] = 'none'
    status: Annotated[StrictInt, Field(ge=100,le=599)] = 200
    response_text: Annotated[StrictStr, Field(max_length=65536)]


class RoutingFixtureScript(ProposalRecord):
    schema_version: Literal[1]
    deployments: Annotated[tuple[ScriptedDeployment,...],Field(min_length=1,max_length=4)]


def fixtures(raw):
    script=RoutingFixtureScript.model_validate(decode_provider_json(raw,262144))
    if len({d.deployment_id for d in script.deployments})!=len(script.deployments):raise GenerationError('INVALID_ROUTING_FIXTURE')
    transports={};availability={}
    for entry in script.deployments:
        def handle(request,entry=entry):
            if entry.fault=='timeout':raise httpx.ReadTimeout('controlled fixture',request=request)
            if entry.fault=='transport':raise httpx.ConnectError('controlled fixture',request=request)
            return httpx.Response(entry.status,content=entry.response_text.encode('utf-8'))
        transports[entry.deployment_id]=httpx.MockTransport(handle)
        availability[entry.deployment_id]=Availability(entry.availability,entry.retry_after_seconds)
    return transports,availability
