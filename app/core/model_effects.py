"""Model-only durable admission, integrated with the existing operator workspace.

One identified model-effect-v1 ledger per workspace; no synthetic M4 migration and
no operational dispatch authority. The cooperative local operator is trusted.
"""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import os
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
)

APPLICATION_ID = 0x41544D31
DB_NAME = 'model-effects.sqlite3'
BINDING_NAME = 'model-effects.json'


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
    def __init__(self, workspace):
        self.workspace = workspace
        self.path = workspace.path(DB_NAME)
        self._seal = object()
        self.binding_digest = proposal_digest(proposal_bytes(workspace.binding))
        binding = decode(read_bounded(workspace.path(BINDING_NAME), 16384))
        if (set(binding) != {'schema_version', 'store_id', 'binding_digest', 'file_identity'}
                or binding['schema_version'] != 1 or binding['binding_digest'] != self.binding_digest
                or binding['file_identity'] != file_identity(self.path)):
            raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
        self.store_id = identity(binding['store_id'])
        with self._open() as con:
            self._metadata(con)

    def _checkpoint(self, stage):
        """Trusted test crash/barrier seam; never selected by persisted input."""

    @classmethod
    def initialize(cls, workspace, budget):
        budget = ModelBudgetV1.model_validate(budget)
        with workspace.locked():
            path = workspace.path(DB_NAME)
            sidecar = workspace.path(BINDING_NAME)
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
                metadata = dict(schema_version=1, family='model-effect-v1', store_id=store_id,
                    binding_digest=binding_digest, budget=budget.model_dump(mode='json'),
                    domain='synthetic_http_qualification', operational_authorized=False)
                con.execute('INSERT INTO metadata VALUES(1,?)', (proposal_bytes(metadata),))
                con.execute('INSERT INTO control VALUES(1,?)', (now(),))
                con.execute(f'PRAGMA application_id={APPLICATION_ID}')
                con.execute('PRAGMA user_version=1')
                con.execute('COMMIT')
            # An incomplete initialization is an orphan requiring explicit investigation;
            # it is never reset or silently given a fresh spending balance.
            write_export(sidecar, proposal_bytes(dict(schema_version=1, store_id=store_id,
                binding_digest=binding_digest, file_identity=file_identity(path))))
        return cls(workspace)

    @contextmanager
    def _open(self, write=False):
        path = checked_path(self.path)
        if path.stat().st_size > 64 * 1024 * 1024:
            raise GenerationError('MODEL_LEDGER_LIMIT')
        con = None
        try:
            # Verify identity on every open, including independently invoked cancellation.
            binding = decode(read_bounded(self.workspace.path(BINDING_NAME), 16384))
            if (binding.get('store_id') != self.store_id
                    or binding.get('binding_digest') != self.binding_digest
                    or binding.get('file_identity') != file_identity(path)):
                raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
            con = sqlite3.connect(path.as_uri() + ('?mode=rw' if write else '?mode=ro'),
                                  uri=True, isolation_level=None, timeout=5)
            if (con.execute('PRAGMA application_id').fetchone()[0] != APPLICATION_ID
                    or con.execute('PRAGMA user_version').fetchone()[0] != 1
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
                'model-effect-v1', self.store_id, self.binding_digest, 'synthetic_http_qualification', False):
            raise GenerationError('MODEL_STORE_IDENTITY_MISMATCH')
        return ModelBudgetV1.model_validate(data['budget'])

    def operator_context(self):
        return ModelOperator(self.store_id, self.binding_digest, self._seal)

    def _operator(self, context: ModelOperator) -> None:
        if (type(context) is not ModelOperator or context.seal is not self._seal
                or context.store_id != self.store_id or context.binding_digest != self.binding_digest):
            raise GenerationError('MODEL_OPERATOR_REQUIRED')

    @staticmethod
    def _request(con, request_id):
        row = con.execute('SELECT content FROM requests WHERE request_id=?', (identity(request_id),)).fetchone()
        if row is None:
            raise GenerationError('MODEL_REQUEST_REQUIRED')
        request = ModelRequestV1.model_validate(decode(row[0]))
        if request.request_id != request_id:
            raise GenerationError('MODEL_REQUEST_IDENTITY_MISMATCH')
        return request

    @staticmethod
    def _state(con, request_id):
        row = con.execute('SELECT content FROM states WHERE request_id=?', (request_id,)).fetchone()
        return ModelStateV1.model_validate(decode(row[0])) if row else None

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
                    if operation not in ('cancel', 'revoke', 'recover', 'receipt', 'settle'):
                        raise GenerationError('MODEL_CLOCK_UNSAFE')
                    # Stopping/reconciling existing work must remain possible on an
                    # unsafe wall clock. It never grants another launch or fresh budget.
                    stamp = last_at
                count = con.execute('SELECT count(*) FROM events').fetchone()[0]
                if count >= 4096:
                    raise GenerationError('MODEL_LEDGER_LIMIT')
                # A denial is audited but partial mutations never survive it.
                con.execute('SAVEPOINT mutation')
                try:
                    result, kind = mutate(con, budget, stamp)
                except (GenerationError, LifecycleError) as error:
                    con.execute('ROLLBACK TO mutation')
                    result, kind = dict(code=error.code, request_id=request_id), 'admission_denied'
                con.execute('RELEASE mutation')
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
        wire = GroqProposalAdapter(policy).prepare('scenarios', baseline)
        wire_digest = self.workspace._put_bytes(wire)
        request = ModelRequestV1(schema_version=1, request_id=request_id, run_id=request_id,
            binding_digest=self.binding_digest, baseline_digest=baseline.digest,
            baseline_approval_sequence=token, prior_plan_input_digest=cursor.plan_input_digest,
            policy=policy, wire_digest=wire_digest,
            disclosure_digest=proposal_digest(proposal_bytes(dict(wire_digest=wire_digest, policy=policy.model_dump(mode='json')))),
            reservation=UsageV1(model_calls=1, input_tokens=policy.max_input_tokens,
                output_tokens=policy.max_output_tokens, runtime_ms=policy.deadline_seconds*1000,
                cost_microunits=policy.max_cost_microusd))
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

    def grant(self, request_id: str, grant_id: str, expires_at: str, disclosure_digest: str,
              command_id: str, context: ModelOperator) -> dict:
        grant_id = identity(grant_id)
        def mutate(con, budget, stamp):
            request = self._request(con, request_id)
            self._parent(request)
            grant = ModelGrantV1(schema_version=1, grant_id=grant_id, request_id=request_id,
                request_digest=proposal_digest(proposal_bytes(request)), disclosure_digest=disclosure_digest,
                expires_at=expires_at, domain='synthetic_http_qualification')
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
        grant = ModelGrantV1.model_validate(decode(row[0]))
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

    @staticmethod
    def _budget_states(con, budget):
        states = [ModelStateV1.model_validate(decode(row[0])) for row in con.execute('SELECT content FROM states')]
        total = sum_usage(vector for state in states for vector in (state.consumed, state.held))
        if (any(state.code == 'MODEL_COST_OVERRUN' or state.consumed.cost_microunits >
                ModelEffects._request(con, state.request_id).reservation.cost_microunits for state in states)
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
            state = ModelStateV1(schema_version=1, request_id=request_id, owner_epoch=0,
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
            return dict(code='OK', request_id=request_id), 'usage_settled'
        return self._ok(self._command(command_id, 'settle', request_id,
            dict(synthetic_cost_evidence=receipt_digest), context, mutate)[0])

    def _receipt(self, request_id, epoch, observation, context):
        def mutate(con, budget, stamp):
            state = self._state(con, request_id)
            if state is None or state.owner_epoch != epoch or state.status != 'launch_committed':
                raise GenerationError('MODEL_STALE_OWNER')
            con.execute('INSERT INTO receipts VALUES(?,?,?,?)',
                (request_id, observation.body, observation.code, observation.elapsed_ms))
            self._save(con, state.model_copy(update=dict(status='received', code=observation.code)))
            return dict(code='OK', request_id=request_id), 'response_persisted'
        self._ok(self._command(str(uuid5(UUID(request_id), 'receipt')), 'receipt', request_id,
            dict(owner_epoch=epoch, digest=proposal_digest(observation.body) if observation.body is not None else None,
                 code=observation.code, elapsed=observation.elapsed_ms), context, mutate)[0])
        self._checkpoint('response_persisted')

    def _finish(self, request_id, context):
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            receipt = con.execute('SELECT body,code,elapsed FROM receipts WHERE request_id=?', (request_id,)).fetchone()
        if state is None or state.status != 'received' or receipt is None:
            return
        body, code, elapsed = receipt
        candidate = None
        usage = None
        provider_id = None
        status = 'uncertain' if body is None else 'failed'
        try:
            if body is not None:
                baseline = self._parent(request)
                adapter = GroqProposalAdapter(request.policy)
                value, usage, provider_id = adapter.response(body)
                candidate = self.workspace._put_bytes(adapter.candidate('scenarios', value, baseline))
                code, status = 'PROPOSAL_REQUIRES_HUMAN_REVIEW', 'candidate'
        except GenerationError as error:
            usage = getattr(error, 'usage', usage)
            code = error.code
        known = dict(model_calls=1, runtime_ms=min(elapsed, request.reservation.runtime_ms))
        if usage:
            for source, target in (('input_tokens', 'input_tokens'), ('output_tokens', 'output_tokens')):
                if getattr(usage, source) is not None:
                    known[target] = getattr(usage, source)
        consumed = UsageV1(**known)
        held = UsageV1(**{k: max(0, getattr(request.reservation, k)-getattr(consumed, k))
            if k == 'cost_microunits' or k not in known else 0 for k in UsageV1.model_fields})
        details = dict(provenance='synthetic_http_claim' if usage else 'unknown',
            input_tokens=usage.input_tokens if usage else None, output_tokens=usage.output_tokens if usage else None,
            total_tokens=usage.total_tokens if usage else None,
            estimated_cost_microusd=usage.estimated_cost_microusd if usage else None,
            billed_cost_microusd=None, provider_request_id=provider_id,
            response_digest=proposal_digest(body) if body is not None else None)
        def mutate(con, budget, stamp):
            current = self._state(con, request_id)
            if current.owner_epoch != state.owner_epoch or current.status != 'received':
                raise GenerationError('MODEL_STALE_OWNER')
            revoked = con.execute('SELECT revoked FROM grants WHERE request_id=?', (request_id,)).fetchone()[0]
            stopped = current.cancelled or bool(revoked)
            self._save(con, current.model_copy(update=dict(status='cancelled' if stopped else status,
                consumed=consumed, held=held, code='MODEL_CANCEL_REQUESTED' if stopped else code,
                candidate_digest=None if stopped else candidate, usage=details)))
            return dict(code='OK', request_id=request_id), 'usage_settled'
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
                observation = GroqOneShotTransport().simulate(request.policy, wire, transport)
                self._receipt(request_id, result['owner_epoch'], observation, context)
                self._finish(request_id, context)
        return self.inspect(request_id)

    def register(self, cursor, request_id):
        cursor = self.workspace.check_cursor(cursor)
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            revoked = con.execute('SELECT revoked FROM grants WHERE request_id=?', (request_id,)).fetchone()
        if state is None or state.status != 'candidate' or state.cancelled or not revoked or revoked[0]:
            return cursor
        self._parent(request)
        if cursor.baseline_digest != request.baseline_digest:
            raise GenerationError('MODEL_BASELINE_AUTHORITY_CHANGED')
        if cursor.plan_input_digest not in (request.prior_plan_input_digest, state.candidate_digest):
            raise GenerationError('AI_SELECTION_CHANGED')
        updated = self.workspace.submit_plan(cursor, self.workspace.get(state.candidate_digest))
        self._checkpoint('candidate_registered')
        return updated

    def inspect(self, request_id: str) -> dict:
        with self._open() as con:
            request = self._request(con, request_id)
            state = self._state(con, request_id)
            grant = con.execute('SELECT content,revoked FROM grants WHERE request_id=?', (request_id,)).fetchone()
            events = [decode(r[0]) for r in con.execute('SELECT content FROM events ORDER BY sequence')]
            budget = self._metadata(con)
        return dict(family='model-effect-v1', domain='synthetic_http_qualification', store_id=self.store_id,
            request=request.model_dump(mode='json'), grant=decode(grant[0]) if grant else None,
            revoked=bool(grant[1]) if grant else False, state=state.model_dump(mode='json') if state else None,
            project_budget=budget.model_dump(mode='json'), events=events,
            live_dispatch='disabled', live_blockers=['LIVE_OPERATION_NOT_AUTHORIZED', 'INDEPENDENT_REVIEW_REQUIRED',
                'PROVIDER_DEPLOYMENT_UNQUALIFIED', 'DATA_DISCLOSURE_NOT_AUTHORIZED', 'LIVE_BUDGET_NOT_AUTHORIZED'],
            execution='disabled', billed_cost='unknown', prepared_wire=decode(self.workspace.get(request.wire_digest)))
