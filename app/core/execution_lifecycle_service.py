"""M5 P1 offline lifecycle. All dispatch paths terminate in a concrete fake.

No V1 conversion, operational cutover, provider, graph or legacy runner seam is
present. Local contexts are trusted-process attribution, not an OS auth service.
"""
from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass
from datetime import datetime
import secrets
from uuid import uuid4

from app.baseline_contracts import canonical_bytes
from app.lifecycle_contracts import (
    LifecycleError, UsageV1, BudgetPolicyV1, AuthorityObservationV1, canonical_lifecycle_bytes,
)
from app.execution_lifecycle_contracts import (
    ExecutionLedgerV2, ExecutionStateV2, ExecutionCommandV2, ExecutionPermitV2, ExecutionCheckpointV2,
    RunStateV2, ReferenceV2, semantic_key, execution_input_digest,
)
from app.worker_contracts import (
    WorkerProfileV1, QualificationV1, ExecutionEnvironmentV2, ExecutionGrantV2, EvidencePolicyV1,
    ClosurePlanV1, ClosureEvidenceV1, WorkerInvocationV1, WorkerReceiptV1, WorkerEvidenceLinkV1,
    canonical_worker_bytes as wire, json_bytes, identity, raw_digest,
)
from app.core.execution_lifecycle_store import ExecutionLifecycleStore, ExecutionContext
from app.core.lifecycle_service import authority_guards, Clock
from app.core.lifecycle_policy import sum_usage, reserve_vector
from app.core.lifecycle_store import checked_path
from app.core.review_store import ReviewStore
from app.core.package_review_store import PackageReviewStore
from app.core import package_review_service as reviews
from app.plan_contracts import parse_plan
from app.artifact_contracts import parse_artifact_package
from app.core.plan_policy import validate_plan_references
from app.core.artifact_policy import validate_artifact_references
from app.core.artifact_closure import plan_closure, validate_closure_evidence
from app.core.worker_protocol import FakeSupervisor
from app.core.worker_evidence import SyntheticEvidenceStore, link_results
from app.core.result_reconciliation import reconcile_results
from app.result_contracts import AttemptContextV1, canonical_result_bytes

TERMINAL = ('completed', 'partial', 'failed', 'cancelled')


@dataclass(frozen=True)
class VerifiedLink:
    link: WorkerEvidenceLinkV1
    seal: object


def replace(items, attribute, value):
    return tuple(value if getattr(item, attribute) == getattr(value, attribute) else item for item in items)


class ExecutionLifecycleService:
    def __init__(self, store, baseline, packages, supervisor, clock=None):
        if (type(store), type(baseline), type(packages), type(supervisor)) != (
            ExecutionLifecycleStore, ReviewStore, PackageReviewStore, FakeSupervisor):
            raise LifecycleError('M5_WORKER_REQUIRED')
        self.store, self.baseline, self.packages = store, baseline, packages
        self.clock, self.supervisor = clock or Clock(), supervisor
        self._last_tick = self.clock.monotonic_ms()
        self._link_seal = object()
        metadata, state = self.store.snapshot()
        if supervisor.deployment_id != metadata.deployment_id:
            raise LifecycleError('AUTHORITY_MISMATCH')
        if set(supervisor.invocation_ids()) - {effect.invocation_id for effect in state.effects if effect.permit_digest is not None}:
            raise LifecycleError('RECOVERY_REQUIRED')
        supervisor.bind(store._seal)

    def _checkpoint(self, stage):
        """Trusted test barrier; never configured by records."""

    @staticmethod
    def initialize_offline(store, baseline, packages, baseline_digest, policy, deployment_id, clock=None):
        if type(store) is not ExecutionLifecycleStore:
            raise LifecycleError('INVALID_INPUT')
        clock = clock or Clock()
        policy = BudgetPolicyV1.model_validate(policy)
        candidate = checked_path(store.path, exists=False)
        if candidate in (checked_path(baseline.path), checked_path(packages.path)):
            raise LifecycleError('STORE_IDENTITY_MISMATCH')
        with authority_guards(baseline, packages):
            review_metadata = packages.snapshot().metadata
            baseline_view = baseline.inspect(review_metadata.project.project_id, baseline_digest)
            if baseline_view.project != review_metadata.project or policy.expires_at <= clock.now():
                raise LifecycleError('AUTHORITY_MISMATCH')
            metadata = ExecutionLedgerV2(schema_version=2, store_id=str(uuid4()), deployment_id=deployment_id,
                                          project=baseline_view.project, authority_binding_id=str(uuid4()),
                                          review_store_id=review_metadata.store_id, policy_version='execution-lifecycle-v2-p1',
                                          predecessor_store_id=None, created_at=clock.now(), offline_only=True)
            state = ExecutionStateV2(schema_version=2, revision=0, event_sequence=0, owner_epoch=0,
                                     last_observed_at=clock.now(), m0_high_water=0, review_high_water=0, policy=policy,
                                     historical_consumed=UsageV1(), historical_held=UsageV1(), runs=(), effects=(), grants=(),
                                     registered=(), revoked_qualifications=())
            store.create(candidate, wire(metadata), wire(state))
            return metadata

    def controller(self, operator):
        _, state = self.store.snapshot()
        command = ExecutionCommandV2(schema_version=2, request_id=str(uuid4()), expected_revision=state.revision,
                                      expected_run_revision=None, owner_epoch=state.owner_epoch, run_id=None, effect_id=None,
                                      operation='recover', payload=ReferenceV2(schema_version=2, reference=None))
        result = self.command(command, operator)
        if not result.ok:
            raise LifecycleError(result.code)
        metadata, state = self.store.snapshot()
        return ExecutionContext(metadata.store_id, 'controller', state.owner_epoch, self.store._seal)

    @staticmethod
    def run(state, run_id):
        run = next((item for item in state.runs if item.run_id == run_id), None)
        if run is None:
            raise LifecycleError('UNKNOWN_SUBJECT')
        return run

    @staticmethod
    def effect(state, effect_id):
        effect = next((item for item in state.effects if item.effect_id == effect_id), None)
        if effect is None:
            raise LifecycleError('UNKNOWN_SUBJECT')
        return effect

    def _observe(self, metadata, refs):
        try:
            view = self.packages.snapshot()
            base = self.baseline.inspect(metadata.project.project_id, refs.baseline_digest)
            if view.metadata.store_id != metadata.review_store_id or view.metadata.project != metadata.project or base.project != metadata.project:
                raise LifecycleError('AUTHORITY_MISMATCH')
            plan = parse_plan(self.packages.export_subject('plan', refs.plan_digest))
            package = parse_artifact_package(self.packages.export_subject('package', refs.package_digest))
            validate_plan_references(plan, base.snapshot)
            validate_artifact_references(package, plan, base.snapshot)
            if (package.manifest.baseline_digest, package.manifest.plan_digest) != (refs.baseline_digest, refs.plan_digest):
                raise LifecycleError('AUTHORITY_MISMATCH')
            assessment = reviews.assess_package_review(self.packages, self.baseline, refs.package_digest)
            parent = reviews.assess_plan_review(self.packages, self.baseline, refs.plan_digest)
            observation = AuthorityObservationV1(schema_version=1, authority_binding_id=metadata.authority_binding_id,
                review_store_id=metadata.review_store_id, project_id=metadata.project.project_id, subjects=refs,
                m0_sequence=base.review.project_sequence, baseline_approval_sequence=base.review.decision_sequence if base.review.status == 'approved' else None,
                review_sequence=view.sequence, plan_approval_sequence=parent.plan_approval_sequence,
                package_approval_sequence=assessment.latest_decision_sequence if assessment.package_review_effective else None,
                parent_plan_approval_sequence=assessment.parent_plan_approval_sequence)
            return observation, assessment.package_review_effective
        except LifecycleError:
            raise
        except Exception as error:
            code = getattr(error, 'code', 'AUTHORITY_DENIED')
            raise LifecycleError(code) from None

    def _time(self, state, run=None):
        now, tick = self.clock.now(), self.clock.monotonic_ms()
        if tick < self._last_tick or now < state.last_observed_at:
            raise LifecycleError('CLOCK_UNSAFE')
        self._last_tick = tick
        if now >= state.policy.expires_at or run and now >= run.request.deadline:
            raise LifecycleError('DEADLINE_EXPIRED')
        return now

    def _registered(self, state, connection, key, cls):
        if key not in state.registered:
            raise LifecycleError('EVIDENCE_REQUIRED')
        return self.store.get(connection, key, cls)

    def _environment(self, metadata, state, connection, run, now):
        environment = self._registered(state, connection, run.request.environment_digest, ExecutionEnvironmentV2)
        profile = self._registered(state, connection, environment.profile_digest, WorkerProfileV1)
        qualification = self._registered(state, connection, environment.qualification_digest, QualificationV1)
        evidence_policy = self._registered(state, connection, environment.evidence_policy_digest, EvidencePolicyV1)
        if environment.project_id != metadata.project.project_id or qualification.profile_digest != identity(profile):
            raise LifecycleError('AUTHORITY_MISMATCH')
        if qualification.revoked or identity(qualification) in state.revoked_qualifications:
            raise LifecycleError('GRANT_REVOKED')
        if qualification.expires_at <= now or qualification.issued_at > now:
            raise LifecycleError('DEADLINE_EXPIRED')
        if qualification.assurance != 'synthetic_only':
            raise LifecycleError('M5_WORKER_REQUIRED')
        return environment, profile, qualification, evidence_policy

    def _grant(self, metadata, state, connection, run, now):
        environment, profile, qualification, policy = self._environment(metadata, state, connection, run, now)
        grant = next((grant for grant in state.grants if grant.grant_id == run.grant_id), None)
        if grant is None:
            raise LifecycleError('GRANT_REQUIRED')
        if grant.revoked:
            raise LifecycleError('GRANT_REVOKED')
        if grant.expires_at <= now:
            raise LifecycleError('DEADLINE_EXPIRED')
        if (grant.project_id, grant.run_id, grant.environment_digest) != (metadata.project.project_id, run.run_id, run.request.environment_digest):
            raise LifecycleError('AUTHORITY_MISMATCH')
        if set(grant.actions) != set(environment.permitted_actions):
            raise LifecycleError('SCOPE_DENIED')
        return environment, profile, qualification, policy, grant

    def _verify_plan(self, state, connection, run, request, environment, profile):
        plan = self._registered(state, connection, request.closure_plan_digest, ClosurePlanV1)
        original = self.packages.export_subject('package', run.request.subjects.package_digest)
        actual = plan_closure(original, environment, profile)
        if identity(actual) != identity(plan):
            raise LifecycleError('INTEGRITY_ERROR')
        if request.kind == 'run':
            if request.closure_evidence_digest is None:
                raise LifecycleError('EVIDENCE_REQUIRED')
            evidence = self._registered(state, connection, request.closure_evidence_digest, ClosureEvidenceV1)
            validate_closure_evidence(plan, evidence)
        elif request.closure_evidence_digest is not None:
            raise LifecycleError('INVALID_INPUT')
        return plan

    def command(self, command, context, *, verified_link=None, repeat_proof=None):
        command = ExecutionCommandV2.model_validate(command)
        operator = ('register', 'create_run', 'grant_issue', 'grant_revoke', 'qualification_revoke', 'policy_replace', 'recover', 'cancel')
        roles = ('operator',) if command.operation in operator else ('controller',)
        if command.operation == 'cancel':
            roles = ('operator', 'controller')
        previous = self.store.replay(command, context, roles)
        if previous is not None:
            return previous
        if command.operation == 'receipt':
            _, preview = self.store.snapshot()
            effect = self.effect(preview, command.effect_id)
            key = identity(command.payload)
            if effect.run_id == command.run_id and key in effect.evidence_refs+effect.quarantine_refs:
                return self.store.receipt_result(effect.effect_id, key)
        guarded = command.operation in ('create_run', 'refresh', 'reserve', 'launch')
        delivery = []
        captured, captured_error = None, None
        with authority_guards(self.baseline, self.packages, self.store.path) if guarded else nullcontext():
            if guarded:
                self._checkpoint('authority_guards_held')
                metadata, preview = self.store.snapshot()
                refs = command.payload.subjects if command.operation == 'create_run' else self.run(preview, command.run_id).request.subjects
                try:
                    captured = self._observe(metadata, refs)
                except LifecycleError as error:
                    captured_error = error
            def mutate(metadata, state, connection):
                if captured_error is not None:
                    raise captured_error
                return self._mutate(metadata, state, connection, command, captured, delivery, verified_link, repeat_proof)
            result, created = self.store.apply(command, context, roles, self.clock.now(), mutate)
        if created and result.ok and command.operation == 'launch':
            self._checkpoint('after_T')
            permit, invocation = delivery[0]
            # A fresh local check narrows the unavoidable post-T race. Losing
            # ownership/permission here never turns an old T into a new send.
            with self.store.open() as connection:
                metadata, current = self.store.load(connection)
                current_run = self.run(current, permit.run_id)
                if current.owner_epoch != permit.owner_epoch or current_run.cancel_requested:
                    return result
                try:
                    self._grant(metadata, current, connection, current_run, self._time(current, current_run))
                except LifecycleError:
                    return result
            try:
                if not self._observe(metadata, current_run.request.subjects)[1]:
                    return result
            except LifecycleError:
                return result
            # No locks across transport; no persistent bearer/replay entry point.
            self.supervisor.deliver(permit, invocation, self.store._seal)
            self._checkpoint('after_send')
        return result

    def _mutate(self, metadata, state, connection, command, captured, delivery, verified_link, repeat_proof):
        operation, payload = command.operation, command.payload
        run = self.run(state, command.run_id) if command.run_id else None
        if run is not None and captured is not None:
            run = run.model_copy(update={'last_authority':captured[0]})
        key, effect_id = None, command.effect_id
        if operation == 'recover':
            epoch = state.owner_epoch + 1
            effects = tuple(effect.model_copy(update={'state': 'uncertain'}) if effect.state in ('launch_committed', 'uncertain') and not effect.stopped
                            else effect.model_copy(update={'owner_epoch': epoch}) if effect.state == 'reserved' else effect for effect in state.effects)
            active_runs = {effect.run_id for effect in effects if effect.state=='uncertain' and not effect.stopped}
            runs = tuple(item.model_copy(update={'status':'cancelling' if item.cancel_requested else 'blocked','revision':item.revision+1})
                         if item.run_id in active_runs and item.status not in TERMINAL else item for item in state.runs)
            selected = next((effect for effect in effects if effect.state=='uncertain' and not effect.stopped),None)
            selected = selected or next((effect for effect in effects if effect.state=='reserved'),None)
            effect_id = selected.effect_id if selected else None
            state = state.model_copy(update={'owner_epoch': epoch, 'effects': effects, 'runs':runs})
        elif operation == 'register':
            record = payload.record
            if isinstance(record, QualificationV1) and record.assurance != 'synthetic_only':
                raise LifecycleError('M5_WORKER_REQUIRED')
            if isinstance(record, ExecutionEnvironmentV2) and record.project_id != metadata.project.project_id:
                raise LifecycleError('AUTHORITY_MISMATCH')
            key = self.store.put(connection, record)
            if key not in state.registered:
                state = state.model_copy(update={'registered': state.registered+(key,)})
        elif operation == 'policy_replace':
            self._time(state)
            if (payload.currency, payload.cost_basis) != (state.policy.currency, state.policy.cost_basis):
                raise LifecycleError('SCOPE_DENIED')
            consumed = sum_usage((state.historical_consumed, *(effect.consumed for effect in state.effects)))
            held = sum_usage((state.historical_held, *(effect.held for effect in state.effects)))
            reserve_vector(payload.caps, consumed, held, UsageV1())
            if any(getattr(consumed, dimension)+getattr(held, dimension) > getattr(payload.caps, dimension) for dimension in UsageV1.model_fields):
                raise LifecycleError('BUDGET_EXHAUSTED')
            if payload.expires_at <= self.clock.now():
                raise LifecycleError('DEADLINE_EXPIRED')
            state = state.model_copy(update={'policy': payload})
        elif operation == 'qualification_revoke':
            self._registered(state, connection, payload.reference, QualificationV1)
            if payload.reference not in state.revoked_qualifications:
                state = state.model_copy(update={'revoked_qualifications': state.revoked_qualifications+(payload.reference,)})
        elif operation == 'create_run':
            now = self._time(state)
            if payload.project_id != metadata.project.project_id or payload.deadline <= now:
                raise LifecycleError('AUTHORITY_MISMATCH')
            self._registered(state, connection, payload.environment_digest, ExecutionEnvironmentV2)
            run = RunStateV2(schema_version=2, run_id=str(uuid4()), revision=0, request=payload,
                             status='ready' if captured[1] else 'waiting_review', cancel_requested=False,
                             grant_id=None, result_refs=(), finalized_event=None, last_authority=captured[0])
            state = state.model_copy(update={'runs': state.runs+(run,)})
        elif operation == 'grant_issue':
            now = self._time(state, run)
            environment, _, _, _ = self._environment(metadata, state, connection, run, now)
            if run.grant_id or payload.expires_at <= now or payload.expires_at > run.request.deadline or set(payload.actions) != set(environment.permitted_actions):
                raise LifecycleError('SCOPE_DENIED')
            grant = ExecutionGrantV2(schema_version=2, grant_id=str(uuid4()), project_id=metadata.project.project_id,
                                      run_id=run.run_id, environment_digest=run.request.environment_digest, actions=payload.actions,
                                      issued_at=now, expires_at=payload.expires_at, revoked=False, offline_only=True)
            key = self.store.put(connection, grant)
            state = state.model_copy(update={'grants': state.grants+(grant,)})
            run = run.model_copy(update={'grant_id': grant.grant_id})
        elif operation == 'grant_revoke':
            grant = next((item for item in state.grants if item.grant_id == run.grant_id and item.grant_id == payload.reference), None)
            if grant is None:
                raise LifecycleError('GRANT_REQUIRED')
            grant = grant.model_copy(update={'revoked': True})
            key = self.store.put(connection, grant)
            state = state.model_copy(update={'grants': replace(state.grants, 'grant_id', grant)})
        elif operation == 'refresh':
            if run.status in TERMINAL or run.cancel_requested:
                raise LifecycleError('INVALID_TRANSITION')
            run = run.model_copy(update={'status': 'ready' if captured[1] else 'waiting_review'})
        elif operation in ('reserve', 'launch'):
            now = self._time(state, run)
            if run.status != 'ready' or run.cancel_requested:
                raise LifecycleError('INVALID_TRANSITION')
            observation, eligible = captured
            if not eligible:
                raise LifecycleError('AUTHORITY_DENIED')
            if observation.m0_sequence < state.m0_high_water or observation.review_sequence < state.review_high_water:
                raise LifecycleError('STALE_AUTHORITY')
            state = state.model_copy(update={'m0_high_water': observation.m0_sequence, 'review_high_water': observation.review_sequence})
            environment, profile, qualification, policy, grant = self._grant(metadata, state, connection, run, now)
            deadline = min(run.request.deadline,grant.expires_at,qualification.expires_at,state.policy.expires_at)
            remaining = datetime.strptime(deadline,'%Y-%m-%dT%H:%M:%S.%fZ')-datetime.strptime(now,'%Y-%m-%dT%H:%M:%S.%fZ')
            remaining_ms = remaining.days*86400000+remaining.seconds*1000+remaining.microseconds//1000
            if remaining_ms < profile.resources.invocation_ms+profile.resources.stop_ms:
                raise LifecycleError('DEADLINE_EXPIRED')
            self.supervisor.ensure_capacity(self.supervisor.INVOCATION_RESERVE)
            if any(effect.capacity_quarantined for effect in state.effects):
                raise LifecycleError('RECOVERY_REQUIRED')
            if any(getattr(effect.consumed, dimension) > getattr(effect.request.reservation, dimension)
                   for effect in state.effects for dimension in UsageV1.model_fields):
                raise LifecycleError('USAGE_OVERRUN')
            if operation == 'reserve':
                from app.execution_lifecycle_contracts import EffectStateV2
                plan = self._verify_plan(state, connection, run, payload, environment, profile)
                if payload.logical_step != 'whole-package':
                    raise LifecycleError('SCOPE_DENIED')
                required_runtime = profile.resources.invocation_ms + profile.resources.stop_ms
                if (payload.reservation.tool_calls < 1 or payload.reservation.execution_attempts < int(payload.kind == 'run')
                    or payload.reservation.retry_attempts < int(payload.retry_ordinal > 0) or payload.reservation.runtime_ms < required_runtime
                    or any(getattr(payload.reservation, dimension) for dimension in ('model_calls', 'generation_attempts', 'input_tokens', 'output_tokens', 'cost_microunits'))):
                    raise LifecycleError('SCOPE_DENIED')
                if payload.maximum_evidence_bytes < policy.max_bytes:
                    raise LifecycleError('LIMIT_EXCEEDED')
                input_hash = execution_input_digest(run,payload,state.policy)
                semantic = semantic_key(run.run_id, payload, input_hash)
                if any(effect.semantic_key == semantic for effect in state.effects):
                    raise LifecycleError('DUPLICATE_EFFECT')
                previous = [effect for effect in state.effects if effect.run_id == run.run_id and effect.input_digest == input_hash]
                if payload.retry_ordinal != len(previous):
                    raise LifecycleError('DUPLICATE_EFFECT')
                retry_authorization = None
                if previous:
                    latest = previous[-1]
                    if not latest.stopped or not latest.disposed or latest.held != UsageV1():
                        raise LifecycleError('UNCERTAIN_EFFECT')
                    if environment.mutation != 'none':
                        if not self.supervisor.permits_repeat(latest.invocation_id, repeat_proof):
                            raise LifecycleError('UNCERTAIN_EFFECT')
                        retry_authorization = self.store.put(connection, repeat_proof.evidence)
                run_effects = [effect for effect in state.effects if effect.run_id == run.run_id]
                if (len(state.effects)+1)*self.supervisor.INVOCATION_RESERVE > self.supervisor.MAX_SPOOL:
                    raise LifecycleError('LIMIT_EXCEEDED')
                if sum(effect.request.maximum_evidence_bytes+512*1024 for effect in state.effects)+payload.maximum_evidence_bytes+512*1024 > SyntheticEvidenceStore.MAX_STORE:
                    raise LifecycleError('LIMIT_EXCEEDED')
                if len(run_effects) >= 1000 or sum(effect.request.maximum_evidence_bytes for effect in run_effects)+payload.maximum_evidence_bytes > 16*1024*1024:
                    raise LifecycleError('LIMIT_EXCEEDED')
                for effects, caps, historical_consumed, historical_held in (
                    (state.effects, state.policy.caps, state.historical_consumed, state.historical_held),
                    (run_effects, run.request.budgets, UsageV1(), UsageV1())):
                    consumed = sum_usage((historical_consumed, *(effect.consumed for effect in effects)))
                    held = sum_usage((historical_held, *(effect.held for effect in effects)))
                    if any(getattr(consumed, dimension) > getattr(caps, dimension) for dimension in UsageV1.model_fields):
                        raise LifecycleError('USAGE_OVERRUN')
                    reserve_vector(caps, consumed, held, payload.reservation)
                context = AttemptContextV1(schema_version=1, project_id=metadata.project.project_id, run_id=run.run_id,
                    attempt_id=str(uuid4()), baseline_digest=run.request.subjects.baseline_digest,
                    plan_digest=run.request.subjects.plan_digest, package_digest=run.request.subjects.package_digest) if payload.kind == 'run' else None
                effect = EffectStateV2(schema_version=2, effect_id=str(uuid4()), run_id=run.run_id, context=context,
                    request=payload, semantic_key=semantic, input_digest=input_hash, owner_epoch=state.owner_epoch,
                    state='reserved', consumed=UsageV1(), held=payload.reservation, unknown_dimensions=(), observation=observation,
                    invocation_id=str(uuid4()), vm_id=str(uuid4()), permit_digest=None, receipt_sequence=0, receipt_digest=None,
                    stopped=False, disposed=False, capacity_quarantined=False, target_effect='unknown', evidence_refs=(),
                    retry_authorization=retry_authorization)
                effect_id = effect.effect_id
                state = state.model_copy(update={'effects': state.effects+(effect,)})
            else:
                effect = self.effect(state, command.effect_id)
                if effect.run_id != run.run_id or effect.owner_epoch != state.owner_epoch:
                    raise LifecycleError('STALE_OWNER')
                if effect.state != 'reserved':
                    raise LifecycleError('UNCERTAIN_EFFECT')
                if effect.observation != observation:
                    raise LifecycleError('STALE_AUTHORITY')
                if any(item.state in ('launch_committed', 'uncertain') and not item.stopped for item in state.effects):
                    raise LifecycleError('DISPATCH_SLOT_BUSY')
                self._verify_plan(state, connection, run, effect.request, environment, profile)
                permit = ExecutionPermitV2(schema_version=2, store_id=metadata.store_id, deployment_id=metadata.deployment_id,
                    run_id=run.run_id, effect_id=effect.effect_id, invocation_id=effect.invocation_id, owner_epoch=effect.owner_epoch,
                    launch_request_id=command.request_id, T_event=state.event_sequence+1, context=effect.context,
                    context_digest=raw_digest(canonical_result_bytes(effect.context)) if effect.context else raw_digest(b'ats:m5:validation-context:v1\0'),
                    observation=observation, package_digest=run.request.subjects.package_digest,
                    closure_plan_digest=effect.request.closure_plan_digest, closure_evidence_digest=effect.request.closure_evidence_digest,
                    environment_digest=run.request.environment_digest, grant_id=grant.grant_id, profile_digest=identity(profile),
                    qualification_digest=identity(qualification), budget_policy_digest=raw_digest(canonical_lifecycle_bytes(state.policy)),
                    reservation=effect.request.reservation, deadline=min(run.request.deadline, grant.expires_at, qualification.expires_at, state.policy.expires_at),
                    execution_authorized=False, offline_only=True)
                key = self.store.put(connection, permit)
                invocation = WorkerInvocationV1(schema_version=1, invocation_id=effect.invocation_id, permit_digest=key,
                    challenge=secrets.token_hex(32), vm_id=effect.vm_id, operation=effect.request.kind,
                    input_refs=(effect.request.closure_plan_digest,), output_limit=effect.request.maximum_evidence_bytes,
                    policy_digest=environment.evidence_policy_digest, target_nic=False, deadline=permit.deadline,
                    maximum_runtime_ms=profile.resources.invocation_ms+profile.resources.stop_ms, offline_only=True)
                invocation_key = self.store.put(connection, invocation)
                effect = effect.model_copy(update={'state': 'launch_committed', 'permit_digest': key, 'evidence_refs': (invocation_key,)})
                state = state.model_copy(update={'effects': replace(state.effects, 'effect_id', effect)})
                run = run.model_copy(update={'status': 'running'})
                delivery.append((permit, invocation))
        elif operation == 'cancel':
            if run.status not in TERMINAL:
                active = next((effect for effect in state.effects if effect.run_id==run.run_id and effect.state in ('launch_committed','uncertain') and not effect.stopped),None)
                effect_id = active.effect_id if active else None
                run = run.model_copy(update={'cancel_requested': True, 'status': 'cancelling'})
                effects = tuple(effect.model_copy(update={'state': 'voided', 'held': UsageV1(), 'stopped': True, 'disposed': True})
                                if effect.run_id == run.run_id and effect.state == 'reserved' else effect for effect in state.effects)
                state = state.model_copy(update={'effects': effects})
        elif operation == 'receipt':
            effect = self.effect(state, command.effect_id)
            if effect.run_id != run.run_id or effect.permit_digest is None:
                raise LifecycleError('AUTHORITY_MISMATCH')
            self.supervisor.verify(payload)
            permit = self.store.get(connection, effect.permit_digest, ExecutionPermitV2)
            invocation = self.store.get(connection, effect.evidence_refs[0], WorkerInvocationV1)
            if (payload.store_id, payload.deployment_id, payload.vm_id, payload.invocation_id, payload.challenge,
                payload.permit_digest, payload.context_digest, payload.effect_id, payload.owner_epoch) != (
                metadata.store_id, metadata.deployment_id, effect.vm_id, effect.invocation_id, invocation.challenge,
                effect.permit_digest, permit.context_digest, effect.effect_id, effect.owner_epoch):
                raise LifecycleError('EVIDENCE_CONFLICT')
            key = identity(payload)
            if key in effect.evidence_refs:
                return state, key, run.run_id, effect.effect_id
            if payload.sequence != effect.receipt_sequence+1 or payload.previous_digest != effect.receipt_digest:
                raise LifecycleError('EVIDENCE_CONFLICT')
            if payload.kind == 'disposed' and not effect.stopped:
                raise LifecycleError('EVIDENCE_CONFLICT')
            if payload.kind == 'vm_off':
                if effect.stopped and not set(payload.unknown_dimensions) <= set(effect.unknown_dimensions):
                    raise LifecycleError('EVIDENCE_CONFLICT')
                consumed = UsageV1(**{dimension: max(getattr(effect.consumed, dimension), getattr(payload.usage, dimension)) for dimension in UsageV1.model_fields})
                held = UsageV1(**{dimension: max(0, getattr(effect.request.reservation, dimension)-getattr(consumed, dimension))
                                 if dimension in payload.unknown_dimensions else 0 for dimension in UsageV1.model_fields})
                effect = effect.model_copy(update={'stopped': True, 'state': 'cancelled' if run.cancel_requested else 'succeeded',
                    'consumed': consumed, 'held': held, 'unknown_dimensions': payload.unknown_dimensions, 'target_effect': payload.target_effect,
                    'capacity_quarantined': not effect.disposed})
                if run.status not in TERMINAL:
                    overrun = any(getattr(consumed, dimension) > getattr(effect.request.reservation, dimension) for dimension in UsageV1.model_fields)
                    run = run.model_copy(update={'status': 'cancelling' if run.cancel_requested else 'blocked' if overrun else 'ready'})
            elif payload.kind == 'disposed':
                effect = effect.model_copy(update={'disposed': True, 'capacity_quarantined': False})
            effect = effect.model_copy(update={'receipt_sequence': payload.sequence, 'receipt_digest': key, 'evidence_refs': effect.evidence_refs+(key,)})
            self.store.put(connection, payload)
            state = state.model_copy(update={'effects': replace(state.effects, 'effect_id', effect)})
        elif operation == 'result_link':
            effect = self.effect(state, command.effect_id)
            if type(verified_link) is not VerifiedLink or verified_link.seal is not self._link_seal or identity(verified_link.link) != identity(payload):
                raise LifecycleError('LOCAL_CONTEXT_REQUIRED')
            if payload.context != effect.context or payload.receipt_digest not in effect.evidence_refs or not effect.stopped:
                raise LifecycleError('EVIDENCE_REQUIRED')
            if effect.custody_conflicted:
                raise LifecycleError('EVIDENCE_CONFLICT')
            key = self.store.put(connection, payload)
            if key not in run.result_refs:
                run = run.model_copy(update={'result_refs': run.result_refs+(key,)})
        elif operation == 'finalize':
            if run.status in TERMINAL:
                raise LifecycleError('INVALID_TRANSITION')
            effects = [effect for effect in state.effects if effect.run_id == run.run_id]
            if any(not effect.stopped or not effect.disposed or effect.held != UsageV1() for effect in effects):
                raise LifecycleError('UNCERTAIN_EFFECT')
            if payload.status == 'cancelled' and not run.cancel_requested:
                raise LifecycleError('INVALID_TRANSITION')
            if payload.status == 'completed' and (run.cancel_requested or not any(
                self.store.get(connection, reference, WorkerEvidenceLinkV1).attempt_accounting == 'complete' for reference in run.result_refs)):
                raise LifecycleError('EVIDENCE_REQUIRED')
            run = run.model_copy(update={'status': payload.status, 'finalized_event': state.event_sequence+1})
        else:
            raise LifecycleError('INVALID_INPUT')
        if run is not None and operation != 'create_run':
            run = run.model_copy(update={'revision': run.revision+1})
            state = state.model_copy(update={'runs': replace(state.runs, 'run_id', run)})
        return state, key, run.run_id if run else None, effect_id

    def synchronize(self, effect_id, controller):
        """Query the same fake invocation; never delivers or restarts it."""
        _, state = self.store.snapshot()
        effect = self.effect(state, effect_id)
        for receipt in self.supervisor.status(effect.invocation_id):
            _, state = self.store.snapshot()
            effect = self.effect(state, effect_id)
            if receipt.sequence <= effect.receipt_sequence and identity(receipt) in effect.evidence_refs:
                continue
            run = self.run(state, effect.run_id)
            command = ExecutionCommandV2(schema_version=2, request_id=str(uuid4()), expected_revision=state.revision,
                expected_run_revision=run.revision, owner_epoch=state.owner_epoch, run_id=run.run_id, effect_id=effect_id,
                operation='receipt', payload=receipt)
            result = self.command(command, controller)
            if not result.ok:
                raise LifecycleError(result.code)
        return self.effect(self.store.snapshot()[1], effect_id)

    def stop(self, effect_id, controller, *, usage=None, unknown=None, dispose=True, host_stop=True):
        metadata, state = self.store.snapshot()
        self.store.check_context(controller, metadata, state, ('controller',))
        effect = self.effect(state, effect_id)
        self.supervisor.stop(effect.invocation_id, self.store._seal, usage=usage, unknown=unknown, dispose=dispose, host_stop=host_stop)
        return self.synchronize(effect_id, controller)

    def synthetic_reset(self, effect_id, operator):
        metadata, state = self.store.snapshot()
        self.store.check_context(operator, metadata, state, ('operator',))
        effect = self.effect(state, effect_id)
        if not effect.stopped or not effect.disposed:
            raise LifecycleError('EVIDENCE_REQUIRED')
        return self.supervisor.reset(effect.invocation_id, self.store._seal)

    def monitor(self, controller):
        """One explicit offline poll. No background task or execution enablement."""
        metadata, state = self.store.snapshot()
        self.store.check_context(controller, metadata, state, ('controller',))
        for effect in state.effects:
            if effect.state not in ('launch_committed', 'uncertain') or effect.stopped:
                continue
            run = self.run(state, effect.run_id)
            valid = not run.cancel_requested
            try:
                with authority_guards(self.baseline, self.packages, self.store.path):
                    valid = valid and self._observe(metadata, run.request.subjects)[1]
                with self.store.open() as connection:
                    fresh_metadata, fresh_state = self.store.load(connection)
                    self.store.check_context(controller, fresh_metadata, fresh_state, ('controller',))
                    run = self.run(fresh_state, run.run_id)
                    self._grant(fresh_metadata, fresh_state, connection, run, self._time(fresh_state, run))
                    valid = valid and not run.cancel_requested
            except LifecycleError:
                valid = False
            if valid:
                self.supervisor.heartbeat(effect.invocation_id, self.store._seal)
            else:
                _, fresh_state = self.store.snapshot()
                run = self.run(fresh_state, run.run_id)
                if run.status not in TERMINAL and not run.cancel_requested:
                    command = ExecutionCommandV2(schema_version=2, request_id=str(uuid4()), expected_revision=fresh_state.revision,
                        expected_run_revision=run.revision, owner_epoch=fresh_state.owner_epoch, run_id=run.run_id,
                        effect_id=None, operation='cancel', payload=ReferenceV2(schema_version=2, reference=None))
                    result = self.command(command, controller)
                    if not result.ok:
                        raise LifecycleError(result.code)
                self.supervisor.stop(effect.invocation_id, self.store._seal)
                self.synchronize(effect.effect_id, controller)

    def reconcile(self, effect_id, controller, batch_bytes, raw_report, auxiliary_documents, evidence_store, manifest_digest, receipt_digest):
        metadata, state = self.store.snapshot()
        self.store.check_context(controller, metadata, state, ('controller',))
        effect = self.effect(state, effect_id)
        run = self.run(state, effect.run_id)
        if type(evidence_store) is not SyntheticEvidenceStore:
            raise LifecycleError('SCOPE_DENIED')
        receipt = self.store.record(receipt_digest, WorkerReceiptV1)
        self.supervisor.verify(receipt)
        manifest = evidence_store.manifest(evidence_store.access(), effect.invocation_id, manifest_digest)
        report_object = next((item for item in manifest.objects if item.stream == 'report' and item.digest == raw_digest(raw_report)), None)
        if report_object is None or evidence_store.read(evidence_store.access(), manifest, report_object.object_id) != raw_report:
            raise LifecycleError('EVIDENCE_REQUIRED')
        result = reconcile_results(canonical_bytes(self.baseline.inspect(metadata.project.project_id, run.request.subjects.baseline_digest).snapshot),
            self.packages.export_subject('plan', run.request.subjects.plan_digest), self.packages.export_subject('package', run.request.subjects.package_digest),
            batch_bytes, raw_report, auxiliary_documents)
        link = link_results(result, batch_bytes, raw_report, manifest, receipt, effect.request.closure_evidence_digest)
        proof = VerifiedLink(link, self._link_seal)
        _, state = self.store.snapshot()
        run = self.run(state, run.run_id)
        command = ExecutionCommandV2(schema_version=2, request_id=str(uuid4()), expected_revision=state.revision,
            expected_run_revision=run.revision, owner_epoch=state.owner_epoch, run_id=run.run_id, effect_id=effect_id,
            operation='result_link', payload=link)
        return self.command(command, controller, verified_link=proof), result, link

    def checkpoint(self, run_id, pending_request_id=None):
        metadata, state = self.store.snapshot()
        run = self.run(state, run_id)
        return ExecutionCheckpointV2(schema_version=2, graph_contract_version='execution-lifecycle-v2-p1',
            store_id=metadata.store_id, deployment_id=metadata.deployment_id, run_id=run_id,
            observed_run_revision=run.revision, last_event_sequence=state.event_sequence, pending_request_id=pending_request_id)

    def validate_checkpoint(self, envelope):
        envelope = ExecutionCheckpointV2.model_validate(envelope)
        metadata, state = self.store.snapshot()
        if (envelope.store_id, envelope.deployment_id) != (metadata.store_id, metadata.deployment_id):
            raise LifecycleError('CHECKPOINT_FOREIGN')
        run = self.run(state, envelope.run_id)
        if envelope.observed_run_revision > run.revision or envelope.last_event_sequence > state.event_sequence:
            raise LifecycleError('CHECKPOINT_AHEAD')
        return run

    def enable_worker(self, *args, **kwargs):
        raise LifecycleError('M5_WORKER_REQUIRED')
