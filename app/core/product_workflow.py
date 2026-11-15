"""Fixed local LangGraph journey over existing services; no model/tool dispatcher."""
from __future__ import annotations

from contextlib import contextmanager
from typing import TypedDict, NotRequired

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from langsmith.run_helpers import tracing_context

from app.core.baseline_files import read_bounded
from app.core import package_review_service as reviews
from app.core.product_workspace import ProductWorkspace
from app.core.product_proposals import ProductProposals
from app.core.generation_proposal import LIVE_BLOCKERS, MAX_PROVIDER_RESPONSE
from app.plan_contracts import canonical_plan_bytes
from app.artifact_contracts import decode_payload
from app.selected_artifact_contracts import canonical_package_bytes as canonical_artifact_bytes
from app.product_contracts import ProductCursorV1, ProductError


class ProductState(TypedDict):
    cursor: dict
    ai_request_id: NotRequired[str | None]
    last_proposal_id: NotRequired[str | None]
    model_effect_id: NotRequired[str | None]
    last_model_effect_id: NotRequired[str | None]
    operational_model_effect_id: NotRequired[str | None]
    last_operational_model_effect_id: NotRequired[str | None]
    last_domain_proposal_digest: NotRequired[str | None]
    last_native_route_digest: NotRequired[str | None]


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

    def ai_proposal(state: ProductState) -> dict:
        cursor = checked(state)
        if state.get('model_effect_id'):
            from app.core.model_effects import ModelEffects
            cursor = ModelEffects(workspace).register(cursor, state['model_effect_id'])
        if state.get('operational_model_effect_id'):
            from app.core.model_effects import OperationalModelEffects
            cursor = OperationalModelEffects(workspace).register(cursor, state['operational_model_effect_id'])
        request_id = state.get('ai_request_id')
        if request_id:
            cursor = ProductProposals(workspace).apply(cursor, request_id)
        return {'cursor': cursor.model_dump(mode='json'), 'ai_request_id': None, 'model_effect_id': None,
                'operational_model_effect_id': None}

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
        if not status.get('plan_review', {}).get('plan_review_effective', False):
            interrupt({'stage': status['stage'], 'blockers': status['blockers']})
        return {}

    def plan_route(state: ProductState) -> str:
        return 'handoff' if workspace.observe(checked(state)).get('plan_review', {}).get('plan_review_effective', False) else 'plan_gate'

    def handoff(state: ProductState) -> dict:
        # Handoff is a fresh observation only. No generation/execution side effect.
        workspace.observe(checked(state))
        return {}

    def handoff_route(state: ProductState) -> str:
        return 'package_intake' if workspace.package(checked(state)) else END

    def package_intake(state: ProductState) -> dict:
        cursor = checked(state)
        package = workspace.package(cursor)
        if package is None:
            raise ProductError('PACKAGE_REQUIRED')
        reviews.register_package(workspace.reviews, workspace.baseline, canonical_artifact_bytes(package))
        return {}

    def package_gate(state: ProductState) -> dict:
        status = workspace.observe(checked(state))
        if not status.get('package_review', {}).get('package_review_effective', False):
            interrupt({'stage': status['stage'], 'blockers': status['blockers']})
        return {}

    def package_route(state: ProductState) -> str:
        return END if workspace.observe(checked(state)).get('package_review', {}).get('package_review_effective', False) else 'package_gate'

    graph = StateGraph(ProductState)
    for name, node in (('intake', intake), ('apply_review', apply_review), ('baseline_gate', baseline_gate),
                       ('proposal', proposal), ('plan_gate', plan_gate), ('handoff', handoff),
                       ('package_intake', package_intake), ('package_gate', package_gate), ('ai_proposal', ai_proposal)):
        graph.add_node(name, node)
    graph.add_edge(START, 'intake')
    graph.add_edge('intake', 'apply_review')
    graph.add_edge('apply_review', 'ai_proposal')
    graph.add_edge('ai_proposal', 'baseline_gate')
    graph.add_conditional_edges('baseline_gate', baseline_route)
    graph.add_conditional_edges('proposal', proposal_route)
    graph.add_conditional_edges('plan_gate', plan_route)
    graph.add_conditional_edges('handoff', handoff_route)
    graph.add_edge('package_intake', 'package_gate')
    graph.add_conditional_edges('package_gate', package_route)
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

    def prepare_model_effect(self, policy_path: str, request_id: str, command_id: str,
                             *, operational: bool = False) -> dict:
        from app.core.model_effects import ModelEffects, OperationalModelEffects
        from app.core.generation_proposal import decode_provider_json
        policy = decode_provider_json(read_bounded(policy_path, 16384))
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            service = (OperationalModelEffects if operational else ModelEffects)(self.workspace)
            service.prepare(cursor, policy, request_id, command_id, service.operator_context())
            return service.inspect(request_id)

    def simulate_model_effect(self, request_id: str, response_path: str, *, operational: bool = False) -> dict:
        """Explicit fake HTTP response, never a provider/key or live fallback."""
        import httpx
        from app.core.model_effects import ModelEffects, OperationalModelEffects
        raw = read_bounded(response_path, 65536 if operational else MAX_PROVIDER_RESPONSE)
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            state = graph.get_state(self.config)
            if (cursor.pending_request_id or state.values.get('ai_request_id') or state.values.get('model_effect_id')
                    or state.values.get('operational_model_effect_id')):
                raise ProductError('AI_REQUEST_RECOVERY_REQUIRED')
            service = (OperationalModelEffects if operational else ModelEffects)(self.workspace)
            service.simulate(request_id, httpx.MockTransport(lambda request: httpx.Response(200, content=raw)),
                             service.operator_context())
            key = 'operational_model_effect_id' if operational else 'model_effect_id'
            graph.invoke({'cursor': cursor.model_dump(mode='json'), 'ai_request_id': None,
                key: request_id, 'last_'+key: request_id}, self.config)
            return {**self.workspace.observe(self._cursor(graph)), 'model_effect': service.inspect(request_id)}

    def prepare_routed_scenarios(self, policy_path, route_id):
        from app.core.model_routing import RoutedModelEffects
        from app.core.generation_proposal import decode_provider_json
        policy=decode_provider_json(read_bounded(policy_path,65536))
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            service=RoutedModelEffects(self.workspace)
            return service.prepare_route(cursor,policy,route_id,service.operator_context())

    def prepare_scenario_context(self, request_path, *, policy_path=None, route_id=None, grounding_path=None, rules_path=None):
        from app.core.task_context import TaskContextService
        from app.task_context_contracts import parse_context_request
        from app.core.context_engineering import assemble_context,manifest_digest
        from app.core.generation_proposal import decode_provider_json
        request=parse_context_request(decode_provider_json(read_bounded(request_path),1048576))
        if request.task_type!='scenario_generation':raise ProductError('SCENARIO_TASK_REQUIRED')
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            if (request.subject.project_id,request.baseline_digest)!=(cursor.project_id,cursor.baseline_digest):
                raise ProductError('CONTEXT_PARENT_MISMATCH')
            documents=TaskContextService(self.workspace).documents(request)
            if policy_path is None:
                manifest=assemble_context(self.workspace.baseline,request,documents,workspace=self.workspace)
                return dict(manifest=manifest.model_dump(mode='json'),manifest_digest=manifest_digest(manifest))
            from app.core.model_routing import RoutedModelEffects
            service=RoutedModelEffects(self.workspace)
            return service.prepare_context_route(cursor,decode_provider_json(read_bounded(policy_path,65536)),route_id,request,documents,
                service.operator_context(),intent_grounding=decode_provider_json(read_bounded(grounding_path)) if grounding_path else None,
                evaluation_rules=decode_provider_json(read_bounded(rules_path)) if rules_path else None)

    def simulate_routed_scenarios(self, route_id, fixture_path):
        from app.core.model_routing import RoutedModelEffects
        from app.core.routing_fixtures import fixtures
        transports,availability=fixtures(read_bounded(fixture_path,262144))
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            values=graph.get_state(self.config).values
            if cursor.pending_request_id or any(values.get(k) for k in ('ai_request_id','model_effect_id','operational_model_effect_id')):
                raise ProductError('AI_REQUEST_RECOVERY_REQUIRED')
        service=RoutedModelEffects(self.workspace)
        if service.route(route_id)['policy']['capabilities']['task']!='scenarios':raise ProductError('SCENARIO_TASK_REQUIRED')
        result=service.run_route(route_id,transports,availability,service.operator_context())
        selected=result['result']['candidate_request_id']
        if selected:
            with self.session() as (graph,_):
                # Recheck the current selection after the separately locked effect.
                cursor=self._cursor(graph)
                graph.invoke(dict(cursor=cursor.model_dump(mode='json'),ai_request_id=None,
                    operational_model_effect_id=selected,last_operational_model_effect_id=selected),self.config)
                status=self.workspace.observe(self._cursor(graph))
        else:status=self.status()
        return {**status,'routing':result}

    def prepare_domain_proposal(self,request_path,*,policy_path=None,route_id=None):
        from app.core.domain_understanding import DomainUnderstanding
        from app.core.generation_proposal import decode_provider_json
        from app.task_context_contracts import parse_context_request
        from app.core.model_routing import RoutedModelEffects
        request=parse_context_request(decode_provider_json(read_bounded(request_path),1048576))
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None or (cursor.project_id,cursor.baseline_digest)!=(request.subject.project_id,request.baseline_digest):raise ProductError('CONTEXT_PARENT_MISMATCH')
            domain=DomainUnderstanding(self.workspace);result=domain.prepare(request)
            graph.update_state(self.config,dict(last_domain_proposal_digest=result['proposal_digest']))
            if policy_path:
                policy=decode_provider_json(read_bounded(policy_path),1048576)
                effects=RoutedModelEffects(self.workspace)
                result['routing']=effects.prepare_context_route(cursor,policy,route_id,request,
                    domain.tasks.documents(request),effects.operator_context())
            return result

    def simulate_domain_route(self,route_id,fixture_path):
        from app.core.model_routing import RoutedModelEffects
        from app.core.routing_fixtures import fixtures
        service=RoutedModelEffects(self.workspace)
        if service.route(route_id)['policy']['capabilities']['task']!='domain_analysis':raise ProductError('DOMAIN_TASK_REQUIRED')
        transports,availability=fixtures(read_bounded(fixture_path,262144))
        result=service.run_route(route_id,transports,availability,service.operator_context())
        selected=result['result']['candidate_request_id']
        if selected:
            with self.session() as (graph,_):
                graph.update_state(self.config,dict(last_domain_proposal_digest=service.inspect(selected)['state']['candidate_digest']))
        return dict(stage='domain_review_required' if selected else 'domain_evidence_required',routing=result,approval_issued=False,execution_authorized=False)

    def prepare_native_scenario(self, policy_path, pins_path, request_id, command_id, grounding_path=None):
        from app.core.model_effects import OperationalModelEffects, decode
        policy=decode(read_bounded(policy_path,16384));pins=decode(read_bounded(pins_path,16384))
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            service=OperationalModelEffects(self.workspace)
            grounding=decode(read_bounded(grounding_path)) if grounding_path is not None else None
            service.prepare_native(cursor,policy,pins,request_id,command_id,service.operator_context(),grounding=grounding)
            return service.inspect(request_id)

    def prepare_native_domain(self,request_path,policy_path,pins_path,request_id,command_id):
        from app.core.model_effects import OperationalModelEffects,decode
        from app.core.domain_understanding import DomainUnderstanding
        from app.core.context_engineering import assemble_context
        from app.task_context_contracts import parse_context_request
        request=parse_context_request(decode(read_bounded(request_path)))
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            domain=DomainUnderstanding(self.workspace)
            manifest=assemble_context(self.workspace.baseline,request,domain.tasks.documents(request),workspace=self.workspace)
            domain.policy(manifest,domain.evidence(manifest))
            service=OperationalModelEffects(self.workspace)
            service.prepare_native(cursor,decode(read_bounded(policy_path)),decode(read_bounded(pins_path)),request_id,command_id,
                service.operator_context(),domain_manifest=manifest)
            return service.inspect(request_id)

    def run_native_route(self,request_path,task,*,preference=None,quality_alternative=False,rules_path=None,grounding_path=None):
        from app.core.native_routing import NativeRoutedEffects,decode
        from app.core.provider_credentials import RuntimeCredentials
        from app.task_context_contracts import parse_context_request
        request=parse_context_request(decode(read_bounded(request_path)))
        rules=decode(read_bounded(rules_path)) if rules_path else None
        grounding=decode(read_bounded(grounding_path)) if grounding_path else None
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            service=NativeRoutedEffects(self.workspace);credentials=RuntimeCredentials();availability={}
            # Historical route inspection/replay must never read credentials or
            # count tokens. The service returns only existing durable outcomes.
            with service._open() as con:replay=any(r['route']['task_id']==request.task_id for r in service._record(con,'native_route'))
            if not replay:
                for profile in service.registry.deployments:
                    try:credentials.resolve(profile.provider_id,profile.credential_source);availability[profile.deployment_id]=True
                    except ProductError:availability[profile.deployment_id]=False
            result=service.run_task(cursor,request,task,service.operator_context(),credential_availability=availability,
                preference=preference,quality_alternative=quality_alternative,rules=rules,count_remote=True,intent_grounding=grounding)
            graph.update_state(self.config,dict(last_native_route_digest=result['route_digest']))
            return dict(stage='native_advisory_review_required',routing=result,approval_issued=False,execution_authorized=False)

    def register_native_scenarios(self,request_id):
        from app.core.native_routing import NativeRoutedEffects
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            updated=NativeRoutedEffects(self.workspace).register(cursor,request_id)
            graph.invoke(dict(cursor=updated.model_dump(mode='json'),ai_request_id=None),self.config)
            return dict(self.workspace.observe(self._cursor(graph)),model_request_id=request_id,
                approval_issued=False,execution_authorized=False)

    def continue_native_rejection(self,request_id):
        from app.core.native_routing import NativeRoutedEffects
        with self.session() as (graph,_):
            service=NativeRoutedEffects(self.workspace)
            result=service.continue_rejected_attempt(request_id,service.operator_context())
            graph.update_state(self.config,dict(last_native_route_digest=result['route_digest']))
            return result

    def prepare_domain_trial(self,request_path,policy_path,output,pins_path=None):
        from app.core.domain_trial import prepare_trial_packet
        from app.core.model_effects import decode
        from app.task_context_contracts import parse_context_request
        request=parse_context_request(decode(read_bounded(request_path)));policy=decode(read_bounded(policy_path))
        pins=decode(read_bounded(pins_path)) if pins_path else None
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            return prepare_trial_packet(self.workspace,cursor,request,policy,output,pins)

    def native_domain(self,request_id,response_path=None):
        import httpx
        from app.core.model_effects import OperationalModelEffects
        from app.core.groq_proposal_transport import FixtureSecretResolver
        with self.session() as (graph,_):
            service=OperationalModelEffects(self.workspace);context=service.operator_context()
            if service.inspect(request_id)['request'].get('task_profile')!='domain_analysis_v1':raise ProductError('DOMAIN_TASK_REQUIRED')
            if response_path is None:result=service.send(request_id,context)
            else:
                raw=read_bounded(response_path,65536)
                result=service.simulate_native(request_id,httpx.MockTransport(lambda _:httpx.Response(200,content=raw)),
                    FixtureSecretResolver('ATS_NATIVE_DOMAIN_FIXTURE_ONLY'),context)
            candidate=result['state'].get('candidate_digest') if result['state'] else None
            if candidate:graph.update_state(self.config,dict(last_domain_proposal_digest=candidate))
            return dict(stage='domain_review_required' if candidate else 'domain_evidence_required',model_effect=result,approval_issued=False,execution_authorized=False)

    def simulate_native_scenario(self, request_id, response_path):
        return self._native_scenario(request_id,read_bounded(response_path,65536))

    def send_native_scenario(self, request_id):
        """Separate future explicit operator action, never a graph resume effect."""
        return self._native_scenario(request_id,None)

    def _native_scenario(self, request_id, fake_response):
        import httpx
        from app.core.model_effects import OperationalModelEffects
        from app.core.groq_proposal_transport import FixtureSecretResolver
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            values=graph.get_state(self.config).values
            if (cursor.pending_request_id or values.get('ai_request_id') or values.get('model_effect_id')
                    or values.get('operational_model_effect_id')):
                raise ProductError('AI_REQUEST_RECOVERY_REQUIRED')
            service=OperationalModelEffects(self.workspace);context=service.operator_context()
            if service.inspect(request_id)['request'].get('task_profile')=='domain_analysis_v1':raise ProductError('SCENARIO_TASK_REQUIRED')
            if fake_response is None:
                service.send(request_id,context)
            else:
                service.simulate_native(request_id,httpx.MockTransport(lambda _:httpx.Response(200,content=fake_response)),
                    FixtureSecretResolver('ATS_FIXTURE_CREDENTIAL_ONLY_2026'),context)
            graph.invoke(dict(cursor=cursor.model_dump(mode='json'),ai_request_id=None,
                operational_model_effect_id=request_id,last_operational_model_effect_id=request_id),self.config)
            return {**self.workspace.observe(self._cursor(graph)),'model_effect':service.inspect(request_id)}

    def import_requirements(self, source: str, draft: str) -> dict:
        source_raw, draft_raw = read_bounded(source), read_bounded(draft)
        with self.session() as (graph, _):
            cursor = self.workspace.import_cursor(source_raw, draft_raw, self._cursor(graph))
            graph.invoke({'cursor': cursor.model_dump(mode='json'), 'ai_request_id': None}, self.config)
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
            graph.invoke({'cursor': updated.model_dump(mode='json'), 'ai_request_id': None}, self.config)
            return self.workspace.observe(self._cursor(graph))

    def review_fixture_discovery(self, onboarding_path, scope_path, expected_digest, review_id):
        from app.core.scoped_discovery import review_fixture
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None: raise ProductError('REQUIREMENTS_REQUIRED')
            return review_fixture(self.workspace, cursor, read_bounded(onboarding_path),
                read_bounded(scope_path), expected_digest, review_id)

    def review_application_api(self,onboarding_path,scope_path,source_path,receipt_path,expected_digest,review_id):
        from app.core.application_api_discovery import review_application_api
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None: raise ProductError('REQUIREMENTS_REQUIRED')
            return review_application_api(self.workspace,cursor,read_bounded(onboarding_path),read_bounded(scope_path),
                read_bounded(source_path),read_bounded(receipt_path),expected_digest,review_id)

    def prepare_application_api(self,source_path,receipt_path):
        from app.core.application_api_discovery import prepare_view
        from app.baseline_contracts import parse_json
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None: raise ProductError('REQUIREMENTS_REQUIRED')
            current=self.workspace.baseline.inspect(cursor.project_id,cursor.baseline_digest)
            if current.review.status!='approved' or current.review.active_digest!=cursor.baseline_digest:
                raise ProductError('BASELINE_NOT_ACTIVE')
            return prepare_view(parse_json(read_bounded(source_path)),parse_json(read_bounded(receipt_path)),current.snapshot)

    def discover_application_api(self,review_id,session_resolver):
        from app.core.application_api_discovery import discover_application_api
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None: raise ProductError('REQUIREMENTS_REQUIRED')
            return discover_application_api(self.workspace,cursor,review_id,session_resolver)

    def discover_fixture(self, review_id, session_resolver):
        from app.core.scoped_discovery import discover_fixture
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None: raise ProductError('REQUIREMENTS_REQUIRED')
            return discover_fixture(self.workspace, cursor, review_id, session_resolver)

    def inspect_application(self, onboarding_path: str) -> dict:
        from app.core.application_scope import inspect_application
        from app.baseline_contracts import parse_json
        value = parse_json(read_bounded(onboarding_path))
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            observation = self.workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest)
            active = observation.review.status == 'approved' and observation.review.active_digest == cursor.baseline_digest
            return inspect_application(value, observation.snapshot, baseline_active=active)

    def design_scenario_coverage(self, facts_path: str) -> dict:
        from app.core.scenario_coverage import plan_integer_coverage, operator_revision
        from app.core.generation_proposal import decode_provider_json, proposal_digest, proposal_bytes
        facts=decode_provider_json(read_bounded(facts_path))
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            observation=self.workspace.baseline.inspect(cursor.project_id,cursor.baseline_digest)
            if observation.review.status!='approved' or observation.review.active_digest!=cursor.baseline_digest:
                raise ProductError('BASELINE_NOT_ACTIVE')
            inventory=plan_integer_coverage(facts,observation.snapshot)
            candidate=operator_revision(inventory,observation.snapshot)
            return dict(provenance='operator_authored',model_generated=False,
                inventory=inventory.model_dump(mode='json'),operator_candidate=candidate.model_dump(mode='json'),
                inventory_digest=proposal_digest(proposal_bytes(inventory)))

    def register_scenario_coverage(self, inventory_path: str, mapping_path: str | None=None) -> dict:
        from app.core.generation_proposal import decode_provider_json
        inventory=decode_provider_json(read_bounded(inventory_path))
        mapping=decode_provider_json(read_bounded(mapping_path)) if mapping_path else None
        with self.session() as (graph,_):
            cursor=self._cursor(graph)
            if cursor is None:raise ProductError('REQUIREMENTS_REQUIRED')
            self.workspace.register_scenario_coverage(cursor,inventory,mapping)
            return self.workspace.observe(cursor)

    def review(self, kind: str, command: dict) -> dict:
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            updated = self.workspace.request(cursor, kind, command)
            graph.invoke({'cursor': updated.model_dump(mode='json'), 'ai_request_id': None}, self.config)
            return self.workspace.observe(self._cursor(graph))

    def propose_generation(self, path: str) -> dict:
        raw = read_bounded(path)
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            updated = self.workspace.submit_package(cursor, raw)
            graph.invoke({'cursor': updated.model_dump(mode='json'), 'ai_request_id': None}, self.config)
            return self.workspace.observe(self._cursor(graph))

    def compile_api_package(self, environment_path: str, output_path: str) -> dict:
        """Compile inert exact bytes only; registration and human review stay separate."""
        from app.core.baseline_files import write_export
        from app.core.selected_api_compiler import build_candidate
        from app.selected_artifact_contracts import canonical_package_bytes, selected_digest
        environment = read_bounded(environment_path, 16384)
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            plan = self.workspace.plan(cursor)
            if plan is None:
                raise ProductError('SCENARIO_PROPOSAL_REQUIRED')
            parent = reviews.assess_plan_review(self.workspace.reviews, self.workspace.baseline, plan.digest)
            if not parent.plan_review_effective:
                raise ProductError('PLAN_NOT_REVIEWED')
            candidate = build_candidate(plan, self.workspace.snapshot(cursor.baseline_digest), parent, environment)
            raw = canonical_package_bytes(candidate)
            write_export(output_path, raw)
            return dict(profile=candidate.profile, authorship=candidate.qualification.authorship,
                parent_plan_digest=plan.digest, candidate_digest=selected_digest(candidate.qualification, candidate.artifact),
                files=len(candidate.manifest.files), tests=len(candidate.manifest.tests),
                package_review='not_registered', execution='disabled')

    def prepare_api_execution(self, qualification_path: str, package_digest: str) -> dict:
        from app.core.api_execution import for_package,for_packet
        with self.session() as (graph, _):
            cursor=self._cursor(graph)
            package=self.workspace.package(cursor) if cursor else None
            if package is None or package.digest!=package_digest:raise ProductError('SUBJECT_MISMATCH')
            packet,digest=for_package(self.workspace,package).prepare(qualification_path,package_digest)
            return dict(packet_digest=digest,packet=packet.model_dump(mode='json'),authority='not_issued',execution='not_started')

    def diagnose_api_run(self, packet_digest: str) -> dict:
        from app.core.diagnosis_service import DiagnosisService
        with self.workspace.locked():return DiagnosisService(self.workspace).diagnose_selected_run(packet_digest)

    def inspect_diagnosis(self, digest: str) -> dict:
        from app.core.diagnosis_service import DiagnosisService
        return DiagnosisService(self.workspace).inspect(digest)

    def prepare_diagnostic_trials(self, qualification_path: str) -> dict:
        from app.core.diagnostic_trials import DiagnosticTrials
        with self.workspace.locked():return DiagnosticTrials(self.workspace).prepare(qualification_path)

    def diagnostic_trials(self, action: str, digest: str) -> dict:
        from app.core.diagnostic_trials import DiagnosticTrials
        service=DiagnosticTrials(self.workspace)
        if action=='inspect':return service.inspect(digest)
        if action=='cancel':return service.cancel(digest,self.workspace.reviews.local_context())
        if action=='recover':return service.recover(digest,self.workspace.reviews.local_context())
        with self.workspace.locked():
            if action=='authorize':return service.authorize(digest,self.workspace.reviews.local_context())
            if action=='run':return service.execute(digest)
        raise ProductError('INVALID_ARGUMENTS')

    def authorize_api_execution(self, packet_digest: str) -> dict:
        from app.core.api_execution import for_package,for_packet
        with self.session() as (graph, _):
            return for_packet(self.workspace,packet_digest).authorize(packet_digest,self.workspace.reviews.local_context())

    def run_api_package(self, packet_digest: str) -> dict:
        from app.core.api_execution import for_package,for_packet
        with self.workspace.locked():
            return for_packet(self.workspace,packet_digest).execute(packet_digest)

    def inspect_api_run(self, packet_digest: str) -> dict:
        from app.core.api_execution import for_package,for_packet
        return for_packet(self.workspace,packet_digest).replay(packet_digest)

    def cancel_api_run(self, packet_digest: str) -> dict:
        from app.core.api_execution import for_package,for_packet
        return for_packet(self.workspace,packet_digest).cancel(packet_digest,self.workspace.reviews.local_context())

    def recover_api_run(self, packet_digest: str) -> dict:
        from app.core.api_execution import for_package,for_packet
        return for_packet(self.workspace,packet_digest).recover(packet_digest,self.workspace.reviews.local_context())

    def propose_ai(self, task: str, policy_path: str, request_id: str, *, dry_run_response: str | None = None) -> dict:
        policy = read_bounded(policy_path, 16384)
        response = read_bounded(dry_run_response, MAX_PROVIDER_RESPONSE) if dry_run_response is not None else None
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            if cursor is None:
                raise ProductError('REQUIREMENTS_REQUIRED')
            checkpoint = graph.get_state(self.config)
            if checkpoint.values.get('ai_request_id') or cursor.pending_request_id:
                raise ProductError('AI_REQUEST_RECOVERY_REQUIRED')
            service = ProductProposals(self.workspace)
            request = service.prepare(cursor, task, policy, request_id, response)
            graph.invoke({'cursor': cursor.model_dump(mode='json'), 'ai_request_id': request.request_id,
                          'last_proposal_id': request.request_id}, self.config)
            return {**self.workspace.observe(self._cursor(graph)), 'ai_proposal': service.inspect(request_id)}

    def inspect_ai_proposal(self, request_id: str | None = None, *, scenarios_only: bool = False) -> dict:
        with self.session() as (graph, _):
            request_id = request_id or graph.get_state(self.config).values.get('last_proposal_id')
            if request_id is None:
                raise ProductError('AI_PROPOSAL_REQUIRED')
            result = ProductProposals(self.workspace).inspect(request_id, include_candidate=True)
            if scenarios_only and result['request']['task'] != 'scenarios':
                raise ProductError('AI_PROPOSAL_TASK_MISMATCH')
            return result

    def cancel_ai_proposal(self, request_id: str) -> dict:
        with self.session() as (graph, _):
            service = ProductProposals(self.workspace)
            service.cancel(request_id)
            state = graph.get_state(self.config)
            if state.values.get('ai_request_id') == request_id:
                cursor = self._cursor(graph)
                graph.invoke({'cursor': cursor.model_dump(mode='json'), 'ai_request_id': None}, self.config)
            return {**self.workspace.observe(self._cursor(graph)), 'ai_proposal': service.inspect(request_id)}

    def clear_review_request(self, request_id: str) -> dict:
        """Explicitly discard failed orchestration intent; never undo a store decision."""
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            checkpoint = graph.get_state(self.config)
            if (cursor is None or cursor.pending_request_id != request_id
                    or not any(task.error for task in checkpoint.tasks)):
                raise ProductError('FAILED_REQUEST_MISMATCH')
            # Public histories reconcile whether a review actually committed. Clearing
            # the checkpoint cannot cancel/relabel that decision or mint a fresh seq.
            recorded = any(d.request_id == request_id for d in self.workspace.reviews.snapshot().decisions)
            after = 0
            while True:
                page = self.workspace.baseline.history(cursor.project_id, after_sequence=after, limit=1000)
                recorded = recorded or any(d.request_id == request_id for d in page.decisions)
                if page.next_after_sequence is None:
                    break
                after = page.next_after_sequence
            updated = cursor.model_copy(update={'pending_request_id': None})
            graph.invoke({'cursor': updated.model_dump(mode='json'), 'ai_request_id': None}, self.config)
            return {**self.workspace.observe(self._cursor(graph)), 'cleared_request_id': request_id,
                    'request_decision_recorded': recorded}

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
            status['cursor_schema_version'] = cursor.schema_version if cursor else None
            status['ai_generation'] = {'live_dispatch': 'disabled', 'blockers': list(LIVE_BLOCKERS)}
            status['pending_ai_request_id'] = checkpoint.values.get('ai_request_id')
            if checkpoint.values.get('last_model_effect_id'):
                from app.core.model_effects import ModelEffects
                status['model_effect'] = ModelEffects(self.workspace).inspect(checkpoint.values['last_model_effect_id'])
            if checkpoint.values.get('last_operational_model_effect_id'):
                from app.core.model_effects import OperationalModelEffects
                status['operational_model_effect'] = OperationalModelEffects(self.workspace).inspect(
                    checkpoint.values['last_operational_model_effect_id'])
            if checkpoint.values.get('last_proposal_id'):
                status['ai_proposal'] = ProductProposals(self.workspace).inspect(checkpoint.values['last_proposal_id'])
            if checkpoint.values.get('ai_request_id'):
                status['ai_recovery_action'] = {'command': 'cancel-ai-proposal', 'request_id': checkpoint.values['ai_request_id']}
            if status['checkpoint_state'] == 'recovery_required' and cursor and cursor.pending_request_id:
                status['recovery_action'] = {'command': 'clear-review-request', 'request_id': cursor.pending_request_id,
                    'effect': 'Clear failed checkpoint request only; retained decisions are unchanged'}
            if inspect and cursor:
                status['source'] = self.workspace.get(cursor.source_digest).decode('utf-8-sig')
                status['baseline'] = self.workspace.baseline.inspect(cursor.project_id, cursor.baseline_digest).snapshot.model_dump(mode='json')
                plan = self.workspace.plan(cursor)
                status['plan'] = plan.model_dump(mode='json') if plan else None
                status['baseline_history'] = self.workspace.baseline.history(cursor.project_id).model_dump(mode='json')
                status['plan_history'] = self.workspace.reviews.inspect_history().model_dump(mode='json')
                package = self.workspace.package(cursor)
                if package:
                    status['package'] = package.model_dump(mode='json')
                    files = {f.path: f for f in package.manifest.files}
                    status['candidate_files'] = [dict(path=p.path, role=files[p.path].role,
                        digest=files[p.path].digest, size_bytes=files[p.path].size_bytes) for p in package.payloads]
            return status

    def inspect_file(self, logical_path: str) -> dict:
        # Select from the manifest; never turn a candidate logical path into a host
        # filesystem path. JSON printing escapes terminal content in the CLI.
        with self.session() as (graph, _):
            cursor = self._cursor(graph)
            package = self.workspace.package(cursor) if cursor else None
            if package is None:
                raise ProductError('PACKAGE_REQUIRED')
            payload = next((p for p in package.payloads if p.path == logical_path), None)
            if payload is None:
                raise ProductError('UNKNOWN_FILE')
            file = next(f for f in package.manifest.files if f.path == logical_path)
            raw = decode_payload(payload.content_base64)
            try:
                content = raw.decode('utf-8')
            except UnicodeError:
                content = None
            return dict(package_digest=package.digest, file=file.model_dump(mode='json'),
                content_utf8=content, content_base64=payload.content_base64,
                assertions=[a.model_dump(mode='json') for t in package.manifest.tests
                            for a in t.assertions if a.path == logical_path], execution='disabled')

    def list_checkpoints(self) -> dict:
        with self.session() as (_, saver):
            return {'thread_id': self.workspace.binding.thread_id, 'checkpoints': [
                {'checkpoint_id': item.config['configurable']['checkpoint_id'], 'metadata': item.metadata}
                for item in saver.list(self.config, limit=100)]}
