"""Trusted real-process barriers for synthetic model-effect qualification."""
import asyncio
import json
import os
from pathlib import Path
import sys
import time
from uuid import uuid4, uuid5, UUID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx
from app.core.product_workspace import ProductWorkspace
from app.core.model_effects import ModelEffects
from app.generation_contracts import GenerationError


def main():
    operation, root, request_id = sys.argv[1:4]
    workspace = ProductWorkspace(root)
    service = ModelEffects(workspace)
    context = service.operator_context()
    if operation == 'reserve':
        print('READY', flush=True)
        assert sys.stdin.readline().strip() == 'go'
        try:
            service.reserve(request_id, str(uuid4()), context)
            print('OK', flush=True)
        except GenerationError as error:
            print(error.code, flush=True)
    elif operation in ('crash-before', 'crash-after', 'crash-response', 'crash-outcome', 'crash-registration'):
        target = {'crash-before': 'before_launch_commit', 'crash-after': 'launch_committed',
                  'crash-response': 'response_persisted', 'crash-outcome': 'outcome_persisted',
                  'crash-registration': 'candidate_registered'}[operation]
        def crash(stage):
            if stage == target:
                os._exit(75)
        service._checkpoint = crash
        raw = Path(sys.argv[4]).read_bytes()
        if operation == 'crash-registration':
            from app.core.product_workflow import ProductWorkflow
            ModelEffects._checkpoint = lambda self, stage: crash(stage)
            ProductWorkflow(workspace).simulate_model_effect(request_id, sys.argv[4])
        else:
            service.simulate(request_id, httpx.MockTransport(lambda request: httpx.Response(200, content=raw)), context)
        raise AssertionError('Crash stage not reached')
    elif operation == 'inflight':
        raw = Path(sys.argv[4]).read_bytes()
        async def handler(request):
            print('INFLIGHT', flush=True)
            assert (await asyncio.to_thread(sys.stdin.readline)).strip() == 'finish'
            return httpx.Response(200, content=raw)
        with workspace.locked():
            result = service.simulate(request_id, httpx.MockTransport(handler), context)
        print(json.dumps(result['state']), flush=True)
    elif operation == 'guarded-launch':
        def barrier(stage):
            if stage == 'before_launch_commit':
                print('GUARDED', flush=True)
                assert sys.stdin.readline().strip() == 'commit'
            if stage == 'committed':
                print(json.dumps({'stage':'launch_committed','time':time.perf_counter_ns()}), flush=True)
        service._checkpoint = barrier
        service.launch(request_id, str(uuid5(UUID(request_id), 'launch')), context)


if __name__ == '__main__':
    main()
