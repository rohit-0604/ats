"""Deterministic, inert API code generation from exact reviewed design contracts.

No import/collection/typecheck of generated code, provider, credential or target I/O.
The output is a candidate worker profile, never a qualified execution environment.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from app.baseline_contracts import parse_json
from app.artifact_contracts import ArtifactCandidateV1, ArtifactPackageV1, ArtifactError, manifest_digest, test_id
from app.core.generation_proposal import proposal_bytes, proposal_digest
from app.core.scenario_intent import resolve_design_evidence
from app.selected_artifact_contracts import PROFILE, SelectedApiCandidateV1

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates' / 'selected_api'


def _environment(raw):
    value = parse_json(raw, 16384)
    expected={'schema_version', 'environment_ref', 'origin', 'build_digest', 'status'}
    if value.get('schema_version') in (2,3):expected|={'application_profile_id','application_profile_digest'}
    if (set(value) != expected
            or type(value['schema_version']) is not int or value['schema_version'] not in (1,2,3)
            or value['status'] != 'proposed_not_authorized'
            or type(value['environment_ref']) is not str or not value['environment_ref'].strip()
            or type(value['origin']) is not str):
        raise ArtifactError('INVALID_INPUT')
    from app.baseline_contracts import Digest
    from pydantic import TypeAdapter, ValidationError
    try:
        TypeAdapter(Digest).validate_python(value['build_digest'], strict=True)
        if value['schema_version'] in (2,3):
            TypeAdapter(Digest).validate_python(value['application_profile_digest'],strict=True)
    except ValidationError:
        raise ArtifactError('INVALID_INPUT') from None
    u = urlsplit(value['origin'])
    if (u.scheme not in ('http', 'https') or not u.hostname or u.path or u.query or u.fragment
            or u.username or u.password or value['origin'] != f'{u.scheme}://{u.netloc}'
            or '\\' in value['origin']):
        raise ArtifactError('INVALID_INPUT')
    return value


def _value(value):
    if value is not None and value.startswith('$'):
        return f'api.value({json.dumps(value[1:])})'
    return json.dumps(value)


def response_path(value: str) -> str:
    """Compile reviewed dotted/indexed paths to literal tokens, without JS eval."""
    if not re.fullmatch(r'[A-Za-z_]\w*(?:(?:\.[A-Za-z_]\w*)|(?:\[\d+\]))*', value, flags=re.ASCII):
        raise ArtifactError('INVALID_REFERENCE')
    tokens = [name if name else int(index) for name, index in re.findall(r'([A-Za-z_]\w*)|\[(\d+)\]',value,flags=re.ASCII)]
    return json.dumps(tokens)


def compile_artifact(plan, snapshot, environment_raw: bytes) -> ArtifactPackageV1:
    from app.core.selected_artifact_policy import projection
    environment=_environment(environment_raw)
    rows, _ = projection(plan, snapshot)
    evidence = resolve_design_evidence(plan.design, snapshot)
    material=dict(templates=TEMPLATES,spec_path='specs/ownership.spec.ts',bindings={})
    if environment['schema_version'] in (2,3):
        from app.adapters.application_profiles import api_package_material
        material=api_package_material(environment,evidence,snapshot)
    templates=material['templates'];spec_path=material['spec_path']
    designed = {s.scenario_key: s for s in evidence.proposal.scenarios}
    operations = {o.key: o for o in evidence.grounding.operations}
    identities = {s.scenario_key: s.scenario_id for s in plan.scenarios}
    api_keys = {k for k, s in designed.items() if s.evidence == 'api'}
    order = []
    pending = set(api_keys)
    while pending:
        available = sorted(k for k in pending if not (set(designed[k].after) & pending))
        if not available:
            raise ArtifactError('INVALID_REFERENCE')
        order.extend(available)
        pending.difference_update(available)
    # A single serial suite shares precisely one fresh API instance. On failure,
    # Playwright skips dependents and the supervisor retains uncertain fixture state.
    source = "import { test, expect } from '../fixtures/api.fixture';\nimport { field } from '../api/scoped-api';\n\ntest.describe.configure({ mode: 'serial' });\n"
    tests = []
    for key in order:
        s = designed[key]
        identity = test_id(plan.project_id, identities[key], 'api')
        source += f'\n// criterion {s.criterion_id}; expected {json.dumps(s.criterion_expected_outcome, ensure_ascii=True)}\n'
        # Titles are readable only. M3 correlation uses the exact ATS annotation.
        source += f'test({json.dumps(key)}, {{ annotation: [{{ type: "ats.test_id", description: "{identity}" }}] }}, async ({{ api }}, testInfo) => {{\n'
        start = len(source.encode('utf-8'))
        for n, step in enumerate(s.steps):
            op = operations[step.operation]
            if op.authentication == 'token' and step.session is None:
                raise ArtifactError('INVALID_REFERENCE')
            source += f'  const r{n} = await api.send({json.dumps(op.method)}, {json.dumps(op.route)}, {json.dumps(step.session)}, {json.dumps(step.resource)}, {json.dumps(step.payload, ensure_ascii=True)});\n'
            # Attach only approved response projections before assertions, including
            # failures. Token/credential/capture values never enter attachments.
            observed = []
            for check in step.checks:
                if check.operator == 'nonempty':
                    observed.append(f'{json.dumps(check.path)}: typeof field(r{n}.body, {response_path(check.path)}) === "string" && Boolean(field(r{n}.body, {response_path(check.path)}))')
                else:
                    observed.append(f'{json.dumps(check.path)}: api.public(field(r{n}.body, {response_path(check.path)}))')
            source += f'  await testInfo.attach("response-{n}", {{ body: JSON.stringify({{ operation: {json.dumps(op.key)}, status: r{n}.status, fields: {{ {", ".join(observed)} }} }}), contentType: "application/json" }});\n'
            source += f'  expect(r{n}.status).toBe({step.status});\n'
            for check in step.checks:
                field = f'field(r{n}.body, {response_path(check.path)})'
                if check.operator == 'eq':
                    source += f'  expect({field} === {_value(check.value)}).toBe(true);\n'
                elif check.operator == 'contains':
                    source += f'  expect(api.contains({field}, {_value(check.value)})).toBe(true);\n'
                elif check.operator == 'absent':
                    source += f'  expect({field}).toBeUndefined();\n'
                elif check.operator == 'nonempty':
                    source += f'  expect(typeof {field} === "string" && Boolean({field})).toBe(true);\n'
                elif check.operator == 'positive_integer' and environment['schema_version'] in (2,3):
                    source += f'  expect(Number.isSafeInteger({field}) && Number({field}) > 0).toBe(true);\n'
                else:
                    raise ArtifactError('INVALID_REFERENCE')
            for alias, path in sorted(step.saves.items()):
                source += f'  api.save({json.dumps(alias)}, r{n}.body, {response_path(path)});\n'
        end = len(source.encode('utf-8'))
        source += '});\n'
        tests.append(dict(test_id=identity, scenario_id=identities[key], test_key='api',
            spec_path=spec_path, configuration_keys=['api'],
            assertions=[dict(path=spec_path, start_byte=start, end_byte=end, criterion_id=s.criterion_id)]))
    if not tests:
        raise ArtifactError('INVALID_REFERENCE')
    files = {
        spec_path: ('spec', source.encode('utf-8')),
        'api/scoped-api.ts': ('helper', (templates/'api.ts.txt').read_bytes()),
        'fixtures/api.fixture.ts': ('fixture', (templates/'fixture.ts.txt').read_bytes()),
        'playwright.config.ts': ('config', (TEMPLATES/'playwright.config.ts.txt').read_bytes()),
        'data/environment.proposed.json': ('data', environment_raw),
        'tsconfig.json': ('data', proposal_bytes(dict(compilerOptions=dict(
            target='ES2022', module='commonjs', moduleResolution='node', strict=True,
            resolveJsonModule=True, esModuleInterop=True, noEmit=True),
            include=['api/**/*.ts','fixtures/**/*.ts','specs/**/*.ts','playwright.config.ts']))),
        'data/bindings.json': ('data', proposal_bytes(dict(
            initial=sorted(b.key for b in evidence.grounding.bindings if b.initial),
            privateAliases=sorted(b.key for b in evidence.grounding.bindings if b.kind in ('credential', 'session')),
            requestLimit=sum(len(designed[k].steps) for k in api_keys),**material['bindings']))),
        'runtime.json': ('runtime_descriptor', proposal_bytes(dict(
            profile='playwright-1.58.2-ts-api-candidate-v1', library='@playwright/test', version='1.58.2',
            private_input='/run/ats-api/input.json', execution_authorized=False,
            required_supervisor=['exact origin/operation and actor admission', 'private fixed input, no host mounts/provider environment',
                'durable one-shot claim before fixture seed/send', 'request/body/time/resource ceilings outside package',
                'immutable sanitized evidence and cancellation/uncertainty recovery'],
            manual_fixture='Separate future fresh setup; never reuse deleted API article' if environment['schema_version']==1 else 'Separate future fresh setup; never reuse deleted API resources',
            retries=0, browser=False, node='>=22', qualification='not yet executed or isolated-worker qualified'))),
    }
    # Keep the complete existing resolved dependency graph; no installation or
    # invented dependency integrity. It is a candidate runtime, not qualification.
    dependency_dir = Path(__file__).resolve().parents[2] / 'playwright_project'
    lock = json.loads((dependency_dir/'package-lock.json').read_bytes())
    package_json = dict(name='ats-selected-api',version='1.0.0',private=True,
        scripts=dict(test='playwright test'),dependencies={'@playwright/test':'1.58.2'})
    if lock['packages']['node_modules/@playwright/test']['version'] != '1.58.2':
        raise ArtifactError('INVALID_INPUT')
    lock.update(name=package_json['name'],version=package_json['version'])
    lock['packages'][''] = {key:package_json[key] for key in ('name','version','dependencies')}
    files['package.json'] = ('data', proposal_bytes(package_json))
    files['package-lock.json'] = ('dependency_lock', proposal_bytes(lock))
    manifest = dict(schema_version=1, project_id=plan.project_id, baseline_digest=plan.baseline_digest, plan_digest=plan.digest,
        files=[dict(path=p, role=role, size_bytes=len(raw), digest=proposal_digest(raw)) for p, (role, raw) in sorted(files.items())],
        configurations=[dict(configuration_key='api', config_path='playwright.config.ts', project_name='api',
            runtime_descriptor_path='runtime.json', dependency_lock_path='package-lock.json')], tests=tests,
        scenario_dispositions=[dict(scenario_id=r['scenario_id'], status='mapped' if r['status']=='api_mapped' else 'unbuilt',
            reason=r['reason']) for r in rows])
    candidate = ArtifactCandidateV1.model_validate(dict(schema_version=1, manifest=manifest,
        payloads=[dict(path=p, content_base64=base64.b64encode(raw).decode('ascii')) for p, (_, raw) in sorted(files.items())]))
    return ArtifactPackageV1.model_validate(dict(**candidate.model_dump(mode='python'), digest=manifest_digest(candidate.manifest)))


def build_candidate(plan, snapshot, review, environment_raw):
    from app.core.selected_artifact_policy import qualification
    q = qualification(plan, snapshot, review, proposal_digest(environment_raw))
    artifact = compile_artifact(plan, snapshot, environment_raw)
    return SelectedApiCandidateV1(schema_version=1, profile=PROFILE, qualification=q, artifact=artifact)
