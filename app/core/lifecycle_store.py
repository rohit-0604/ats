"""Identified single-project SQLite ledger. Atomic state, commands and audit."""
from __future__ import annotations
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3
from uuid import uuid4
from app.core.baseline_files import validate_path
from app.baseline_contracts import M0Error
from app.lifecycle_contracts import (
    LifecycleError, LifecycleStoreV1, LedgerStateV1, LifecycleEventV1, CommandV1,
    CommandResultV1, BudgetPolicyV1, UsageV1, Record, MAX_STATE, MAX_STORE, MAX_INTEGER, MAX_EVENTS,
    canonical_lifecycle_bytes as wire, POLICY_VERSION, v, digest,
)

APPLICATION_ID=0x41545334
SCHEMA=(
 'CREATE TABLE metadata(id INTEGER PRIMARY KEY CHECK(id=1), content BLOB NOT NULL)',
 'CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1), content BLOB NOT NULL)',
 'CREATE TABLE commands(request_id TEXT PRIMARY KEY, command BLOB NOT NULL, result BLOB NOT NULL)',
 'CREATE TABLE events(sequence INTEGER PRIMARY KEY, run_id TEXT, effect_id TEXT, kind TEXT NOT NULL, content BLOB NOT NULL)',
 'CREATE TABLE evidence(digest TEXT PRIMARY KEY, run_id TEXT NOT NULL, content BLOB NOT NULL)',
)
SCHEMA+=tuple(f"CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'immutable M4 record'); END"
              for table in ('metadata','commands','events','evidence') for action in ('UPDATE','DELETE'))
SCHEMA+=("CREATE TRIGGER state_no_delete BEFORE DELETE ON state BEGIN SELECT RAISE(ABORT,'immutable M4 identity'); END",)


def checked_path(path,exists=True):
    try:
        result=validate_path(path,database=True,exists=exists)
        if result.exists() and result.stat().st_nlink!=1:raise LifecycleError('PATH_POLICY')
        return result
    except M0Error:raise LifecycleError('PATH_POLICY') from None
    except OSError:raise LifecycleError('STORE_FAILURE') from None


def sql_error(exc):
    name=getattr(exc,'sqlite_errorname','')
    if name.startswith(('SQLITE_BUSY','SQLITE_LOCKED')):return LifecycleError('STORE_BUSY')
    if name.startswith(('SQLITE_CORRUPT','SQLITE_NOTADB','SQLITE_CONSTRAINT')):return LifecycleError('INTEGRITY_ERROR')
    return LifecycleError('STORE_FAILURE')


@dataclass(frozen=True)
class LocalLifecycleContext:
    store_id:str
    project_id:str
    role:str
    owner_epoch:int
    seal:object


@dataclass(frozen=True)
class Update:
    state:LedgerStateV1
    kind:str
    run_id:str|None=None
    effect_id:str|None=None
    attempt_id:str|None=None
    authority:object=None
    budget_delta:UsageV1=UsageV1()
    evidence:tuple[tuple[str,bytes],...]=()
    second_kind:str|None=None
    code:str='OK'


class LifecycleStore:
    def __init__(self,path):
        self.path=Path(path)
        self._seal=object()
    def _checkpoint(self,stage):
        """Trusted fault seam; never used for external dispatch."""
    @staticmethod
    def initialize(path,project,review_store_id,budget_policy,now):
        budget_policy=BudgetPolicyV1.model_validate(budget_policy)
        metadata=v(LifecycleStoreV1,store_id=str(uuid4()),project=project,
            authority_binding_id=str(uuid4()),review_store_id=review_store_id,policy_version=POLICY_VERSION,created_at=now)
        state=v(LedgerStateV1,revision=0,event_sequence=0,owner_epoch=0,last_observed_at=now,
            budget_policy=budget_policy,m0_high_water=0,review_high_water=0,runs=(),effects=(),attempts=(),grants=())
        path=checked_path(path,exists=False)
        try:
            fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);os.close(fd)
        except FileExistsError:raise LifecycleError('STORE_EXISTS') from None
        except OSError:raise LifecycleError('STORE_FAILURE') from None
        con=None
        try:
            con=sqlite3.connect(path,isolation_level=None)
            con.execute('PRAGMA journal_mode=DELETE');con.execute('PRAGMA synchronous=FULL')
            con.execute('PRAGMA foreign_keys=ON');con.execute('BEGIN IMMEDIATE')
            for sql in SCHEMA:con.execute(sql)
            con.execute(f'PRAGMA application_id={APPLICATION_ID}');con.execute('PRAGMA user_version=1')
            con.execute('INSERT INTO metadata VALUES(1,?)',(wire(metadata),))
            con.execute('INSERT INTO state VALUES(1,?)',(wire(state),));con.execute('COMMIT')
            return metadata
        except sqlite3.Error as exc:raise sql_error(exc) from None
        finally:
            if con is not None:con.close()
    @contextmanager
    def _open(self,write=False):
        path=checked_path(self.path)
        con=None
        try:
            with path.open('rb') as stream:header=stream.read(100)
            if len(header)!=100 or header[:16]!=b'SQLite format 3\0':raise LifecycleError('INTEGRITY_ERROR')
            if int.from_bytes(header[68:72],'big')!=APPLICATION_ID:raise LifecycleError('STORE_IDENTITY_MISMATCH')
            if int.from_bytes(header[60:64],'big')!=1:raise LifecycleError('UNSUPPORTED_VERSION')
            if header[18:20]!=b'\x01\x01':raise LifecycleError('INTEGRITY_ERROR')
            con=sqlite3.connect(path.as_uri()+('?mode=rw' if write else '?mode=ro'),uri=True,isolation_level=None,timeout=5)
            con.execute('PRAGMA foreign_keys=ON');con.execute('PRAGMA busy_timeout=5000')
            if con.execute('PRAGMA foreign_keys').fetchone()[0]!=1:raise LifecycleError('STORE_FAILURE')
            if con.execute('PRAGMA application_id').fetchone()[0]!=APPLICATION_ID:raise LifecycleError('STORE_IDENTITY_MISMATCH')
            if con.execute('PRAGMA user_version').fetchone()[0]!=1:raise LifecycleError('UNSUPPORTED_VERSION')
            actual={" ".join(r[0].split()) for r in con.execute("SELECT sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL")}
            if actual!={" ".join(s.split()) for s in SCHEMA}:raise LifecycleError('INTEGRITY_ERROR')
            if con.execute('PRAGMA page_count').fetchone()[0]*con.execute('PRAGMA page_size').fetchone()[0]>MAX_STORE:
                raise LifecycleError('LIMIT_EXCEEDED')
            if write:
                if con.execute('PRAGMA journal_mode=DELETE').fetchone()[0]!='delete':raise LifecycleError('INTEGRITY_ERROR')
                con.execute('PRAGMA synchronous=FULL')
                if con.execute('PRAGMA synchronous').fetchone()[0]!=2:raise LifecycleError('STORE_FAILURE')
            else:con.execute('BEGIN')
            yield con
        except sqlite3.Error as exc:
            if not write and Path(str(path)+'-journal').exists() and getattr(exc,'sqlite_errorname','').startswith('SQLITE_READONLY'):
                raise LifecycleError('RECOVERY_REQUIRED') from None
            raise sql_error(exc) from None
        except OSError:raise LifecycleError('STORE_FAILURE') from None
        finally:
            if con is not None:con.close()
    @contextmanager
    def _transaction(self):
        with self._open(True) as con:
            con.execute('BEGIN IMMEDIATE');committing=False
            try:
                yield con
                self._checkpoint('before_commit');committing=True;con.execute('COMMIT');self._checkpoint('committed')
            except BaseException as exc:
                if con.in_transaction:con.execute('ROLLBACK')
                if committing:
                    error=LifecycleError('COMMIT_OUTCOME_UNKNOWN')
                    error.interrupted=isinstance(exc,KeyboardInterrupt)
                    raise error from None
                if isinstance(exc,sqlite3.Error):raise sql_error(exc) from None
                if isinstance(exc,OSError):raise LifecycleError('STORE_FAILURE') from None
                raise
    @staticmethod
    def _decode(cls,raw):
        try:
            if raw is None or type(raw) is not bytes or len(raw)>MAX_STATE:raise LifecycleError('INTEGRITY_ERROR')
            obj=cls.model_validate(json.loads(raw.decode('utf-8')))
            if wire(obj)!=raw:raise LifecycleError('INTEGRITY_ERROR')
            return obj
        except (ValueError,TypeError,LifecycleError):raise LifecycleError('INTEGRITY_ERROR') from None
    def _load(self,con):
        mr=con.execute('SELECT content FROM metadata WHERE id=1').fetchone()
        sr=con.execute('SELECT content FROM state WHERE id=1').fetchone()
        if mr is None or sr is None:raise LifecycleError('INTEGRITY_ERROR')
        meta=self._decode(LifecycleStoreV1,mr[0]);state=self._decode(LedgerStateV1,sr[0])
        total,last=con.execute('SELECT count(*),coalesce(max(sequence),0) FROM events').fetchone()
        commands=con.execute('SELECT count(*) FROM commands').fetchone()[0]
        if total!=last or last!=state.event_sequence or commands!=state.revision:raise LifecycleError('INTEGRITY_ERROR')
        if any(r.request.project_id!=meta.project.project_id for r in state.runs):raise LifecycleError('INTEGRITY_ERROR')
        if any(a.store_id!=meta.store_id or a.context.project_id!=meta.project.project_id for a in state.attempts):
            raise LifecycleError('INTEGRITY_ERROR')
        for effect in state.effects:
            if effect.attempt_id is not None:
                attempt=next(a for a in state.attempts if a.context.attempt_id==effect.attempt_id)
                run=next(r for r in state.runs if r.run_id==effect.run_id)
                if (attempt.context.run_id,attempt.input_digest)!=(effect.run_id,effect.input_digest):raise LifecycleError('INTEGRITY_ERROR')
                if (attempt.context.baseline_digest,attempt.context.plan_digest,attempt.context.package_digest)!=(
                    run.input_refs.baseline_digest,run.input_refs.plan_digest,run.input_refs.package_digest):raise LifecycleError('INTEGRITY_ERROR')
        return meta,state
    def snapshot(self):
        with self._open() as con:return self._load(con)
    def operator_context(self):
        meta,state=self.snapshot()
        return LocalLifecycleContext(meta.store_id,meta.project.project_id,'operator',state.owner_epoch,self._seal)
    def recovery_context(self):
        """Explicit writable setup may recover only this header-identified M4 store."""
        with self._open(True) as con:
            meta,state=self._load(con)
            return LocalLifecycleContext(meta.store_id,meta.project.project_id,'operator',state.owner_epoch,self._seal)
    def _context(self,context,meta,state,roles):
        if (type(context) is not LocalLifecycleContext or context.seal is not self._seal
            or (context.store_id,context.project_id)!=(meta.store_id,meta.project.project_id) or context.role not in roles):
            raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
        if context.role=='controller' and context.owner_epoch!=state.owner_epoch:raise LifecycleError('STALE_OWNER')
    def _existing(self,con,command):
        row=con.execute('SELECT command,result FROM commands WHERE request_id=?',(command.request_id,)).fetchone()
        if row is None:return None
        if row[0]!=wire(command):raise LifecycleError('REQUEST_ID_CONFLICT')
        return self._decode(CommandResultV1,row[1])
    def replay(self,command,context,roles):
        command=CommandV1.model_validate(command)
        with self._open() as con:
            meta,state=self._load(con);self._context(context,meta,state,roles)
            return self._existing(con,command)
    def _apply(self,command,context,roles,now,mutate):
        command=CommandV1.model_validate(command)
        with self._transaction() as con:
            meta,state=self._load(con);self._context(context,meta,state,roles)
            old=self._existing(con,command)
            if old is not None:return old,False
            if command.expected_revision!=state.revision:raise LifecycleError('STALE_SEQUENCE')
            run=next((r for r in state.runs if r.run_id==command.run_id),None)
            if command.run_id is not None and (run is None or run.state_revision!=command.expected_run_revision):
                raise LifecycleError('STALE_SEQUENCE')
            if state.revision==MAX_INTEGER or state.event_sequence>=MAX_INTEGER-2:raise LifecycleError('SEQUENCE_EXHAUSTED')
            try:
                if now<state.last_observed_at:raise LifecycleError('CLOCK_UNSAFE')
                update=mutate(meta,state,con)
                code=update.code
            except LifecycleError as exc:
                if exc.code in ('STORE_FAILURE','INTEGRITY_ERROR','RECOVERY_REQUIRED','STORE_IDENTITY_MISMATCH'):raise
                denied_state=state
                if run and run.status not in ('completed','partial','failed','cancelled','cancelling') and exc.code in (
                    'BUDGET_EXHAUSTED','DEADLINE_EXPIRED','CLOCK_UNSAFE','AUTHORITY_DENIED','GRANT_REVOKED','USAGE_OVERRUN','STALE_AUTHORITY'):
                    denied_run=run.model_copy(update={'status':'waiting_review' if exc.code=='AUTHORITY_DENIED' else 'blocked',
                        'reason_codes':(exc.code,),'state_revision':run.state_revision+1})
                    denied_state=state.model_copy(update={'runs':tuple(denied_run if r.run_id==run.run_id else r for r in state.runs)})
                update=Update(denied_state,'admission_denied',command.run_id,command.effect_id)
                code=exc.code
            next_state=update.state.model_copy(update={'revision':state.revision+1,
                'event_sequence':state.event_sequence+1+int(update.second_kind is not None),
                'last_observed_at':max(now,state.last_observed_at)})
            changed_run=next((r for r in next_state.runs if r.run_id==update.run_id),None)
            result=v(CommandResultV1,ok=code=='OK',code=code,request_id=command.request_id,
                revision=next_state.revision,run_id=update.run_id,run_revision=changed_run.state_revision if changed_run else None,
                effect_id=update.effect_id,attempt_id=update.attempt_id,execution_authorized=False,synthetic_only=True)
            for index,kind in enumerate((update.kind,)+((update.second_kind,) if update.second_kind else ())):
                event=v(LifecycleEventV1,store_id=meta.store_id,project_id=meta.project.project_id,
                    run_id=update.run_id,run_revision=changed_run.state_revision if changed_run else None,
                    event_sequence=state.event_sequence+index+1,request_id=command.request_id,kind=kind,
                    reason_code=code,phase=changed_run.phase if changed_run else None,status=changed_run.status if changed_run else None,
                    effect_id=update.effect_id,attempt_id=update.attempt_id,authority=update.authority,
                    budget_delta=update.budget_delta if index==0 else UsageV1(),
                    evidence_refs=tuple(d for d,_ in update.evidence),recorded_at=now)
                if changed_run:
                    used=con.execute('SELECT count(*) FROM events WHERE run_id=?',(changed_run.run_id,)).fetchone()[0]
                    remaining=0
                    for effect in next_state.effects:
                        if effect.run_id!=changed_run.run_id or effect.stopped and effect.held==UsageV1():continue
                        spent=con.execute("SELECT count(*) FROM events WHERE effect_id=? AND kind!='admission_denied'",(effect.effect_id,)).fetchone()[0]
                        if effect.effect_id==event.effect_id and kind!='admission_denied':spent+=1
                        # 24 slots cover the bounded receipt refinements as well as
                        # cancellation/recovery; the specification requires >=12.
                        remaining+=max(0,24-spent)
                    final_slots=0 if changed_run.finalized_event_sequence is not None else 2
                    if used+1+remaining+final_slots>MAX_EVENTS:raise LifecycleError('LIMIT_EXCEEDED')
                con.execute('INSERT INTO events VALUES(?,?,?,?,?)',(event.event_sequence,event.run_id,event.effect_id,event.kind,wire(event)))
            for key,raw in update.evidence:
                if digest(raw)!=key:raise LifecycleError('INTEGRITY_ERROR')
                prior=con.execute('SELECT content FROM evidence WHERE digest=?',(key,)).fetchone()
                if prior is not None and prior[0]!=raw:raise LifecycleError('INTEGRITY_ERROR')
                if prior is None:con.execute('INSERT INTO evidence VALUES(?,?,?)',(key,update.run_id,raw))
            con.execute('INSERT INTO commands VALUES(?,?,?)',(command.request_id,wire(command),wire(result)))
            con.execute('UPDATE state SET content=? WHERE id=1',(wire(next_state),))
            self._checkpoint('state_written')
            if con.execute('PRAGMA page_count').fetchone()[0]*con.execute('PRAGMA page_size').fetchone()[0]>MAX_STORE:
                raise LifecycleError('LIMIT_EXCEEDED')
        return result,True
    def history(self,after=0,limit=100):
        if type(after) is not int or not 0<=after<=MAX_INTEGER or type(limit) is not int or not 1<=limit<=1000:
            raise LifecycleError('INVALID_INPUT')
        with self._open() as con:
            meta,state=self._load(con)
            rows=con.execute('SELECT sequence,content FROM events WHERE sequence>? ORDER BY sequence LIMIT ?',(after,limit)).fetchall()
            result=tuple(self._decode(LifecycleEventV1,row[1]) for row in rows)
            if any(e.event_sequence!=row[0] or e.store_id!=meta.store_id or e.project_id!=meta.project.project_id for e,row in zip(result,rows)):
                raise LifecycleError('INTEGRITY_ERROR')
            return result,state.event_sequence
    def evidence(self,key):
        with self._open() as con:
            self._load(con);row=con.execute('SELECT content FROM evidence WHERE digest=?',(key,)).fetchone()
            if row is None:raise LifecycleError('EVIDENCE_REQUIRED')
            if digest(row[0])!=key:raise LifecycleError('INTEGRITY_ERROR')
            return row[0]
    def completion_replay(self,effect_id,evidence_digest):
        with self._open() as con:
            self._load(con)
            for raw, in con.execute('SELECT content FROM events WHERE effect_id=? ORDER BY sequence DESC LIMIT 16',(effect_id,)):
                event=self._decode(LifecycleEventV1,raw)
                if event.kind in ('effect_outcome','cancellation_observed','usage_settled') and evidence_digest in event.evidence_refs:
                    row=con.execute('SELECT result FROM commands WHERE request_id=?',(event.request_id,)).fetchone()
                    if row is None:raise LifecycleError('INTEGRITY_ERROR')
                    return self._decode(CommandResultV1,row[0])
        raise LifecycleError('INTEGRITY_ERROR')
