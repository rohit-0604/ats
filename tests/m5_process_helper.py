"""Trusted local SQLite/fake-supervisor fault harness. No generated code."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from m5_support import FixtureClock, SYNTHETIC_KEY
from app.core.execution_lifecycle_store import ExecutionLifecycleStore
from app.core.execution_lifecycle_service import ExecutionLifecycleService
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.core.worker_protocol import FakeSupervisor
from app.execution_lifecycle_contracts import ExecutionCommandV2


def emit(value):
    print(json.dumps(value), flush=True)


if __name__ == '__main__':
    config = json.loads(sys.stdin.readline())
    root = Path(config['root'])
    if config['operation'] == 'lock':
        connection = sqlite3.connect(root/'v2.sqlite3', isolation_level=None)
        try:
            connection.execute('BEGIN EXCLUSIVE')
            emit({'stage':'locked'})
            assert sys.stdin.readline().strip() == 'release'
            connection.execute('ROLLBACK')
        finally:
            connection.close()
    elif config['operation'] == 'revoke_plan':
        import time
        from uuid import uuid4
        from app.review_contracts import ReviewCommandV1
        store = PackageReviewStore(root/'packages.sqlite3')
        command = ReviewCommandV1(schema_version=1,project_id=config['project'],kind='plan',subject_digest=config['digest'],
            decision='revoke',note='Synthetic plan revoker',request_id=str(uuid4()),expected_sequence=store.snapshot().sequence,expected_m0_sequence=None)
        def barrier(stage):
            if stage == 'before_commit':
                emit({'stage':'before_commit'})
                assert sys.stdin.readline().strip() == 'commit'
                emit({'stage':'enter_commit','time':time.perf_counter_ns()})
        store._checkpoint = barrier
        store.record_review(command,store.local_context())
        emit({'stage':'committed','time':time.perf_counter_ns()})
    elif config['operation'] in ('crash', 'race'):
        clock = FixtureClock()
        store = ExecutionLifecycleStore(root/'v2.sqlite3')
        supervisor = FakeSupervisor(root/'spool',SYNTHETIC_KEY,config['deployment'],clock)
        service = ExecutionLifecycleService(store,ReviewStore(root/'baseline.sqlite3'),PackageReviewStore(root/'packages.sqlite3'),supervisor,clock)
        controller = service.controller(store.operator_context())
        _, state = store.snapshot()
        command = ExecutionCommandV2.model_validate(config['command'])
        run = service.run(state,command.run_id)
        command = command.model_copy(update={'owner_epoch':state.owner_epoch,'expected_revision':state.revision,'expected_run_revision':run.revision})
        emit({'stage':'command','command':command.model_dump(mode='json')})
        if config['operation'] == 'race':
            assert sys.stdin.readline().strip() == 'go'
            try:
                result = service.command(command,controller)
                emit({'stage':'result','code':result.code})
            except Exception as error:
                emit({'stage':'result','code':getattr(error,'code',type(error).__name__)})
            sys.exit(0)
        original_open = store.open
        @contextmanager
        def small_cache(*,write=False):
            with original_open(write=write) as connection:
                if write:
                    connection.execute('PRAGMA cache_size=1')
                yield connection
        store.open = small_cache
        def fault(stage):
            if stage == config['stage']:
                os._exit(73)
        store._checkpoint = fault
        service._checkpoint = fault
        supervisor._checkpoint = fault
        service.command(command,controller)
        raise AssertionError('Requested fault stage was not reached')
