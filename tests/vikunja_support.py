"""Explicit operator-authored offline fixture; never genuine AI output or authority."""
import json
from pathlib import Path
from app.baseline_contracts import BaselineSnapshotV1
from app.adapters.vikunja_scenario import grounding,CRITERIA

ROOT=Path(__file__).resolve().parents[1]


def fixture():
    baseline=BaselineSnapshotV1.model_validate(json.loads((ROOT/'examples/applications/vikunja/baseline.reviewed.json').read_bytes()))
    binding=grounding(baseline,1)
    requests={r['key']:r for r in binding['grounding']['request_bindings']}
    groups=[('identity','authenticate_actors',['login_a','identity_a','login_b','identity_b']),
        ('project','create_private_project',['create_project']),('task','create_and_read_task',['create_task','read_created_task']),
        ('authorization','deny_rename_retain_title',['deny_rename','owner_reread']),
        ('cleanup','owner_cleanup',['owner_delete_task','owner_read_absent','owner_delete_project'])]
    criteria={c.criterion_id:c for c in baseline.criteria}
    intent=dict(schema_version=1,scenarios=[dict(criterion_id=CRITERIA[k],requirement_id=criteria[CRITERIA[k]].requirement_id,
        scenario_key=key,purpose='Controlled offline '+key,test_type='negative' if k=='authorization' else 'positive',evidence='api',
        preconditions=['Fresh private root project owned by A; distinct B has no share'],after=[],
        actions=[dict(request=name,oracle=name+'_observation') for name in names],manual=[]) for k,key,names in groups])
    return baseline,binding,intent
