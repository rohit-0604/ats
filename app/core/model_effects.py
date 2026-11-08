"""Model-only durable admission, integrated with the existing operator workspace.

One identified model-effect-v1 ledger per workspace; no synthetic M4 migration and
no operational dispatch authority. The cooperative local operator is trusted.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import os
import re
import sqlite3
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
    def _open(self, write=False):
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
                                  uri=True, isolation_level=None, timeout=5)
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
        states = [cls.State.model_validate(decode(row[0])) for row in con.execute('SELECT content FROM states')]
        total = sum_usage(vector for state in states for vector in (state.consumed, state.held))
        # Total/reasoning inconsistencies can overrun without either vector field
        # exceeding its cap. Immutable settlement evidence must survive a later
        # cancel changing the displayed state code.
        evidence_overrun = any(decode(row[0]).get('resource_overrun') is True
            for row in con.execute('SELECT result FROM commands'))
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
            state = self.State(schema_version=self.version, request_id=request_id, owner_epoch=0,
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

    def _receipt(self, request_id, epoch, observation, context):
        if (type(observation.body) not in (bytes, type(None)) or observation.body is not None
                and len(observation.body) > (65536 if self.version == 2 else 262144)
                or type(observation.elapsed_ms) is not int or not 0 <= observation.elapsed_ms <= 10**12):
            raise GenerationError('INVALID_HTTP_OBSERVATION')
        body_digest = self.workspace._put_bytes(observation.body) if observation.body is not None else None
        def mutate(con, budget, stamp):
            state = self._state(con, request_id)
            if state is None or state.owner_epoch != epoch or state.status != 'launch_committed':
                if state is None:
                    raise GenerationError('MODEL_STALE_OWNER')
                # Bounded immutable command evidence quarantines late observations.
                # It cannot select a candidate or release an unknown dimension.
                request = self._request(con, request_id)
                details, known, overrun = self._observed(request, observation.body, observation.elapsed_ms)
                consumed = UsageV1(**{k: max(getattr(state.consumed, k), known.get(k, 0))
                    for k in UsageV1.model_fields})
                self._save(con, state.model_copy(update=dict(consumed=consumed,
                    code='MODEL_RESOURCE_OVERRUN' if overrun else 'MODEL_LATE_RECEIPT_QUARANTINED')))
                return dict(code='OK', request_id=request_id, quarantined=True,
                    resource_overrun=overrun, evidence_digest=body_digest, usage=details), 'response_persisted'
            con.execute('INSERT INTO receipts VALUES(?,?,?,?)',
                (request_id, observation.body, observation.code, observation.elapsed_ms))
            self._save(con, state.model_copy(update=dict(status='received', code=observation.code)))
            return dict(code='OK', request_id=request_id), 'response_persisted'
        result = self._ok(self._command(str(uuid5(UUID(request_id), 'receipt:'+str(epoch))), 'receipt', request_id,
            dict(owner_epoch=epoch, digest=body_digest, code=observation.code,
                 elapsed=observation.elapsed_ms), context, mutate)[0])
        if result.get('quarantined'):
            raise GenerationError('MODEL_STALE_OWNER')
        self._checkpoint('response_persisted')

    def _observed(self, request, body, elapsed):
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
        overrun = (any(getattr(request.reservation, k) < n for k, n in known.items())
            or total is not None and total > request.policy.max_total_tokens
            or estimated is not None and estimated > request.policy.max_cost_microusd
            or self.version == 2 and details['reasoning_tokens'] is not None and (
                b is None or details['reasoning_tokens'] > b))
        return details, known, overrun

    def _finish(self, request_id, context):
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            receipt = con.execute('SELECT body,code,elapsed FROM receipts WHERE request_id=?', (request_id,)).fetchone()
        if state is None or state.status != 'received' or receipt is None:
            return
        body, code, elapsed = receipt
        candidate = None
        details, known, overrun = self._observed(request, body, elapsed)
        status = 'uncertain' if body is None else 'failed'
        try:
            if body is not None and code == 'HTTP_RESPONSE_RECEIVED':
                adapter = GroqProposalAdapter(request.policy)
                value, _, _ = adapter.response(body)
                baseline = self._parent(request)
                candidate = self.workspace._put_bytes(adapter.candidate('scenarios', value, baseline))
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


class OperationalModelEffects(ModelEffects):
    """Single V2 operational authority structure; offline qualification grants only.

    V1 files are neither opened for writing nor used as spending/grant authority.
    No public live-deployment initializer/issuer exists in this increment.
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
        deployment = ModelDeploymentV2.model_validate(data.get('deployment'))
        if proposal_digest(proposal_bytes(deployment)) != data.get('deployment_digest'):
            raise GenerationError('MODEL_DEPLOYMENT_MISMATCH')
        self.deployment = deployment
        self.deployment_digest = data['deployment_digest']

    def _prepare_wire(self, policy, baseline):
        d = self.deployment
        if (policy.provider_id != d.provider_id or policy.model_id != d.model_id
                or policy.environment_id != d.environment_id or policy.deployment_id != d.deployment_id
                or policy.secret_ref != d.secret_ref or policy.max_input_tokens > 4096
                or policy.max_output_tokens > 2048 or policy.max_total_tokens > 6144
                or policy.max_input_bytes > 16384 or policy.max_output_bytes > 32768
                or policy.deadline_seconds > 30 or policy.max_cost_microusd > 10000
                or policy.input_microusd_per_million < 75000
                or policy.output_microusd_per_million < 300000):
            raise GenerationError('MODEL_DEPLOYMENT_POLICY_MISMATCH')
        wire = decode_provider_json(GroqProposalAdapter(policy).prepare('scenarios', baseline))
        wire.update(reasoning_effort='low', include_reasoning=False)
        raw = proposal_bytes(wire)
        if len(raw) > policy.max_input_bytes:
            raise GenerationError('PROVIDER_INPUT_LIMIT')
        return raw, dict(deployment_digest=self.deployment_digest, reasoning_effort='low',
            include_reasoning=False, completion_accounting='includes_reasoning_unqualified')

    def _parent(self, request):
        if request.deployment_digest != self.deployment_digest:
            raise GenerationError('MODEL_DEPLOYMENT_MISMATCH')
        return super()._parent(request)

    def _transport(self, request, wire, transport):
        if (proposal_digest(wire) != request.wire_digest or len(wire) > 16384
                or request.deployment_digest != self.deployment_digest):
            raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        def cancelled():
            with self._open() as con:
                state = self._state(con, request.request_id)
                row = con.execute('SELECT revoked FROM grants WHERE request_id=?', (request.request_id,)).fetchone()
                return state is None or state.cancelled or row is None or bool(row[0])
        return GroqOneShotTransport().simulate(request.policy, wire, transport,
            connect_seconds=5, read_seconds=10, overall_seconds=request.policy.deadline_seconds,
            envelope_limit=65536, cancelled=cancelled)

    def settle_cost(self, *args, **kwargs):
        # Synthetic receipts must never release an operational balance. Unknown
        # billed cost remains held; real invoice qualification is a separate gate.
        raise GenerationError('OPERATIONAL_COST_EVIDENCE_UNQUALIFIED')

    def send(self, request_id, context):
        self._operator(context)
        # No grant/config can bypass missing independent review, token/framing
        # bounds, account/data authorization, or the unavailable deployment issuer.
        raise GenerationError('LIVE_OPERATION_NOT_AUTHORIZED')

    def inspect(self, request_id):
        result = super().inspect(request_id)
        result.update(deployment=self.deployment.model_dump(mode='json'),
            deployment_digest=self.deployment_digest, token_qualification='unqualified',
            grant_permission='offline_http_only')
        return result
