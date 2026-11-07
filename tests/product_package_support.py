"""Trusted Python fixture builder: reads inert bytes only; never loads TS/config."""
from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from app.artifact_contracts import test_id

ROOT = Path(__file__).parents[1]
FIXTURES = Path(__file__).parent / 'fixtures' / 'product'
SOURCES = FIXTURES / 'cart_generation'
C32 = 'c1c949855b52f2c03c03ffba8823267abaa69371'


def wire(value) -> bytes:
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode()


def replace_payload(candidate, path: str, raw: bytes) -> None:
    entry = next(f for f in candidate['manifest']['files'] if f['path'] == path)
    entry.update(size_bytes=len(raw), digest='sha256:' + hashlib.sha256(raw).hexdigest())
    next(p for p in candidate['payloads'] if p['path'] == path)['content_base64'] = base64.b64encode(raw).decode()


def cart_candidate(plan: dict) -> dict:
    spec = (SOURCES / 'specs/cart.spec.ts.txt').read_bytes()
    for scenario in plan['scenarios']:
        identity = test_id(plan['project_id'], scenario['scenario_id'], 'cart')
        spec = spec.replace(('__ATS_' + scenario['scenario_key'] + '__').encode(), identity.encode())
    assert b'__ATS_' not in spec
    entries = [('pages/cart.page.ts', 'helper'), ('fixtures/cart.fixture.ts', 'fixture'),
               ('playwright.config.ts', 'config'), ('tsconfig.json', 'config'),
               ('package.json', 'data'), ('runtime.json', 'runtime_descriptor')]
    contents = {path: (SOURCES / path).read_bytes() for path, _ in entries}
    entries += [('package-lock.json', 'dependency_lock'), ('specs/cart.spec.ts', 'spec')]
    contents.update({'package-lock.json': (ROOT / 'playwright_project/package-lock.json').read_bytes(),
                     'specs/cart.spec.ts': spec})
    tests = []
    for scenario in plan['scenarios']:
        key = scenario['scenario_key']
        start = spec.index(('  // ASSERT_' + key + '_START\n').encode())
        end = spec.index(('  // ASSERT_' + key + '_END').encode())
        tests.append(dict(test_id=test_id(plan['project_id'], scenario['scenario_id'], 'cart'),
            scenario_id=scenario['scenario_id'], test_key='cart', spec_path='specs/cart.spec.ts',
            configuration_keys=['cart-chromium'], assertions=[dict(path='specs/cart.spec.ts', start_byte=start,
                end_byte=end, criterion_id=scenario['criterion_id'])]))
    return dict(schema_version=1, manifest=dict(schema_version=1, project_id=plan['project_id'],
        baseline_digest=plan['baseline_digest'], plan_digest=plan['digest'],
        files=[dict(path=path, role=role, size_bytes=len(contents[path]),
                    digest='sha256:' + hashlib.sha256(contents[path]).hexdigest()) for path, role in entries],
        configurations=[dict(configuration_key='cart-chromium', config_path='playwright.config.ts',
            project_name='cart-chromium', runtime_descriptor_path='runtime.json', dependency_lock_path='package-lock.json')],
        tests=tests, scenario_dispositions=[dict(scenario_id=s['scenario_id'], status='mapped', reason=None)
                                           for s in plan['scenarios']]),
        payloads=[dict(path=path, content_base64=base64.b64encode(contents[path]).decode()) for path, _ in entries])


def c32_runtime(parent: Path) -> Path:
    """Exact previously approved Python modules, not generated/untrusted test code."""
    old = parent / 'c32_runtime'
    (old / 'app/core').mkdir(parents=True)
    for namespace in ('app', 'app/core'):
        (old / namespace / '__init__.py').write_text(
            '__path__.append(' + repr(str(ROOT / namespace)) + ')\n', encoding='utf-8')
    for name in ('app/product_cli.py', 'app/product_contracts.py',
                 'app/core/product_workspace.py', 'app/core/product_workflow.py'):
        result = subprocess.run(['git', 'show', C32 + ':' + name], cwd=ROOT,
            check=True, capture_output=True, timeout=10)
        (old / name).write_bytes(result.stdout)
    return old


def process_cli(workspace: Path, *args: str, runtime: Path | None = None):
    result = subprocess.run([sys.executable, '-B', '-m', 'app.product_cli', '--workspace', str(workspace),
        *map(str, args)], cwd=runtime or ROOT, capture_output=True, text=True, timeout=45)
    return result.returncode, json.loads(result.stdout), result.stderr


def reviewed_c32_project(parent: Path, workspace: Path, *, approve_plan: bool = True) -> dict:
    from uuid import uuid4
    old = c32_runtime(parent)
    def call(*args):
        code, value, error = process_cli(workspace, *args, runtime=old)
        assert code == 0, (code, value, error)
        return value
    call('init', '--reviewer', 'C32 cart operator', '--project-id', '346b212a-b9e1-4582-9ae2-989fc4296a4a')
    status = call('import-requirements', '--source', str(FIXTURES / 'cart_source.json'),
                '--draft', str(FIXTURES / 'cart_baseline_draft.json'))
    call('review-baseline', '--subject', status['baseline_digest'], '--decision', 'approve',
         '--expected-sequence', '0', '--request-id', str(uuid4()), '--reason', 'Reviewed exact cart criteria')
    status = call('submit-scenarios', '--file', str(FIXTURES / 'cart_plan_proposal.json'))
    if approve_plan:
        status = call('review-plan', '--subject', status['plan_digest'], '--decision', 'approve',
            '--expected-sequence', '0', '--expected-m0-sequence', '1', '--request-id', str(uuid4()),
            '--reason', 'Reviewed all five scenarios')
    return {**status, 'old_checkpoint_ids': [v['checkpoint_id'] for v in call('list')['checkpoints']]}
