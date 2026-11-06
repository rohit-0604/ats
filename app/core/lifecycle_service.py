"""Offline M4 composition. Only a built-in in-process synthetic dispatcher exists."""
from __future__ import annotations
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import sqlite3
import time
from uuid import uuid4
from app.lifecycle_contracts import *
from app.core.lifecycle_store import LifecycleStore, LocalLifecycleContext, Update, checked_path, sql_error
from app.core.lifecycle_policy import TERMINAL, allowed_actions, sum_usage, reserve_vector, required_usage
from app.core import package_review_service as reviews
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.plan_contracts import parse_plan
from app.artifact_contracts import parse_artifact_package
from app.core.plan_policy import validate_plan_references
from app.core.artifact_policy import validate_artifact_references
from app.core.result_reconciliation import reconcile_results
from app.result_contracts import canonical_result_bytes, AttemptContextV1, ReconciliationV1


class Clock:
    def now(self):return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    def monotonic_ms(self):return time.monotonic_ns()//1000000


@dataclass(frozen=True)
class SyntheticReceipt:
    effect_id:str
    owner_epoch:int
    outcome:str
    usage:UsageV1
    unknown:tuple[str,...]
    stopped:bool
    payload:bytes
    currency:str
    cost_basis:str


@dataclass(frozen=True)
class SyntheticRepeatProof:
    effect_id:str
    strategy:str


class SyntheticDispatcher:
    """No subprocess, transport, callback, provider, URL access or real executor."""
    def __init__(self):
        self.calls=0;self._receipts={};self._issued_receipts=[];self._seen=set();self._repeat_proofs={};self.resets=0
    def dispatch(self,effect):
        if effect.effect_id in self._seen:raise LifecycleError('DUPLICATE_EFFECT')
        self._seen.add(effect.effect_id);self.calls+=1
        if effect.fake_mode in ('pause','unknown'):return None
        outcome='failed' if effect.fake_mode=='fail' else 'succeeded'
        return self._issue(effect,outcome,effect.reservation,())
    def _issue(self,effect,outcome,usage,unknown):
        raw=_receipt_bytes(effect,outcome,usage,unknown)
        proof=SyntheticReceipt(effect.effect_id,effect.owner_epoch,outcome,usage,unknown,True,raw,effect.currency,effect.cost_basis)
        self._receipts[effect.effect_id]=proof
        self._issued_receipts.append(proof)
        return proof
    def receipt(self,effect_id):return self._receipts.get(effect_id)
    def stop(self,effect):
        # A trusted fixture acknowledgment, never a claim about a real process.
        return self._issue(effect,'cancelled',effect.consumed,
            tuple(k for k in UsageV1.model_fields if getattr(effect.held,k)>0))
    def accepts(self,proof):
        return type(proof) is SyntheticReceipt and any(issued is proof for issued in self._issued_receipts)
    def reset(self,effect):
        if not effect.stopped:raise LifecycleError('EVIDENCE_REQUIRED')
        self.resets+=1
        proof=SyntheticRepeatProof(effect.effect_id,'verified_reset');self._repeat_proofs[effect.effect_id]=proof
        return proof
    def permits_repeat(self,effect,strategy,proof):
        return type(proof) is SyntheticRepeatProof and self._repeat_proofs.get(effect.effect_id) is proof and proof.strategy==strategy


def _receipt_bytes(effect,outcome,usage,unknown):
    return json.dumps({'synthetic':True,'effect_id':effect.effect_id,'owner_epoch':effect.owner_epoch,
        'outcome':outcome,'stopped':True,'usage':usage.model_dump(mode='json'),'unknown_dimensions':unknown,
        'currency':effect.currency,'cost_basis':effect.cost_basis},sort_keys=True,separators=(',',':')).encode()


def _translated(exc):
    code=getattr(exc,'code','INTEGRITY_ERROR')
    return LifecycleError(code if code in CODES else 'AUTHORITY_DENIED')


@contextmanager
def authority_guards(baseline,packages,ledger_path=None):
    """Real rollback read locks in a fixed order, held through the ledger commit."""
    paths=[checked_path(baseline.path),checked_path(packages.path)]
    if ledger_path is not None:paths.append(checked_path(ledger_path))
    if len({(p.stat().st_dev,p.stat().st_ino) for p in paths})!=len(paths):raise LifecycleError('STORE_IDENTITY_MISMATCH')
    try:
        with ExitStack() as stack:
            for path in paths[:2]:
                with path.open('rb') as stream:header=stream.read(100)
                if len(header)!=100 or header[:16]!=b'SQLite format 3\0':raise LifecycleError('INTEGRITY_ERROR')
                if header[18:20]!=b'\x01\x01':raise LifecycleError('INTEGRITY_ERROR')
                con=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=5)
                stack.callback(con.close);con.execute('PRAGMA busy_timeout=5000');con.execute('BEGIN')
                con.execute('SELECT name FROM sqlite_master').fetchall()
                if con.execute('PRAGMA journal_mode').fetchone()[0]!='delete':raise LifecycleError('INTEGRITY_ERROR')
            yield
    except sqlite3.Error as exc:
        if getattr(exc,'sqlite_errorname','').startswith('SQLITE_READONLY'):raise LifecycleError('RECOVERY_REQUIRED') from None
        raise sql_error(exc) from None
    except OSError:raise LifecycleError('STORE_FAILURE') from None


def _replace(items,key,value):return tuple(value if key(item)==key(value) else item for item in items)


class LifecycleService:
    def __init__(self,store,baseline,packages,clock=None,dispatcher=None):
        if type(store) is not LifecycleStore or type(baseline) is not ReviewStore or type(packages) is not PackageReviewStore:
            raise LifecycleError('INVALID_INPUT')
        self.store=store;self.baseline=baseline;self.packages=packages;self.clock=clock or Clock()
        self.dispatcher=dispatcher or SyntheticDispatcher()
        if type(self.dispatcher) is not SyntheticDispatcher:raise LifecycleError('M5_WORKER_REQUIRED')
        self._last_tick=self.clock.monotonic_ms()
    def _checkpoint(self,stage):
        """Trusted local fault/barrier seam; never persisted as input."""
    @staticmethod
    def initialize(store,baseline,packages,baseline_digest,budget_policy,clock=None):
        clock=clock or Clock();now=clock.now()
        candidate=checked_path(store.path,exists=False)
        if candidate in (checked_path(baseline.path),checked_path(packages.path)):raise LifecycleError('STORE_IDENTITY_MISMATCH')
        try:
            with authority_guards(baseline,packages):
                observation=baseline.inspect(packages.snapshot().metadata.project.project_id,baseline_digest)
                meta=packages.snapshot().metadata
                if observation.project!=meta.project:raise LifecycleError('AUTHORITY_MISMATCH')
                if budget_policy.expires_at<=now:raise LifecycleError('DEADLINE_EXPIRED')
                return store.initialize(store.path,observation.project,meta.store_id,budget_policy,now)
        except LifecycleError:raise
        except Exception as exc:raise _translated(exc) from None
    def controller(self,operator):
        meta,state=self.store.snapshot()
        command=v(CommandV1,request_id=str(uuid4()),expected_revision=state.revision,expected_run_revision=None,
            operation='recover',run_id=None,effect_id=None,payload=v(ReferenceV1,reference=None))
        result=self.command(command,operator)
        if not result.ok:raise LifecycleError(result.code)
        meta,state=self.store.snapshot()
        return LocalLifecycleContext(meta.store_id,meta.project.project_id,'controller',state.owner_epoch,self.store._seal)
    @staticmethod
    def _run(state,run_id):
        result=next((r for r in state.runs if r.run_id==run_id),None)
        if result is None:raise LifecycleError('UNKNOWN_SUBJECT')
        return result
    @staticmethod
    def _effect(state,effect_id):
        result=next((e for e in state.effects if e.effect_id==effect_id),None)
        if result is None:raise LifecycleError('UNKNOWN_SUBJECT')
        return result
    @staticmethod
    def _set_run(state,run):
        return state.model_copy(update={'runs':_replace(state.runs,lambda r:r.run_id,run)})
    @staticmethod
    def _set_effect(state,effect):
        return state.model_copy(update={'effects':_replace(state.effects,lambda e:e.effect_id,effect)})
    def _observe(self,meta,refs,require='none'):
        try:
            view=self.packages.snapshot()
            if view.metadata.project!=meta.project or view.metadata.store_id!=meta.review_store_id:raise LifecycleError('AUTHORITY_MISMATCH')
            base=self.baseline.inspect(meta.project.project_id,refs.baseline_digest) if refs.baseline_digest else None
            if base and base.project!=meta.project:raise LifecycleError('AUTHORITY_MISMATCH')
            if base is None:self.baseline.history(meta.project.project_id,limit=1)
            plan=parse_plan(self.packages.export_subject('plan',refs.plan_digest)) if refs.plan_digest else None
            package=parse_artifact_package(self.packages.export_subject('package',refs.package_digest)) if refs.package_digest else None
            if plan:
                if plan.baseline_digest!=refs.baseline_digest:raise LifecycleError('AUTHORITY_MISMATCH')
                validate_plan_references(plan,base.snapshot)
            if package:
                if (package.manifest.baseline_digest,package.manifest.plan_digest)!=(refs.baseline_digest,refs.plan_digest):raise LifecycleError('AUTHORITY_MISMATCH')
                validate_artifact_references(package,plan,base.snapshot)
            active=base is not None and base.review.status=='approved' and base.review.active_digest==refs.baseline_digest
            pa=reviews.assess_plan_review(self.packages,self.baseline,refs.plan_digest) if plan else None
            aa=reviews.assess_package_review(self.packages,self.baseline,refs.package_digest) if package else None
            eligible={'none':True,'baseline':active,'plan':pa is not None and pa.plan_review_effective,
                      'package':aa is not None and aa.package_review_effective}[require]
            observation=v(AuthorityObservationV1,authority_binding_id=meta.authority_binding_id,
                review_store_id=meta.review_store_id,project_id=meta.project.project_id,subjects=refs,
                m0_sequence=base.review.project_sequence if base else 0,
                baseline_approval_sequence=base.review.decision_sequence if active else None,
                review_sequence=view.sequence,plan_approval_sequence=pa.plan_approval_sequence if pa else None,
                package_approval_sequence=aa.latest_decision_sequence if aa and aa.package_review_effective else None,
                parent_plan_approval_sequence=aa.parent_plan_approval_sequence if aa else None)
            return observation,eligible
        except LifecycleError:raise
        except Exception as exc:raise _translated(exc) from None
    def _check_time(self,state,run=None):
        now=self.clock.now();tick=self.clock.monotonic_ms()
        if now<state.last_observed_at or tick<self._last_tick:raise LifecycleError('CLOCK_UNSAFE')
        self._last_tick=tick
        if now>=state.budget_policy.expires_at or run and now>=run.request.deadline:raise LifecycleError('DEADLINE_EXPIRED')
        return now
    def _grant(self,state,run,action,now):
        grant=next((g for g in state.grants if g.grant_id==run.grant_id),None)
        if grant is None:raise LifecycleError('GRANT_REQUIRED')
        if grant.revoked:raise LifecycleError('GRANT_REVOKED')
        if grant.expires_at<=now:raise LifecycleError('DEADLINE_EXPIRED')
        if (grant.run_id,grant.project_id,grant.environment_policy_digest)!=(run.run_id,run.request.project_id,run.request.environment_policy_digest):
            raise LifecycleError('AUTHORITY_MISMATCH')
        if action not in grant.actions:raise LifecycleError('SCOPE_DENIED')
        return grant
    def command(self,command,context,*,proof=None,reconciliation=None):
        command=CommandV1.model_validate(command)
        operator_ops=('create_run','grant_issue','grant_revoke','policy_replace','recover','cancel')
        roles=('operator',) if command.operation in operator_ops else ('controller','operator') if command.operation in ('settle','bind','refresh','finalize','reconcile') else ('controller',)
        old=self.store.replay(command,context,roles)
        if old is not None:return old
        if command.operation=='settle' and self.dispatcher.accepts(proof):
            effect=self._effect(self.store.snapshot()[1],command.effect_id)
            if effect.run_id==command.run_id and effect.stopped and digest(proof.payload) in effect.evidence_refs:
                return self.store.completion_replay(effect.effect_id,digest(proof.payload))
        guarded=command.operation in ('create_run','bind','refresh','reserve','launch')
        observer=self._observe
        launched_effect=[None]
        def mutate(meta,state,con):
            update=self._mutate(meta,state,con,command,context,proof,reconciliation,observer)
            if update.kind=='launch_committed':launched_effect[0]=self._effect(update.state,update.effect_id)
            return update
        def apply():return self.store._apply(command,context,roles,self.clock.now(),mutate)
        if guarded:
            with authority_guards(self.baseline,self.packages,self.store.path):
                self._checkpoint('authority_guards_held')
                meta,preview=self.store.snapshot()
                selected=self._run(preview,command.run_id) if command.run_id else None
                refs=command.payload.input_refs if command.operation=='create_run' else command.payload if command.operation=='bind' else selected.input_refs
                require='none'
                if command.operation in ('reserve','launch'):
                    action=command.payload.action if command.operation=='reserve' else self._effect(preview,command.effect_id).action
                    require={'extract':'none','design':'baseline','generate':'plan','execute':'package'}[action]
                elif command.operation=='refresh':require=self._review_requirement(selected)
                try:captured=self._observe(meta,refs,require);captured_error=None
                except LifecycleError as exc:captured=None;captured_error=exc
                def observer(check_meta,check_refs,check_require='none'):
                    if check_meta!=meta or check_refs!=refs or check_require!=require:raise LifecycleError('STALE_AUTHORITY')
                    if captured_error is not None:raise captured_error
                    return captured
                result,is_new=apply()
        else:result,is_new=apply()
        if result.ok and is_new and command.operation=='launch':
            # Only this original acknowledged path may call the static fake.
            self._checkpoint('before_dispatch')
            effect=launched_effect[0]
            if effect is None:raise LifecycleError('INTEGRITY_ERROR')
            latest=self.store.snapshot()[1];latest_run=self._run(latest,effect.run_id)
            self._check_time(latest,latest_run)
            if effect.action=='execute':
                grant=next(g for g in latest.grants if g.grant_id==latest_run.grant_id)
                if self.clock.now()>=grant.expires_at:raise LifecycleError('DEADLINE_EXPIRED')
            self.dispatcher.dispatch(effect)
            self._checkpoint('after_dispatch')
        return result
    @staticmethod
    def _review_requirement(run):
        require={'requirements_review':'baseline','scenarios_review':'plan','package_review':'package',
            'execution_rehearsal':'package','historical_reconcile':'none'}[run.request.workflow]
        if require=='package' and run.input_refs.package_digest is None:require='plan'
        if require=='plan' and run.input_refs.plan_digest is None:require='baseline'
        if require=='baseline' and run.input_refs.baseline_digest is None:require='none'
        return require
    def _mutate(self,meta,state,con,c,context,proof,reconciliation,observe):
        op=c.operation;p=c.payload
        run=self._run(state,c.run_id) if c.run_id else None
        if run and run.status in TERMINAL and op not in ('settle','grant_revoke'):raise LifecycleError('INVALID_TRANSITION')
        if op in ('reserve','launch','refresh') and any(any(getattr(e.consumed,k)>getattr(e.reservation,k) for k in UsageV1.model_fields) for e in state.effects):
            raise LifecycleError('USAGE_OVERRUN')
        if op=='recover':
            if state.owner_epoch==MAX_INTEGER:raise LifecycleError('SEQUENCE_EXHAUSTED')
            effects=[];runs=state.runs
            for e in state.effects:
                if e.state=='launch_committed':
                    e=e.model_copy(update={'state':'uncertain'})
                    r=next(r for r in runs if r.run_id==e.run_id)
                    r=r.model_copy(update={'status':'blocked','reason_codes':('UNCERTAIN_EFFECT',),'state_revision':r.state_revision+1})
                    runs=_replace(runs,lambda item:item.run_id,r)
                effects.append(e)
            return Update(state.model_copy(update={'owner_epoch':state.owner_epoch+1,'effects':tuple(effects),'runs':runs}),'recovery_required')
        if op=='policy_replace':
            if state.effects and (p.currency,p.cost_basis)!=(state.budget_policy.currency,state.budget_policy.cost_basis):raise LifecycleError('AUTHORITY_MISMATCH')
            if p.expires_at<=self.clock.now():raise LifecycleError('DEADLINE_EXPIRED')
            return Update(state.model_copy(update={'budget_policy':p}),'budget_policy_issued')
        if op=='create_run':
            if p.project_id!=meta.project.project_id:raise LifecycleError('AUTHORITY_MISMATCH')
            if p.workflow=='requirements_review' and p.input_refs.baseline_digest is None and p.input_refs.source_digest is None:
                raise LifecycleError('EVIDENCE_REQUIRED')
            self._check_time(state)
            if p.deadline<=self.clock.now() or p.deadline>state.budget_policy.expires_at:raise LifecycleError('DEADLINE_EXPIRED')
            if p.predecessor_run_id:self._run(state,p.predecessor_run_id)
            observe(meta,p.input_refs)
            phase={'requirements_review':'requirements','scenarios_review':'scenarios','package_review':'package',
                   'execution_rehearsal':'execution','historical_reconcile':'results'}[p.workflow]
            run=v(RunStateV1,run_id=str(uuid4()),state_revision=0,request=p,phase=phase,status='ready',input_refs=p.input_refs,
                grant_id=None,cancel_requested=False,reason_codes=(),result_refs=(),finalized_event_sequence=None)
            return Update(state.model_copy(update={'runs':state.runs+(run,)}),'run_created',run.run_id)
        if op=='bind':
            if any(e.run_id==run.run_id and not e.stopped and e.state!='voided' for e in state.effects):raise LifecycleError('INVALID_TRANSITION')
            for name in SubjectRefsV1.model_fields:
                previous=getattr(run.input_refs,name)
                if previous is not None and getattr(p,name)!=previous:raise LifecycleError('AUTHORITY_MISMATCH')
            observe(meta,p)
            run=run.model_copy(update={'input_refs':p,'status':'waiting_review','state_revision':run.state_revision+1})
            return Update(self._set_run(state,run),'subject_bound',run.run_id)
        if op=='grant_issue':
            if run.grant_id is not None:raise LifecycleError('INVALID_TRANSITION')
            key=digest(canonical_lifecycle_bytes(p.environment))
            if key!=run.request.environment_policy_digest or p.environment.project_id!=meta.project.project_id:raise LifecycleError('AUTHORITY_MISMATCH')
            if p.expires_at<=self.clock.now() or p.expires_at>run.request.deadline:raise LifecycleError('DEADLINE_EXPIRED')
            grant=v(TargetGrantV1,grant_id=str(uuid4()),run_id=run.run_id,project_id=meta.project.project_id,
                environment_policy_digest=key,environment=p.environment,actions=p.actions,expires_at=p.expires_at,
                revoked=False,offline_simulation_only=True)
            run=run.model_copy(update={'grant_id':grant.grant_id,'state_revision':run.state_revision+1})
            state=self._set_run(state,run).model_copy(update={'grants':state.grants+(grant,)})
            return Update(state,'grant_issued',run.run_id)
        if op=='grant_revoke':
            grant=next((g for g in state.grants if g.grant_id==p.reference and g.run_id==run.run_id),None)
            if grant is None:raise LifecycleError('UNKNOWN_SUBJECT')
            if grant.revoked:raise LifecycleError('INVALID_TRANSITION')
            grant=grant.model_copy(update={'revoked':True})
            state=state.model_copy(update={'grants':_replace(state.grants,lambda g:g.grant_id,grant)})
            # Revoking a grant is also a stop request for already launched work.
            state=self._cancel(state,run) if run.status not in TERMINAL and any(e.run_id==run.run_id and e.state in ('launch_committed','uncertain') and not e.stopped for e in state.effects) else state
            return Update(state,'grant_revoked',run.run_id)
        if op=='refresh':
            if run.cancel_requested:raise LifecycleError('INVALID_TRANSITION')
            self._check_time(state,run)
            require=self._review_requirement(run)
            obs,eligible=observe(meta,run.input_refs,require)
            if any(e.run_id==run.run_id and e.state=='uncertain' and not e.stopped for e in state.effects):raise LifecycleError('UNCERTAIN_EFFECT')
            active=[e for e in state.effects if e.run_id==run.run_id and e.state=='launch_committed' and not e.stopped]
            if active:
                if not eligible:return Update(self._cancel(state,run),'cancel_requested',run.run_id,authority=obs)
                expired=any((datetime.strptime(self.clock.now(),'%Y-%m-%dT%H:%M:%S.%fZ')-
                    datetime.strptime(e.launched_at,'%Y-%m-%dT%H:%M:%S.%fZ')).total_seconds()*1000>=e.reservation.runtime_ms for e in active)
                if expired:
                    state=state.model_copy(update={'effects':tuple(e.model_copy(update={'state':'uncertain'}) if e in active else e for e in state.effects)})
                run=run.model_copy(update={'status':'blocked' if expired else 'running',
                    'reason_codes':('UNCERTAIN_EFFECT',) if expired else (), 'state_revision':run.state_revision+1})
                return Update(self._set_run(state,run),'recovery_required',run.run_id,authority=obs)
            if run.request.workflow=='execution_rehearsal' and eligible:self._grant(state,run,'execute',self.clock.now())
            run=run.model_copy(update={'status':'ready' if eligible else 'waiting_review','state_revision':run.state_revision+1,
                'reason_codes':() if eligible else ('AUTHORITY_DENIED',)})
            state=self._set_run(state,run)
            # Reserved work can be explicitly adopted only after fresh validation.
            if eligible:
                effects=tuple(e.model_copy(update={'owner_epoch':state.owner_epoch,'observation':obs})
                    if e.run_id==run.run_id and e.state=='reserved' else e for e in state.effects)
                state=state.model_copy(update={'effects':effects})
            return Update(state,'review_waiting',run.run_id,authority=obs)
        if op=='cancel':return Update(self._cancel(state,run),'cancel_requested',run.run_id)
        if op in ('reserve','launch'):
            now=self._check_time(state,run)
            if run.cancel_requested or run.status not in ('ready','running'):raise LifecycleError('INVALID_TRANSITION')
            action=p.action if op=='reserve' else self._effect(state,c.effect_id).action
            if action not in allowed_actions(run.request.workflow,'ready',bool(run.input_refs.baseline_digest),
                bool(run.input_refs.plan_digest),bool(run.input_refs.package_digest)):raise LifecycleError('INVALID_TRANSITION')
            require={'extract':'none','design':'baseline','generate':'plan','execute':'package'}[action]
            obs,eligible=observe(meta,run.input_refs,require)
            if not eligible:raise LifecycleError('AUTHORITY_DENIED')
            if obs.m0_sequence<state.m0_high_water or obs.review_sequence<state.review_high_water:raise LifecycleError('STALE_AUTHORITY')
            grant=self._grant(state,run,action,now) if action=='execute' else None
            # Recheck clock after all public authority reads, before ledger commit.
            self._check_time(state,run)
            if op=='reserve':
                effect,attempt=self._reserve(meta,state,con,run,p,obs,grant,proof)
                state=state.model_copy(update={'effects':state.effects+(effect,),
                    'attempts':state.attempts+((attempt,) if attempt else ())})
                run=run.model_copy(update={'status':'running','state_revision':run.state_revision+1})
                state=self._set_run(state,run).model_copy(update={'m0_high_water':max(state.m0_high_water,obs.m0_sequence),
                    'review_high_water':max(state.review_high_water,obs.review_sequence)})
                return Update(state,'effect_reserved',run.run_id,effect.effect_id,effect.attempt_id,obs,effect.reservation)
            effect=self._effect(state,c.effect_id)
            if effect.run_id!=run.run_id:raise LifecycleError('AUTHORITY_MISMATCH')
            if effect.owner_epoch!=state.owner_epoch:raise LifecycleError('STALE_OWNER')
            if effect.state!='reserved':raise LifecycleError('UNCERTAIN_EFFECT' if effect.state=='uncertain' else 'INVALID_TRANSITION')
            if effect.observation!=obs:raise LifecycleError('STALE_AUTHORITY')
            if any(e.state in ('launch_committed','uncertain') and not e.stopped for e in state.effects):raise LifecycleError('DISPATCH_SLOT_BUSY')
            consumed=UsageV1(**{k:getattr(effect.reservation,k) if k in ('model_calls','tool_calls','generation_attempts','execution_attempts','retry_attempts') else 0 for k in UsageV1.model_fields})
            held=UsageV1(**{k:getattr(effect.reservation,k)-getattr(consumed,k) for k in UsageV1.model_fields})
            effect=effect.model_copy(update={'state':'launch_committed','launch_request_id':c.request_id,'launched_at':now,
                'consumed':consumed,'held':held,'unknown_dimensions':tuple(k for k in UsageV1.model_fields if getattr(held,k)>0)})
            state=self._set_effect(state,effect)
            run=run.model_copy(update={'status':'running','state_revision':run.state_revision+1})
            self._checkpoint('before_launch_commit')
            return Update(self._set_run(state,run),'launch_committed',run.run_id,effect.effect_id,effect.attempt_id,obs)
        if op=='settle':return self._settle(state,run,c,proof)
        if op=='reconcile':
            if type(reconciliation) is not ReconciliationV1:raise LifecycleError('EVIDENCE_REQUIRED')
            raw=canonical_result_bytes(reconciliation);key=digest(raw)
            if (key,reconciliation.input_digest)!=(p.reconciliation_digest,p.input_digest):raise LifecycleError('EVIDENCE_CONFLICT')
            if len(raw)>MAX_OUTCOME:raise LifecycleError('LIMIT_EXCEEDED')
            context=reconciliation.binding.context
            if (context.project_id,context.baseline_digest,context.plan_digest,context.package_digest)!=(
                run.request.project_id,run.input_refs.baseline_digest,run.input_refs.plan_digest,run.input_refs.package_digest):raise LifecycleError('AUTHORITY_MISMATCH')
            if run.request.workflow!='historical_reconcile':
                attempt=next((a for a in state.attempts if a.context==context and a.context.run_id==run.run_id),None)
                effect=next((e for e in state.effects if e.attempt_id==context.attempt_id),None)
                if attempt is None or effect is None or not effect.stopped or effect.state!='succeeded':raise LifecycleError('EVIDENCE_REQUIRED')
                if effect.owner_epoch!=state.owner_epoch:raise LifecycleError('STALE_OWNER')
                if reconciliation.provenance!='synthetic':raise LifecycleError('EVIDENCE_REQUIRED')
            summary=v(ReconciliationSummaryV1,context=context,input_digest=reconciliation.input_digest,
                reconciliation_digest=key,attempt_accounting=reconciliation.attempt_accounting,
                provenance=reconciliation.provenance,execution_authorized=False)
            summary_bytes=canonical_lifecycle_bytes(summary);summary_key=digest(summary_bytes)
            run=run.model_copy(update={'phase':'results','status':'ready','state_revision':run.state_revision+1,
                'result_refs':run.result_refs+(summary_key,)})
            return Update(self._set_run(state,run),'reconciliation_recorded',run.run_id,evidence=((summary_key,summary_bytes),))
        if op=='finalize':
            outstanding=[e for e in state.effects if e.run_id==run.run_id and e.state in ('reserved','launch_committed','uncertain') and not e.stopped]
            if outstanding:raise LifecycleError('UNCERTAIN_EFFECT')
            status='completed'
            if run.cancel_requested:status='cancelled'
            elif run.request.workflow in ('execution_rehearsal','historical_reconcile'):
                if not run.result_refs:
                    if any(e.run_id==run.run_id and e.state=='failed' for e in state.effects):status='failed'
                    else:raise LifecycleError('EVIDENCE_REQUIRED')
                else:
                    row=con.execute('SELECT content FROM evidence WHERE digest=?',(run.result_refs[-1],)).fetchone()
                    if row is None or digest(row[0])!=run.result_refs[-1]:raise LifecycleError('INTEGRITY_ERROR')
                    result=ReconciliationSummaryV1.model_validate(json.loads(row[0]))
                    if run.request.workflow=='execution_rehearsal' and result.attempt_accounting!='complete':status='partial'
            else:
                require={'requirements_review':'baseline','scenarios_review':'plan','package_review':'package'}[run.request.workflow]
                _,eligible=self._observe(meta,run.input_refs,require)
                if not eligible:raise LifecycleError('AUTHORITY_DENIED')
            run=run.model_copy(update={'status':status,'phase':'finalization','state_revision':run.state_revision+1,
                'finalized_event_sequence':state.event_sequence+1})
            return Update(self._set_run(state,run),'run_finalized',run.run_id)
        raise LifecycleError('INVALID_INPUT')
    def _reserve(self,meta,state,con,run,p,observation,grant,repeat_proof=None):
        required=set(p.required_capabilities)|({'tool'} if p.action=='execute' else {'model'})
        if not required<=set(run.request.capabilities)&set(run.request.permitted_capabilities):raise LifecycleError('SCOPE_DENIED')
        if p.effect_class=='external_mutation' and (grant is None or 'disposable_write' not in grant.environment.mutation_categories or grant.environment.reset_policy_ref is None):
            raise LifecycleError('SCOPE_DENIED')
        needed=required_usage(p.action,p.retry_ordinal)
        if any(getattr(p.reservation,k)<getattr(needed,k) for k in UsageV1.model_fields) or p.reservation.runtime_ms==0:raise LifecycleError('BUDGET_EXHAUSTED')
        if p.action in ('extract','design','generate') and (p.reservation.input_tokens==0 or p.reservation.output_tokens==0 or p.reservation.cost_microunits==0):raise LifecycleError('BUDGET_EXHAUSTED')
        input_digest=digest(_canonical_inputs(run,p,state.budget_policy))
        semantic=digest(json.dumps([run.run_id,p.action,p.logical_step_key,input_digest,p.retry_ordinal],separators=(',',':')).encode())
        if any(e.semantic_key==semantic for e in state.effects):raise LifecycleError('DUPLICATE_EFFECT')
        prior=[e for e in state.effects if (e.run_id,e.action,e.logical_step_key)==(run.run_id,p.action,p.logical_step_key)]
        if p.retry_ordinal:
            last=max(prior,key=lambda e:e.retry_ordinal) if prior else None
            if last is None or p.retry_ordinal!=last.retry_ordinal+1 or input_digest!=last.input_digest:raise LifecycleError('INVALID_TRANSITION')
            if last.state=='uncertain':raise LifecycleError('UNCERTAIN_EFFECT')
            if last.state not in ('failed','cancelled','voided') or not last.stopped and last.state!='voided':raise LifecycleError('INVALID_TRANSITION')
            if p.effect_class=='external_mutation' and not self.dispatcher.permits_repeat(last,p.repeat_safety,repeat_proof):
                raise LifecycleError('EVIDENCE_REQUIRED')
        elif prior:raise LifecycleError('DUPLICATE_EFFECT')
        if any(e.state in ('launch_committed','uncertain') and not e.stopped for e in state.effects):raise LifecycleError('DISPATCH_SLOT_BUSY')
        run_effects=[e for e in state.effects if e.run_id==run.run_id]
        event_count=con.execute('SELECT count(*) FROM events WHERE run_id=?',(run.run_id,)).fetchone()[0]
        if len(run_effects)>=MAX_EFFECTS or event_count+12*(len(run_effects)+1)+2>MAX_EVENTS:raise LifecycleError('LIMIT_EXCEEDED')
        if sum(e.maximum_outcome_bytes for e in run_effects)+p.maximum_outcome_bytes>MAX_RUN_BYTES:raise LifecycleError('LIMIT_EXCEEDED')
        for caps,effects in ((run.request.budgets,run_effects),(state.budget_policy.caps,state.effects)):
            reserve_vector(caps,sum_usage(e.consumed for e in effects),sum_usage(e.held for e in effects),p.reservation)
        attempt=None
        if p.action=='execute':
            previous=[a for a in state.attempts if a.context.run_id==run.run_id]
            context=AttemptContextV1(schema_version=1,project_id=run.request.project_id,run_id=run.run_id,
                attempt_id=str(uuid4()),baseline_digest=run.input_refs.baseline_digest,
                plan_digest=run.input_refs.plan_digest,package_digest=run.input_refs.package_digest)
            attempt=v(IssuedAttemptV1,store_id=meta.store_id,context=context,ordinal=len(previous)+1,
                input_digest=input_digest,environment_policy_digest=grant.environment_policy_digest,
                runner_profile_ref=grant.environment.runner_profile_ref,previous_attempt_id=previous[-1].context.attempt_id if previous else None)
        effect=v(EffectReservationV1,effect_id=str(uuid4()),run_id=run.run_id,attempt_id=attempt.context.attempt_id if attempt else None,
            semantic_key=semantic,action=p.action,logical_step_key=p.logical_step_key,input_digest=input_digest,
            retry_ordinal=p.retry_ordinal,owner_epoch=state.owner_epoch,state='reserved',reservation=p.reservation,
            consumed=UsageV1(),held=p.reservation,unknown_dimensions=(),observation=observation,fake_mode=p.fake_mode,
            effect_class=p.effect_class,repeat_safety=p.repeat_safety,maximum_outcome_bytes=p.maximum_outcome_bytes,
            launch_request_id=None,launched_at=None,evidence_refs=(),stopped=False,
            currency=state.budget_policy.currency,cost_basis=state.budget_policy.cost_basis)
        return effect,attempt
    def _cancel(self,state,run):
        effects=[]
        for e in state.effects:
            if e.run_id==run.run_id:
                if e.state=='reserved':e=e.model_copy(update={'state':'voided','held':UsageV1(),'stopped':True})
                elif e.state in ('launch_committed','uncertain') and not e.stopped:e=e.model_copy(update={'owner_epoch':e.owner_epoch+1})
            effects.append(e)
        run=run.model_copy(update={'cancel_requested':True,'status':'cancelling','state_revision':run.state_revision+1})
        return self._set_run(state.model_copy(update={'effects':tuple(effects)}),run)
    def _settle(self,state,run,c,proof):
        effect=self._effect(state,c.effect_id)
        if effect.run_id!=run.run_id:raise LifecycleError('AUTHORITY_MISMATCH')
        if not self.dispatcher.accepts(proof):raise LifecycleError('EVIDENCE_REQUIRED')
        if len(proof.payload)>effect.maximum_outcome_bytes:raise LifecycleError('LIMIT_EXCEEDED')
        key=digest(proof.payload)
        if proof.owner_epoch!=effect.owner_epoch:
            return Update(state,'admission_denied',run.run_id,effect.effect_id,effect.attempt_id,
                evidence=((key,proof.payload),),code='STALE_OWNER')
        if (proof.currency,proof.cost_basis)!=(effect.currency,effect.cost_basis):raise LifecycleError('AUTHORITY_MISMATCH')
        if effect.state not in ('launch_committed','uncertain','succeeded','failed','cancelled'):raise LifecycleError('EVIDENCE_CONFLICT')
        if effect.stopped and (proof.outcome!=effect.state or any(getattr(proof.usage,k)<getattr(effect.consumed,k) for k in UsageV1.model_fields)):
            return Update(state,'admission_denied',run.run_id,effect.effect_id,effect.attempt_id,
                evidence=((key,proof.payload),),code='EVIDENCE_CONFLICT')
        if not proof.stopped:raise LifecycleError('EVIDENCE_REQUIRED')
        was_stopped=effect.stopped
        previous_consumed=effect.consumed
        consumed={};held={};overrun=False
        for k in UsageV1.model_fields:
            known=max(getattr(effect.consumed,k),getattr(proof.usage,k));consumed[k]=known
            held[k]=max(0,getattr(effect.reservation,k)-known) if k in proof.unknown else 0
            overrun|=known>getattr(effect.reservation,k)
        effect=effect.model_copy(update={'state':proof.outcome,'stopped':True,'consumed':UsageV1(**consumed),
            'held':UsageV1(**held),'unknown_dimensions':proof.unknown,'evidence_refs':effect.evidence_refs+(key,)})
        if run.status not in TERMINAL:
            run=run.model_copy(update={'status':'blocked' if overrun else 'cancelling' if run.cancel_requested else 'ready',
                'phase':'results' if effect.action=='execute' else run.phase,'state_revision':run.state_revision+1,
                'reason_codes':('USAGE_OVERRUN',) if overrun else ()})
        delta=UsageV1(**{k:consumed[k]-getattr(previous_consumed,k) for k in UsageV1.model_fields})
        kind='usage_settled' if was_stopped else 'cancellation_observed' if proof.outcome=='cancelled' else 'effect_outcome'
        return Update(self._set_run(self._set_effect(state,effect),run),kind,
            run.run_id,effect.effect_id,effect.attempt_id,budget_delta=delta,evidence=((key,proof.payload),),
            second_kind=None if was_stopped else 'usage_settled')
    def reconcile(self,command,context,batch_bytes,raw_report_bytes,auxiliary_documents):
        run=self._run(self.store.snapshot()[1],command.run_id);refs=run.input_refs
        baseline=self.baseline.inspect(run.request.project_id,refs.baseline_digest).snapshot
        from app.baseline_contracts import canonical_bytes
        result=reconcile_results(canonical_bytes(baseline),self.packages.export_subject('plan',refs.plan_digest),
            self.packages.export_subject('package',refs.package_digest),batch_bytes,raw_report_bytes,auxiliary_documents)
        return self.command(command,context,reconciliation=result)
    def checkpoint(self,run_id,pending_request_id=None):
        meta,state=self.store.snapshot();run=self._run(state,run_id)
        return v(CheckpointEnvelopeV1,graph_contract_version='m4-offline-v1',store_id=meta.store_id,
            project_id=meta.project.project_id,run_id=run_id,observed_run_revision=run.state_revision,
            last_event_sequence=state.event_sequence,pending_request_id=pending_request_id)
    def validate_checkpoint(self,envelope):
        envelope=CheckpointEnvelopeV1.model_validate(envelope);meta,state=self.store.snapshot()
        if (envelope.store_id,envelope.project_id)!=(meta.store_id,meta.project.project_id):raise LifecycleError('CHECKPOINT_FOREIGN')
        run=self._run(state,envelope.run_id)
        if envelope.observed_run_revision>run.state_revision or envelope.last_event_sequence>state.event_sequence:raise LifecycleError('CHECKPOINT_AHEAD')
        return run


def _canonical_inputs(run,reservation,budget):
    return json.dumps({'subjects':run.input_refs.model_dump(mode='json'),'environment':run.request.environment_policy_digest,
        'action':reservation.action,'step':reservation.logical_step_key,'class':reservation.effect_class,
        'fake_mode':reservation.fake_mode,'cost_basis':budget.cost_basis,
        'currency':budget.currency,'policy':POLICY_VERSION},sort_keys=True,separators=(',',':')).encode()
