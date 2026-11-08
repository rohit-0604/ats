"""Real-process barriers over the actual V2 controller and LangGraph."""
import asyncio
import json
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx
from app.core.model_effects import OperationalModelEffects
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.generation_contracts import GenerationError


def main():
    operation, root, rid, response = sys.argv[1:5]
    workspace = ProductWorkspace(root)
    service = OperationalModelEffects(workspace)
    context = service.operator_context()
    if operation == 'reserve':
        print('READY', flush=True)
        assert sys.stdin.readline().strip() == 'go'
        try:
            service.reserve(rid, str(uuid4()), context)
            print('OK', flush=True)
        except GenerationError as error:
            print(error.code, flush=True)
        return
    if operation == 'inflight':
        async def handler(request):
            print('INFLIGHT', flush=True)
            await asyncio.Event().wait()
        with workspace.locked():
            result = service.simulate(rid, httpx.MockTransport(handler), context)
        print(json.dumps(result['state']), flush=True)
        return
    if operation == 'guarded-launch':
        def guarded(stage):
            if stage == 'before_launch_commit':
                print('GUARDED', flush=True)
                assert sys.stdin.readline().strip() == 'commit'
            if stage == 'committed':
                print(json.dumps(dict(stage='launch_committed',time=time.perf_counter_ns())),flush=True)
        service._checkpoint=guarded
        service.launch(rid,str(uuid4()),context)
        return
    targets = {'register-before':'before_registration_claim', 'register-after':'registration_claimed',
        'crash-before':'before_launch_commit', 'crash-after':'launch_committed',
        'crash-receipt':'response_persisted', 'crash-claim':'registration_claimed',
        'crash-registration':'candidate_registered'}
    target = targets[operation]
    def checkpoint(self, stage):
        if stage == target:
            if operation.startswith('crash-'):
                os._exit(75)
            print('BARRIER', flush=True)
            assert sys.stdin.readline().strip() == 'go'
    OperationalModelEffects._checkpoint = checkpoint
    result = ProductWorkflow(workspace).simulate_model_effect(rid, response, operational=True)
    print(json.dumps(dict(stage=result['stage'], plan_digest=result.get('plan_digest'))), flush=True)


if __name__ == '__main__':
    main()
