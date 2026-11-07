"""Read-only V1 successor feasibility. Does not perform or authorize a cutover."""
from dataclasses import dataclass
import hashlib

from app.core.lifecycle_store import LifecycleStore
from app.core.lifecycle_policy import sum_usage
from app.lifecycle_contracts import LifecycleError, UsageV1, canonical_lifecycle_bytes
from app.worker_contracts import raw_digest, json_bytes


@dataclass(frozen=True)
class ConservationPlan:
    predecessor_store_id: str
    snapshot_digest: str
    revision: int
    event_sequence: int
    owner_epoch: int
    m0_high_water: int
    review_high_water: int
    consumed: UsageV1
    held: UsageV1
    history_digest: str
    command_count: int
    effect_ids: tuple[str, ...]
    activation_authorized: bool = False


def inspect_predecessor(store: LifecycleStore) -> ConservationPlan:
    """Require quiescence and retain every byte via the predecessor digest.

    A proposal is not an operational binding. OS read-only custody, coordinated
    snapshot/restore and exclusive deployment cutover require separate approval.
    """
    if type(store) is not LifecycleStore:
        raise LifecycleError('INVALID_INPUT')
    with store._open() as connection:
        metadata, state = store._load(connection)
        if any(not effect.stopped or effect.held != UsageV1() or effect.unknown_dimensions for effect in state.effects):
            raise LifecycleError('UNCERTAIN_EFFECT')
        history = hashlib.sha256()
        for table, order in (('commands', 'request_id'), ('events', 'sequence'), ('evidence', 'digest')):
            for row in connection.execute(f'SELECT * FROM {table} ORDER BY {order}'):
                for value in row:
                    raw = value if type(value) is bytes else str(value).encode('utf-8')
                    history.update(len(raw).to_bytes(8, 'big'))
                    history.update(raw)
        snapshot = hashlib.sha256(b'ats:m5:predecessor:v1\0' + canonical_lifecycle_bytes(metadata)
                                  + canonical_lifecycle_bytes(state)).hexdigest()
        return ConservationPlan(metadata.store_id, 'sha256:' + snapshot, state.revision, state.event_sequence,
                                state.owner_epoch, state.m0_high_water, state.review_high_water,
                                sum_usage(effect.consumed for effect in state.effects),
                                sum_usage(effect.held for effect in state.effects),
                                'sha256:' + history.hexdigest(), state.revision,
                                tuple(effect.effect_id for effect in state.effects))


def activate_successor(*args, **kwargs):
    """P1 cannot make either an imported V1 or V2 ledger operational."""
    raise LifecycleError('SCOPE_DENIED')


def successor_rehearsal(store: LifecycleStore, deployment_id: str):
    """Construct a non-authorizing V2 seed from actual guarded V1 history.

    No file writes or permission changes. A persisted synthetic rehearsal is
    readable but cannot acquire a P1 operator/controller context.
    """
    from uuid import uuid4
    from app.execution_lifecycle_contracts import PredecessorBindingV1, ExecutionLedgerV2, ExecutionStateV2
    # Hold one real read snapshot through both planner and metadata observation.
    with store._open() as connection:
        metadata, state = store._load(connection)
        plan = inspect_predecessor(store)
        predecessor = PredecessorBindingV1(schema_version=1, store_id=plan.predecessor_store_id,
            snapshot_digest=plan.snapshot_digest, history_digest=plan.history_digest,
            tombstone_digest=raw_digest(b'ats:m5:v1-tombstones\0'+json_bytes(plan.effect_ids)), effect_count=len(plan.effect_ids),
            revision=plan.revision, event_sequence=plan.event_sequence, owner_epoch=plan.owner_epoch,
            m0_high_water=plan.m0_high_water, review_high_water=plan.review_high_water,
            policy_digest=raw_digest(canonical_lifecycle_bytes(state.budget_policy)), consumed=plan.consumed, held=plan.held)
        successor = ExecutionLedgerV2(schema_version=2, store_id=str(uuid4()), deployment_id=deployment_id,
            project=metadata.project, authority_binding_id=str(uuid4()), review_store_id=metadata.review_store_id,
            policy_version='execution-lifecycle-v2-p1', predecessor_store_id=metadata.store_id, predecessor=predecessor,
            created_at=state.last_observed_at, offline_only=True)
        projection = ExecutionStateV2(schema_version=2, revision=plan.revision, event_sequence=plan.event_sequence,
            owner_epoch=plan.owner_epoch, last_observed_at=state.last_observed_at, m0_high_water=plan.m0_high_water,
            review_high_water=plan.review_high_water, policy=state.budget_policy, historical_consumed=plan.consumed,
            historical_held=plan.held, runs=(), effects=(), grants=(), registered=(), revoked_qualifications=())
        return successor, projection
