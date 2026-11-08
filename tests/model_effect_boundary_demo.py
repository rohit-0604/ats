"""Continue a disposable exact-C36 project through V2 and restart, using fake HTTP."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.core.model_effects import OperationalModelEffects
from app.core.product_workspace import ProductWorkspace
from app.core.groq_proposal_transport import GroqOneShotTransport
from app.generation_contracts import GenerationError
from model_effect_boundary_support import budget, deployment, policy
from provider_proposal_support import FIXTURES, envelope, scenario_proposal, policy as synthetic_policy
from test_model_effects import budget as synthetic_budget

ROOT=Path(__file__).resolve().parents[1]
BASE='008c5a71f51b0639a3b0b3178bd5d16cd09de52d'
PROJECT='346b212a-b9e1-4582-9ae2-989fc4296a4a'


def demonstrate():
    steps=[]
    with tempfile.TemporaryDirectory(prefix='ats_v2_model_demo_') as directory:
        parent=Path(directory);workspace=parent/'existing-project';old=parent/'c36-runtime'
        (old/'app/core').mkdir(parents=True)
        for namespace in ('app','app/core'):
            (old/namespace/'__init__.py').write_text('__path__.append('+repr(str(ROOT/namespace))+')\n',encoding='utf-8')
        for name in ('app/product_cli.py','app/product_contracts.py','app/model_effect_contracts.py',
                'app/core/product_workspace.py','app/core/product_workflow.py','app/core/model_effects.py',
                'app/core/groq_proposal_transport.py'):
            (old/name).write_bytes(subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,timeout=15))
        def call(*args,legacy=False):
            process=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(workspace),
                *map(str,args)],cwd=old if legacy else ROOT,capture_output=True,text=True,timeout=45)
            assert process.returncode==0,(args[0],process.stdout,process.stderr)
            result=json.loads(process.stdout)
            steps.append(dict(command=args[0],stage=result.get('stage')))
            return result
        def write(name,value):
            path=parent/name;path.write_bytes(proposal_bytes(value));return path
        call('init','--reviewer','Synthetic first-call operator','--project-id',PROJECT,legacy=True)
        imported=call('import-requirements','--source',FIXTURES/'cart_source.json',
            '--draft',FIXTURES/'cart_baseline_draft.json',legacy=True)
        call('review-baseline','--subject',imported['baseline_digest'],'--decision','approve',
            '--expected-sequence',imported['baseline_review']['project_sequence'],'--request-id',uuid4(),
            '--reason','Explicit synthetic baseline approval',legacy=True)
        before=call('inspect',legacy=True)
        expires=(datetime.now(timezone.utc)+timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
        call('init-model-effects','--budget',write('v1-budget.json',synthetic_budget()),legacy=True)
        old_rid=str(uuid4())
        old_request=call('prepare-scenario-effect','--policy',write('v1-policy.json',synthetic_policy()),
            '--request-id',old_rid,'--command-id',uuid4(),legacy=True)
        call('grant-model-effect','--request-id',old_rid,'--grant-id',uuid4(),'--expires-at',expires,
            '--disclosure-digest',old_request['request']['disclosure_digest'],'--command-id',uuid4(),legacy=True)
        prior_files={name:workspace.joinpath(name).read_bytes() for name in ('project.json','model-effects.json','model-effects.sqlite3')}
        prior_checkpoints={c['checkpoint_id'] for c in call('list',legacy=True)['checkpoints']}
        call('init-operational-model-effects','--budget',write('v2-budget.json',budget()),
            '--deployment',write('v2-deployment.json',deployment()))
        rid=str(uuid4())
        prepared=call('prepare-operational-scenario','--policy',write('v2-policy.json',policy()),
            '--request-id',rid,'--command-id',uuid4())
        call('grant-operational-model-effect','--request-id',rid,'--grant-id',uuid4(),'--expires-at',expires,
            '--disclosure-digest',prepared['request']['disclosure_digest'],'--command-id',uuid4())
        response=write('v2-response.json',envelope(scenario_proposal(before['baseline']),model=deployment()['model_id']))
        result=call('simulate-operational-scenario','--request-id',rid,'--response',response)
        assert result['stage']=='plan_review_required' and not result['plan_review']['plan_review_effective']
        restarted=call('resume')
        replay=call('simulate-operational-scenario','--request-id',rid,'--response',response)
        assert restarted['plan_digest']==replay['plan_digest']==result['plan_digest']
        final=call('inspect-operational-model-effect','--request-id',rid)
        assert final['state']['consumed']['model_calls']==1
        assert final['state']['held']['cost_microunits']==10000
        assert final['state']['usage']['billed_cost_microusd'] is None
        assert all(workspace.joinpath(name).read_bytes()==raw for name,raw in prior_files.items())
        assert prior_checkpoints<={c['checkpoint_id'] for c in call('list')['checkpoints']}
        assert before['thread_id']==result['thread_id'] and before['baseline_digest']==result['baseline_digest']
        service=OperationalModelEffects(ProductWorkspace(workspace))
        denied=[]
        with patch.object(GroqOneShotTransport,'_resolve_credential',side_effect=AssertionError('credential access')) as resolver:
            for action in (lambda:service.send(rid,service.operator_context()),lambda:GroqOneShotTransport().send()):
                try:
                    action()
                except GenerationError as error:
                    denied.append(error.code)
            assert resolver.call_count==0
        assert denied==['LIVE_OPERATION_NOT_AUTHORIZED']*2
        assert not list(workspace.rglob('*.ts'))
        wire=prepared['prepared_wire'];user=json.loads(wire['messages'][1]['content'])
        manifest={name:dict(bytes=len(raw),digest=proposal_digest(raw)) for name,raw in (
            ('wire',proposal_bytes(wire)),('system',wire['messages'][0]['content'].encode()),
            ('user',wire['messages'][1]['content'].encode()),('schema',proposal_bytes(user['response_schema'])))}
        return dict(parent_checkpoint=BASE,steps=steps,prior_checkpoints_preserved=len(prior_checkpoints),
            prior_v1_files_unchanged=True,project_id=PROJECT,final_stage=restarted['stage'],
            consumed=final['state']['consumed'],held=final['state']['held'],
            provenance='operational_http_mock',billed_cost=None,external_calls=0,credential_resolution_attempts=0,
            live_denials=denied,manifest=manifest,execution='disabled',live_dispatch='disabled')


if __name__=='__main__':
    print(json.dumps(demonstrate(),sort_keys=True))
