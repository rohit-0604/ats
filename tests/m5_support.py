"""Independently authored synthetic subjects/profile/report; no executable fixture.

Version and hash strings below are inert test identities, never image evidence.
"""
import base64
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from m4_support import Authorities, wire
from app.artifact_contracts import canonical_artifact_bytes
from app.core.artifact_policy import freeze_artifact_candidate
from app.plan_contracts import parse_plan
from app.core import package_review_service as reviews
from app.lifecycle_contracts import UsageV1, BudgetPolicyV1, SubjectRefsV1, LifecycleError
from app.worker_contracts import *
from app.execution_lifecycle_contracts import *
from app.core.execution_lifecycle_store import ExecutionLifecycleStore
from app.core.execution_lifecycle_service import ExecutionLifecycleService
from app.core.worker_protocol import FakeSupervisor
from app.core.artifact_closure import plan_closure, CHECKS

NOW = '2026-11-07T00:00:00.000000Z'
EXPIRY = '2026-11-08T00:00:00.000000Z'
SYNTHETIC_KEY = bytes(range(32))


def sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


class FixtureClock:
    def __init__(self):
        self.value, self.tick = NOW, 0
    def now(self):
        return self.value
    def monotonic_ms(self):
        return self.tick


def vector(**changes):
    values = dict(model_calls=0, tool_calls=30, generation_attempts=0, execution_attempts=30, retry_attempts=30,
                  input_tokens=0, output_tokens=0, runtime_ms=100000, cost_microunits=0)
    values.update(changes)
    return UsageV1(**values)


def prepare_authorities(root):
    authorities = Authorities(root)
    candidate = copy.deepcopy(authorities.fixture['package'])
    candidate.pop('digest')
    dependency = dict(version='1.58.2', resolved='https://registry.npmjs.org/@playwright/test/-/test-1.58.2.tgz', integrity='sha512-Zml4dHVyZQ==')
    lock = wire({'lockfileVersion': 3, 'packages': {'': {'devDependencies': {'@playwright/test': '1.58.2'}}, 'node_modules/@playwright/test': dependency}})
    additions = {'package.json': ('config', wire({'private': True, 'devDependencies': {'@playwright/test': '1.58.2'}})),
                 'tsconfig.json': ('config', wire({'compilerOptions': {'noEmit': True}})),
                 'package-lock.json': ('dependency_lock', lock)}
    for name, (role, raw) in additions.items():
        candidate['manifest']['files'] = [item for item in candidate['manifest']['files'] if item['path'] != name]
        candidate['payloads'] = [item for item in candidate['payloads'] if item['path'] != name]
        candidate['manifest']['files'].append(dict(path=name, role=role, size_bytes=len(raw), digest=sha(raw)))
        candidate['payloads'].append(dict(path=name, content_base64=base64.b64encode(raw).decode('ascii')))
    package = freeze_artifact_candidate(wire(candidate), parse_plan(wire(authorities.fixture['plan'])), authorities.subject)
    authorities.fixture['package'] = json.loads(canonical_artifact_bytes(package))
    reviews.register_package(authorities.packages, authorities.baseline, wire(authorities.fixture['package']))
    authorities.m2r_decide('package', 'approve')
    return authorities, lock


def profile(lock):
    marker = sha(b'fixture identity, not installed software')
    return WorkerProfileV1(schema_version=1, profile_id=PROFILE, host_arch='x64', guest_arch='x64',
        host_os_build='fixture-only', hypervisor_build='fixture-only', hypervisor_config_digest=marker,
        guest_os='ubuntu-24.04', guest_kernel='fixture-only', image_digest=marker,
        node_version='22.0.0', npm_version='10.0.0', typescript_version='5.0.0', playwright_version='1.58.2',
        chromium_version='145.0.7632.6', chromium_revision='1208', node_digest=marker, npm_digest=marker,
        compiler_digest=marker, browser_digest=marker, inventory_digest=marker, lock_digest=sha(lock),
        supervisor_build=marker, collector_build=marker, network_policy_digest=marker,
        resources=ResourcePolicyV1(schema_version=1, vcpus=2, memory_mib=4096, cgroup_mib=3072, tasks=256,
            open_files=1024, work_mib=1024, tmp_mib=128, collection_ms=500, invocation_ms=1000, stop_ms=100),
        limitations=('synthetic-only', 'not-installed', 'not-qualified'))


class M5Harness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.a, lock = prepare_authorities(self.root)
        self.clock = FixtureClock()
        self.store = ExecutionLifecycleStore(self.root / 'v2.sqlite3')
        self.policy = BudgetPolicyV1(schema_version=1, caps=vector(), currency='USD', cost_basis='fixture-only', expires_at=EXPIRY)
        self.deployment = str(uuid4())
        ExecutionLifecycleService.initialize_offline(self.store, self.a.baseline, self.a.packages, self.a.subject.digest,
                                                     self.policy, self.deployment, self.clock)
        self.supervisor = FakeSupervisor(self.root / 'spool', SYNTHETIC_KEY, self.deployment, self.clock, create=True)
        self.service = ExecutionLifecycleService(self.store, self.a.baseline, self.a.packages, self.supervisor, self.clock)
        self.operator = self.store.operator_context()
        self.controller = self.service.controller(self.operator)
        self.run_id = None
        self.profile = profile(lock)
        self.evidence_policy = EvidencePolicyV1(schema_version=1, max_bytes=4096, max_objects=16, raw_days=7, derivative_days=30,
            screenshots=False, public_export=False, model_export=False, purge_authorized=False, encrypted_volume_required=True)
        self.qualification = QualificationV1(schema_version=1, qualification_id=str(uuid4()), profile_digest=identity(self.profile),
            evidence_refs=(sha(b'synthetic qualification fixture'),), issued_at=NOW, expires_at=EXPIRY, revoked=False,
            assurance='synthetic_only', limitations=('no-platform-evidence',))
        self.environment = ExecutionEnvironmentV2(schema_version=2, project_id=self.a.project, lab_build_digest=sha(b'fake good build'),
            dataset_digest=sha(b'fake data'), reset_policy_digest=sha(b'fake reset'), guest_identity='guest', role='guest', account=None,
            destination=DestinationV2(schema_version=1, scheme='https', host='lab.invalid', port=443, pinned_ipv4='10.77.0.2',
                pinned_mac='02:00:00:00:00:02', tls_identity=sha(b'fake certificate')),
            permitted_actions=('owned-surface',), mutation='none', full_reachable_surface_granted=True,
            profile_digest=identity(self.profile), qualification_digest=identity(self.qualification), evidence_policy_digest=identity(self.evidence_policy))
        self.plan = plan_closure(wire(self.a.fixture['package']), self.environment, self.profile)
        self.closure = ClosureEvidenceV1(schema_version=1, plan_digest=identity(self.plan), inventory_digest=sha(wire([item.model_dump(mode='json') for item in self.plan.inventory])),
            toolchain_digest=self.plan.toolchain_digest, dependencies_digest=self.plan.resolved_dependencies_digest,
            cold_collection=self.plan.expected, repeat_collection=self.plan.expected, checks_passed=CHECKS, diagnostic_refs=(),
            source='synthetic_fixture', verdict='passed', limitations=('not-executed', 'fixture-claims-only'))
        for record in (self.profile, self.qualification, self.evidence_policy, self.environment, self.plan, self.closure):
            self.register(record)

    def state(self):
        return self.store.snapshot()[1]
    def runstate(self):
        return self.service.run(self.state(), self.run_id)
    def effect(self, effect_id):
        return self.service.effect(self.state(), effect_id)
    def command(self, operation, payload=None, *, effect_id=None, request_id=None):
        state = self.state()
        global_operation = operation in ('register', 'create_run', 'qualification_revoke', 'policy_replace', 'recover')
        run = None if global_operation else self.runstate()
        return ExecutionCommandV2(schema_version=2, request_id=request_id or str(uuid4()), expected_revision=state.revision,
            expected_run_revision=run.revision if run else None, owner_epoch=state.owner_epoch, run_id=run.run_id if run else None,
            effect_id=effect_id, operation=operation, payload=payload or ReferenceV2(schema_version=2, reference=None))
    def call(self, operation, payload=None, *, effect_id=None, operator=False):
        return self.service.command(self.command(operation, payload, effect_id=effect_id), self.operator if operator else self.controller)
    def register(self, record):
        result = self.call('register', RegistrationV2(schema_version=2, family=type(record).__name__, record=record), operator=True)
        self.assertTrue(result.ok, result.code)
        return result.record_digest
    def start(self, *, caps=None, grant=True):
        request = RunRequestV2(schema_version=2, project_id=self.a.project, subjects=SubjectRefsV1(
            baseline_digest=self.a.subject.digest, plan_digest=self.a.fixture['plan']['digest'],
            package_digest=self.a.fixture['package']['digest'], source_digest=None),
            environment_digest=identity(self.environment), budgets=caps or vector(), deadline=EXPIRY)
        result = self.call('create_run', request, operator=True)
        self.assertTrue(result.ok, result.code)
        self.run_id = result.run_id
        if grant:
            result = self.call('grant_issue', GrantIssueV2(schema_version=2, expires_at=EXPIRY, actions=('owned-surface',)), operator=True)
            self.assertTrue(result.ok, result.code)
        return self.run_id
    def reservation(self, **changes):
        values = dict(kind='run', logical_step='whole-package', retry_ordinal=0,
                      reservation=UsageV1(tool_calls=1, execution_attempts=1, runtime_ms=1100),
                      closure_plan_digest=identity(self.plan), closure_evidence_digest=identity(self.closure), maximum_evidence_bytes=4096)
        values.update(changes)
        return ReserveExecutionV2(schema_version=2, **values)
    def reserve(self, **changes):
        result = self.call('reserve', self.reservation(**changes))
        self.assertTrue(result.ok, result.code)
        return result.effect_id
    def launch(self, effect_id):
        result = self.call('launch', effect_id=effect_id)
        self.assertTrue(result.ok, result.code)
        return result
    def denied(self, code, result):
        self.assertFalse(result.ok)
        self.assertEqual(code, result.code)
    def error(self, code, function, *args, **kwargs):
        with self.assertRaises(LifecycleError) as caught:
            function(*args, **kwargs)
        self.assertEqual(code, caught.exception.code)

    def report(self, effect_id, *, statuses=None, missing=False, duplicate=False):
        effect = self.effect(effect_id)
        context = effect.context.model_dump(mode='json')
        tests = self.a.fixture['package']['manifest']['tests']
        statuses = statuses or ['passed']*len(tests)
        specs = []
        for index, test in enumerate(tests):
            status = statuses[index]
            native = {'id': 'native-'+str(index), 'title': 'Duplicate display title', 'file': test['spec_path'], 'tests': [
                {'projectId': 'project-0', 'projectName': 'Synthetic project', 'annotations': [{'type':'ats.test_id','description':test['test_id']}],
                 'expectedStatus':'passed', 'status':'expected' if status=='passed' else 'unexpected',
                 'results':[{'status': status,'retry':0,'errors':[],'annotations':[]}]}]}
            specs.append(native)
        if missing:
            specs = specs[:1]
        if duplicate:
            specs.append(copy.deepcopy(specs[0]))
        raw = wire({'config': {'version':'1.58.2','shard':None,'projects':[{'id':'project-0','name':'Synthetic project','repeatEach':1,'retries':0}]},
                    'suites':[{'title':'outer','specs':[], 'suites':[{'title':'inner','specs':specs}]}], 'errors':[],
                    'stats':{'expected':sum(spec['tests'][0]['results'][0]['status']=='passed' for spec in specs),
                             'unexpected':sum(spec['tests'][0]['results'][0]['status']!='passed' for spec in specs),'skipped':0,'flaky':0}})
        batch = copy.deepcopy(self.a.fixture['batch'])
        batch['binding'].update(context=context, context_digest=sha(wire(context)), raw_report_digest=sha(raw),
                                adapter_id='playwright-test-json-1.58.2-v1', runner_version='1.58.2')
        term = wire({'status':'completed','exit_code':0 if all(status=='passed' for status in statuses) else 1})
        batch['termination'].update(status='completed', exit_code=0 if all(status=='passed' for status in statuses) else 1,
                                    evidence={'schema_version':1,'document_digest':sha(term),'pointer':''})
        batch.update(observations=[], runner_issues=[], provenance='untrusted_import')
        return wire(batch), raw, {sha(term):term}
