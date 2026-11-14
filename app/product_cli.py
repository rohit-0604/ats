"""Local operator entry: python -B -m app.product_cli --help. No legacy imports."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys

from app.baseline_contracts import M0Error
from app.plan_contracts import PlanError
from app.artifact_contracts import ArtifactError
from app.review_contracts import ReviewError
from app.product_contracts import ProductError
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow


class SafeParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # argparse normally echoes untrusted argument values into the terminal.
        raise ProductError('INVALID_ARGUMENTS')


def parser() -> argparse.ArgumentParser:
    root = SafeParser(description='ATS local requirements and scenario review. Execution disabled.')
    root.add_argument('--workspace', required=True, help='Explicit private local project directory')
    actions = root.add_subparsers(dest='action', required=True)
    init = actions.add_parser('init')
    init.add_argument('--reviewer', required=True)
    init.add_argument('--project-id')
    imp = actions.add_parser('import-requirements', help='Also submits immutable child revisions')
    imp.add_argument('--source', required=True)
    imp.add_argument('--draft', required=True, help='Exact BaselineDraftV1 JSON')
    proposal = actions.add_parser('submit-scenarios')
    proposal.add_argument('--file', required=True, help='Exact ScenarioPlanDraftV1 JSON; fixture/operator candidate')
    design=actions.add_parser('design-scenario-coverage',help='Source-witnessed decomposition and explicitly operator-authored candidate; no model call')
    design.add_argument('--facts',required=True)
    design.add_argument('--inventory-out',required=True)
    design.add_argument('--operator-candidate-out',required=True)
    application = actions.add_parser('inspect-application', help='Offline proposed onboarding/journey scope; no network or authority')
    application.add_argument('--file', required=True)
    profile = actions.add_parser('inspect-application-profile', help='Inspect a registered offline wire/lifecycle profile; no credentials or authority')
    profile.add_argument('--profile', required=True)
    task_prepare=actions.add_parser('prepare-context-task',help='Build an exact task binding for explicit review; no model/target authority')
    task_prepare.add_argument('--request',required=True,help='Unbound ContextRequestV1 template')
    task_prepare.add_argument('--applications',help='Explicit JSON mapping profile IDs to selected criterion IDs')
    task_prepare.add_argument('--source-free-evidence',help='Explicit reason and approved baseline evidence IDs')
    task_prepare.add_argument('--build-digest')
    task_prepare.add_argument('--output',required=True)
    analysis=actions.add_parser('prepare-domain-task',help='Prepare exact local evidence and independent assessment policy for existing task review')
    for arg in ('request','evidence','assessment-policy','output'):analysis.add_argument('--'+arg,required=True)
    analysis.add_argument('--build-digest')
    domain=actions.add_parser('prepare-domain-proposal',help='Extract witnessed domain facts and optionally prepare an inert V2 analysis route')
    domain.add_argument('--request',required=True)
    domain.add_argument('--routing-policy')
    domain.add_argument('--route-id')
    domain_run=actions.add_parser('simulate-domain-route',help='Explicit controlled response intake only; no live effects or M1 registration')
    domain_run.add_argument('--route-id',required=True)
    domain_run.add_argument('--fixture',required=True)
    native_domain=actions.add_parser('prepare-native-domain',help='Inert exact native domain request; no authority, grant, credential lookup or send')
    native_init=actions.add_parser('initialize-native-routing',help='Initialize a fresh tagged V2 registry/budget; no inference authority')
    native_init.add_argument('--registry',required=True);native_init.add_argument('--budget',required=True)
    native_auth=actions.add_parser('authorize-native-experiment',help='Genuine local operator action recording delegated bounded experiment authorization')
    native_auth.add_argument('--authorization',required=True)
    native_close=actions.add_parser('close-native-experiment',help='Close future admission while preserving consumed usage and unknown holds')
    native_close.add_argument('--reason',required=True)
    native_run=actions.add_parser('run-native-route',help='One native task and optional distinct comparison inside recorded free-only authority')
    native_run.add_argument('--request',required=True);native_run.add_argument('--task',required=True)
    native_run.add_argument('--preference');native_run.add_argument('--rules');native_run.add_argument('--quality-alternative',action='store_true')
    native_run.add_argument('--grounding',help='Existing reviewed intent-binding profile; no operator-authored scenario output')
    native_register=actions.add_parser('register-native-scenarios',help='Register the exact qualified AI intent candidate for pending M1 review; no approval')
    native_register.add_argument('--request-id',required=True)
    native_ack=actions.add_parser('acknowledge-native-rejection',help='Exact new human decision for one distinct model after complete 413 refusal; preserves unknown holds')
    for name in ('predecessor','successor','authorization-source-digest','reason'):native_ack.add_argument('--'+name,required=True)
    native_continue=actions.add_parser('continue-native-rejection',help='Send only the exact acknowledged distinct successor; no automatic fallback')
    native_continue.add_argument('--request-id',required=True)
    native_quota=actions.add_parser('record-native-quota',help='Record an evidenced conservative combined request-token ceiling; no provider call')
    native_quota.add_argument('--deployment-id',required=True);native_quota.add_argument('--combined-token-ceiling',required=True,type=int);native_quota.add_argument('--reason',required=True)
    for arg in ('request','policy','pins','request-id','command-id'):native_domain.add_argument('--'+arg,required=True)
    trial=actions.add_parser('prepare-domain-trial',help='Inspect exact blocked native trial packet; never issues authority/grants or sends')
    for arg in ('request','policy','output'):trial.add_argument('--'+arg,required=True)
    trial.add_argument('--pins')
    for name in ('simulate-native-domain','send-native-domain'):
        action=actions.add_parser(name,help='Separate exact domain action; native authority and grant required, no M1 registration')
        action.add_argument('--request-id',required=True)
        if name=='simulate-native-domain':action.add_argument('--response',required=True)
    for name in ('inspect-domain-proposal','adjudicate-domain-proposal','export-domain-advisory'):
        action=actions.add_parser(name,help='Witnessed proposal inspection or explicit advisory adjudication; never M0 approval')
        action.add_argument('--digest',required=True)
        if name=='adjudicate-domain-proposal':
            for arg in ('expected-assessment','decisions','reason'):action.add_argument('--'+arg,required=True)
        if name=='export-domain-advisory':action.add_argument('--output',required=True)
    task_review=actions.add_parser('review-context-task',help='Explicit exact-digest local context review only; no model grant')
    for arg in ('binding','expected-digest','review-id','expires-at','reason','output'):
        task_review.add_argument('--'+arg,required=True)
    task_review.add_argument('--expected-m0-sequence',required=True,type=int)
    task_revoke=actions.add_parser('revoke-context-task',help='Terminal revocation of this exact task context authority')
    task_revoke.add_argument('--request',required=True)
    task_revoke.add_argument('--reason',required=True)
    for name in ('assemble-scenario-context','prepare-context-scenario-route'):
        context_action=actions.add_parser(name,help='Pinned public-profile context through existing M0/V2; no live sends')
        context_action.add_argument('--request',required=True)
        if name=='assemble-scenario-context':context_action.add_argument('--output',required=True)
        else:
            context_action.add_argument('--policy',required=True)
            context_action.add_argument('--route-id',required=True)
            context_action.add_argument('--grounding')
            context_action.add_argument('--rules')
    discovery_review = actions.add_parser('review-fixture-discovery', help='Explicit exact-digest local fixture review; never a live grant')
    discovery_review.add_argument('--onboarding', required=True)
    discovery_review.add_argument('--scope', required=True)
    discovery_review.add_argument('--expected-digest', required=True)
    discovery_review.add_argument('--review-id', required=True)
    api_review=actions.add_parser('review-application-api',help='Exact owned-loopback API operator admission; never accepts a fixture review')
    for argument in ('onboarding','scope','source-onboarding','setup-receipt','expected-digest','review-id'):
        api_review.add_argument('--'+argument,required=True)
    api_prepare=actions.add_parser('prepare-application-api',help='Propose exact read-only API scope from source and setup receipt; no authority')
    for argument in ('source-onboarding','setup-receipt','onboarding-out','scope-out'):
        api_prepare.add_argument('--'+argument,required=True)
    coverage=actions.add_parser('register-scenario-coverage',help='Immutable baseline-bound inventory; no review decision')
    coverage.add_argument('--inventory',required=True)
    coverage.add_argument('--mapping',help='Explicit case/scenario IDs for a prior plan, never title matching')
    generation = actions.add_parser('propose-generation', help='Import inert ArtifactCandidateV1 JSON; no provider call')
    generation.add_argument('--file', required=True)
    api_package = actions.add_parser('compile-api-package', help='Deterministic selected API package bytes; no execution or approval')
    api_package.add_argument('--environment', required=True, help='Public proposed environment JSON; no credentials')
    api_package.add_argument('--out', required=True)
    api_execution=actions.add_parser('prepare-api-execution',help='Prepare one exact owned API packet; no grant or send')
    api_execution.add_argument('--qualification',required=True)
    api_execution.add_argument('--package',required=True)
    for name in ('authorize-api-execution','run-api-package','inspect-api-run','cancel-api-run','recover-api-run'):
        action=actions.add_parser(name,help='Separate explicit exact-packet action; existing guest/synthetic execution stays unchanged')
        action.add_argument('--packet',required=True)
    diagnosis=actions.add_parser('diagnose-api-run',help='Read-only deterministic diagnosis intake of an existing authentic selected run; no target effects')
    diagnosis.add_argument('--packet',required=True)
    diagnosis_view=actions.add_parser('inspect-diagnosis',help='Inspect an immutable diagnosis; no repair or execution')
    diagnosis_view.add_argument('--digest',required=True)
    diagnostic_prepare=actions.add_parser('prepare-diagnostic-trials',help='Prepare one exact controlled trial/experimental-package review packet; no authority')
    diagnostic_prepare.add_argument('--qualification',required=True)
    for name in ('authorize-diagnostic-trials','run-diagnostic-trials','inspect-diagnostic-trials','cancel-diagnostic-trials','recover-diagnostic-trials'):
        action=actions.add_parser(name,help='Separate explicit exact diagnostic batch action; consumed grants never resend')
        action.add_argument('--packet',required=True)
    for name in ('propose-scenarios-ai', 'propose-generation-ai'):
        ai = actions.add_parser(name, help='Provider proposal preparation; live dispatch disabled')
        ai.add_argument('--policy', required=True, help='Exact ProposalProviderPolicyV1 JSON; no credentials')
        ai.add_argument('--request-id', required=True)
        ai.add_argument('--dry-run-response', help='Explicit fake Groq response file; no network/SDK')
    for name in ('inspect-scenario-proposal', 'inspect-ai-proposal'):
        inspection = actions.add_parser(name)
        inspection.add_argument('--request-id')
    cancel_ai = actions.add_parser('cancel-ai-proposal')
    cancel_ai.add_argument('--request-id', required=True)
    model_init = actions.add_parser('init-model-effects', help='Initialize one synthetic HTTP qualification ledger')
    model_init.add_argument('--budget', required=True)
    model_prepare = actions.add_parser('prepare-scenario-effect', help='Freeze exact scenario wire for explicit grant review')
    model_prepare.add_argument('--policy', required=True)
    model_prepare.add_argument('--request-id', required=True)
    model_prepare.add_argument('--command-id', required=True)
    for name in ('grant-model-effect', 'cancel-model-effect', 'revoke-model-effect', 'recover-model-effect'):
        model = actions.add_parser(name, help='Local model-effect authority; real sends disabled')
        model.add_argument('--request-id', required=True)
        model.add_argument('--command-id', required=True)
        if name == 'grant-model-effect':
            model.add_argument('--grant-id', required=True)
            model.add_argument('--expires-at', required=True)
            model.add_argument('--disclosure-digest', required=True)
    model_simulate = actions.add_parser('simulate-scenario-effect', help='One admitted fake HTTP response; no network/key')
    model_simulate.add_argument('--request-id', required=True)
    model_simulate.add_argument('--response', required=True)
    model_inspect = actions.add_parser('inspect-model-effect')
    model_inspect.add_argument('--request-id', required=True)
    model_cost = actions.add_parser('settle-model-effect-cost', help='Explicit synthetic settlement evidence; never a real invoice')
    model_cost.add_argument('--request-id', required=True)
    model_cost.add_argument('--command-id', required=True)
    model_cost.add_argument('--receipt', required=True)
    v2_init = actions.add_parser('init-operational-model-effects', help='Explicit V2 ledger; offline HTTP qualification only')
    v2_init.add_argument('--budget', required=True)
    v2_init.add_argument('--deployment', required=True, help='Exact ModelDeploymentV2; no live attestation/key')
    v2_prepare = actions.add_parser('prepare-operational-scenario')
    v2_prepare.add_argument('--policy', required=True)
    v2_prepare.add_argument('--request-id', required=True)
    v2_prepare.add_argument('--command-id', required=True)
    for name in ('grant-operational-model-effect', 'cancel-operational-model-effect',
                 'revoke-operational-model-effect', 'recover-operational-model-effect', 'inspect-operational-model-effect'):
        action = actions.add_parser(name, help='V2 qualification authority only; real sends/key lookup disabled')
        action.add_argument('--request-id', required=True)
        if not name.startswith('inspect-'):
            action.add_argument('--command-id', required=True)
        if name.startswith('grant-'):
            action.add_argument('--grant-id', required=True)
            action.add_argument('--expires-at', required=True)
            action.add_argument('--disclosure-digest', required=True)
    v2_simulate = actions.add_parser('simulate-operational-scenario', help='V2 admission and fake HTTP, then pending M1 review')
    v2_simulate.add_argument('--request-id', required=True)
    v2_simulate.add_argument('--response', required=True)
    routing_init=actions.add_parser('init-routing-qualification',help='Provider-neutral V2 fixture header; no real provider authority')
    routing_init.add_argument('--budget',required=True)
    for name in ('prepare-scenario-route','authorize-fixture-route','grant-routed-attempt','inspect-scenario-route','simulate-scenario-route','cancel-scenario-route'):
        route=actions.add_parser(name,help='Explicit controlled-adapter routing qualification; no live sends or automatic grants')
        route.add_argument('--route-id',required=True)
        if name=='prepare-scenario-route':route.add_argument('--policy',required=True)
        if name=='authorize-fixture-route':route.add_argument('--budget',required=True)
        if name in ('authorize-fixture-route','grant-routed-attempt'):route.add_argument('--review-evidence',required=True)
        if name=='grant-routed-attempt':
            route.add_argument('--index',required=True,type=int)
            route.add_argument('--grant-id',required=True)
            route.add_argument('--disclosure-digest',required=True)
        if name=='simulate-scenario-route':route.add_argument('--fixture',required=True)
    native_prepare=actions.add_parser('prepare-native-scenario',help='Freeze native request with pinned local tokenizer/framing')
    native_prepare.add_argument('--policy',required=True)
    native_prepare.add_argument('--pins',required=True)
    native_prepare.add_argument('--request-id',required=True)
    native_prepare.add_argument('--command-id',required=True)
    native_prepare.add_argument('--grounding',help='Explicit compact grounded-scenario task profile; old preparation remains unchanged')
    for name in ('authorize-fixture-model-deployment','authorize-live-model-deployment','authorize-fixture-model-task','authorize-live-model-task'):
        issuer=actions.add_parser(name,help='Explicit trusted operator decision; never imports a grant document')
        issuer.add_argument('--request-id',required=True)
        issuer.add_argument('--authority-id',required=True)
        issuer.add_argument('--budget',required=True)
        issuer.add_argument('--review-evidence',required=True)
        issuer.add_argument('--command-id',required=True)
    native_grant=actions.add_parser('grant-native-model-effect')
    for name in ('request-id','grant-id','expires-at','disclosure-digest','command-id'):
        native_grant.add_argument('--'+name,required=True)
    native_fake=actions.add_parser('simulate-native-scenario',help='Admitted native fixture exchange, no environment access/network')
    native_fake.add_argument('--request-id',required=True)
    native_fake.add_argument('--response',required=True)
    native_send=actions.add_parser('send-native-scenario',help='Separate future operation; requires reviewed live authority and exact grant')
    native_send.add_argument('--request-id',required=True)
    inspect_file = actions.add_parser('inspect-file')
    inspect_file.add_argument('--path', required=True, help='Exact logical manifest path; never opened on the host')
    clear = actions.add_parser('clear-review-request', help='Clear a failed checkpoint intent; never undo a decision')
    clear.add_argument('--request-id', required=True)
    for name in ('review-baseline', 'review-plan', 'review-package'):
        review = actions.add_parser(name, help='Explicit decision on a displayed exact subject and sequences')
        review.add_argument('--subject', required=True)
        review.add_argument('--decision', required=True, choices=('approve', 'reject', 'revoke'))
        review.add_argument('--expected-sequence', required=True, type=int)
        review.add_argument('--request-id', required=True, help='Stable UUID; reuse unchanged after a crash')
        review.add_argument('--reason', required=True)
        if name != 'review-baseline':
            review.add_argument('--expected-m0-sequence', type=int)
    for name in ('status', 'inspect', 'resume', 'list', 'execute'):
        actions.add_parser(name)
    return root


def main(argv: list[str] | None = None) -> int:
    try:
        args = parser().parse_args(argv)
        if args.action == 'init':
            workspace = ProductWorkspace.initialize(args.workspace, args.reviewer, args.project_id)
            result = ProductWorkflow(workspace).status()
        elif args.action == 'inspect-application-profile':
            from app.core.application_adapters import inspect_profile
            result = inspect_profile(args.profile)
        else:
            workflow = ProductWorkflow(ProductWorkspace(args.workspace))
            if args.action == 'import-requirements':
                result = workflow.import_requirements(args.source, args.draft)
            elif args.action in ('prepare-domain-task','prepare-context-task','review-context-task','revoke-context-task'):
                from app.core.task_context import TaskContextService
                from app.core.baseline_files import read_bounded,write_export
                from app.core.generation_proposal import proposal_bytes,decode_provider_json
                service=TaskContextService(workflow.workspace)
                read=lambda path:decode_provider_json(read_bounded(path,1048576),1048576)
                if args.action=='prepare-domain-task':
                    result=service.prepare_analysis(read(args.request),read(args.evidence),read(args.assessment_policy),build_digest=args.build_digest)
                    write_export(args.output,proposal_bytes(result['binding']))
                elif args.action=='prepare-context-task':
                    result=service.prepare(read(args.request),read(args.applications) if args.applications else None,
                        build_digest=args.build_digest,source_free=read(args.source_free_evidence) if args.source_free_evidence else None)
                    write_export(args.output,proposal_bytes(result['binding']))
                elif args.action=='review-context-task':
                    result=service.review(read(args.binding),args.expected_digest,args.review_id,args.expected_m0_sequence,
                        args.expires_at,args.reason,workflow.workspace.reviews.local_context())
                    write_export(args.output,proposal_bytes(result['request']))
                else:result=service.revoke(read(args.request),args.reason,workflow.workspace.reviews.local_context())
            elif args.action=='prepare-domain-proposal':
                if bool(args.routing_policy)!=bool(args.route_id):raise ProductError('INVALID_ARGUMENTS')
                result=workflow.prepare_domain_proposal(args.request,policy_path=args.routing_policy,route_id=args.route_id)
            elif args.action=='simulate-domain-route':result=workflow.simulate_domain_route(args.route_id,args.fixture)
            elif args.action=='prepare-native-domain':result=workflow.prepare_native_domain(args.request,args.policy,args.pins,args.request_id,args.command_id)
            elif args.action in ('initialize-native-routing','authorize-native-experiment','close-native-experiment'):
                from app.core.native_routing import NativeRoutedEffects,decode
                from app.core.baseline_files import read_bounded
                if args.action=='initialize-native-routing':
                    service=NativeRoutedEffects.initialize(workflow.workspace,decode(read_bounded(args.budget)),deployment=decode(read_bounded(args.registry)))
                    result=dict(stage='native_routing_initialized',registry_digest=service.registry_digest,inference_authority=False)
                else:
                    service=NativeRoutedEffects(workflow.workspace)
                    result=service.close_experiment(args.reason,service.operator_context()) if args.action=='close-native-experiment' else service.authorize_experiment(decode(read_bounded(args.authorization)),service.operator_context())
            elif args.action=='run-native-route':result=workflow.run_native_route(args.request,args.task,preference=args.preference,quality_alternative=args.quality_alternative,rules_path=args.rules,grounding_path=args.grounding)
            elif args.action=='register-native-scenarios':result=workflow.register_native_scenarios(args.request_id)
            elif args.action=='acknowledge-native-rejection':
                from app.core.native_routing import NativeRoutedEffects
                service=NativeRoutedEffects(workflow.workspace)
                result=service.acknowledge_rejected_attempt(args.predecessor,args.successor,args.authorization_source_digest,args.reason,service.operator_context())
            elif args.action=='continue-native-rejection':
                result=workflow.continue_native_rejection(args.request_id)
            elif args.action=='record-native-quota':
                from app.core.native_routing import NativeRoutedEffects
                service=NativeRoutedEffects(workflow.workspace)
                with service._open() as con:health=service._health(con,args.deployment_id)
                result=service.health(args.deployment_id,cooldown_until=health['cooldown_until'],remaining_requests=health['remaining_requests'],reason=args.reason,request_token_ceiling=args.combined_token_ceiling,context=service.operator_context())
            elif args.action=='prepare-domain-trial':result=workflow.prepare_domain_trial(args.request,args.policy,args.output,args.pins)
            elif args.action in ('simulate-native-domain','send-native-domain'):result=workflow.native_domain(args.request_id,args.response if args.action=='simulate-native-domain' else None)
            elif args.action in ('inspect-domain-proposal','adjudicate-domain-proposal','export-domain-advisory'):
                from app.core.domain_understanding import DomainUnderstanding
                from app.core.baseline_files import read_bounded,write_export
                from app.core.generation_proposal import proposal_bytes,decode_provider_json
                service=DomainUnderstanding(workflow.workspace)
                if args.action=='inspect-domain-proposal':result=service.inspect(args.digest)
                elif args.action=='adjudicate-domain-proposal':
                    result=service.adjudicate(args.digest,args.expected_assessment,decode_provider_json(read_bounded(args.decisions)),args.reason,workflow.workspace.reviews.local_context())
                else:
                    result=service.advisory(args.digest);write_export(args.output,proposal_bytes(result))
            elif args.action == 'assemble-scenario-context':
                from app.core.baseline_files import write_export
                from app.core.generation_proposal import proposal_bytes
                result=workflow.prepare_scenario_context(args.request)
                write_export(args.output,proposal_bytes(result['manifest']))
            elif args.action == 'prepare-context-scenario-route':
                result=workflow.prepare_scenario_context(args.request,policy_path=args.policy,route_id=args.route_id,
                    grounding_path=args.grounding,rules_path=args.rules)
            elif args.action=='design-scenario-coverage':
                from app.core.baseline_files import write_export
                from app.core.generation_proposal import proposal_bytes
                result=workflow.design_scenario_coverage(args.facts)
                write_export(args.inventory_out,proposal_bytes(result.pop('inventory')))
                write_export(args.operator_candidate_out,proposal_bytes(result.pop('operator_candidate')))
                result.update(inventory_path=args.inventory_out,operator_candidate_path=args.operator_candidate_out)
            elif args.action == 'inspect-application':
                result = workflow.inspect_application(args.file)
            elif args.action == 'review-fixture-discovery':
                result = workflow.review_fixture_discovery(args.onboarding, args.scope, args.expected_digest, args.review_id)
            elif args.action == 'review-application-api':
                result=workflow.review_application_api(args.onboarding,args.scope,args.source_onboarding,args.setup_receipt,args.expected_digest,args.review_id)
            elif args.action == 'prepare-application-api':
                from app.core.baseline_files import write_export
                from app.baseline_contracts import canonical_bytes
                result=workflow.prepare_application_api(args.source_onboarding,args.setup_receipt)
                write_export(args.onboarding_out,canonical_bytes(result.pop('onboarding')))
                write_export(args.scope_out,canonical_bytes(result.pop('scope')))
            elif args.action=='register-scenario-coverage':
                result=workflow.register_scenario_coverage(args.inventory,args.mapping)
            elif args.action=='prepare-native-scenario':
                result=workflow.prepare_native_scenario(args.policy,args.pins,args.request_id,args.command_id,args.grounding)
            elif args.action in ('authorize-fixture-model-deployment','authorize-live-model-deployment','authorize-fixture-model-task','authorize-live-model-task','grant-native-model-effect'):
                from app.core.model_effects import OperationalModelEffects,decode
                from app.core.baseline_files import read_bounded
                service=OperationalModelEffects(workflow.workspace);context=service.operator_context()
                if args.action=='grant-native-model-effect':
                    service.grant_native(args.request_id,args.grant_id,args.expires_at,args.disclosure_digest,args.command_id,context)
                else:
                    issuer={'authorize-fixture-model-deployment':service.authorize_fixture_deployment,
                        'authorize-live-model-deployment':service.authorize_live_deployment,
                        'authorize-fixture-model-task':service.authorize_fixture_task,
                        'authorize-live-model-task':service.authorize_live_task}[args.action]
                    issuer(args.request_id,args.authority_id,decode(read_bounded(args.budget,16384)),
                        decode(read_bounded(args.review_evidence,16384)),args.command_id,context)
                result=service.inspect(args.request_id)
            elif args.action=='simulate-native-scenario':
                result=workflow.simulate_native_scenario(args.request_id,args.response)
            elif args.action=='send-native-scenario':
                result=workflow.send_native_scenario(args.request_id)
            elif args.action == 'init-operational-model-effects':
                from app.core.model_effects import OperationalModelEffects, decode
                from app.core.baseline_files import read_bounded
                service = OperationalModelEffects.initialize(workflow.workspace, decode(read_bounded(args.budget, 16384)),
                    deployment=decode(read_bounded(args.deployment, 16384)))
                result = dict(store_id=service.store_id, domain=service.domain, live_dispatch='disabled')
            elif args.action == 'prepare-operational-scenario':
                result = workflow.prepare_model_effect(args.policy, args.request_id, args.command_id, operational=True)
            elif args.action == 'simulate-operational-scenario':
                result = workflow.simulate_model_effect(args.request_id, args.response, operational=True)
            elif args.action in ('grant-operational-model-effect', 'cancel-operational-model-effect',
                                 'revoke-operational-model-effect', 'recover-operational-model-effect',
                                 'inspect-operational-model-effect'):
                from app.core.model_effects import OperationalModelEffects
                service = OperationalModelEffects(workflow.workspace)
                context = service.operator_context()
                if args.action.startswith('grant-'):
                    service.grant(args.request_id, args.grant_id, args.expires_at, args.disclosure_digest, args.command_id, context)
                elif args.action.startswith(('cancel-', 'revoke-')):
                    service.stop(args.request_id, args.command_id, context, revoke=args.action.startswith('revoke-'))
                elif args.action.startswith('recover-'):
                    service.recover(args.request_id, args.command_id, context)
                result = service.inspect(args.request_id)
            elif args.action == 'init-model-effects':
                from app.core.model_effects import ModelEffects, decode
                from app.core.baseline_files import read_bounded
                service = ModelEffects.initialize(workflow.workspace, decode(read_bounded(args.budget, 16384)))
                result = dict(store_id=service.store_id, domain='synthetic_http_qualification', live_dispatch='disabled')
            elif args.action == 'init-routing-qualification':
                from app.core.model_routing import RoutedModelEffects
                from app.core.baseline_files import read_bounded
                from app.core.model_effects import decode
                service=RoutedModelEffects.initialize(workflow.workspace,decode(read_bounded(args.budget,16384)),deployment=dict(schema_version=2,profile='routing_fixture_v1'))
                result=dict(store_id=service.store_id,provenance='controlled_adapters_only',live_dispatch='disabled')
            elif args.action == 'prepare-scenario-route':
                result=workflow.prepare_routed_scenarios(args.policy,args.route_id)
            elif args.action == 'simulate-scenario-route':
                result=workflow.simulate_routed_scenarios(args.route_id,args.fixture)
            elif args.action in ('authorize-fixture-route','grant-routed-attempt','inspect-scenario-route','cancel-scenario-route'):
                from app.core.model_routing import RoutedModelEffects
                from app.core.baseline_files import read_bounded
                from app.core.model_effects import decode
                service=RoutedModelEffects(workflow.workspace);context=service.operator_context()
                if args.action=='authorize-fixture-route':service.authorize_route(args.route_id,decode(read_bounded(args.budget,16384)),decode(read_bounded(args.review_evidence,16384)),context)
                elif args.action=='grant-routed-attempt':service.grant_attempt(args.route_id,args.index,args.grant_id,args.disclosure_digest,decode(read_bounded(args.review_evidence,16384)),context)
                elif args.action=='cancel-scenario-route':service.cancel_route(args.route_id,context)
                result=service.inspect_route(args.route_id)
            elif args.action == 'prepare-scenario-effect':
                result = workflow.prepare_model_effect(args.policy, args.request_id, args.command_id)
            elif args.action == 'simulate-scenario-effect':
                result = workflow.simulate_model_effect(args.request_id, args.response)
            elif args.action in ('grant-model-effect', 'cancel-model-effect', 'revoke-model-effect',
                                  'recover-model-effect', 'inspect-model-effect', 'settle-model-effect-cost'):
                from app.core.model_effects import ModelEffects
                service = ModelEffects(workflow.workspace)
                context = service.operator_context()
                if args.action == 'grant-model-effect':
                    service.grant(args.request_id, args.grant_id, args.expires_at, args.disclosure_digest,
                                  args.command_id, context)
                elif args.action in ('cancel-model-effect', 'revoke-model-effect'):
                    service.stop(args.request_id, args.command_id, context, revoke=args.action == 'revoke-model-effect')
                elif args.action == 'recover-model-effect':
                    service.recover(args.request_id, args.command_id, context)
                elif args.action == 'settle-model-effect-cost':
                    from app.core.baseline_files import read_bounded
                    service.settle_cost(args.request_id, read_bounded(args.receipt, 16384), args.command_id, context)
                result = service.inspect(args.request_id)
            elif args.action == 'submit-scenarios':
                result = workflow.submit_scenarios(args.file)
            elif args.action == 'propose-generation':
                result = workflow.propose_generation(args.file)
            elif args.action == 'compile-api-package':
                result = workflow.compile_api_package(args.environment, args.out)
            elif args.action == 'prepare-api-execution':
                result = workflow.prepare_api_execution(args.qualification,args.package)
            elif args.action == 'diagnose-api-run':
                result = workflow.diagnose_api_run(args.packet)
            elif args.action == 'inspect-diagnosis':
                result = workflow.inspect_diagnosis(args.digest)
            elif args.action == 'prepare-diagnostic-trials':
                result = workflow.prepare_diagnostic_trials(args.qualification)
            elif args.action in ('authorize-diagnostic-trials','run-diagnostic-trials','inspect-diagnostic-trials','cancel-diagnostic-trials','recover-diagnostic-trials'):
                result = workflow.diagnostic_trials(args.action.split('-')[0],args.packet)
            elif args.action == 'authorize-api-execution':
                result = workflow.authorize_api_execution(args.packet)
            elif args.action == 'run-api-package':
                result = workflow.run_api_package(args.packet)
            elif args.action == 'inspect-api-run':
                result = workflow.inspect_api_run(args.packet)
            elif args.action == 'cancel-api-run':
                result = workflow.cancel_api_run(args.packet)
            elif args.action == 'recover-api-run':
                result = workflow.recover_api_run(args.packet)
            elif args.action in ('propose-scenarios-ai', 'propose-generation-ai'):
                task = 'scenarios' if args.action == 'propose-scenarios-ai' else 'automation'
                result = workflow.propose_ai(task, args.policy, args.request_id, dry_run_response=args.dry_run_response)
            elif args.action in ('inspect-scenario-proposal', 'inspect-ai-proposal'):
                result = workflow.inspect_ai_proposal(args.request_id, scenarios_only=args.action == 'inspect-scenario-proposal')
            elif args.action == 'cancel-ai-proposal':
                result = workflow.cancel_ai_proposal(args.request_id)
            elif args.action == 'inspect-file':
                result = workflow.inspect_file(args.path)
            elif args.action == 'clear-review-request':
                result = workflow.clear_review_request(args.request_id)
            elif args.action.startswith('review-'):
                kind = args.action.removeprefix('review-')
                command = dict(schema_version=1, project_id=workflow.workspace.binding.project.project_id,
                    subject_digest=args.subject, decision=args.decision, expected_sequence=args.expected_sequence,
                    request_id=args.request_id)
                if kind == 'baseline':
                    command['reason'] = args.reason
                else:
                    command.update(kind=kind, note=args.reason, expected_m0_sequence=args.expected_m0_sequence)
                result = workflow.review(kind, command)
            elif args.action == 'resume':
                result = workflow.resume()
            elif args.action == 'list':
                result = workflow.list_checkpoints()
            else:
                result = workflow.status(inspect=args.action == 'inspect')
                if args.action == 'execute':
                    result.update(outcome='execution_disabled', code='WORKER_UNQUALIFIED')
                    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
                    return 3
        # ASCII JSON escapes terminal controls, bidi/unicode and all untrusted text.
        print(json.dumps(result, ensure_ascii=True, sort_keys=True))
        if args.action in ('propose-scenarios-ai', 'propose-generation-ai'):
            outcome = result['ai_proposal']['outcome']
            if outcome and outcome['status'] != 'candidate':
                return 3 if outcome['status'] == 'blocked' else 2
        if args.action in ('simulate-scenario-effect', 'simulate-operational-scenario','simulate-native-scenario','send-native-scenario') and result['model_effect']['state']['status'] != 'candidate':
            return 2
        if args.action=='simulate-scenario-route' and result['routing']['result']['outcome']!='CANDIDATE_REQUIRES_HUMAN_REVIEW':return 2
        if args.action in ('simulate-native-domain','send-native-domain') and result['stage']!='domain_review_required':return 2
        return 0
    except (ProductError, M0Error, PlanError, ArtifactError, ReviewError) as exc:
        print(json.dumps({'error': exc.as_dict()}, ensure_ascii=True, sort_keys=True))
        return 2
    except (OSError, ValueError):
        print(json.dumps({'error': {'source': 'product', 'code': 'LOCAL_IO_FAILURE'}}))
        return 2
    except sqlite3.Error:
        print(json.dumps({'error': {'source': 'product', 'code': 'CHECKPOINT_FAILURE'}}))
        return 2
    except (KeyboardInterrupt, EOFError):
        print(json.dumps({'error': {'source': 'product', 'code': 'CANCELLED_NO_APPROVAL'}}))
        return 130


if __name__ == '__main__':
    sys.exit(main())
