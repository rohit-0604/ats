"""Trusted process barriers for actual SQLite races; never runs generated code."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import json
import time
from contextlib import contextmanager
from uuid import uuid4
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.baseline_contracts import ReviewCommandV1 as M0Command
from app.review_contracts import ReviewCommandV1


def emit(value):
    print(json.dumps(value), flush=True)


def revoke():
    kind, root, project, digest = sys.argv[2:6]
    root = Path(root)
    store = ReviewStore(root/'baseline.sqlite3') if kind == 'm0' else PackageReviewStore(root/'packages.sqlite3')
    if len(sys.argv)>6:
        # Deliberately longer-lived writer isolates the public reader's 5s timeout
        # from an equal-duration writer timeout. Locking/commit remain real SQLite.
        original_open=store._open
        @contextmanager
        def long_writer(write=False):
            with original_open(write) as connection:
                if write:connection.execute('PRAGMA busy_timeout=15000')
                yield connection
        store._open=long_writer
    if kind == 'm0':
        command = M0Command(schema_version=1,project_id=project,subject_digest=digest,decision='revoke',
            reason='Synthetic process revoke',request_id=str(uuid4()),
            expected_sequence=store.inspect(project,digest).review.project_sequence)
        context = store.local_context(project)
    else:
        command = ReviewCommandV1(schema_version=1,project_id=project,kind='package',subject_digest=digest,
            decision='revoke',note='Synthetic process revoke',request_id=str(uuid4()),
            expected_sequence=store.snapshot().sequence,expected_m0_sequence=None)
        context = store.local_context()
    def barrier(stage):
        if stage == 'before_commit':
            emit({'stage':'before_commit'})
            assert sys.stdin.readline().strip() == 'commit'
            emit({'stage':'enter_commit','time':time.perf_counter_ns()})
    store._checkpoint = barrier
    try:
        store.record_review(command,context)
        emit({'stage':'committed','time':time.perf_counter_ns()})
    except Exception as exc:
        emit({'stage':'error','code':getattr(exc,'code',type(exc).__name__)})


if __name__ == '__main__':
    if sys.argv[1] == 'revoke': revoke()
    elif sys.argv[1] == 'lifecycle_crash':
        import os
        from contextlib import contextmanager
        from app.core.lifecycle_store import LifecycleStore
        from app.core.lifecycle_service import LifecycleService
        from app.lifecycle_contracts import CommandV1, ReferenceV1, v
        config=json.loads(sys.stdin.readline());root=Path(config['root'])
        class FixtureClock:
            def now(self):return '2026-11-06T00:00:00.000000Z'
            def monotonic_ms(self):return 0
        store=LifecycleStore(root/'lifecycle.sqlite3')
        service=LifecycleService(store,ReviewStore(root/'baseline.sqlite3'),PackageReviewStore(root/'packages.sqlite3'),FixtureClock())
        operator=store.operator_context();controller=service.controller(operator)
        def command(op,payload,effect=None):
            state=store.snapshot()[1];run=next(r for r in state.runs if r.run_id==config['run_id'])
            return v(CommandV1,request_id=str(uuid4()),expected_revision=state.revision,
                expected_run_revision=run.state_revision,operation=op,run_id=run.run_id,effect_id=effect,payload=payload)
        if config['operation']=='launch':
            service.command(command('refresh',v(ReferenceV1,reference=None)),controller)
        from app.lifecycle_contracts import ReserveRequestV1
        payload=ReserveRequestV1.model_validate(config['payload']) if config['operation']=='reserve' else v(ReferenceV1,reference=None)
        target=command(config['operation'],payload,config.get('effect_id'))
        emit({'stage':'command','command':target.model_dump(mode='json')})
        original_open=store._open
        @contextmanager
        def small_cache(write=False):
            with original_open(write) as con:
                if write:con.execute('PRAGMA cache_size=1')
                yield con
        store._open=small_cache
        def crash(stage):
            if stage==config['stage']:
                if stage=='after_dispatch':(root/'synthetic-effect.marker').write_text('synthetic-only',encoding='utf-8')
                os._exit(73)
        store._checkpoint=crash;service._checkpoint=crash
        service.command(target,controller)
        raise AssertionError('Crash stage was not reached')
