"""Trusted offline CLI demonstration. Reads authored bytes; no LLM/Node/browser."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langgraph.checkpoint.sqlite import SqliteSaver
from provider_proposal_support import FIXTURES, automation_proposal, envelope, policy, scenario_proposal
from product_package_support import ROOT, wire

BASE='9345ea4c0826acdceb5be3d2b3de587554dd9be2'
PROJECT='346b212a-b9e1-4582-9ae2-989fc4296a4a'


def demonstrate():
    steps=[]
    with tempfile.TemporaryDirectory(prefix='ats_provider_demo_') as directory:
        parent=Path(directory);workspace=parent/'existing-project';old=parent/'c34_runtime'
        (old/'app/core').mkdir(parents=True)
        for namespace in ('app','app/core'):
            (old/namespace/'__init__.py').write_text('__path__.append('+repr(str(ROOT/namespace))+')\n',encoding='utf-8')
        for name in ('app/product_cli.py','app/product_contracts.py','app/core/product_workspace.py','app/core/product_workflow.py'):
            raw=subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,timeout=10)
            (old/name).write_bytes(raw)
        def call(*args,legacy=False,expected=0):
            result=subprocess.run([sys.executable,'-B','-m','app.product_cli','--workspace',str(workspace),*map(str,args)],
                cwd=old if legacy else ROOT,capture_output=True,text=True,timeout=45)
            assert result.returncode==expected,(args[0],result.returncode,result.stderr,result.stdout)
            value=json.loads(result.stdout)
            entry=dict(command=args[0],exit_code=result.returncode,stage=value.get('stage'),execution=value.get('execution'))
            if value.get('ai_proposal',{}).get('outcome'):
                entry['proposal_code']=value['ai_proposal']['outcome']['code']
            steps.append(entry)
            return value
        def review(kind,status,legacy=False):
            seq=status['baseline_review']['project_sequence'] if kind=='baseline' else status[kind+'_review']['review_sequence']
            args=['review-'+kind,'--subject',status[kind+'_digest'],'--decision','approve',
                  '--expected-sequence',str(seq),'--request-id',str(uuid4()),'--reason','Explicit synthetic operator review']
            if kind!='baseline':args+=['--expected-m0-sequence',str(status['baseline_review']['project_sequence'])]
            return call(*args,legacy=legacy)
        call('init','--reviewer','Offline demonstration reviewer','--project-id',PROJECT,legacy=True)
        state=call('import-requirements','--source',FIXTURES/'cart_source.json','--draft',FIXTURES/'cart_baseline_draft.json',legacy=True)
        review('baseline',state,legacy=True)
        before=call('inspect',legacy=True)
        old_ids={c['checkpoint_id'] for c in call('list',legacy=True)['checkpoints']}
        binding=workspace.joinpath('project.json').read_bytes()
        baseline_bytes=workspace.joinpath('baseline.sqlite3').read_bytes()
        base=before['baseline']
        policy_path=parent/'policy.json';policy_path.write_bytes(wire(policy()))
        scenario_path=parent/'fake-scenarios.json';scenario_path.write_bytes(wire(envelope(scenario_proposal(base))))
        scenario_id=str(uuid4())
        state=call('propose-scenarios-ai','--policy',policy_path,'--request-id',scenario_id,'--dry-run-response',scenario_path)
        call('inspect-scenario-proposal','--request-id',scenario_id)
        review('plan',state)
        state=call('inspect')
        pom_path=parent/'fake-pom.json';pom_path.write_bytes(wire(envelope(automation_proposal(base,state['plan']))))
        generation_id=str(uuid4())
        state=call('propose-generation-ai','--policy',policy_path,'--request-id',generation_id,'--dry-run-response',pom_path)
        spec=call('inspect-file','--path','specs/cart.spec.ts')
        assert "toHaveText('3998')" in spec['content_utf8']
        review('package',state)
        call('resume')
        final=call('inspect')
        call('execute',expected=3)
        blocked=call('propose-generation-ai','--policy',policy_path,'--request-id',str(uuid4()),expected=3)
        assert blocked['package_digest']==final['package_digest']
        assert workspace.joinpath('project.json').read_bytes()==binding
        assert workspace.joinpath('baseline.sqlite3').read_bytes()==baseline_bytes
        assert final['thread_id']==before['thread_id'] and final['baseline_digest']==before['baseline_digest']
        assert final['stage']=='package_reviewed' and final['execution']=='disabled'
        config={'configurable':{'thread_id':before['thread_id']}}
        with SqliteSaver.from_conn_string(str(workspace/'checkpoints.sqlite3')) as saver:
            for old_id in old_ids:
                assert saver.get_tuple({'configurable':{**config['configurable'],'checkpoint_id':old_id}}) is not None
        assert not list(workspace.rglob('*.ts'))
        answer=dict(base_checkpoint=BASE,project_id=PROJECT,thread_id=before['thread_id'],
            baseline_digest=final['baseline_digest'],plan_digest=final['plan_digest'],package_digest=final['package_digest'],
            original_checkpoints_retained=len(old_ids),files=len(final['package']['manifest']['files']),
            tests=len(final['package']['manifest']['tests']),scenario_request_id=scenario_id,generation_request_id=generation_id,
            project_binding_sha256=hashlib.sha256(binding).hexdigest(),steps=steps,live_calls=0,
            actual_provider_cost='not incurred',reported_usage_provenance='offline_simulation')
    answer['temporary_workspace_removed']=not parent.exists()
    return answer


if __name__=='__main__':
    print(json.dumps(demonstrate(),sort_keys=True))
