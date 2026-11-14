"""Prepare one real product acceptance task. No inference or target execution.

Fresh M0/task/operator authority is delegated by the supplied user request. M1 and
M2 remain pending human review. Historical stores, grants and holds are not copied.
"""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from app.core.task_context import TaskContextService
from app.core.native_routing import NativeRoutedEffects
from app.context_contracts import ContextRequestV1
from app.native_routing_contracts import ExperimentBudget, NativeRegistry


def prepare(output, registry_path, authorization_source, token_assets, groq_request_token_ceiling, quota_evidence_reference):
    output = (ROOT / output).resolve()
    if output.exists() or not output.is_relative_to((ROOT/'tmp').resolve()):
        raise ValueError('Fresh output under tmp required')
    source = Path(authorization_source).read_bytes()
    text = source.decode('utf-8-sig')
    if not all(s in text for s in ('Up to 12 real free-tier inference requests',
                                  '80,000 combined provider-reported tokens',
                                  'Maximum two model attempts per task',
                                  'No paid endpoints')):
        raise ValueError('Exact bounded product-delivery authorization required')
    registry = NativeRegistry.model_validate_json(Path(registry_path).read_bytes())
    if (type(groq_request_token_ceiling) is not int or not 1<=groq_request_token_ceiling<=1048576
            or quota_evidence_reference!='https://console.groq.com/docs/rate-limits'):
        raise ValueError('Explicit current official free-plan request quota evidence required')
    output.mkdir(parents=True)
    save = lambda name, value: (output/name).write_bytes(proposal_bytes(value))
    draft = json.loads((ROOT/'examples/realworld/article-ownership/baseline.draft.json').read_bytes())
    source_path = ROOT/'examples/realworld/article-ownership/source-pack.json'
    # Existing approved requirement/oracle identities remain byte-for-byte.
    workspace = ProductWorkspace.initialize(output/'project',
        'Delegated local operator: public-only product delivery; human M1/M2 pending', draft['project_id'])
    flow = ProductWorkflow(workspace)
    status = flow.import_requirements(str(source_path), str(ROOT/'examples/realworld/article-ownership/baseline.draft.json'))
    flow.review('baseline', dict(schema_version=1, project_id=draft['project_id'],
        subject_digest=status['baseline_digest'], decision='approve', expected_sequence=0,
        request_id=str(uuid4()), reason='New explicit user delegation; unchanged previously reviewed RealWorld public baseline. No scenario/package approval or execution.'))
    stamp = datetime.now(timezone.utc)
    expires = (stamp+timedelta(hours=4)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
    grounding = json.loads((ROOT/'docs/realworld/scenario-intent-20261110/grounding.json').read_bytes())
    assert grounding['selection']['baseline_digest'] == status['baseline_digest']
    save('intent-grounding.json', grounding)
    request = ContextRequestV1(schema_version=1, task_id=str(uuid4()), task_type='scenario_generation',
        subject=dict(project_id=draft['project_id'], application_id='realworld-article-v1',
            environment_id='proposed-disposable-realworld',tenant_id='local-public-product-trial',
            actor_ids=['a','b'],resource_ids=['owned-resource']),
        baseline_digest=status['baseline_digest'], selected_criterion_ids=grounding['selected_criterion_ids'],
        source_pins=[],exact_source_ids=[],required_source_ids=[],verified_evidence_digests=[],
        allowed_data_classes=['public_synthetic'], as_of=stamp.strftime('%Y-%m-%dT%H:%M:%S.%fZ'),
        max_age_seconds=2592000,chunk_bytes=4096,
        models=[dict(provider_id=p.provider_id,model_id=p.model_id,deployment_id=p.deployment_id,
            context_tokens=p.context_tokens,input_tokens=32768,output_tokens=p.output_tokens,
            framing_reserve=p.framing_reserve) for p in registry.deployments])
    tasks = TaskContextService(workspace)
    pending = tasks.prepare(request,build_digest='sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b')
    review = tasks.review(pending['binding'],pending['binding_digest'],str(uuid4()),
        pending['baseline_project_sequence'],expires,
        'Delegated public model task/disclosure only; exact actor/resource graph and unchanged seven selected criteria; M1/M2 human decisions pending.',workspace.reviews.local_context())
    save('request.json',review['request'])
    groq = next(p for p in registry.deployments if p.provider_id=='groq')
    for name,expected in [('groq-tokenizer.json',groq.tokenizer_digest),('groq-framing.json',groq.framing_digest)]:
        raw = (Path(token_assets)/name).read_bytes()
        if proposal_digest(raw)!=expected:raise ValueError('Pinned public token asset mismatch')
        workspace.path(name).write_bytes(raw)
    # Individual and combined caps are enforced by V2, including unresolved holds.
    budget = ExperimentBudget(caps=dict(model_calls=12,input_tokens=62000,output_tokens=18000,
        runtime_ms=360000,cost_microunits=120000),expires_at=expires)
    save('budget.json',budget)
    service = NativeRoutedEffects.initialize(workspace,budget,deployment=registry)
    authorization = dict(schema_version=2,authorization_id=str(uuid4()),source_request_digest=proposal_digest(source),
        registry_digest=service.registry_digest,budget_digest=proposal_digest(proposal_bytes(budget)),
        expires_at=expires,max_calls=12,max_combined_tokens=80000,domain='live_native_routing')
    service.authorize_experiment(authorization,service.operator_context())
    service.health(groq.deployment_id,cooldown_until='',remaining_requests=None,
        request_token_ceiling=groq_request_token_ceiling,
        reason='Operator reviewed current combined-token request ceiling: '+quota_evidence_reference,
        context=service.operator_context())
    save('authorization.json',authorization)
    source_hashes = {p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
        for folder,pattern in [('app','*.py'),('app/templates','*.txt')]
        for p in (ROOT/folder).rglob(pattern)}
    save('prepared.json',dict(workspace=str(workspace.root),task_id=request.task_id,
        baseline_digest=status['baseline_digest'],source_request_digest=proposal_digest(source),
        max_calls=12,max_combined_tokens=80000,max_paid_spend=0,source_hashes=source_hashes,
        model_calls=0,human_scenario_review=False,human_package_review=False,target_authority=False))
    save('benchmark.json',dict(schema_version=1,workspace=str(workspace.root),requests=[dict(
        case_id='realworld-reviewed-ownership-intent',task='scenarios',request=str(output/'request.json'),
        grounding=str(output/'intent-grounding.json'),quality_alternative=True,preference='groq-oss20-public')],
        source_request_digest=proposal_digest(source),public_only=True,single_shared_V2_ledger=True,
        labels='Unchanged reviewed source/oracle catalog; deterministic compiler assessment separate from model; human scenario/package decisions pending.'))
    return dict(output=str(output),task_id=request.task_id,model_calls=0,target_effects=0,
        max_calls=12,max_combined_tokens=80000,paid_spend_authorized=0)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('output','registry','authorization-source','token-assets'):parser.add_argument('--'+name,required=True)
    parser.add_argument('--groq-request-token-ceiling',type=int,required=True)
    parser.add_argument('--quota-evidence-reference',required=True)
    args=parser.parse_args()
    print(json.dumps(prepare(args.output,args.registry,args.authorization_source,args.token_assets,args.groq_request_token_ceiling,args.quota_evidence_reference)))
