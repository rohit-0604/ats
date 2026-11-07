"""M5 P1 successor ledger primitives. No migration or execution entry point.

The schema is deliberately separate from M4. Authority locks are acquired by the
service before entering this ledger; transaction callbacks are trusted local code.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3

from app.core.lifecycle_store import checked_path, sql_error
from app.core.lifecycle_policy import sum_usage
from app.lifecycle_contracts import LifecycleError, MAX_STORE, UsageV1
from app.worker_contracts import canonical_worker_bytes as wire, decode_record, identity
from app.execution_lifecycle_contracts import (
    ExecutionLedgerV2, ExecutionStateV2, ExecutionCommandV2, ExecutionResultV2, ExecutionEventV2,
    execution_input_digest,
)

APPLICATION_ID = 0x41545335
USER_VERSION = 2
MAX_EVENTS = 10000
EFFECT_HEADROOM = 64
SCHEMA = (
    'CREATE TABLE metadata(id INTEGER PRIMARY KEY CHECK(id=1), content BLOB NOT NULL)',
    'CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1), content BLOB NOT NULL)',
    'CREATE TABLE commands(request_id TEXT PRIMARY KEY, command BLOB NOT NULL, result BLOB NOT NULL)',
    'CREATE TABLE events(sequence INTEGER PRIMARY KEY, run_id TEXT, effect_id TEXT, operation TEXT NOT NULL, code TEXT NOT NULL, content BLOB NOT NULL)',
    'CREATE TABLE records(digest TEXT PRIMARY KEY, family TEXT NOT NULL, content BLOB NOT NULL)',
)
SCHEMA += tuple(
    f"CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'immutable M5 record'); END"
    for table in ('metadata', 'commands', 'events', 'records') for action in ('UPDATE', 'DELETE')
)
SCHEMA += ("CREATE TRIGGER state_no_delete BEFORE DELETE ON state BEGIN SELECT RAISE(ABORT,'immutable M5 identity'); END",)


@dataclass(frozen=True)
class ExecutionContext:
    store_id: str
    role: str
    owner_epoch: int
    seal: object


class ExecutionLifecycleStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._seal = object()

    def _checkpoint(self, stage: str) -> None:
        """Trusted fault seam. Never loaded from persisted input."""

    @staticmethod
    def create(path: Path, metadata: bytes, state: bytes) -> None:
        path = checked_path(path, exists=False)
        try:
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
            os.close(descriptor)
        except FileExistsError:
            raise LifecycleError('STORE_EXISTS') from None
        except OSError:
            raise LifecycleError('STORE_FAILURE') from None
        connection = None
        try:
            connection = sqlite3.connect(path, isolation_level=None)
            connection.execute('PRAGMA journal_mode=DELETE')
            connection.execute('PRAGMA synchronous=FULL')
            connection.execute('BEGIN IMMEDIATE')
            for statement in SCHEMA:
                connection.execute(statement)
            connection.execute(f'PRAGMA application_id={APPLICATION_ID}')
            connection.execute(f'PRAGMA user_version={USER_VERSION}')
            connection.execute('INSERT INTO metadata VALUES(1,?)', (metadata,))
            connection.execute('INSERT INTO state VALUES(1,?)', (state,))
            connection.execute('COMMIT')
        except sqlite3.Error as error:
            raise sql_error(error) from None
        finally:
            if connection is not None:
                connection.close()

    @contextmanager
    def open(self, *, write: bool = False):
        path = checked_path(self.path)
        connection = None
        try:
            with path.open('rb') as stream:
                header = stream.read(100)
            if len(header) != 100 or header[:16] != b'SQLite format 3\0':
                raise LifecycleError('INTEGRITY_ERROR')
            if int.from_bytes(header[68:72], 'big') != APPLICATION_ID:
                raise LifecycleError('STORE_IDENTITY_MISMATCH')
            if int.from_bytes(header[60:64], 'big') != USER_VERSION:
                raise LifecycleError('UNSUPPORTED_VERSION')
            if header[18:20] != b'\x01\x01':
                raise LifecycleError('INTEGRITY_ERROR')
            connection = sqlite3.connect(path.as_uri() + ('?mode=rw' if write else '?mode=ro'),
                                         uri=True, isolation_level=None, timeout=5)
            connection.execute('PRAGMA busy_timeout=5000')
            connection.execute('PRAGMA foreign_keys=ON')
            actual = {row[0] for row in connection.execute(
                "SELECT sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL")}
            if actual != set(SCHEMA):
                raise LifecycleError('INTEGRITY_ERROR')
            if connection.execute('PRAGMA application_id').fetchone()[0] != APPLICATION_ID:
                raise LifecycleError('STORE_IDENTITY_MISMATCH')
            if connection.execute('PRAGMA user_version').fetchone()[0] != USER_VERSION:
                raise LifecycleError('UNSUPPORTED_VERSION')
            if connection.execute('PRAGMA journal_mode').fetchone()[0] != 'delete':
                raise LifecycleError('INTEGRITY_ERROR')
            if connection.execute('PRAGMA page_count').fetchone()[0] * connection.execute('PRAGMA page_size').fetchone()[0] > MAX_STORE:
                raise LifecycleError('LIMIT_EXCEEDED')
            if write:
                connection.execute('PRAGMA synchronous=FULL')
                if connection.execute('PRAGMA synchronous').fetchone()[0] != 2:
                    raise LifecycleError('STORE_FAILURE')
            else:
                connection.execute('BEGIN')
            yield connection
        except sqlite3.Error as error:
            if not write and Path(str(path) + '-journal').exists() and getattr(error, 'sqlite_errorname', '').startswith('SQLITE_READONLY'):
                raise LifecycleError('RECOVERY_REQUIRED') from None
            raise sql_error(error) from None
        except OSError:
            raise LifecycleError('STORE_FAILURE') from None
        finally:
            if connection is not None:
                connection.close()

    @contextmanager
    def transaction(self):
        with self.open(write=True) as connection:
            connection.execute('BEGIN IMMEDIATE')
            committing = False
            try:
                yield connection
                self._checkpoint('before_commit')
                committing = True
                connection.execute('COMMIT')
                self._checkpoint('committed')
            except BaseException:
                if connection.in_transaction:
                    connection.execute('ROLLBACK')
                if committing:
                    raise LifecycleError('COMMIT_OUTCOME_UNKNOWN') from None
                raise

    @staticmethod
    def decode(cls, raw):
        value = decode_record(cls, raw)
        if wire(value) != raw:
            raise LifecycleError('INTEGRITY_ERROR')
        return value

    def load(self, connection):
        metadata = connection.execute('SELECT content FROM metadata WHERE id=1').fetchone()
        state = connection.execute('SELECT content FROM state WHERE id=1').fetchone()
        if metadata is None or state is None:
            raise LifecycleError('INTEGRITY_ERROR')
        metadata = self.decode(ExecutionLedgerV2, metadata[0])
        state = self.decode(ExecutionStateV2, state[0])
        count, last = connection.execute('SELECT count(*),coalesce(max(sequence),0) FROM events').fetchone()
        predecessor = metadata.predecessor
        event_offset = predecessor.event_sequence if predecessor else 0
        revision_offset = predecessor.revision if predecessor else 0
        if count != state.event_sequence-event_offset or (last if count else event_offset) != state.event_sequence or connection.execute('SELECT count(*) FROM commands').fetchone()[0]+revision_offset != state.revision:
            raise LifecycleError('INTEGRITY_ERROR')
        if predecessor:
            if (state.historical_consumed, state.historical_held) != (predecessor.consumed, predecessor.held):
                raise LifecycleError('INTEGRITY_ERROR')
            if state.owner_epoch < predecessor.owner_epoch or state.m0_high_water < predecessor.m0_high_water or state.review_high_water < predecessor.review_high_water:
                raise LifecycleError('STALE_AUTHORITY')
        elif state.historical_consumed != UsageV1() or state.historical_held != UsageV1():
            raise LifecycleError('INTEGRITY_ERROR')
        if any(run.request.project_id != metadata.project.project_id for run in state.runs):
            raise LifecycleError('AUTHORITY_MISMATCH')
        for effect in state.effects:
            run = next(run for run in state.runs if run.run_id == effect.run_id)
            if effect.input_digest != execution_input_digest(run,effect.request,state.policy):
                raise LifecycleError('INTEGRITY_ERROR')
            if effect.context and (effect.context.project_id, effect.context.baseline_digest, effect.context.plan_digest, effect.context.package_digest) != (
                metadata.project.project_id, run.request.subjects.baseline_digest, run.request.subjects.plan_digest, run.request.subjects.package_digest):
                raise LifecycleError('INTEGRITY_ERROR')
        return metadata, state

    def snapshot(self):
        with self.open() as connection:
            return self.load(connection)

    def operator_context(self, *, recover=False):
        # Writable recovery is explicit and restricted to a validated V2 header.
        with self.open(write=recover) as connection:
            metadata, state = self.load(connection)
            if metadata.predecessor is not None:
                raise LifecycleError('SCOPE_DENIED')
            return ExecutionContext(metadata.store_id, 'operator', state.owner_epoch, self._seal)

    def check_context(self, context, metadata, state, roles):
        if metadata.predecessor is not None:
            raise LifecycleError('SCOPE_DENIED')
        if type(context) is not ExecutionContext or context.seal is not self._seal or context.store_id != metadata.store_id or context.role not in roles:
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        if context.role == 'controller' and context.owner_epoch != state.owner_epoch:
            raise LifecycleError('STALE_OWNER')

    def existing(self, connection, command):
        row = connection.execute('SELECT command,result FROM commands WHERE request_id=?', (command.request_id,)).fetchone()
        if row is None:
            return None
        if row[0] != wire(command):
            raise LifecycleError('REQUEST_ID_CONFLICT')
        return self.decode(ExecutionResultV2, row[1])

    def replay(self, command, context, roles):
        with self.open() as connection:
            metadata, state = self.load(connection)
            self.check_context(context, metadata, state, roles)
            return self.existing(connection, command)

    def receipt_result(self, effect_id, receipt_digest):
        with self.open() as connection:
            self.load(connection)
            for raw, in connection.execute("SELECT content FROM events WHERE effect_id=? AND operation='receipt' ORDER BY sequence DESC LIMIT 64", (effect_id,)):
                event = self.decode(ExecutionEventV2, raw)
                if event.record_digest == receipt_digest:
                    row = connection.execute('SELECT result FROM commands WHERE request_id=?', (event.request_id,)).fetchone()
                    if row is None:
                        raise LifecycleError('INTEGRITY_ERROR')
                    return self.decode(ExecutionResultV2, row[0])
        raise LifecycleError('INTEGRITY_ERROR')

    @staticmethod
    def put(connection, record):
        key = identity(record)
        raw = wire(record)
        row = connection.execute('SELECT family,content FROM records WHERE digest=?', (key,)).fetchone()
        if row is not None and row != (type(record).__name__, raw):
            raise LifecycleError('INTEGRITY_ERROR')
        if row is None:
            connection.execute('INSERT INTO records VALUES(?,?,?)', (key, type(record).__name__, raw))
        return key

    def get(self, connection, key, cls):
        row = connection.execute('SELECT family,content FROM records WHERE digest=?', (key,)).fetchone()
        if row is None:
            raise LifecycleError('EVIDENCE_REQUIRED')
        if row[0] != cls.__name__:
            raise LifecycleError('INTEGRITY_ERROR')
        record = self.decode(cls, row[1])
        if identity(record) != key:
            raise LifecycleError('INTEGRITY_ERROR')
        return record

    def record(self, key, cls):
        with self.open() as connection:
            self.load(connection)
            return self.get(connection, key, cls)

    def apply(self, command, context, roles, now, mutate):
        command = ExecutionCommandV2.model_validate(command)
        with self.transaction() as connection:
            metadata, state = self.load(connection)
            self.check_context(context, metadata, state, roles)
            previous = self.existing(connection, command)
            if previous is not None:
                return previous, False
            if command.expected_revision != state.revision:
                raise LifecycleError('STALE_SEQUENCE')
            if command.owner_epoch != state.owner_epoch:
                raise LifecycleError('STALE_OWNER')
            run = next((run for run in state.runs if run.run_id == command.run_id), None)
            if command.run_id is not None and (run is None or command.expected_run_revision != run.revision):
                raise LifecycleError('STALE_SEQUENCE')
            if state.revision >= 2**53-2 or state.event_sequence >= 2**53-2:
                raise LifecycleError('SEQUENCE_EXHAUSTED')
            code, key, run_id, effect_id = 'OK', None, command.run_id, command.effect_id
            # Roll back callback writes on an admissible denial before auditing it.
            connection.execute('SAVEPOINT mutation')
            try:
                if now < state.last_observed_at:
                    raise LifecycleError('CLOCK_UNSAFE')
                updated, key, run_id, effect_id = mutate(metadata, state, connection)
                connection.execute('RELEASE mutation')
            except LifecycleError as error:
                connection.execute('ROLLBACK TO mutation')
                connection.execute('RELEASE mutation')
                if error.code in ('INTEGRITY_ERROR', 'STORE_FAILURE', 'RECOVERY_REQUIRED', 'STORE_IDENTITY_MISMATCH'):
                    raise
                code, updated = error.code, state
                if command.operation in ('reserve','launch','refresh','grant_issue','policy_replace') and run is not None and run.status not in ('completed','partial','failed','cancelled','cancelling') and code in (
                    'AUTHORITY_DENIED','GRANT_REVOKED','DEADLINE_EXPIRED','CLOCK_UNSAFE','STALE_AUTHORITY','USAGE_OVERRUN','BUDGET_EXHAUSTED'):
                    denied_run = run.model_copy(update={'status':'waiting_review' if code=='AUTHORITY_DENIED' else 'blocked',
                                                       'revision':run.revision+1})
                    updated = updated.model_copy(update={'runs':tuple(denied_run if item.run_id==run.run_id else item for item in updated.runs)})
                if command.operation == 'receipt' and code in ('AUTHORITY_DENIED', 'EVIDENCE_CONFLICT'):
                    selected = next((effect for effect in state.effects if effect.effect_id == command.effect_id), None)
                    if selected is not None:
                        rejected_key = identity(command.payload)
                        if rejected_key not in selected.quarantine_refs:
                            if len(selected.quarantine_refs) >= 16:
                                raise LifecycleError('LIMIT_EXCEEDED')
                            self.put(connection, command.payload)
                            selected = selected.model_copy(update={'quarantine_refs': selected.quarantine_refs+(rejected_key,),
                                'custody_conflicted': selected.custody_conflicted or code == 'EVIDENCE_CONFLICT'})
                            updated = state.model_copy(update={'effects': tuple(selected if effect.effect_id == selected.effect_id else effect for effect in state.effects)})
                        key = rejected_key
            updated = updated.model_copy(update={'revision': state.revision+1, 'event_sequence': state.event_sequence+1,
                                                  'last_observed_at': max(now, state.last_observed_at)})
            # Denials cannot consume settlement/finalizer headroom.
            remaining = 0
            for effect in updated.effects:
                if effect.state == 'voided' or effect.disposed and effect.held == UsageV1():
                    continue
                spent = connection.execute("SELECT count(*) FROM events WHERE effect_id=? AND code='OK'", (effect.effect_id,)).fetchone()[0]
                if effect.effect_id == effect_id and code == 'OK':
                    spent += 1
                remaining += max(0, EFFECT_HEADROOM-spent)
            finalizers = sum(run.finalized_event is None for run in updated.runs)*2
            if updated.event_sequence + remaining + finalizers > MAX_EVENTS:
                raise LifecycleError('LIMIT_EXCEEDED')
            selected_run = next((item for item in updated.runs if item.run_id==run_id),None)
            selected_effect = next((item for item in updated.effects if item.effect_id==effect_id),None)
            if selected_run is None and selected_effect is not None:
                selected_run = next(item for item in updated.runs if item.run_id==selected_effect.run_id)
            old_effect = next((item for item in state.effects if item.effect_id==effect_id),None)
            kinds = {'create_run':'run_created','register':'record_registered','grant_issue':'grant_issued',
                     'grant_revoke':'grant_revoked','qualification_revoke':'qualification_revoked','policy_replace':'budget_policy_issued',
                     'reserve':'effect_reserved','launch':'launch_committed','cancel':'cancel_requested','receipt':'receipt_recorded',
                     'recover':'recovery_required','finalize':'run_finalized','result_link':'reconciliation_recorded'}
            kind = kinds.get(command.operation,'authority_refreshed') if code=='OK' else 'admission_denied'
            if code=='OK' and command.operation=='refresh' and selected_run.status=='waiting_review':
                kind = 'review_waiting'
            if code=='OK' and command.operation=='receipt' and command.payload.kind=='vm_off':
                kind = 'usage_settled' if old_effect.stopped else 'effect_outcome'
            delta = UsageV1(**{dimension:max(0,getattr(selected_effect.consumed,dimension)-getattr(old_effect.consumed,dimension))
                               for dimension in UsageV1.model_fields}) if selected_effect and old_effect else UsageV1()
            phase = None if selected_run is None else 'finalization' if selected_run.finalized_event else 'results' if (
                command.operation=='result_link' or selected_effect is not None and selected_effect.stopped) else 'execution'
            event = ExecutionEventV2(schema_version=2, sequence=updated.event_sequence, store_id=metadata.store_id,
                                     project_id=metadata.project.project_id, kind=kind,
                                     run_revision=selected_run.revision if selected_run else None,
                                     status=selected_run.status if selected_run else None, phase=phase, owner_epoch=updated.owner_epoch,
                                     authority=selected_run.last_authority if selected_run and code=='OK' and command.operation in ('create_run','refresh','reserve','launch') else None,
                                     budget_delta=delta,
                                     project_consumed=sum_usage((updated.historical_consumed,*(item.consumed for item in updated.effects))),
                                     project_held=sum_usage((updated.historical_held,*(item.held for item in updated.effects))),
                                     request_id=command.request_id, run_id=selected_run.run_id if selected_run else run_id, effect_id=effect_id,
                                     operation=command.operation, code=code, record_digest=key, recorded_at=now)
            result = ExecutionResultV2(schema_version=2, request_id=command.request_id, revision=updated.revision,
                                       run_id=run_id, effect_id=effect_id, record_digest=key, ok=code == 'OK', code=code,
                                       execution_authorized=False, offline_only=True)
            connection.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',
                               (event.sequence, event.run_id, event.effect_id, event.operation, event.code, wire(event)))
            connection.execute('INSERT INTO commands VALUES(?,?,?)', (command.request_id, wire(command), wire(result)))
            connection.execute('UPDATE state SET content=? WHERE id=1', (wire(updated),))
            self._checkpoint('state_written')
            if connection.execute('PRAGMA page_count').fetchone()[0] * connection.execute('PRAGMA page_size').fetchone()[0] > MAX_STORE:
                raise LifecycleError('LIMIT_EXCEEDED')
        return result, True

    def history(self, after=0, limit=100):
        if type(after) is not int or after < 0 or type(limit) is not int or not 1 <= limit <= 1000:
            raise LifecycleError('INVALID_INPUT')
        with self.open() as connection:
            metadata, state = self.load(connection)
            rows = connection.execute('SELECT sequence,content FROM events WHERE sequence>? ORDER BY sequence LIMIT ?', (after, limit)).fetchall()
            events = tuple(self.decode(ExecutionEventV2, row[1]) for row in rows)
            if any(event.sequence != row[0] or event.store_id != metadata.store_id or event.project_id != metadata.project.project_id for event, row in zip(events, rows)):
                raise LifecycleError('INTEGRITY_ERROR')
            return events, state.event_sequence
