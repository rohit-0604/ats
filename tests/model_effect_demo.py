"""Separate-process operator demo continuing the exact C35 product checkpoint."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.generation_proposal import proposal_bytes
from app.lifecycle_contracts import UsageV1
from provider_proposal_support import FIXTURES, envelope, policy, scenario_proposal

ROOT = Path(__file__).resolve().parents[1]
BASE = 'ed884cfdc8fec61f0e5c9ae6b309b7d5d9752142'
PROJECT = '346b212a-b9e1-4582-9ae2-989fc4296a4a'


def demonstrate():
    steps = []
    with tempfile.TemporaryDirectory(prefix='ats_model_effect_demo_') as directory:
        parent = Path(directory)
        workspace = parent/'existing-project'
        old = parent/'c35-runtime'
        (old/'app/core').mkdir(parents=True)
        for namespace in ('app','app/core'):
            (old/namespace/'__init__.py').write_text('__path__.append('+repr(str(ROOT/namespace))+')\n', encoding='utf-8')
        for name in ('app/product_cli.py','app/product_contracts.py','app/core/product_workspace.py','app/core/product_workflow.py'):
            (old/name).write_bytes(subprocess.check_output(['git','show',BASE+':'+name], cwd=ROOT, timeout=15))
        def call(*args, legacy=False):
            process = subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(workspace),
                *map(str,args)], cwd=old if legacy else ROOT, capture_output=True, text=True, timeout=45)
            assert process.returncode == 0, (args[0], process.stdout, process.stderr)
            result = json.loads(process.stdout)
            steps.append(dict(command=args[0], stage=result.get('stage'), live_dispatch=result.get('live_dispatch')))
            return result
        def write(name, value):
            path = parent/name
            path.write_bytes(proposal_bytes(value))
            return path
        call('init','--reviewer','Synthetic operator','--project-id',PROJECT,legacy=True)
        state = call('import-requirements','--source',FIXTURES/'cart_source.json',
                     '--draft',FIXTURES/'cart_baseline_draft.json',legacy=True)
        call('review-baseline','--subject',state['baseline_digest'],'--decision','approve',
            '--expected-sequence',state['baseline_review']['project_sequence'],'--request-id',uuid4(),
            '--reason','Explicit synthetic baseline review',legacy=True)
        before = call('inspect',legacy=True)
        binding = workspace.joinpath('project.json').read_bytes()
        old_checkpoints = {c['checkpoint_id'] for c in call('list',legacy=True)['checkpoints']}
        expires = (datetime.now(timezone.utc)+timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        budget = dict(schema_version=1, expires_at=expires, caps=UsageV1(model_calls=1,
            input_tokens=16384, output_tokens=8192, runtime_ms=60000, cost_microunits=1000000).model_dump())
        call('init-model-effects','--budget',write('budget.json',budget))
        request_id = str(uuid4())
        prepared = call('prepare-scenario-effect','--policy',write('policy.json',policy()),
                        '--request-id',request_id,'--command-id',uuid4())
        call('grant-model-effect','--request-id',request_id,'--command-id',uuid4(),'--grant-id',uuid4(),
             '--expires-at',expires,'--disclosure-digest',prepared['request']['disclosure_digest'])
        response = write('fake-response.json',envelope(scenario_proposal(before['baseline'])))
        result = call('simulate-scenario-effect','--request-id',request_id,'--response',response)
        assert result['stage'] == 'plan_review_required'
        assert not result['plan_review']['plan_review_effective']
        receipt = call('inspect-model-effect','--request-id',request_id)
        assert receipt['state']['usage']['provenance'] == 'synthetic_http_claim'
        assert receipt['state']['usage']['billed_cost_microusd'] is None
        assert receipt['state']['held']['cost_microunits'] == 1000000
        restarted = call('resume')
        assert restarted['plan_digest'] == result['plan_digest']
        replay = call('simulate-scenario-effect','--request-id',request_id,'--response',response)
        assert replay['plan_digest'] == result['plan_digest']
        cost_receipt = write('synthetic-cost-receipt.json', dict(schema_version=1, request_id=request_id,
            response_digest=receipt['state']['usage']['response_digest'], cost_microusd=6,
            currency='USD', provenance='synthetic_settlement_receipt'))
        settled = call('settle-model-effect-cost','--request-id',request_id,'--receipt',cost_receipt,
                       '--command-id',uuid4())
        assert settled['state']['consumed']['cost_microunits'] == 6
        assert settled['state']['held']['cost_microunits'] == 0
        assert settled['state']['usage']['billed_cost_microusd'] is None
        assert workspace.joinpath('project.json').read_bytes() == binding
        assert before['thread_id'] == result['thread_id'] and before['project_id'] == result['project_id']
        current_checkpoints = {c['checkpoint_id'] for c in call('list')['checkpoints']}
        assert old_checkpoints <= current_checkpoints
        assert restarted['execution'] == 'disabled' and receipt['live_dispatch'] == 'disabled'
        assert not list(workspace.rglob('*.ts'))
        return dict(parent_checkpoint=BASE, steps=steps, prior_checkpoints_preserved=len(old_checkpoints),
            final_stage=restarted['stage'], consumed=settled['state']['consumed'], held=settled['state']['held'],
            initial_cost_hold_microusd=receipt['state']['held']['cost_microunits'], synthetic_settled_cost_microusd=6,
            provenance='synthetic_http_claim', billed_cost=None, external_calls=0,
            live_dispatch='disabled', execution='disabled')


if __name__ == '__main__':
    print(json.dumps(demonstrate(), sort_keys=True))
