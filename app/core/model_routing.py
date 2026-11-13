"""Finite scenario routing over the existing V2 effect ledger, not a new orchestrator.

Routes, decisions and exact attempt grants use existing immutable command/event
custody. Reserve/launch/recover/receipt/settle/register retain V2 linearization.
Only controlled adapters are executable; real integrations need separate qualification.
"""
from uuid import UUID, uuid4, uuid5
from app.core.generation_proposal import proposal_bytes, proposal_digest, decode_provider_json
from app.core.model_effects import OperationalModelEffects, ModelEffects, decode, identity, now
from app.core.lifecycle_policy import reserve_vector, sum_usage
from app.core.lifecycle_service import authority_guards
from app.generation_contracts import GenerationError
from app.lifecycle_contracts import UsageV1
from app.model_effect_contracts import ModelNativeReviewV2, ModelStateV2
from app.routing_contracts import RoutingPolicy, RoutedProviderPolicy, RoutedRequestV2, RoutedBudgetV2, RoutedGrantV2, RoutingLedgerDeploymentV2
from app.core.routing_adapters import ADAPTERS, Availability


def command_id(route_id, value):
    return str(uuid5(UUID(route_id),value))


class RoutedModelEffects(OperationalModelEffects):
    Grant = RoutedGrantV2

    @classmethod
    def _initial_metadata(cls,deployment):
        if isinstance(deployment,dict) and deployment.get('profile')=='routing_fixture_v1':
            record=RoutingLedgerDeploymentV2.model_validate(deployment)
            return dict(deployment=record.model_dump(mode='json'),deployment_digest=proposal_digest(proposal_bytes(record)))
        return super()._initial_metadata(deployment)

    @staticmethod
    def _record(con, operation, route_id):
        for command,result in con.execute('SELECT content,result FROM commands'):
            c=decode(command);r=decode(result)
            if c['operation']==operation and c['request_id']==route_id and r['code']=='OK':return r
        return None

    def route(self, route_id):
        identity(route_id)
        with self._open() as con:value=self._record(con,'route_prepare',route_id)
        if value is None:raise GenerationError('ROUTE_REQUIRED')
        return value['route']

    def prepare_context_route(self,cursor,policy,route_id,request,documents,context,*,intent_grounding=None,evaluation_rules=None):
        from app.core.context_engineering import assemble_context,sensitive_content
        from app.task_context_contracts import parse_context_request
        request=parse_context_request(request);policy=RoutingPolicy.model_validate(policy)
        task='domain_analysis' if request.task_type=='application_analysis' else 'scenarios'
        if policy.capabilities.task!=task:raise GenerationError('CONTEXT_TASK_POLICY_MISMATCH')
        if task=='domain_analysis' and (intent_grounding or evaluation_rules):raise GenerationError('DOMAIN_SCENARIO_INPUT_DENIED')
        if set(request.allowed_data_classes)!={policy.data_class}:raise GenerationError('CONTEXT_DISCLOSURE_MISMATCH')
        if (request.subject.project_id,request.baseline_digest)!=(cursor.project_id,cursor.baseline_digest):
            raise GenerationError('CONTEXT_PARENT_MISMATCH')
        models={m.deployment_id:m for m in request.models}
        for key in policy.chain:
            entry=next(d for d in policy.deployments if d.deployment_id==key);m=models.get(key)
            if (m is None or (m.provider_id,m.model_id)!=(entry.provider_id,entry.model_id)
                    or m.input_tokens>policy.capabilities.input_tokens or m.context_tokens>entry.context_tokens
                    or m.output_tokens!=policy.capabilities.output_tokens or m.counter_id!='utf8_byte_upper_bound'
                    or m.input_tokens+m.output_tokens>entry.context_tokens):
                raise GenerationError('CONTEXT_MODEL_BINDING_MISMATCH')
        if intent_grounding:
            from app.core.scenario_intent import validate_intent_grounding
            snapshot=self.workspace.snapshot(cursor.baseline_digest)
            g,_=validate_intent_grounding(intent_grounding,snapshot)
            if set(g.selected_criterion_ids)!=set(request.selected_criterion_ids):raise GenerationError('CONTEXT_SCENARIO_SCOPE_MISMATCH')
            intent_grounding=g.model_dump(mode='json')
            # The validated session fields reference declared symbolic bindings,
            # never runtime session values. Inspect them as aliases while retaining
            # secret/runtime checks on all other catalog fields and alias strings.
            privacy_projection=dict(intent_grounding,request_bindings=[
                dict({k:v for k,v in row.items() if k!='session'},session_alias=row['session'])
                for row in intent_grounding['request_bindings']])
            if sensitive_content(privacy_projection):raise GenerationError('CONTEXT_SECRET_DENIED')
        if evaluation_rules:
            from app.core.scenario_evaluation import ScenarioEvaluationRulesV1
            rules=ScenarioEvaluationRulesV1.model_validate(evaluation_rules)
            if rules.baseline_digest!=request.baseline_digest or not {b.criterion_id for b in rules.behaviors}<=set(request.selected_criterion_ids):
                raise GenerationError('CONTEXT_EVALUATION_BINDING_MISMATCH')
            evaluation_rules=rules.model_dump(mode='json')
            if sensitive_content(evaluation_rules):raise GenerationError('CONTEXT_SECRET_DENIED')
        from app.core.context_model_tasks import context_wire
        from types import SimpleNamespace
        requested=request;baseline=self.workspace.snapshot(cursor.baseline_digest)
        # Local bounded packing, no inference/retry: account for the actual
        # controlled protocol/schema/escaped-JSON overhead before any ledger row.
        for packing_pass in range(4):
            manifest=assemble_context(self.workspace.baseline,request,documents,workspace=self.workspace)
            if manifest.status!='ready':raise GenerationError('CONTEXT_NOT_READY')
            bundle=dict(manifest=manifest.model_dump(mode='json'),intent_grounding=intent_grounding,evaluation_rules=evaluation_rules,
                requested_context_digest=proposal_digest(proposal_bytes(requested)),packing_passes=packing_pass+1)
            if task=='domain_analysis':
                from app.core.domain_understanding import DomainUnderstanding
                domain=DomainUnderstanding(self.workspace);evidence=domain.evidence(manifest);domain.policy(manifest,evidence)
                bundle['domain_evidence']=evidence.model_dump(mode='json')
            reserves={m.deployment_id:m.framing_reserve for m in request.models};fits=True;wire_counts={}
            for key in policy.chain:
                entry=next(d for d in policy.deployments if d.deployment_id==key)
                model_limit=next(m for m in request.models if m.deployment_id==key)
                settings=SimpleNamespace(model_id=entry.model_id,max_output_tokens=policy.capabilities.output_tokens,max_input_tokens=min(policy.capabilities.input_tokens,model_limit.input_tokens))
                raw=context_wire(ADAPTERS[entry.adapter](settings),settings,dict(bundle,baseline=baseline),check_budget=False)
                wire_counts[key]=len(raw)
                if len(raw)>settings.max_input_tokens:
                    fits=False;reserves[key]=max(reserves[key],len(raw)-len(manifest.model_visible_context.encode()))
            if fits:break
            if any(v>32768 for v in reserves.values()):raise GenerationError('CONTEXT_WIRE_BUDGET_EXCEEDED')
            request=request.model_copy(update={'models':tuple(m.model_copy(update={'framing_reserve':reserves[m.deployment_id]}) for m in request.models)})
        else:raise GenerationError('CONTEXT_WIRE_BUDGET_EXCEEDED')
        bundle['requested_framing_reserves']={m.deployment_id:m.framing_reserve for m in requested.models}
        bundle['controlled_wire_byte_upper_bounds']=wire_counts
        return self._prepare_route(cursor,policy,route_id,context,context_bundle=bundle)

    def prepare_route(self, cursor, policy, route_id, context):
        return self._prepare_route(cursor,policy,route_id,context)

    def _prepare_route(self, cursor, policy, route_id, context, *, context_bundle=None):
        self._operator(context);route_id=identity(route_id);policy=RoutingPolicy.model_validate(policy)
        if policy.capabilities.task=='domain_analysis' and context_bundle is None:raise GenerationError('DOMAIN_TASK_REQUIRED')
        cursor=self.workspace.check_cursor(cursor)
        from app.core.product_proposals import ProductProposals
        baseline,_,sequence,_=ProductProposals(self.workspace)._parent(cursor,'scenarios')
        route=dict(schema_version=1,route_id=route_id,binding_digest=self.binding_digest,
            baseline_digest=baseline.digest,baseline_approval_sequence=sequence,
            prior_plan_input_digest=cursor.plan_input_digest,policy=policy.model_dump(mode='json'))
        if context_bundle:
            from app.core.context_model_tasks import context_wire
            from types import SimpleNamespace
            if context_bundle['manifest']['baseline_approval_sequence']!=sequence:raise GenerationError('CONTEXT_BASELINE_CHANGED')
            # Check every complete wire before writing route/attempt records.
            for key in policy.chain:
                entry=next(d for d in policy.deployments if d.deployment_id==key)
                settings=SimpleNamespace(model_id=entry.model_id,max_output_tokens=policy.capabilities.output_tokens,max_input_tokens=policy.capabilities.input_tokens)
                context_wire(ADAPTERS[entry.adapter](settings),settings,dict(context_bundle,baseline=baseline))
            route['context_bundle_digest']=self.workspace._put_bytes(proposal_bytes(context_bundle))
            # Packing/serialization can cross review expiry. Re-admit the sealed
            # bundle immediately before publishing any route/attempt ledger row.
            self._context_bundle(route,baseline)
        digest=proposal_digest(proposal_bytes(route))
        def mutate(con,budget,stamp):
            if self._record(con,'route_prepare',route_id):raise GenerationError('ROUTE_EXISTS')
            return dict(code='OK',route=route,route_digest=digest),'request_prepared'
        self._ok(self._command(command_id(route_id,'prepare'),'route_prepare',route_id,route,context,mutate)[0])
        # Requests are inert; each attempt still needs its own exact grant.
        for index,key in enumerate(policy.chain):
            entry=next(d for d in policy.deployments if d.deployment_id==key)
            p=RoutedProviderPolicy(provider_id=entry.provider_id,model_id=entry.model_id,deployment_id=entry.deployment_id,
                max_input_tokens=policy.capabilities.input_tokens,max_output_tokens=policy.capabilities.output_tokens,
                max_total_tokens=policy.capabilities.input_tokens+policy.capabilities.output_tokens,
                max_cost_microusd=policy.attempt_cost_hold_microusd,deadline_seconds=policy.attempt_deadline_seconds,
                max_output_bytes=policy.max_response_bytes)
            if context_bundle:
                from app.core.context_model_tasks import context_wire
                wire=context_wire(ADAPTERS[entry.adapter](p),p,dict(context_bundle,baseline=baseline))
            else:wire=ADAPTERS[entry.adapter](p).prepare(baseline)
            # Conservative byte upper bound is specific to these controlled adapters.
            # It is never a real-provider tokenizer/framing qualification.
            if len(wire)>p.max_input_tokens:raise GenerationError('ROUTE_INPUT_BOUND_EXCEEDED')
            wire_digest=self.workspace._put_bytes(wire);rid=command_id(route_id,'attempt:'+str(index))
            request=RoutedRequestV2(schema_version=2,request_id=rid,run_id=rid,binding_digest=self.binding_digest,
                baseline_digest=baseline.digest,baseline_approval_sequence=sequence,prior_plan_input_digest=cursor.plan_input_digest,
                policy=p,wire_digest=wire_digest,route_id=route_id,route_digest=digest,route_index=index,deployment_digest=self.deployment_digest,
                disclosure_digest=proposal_digest(proposal_bytes(dict(route_digest=digest,wire_digest=wire_digest,
                    deployment=entry.model_dump(mode='json'),privacy=dict(data_class=policy.data_class,regions=policy.allowed_regions,no_training=policy.require_no_training)))),
                reservation=UsageV1(model_calls=1,input_tokens=p.max_input_tokens,output_tokens=p.max_output_tokens,
                    runtime_ms=p.deadline_seconds*1000,cost_microunits=p.max_cost_microusd))
            def put(con,budget,stamp,request=request):
                old=con.execute('SELECT content FROM requests WHERE request_id=?',(request.request_id,)).fetchone()
                raw=proposal_bytes(request)
                if old and old[0]!=raw:raise GenerationError('MODEL_REQUEST_CONFLICT')
                if not old:
                    if con.execute('SELECT count(*) FROM requests').fetchone()[0]>=64:raise GenerationError('MODEL_LEDGER_LIMIT')
                    con.execute('INSERT INTO requests VALUES(?,?)',(request.request_id,raw))
                return dict(code='OK',request_id=request.request_id),'request_prepared'
            self._ok(self._command(command_id(rid,'prepare'),'route_attempt_prepare',rid,request.model_dump(mode='json'),context,put)[0])
        return self.inspect_route(route_id)

    def _route_parent(self, route):
        class Parent:
            binding_digest=route['binding_digest']
            baseline_digest=route['baseline_digest']
            baseline_approval_sequence=route['baseline_approval_sequence']
        baseline=ModelEffects._parent(self,Parent())
        if route.get('context_bundle_digest'):self._context_bundle(route,baseline)
        return baseline

    def _context_bundle(self,route,baseline):
        from app.task_context_contracts import ContextManifestV2
        from app.core.context_engineering import assemble_context,manifest_digest
        from app.core.task_context import TaskContextService
        from app.product_contracts import ProductError
        bundle=decode_provider_json(self.workspace.get(route['context_bundle_digest']),1048576)
        if bundle['manifest'].get('schema_version')!=2:raise GenerationError('CONTEXT_TASK_BINDING_REQUIRED')
        manifest=ContextManifestV2.model_validate(bundle['manifest'])
        try:
            documents=TaskContextService(self.workspace).documents(manifest.request)
            fresh=assemble_context(self.workspace.baseline,manifest.request,documents,workspace=self.workspace)
        except ProductError as error:raise GenerationError(error.code) from None
        if (manifest.status!='ready' or manifest.request.subject.project_id!=baseline.project_id
                or manifest.request.baseline_digest!=baseline.digest
                or manifest.baseline_approval_sequence!=route['baseline_approval_sequence']
                or manifest.model_context_digest!=proposal_digest(manifest.model_visible_context.encode())
                or manifest.request_digest!=proposal_digest(proposal_bytes(manifest.request))
                or manifest_digest(fresh)!=manifest_digest(manifest)):
            raise GenerationError('CONTEXT_SEALED_BINDING_MISMATCH')
        if manifest.request.task_type=='application_analysis':
            from app.core.domain_understanding import DomainUnderstanding
            domain=DomainUnderstanding(self.workspace);evidence=domain.evidence(manifest);domain.policy(manifest,evidence)
            if proposal_bytes(evidence)!=proposal_bytes(bundle.get('domain_evidence')):raise GenerationError('DOMAIN_EVIDENCE_CHANGED')
        return bundle

    def _parent(self,request):
        baseline=super()._parent(request)
        if isinstance(request,RoutedRequestV2):
            route=self.route(request.route_id)
            if route.get('context_bundle_digest'):self._context_bundle(route,baseline)
        return baseline

    def authorize_route(self, route_id, budget, review, context):
        route=self.route(route_id);self._route_parent(route)
        budget=RoutedBudgetV2.model_validate(budget);review=ModelNativeReviewV2.model_validate(review)
        if budget.route_id!=route_id:raise GenerationError('ROUTE_AUTHORITY_MISMATCH')
        policy=RoutingPolicy.model_validate(route['policy'])
        if budget.caps.model_calls>policy.max_attempts:raise GenerationError('ROUTE_ATTEMPT_LIMIT')
        def mutate(con,ignored,stamp):
            if budget.expires_at<=stamp:raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            self._route_parent(route);self._native_accounting(con,None);self._routing_accounting(con,route_id)
            return dict(code='OK',route_digest=proposal_digest(proposal_bytes(route)),budget=budget.model_dump(mode='json'),review=review.model_dump(mode='json')),'grant_issued'
        with authority_guards(self.workspace.baseline,self.workspace.reviews,self.path):
            self._ok(self._command(command_id(route_id,'authorize'),'route_authorize',route_id,
                dict(budget=budget.model_dump(mode='json'),review=review.model_dump(mode='json')),context,mutate)[0])
        return self.inspect_route(route_id)

    def _routing_accounting(self, con, current_route):
        states=[];caps=[]
        for command,result in con.execute('SELECT content,result FROM commands'):
            c,r=decode(command),decode(result)
            if c['operation']=='route_authorize' and r['code']=='OK':caps.append(RoutedBudgetV2.model_validate(r['budget']).caps)
        for row in con.execute('SELECT content FROM states'):
            value=decode(row[0]);request=self._request(con,value['request_id'])
            if not isinstance(request,RoutedRequestV2):continue
            state=ModelStateV2.model_validate(value);states.append(state)
            reserve_vector(request.reservation,state.consumed,state.held,UsageV1())
            if request.route_id!=current_route and (state.status in ('launch_committed','received','uncertain')
                    or state.consumed.model_calls and (state.usage is None or state.usage.response_digest is None)):
                raise GenerationError('ROUTE_PRIOR_ATTEMPT_UNKNOWN')
        reserve_vector(sum_usage(caps),sum_usage(s.consumed for s in states),sum_usage(s.held for s in states),UsageV1())

    def _authority(self, con, route_id):
        record=self._record(con,'route_authorize',route_id)
        if record is None:raise GenerationError('ROUTE_AUTHORITY_REQUIRED')
        return record

    def grant_attempt(self, route_id, index, grant_id, disclosure_digest, review, context):
        if type(index) is not int or not 0<=index<=3:raise GenerationError('ROUTE_ATTEMPT_REQUIRED')
        rid=command_id(route_id,'attempt:'+str(index));grant_id=identity(grant_id)
        review=ModelNativeReviewV2.model_validate(review)
        def mutate(con,ignored,stamp):
            request=self._request(con,rid)
            if not isinstance(request,RoutedRequestV2) or request.route_id!=route_id:raise GenerationError('ROUTE_AUTHORITY_MISMATCH')
            self._parent(request);authority=self._authority(con,route_id)
            budget=RoutedBudgetV2.model_validate(authority['budget'])
            if budget.expires_at<=stamp:raise GenerationError('MODEL_AUTHORITY_EXPIRED')
            if disclosure_digest!=request.disclosure_digest:raise GenerationError('MODEL_DISCLOSURE_MISMATCH')
            if con.execute('SELECT 1 FROM grants WHERE grant_id=?',(grant_id,)).fetchone():raise GenerationError('MODEL_GRANT_CONFLICT')
            review_digest=proposal_digest(proposal_bytes(review))
            authority_digest=proposal_digest(proposal_bytes(dict(route_authority=authority,request_digest=proposal_digest(proposal_bytes(request)),review_digest=review_digest)))
            grant=RoutedGrantV2(schema_version=2,grant_id=grant_id,request_id=rid,
                request_digest=proposal_digest(proposal_bytes(request)),disclosure_digest=disclosure_digest,
                expires_at=budget.expires_at,domain=self.domain,authority_digest=authority_digest,review_digest=review_digest)
            con.execute('INSERT INTO grants VALUES(?,?,?,0)',(rid,grant_id,proposal_bytes(grant)))
            return dict(code='OK',request_id=rid),'grant_issued'
        self._ok(self._command(command_id(rid,'grant'),'route_attempt_grant',rid,
            dict(grant_id=grant_id,disclosure_digest=disclosure_digest,review=review.model_dump(mode='json')),context,mutate)[0])

    def _command_budget(self, con, budget, operation, request_id):
        row=con.execute('SELECT content FROM requests WHERE request_id=?',(request_id,)).fetchone()
        if row and decode(row[0]).get('admission')=='controlled_route_once' and operation not in ('route_attempt_prepare','route_attempt_grant'):
            return RoutedBudgetV2.model_validate(self._authority(con,decode(row[0])['route_id'])['budget'])
        return super()._command_budget(con,budget,operation,request_id)

    @classmethod
    def _states_for_budget(cls,con,budget):
        if isinstance(budget,RoutedBudgetV2):
            return [ModelStateV2.model_validate(decode(row[0])) for row in con.execute('SELECT content FROM states')
                if getattr(cls._request(con,decode(row[0])['request_id']),'route_id',None)==budget.route_id]
        return super()._states_for_budget(con,budget)

    def _grant(self,con,request,stamp,budget):
        if not isinstance(request,RoutedRequestV2):return super()._grant(con,request,stamp,budget)
        if con.execute('SELECT 1 FROM cancellations WHERE request_id=?',(request.route_id,)).fetchone():raise GenerationError('MODEL_CANCEL_REQUESTED')
        authority=self._authority(con,request.route_id)
        if proposal_digest(proposal_bytes(self.route(request.route_id)))!=authority['route_digest'] or authority['route_digest']!=request.route_digest:
            raise GenerationError('ROUTE_AUTHORITY_MISMATCH')
        grant=ModelEffects._grant(self,con,request,stamp,budget)
        expected=proposal_digest(proposal_bytes(dict(route_authority=authority,request_digest=proposal_digest(proposal_bytes(request)),review_digest=grant.review_digest)))
        if grant.authority_digest!=expected:raise GenerationError('ROUTE_AUTHORITY_MISMATCH')
        return grant

    def _proposal_adapter(self,request):
        if not isinstance(request,RoutedRequestV2):return super()._proposal_adapter(request)
        route=self.route(request.route_id);policy=RoutingPolicy.model_validate(route['policy'])
        entry=next(d for d in policy.deployments if d.deployment_id==request.policy.deployment_id)
        return ADAPTERS[entry.adapter](request.policy)

    def _candidate_bytes(self,request,adapter,value,baseline):
        route=self.route(request.route_id) if isinstance(request,RoutedRequestV2) else {}
        if not route.get('context_bundle_digest'):return super()._candidate_bytes(request,adapter,value,baseline)
        from app.core.context_model_tasks import context_assessment
        bundle=self._context_bundle(route,baseline)
        if bundle['manifest']['request']['task_type']=='application_analysis':
            from app.core.domain_understanding import DomainUnderstanding
            from app.task_context_contracts import ContextManifestV2
            from app.domain_contracts import DomainEvidenceV1
            with self._open() as con:body=con.execute('SELECT body FROM receipts WHERE request_id=?',(request.request_id,)).fetchone()[0]
            result=DomainUnderstanding(self.workspace).assess(ContextManifestV2.model_validate(bundle['manifest']),
                DomainEvidenceV1.model_validate(bundle['domain_evidence']),value,origin='controlled_ai_response',
                model_identity=dict(provider_id=request.policy.provider_id,model_id=request.policy.model_id,deployment_id=request.policy.deployment_id,
                    route_id=request.route_id,request_id=request.request_id),raw_response_digest=proposal_digest(body))
            assessment=dict(schema_version=1,task_id=result['receipt']['task_id'],manifest_digest=result['receipt']['manifest_digest'],
                proposal_digest=result['proposal_digest'],assessment_digest=result['assessment_digest'],kind='domain_analysis',evaluation=result['receipt']['evaluation'],
                approval_issued=False,execution_authorized=False)
            def domain_record(con,budget,stamp):return dict(code='OK',assessment=assessment),'usage_settled'
            self._ok(self._command(command_id(request.request_id,'context-assessment'),'context_assessment',request.request_id,
                dict(manifest_digest=assessment['manifest_digest'],proposal_digest=assessment['proposal_digest']),self.operator_context(),domain_record)[0])
            if assessment['evaluation']['status']!='reviewable':raise GenerationError('DOMAIN_PROPOSAL_NOT_GROUNDED_OR_COMPLETE')
            return proposal_bytes(value)
        failure=None
        try:raw,assessment=context_assessment(value,baseline,bundle)
        except GenerationError as error:
            raw=None;failure=error
            from app.task_context_contracts import ContextManifestV2
            manifest=ContextManifestV2.model_validate(bundle['manifest'])
            assessment=dict(schema_version=1,task_id=manifest.request.task_id,manifest_digest=proposal_digest(proposal_bytes(manifest)),
                proposal_digest=proposal_digest(proposal_bytes(value)),kind='rejected',reason=error.code,approval_issued=False,execution_authorized=False)
        def record(con,budget,stamp):return dict(code='OK',assessment=assessment),'usage_settled'
        self._ok(self._command(command_id(request.request_id,'context-assessment'),'context_assessment',request.request_id,
            dict(manifest_digest=assessment['manifest_digest'],proposal_digest=assessment['proposal_digest']),self.operator_context(),record)[0])
        if failure:raise failure
        return raw if raw is not None else super()._candidate_bytes(request,adapter,value,baseline)

    def inspect(self,request_id):
        result=super().inspect(request_id)
        if result['request'].get('admission')=='controlled_route_once':
            with self._open() as con:authority=self._record(con,'route_authorize',result['request']['route_id'])
            result.update(qualification_budget=result['project_budget'],project_budget=authority['budget'] if authority else None,
                grant_permission='controlled_route_once',provenance='controlled_adapters_only')
        return result

    def _observed(self,request,body,elapsed,*,provenance=None):
        if not isinstance(request,RoutedRequestV2):return super()._observed(request,body,elapsed,provenance=provenance)
        normalized=None
        if body is not None:
            try:normalized=proposal_bytes(self._proposal_adapter(request).accounting_envelope(body))
            except GenerationError:pass
        details,known,overrun=super()._observed(request,normalized,elapsed,provenance=provenance)
        details['response_digest']=proposal_digest(body) if body is not None else None
        return details,known,overrun

    def _finish(self,request_id,context):
        super()._finish(request_id,context)
        with self._open() as con:request=self._request(con,request_id);state=self._state(con,request_id)
        if not isinstance(request,RoutedRequestV2) or not state or state.status not in ('candidate','failed'):return
        if state.usage is None or any(getattr(state.usage,k) is None for k in ('input_tokens','output_tokens','total_tokens')):
            def uncertain(con,budget,stamp):
                current=self._state(con,request_id)
                self._save(con,current.model_copy(update=dict(status='uncertain',code='ROUTE_ACCOUNTING_UNCERTAIN',candidate_digest=None,owner_epoch=current.owner_epoch+1)))
                return dict(code='OK',request_id=request_id),'usage_settled'
            self._ok(self._command(command_id(request_id,'accounting-check'),'settle',request_id,{},context,uncertain)[0])

    def _eligible(self, con, policy, entry):
        c=policy.capabilities
        if c.task not in entry.tasks or not entry.structured_json:return 'CAPABILITY_INELIGIBLE'
        if entry.context_tokens<c.input_tokens+c.output_tokens or entry.output_tokens<c.output_tokens:return 'CONTEXT_INELIGIBLE'
        if policy.data_class not in entry.data_classes or entry.region not in policy.allowed_regions or policy.require_no_training and not entry.no_training:return 'PRIVACY_INELIGIBLE'
        if entry.billing!='free':return 'PAID_OR_UNKNOWN_BILLING_DENIED'
        spent=sum(self._state(con,row[0]).consumed.model_calls for row in con.execute('SELECT request_id FROM states')
            if isinstance(self._request(con,row[0]),RoutedRequestV2) and self._request(con,row[0]).policy.deployment_id==entry.deployment_id)
        if spent>=entry.free_requests_remaining:return 'FREE_TIER_EXHAUSTED'
        return 'ELIGIBLE'

    def inspect_route(self, route_id):
        route=self.route(route_id)
        with self._open() as con:
            authority=self._record(con,'route_authorize',route_id);finished=self._record(con,'route_finish',route_id)
            decisions=[decode(r)['decision'] for c,r in con.execute('SELECT content,result FROM commands')
                if decode(c)['operation']=='route_decision' and decode(c)['request_id']==route_id and decode(r)['code']=='OK']
            attempts=[self.inspect(command_id(route_id,'attempt:'+str(i))) for i in range(len(route['policy']['chain']))]
        with self._open() as con:
            assessments=[self._record(con,'context_assessment',a['request']['request_id']) for a in attempts]
        return dict(route=route,authority=authority,decisions=decisions,result=finished,attempts=attempts,context_assessments=assessments,
            provenance='controlled_adapters_only',live_dispatch='disabled',execution='disabled')

    def cancel_route(self,route_id,context):
        self.route(route_id)
        def cancel(con,budget,stamp):
            con.execute('INSERT OR IGNORE INTO cancellations VALUES(?)',(route_id,))
            return dict(code='OK',request_id=route_id),'cancel_requested'
        self._ok(self._command(command_id(route_id,'cancel'),'cancel',route_id,{},context,cancel)[0])
        for item in self.inspect_route(route_id)['attempts']:
            if item['grant']:self.stop(item['request']['request_id'],command_id(item['request']['request_id'],'route-cancel'),context,revoke=True)

    def run_route(self,route_id,transports,availability,context):
        """Explicit controlled simulation; resume/inspection never issue sends."""
        import httpx
        self._operator(context)
        if not isinstance(transports,dict) or any(type(t) is not httpx.MockTransport for t in transports.values()):raise GenerationError('ROUTING_FIXTURE_REQUIRED')
        route=self.route(route_id);policy=RoutingPolicy.model_validate(route['policy'])
        with self.workspace.locked():
            with self._open() as con:
                finished=self._record(con,'route_finish',route_id)
                if finished:return self.inspect_route(route_id)
                self._authority(con,route_id)
            result=dict(outcome='NO_ELIGIBLE_PROVIDER',candidate_request_id=None)
            for index,key in enumerate(policy.chain):
                rid=command_id(route_id,'attempt:'+str(index));entry=next(d for d in policy.deployments if d.deployment_id==key)
                with self._open() as con:
                    if con.execute('SELECT 1 FROM cancellations WHERE request_id=?',(route_id,)).fetchone():
                        result['outcome']='CANCELLED';break
                    decision_row=con.execute('SELECT result FROM commands WHERE command_id=?',(command_id(route_id,'decision:'+str(index)),)).fetchone()
                    state=self._state(con,rid);request=self._request(con,rid)
                    reason=self._eligible(con,policy,entry)
                    authority=self._authority(con,route_id);budget=RoutedBudgetV2.model_validate(authority['budget'])
                    spent=sum(s.consumed.model_calls for s in self._states_for_budget(con,budget))
                if decision_row:
                    reason=decode(decision_row[0])['decision']['reason']
                    if reason!='SELECTED':continue
                else:
                    if spent>=min(policy.max_attempts,budget.caps.model_calls):reason='ATTEMPT_LIMIT'
                    if reason=='ELIGIBLE':
                        status=availability.get(key,Availability())
                        if type(status) is not Availability or status.state not in ('available','unavailable','rate_limited') or type(status.retry_after_seconds) is not int or status.retry_after_seconds<0:
                            raise GenerationError('INVALID_AVAILABILITY')
                        reason={'available':'SELECTED','unavailable':'UNAVAILABLE_BEFORE_SEND','rate_limited':'RATE_LIMITED_BEFORE_SEND'}[status.state]
                    decision=dict(index=index,deployment_id=key,reason=reason,provider_id=entry.provider_id,model_id=entry.model_id,
                        retry_after_seconds=availability.get(key,Availability()).retry_after_seconds if reason=='RATE_LIMITED_BEFORE_SEND' else 0)
                    def record(con,budget,stamp,decision=decision):return dict(code='OK',decision=decision),'request_prepared'
                    self._ok(self._command(command_id(route_id,'decision:'+str(index)),'route_decision',route_id,decision,context,record)[0])
                    if reason!='SELECTED':continue
                try:
                    if state is None or state.status=='reserved':
                        if key not in transports:raise GenerationError('ROUTING_FIXTURE_REQUIRED')
                        if state is None:self.reserve(rid,command_id(rid,'reserve'),context)
                        outcome,original=self.launch(rid,command_id(rid,'launch'),context)
                        if original:
                            self._checkpoint('route_launch_acknowledged')
                            observation=self._proposal_adapter(request).simulate(self.workspace.get(request.wire_digest),transports[key])
                            self._receipt(rid,outcome['owner_epoch'],observation,context)
                            self._finish(rid,context)
                    elif state.status=='received':self._finish(rid,context)
                    elif state.status=='launch_committed':self.recover(rid,command_id(rid,'recover'),context)
                except GenerationError as error:
                    result['outcome']=error.code;break
                current=self.inspect(rid)['state']
                if current and current['status']=='candidate':result=dict(outcome='CANDIDATE_REQUIRES_HUMAN_REVIEW',candidate_request_id=rid)
                elif current and current['status']=='cancelled':result['outcome']='CANCELLED'
                elif current and current['status']=='uncertain':result['outcome']='SEND_OR_ACCOUNTING_UNCERTAIN'
                elif current and current['code'].startswith('PROVIDER_HTTP_'):result['outcome']='SEND_OR_ACCOUNTING_UNCERTAIN'
                elif current and current['code']=='MODEL_RESOURCE_OVERRUN':result['outcome']='MODEL_RESOURCE_OVERRUN'
                else:result['outcome']='INFERENCE_OUTPUT_REJECTED'
                # Any dispatch is terminal: never retry poor output, timeout or429.
                break
            def finish(con,budget,stamp):return dict(code='OK',**result),'usage_settled'
            self._ok(self._command(command_id(route_id,'finish'),'route_finish',route_id,result,context,finish)[0])
        return self.inspect_route(route_id)

    def send(self,*args,**kwargs):
        raise GenerationError('LIVE_ROUTING_NOT_QUALIFIED')

    def register(self,cursor,request_id):
        request=self.inspect(request_id)['request']
        if request.get('route_id') and self.route(request['route_id'])['policy']['capabilities']['task']=='domain_analysis':
            raise GenerationError('DOMAIN_CANNOT_REGISTER_SCENARIOS')
        return super().register(cursor,request_id)
