"""Model-only admission in the existing operator workspace.

V1 and V2 qualification remain synthetic. An additive V2 native authority has its
own explicitly issued budget/grant; no historical permission/balance is promoted.
The cooperative local operator is trusted; generated code never enters this process.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import os
import re
import sqlite3
import threading
from uuid import UUID, uuid4, uuid5

import httpx
from pydantic import TypeAdapter, ValidationError
from app.baseline_contracts import UUIDText
from app.core.baseline_files import read_bounded, write_export
from app.core.generation_proposal import (
    GroqProposalAdapter, decode_provider_json, proposal_bytes, proposal_digest,
)
from app.core.lifecycle_policy import reserve_vector, sum_usage
from app.core.lifecycle_service import authority_guards
from app.core.lifecycle_store import checked_path, sql_error
from app.core.product_workspace import file_identity
from app.core.groq_proposal_transport import GroqOneShotTransport
from app.generation_contracts import GenerationError, ProposalProviderPolicyV1
from app.lifecycle_contracts import UsageV1, LifecycleError
from app.model_effect_contracts import (
    ModelBudgetV1, ModelRequestV1, ModelGrantV1, ModelStateV1, ModelEventV1, ModelCostReceiptV1,
    ModelBudgetV2, ModelDeploymentV2, ModelRequestV2, ModelGrantV2, ModelStateV2,
    ModelNativeRequestV2, ModelNativeGrantV2, ModelNativeStateV2, ModelNativeAuthorityV2,
    ModelNativeBudgetV2, ModelNativeReviewV2,
)

APPLICATION_ID = 0x41544D31
DB_NAME = 'model-effects.sqlite3'
BINDING_NAME = 'model-effects.json'
# Ordinary activity cannot consume closing capacity. Successful closing operations
# have independent finite per-request quotas, so repeated cancellation cannot eat
# the receipt/settlement/recovery allocation. 64 * 16 + 3072 = 4096.
CLOSING_QUOTAS = dict(cancel=2, revoke=2, recover=2, receipt=3, settle=5, registration=2)
MAX_EVENTS = 4096
ADMISSION_EVENTS = MAX_EVENTS - 64 * sum(CLOSING_QUOTAS.values())

# Process capabilities are never serialized or recovered. The only producer is
# the acknowledged original native launch below; lookup consumes one capability.
_NATIVE_PERMITS = {}
_NATIVE_PERMIT_LOCK = threading.Lock()


def _take_native_permit(permit):
    from app.core.groq_proposal_transport import _LivePermit
    with _NATIVE_PERMIT_LOCK:
        entry = _NATIVE_PERMITS.pop(permit,None) if type(permit) is _LivePermit else None
    if entry is None:
        raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
    return entry


def now():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%fZ')


def identity(value):
    try:
        return TypeAdapter(UUIDText).validate_python(value)
    except (ValueError, ValidationError):
        raise GenerationError('INVALID_MODEL_ID') from None


def decode(raw):
    # Ledger envelopes may contain the bounded 256 KiB receipt, stored separately.
    return decode_provider_json(raw, 524288)


@dataclass(frozen=True)
class ModelOperator:
    store_id: str
    binding_digest: str
    seal: object


class ModelEffects:
    version = 1
    family = 'model-effect-v1'
    domain = 'synthetic_http_qualification'
    db_name, binding_name, application_id = DB_NAME, BINDING_NAME, APPLICATION_ID
    Budget, Request, Grant, State = ModelBudgetV1, ModelRequestV1, ModelGrantV1, ModelStateV1

    def __init__(self, workspace):
        self.workspace = workspace
        self.path = workspace.path(self.db_name)
        self._seal = object()
        self.binding_digest = proposal_digest(proposal_bytes(workspace.binding))
        binding = decode(read_bounded(workspace.path(self.binding_name), 16384))
        if (set(binding) != {'schema_version', 'store_id', 'binding_digest', 'file_identity'}
                or binding['schema_version'] != self.version or binding['binding_digest'] != self.binding_digest
                or binding['file_identity'] != file_identity(self.path)):
            raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
        self.store_id = identity(binding['store_id'])
        with self._open() as con:
            self._metadata(con)

    def _checkpoint(self, stage):
        """Trusted test crash/barrier seam; never selected by persisted input."""

    @classmethod
    def initialize(cls, workspace, budget, *, deployment=None):
        budget = cls.Budget.model_validate(budget)
        extra = cls._initial_metadata(deployment)
        with workspace.locked():
            path = workspace.path(cls.db_name)
            sidecar = workspace.path(cls.binding_name)
            if path.exists() or sidecar.exists():
                raise GenerationError('MODEL_STORE_EXISTS')
            if budget.expires_at <= now():
                raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            path = checked_path(path, exists=False)
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
            os.close(fd)
            store_id = str(uuid4())
            binding_digest = proposal_digest(proposal_bytes(workspace.binding))
            with closing(sqlite3.connect(path, isolation_level=None)) as con:
                con.execute('PRAGMA journal_mode=DELETE')
                con.execute('PRAGMA synchronous=FULL')
                con.execute('BEGIN IMMEDIATE')
                for sql in (
                    'CREATE TABLE metadata(id INTEGER PRIMARY KEY CHECK(id=1), content BLOB NOT NULL)',
                    'CREATE TABLE control(id INTEGER PRIMARY KEY CHECK(id=1), last_at TEXT NOT NULL)',
                    'CREATE TABLE requests(request_id TEXT PRIMARY KEY, content BLOB NOT NULL)',
                    'CREATE TABLE grants(request_id TEXT PRIMARY KEY, grant_id TEXT NOT NULL UNIQUE, content BLOB NOT NULL, revoked INTEGER NOT NULL)',
                    'CREATE TABLE cancellations(request_id TEXT PRIMARY KEY)',
                    'CREATE TABLE states(request_id TEXT PRIMARY KEY, content BLOB NOT NULL)',
                    'CREATE TABLE receipts(request_id TEXT PRIMARY KEY, body BLOB, code TEXT NOT NULL, elapsed INTEGER NOT NULL)',
                    'CREATE TABLE settlements(digest TEXT PRIMARY KEY, content BLOB NOT NULL)',
                    'CREATE TABLE commands(command_id TEXT PRIMARY KEY, content BLOB NOT NULL, result BLOB NOT NULL)',
                    'CREATE TABLE events(sequence INTEGER PRIMARY KEY, content BLOB NOT NULL)',
                ):
                    con.execute(sql)
                for table in ('metadata', 'requests', 'receipts', 'settlements', 'commands', 'events', 'cancellations'):
                    for action in ('UPDATE', 'DELETE'):
                        con.execute(f"CREATE TRIGGER {table}_no_{action.lower()} BEFORE {action} ON {table} "
                                    "BEGIN SELECT RAISE(ABORT,'immutable model-effect record'); END")
                con.execute("CREATE TRIGGER grants_identity BEFORE UPDATE OF content ON grants BEGIN SELECT RAISE(ABORT,'immutable grant'); END")
                con.execute("CREATE TRIGGER grants_no_delete BEFORE DELETE ON grants BEGIN SELECT RAISE(ABORT,'immutable grant'); END")
                con.execute("CREATE TRIGGER states_no_delete BEFORE DELETE ON states BEGIN SELECT RAISE(ABORT,'immutable effect'); END")
                metadata = dict(schema_version=cls.version, family=cls.family, store_id=store_id,
                    binding_digest=binding_digest, budget=budget.model_dump(mode='json'),
                    domain=cls.domain, operational_authorized=False, **extra)
                con.execute('INSERT INTO metadata VALUES(1,?)', (proposal_bytes(metadata),))
                con.execute('INSERT INTO control VALUES(1,?)', (now(),))
                con.execute(f'PRAGMA application_id={cls.application_id}')
                con.execute(f'PRAGMA user_version={cls.version}')
                con.execute('COMMIT')
            # An incomplete initialization is an orphan requiring explicit investigation;
            # it is never reset or silently given a fresh spending balance.
            write_export(sidecar, proposal_bytes(dict(schema_version=cls.version, store_id=store_id,
                binding_digest=binding_digest, file_identity=file_identity(path))))
        return cls(workspace)

    @classmethod
    def _initial_metadata(cls, deployment):
        if deployment is not None:
            raise GenerationError('MODEL_DOMAIN_MISMATCH')
        return {}

    @contextmanager
    def _open(self, write=False, *, timeout=5):
        path = checked_path(self.path)
        if path.stat().st_size > 64 * 1024 * 1024:
            raise GenerationError('MODEL_LEDGER_LIMIT')
        con = None
        try:
            # Verify identity on every open, including independently invoked cancellation.
            binding = decode(read_bounded(self.workspace.path(self.binding_name), 16384))
            if (binding.get('store_id') != self.store_id
                    or binding.get('binding_digest') != self.binding_digest
                    or binding.get('file_identity') != file_identity(path)):
                raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
            con = sqlite3.connect(path.as_uri() + ('?mode=rw' if write else '?mode=ro'),
                                  uri=True, isolation_level=None, timeout=timeout)
            if (con.execute('PRAGMA application_id').fetchone()[0] != self.application_id
                    or con.execute('PRAGMA user_version').fetchone()[0] != self.version
                    or con.execute('PRAGMA journal_mode').fetchone()[0] != 'delete'):
                raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
            con.execute('PRAGMA synchronous=FULL')
            yield con
        except sqlite3.Error as error:
            raise GenerationError(sql_error(error).code) from None
        finally:
            if con is not None:
                con.close()

    def _metadata(self, con):
        data = decode(con.execute('SELECT content FROM metadata WHERE id=1').fetchone()[0])
        if (data.get('family'), data.get('store_id'), data.get('binding_digest'),
                data.get('domain'), data.get('operational_authorized')) != (
                self.family, self.store_id, self.binding_digest, self.domain, False):
            raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
        if data.get('schema_version') != self.version:
            raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
        self._validate_metadata(data)
        return self.Budget.model_validate(data['budget'])

    def _validate_metadata(self, data):
        pass

    def _command_budget(self, con, budget, operation, request_id):
        return budget

    def _state_class(self, request):
        return self.State

    @classmethod
    def _states_for_budget(cls, con, budget):
        return [cls.State.model_validate(decode(row[0])) for row in con.execute('SELECT content FROM states')]

    def operator_context(self):
        return ModelOperator(self.store_id, self.binding_digest, self._seal)

    def _operator(self, context: ModelOperator) -> None:
        if (type(context) is not ModelOperator or context.seal is not self._seal
                or context.store_id != self.store_id or context.binding_digest != self.binding_digest):
            raise GenerationError('MODEL_OPERATOR_REQUIRED')

    @classmethod
    def _request(cls, con, request_id):
        row = con.execute('SELECT content FROM requests WHERE request_id=?', (identity(request_id),)).fetchone()
        if row is None:
            raise GenerationError('MODEL_REQUEST_REQUIRED')
        request = cls.Request.model_validate(decode(row[0]))
        if request.request_id != request_id:
            raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        return request

    @classmethod
    def _state(cls, con, request_id):
        row = con.execute('SELECT content FROM states WHERE request_id=?', (request_id,)).fetchone()
        return cls.State.model_validate(decode(row[0])) if row else None

    @staticmethod
    def _save(con, state):
        con.execute('INSERT INTO states VALUES(?,?) ON CONFLICT(request_id) DO UPDATE SET content=excluded.content',
                    (state.request_id, proposal_bytes(state)))

    def _command(self, command_id, operation, request_id, arguments, context, mutate):
        self._operator(context)
        command_id = identity(command_id)
        if request_id is not None:
            identity(request_id)
        command = proposal_bytes(dict(command_id=command_id, operation=operation,
            request_id=request_id, arguments=arguments))
        with self._open(True) as con:
            con.execute('BEGIN IMMEDIATE')
            try:
                budget = self._metadata(con)
                old = con.execute('SELECT content,result FROM commands WHERE command_id=?', (command_id,)).fetchone()
                if old:
                    if old[0] != command:
                        raise GenerationError('MODEL_COMMAND_CONFLICT')
                    con.execute('ROLLBACK')
                    return decode(old[1]), False
                budget = self._command_budget(con, budget, operation, request_id)
                stamp = now()
                last_at = con.execute('SELECT last_at FROM control WHERE id=1').fetchone()[0]
                if stamp < last_at:
                    if operation not in CLOSING_QUOTAS:
                        raise GenerationError('MODEL_CLOCK_UNSAFE')
                    # Stopping/reconciling existing work must remain possible on an
                    # unsafe wall clock. It never grants another launch or fresh budget.
                    stamp = last_at
                count = con.execute('SELECT count(*) FROM events').fetchone()[0]
                if count >= MAX_EVENTS or operation not in CLOSING_QUOTAS and count >= ADMISSION_EVENTS:
                    raise GenerationError('MODEL_LEDGER_LIMIT')
                # A denial is audited but partial mutations never survive it.
                con.execute('SAVEPOINT mutation')
                try:
                    result, kind = mutate(con, budget, stamp)
                except (GenerationError, LifecycleError) as error:
                    con.execute('ROLLBACK TO mutation')
                    result, kind = dict(code=error.code, request_id=request_id), 'admission_denied'
                con.execute('RELEASE mutation')
                closing = operation in CLOSING_QUOTAS and result['code'] == 'OK'
                if closing:
                    spent = sum(decode(c)['request_id'] == request_id and decode(c)['operation'] == operation
                        and decode(r)['code'] == 'OK' for c, r in con.execute('SELECT content,result FROM commands'))
                    if spent >= CLOSING_QUOTAS[operation]:
                        raise GenerationError('MODEL_CLOSING_QUOTA_EXHAUSTED')
                elif count >= ADMISSION_EVENTS:
                    raise GenerationError('MODEL_LEDGER_LIMIT')
                event = ModelEventV1(schema_version=1, sequence=count+1, request_id=request_id,
                    command_id=command_id, kind=kind, code=result['code'], recorded_at=stamp)
                con.execute('INSERT INTO events VALUES(?,?)', (count+1, proposal_bytes(event)))
                con.execute('INSERT INTO commands VALUES(?,?,?)', (command_id, command, proposal_bytes(result)))
                con.execute('UPDATE control SET last_at=? WHERE id=1', (stamp,))
                self._checkpoint('before_commit')
                try:
                    con.execute('COMMIT')
                    self._checkpoint('committed')
                except BaseException:
                    raise GenerationError('MODEL_COMMIT_OUTCOME_UNKNOWN') from None
                return result, True
            except BaseException:
                if con.in_transaction:
                    con.execute('ROLLBACK')
                raise

    @staticmethod
    def _ok(result):
        if result['code'] != 'OK':
            raise GenerationError(result['code'])
        return result

    def _parent(self, request: ModelRequestV1):
        if request.binding_digest != self.binding_digest:
            raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        view = self.workspace.baseline.inspect(self.workspace.binding.project.project_id, request.baseline_digest)
        if (view.project != self.workspace.binding.project
                or view.review.status != 'approved' or view.review.active_digest != request.baseline_digest
                or view.review.decision_sequence != request.baseline_approval_sequence):
            raise GenerationError('MODEL_BASELINE_AUTHORITY_CHANGED')
        return view.snapshot

    def prepare(self, cursor, policy, request_id, command_id, context):
        from app.core.product_proposals import ProductProposals
        request_id = identity(request_id)
        cursor = self.workspace.check_cursor(cursor)
        baseline, _, token, _ = ProductProposals(self.workspace)._parent(cursor, 'scenarios')
        policy = ProposalProviderPolicyV1.model_validate(policy)
        wire, extra = self._prepare_wire(policy, baseline)
        wire_digest = self.workspace._put_bytes(wire)
        request = self.Request(schema_version=self.version, request_id=request_id, run_id=request_id,
            binding_digest=self.binding_digest, baseline_digest=baseline.digest,
            baseline_approval_sequence=token, prior_plan_input_digest=cursor.plan_input_digest,
            policy=policy, wire_digest=wire_digest,
            disclosure_digest=proposal_digest(proposal_bytes(dict(wire_digest=wire_digest, policy=policy.model_dump(mode='json')))),
            reservation=UsageV1(model_calls=1, input_tokens=policy.max_input_tokens,
                output_tokens=policy.max_output_tokens, runtime_ms=policy.deadline_seconds*1000,
                cost_microunits=policy.max_cost_microusd), **extra)
        def mutate(con, budget, stamp):
            if budget.expires_at <= stamp:
                raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            old = con.execute('SELECT content FROM requests WHERE request_id=?', (request_id,)).fetchone()
            if old and old[0] != proposal_bytes(request):
                raise GenerationError('MODEL_REQUEST_CONFLICT')
            if not old:
                if con.execute('SELECT count(*) FROM requests').fetchone()[0] >= 64:
                    raise GenerationError('MODEL_LEDGER_LIMIT')
                con.execute('INSERT INTO requests VALUES(?,?)', (request_id, proposal_bytes(request)))
            return dict(code='OK', request_id=request_id), 'request_prepared'
        self._ok(self._command(command_id, 'prepare', request_id, request.model_dump(mode='json'), context, mutate)[0])
        return request

    def _prepare_wire(self, policy, baseline):
        return GroqProposalAdapter(policy).prepare('scenarios', baseline), {}

    def grant(self, request_id: str, grant_id: str, expires_at: str, disclosure_digest: str,
              command_id: str, context: ModelOperator) -> dict:
        grant_id = identity(grant_id)
        def mutate(con, budget, stamp):
            request = self._request(con, request_id)
            self._parent(request)
            grant = self.Grant(schema_version=self.version, grant_id=grant_id, request_id=request_id,
                request_digest=proposal_digest(proposal_bytes(request)), disclosure_digest=disclosure_digest,
                expires_at=expires_at, domain=self.domain)
            if grant.disclosure_digest != request.disclosure_digest:
                raise GenerationError('MODEL_DISCLOSURE_MISMATCH')
            if not stamp < expires_at <= budget.expires_at:
                raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            old = con.execute('SELECT content FROM grants WHERE request_id=?', (request_id,)).fetchone()
            if old and old[0] != proposal_bytes(grant):
                raise GenerationError('MODEL_GRANT_CONFLICT')
            if not old:
                if con.execute('SELECT 1 FROM grants WHERE grant_id=?', (grant_id,)).fetchone():
                    raise GenerationError('MODEL_GRANT_CONFLICT')
                con.execute('INSERT INTO grants VALUES(?,?,?,0)', (request_id, grant_id, proposal_bytes(grant)))
            return dict(code='OK', request_id=request_id), 'grant_issued'
        with authority_guards(self.workspace.baseline, self.workspace.reviews, self.path):
            return self._ok(self._command(command_id, 'grant', request_id,
                dict(grant_id=grant_id, expires_at=expires_at, disclosure_digest=disclosure_digest), context, mutate)[0])

    def _grant(self, con, request, stamp, budget):
        row = con.execute('SELECT content,revoked FROM grants WHERE request_id=?', (request.request_id,)).fetchone()
        if row is None:
            raise GenerationError('MODEL_GRANT_REQUIRED')
        grant = self.Grant.model_validate(decode(row[0]))
        if row[1]:
            raise GenerationError('MODEL_GRANT_REVOKED')
        if con.execute('SELECT 1 FROM cancellations WHERE request_id=?', (request.request_id,)).fetchone():
            raise GenerationError('MODEL_CANCEL_REQUESTED')
        if min(budget.expires_at, grant.expires_at) <= stamp:
            raise GenerationError('MODEL_AUTHORITY_EXPIRED')
        if (grant.request_id, grant.request_digest, grant.disclosure_digest) != (
                request.request_id, proposal_digest(proposal_bytes(request)), request.disclosure_digest):
            raise GenerationError('MODEL_GRANT_IDENTITY_MISMATCH')
        return grant

    @classmethod
    def _budget_states(cls, con, budget):
        states = cls._states_for_budget(con,budget)
        request_ids = {state.request_id for state in states}
        total = sum_usage(vector for state in states for vector in (state.consumed, state.held))
        # Total/reasoning inconsistencies can overrun without either vector field
        # exceeding its cap. Immutable settlement evidence must survive a later
        # cancel changing the displayed state code.
        evidence_overrun = any(decode(row[1]).get('resource_overrun') is True
            and decode(row[0]).get('request_id') in request_ids
            for row in con.execute('SELECT content,result FROM commands'))
        if (evidence_overrun or any(any(getattr(state.consumed, k) > getattr(cls._request(con, state.request_id).reservation, k)
                for k in UsageV1.model_fields) for state in states)
                or any(getattr(total, key) > getattr(budget.caps, key) for key in UsageV1.model_fields)):
            raise GenerationError('BUDGET_EXHAUSTED')
        return states

    def reserve(self, request_id: str, command_id: str, context: ModelOperator) -> dict:
        def mutate(con, budget, stamp):
            request = self._request(con, request_id)
            self._parent(request)
            self._grant(con, request, stamp, budget)
            if self._state(con, request_id):
                raise GenerationError('MODEL_EFFECT_EXISTS')
            states = self._budget_states(con, budget)
            reserve_vector(budget.caps, sum_usage(s.consumed for s in states),
                           sum_usage(s.held for s in states), request.reservation)
            # Run cap equals its single immutable request bound.
            reserve_vector(request.reservation, UsageV1(), UsageV1(), request.reservation)
            state = self._state_class(request)(schema_version=self.version, request_id=request_id, owner_epoch=0,
                status='reserved', consumed=UsageV1(), held=request.reservation,
                cancelled=False, code='MODEL_RESERVED', candidate_digest=None, usage=None)
            self._save(con, state)
            return dict(code='OK', request_id=request_id), 'effect_reserved'
        with authority_guards(self.workspace.baseline, self.workspace.reviews, self.path):
            return self._ok(self._command(command_id, 'reserve', request_id, {}, context, mutate)[0])

    def launch(self, request_id: str, command_id: str, context: ModelOperator) -> tuple[dict, bool]:
        def mutate(con, budget, stamp):
            request = self._request(con, request_id)
            self._parent(request)
            self._grant(con, request, stamp, budget)
            self._budget_states(con, budget)
            state = self._state(con, request_id)
            if state is None or state.status != 'reserved' or state.cancelled:
                raise GenerationError('MODEL_LAUNCH_DENIED')
            # Guarded public M0 reads and grant reads precede the linearization point.
            if now() >= min(budget.expires_at, self._grant(con, request, now(), budget).expires_at):
                raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            held = state.held.model_copy(update={'model_calls': 0})
            self._save(con, state.model_copy(update=dict(status='launch_committed',
                consumed=UsageV1(model_calls=1), held=held, code='MODEL_LAUNCH_COMMITTED')))
            self._checkpoint('before_launch_commit')
            return dict(code='OK', request_id=request_id, owner_epoch=state.owner_epoch), 'launch_committed'
        with authority_guards(self.workspace.baseline, self.workspace.reviews, self.path):
            result, original = self._command(command_id, 'launch', request_id, {}, context, mutate)
        self._ok(result)
        # Only the acknowledged original path gets permission for the synthetic send.
        self._checkpoint('launch_committed')
        return result, original

    def stop(self, request_id: str, command_id: str, context: ModelOperator, *, revoke: bool = False) -> dict:
        # Deliberately no workspace.locked()/LangGraph session: cancellation reaches
        # SQLite while another process owns operator.lock during an in-flight mock.
        def mutate(con, budget, stamp):
            self._request(con, request_id)
            con.execute('INSERT OR IGNORE INTO cancellations VALUES(?)', (request_id,))
            if revoke:
                if not con.execute('SELECT 1 FROM grants WHERE request_id=?', (request_id,)).fetchone():
                    raise GenerationError('MODEL_GRANT_REQUIRED')
                con.execute('UPDATE grants SET revoked=1 WHERE request_id=?', (request_id,))
            state = self._state(con, request_id)
            if state:
                before_send = state.status == 'reserved'
                self._save(con, state.model_copy(update=dict(cancelled=True,
                    status='cancelled' if before_send else state.status,
                    held=UsageV1() if before_send else state.held, code='MODEL_CANCEL_REQUESTED')))
            return dict(code='OK', request_id=request_id), 'grant_revoked' if revoke else 'cancel_requested'
        return self._ok(self._command(command_id, 'revoke' if revoke else 'cancel', request_id, {}, context, mutate)[0])

    def recover(self, request_id: str, command_id: str, context: ModelOperator) -> dict:
        def mutate(con, budget, stamp):
            self._request(con, request_id)
            state = self._state(con, request_id)
            if state and state.status == 'launch_committed':
                self._save(con, state.model_copy(update=dict(status='uncertain',
                    owner_epoch=state.owner_epoch+1, code='MODEL_SEND_UNCERTAIN')))
            return dict(code='OK', request_id=request_id), 'recovery_required'
        return self._ok(self._command(command_id, 'recover', request_id, {}, context, mutate)[0])

    def settle_cost(self, request_id: str, receipt_raw: bytes, command_id: str, context: ModelOperator) -> dict:
        """Explicit synthetic known-cost evidence; never an actual provider invoice.

        Uncertain sends without a durable response cannot be cleared by this seam.
        Operational evidence verification remains unavailable, like operational send.
        """
        self._operator(context)
        receipt = ModelCostReceiptV1.model_validate(decode_provider_json(receipt_raw, 16384))
        receipt_digest = proposal_digest(receipt_raw)
        def mutate(con, budget, stamp):
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            row = con.execute('SELECT body FROM receipts WHERE request_id=?', (request_id,)).fetchone()
            if (receipt.request_id != request_id or row is None or row[0] is None
                    or proposal_digest(row[0]) != receipt.response_digest
                    or state is None or state.usage is None or state.status == 'received'):
                raise GenerationError('MODEL_COST_EVIDENCE_REQUIRED')
            if receipt.cost_microusd < state.consumed.cost_microunits:
                raise GenerationError('MODEL_SETTLEMENT_CONFLICT')
            con.execute('INSERT OR IGNORE INTO settlements VALUES(?,?)', (receipt_digest, receipt_raw))
            overrun = receipt.cost_microusd > request.reservation.cost_microunits
            self._save(con, state.model_copy(update=dict(
                status='failed' if overrun else state.status,
                code='MODEL_COST_OVERRUN' if overrun else state.code,
                consumed=state.consumed.model_copy(update={'cost_microunits':receipt.cost_microusd}),
                held=state.held.model_copy(update={'cost_microunits':0}),
                usage=state.usage.model_copy(update=dict(settled_cost_microusd=receipt.cost_microusd,
                    settlement_evidence_digest=receipt_digest)))))
            return dict(code='OK', request_id=request_id, resource_overrun=overrun), 'usage_settled'
        return self._ok(self._command(command_id, 'settle', request_id,
            dict(synthetic_cost_evidence=receipt_digest), context, mutate)[0])

    def _receipt(self, request_id, epoch, observation, context, *, late=False):
        if (type(observation.body) not in (bytes, type(None)) or observation.body is not None
                and len(observation.body) > (65536 if self.version == 2 else 262144)
                or type(observation.elapsed_ms) is not int or not 0 <= observation.elapsed_ms <= 10**12):
            raise GenerationError('INVALID_HTTP_OBSERVATION')
        body_digest = self.workspace._put_bytes(observation.body) if observation.body is not None else None
        def mutate(con, budget, stamp):
            state = self._state(con, request_id)
            if isinstance(state,ModelNativeStateV2):
                authority=self._native_authority(con,request_id)
                expected='mock_native' if authority.domain=='fixture_native_once' else 'provider_reported'
                if observation.provenance!=expected:raise GenerationError('NATIVE_PROVENANCE_MISMATCH')
            if late or state is None or state.owner_epoch != epoch or state.status != 'launch_committed':
                if state is None:
                    raise GenerationError('MODEL_STALE_OWNER')
                # Bounded immutable command evidence quarantines late observations.
                # It cannot select a candidate or release an unknown dimension.
                request = self._request(con, request_id)
                details, known, overrun = self._observed(request, observation.body, observation.elapsed_ms,
                    provenance=observation.provenance)
                consumed = UsageV1(**{k: max(getattr(state.consumed, k), known.get(k, 0))
                    for k in UsageV1.model_fields})
                updates=dict(consumed=consumed,
                    code='MODEL_RESOURCE_OVERRUN' if overrun else 'MODEL_LATE_RECEIPT_QUARANTINED')
                if late and state.status in ('launch_committed','received'):
                    # Fence within receipt custody, without a recovery-command slot.
                    updates.update(status='uncertain',owner_epoch=state.owner_epoch+1)
                self._save(con, state.model_copy(update=updates))
                return dict(code='OK', request_id=request_id, quarantined=True,
                    resource_overrun=overrun, evidence_digest=body_digest, usage=details), 'response_persisted'
            con.execute('INSERT INTO receipts VALUES(?,?,?,?)',
                (request_id, observation.body, observation.code, observation.elapsed_ms))
            updates = dict(status='received', code=observation.code)
            if isinstance(state,ModelNativeStateV2):
                authority = self._native_authority(con,request_id)
                expected = 'mock_native' if authority.domain == 'fixture_native_once' else 'provider_reported'
                if observation.provenance != expected:
                    raise GenerationError('NATIVE_PROVENANCE_MISMATCH')
                updates['transport_provenance'] = observation.provenance
            self._save(con, state.model_copy(update=updates))
            return dict(code='OK', request_id=request_id), 'response_persisted'
        seed = 'receipt:'+str(epoch)+(':late' if late else '')
        arguments=dict(owner_epoch=epoch,digest=body_digest,code=observation.code,elapsed=observation.elapsed_ms)
        if observation.provenance in ('mock_native','provider_reported'):
            arguments.update(provenance=observation.provenance,response_bytes=observation.response_bytes)
        result = self._ok(self._command(str(uuid5(UUID(request_id), seed)), 'receipt', request_id,
            arguments, context, mutate)[0])
        if result.get('quarantined'):
            raise GenerationError('MODEL_STALE_OWNER')
        self._checkpoint('response_persisted')

    def _observed(self, request, body, elapsed, *, provenance=None):
        """Accounting evidence is independent of model content and M0 eligibility."""
        data = {}
        if body is not None:
            try:
                decoded = decode_provider_json(body)
                data = decoded if isinstance(decoded, dict) else {}
            except GenerationError:
                pass
        value = data.get('usage')
        value = value if isinstance(value, dict) else {}
        numbers = [value.get(k) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')]
        a, b, total = [n if type(n) is int and 0 <= n <= 10**12 else None for n in numbers]
        consistent = a is not None and b is not None and total == a+b
        provider_id = data.get('id', data.get('provider_request_id'))
        if not isinstance(provider_id, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', provider_id):
            provider_id = None
        estimated = (a * request.policy.input_microusd_per_million + b *
            request.policy.output_microusd_per_million + 999999)//1000000 if consistent else None
        details = dict(provenance=('operational_http_mock' if self.version == 2 else 'synthetic_http_claim')
            if value else 'unknown', input_tokens=a, output_tokens=b,
            total_tokens=total if consistent or a is None or b is None else None,
            estimated_cost_microusd=estimated, billed_cost_microusd=None,
            provider_request_id=provider_id, response_digest=proposal_digest(body) if body is not None else None)
        known = dict(model_calls=1, runtime_ms=elapsed)
        if a is not None:
            known['input_tokens'] = a
        if b is not None:
            known['output_tokens'] = b
        if self.version == 2:
            extra = value.get('completion_tokens_details')
            reasoning = extra.get('reasoning_tokens') if isinstance(extra, dict) else None
            details['reasoning_tokens'] = reasoning if type(reasoning) is int and 0 <= reasoning <= 10**12 else None
        if isinstance(request,ModelNativeRequestV2):
            details['provenance'] = provenance if value and provenance in ('mock_native','provider_reported') else 'unknown'
            details['completion_accounting'] = 'completion_includes_reasoning_v1'
        overrun = (any(getattr(request.reservation, k) < n for k, n in known.items())
            or total is not None and total > request.policy.max_total_tokens
            or estimated is not None and estimated > request.policy.max_cost_microusd
            or self.version == 2 and details['reasoning_tokens'] is not None and (
                b is None or details['reasoning_tokens'] > b))
        return details, known, overrun

    def _proposal_adapter(self, request):
        return GroqProposalAdapter(request.policy)

    def _candidate_bytes(self, request, adapter, value, baseline):
        if getattr(request,'task_profile',None)=='domain_analysis_v1':
            from app.core.domain_understanding import DomainUnderstanding
            from app.task_context_contracts import ContextManifestV2
            from app.domain_contracts import DomainEvidenceV1
            with self._open() as con:
                body=con.execute('SELECT body FROM receipts WHERE request_id=?',(request.request_id,)).fetchone()[0]
                authority=self._native_authority(con,request.request_id)
            result=DomainUnderstanding(self.workspace).assess(
                ContextManifestV2.model_validate(decode(self.workspace.get(request.manifest_digest))),
                DomainEvidenceV1.model_validate(decode(self.workspace.get(request.evidence_digest))),value,
                origin='native_model_response' if authority.domain=='live_native_once' else 'native_fixture_response',
                model_identity=dict(provider_id=request.policy.provider_id,model_id=request.policy.model_id,deployment_id=request.policy.deployment_id,request_id=request.request_id),
                raw_response_digest=proposal_digest(body))
            if result['receipt']['evaluation']['status']!='reviewable':raise GenerationError('DOMAIN_PROPOSAL_NOT_GROUNDED_OR_COMPLETE')
            return proposal_bytes(value)
        grounding=decode(self.workspace.get(request.grounding_digest)) if getattr(request,'grounding_digest',None) else None
        if grounding and grounding.get('design_profile')=='intent_binding_v1':
            from app.core.scenario_intent import intent_candidate
            return intent_candidate(value,baseline,grounding)
        if grounding and grounding.get('design_profile')=='structured_interactions_v1':
            from app.core.scenario_design import structured_candidate
            return structured_candidate(value,baseline,grounding)
        return adapter.candidate('scenarios',value,baseline)

    def _finish(self, request_id, context):
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            receipt = con.execute('SELECT body,code,elapsed FROM receipts WHERE request_id=?', (request_id,)).fetchone()
        if state is None or state.status != 'received' or receipt is None:
            return
        body, code, elapsed = receipt
        candidate = None
        details, known, overrun = self._observed(request, body, elapsed,
            provenance=getattr(state,'transport_provenance',None))
        status = 'uncertain' if body is None else 'failed'
        try:
            if body is not None and code == 'HTTP_RESPONSE_RECEIVED':
                adapter = self._proposal_adapter(request)
                value, _, _ = adapter.response(body)
                baseline = self._parent(request)
                raw=self._candidate_bytes(request,adapter,value,baseline)
                candidate = self.workspace._put_bytes(raw)
                code, status = 'PROPOSAL_REQUIRES_HUMAN_REVIEW', 'candidate'
        except GenerationError as error:
            code = error.code
        if overrun:
            code, status, candidate = 'MODEL_RESOURCE_OVERRUN', 'failed', None
        consumed = UsageV1(**known)
        held = UsageV1(**{k: max(0, getattr(request.reservation, k)-getattr(consumed, k))
            if k == 'cost_microunits' or k not in known else 0 for k in UsageV1.model_fields})
        def mutate(con, budget, stamp):
            current = self._state(con, request_id)
            if current.owner_epoch != state.owner_epoch or current.status != 'received':
                raise GenerationError('MODEL_STALE_OWNER')
            revoked = con.execute('SELECT revoked FROM grants WHERE request_id=?', (request_id,)).fetchone()[0]
            stopped = current.cancelled or bool(revoked)
            self._save(con, current.model_copy(update=dict(status='cancelled' if stopped else status,
                consumed=consumed, held=held, code='MODEL_CANCEL_REQUESTED' if stopped else code,
                candidate_digest=None if stopped else candidate, usage=details)))
            return dict(code='OK', request_id=request_id, resource_overrun=overrun), 'usage_settled'
        self._ok(self._command(str(uuid5(UUID(request_id), 'settle')), 'settle', request_id,
            dict(response_digest=details['response_digest']), context, mutate)[0])
        self._checkpoint('outcome_persisted')

    def simulate(self, request_id: str, transport: httpx.MockTransport, context: ModelOperator) -> dict:
        self._operator(context)
        if type(transport) is not httpx.MockTransport:
            raise GenerationError('SYNTHETIC_HTTP_TRANSPORT_REQUIRED')
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
        if state and state.status == 'received':
            self._finish(request_id, context)
        elif state and state.status != 'reserved':
            if state.status == 'launch_committed':
                self.recover(request_id, str(uuid4()), context)
        else:
            if state is None:
                self.reserve(request_id, str(uuid4()), context)
            result, original = self.launch(request_id, str(uuid5(UUID(request_id), 'launch')), context)
            if original:
                wire = self.workspace.get(request.wire_digest)
                observation = self._transport(request, wire, transport)
                self._receipt(request_id, result['owner_epoch'], observation, context)
                self._finish(request_id, context)
        return self.inspect(request_id)

    def _transport(self, request, wire, transport):
        return GroqOneShotTransport().simulate(request.policy, wire, transport)

    def register(self, cursor, request_id):
        cursor = self.workspace.check_cursor(cursor)
        context = self.operator_context()
        self._checkpoint('before_registration_claim')
        def claim(con, budget, stamp):
            request = self._request(con, request_id)
            if getattr(request,'task_profile',None)=='domain_analysis_v1':raise GenerationError('DOMAIN_CANNOT_REGISTER_SCENARIOS')
            state = self._state(con, request_id)
            revoked = con.execute('SELECT revoked FROM grants WHERE request_id=?', (request_id,)).fetchone()
            if state is None or state.status != 'candidate' or state.cancelled or not revoked or revoked[0]:
                raise GenerationError('MODEL_REGISTRATION_DENIED')
            self._parent(request)
            if cursor.baseline_digest != request.baseline_digest:
                raise GenerationError('MODEL_BASELINE_AUTHORITY_CHANGED')
            if cursor.plan_input_digest not in (request.prior_plan_input_digest, state.candidate_digest):
                raise GenerationError('AI_SELECTION_CHANGED')
            self._checkpoint('before_registration_commit')
            return dict(code='OK', request_id=request_id, candidate_digest=state.candidate_digest), 'usage_settled'
        # COMMIT is the selection linearization point. Revocation/cancellation
        # before this transaction wins; after it, the immutable claim may finish
        # the same idempotent local registration (never human approval).
        with authority_guards(self.workspace.baseline, self.workspace.reviews, self.path):
            result, _ = self._command(str(uuid5(UUID(request_id), 'registration')), 'registration',
                request_id, {}, context, claim)
        if result['code'] == 'MODEL_REGISTRATION_DENIED':
            return cursor
        self._ok(result)
        self._checkpoint('registration_claimed')
        with self._open() as con:
            request = self._request(con, request_id)
        self._parent(request)
        if cursor.baseline_digest != request.baseline_digest or cursor.plan_input_digest not in (
                request.prior_plan_input_digest, result['candidate_digest']):
            raise GenerationError('AI_SELECTION_CHANGED')
        updated = self.workspace.submit_plan(cursor, self.workspace.get(result['candidate_digest']))
        self._checkpoint('candidate_registered')
        return updated

    def inspect(self, request_id: str) -> dict:
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            grant = con.execute('SELECT content,revoked FROM grants WHERE request_id=?', (request_id,)).fetchone()
            events = [decode(r[0]) for r in con.execute('SELECT content FROM events ORDER BY sequence')]
            budget = self._metadata(con)
        return dict(family=self.family, domain=self.domain, store_id=self.store_id,
            request=request.model_dump(mode='json'), grant=decode(grant[0]) if grant else None,
            revoked=bool(grant[1]) if grant else False, state=state.model_dump(mode='json') if state else None,
            project_budget=budget.model_dump(mode='json'), events=events,
            live_dispatch='disabled', live_blockers=['LIVE_OPERATION_NOT_AUTHORIZED', 'INDEPENDENT_REVIEW_REQUIRED',
                'PROVIDER_DEPLOYMENT_UNQUALIFIED', 'DATA_DISCLOSURE_NOT_AUTHORIZED', 'LIVE_BUDGET_NOT_AUTHORIZED'],
            execution='disabled', billed_cost='unknown', prepared_wire=decode(self.workspace.get(request.wire_digest)))


from app.model_effect_contracts import ModelNativeTaskBudgetV2, ModelNativeTaskRequestV2, ModelNativeTaskAuthorityV2


class OperationalModelEffects(ModelEffects):
    """One identified V2 ledger, retaining all existing qualification records.

    A single native allocation is explicitly issued and scope-bound. Fixture-native
    authority can use mock HTTP/fake resolution only; live authority requires the
    separately reviewed operator decision and reviewed pinned local assets.
    """
    version = 2
    family = 'model-effect-v2'
    domain = 'operational_model_effect_v2'
    db_name, binding_name, application_id = 'model-effects-v2.sqlite3', 'model-effects-v2.json', 0x41544D32
    Budget, Request, Grant, State = ModelBudgetV2, ModelRequestV2, ModelGrantV2, ModelStateV2

    @classmethod
    def _initial_metadata(cls, deployment):
        record = ModelDeploymentV2.model_validate(deployment)
        return dict(deployment=record.model_dump(mode='json'),
            deployment_digest=proposal_digest(proposal_bytes(record)))

    def _validate_metadata(self, data):
        raw = data.get('deployment')
        if isinstance(raw,dict) and raw.get('profile')=='routing_fixture_v1':
            from app.routing_contracts import RoutingLedgerDeploymentV2
            deployment = RoutingLedgerDeploymentV2.model_validate(raw)
        else:
            deployment = ModelDeploymentV2.model_validate(raw)
        if proposal_digest(proposal_bytes(deployment)) != data.get('deployment_digest'):
            raise GenerationError('MODEL_DEPLOYMENT_MISMATCH')
        self.deployment = deployment
        self.deployment_digest = data['deployment_digest']

    @classmethod
    def _request(cls, con, request_id):
        row=con.execute('SELECT content FROM requests WHERE request_id=?',(identity(request_id),)).fetchone()
        if row is None:raise GenerationError('MODEL_REQUEST_REQUIRED')
        value=decode(row[0])
        if value.get('admission') == 'controlled_route_once':
            from app.routing_contracts import RoutedRequestV2
            kind = RoutedRequestV2
        elif value.get('task_profile')=='domain_analysis_v1':
            from app.domain_trial_contracts import ModelNativeDomainRequestV2
            kind=ModelNativeDomainRequestV2
        else:
            kind = ModelNativeTaskRequestV2 if value.get('task_profile')=='grounded_scenarios_v1' else ModelNativeRequestV2 if value.get('admission')=='native_once' else ModelRequestV2
        request=kind.model_validate(value)
        if request.request_id!=request_id:raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        return request

    @classmethod
    def _state(cls, con, request_id):
        row=con.execute('SELECT content FROM states WHERE request_id=?',(request_id,)).fetchone()
        if row is None:return None
        value=decode(row[0])
        return (ModelNativeStateV2 if value.get('admission')=='native_once' else ModelStateV2).model_validate(value)

    def _state_class(self, request):
        return ModelNativeStateV2 if isinstance(request,ModelNativeRequestV2) else ModelStateV2

    @classmethod
    def _states_for_budget(cls, con, budget):
        native=isinstance(budget,ModelNativeBudgetV2)
        values=[decode(row[0]) for row in con.execute('SELECT content FROM states')]
        if isinstance(budget,ModelNativeTaskBudgetV2):
            return [ModelNativeStateV2.model_validate(v) for v in values if v['request_id']==budget.task_request_id]
        return [(ModelNativeStateV2 if native else ModelStateV2).model_validate(v)
            for v in values if getattr(cls._request(con,v['request_id']),'admission',None) != 'controlled_route_once'
            if (v.get('admission')=='native_once')==native
            and not isinstance(cls._request(con,v['request_id']),ModelNativeTaskRequestV2)]

    @staticmethod
    def _native_authorities(con):
        records=[]
        for command,result in con.execute('SELECT content,result FROM commands'):
            if decode(command)['operation'] in ('native_authority','native_task_authority'):
                value=decode(result)
                if value['code']=='OK':
                    item=value['authority']
                    kind=ModelNativeTaskAuthorityV2 if item.get('task_profile')=='grounded_scenarios_v1' else ModelNativeAuthorityV2
                    records.append(kind.model_validate(item))
        if len(records)>64 or len({a.request_id for a in records})!=len(records) or len({a.authority_id for a in records})!=len(records):
            raise GenerationError('NATIVE_AUTHORITY_CONFLICT')
        return records

    @classmethod
    def _native_authority(cls, con, request_id=None, *, required=True):
        records=[a for a in cls._native_authorities(con) if request_id is None or a.request_id==request_id]
        if len(records)>1:raise GenerationError('NATIVE_AUTHORITY_CONFLICT')
        if not records and required:raise GenerationError('NATIVE_AUTHORITY_REQUIRED')
        return records[0] if records else None

    @classmethod
    def _native_accounting(cls, con, current_request):
        authorities=cls._native_authorities(con)
        states=[]
        ids={a.request_id for a in authorities}
        for row in con.execute('SELECT content FROM states'):
            value=decode(row[0])
            if value.get('admission')=='native_once':
                if value['request_id'] not in ids:raise GenerationError('NATIVE_AUTHORITY_REQUIRED')
                states.append(ModelNativeStateV2.model_validate(value))
        for a in authorities:
            if a.request_id==current_request:continue
            state=next((v for v in states if v.request_id==a.request_id),None)
            cancelled=con.execute('SELECT 1 FROM cancellations WHERE request_id=?',(a.request_id,)).fetchone()
            if state is None and not cancelled:raise GenerationError('NATIVE_TASK_PENDING')
            if state and (state.status in ('reserved','launch_committed','received','uncertain')
                    or state.consumed.model_calls and (state.usage is None or state.usage.response_digest is None)):
                raise GenerationError('NATIVE_PRIOR_ATTEMPT_UNKNOWN')
        if any(decode(result).get('resource_overrun') is True and decode(command).get('request_id') in ids
                for command,result in con.execute('SELECT content,result FROM commands')):
            raise GenerationError('BUDGET_EXHAUSTED')
        for state in states:
            reservation=cls._request(con,state.request_id).reservation
            reserve_vector(reservation,state.consumed,state.held,UsageV1())
        caps=sum_usage(a.budget.caps for a in authorities)
        consumed=sum_usage(s.consumed for s in states);held=sum_usage(s.held for s in states)
        reserve_vector(caps,consumed,held,UsageV1())
        return dict(allocation_count=len(authorities),authorized_caps=caps.model_dump(mode='json'),
                    consumed=consumed.model_dump(mode='json'),held=held.model_dump(mode='json'))

    def _command_budget(self, con, budget, operation, request_id):
        row=con.execute('SELECT content FROM requests WHERE request_id=?',(request_id,)).fetchone()
        if row and decode(row[0]).get('admission')=='native_once' and operation not in ('prepare_native','native_authority','native_task_authority'):
            authority=self._native_authority(con,request_id,required=operation not in CLOSING_QUOTAS)
            if authority is not None:return authority.budget
        return budget

    def _verify_input_bound(self, request):
        from app.core.groq_input_bound import PinnedGroqInputBound
        proof=PinnedGroqInputBound(self.workspace,request.input_bound.pins).bound(self.workspace.get(request.wire_digest))
        if proof!=request.input_bound or proof.input_tokens_upper>request.policy.max_input_tokens:
            raise GenerationError('TOKEN_BOUND_IDENTITY_MISMATCH')
        if getattr(request,'task_profile',None)=='domain_analysis_v1':
            from app.core.domain_understanding import DomainUnderstanding
            from app.core.context_model_tasks import native_domain_wire
            from app.task_context_contracts import ContextManifestV2
            manifest=ContextManifestV2.model_validate(decode(self.workspace.get(request.manifest_digest)))
            domain=DomainUnderstanding(self.workspace);evidence=domain.evidence(manifest);policy=domain.policy(manifest,evidence)
            if (proposal_digest(proposal_bytes(evidence))!=request.evidence_digest
                    or proposal_digest(proposal_bytes(policy))!=request.assessment_policy_digest
                    or proposal_digest(native_domain_wire(request.policy,manifest,evidence))!=request.wire_digest):
                raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        if isinstance(request,ModelNativeTaskRequestV2):
            from app.core.scenario_grounding import parse_grounding
            grounding=parse_grounding(decode(self.workspace.get(request.grounding_digest)))
            wire,_=self._prepare_wire(request.policy,self._parent(request),grounding=grounding)
            if proposal_digest(wire)!=request.wire_digest:
                raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')

    def prepare_native(self, cursor, policy, pins, request_id, command_id, context, *, grounding=None,domain_manifest=None):
        self._operator(context)
        if not isinstance(self.deployment,ModelDeploymentV2):raise GenerationError('MODEL_DOMAIN_MISMATCH')
        from app.core.product_proposals import ProductProposals
        from app.core.groq_input_bound import PinnedGroqInputBound
        request_id=identity(request_id);cursor=self.workspace.check_cursor(cursor)
        baseline,_,token,_=ProductProposals(self.workspace)._parent(cursor,'scenarios')
        policy=ProposalProviderPolicyV1.model_validate(policy)
        if grounding is not None:
            from app.core.scenario_grounding import parse_grounding
            grounding=parse_grounding(grounding)
            if getattr(grounding,'design_profile',None) in ('structured_interactions_v1','intent_binding_v1') and grounding.selection.baseline_approval_sequence!=token:
                raise GenerationError('MODEL_BASELINE_AUTHORITY_CHANGED')
        domain_extra={}
        if domain_manifest is not None:
            if grounding is not None:raise GenerationError('DOMAIN_SCENARIO_INPUT_DENIED')
            from app.core.domain_understanding import DomainUnderstanding
            from app.core.context_model_tasks import native_domain_wire
            from app.task_context_contracts import ContextManifestV2
            domain_manifest=ContextManifestV2.model_validate(domain_manifest)
            if (domain_manifest.request.subject.project_id,domain_manifest.request.baseline_digest)!=(baseline.project_id,baseline.digest):raise GenerationError('CONTEXT_PARENT_MISMATCH')
            deployment=self.deployment
            if (policy.provider_id,policy.model_id,policy.environment_id,policy.deployment_id,policy.secret_ref)!=(deployment.provider_id,deployment.model_id,deployment.environment_id,deployment.deployment_id,deployment.secret_ref):
                raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
            domain=DomainUnderstanding(self.workspace);evidence=domain.evidence(domain_manifest);assessment_policy=domain.policy(domain_manifest,evidence)
            wire=native_domain_wire(policy,domain_manifest,evidence)
            domain_extra=dict(manifest_digest=self.workspace._put_bytes(proposal_bytes(domain_manifest)),evidence_digest=self.workspace._put_bytes(proposal_bytes(evidence)),
                assessment_policy_digest=proposal_digest(proposal_bytes(assessment_policy)))
            extra=dict(deployment_digest=self.deployment_digest,reasoning_effort='low',include_reasoning=False)
        else:wire,extra=self._prepare_wire(policy,baseline,grounding=grounding)
        bound=PinnedGroqInputBound(self.workspace,pins).bound(wire)
        if bound.input_tokens_upper>policy.max_input_tokens:
            raise GenerationError('PROVIDER_INPUT_TOKEN_LIMIT')
        extra['completion_accounting']='completion_includes_reasoning_v1'
        digest=self.workspace._put_bytes(wire)
        kind=ModelNativeRequestV2
        disclosure_extra={}
        if domain_manifest is not None:
            from app.domain_trial_contracts import ModelNativeDomainRequestV2
            kind=ModelNativeDomainRequestV2;extra.update(domain_extra);disclosure_extra=dict(task_profile='domain_analysis_v1',**domain_extra)
        if grounding is not None:
            kind=ModelNativeTaskRequestV2
            extra['grounding_digest']=self.workspace._put_bytes(proposal_bytes(grounding))
            disclosure_extra=dict(task_profile='grounded_scenarios_v1',grounding_digest=extra['grounding_digest'])
        request=kind(schema_version=2,request_id=request_id,run_id=request_id,
            binding_digest=self.binding_digest,baseline_digest=baseline.digest,baseline_approval_sequence=token,
            prior_plan_input_digest=cursor.plan_input_digest,policy=policy,wire_digest=digest,
            disclosure_digest=proposal_digest(proposal_bytes(dict(wire_digest=digest,policy=policy.model_dump(mode='json'),
                input_bound=bound.model_dump(mode='json'),admission='native_once',**disclosure_extra))),input_bound=bound,
            reservation=UsageV1(model_calls=1,input_tokens=policy.max_input_tokens,output_tokens=policy.max_output_tokens,
                runtime_ms=policy.deadline_seconds*1000,cost_microunits=policy.max_cost_microusd),**extra)
        def mutate(con,budget,stamp):
            old=con.execute('SELECT content FROM requests WHERE request_id=?',(request_id,)).fetchone()
            if old and old[0]!=proposal_bytes(request):raise GenerationError('MODEL_REQUEST_CONFLICT')
            if not old:
                if con.execute('SELECT count(*) FROM requests').fetchone()[0]>=64:raise GenerationError('MODEL_LEDGER_LIMIT')
                con.execute('INSERT INTO requests VALUES(?,?)',(request_id,proposal_bytes(request)))
            return dict(code='OK',request_id=request_id),'request_prepared'
        self._ok(self._command(command_id,'prepare_native',request_id,request.model_dump(mode='json'),context,mutate)[0])
        return request

    def authorize_fixture_deployment(self, request_id, authority_id, budget, review, command_id, context):
        return self._authorize_native(request_id,authority_id,budget,review,command_id,context,'fixture_native_once')

    def authorize_live_deployment(self, request_id, authority_id, budget, review, command_id, context):
        """Explicit future trusted-operator action; not invoked by C38 qualification.

        Review/account/data evidence and local asset pins must have been separately
        approved. JSON alone has no authority; this requires this process's operator.
        """
        return self._authorize_native(request_id,authority_id,budget,review,command_id,context,'live_native_once')

    def authorize_live_task(self, request_id, authority_id, budget, review, command_id, context):
        return self._authorize_native(request_id,authority_id,budget,review,command_id,context,'live_native_once',task_allocation=True)

    def authorize_fixture_task(self, request_id, authority_id, budget, review, command_id, context):
        return self._authorize_native(request_id,authority_id,budget,review,command_id,context,'fixture_native_once',task_allocation=True)

    def _authorize_native(self, request_id, authority_id, budget, review, command_id, context, domain, *, task_allocation=False):
        self._operator(context)
        budget=(ModelNativeTaskBudgetV2 if task_allocation else ModelNativeBudgetV2).model_validate(budget);review=ModelNativeReviewV2.model_validate(review)
        authority_id=identity(authority_id)
        def mutate(con,ignored,stamp):
            request=self._request(con,request_id)
            if not isinstance(request,ModelNativeRequestV2):raise GenerationError('MODEL_DOMAIN_MISMATCH')
            self._parent(request);self._verify_input_bound(request)
            existing=self._native_authorities(con)
            if any(a.authority_id==authority_id for a in existing):raise GenerationError('NATIVE_AUTHORITY_CONFLICT')
            if task_allocation:
                if not isinstance(request,ModelNativeTaskRequestV2) or budget.task_request_id!=request_id:
                    raise GenerationError('NATIVE_TASK_IDENTITY_MISMATCH')
                if len(existing)>=64:raise GenerationError('MODEL_LEDGER_LIMIT')
                if self._native_authority(con,request_id,required=False):raise GenerationError('NATIVE_AUTHORITY_EXISTS')
                self._native_accounting(con,request_id)
            elif existing:raise GenerationError('NATIVE_AUTHORITY_EXISTS')
            elif isinstance(request,ModelNativeTaskRequestV2):raise GenerationError('NATIVE_TASK_ISSUER_REQUIRED')
            if domain=='live_native_once' and request.input_bound.pins.provenance!='reviewed_local_assets':
                raise GenerationError('LIVE_TOKEN_QUALIFICATION_REQUIRED')
            if domain=='fixture_native_once' and request.input_bound.pins.provenance!='synthetic_fixture':
                raise GenerationError('MODEL_DOMAIN_MISMATCH')
            if budget.expires_at<=stamp:raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            reserve_vector(budget.caps,UsageV1(),UsageV1(),request.reservation)
            authority=(ModelNativeTaskAuthorityV2 if task_allocation else ModelNativeAuthorityV2)(schema_version=2,authority_id=authority_id,domain=domain,
                workspace_id=self.workspace.binding.workspace_id,project_id=self.workspace.binding.project.project_id,
                store_id=self.store_id,binding_digest=self.binding_digest,deployment_digest=self.deployment_digest,
                request_id=request_id,request_digest=proposal_digest(proposal_bytes(request)),
                baseline_digest=request.baseline_digest,baseline_approval_sequence=request.baseline_approval_sequence,
                wire_digest=request.wire_digest,disclosure_digest=request.disclosure_digest,
                policy_digest=proposal_digest(proposal_bytes(request.policy)),input_bound_digest=proposal_digest(proposal_bytes(request.input_bound)),
                secret_ref=request.policy.secret_ref,budget=budget,review=review)
            return dict(code='OK',request_id=request_id,authority=authority.model_dump(mode='json')),'grant_issued'
        with authority_guards(self.workspace.baseline,self.workspace.reviews,self.path):
            return self._ok(self._command(command_id,'native_task_authority' if task_allocation else 'native_authority',request_id,
                dict(authority_id=authority_id,budget=budget.model_dump(mode='json'),review=review.model_dump(mode='json'),domain=domain),context,mutate)[0])

    def _check_native_authority(self, con, request, stamp):
        authority=self._native_authority(con,request.request_id)
        if isinstance(request,ModelNativeTaskRequestV2):
            if not isinstance(authority,ModelNativeTaskAuthorityV2) or authority.budget.task_request_id!=request.request_id:
                raise GenerationError('NATIVE_TASK_IDENTITY_MISMATCH')
            self._native_accounting(con,request.request_id)
        if (authority.store_id!=self.store_id or authority.binding_digest!=self.binding_digest
                or authority.workspace_id!=self.workspace.binding.workspace_id
                or authority.project_id!=self.workspace.binding.project.project_id
                or authority.deployment_digest!=self.deployment_digest or authority.request_id!=request.request_id
                or authority.request_digest!=proposal_digest(proposal_bytes(request))
                or authority.wire_digest!=request.wire_digest or authority.disclosure_digest!=request.disclosure_digest
                or authority.policy_digest!=proposal_digest(proposal_bytes(request.policy))
                or authority.input_bound_digest!=proposal_digest(proposal_bytes(request.input_bound))
                or authority.secret_ref!=request.policy.secret_ref
                or authority.baseline_digest!=request.baseline_digest
                or authority.baseline_approval_sequence!=request.baseline_approval_sequence):
            raise GenerationError('NATIVE_AUTHORITY_IDENTITY_MISMATCH')
        if authority.budget.expires_at<=stamp:raise GenerationError('MODEL_AUTHORITY_EXPIRED')
        return authority

    def grant_native(self, request_id, grant_id, expires_at, disclosure_digest, command_id, context):
        self._operator(context);grant_id=identity(grant_id)
        def mutate(con,budget,stamp):
            request=self._request(con,request_id)
            if not isinstance(request,ModelNativeRequestV2):raise GenerationError('MODEL_DOMAIN_MISMATCH')
            self._parent(request);self._verify_input_bound(request)
            authority=self._check_native_authority(con,request,stamp)
            grant=ModelNativeGrantV2(schema_version=2,grant_id=grant_id,request_id=request_id,
                request_digest=proposal_digest(proposal_bytes(request)),disclosure_digest=disclosure_digest,
                expires_at=expires_at,domain=self.domain,authority_digest=proposal_digest(proposal_bytes(authority)))
            if disclosure_digest!=request.disclosure_digest:raise GenerationError('MODEL_DISCLOSURE_MISMATCH')
            if not stamp<expires_at<=budget.expires_at:raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            old=con.execute('SELECT content FROM grants WHERE request_id=?',(request_id,)).fetchone()
            if old and old[0]!=proposal_bytes(grant):raise GenerationError('MODEL_GRANT_CONFLICT')
            if not old:
                if con.execute('SELECT 1 FROM grants WHERE grant_id=?',(grant_id,)).fetchone():raise GenerationError('MODEL_GRANT_CONFLICT')
                con.execute('INSERT INTO grants VALUES(?,?,?,0)',(request_id,grant_id,proposal_bytes(grant)))
            return dict(code='OK',request_id=request_id),'grant_issued'
        with authority_guards(self.workspace.baseline,self.workspace.reviews,self.path):
            return self._ok(self._command(command_id,'grant_native',request_id,
                dict(grant_id=grant_id,expires_at=expires_at,disclosure_digest=disclosure_digest),context,mutate)[0])

    def grant(self, request_id, grant_id, expires_at, disclosure_digest, command_id, context):
        self._operator(context)
        with self._open() as con:request=self._request(con,request_id)
        if isinstance(request,ModelNativeRequestV2):raise GenerationError('NATIVE_GRANT_REQUIRED')
        if getattr(request,'admission',None)=='controlled_route_once':raise GenerationError('ROUTED_GRANT_REQUIRED')
        return super().grant(request_id,grant_id,expires_at,disclosure_digest,command_id,context)

    def simulate(self, request_id, transport, context):
        self._operator(context)
        with self._open() as con:request=self._request(con,request_id)
        if isinstance(request,ModelNativeRequestV2):raise GenerationError('NATIVE_ADMISSION_REQUIRED')
        if getattr(request,'admission',None)=='controlled_route_once':raise GenerationError('ROUTED_ADMISSION_REQUIRED')
        return super().simulate(request_id,transport,context)

    def _grant(self, con, request, stamp, budget):
        if not isinstance(request,ModelNativeRequestV2):return super()._grant(con,request,stamp,budget)
        authority=self._check_native_authority(con,request,stamp)
        self._verify_input_bound(request)
        row=con.execute('SELECT content,revoked FROM grants WHERE request_id=?',(request.request_id,)).fetchone()
        if row is None:raise GenerationError('MODEL_GRANT_REQUIRED')
        grant=ModelNativeGrantV2.model_validate(decode(row[0]))
        if row[1]:raise GenerationError('MODEL_GRANT_REVOKED')
        if con.execute('SELECT 1 FROM cancellations WHERE request_id=?',(request.request_id,)).fetchone():
            raise GenerationError('MODEL_CANCEL_REQUESTED')
        if grant.expires_at<=stamp:raise GenerationError('MODEL_AUTHORITY_EXPIRED')
        if (grant.request_digest!=proposal_digest(proposal_bytes(request)) or grant.disclosure_digest!=request.disclosure_digest
                or grant.authority_digest!=proposal_digest(proposal_bytes(authority)) or grant.owner_epoch!=0):
            raise GenerationError('MODEL_GRANT_IDENTITY_MISMATCH')
        return grant

    def _prepare_wire(self, policy, baseline, *, grounding=None):
        if not isinstance(self.deployment,ModelDeploymentV2):raise GenerationError('MODEL_DOMAIN_MISMATCH')
        d = self.deployment
        output_limit=3500 if grounding is not None else 2048
        if (policy.provider_id != d.provider_id or policy.model_id != d.model_id
                or policy.environment_id != d.environment_id or policy.deployment_id != d.deployment_id
                or policy.secret_ref != d.secret_ref or policy.max_input_tokens > 4096
                or policy.max_output_tokens > output_limit or policy.max_total_tokens > 4096+output_limit
                or policy.max_input_bytes > 16384 or policy.max_output_bytes > 32768
                or policy.deadline_seconds > 30 or policy.max_cost_microusd > 10000
                or policy.input_microusd_per_million < 75000
                or policy.output_microusd_per_million < 300000):
            raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
        adapter=GroqProposalAdapter(policy)
        if grounding is None:raw=adapter.prepare('scenarios',baseline)
        else:
            from app.core.scenario_grounding import grounded_wire
            raw=grounded_wire(adapter,baseline,grounding)
        wire = decode_provider_json(raw)
        wire.update(reasoning_effort='low', include_reasoning=False)
        raw = proposal_bytes(wire)
        if len(raw) > policy.max_input_bytes:
            raise GenerationError('PROVIDER_INPUT_LIMIT')
        return raw, dict(deployment_digest=self.deployment_digest, reasoning_effort='low',
            include_reasoning=False, completion_accounting='includes_reasoning_unqualified')

    def _parent(self, request):
        if request.deployment_digest != self.deployment_digest:
            raise GenerationError('MODEL_DEPLOYMENT_MISMATCH')
        if getattr(request,'task_profile',None)=='domain_analysis_v1':
            from app.core.domain_understanding import DomainUnderstanding
            from app.task_context_contracts import ContextManifestV2
            manifest=ContextManifestV2.model_validate(decode(self.workspace.get(request.manifest_digest)))
            domain=DomainUnderstanding(self.workspace);evidence=domain.evidence(manifest);policy=domain.policy(manifest,evidence)
            if proposal_digest(proposal_bytes(evidence))!=request.evidence_digest or proposal_digest(proposal_bytes(policy))!=request.assessment_policy_digest:
                raise GenerationError('DOMAIN_EVIDENCE_CHANGED')
        return super()._parent(request)

    def _transport(self, request, wire, transport):
        if (proposal_digest(wire) != request.wire_digest or len(wire) > 16384
                or request.deployment_digest != self.deployment_digest):
            raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        if isinstance(request,ModelNativeRequestV2):raise GenerationError('NATIVE_ADMISSION_REQUIRED')
        def cancelled():return self._cancelled_fast(request.request_id)
        return GroqOneShotTransport().simulate(request.policy, wire, transport,
            connect_seconds=5, read_seconds=10, overall_seconds=request.policy.deadline_seconds,
            envelope_limit=65536, cancelled=cancelled)

    def _cancelled_fast(self, request_id, *, owner_epoch=None):
        # Executed by the independent poller, not by the HTTP event loop. A busy
        # authority store is uncertainty, not permission to continue waiting/sending.
        with self._open(timeout=0) as con:
            state=self._state(con,request_id)
            row=con.execute('SELECT revoked FROM grants WHERE request_id=?',(request_id,)).fetchone()
            return (state is None or state.cancelled or row is None or bool(row[0])
                or owner_epoch is not None and (state.owner_epoch!=owner_epoch or state.status!='launch_committed'))

    def settle_cost(self, *args, **kwargs):
        # Synthetic receipts must never release an operational balance. Unknown
        # billed cost remains held; real invoice qualification is a separate gate.
        raise GenerationError('OPERATIONAL_COST_EVIDENCE_UNQUALIFIED')

    def send(self, request_id, context):
        """Future explicit operator action; no caller-owned transport/resolver."""
        return self._run_native(request_id,context,'live_native_once',None,None)

    def simulate_native(self, request_id, transport, resolver, context):
        from app.core.groq_proposal_transport import FixtureSecretResolver
        if type(transport) is not httpx.MockTransport or type(resolver) is not FixtureSecretResolver:
            raise GenerationError('NATIVE_FIXTURE_REQUIRED')
        return self._run_native(request_id,context,'fixture_native_once',transport,resolver)

    def _run_native(self, request_id, context, domain, transport, resolver):
        self._operator(context)
        with self._open() as con:
            request=self._request(con,request_id)
            if not isinstance(request,ModelNativeRequestV2):raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
            authority=self._native_authority(con,request_id)
            if authority.domain!=domain:raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')
            state=self._state(con,request_id)
        if state and state.status=='received':
            self._finish(request_id,context)
        elif state and state.status!='reserved':
            if state.status=='launch_committed':self.recover(request_id,str(uuid4()),context)
        else:
            if state is None:self.reserve(request_id,str(uuid4()),context)
            result,original=self.launch(request_id,str(uuid5(UUID(request_id),'native-launch')),context)
            if original:
                self._checkpoint('native_launch_acknowledged')
                wire=self.workspace.get(request.wire_digest)
                with self._open() as con:
                    grant=ModelNativeGrantV2.model_validate(decode(con.execute(
                        'SELECT content FROM grants WHERE request_id=?',(request_id,)).fetchone()[0]))
                def late(observation):
                    try:self._receipt(request_id,result['owner_epoch'],observation,context,late=True)
                    except GenerationError as error:
                        if error.code!='MODEL_STALE_OWNER':raise
                    self._checkpoint('late_evidence_persisted')
                from app.core.groq_proposal_transport import _LivePermit
                permit=_LivePermit()
                entry=dict(request_id=request_id,request_digest=proposal_digest(proposal_bytes(request)),
                    store_id=self.store_id,binding_digest=self.binding_digest,owner_epoch=result['owner_epoch'],
                    authority_digest=proposal_digest(proposal_bytes(authority)),grant_digest=proposal_digest(proposal_bytes(grant)),
                    wire_digest=request.wire_digest,policy_digest=proposal_digest(proposal_bytes(request.policy)),
                    secret_ref=request.policy.secret_ref,domain=domain,transport=transport,resolver=resolver,
                    task_profile=getattr(request,'task_profile',None),
                    expires_at=min(authority.budget.expires_at,grant.expires_at),
                    cancelled=lambda:self._cancelled_fast(request_id,owner_epoch=result['owner_epoch']),late_receipt=late)
                with _NATIVE_PERMIT_LOCK:_NATIVE_PERMITS[permit]=entry
                self._checkpoint('native_permit_issued')
                observation=GroqOneShotTransport()._send_admitted(permit,request.policy,wire,request.policy.secret_ref)
                try:self._receipt(request_id,result['owner_epoch'],observation,context)
                except GenerationError as error:
                    if error.code!='MODEL_STALE_OWNER':raise
                self._finish(request_id,context)
            else:
                self.recover(request_id,str(uuid4()),context)
        return self.inspect(request_id)

    def inspect(self, request_id):
        result = super().inspect(request_id)
        result.update(deployment=self.deployment.model_dump(mode='json'),
            deployment_digest=self.deployment_digest, token_qualification='unqualified',
            grant_permission='offline_http_only')
        if result['request'].get('admission')=='native_once':
            with self._open() as con:authority=self._native_authority(con,request_id,required=False)
            result.update(native_authority=authority.model_dump(mode='json') if authority else None,
                grant_permission='native_once',token_qualification=result['request']['input_bound']['pins']['provenance'])
            result['qualification_budget']=result['project_budget']
            result['project_budget']=authority.budget.model_dump(mode='json') if authority else None
            if authority and authority.domain=='live_native_once':
                result['live_dispatch']='explicit_operator_action_only'
        return result
