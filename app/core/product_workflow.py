"""Fixed local LangGraph journey over existing services; no model/tool dispatcher."""
from __future__ import annotations

from contextlib import contextmanager
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langsmith.run_helpers import tracing_context

from app.core.baseline_files import read_bounded
from app.core import package_review_service as reviews
from app.core.product_workspace import ProductWorkspace
from app.plan_contracts import canonical_plan_bytes
from app.product_contracts import ProductCursorV1, ProductError


class ProductState(TypedDict):
    cursor: dict


def build_graph(workspace: ProductWorkspace) -> StateGraph:
    def checked(state: ProductState) -> ProductCursorV1:
        return workspace.check_cursor(state['cursor'])

    def intake(state: ProductState) -> dict:
        cursor = checked(state)
        snapshot = workspace.snapshot(cursor.baseline_digest)
        workspace.baseline.store_snapshot(snapshot)  # Exact bytes, idempotent.
        observation = workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest)
        if observation.project != workspace.binding.project:
            raise ProductError('PROJECT_MISMATCH')
        return {}

    def apply_review(state: ProductState) -> dict:
        cursor = checked(state)
        workspace.apply_request(cursor)  # Stable request persisted before graph input.
        return {'cursor': cursor.model_copy(update={'pending_request_id': None}).model_dump(mode='json')}

    def baseline_gate(state: ProductState) -> dict:
        cursor = checked(state)
        review = workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest).review
        if review.status != 'approved' or review.active_digest != cursor.baseline_digest:
            # A resume value is only a wake-up. It never becomes review input.
            interrupt({'stage': 'baseline_review_required', 'subject_digest': cursor.baseline_digest})
        return {}

    def baseline_route(state: ProductState) -> str:
        cursor = checked(state)
        review = workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest).review
        return 'proposal' if review.status == 'approved' and review.active_digest == cursor.baseline_digest else 'baseline_gate'

    def proposal(state: ProductState) -> dict:
        cursor = checked(state)
        plan = workspace.plan(cursor)
        if plan is None:
            interrupt({'stage': 'scenarios_required', 'baseline_digest': cursor.baseline_digest})
        else:
            reviews.register_plan(workspace.reviews, workspace.baseline, canonical_plan_bytes(plan))
        return {}

    def proposal_route(state: ProductState) -> str:
        return 'plan_gate' if checked(state).plan_input_digest else 'proposal'

    def plan_gate(state: ProductState) -> dict:
        cursor = checked(state)
        status = workspace.observe(cursor)
        if status['stage'] != 'plan_reviewed':
            interrupt({'stage': status['stage'], 'blockers': status['blockers']})
        return {}

    def plan_route(state: ProductState) -> str:
        return 'handoff' if workspace.observe(checked(state))['stage'] == 'plan_reviewed' else 'plan_gate'

    def handoff(state: ProductState) -> dict:
        # Handoff is a fresh observation only. No generation/execution side effect.
        workspace.observe(checked(state))
        return {}

    graph = StateGraph(ProductState)
    for name, node in (('intake', intake), ('apply_review', apply_review), ('baseline_gate', baseline_gate),
                       ('proposal', proposal), ('plan_gate', plan_gate), ('handoff', handoff)):
        graph.add_node(name, node)
    graph.add_edge(START, 'intake')
    graph.add_edge('intake', 'apply_review')
    graph.add_edge('apply_review', 'baseline_gate')
    graph.add_conditional_edges('baseline_gate', baseline_route)
    graph.add_conditional_edges('proposal', proposal_route)
    graph.add_conditional_edges('plan_gate', plan_route)
    graph.add_edge('handoff', END)
    return graph


class ProductWorkflow:
    def __init__(self, workspace: ProductWorkspace):
        self.workspace = workspace
        self.config = {'configurable': {'thread_id': workspace.binding.thread_id}, 'callbacks': []}

    @contextmanager
    def session(self):
        if self.config != {'configurable': {'thread_id': self.workspace.binding.thread_id}, 'callbacks': []}:
            raise ProductError('THREAD_IDENTITY_MISMATCH')
        # Local checkpoints are the only telemetry in this scope. Ambient LangSmith
        # environment settings must not export workflow data. Do not mutate env vars.
        with self.workspace.locked(), tracing_context(enabled=False, parent=False):
            with SqliteSaver.from_conn_string(str(self.workspace.path('checkpoints.sqlite3'))) as saver:
                # Stock public saver API; no assumptions about checkpoint table SQL.
                yield build_graph(self.workspace).compile(checkpointer=saver), saver

    def _cursor(self, graph) -> ProductCursorV1 | None:
        state = graph.get_state(self.config)
        return self.workspace.check_cursor(state.values['cursor']) if state.values else None

    def import_requirements(self, source: str, draft: str) -> dict:
        source_raw, draft_raw = read_bounded(source), read_bounded(draft)
        with self.session() as (graph, _):
            cursor = self.workspace.import_cursor(source_raw, draft_raw, self._cursor(graph))
            graph.invoke({'cursor': cursor.model_dump(mode='json')}, self.config)
            return self.workspace.observe(self._cursor(graph))

    def submit_scenarios(self, path: str) -> dict:
        raw = read_bounded(path)
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            review = self.workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest).review
            if review.status != 'approved' or review.active_digest != cursor.baseline_digest:
                raise ProductError('BASELINE_NOT_ACTIVE')
            updated = self.workspace.submit_plan(cursor, raw)
            graph.invoke({'cursor': updated.model_dump(mode='json')}, self.config)
            return self.workspace.observe(self._cursor(graph))

    def review(self, kind: str, command: dict) -> dict:
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            updated = self.workspace.request(cursor, kind, command)
            graph.invoke({'cursor': updated.model_dump(mode='json')}, self.config)
            return self.workspace.observe(self._cursor(graph))

    def resume(self) -> dict:
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is not None:
                state = graph.get_state(self.config)
                if state.next:
                    # Failed effect nodes replay with the original persisted command;
                    # interrupted gates receive an inert wake-up, never a decision.
                    interrupted = any(task.interrupts for task in state.tasks)
                    graph.invoke(Command(resume='refresh') if interrupted else None, self.config)
            return self.workspace.observe(self._cursor(graph))

    def status(self, *, inspect: bool = False) -> dict:
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            status = self.workspace.observe(cursor)
            checkpoint = graph.get_state(self.config)
            status['checkpoint_pending_nodes'] = list(checkpoint.next)
            status['checkpoint_state'] = ('recovery_required' if any(task.error for task in checkpoint.tasks)
                else 'waiting' if checkpoint.next else 'complete' if cursor else 'not_started')
            status['checkpoint_blockers'] = ['CHECKPOINT_TASK_FAILED'] if status['checkpoint_state'] == 'recovery_required' else []
            status['pending_request_id'] = cursor.pending_request_id if cursor else None
            if inspect and cursor:
                status['source'] = self.workspace.get(cursor.source_digest).decode('utf-8-sig')
                status['baseline'] = self.workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest).snapshot.model_dump(mode='json')
                plan = self.workspace.plan(cursor)
                status['plan'] = plan.model_dump(mode='json') if plan else None
                status['baseline_history'] = self.workspace.baseline.history(cursor.project_id).model_dump(mode='json')
                status['plan_history'] = self.workspace.reviews.inspect_history().model_dump(mode='json')
            return status

    def list_checkpoints(self) -> dict:
        with self.session() as (_, saver):
            return {'thread_id': self.workspace.binding.thread_id, 'checkpoints': [
                {'checkpoint_id': item.config['configurable']['checkpoint_id'], 'metadata': item.metadata}
                for item in saver.list(self.config, limit=100)]}
