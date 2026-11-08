"""Separate-process C38 barriers using fixture-native authority only."""
import asyncio
import json
import os
from pathlib import Path
import sys
import time
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import httpx
from app.core.model_effects import OperationalModelEffects
from app.core.groq_proposal_transport import FixtureSecretResolver
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.generation_contracts import GenerationError


def main():
    operation,root,rid,response=sys.argv[1:5]
    workspace=ProductWorkspace(root);service=OperationalModelEffects(workspace);context=service.operator_context()
    if operation=='reserve':
        print('READY',flush=True);assert sys.stdin.readline().strip()=='go'
        try:service.reserve(rid,str(uuid4()),context);print('OK',flush=True)
        except GenerationError as error:print(error.code,flush=True)
        return
    if operation=='inflight':
        async def pending(request):
            print('INFLIGHT',flush=True);await asyncio.Event().wait()
        with workspace.locked():
            result=service.simulate_native(rid,httpx.MockTransport(pending),
                FixtureSecretResolver('ATS_FIXTURE_CREDENTIAL_ONLY_2026'),context)
        print(json.dumps(result['state']),flush=True);return
    if operation=='guarded-launch':
        def guarded(stage):
            if stage=='before_launch_commit':
                print('GUARDED',flush=True);assert sys.stdin.readline().strip()=='commit'
            if stage=='committed':print(json.dumps(dict(stage='launch_committed',time=time.perf_counter_ns())),flush=True)
        service._checkpoint=guarded;service.launch(rid,str(uuid4()),context);return
    targets={'crash-before':'before_launch_commit','crash-after':'native_launch_acknowledged',
        'crash-permit':'native_permit_issued','crash-receipt':'response_persisted',
        'crash-claim':'registration_claimed','crash-registration':'candidate_registered',
        'register-before':'before_registration_claim','register-after':'registration_claimed'}
    def checkpoint(self,stage):
        if stage==targets[operation]:
            if operation.startswith('crash-'):os._exit(75)
            print('BARRIER',flush=True);assert sys.stdin.readline().strip()=='go'
    OperationalModelEffects._checkpoint=checkpoint
    result=ProductWorkflow(workspace).simulate_native_scenario(rid,response)
    print(json.dumps(dict(stage=result['stage'],plan_digest=result.get('plan_digest'))),flush=True)


if __name__=='__main__':main()
