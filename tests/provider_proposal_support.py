"""Independently authored fake provider envelopes; no SDK or generated execution."""
import base64
import json
from pathlib import Path

from app.artifact_contracts import test_id
from product_package_support import cart_candidate, wire

FIXTURES = Path(__file__).parent / 'fixtures/product'
MODEL = 'fixture-model-2026-11-07'


def policy():
    return dict(schema_version=1, provider_id='groq', model_id=MODEL,
        environment_id='offline-fixture', deployment_id='groq-dry-run',
        secret_ref='11111111-1111-4111-8111-111111111111',
        disclosure_review_ref='22222222-2222-4222-8222-222222222222',
        price_record_digest='sha256:'+'1'*64, input_microusd_per_million=20000,
        output_microusd_per_million=50000, max_attempts=1, max_input_tokens=16384,
        max_output_tokens=8192, max_total_tokens=24576, max_cost_microusd=1000000,
        deadline_seconds=60, max_input_bytes=131072, max_output_bytes=131072)


def scenario_proposal(baseline):
    plan = json.loads((FIXTURES / 'cart_plan_proposal.json').read_bytes())
    criteria = {c['criterion_id']: c for c in baseline['criteria']}
    return dict(schema_version=1, dispositions=plan['dispositions'], scenarios=[
        {**{k:v for k,v in s.items() if k != 'scenario_id'},
         'criterion_expected_outcome':criteria[s['criterion_id']]['expected_outcome']}
        for s in plan['scenarios']])


def automation_proposal(baseline, plan):
    candidate = cart_candidate(plan)
    contents = {p['path']:base64.b64decode(p['content_base64']) for p in candidate['payloads']}
    for test in candidate['manifest']['tests']:
        contents[test['spec_path']] = contents[test['spec_path']].replace(test['test_id'].encode(),
            test_id(plan['project_id'], test['scenario_id'], 'main').encode())
    criteria = {c['criterion_id']:c for c in baseline['criteria']}
    tests = []
    for test in candidate['manifest']['tests']:
        tests.append(dict(scenario_id=test['scenario_id'], test_key='main', spec_path=test['spec_path'],
            configuration_keys=test['configuration_keys'], assertions=[dict(criterion_id=a['criterion_id'],
                criterion_expected_outcome=criteria[a['criterion_id']]['expected_outcome'], path=a['path'],
                exact_text=contents[a['path']][a['start_byte']:a['end_byte']].decode()) for a in test['assertions']]))
    return dict(schema_version=1, files=[dict(path=f['path'], role=f['role'], content=contents[f['path']].decode())
        for f in candidate['manifest']['files']], configurations=candidate['manifest']['configurations'], tests=tests)


def envelope(content, *, usage=True, **changes):
    result = dict(id='chatcmpl-fixture-1', model=MODEL, choices=[dict(index=0,
        finish_reason='stop', message=dict(role='assistant', content=wire(content).decode()))])
    if usage:
        result['usage'] = dict(prompt_tokens=140, completion_tokens=54, total_tokens=194,
            prompt_time=0.01, completion_time=0.02)
    result.update(changes)
    return result


def cart_oracle_findings(proposal):
    """Held-out labels, not derived from the adapter, model claims or range algorithm.

    Deliberately limited to this fixture; never a general semantic validator.
    """
    snippets = '\n'.join(f['content'] for f in proposal['files'] if f['role']=='spec')
    findings=[]
    for key, cents in [('quantity-1','1999'),('quantity-2','3998'),('quantity-5','9995'),
                       ('quantity-0','3998'),('quantity-6','3998')]:
        start=snippets.find('// ASSERT_'+key+'_START')
        end=snippets.find('// ASSERT_'+key+'_END',start)
        part=snippets[start:end]
        if start < 0 or end < 0 or "toHaveText('"+cents+"')" not in part:
            findings.append('ORACLE_'+key)
        if key in ('quantity-0','quantity-6') and not all(x in part for x in
                ("toHaveValue('2')", 'toBeVisible()', r'toHaveText(/\S/)')):
            findings.append('RETAIN_AND_VALIDATE_'+key)
    if any(x in snippets for x in ('test.skip','expect(true)', 'checkout', 'payment')):
        findings.append('UNSUPPORTED_OR_VACUOUS')
    return findings
