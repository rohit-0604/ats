"""Exact-C37 temporary project continued through C38 native fixtures, no real grant."""
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.core.generation_proposal import proposal_bytes
from app.core.product_workspace import ProductWorkspace
from app.core.model_effects import OperationalModelEffects
from native_model_support import make_assets,native_budget,review_evidence
from model_effect_boundary_support import policy,budget,deployment
from provider_proposal_support import FIXTURES,envelope,scenario_proposal
from test_model_effects import budget as v1_budget,expiry
from provider_proposal_support import policy as v1_policy
from app.generation_contracts import ProposalProviderPolicyV1

ROOT=Path(__file__).resolve().parents[1]
BASE='558ced62cb76e462cda456f6e1aadbe316ec70f9'
PROJECT='346b212a-b9e1-4582-9ae2-989fc4296a4a'


def demonstrate():
    steps=[]
    with tempfile.TemporaryDirectory(prefix='ats_c38_native_') as directory:
        parent=Path(directory);root=parent/'existing-project';old=parent/'c37-runtime'
        (old/'app/core').mkdir(parents=True)
        for namespace in ('app','app/core'):
            (old/namespace/'__init__.py').write_text('__path__.append('+repr(str(ROOT/namespace))+')\n',encoding='utf-8')
        for name in ('app/product_cli.py','app/product_contracts.py','app/model_effect_contracts.py',
                'app/core/product_workspace.py','app/core/product_workflow.py','app/core/model_effects.py',
                'app/core/groq_proposal_transport.py'):
            (old/name).write_bytes(subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,timeout=15))
        def write(name,value):
            path=parent/name;path.write_bytes(proposal_bytes(value));return path
        def call(*args,legacy=False,expected=0):
            command=[sys.executable,'-B',str(ROOT/'tests/native_cli_process.py')]
            if legacy:command+=['--overlay',str(old)]
            process=subprocess.run([*command,'--workspace',str(root),*map(str,args)],cwd=ROOT,
                capture_output=True,text=True,timeout=45)
            assert process.returncode==expected,(args[0],process.stdout,process.stderr)
            assert not process.stderr,(args[0],process.stderr)
            result=json.loads(process.stdout);steps.append(dict(command=args[0],exit=expected,stage=result.get('stage')))
            return result
        call('init','--reviewer','Synthetic C38 operator','--project-id',PROJECT,legacy=True)
        imported=call('import-requirements','--source',FIXTURES/'cart_source.json',
            '--draft',FIXTURES/'cart_baseline_draft.json',legacy=True)
        call('review-baseline','--subject',imported['baseline_digest'],'--decision','approve',
            '--expected-sequence',imported['baseline_review']['project_sequence'],'--request-id',uuid4(),
            '--reason','Synthetic explicit baseline review',legacy=True)
        before=call('inspect',legacy=True)
        call('init-model-effects','--budget',write('v1-budget.json',v1_budget()),legacy=True)
        call('init-operational-model-effects','--budget',write('v2-budget.json',budget()),
            '--deployment',write('deployment.json',deployment()),legacy=True)
        legacy_id=str(uuid4())
        prepared=call('prepare-operational-scenario','--policy',write('policy.json',policy()),
            '--request-id',legacy_id,'--command-id',uuid4(),legacy=True)
        call('grant-operational-model-effect','--request-id',legacy_id,'--grant-id',uuid4(),
            '--expires-at',expiry(1800),'--disclosure-digest',prepared['request']['disclosure_digest'],
            '--command-id',uuid4(),legacy=True)
        binding=root.joinpath('project.json').read_bytes();v1=root.joinpath('model-effects.sqlite3').read_bytes()
        sidecar=root.joinpath('model-effects-v2.json').read_bytes()
        with closing(sqlite3.connect(root/'model-effects-v2.sqlite3')) as con:
            original={table:con.execute('SELECT * FROM '+table).fetchall() for table in (
                'metadata','requests','grants','states','receipts','commands','events')}
        checkpoints={c['checkpoint_id'] for c in call('list',legacy=True)['checkpoints']}
        workspace=ProductWorkspace(root);service=OperationalModelEffects(workspace)
        wire,_=service._prepare_wire(ProposalProviderPolicyV1.model_validate(policy()),workspace.snapshot(before['baseline_digest']))
        pins=make_assets(workspace,wire)
        rid=str(uuid4())
        prepared=call('prepare-native-scenario','--policy',parent/'policy.json','--pins',write('pins.json',pins),
            '--request-id',rid,'--command-id',uuid4())
        call('authorize-fixture-model-deployment','--request-id',rid,'--authority-id',uuid4(),
            '--budget',write('native-budget.json',native_budget()),'--review-evidence',write('review.json',review_evidence()),'--command-id',uuid4())
        call('grant-native-model-effect','--request-id',rid,'--grant-id',uuid4(),'--expires-at',expiry(1800),
            '--disclosure-digest',prepared['request']['disclosure_digest'],'--command-id',uuid4())
        response=write('response.json',envelope(scenario_proposal(before['baseline']),model=deployment()['model_id']))
        result=call('simulate-native-scenario','--request-id',rid,'--response',response)
        restarted=call('resume');replay=call('simulate-native-scenario','--request-id',rid,'--response',response)
        assert result['stage']=='plan_review_required' and not result['plan_review']['plan_review_effective']
        assert result['plan_digest']==restarted['plan_digest']==replay['plan_digest']
        denied=call('send-native-scenario','--request-id',rid,expected=2)
        assert denied['error']['code']=='LIVE_OPERATION_NOT_AUTHORIZED'
        final=call('inspect-operational-model-effect','--request-id',rid)
        assert final['state']['consumed']['model_calls']==1
        assert final['state']['usage']['provenance']=='mock_native'
        assert final['state']['held']['cost_microunits']==10000
        assert final['native_authority']['domain']=='fixture_native_once'
        assert root.joinpath('project.json').read_bytes()==binding and root.joinpath('model-effects.sqlite3').read_bytes()==v1
        assert root.joinpath('model-effects-v2.json').read_bytes()==sidecar
        with closing(sqlite3.connect(root/'model-effects-v2.sqlite3')) as con:
            for table,rows in original.items():
                current=con.execute('SELECT * FROM '+table).fetchall()
                assert all(row in current for row in rows),(table,'old qualification row changed')
        assert checkpoints<={c['checkpoint_id'] for c in call('list')['checkpoints']}
        assert result['thread_id']==before['thread_id'] and result['baseline_digest']==before['baseline_digest']
        assert not list(root.rglob('*.ts'))
        return dict(parent=BASE,steps=steps,old_checkpoints_preserved=len(checkpoints),v1_unchanged=True,
            v2_identity_and_qualification_rows_preserved=True,stage=restarted['stage'],execution='disabled',
            native_authority='fixture_native_once',real_grants_issued=0,real_key_lookups=0,external_provider_calls=0,
            wire_digest=prepared['request']['wire_digest'],input_bound=prepared['request']['input_bound']['input_tokens_upper'],
            token_provenance='synthetic_fixture',held_cost_microusd=10000,billed_cost=None)


if __name__=='__main__':print(json.dumps(demonstrate(),sort_keys=True))
