"""Independent wire vectors and inert closure rejection matrix."""
import base64
import copy
import hashlib
import json
import unittest

from m5_support import M5Harness, wire, sha
from app.worker_contracts import *
from app.execution_lifecycle_contracts import ExecutionCheckpointV2
from app.core.artifact_closure import validate_logical_paths, plan_closure, validate_closure_evidence, dependency_plan
from app.artifact_contracts import parse_artifact_package, canonical_artifact_bytes
from app.core.artifact_policy import freeze_artifact_candidate
from app.plan_contracts import parse_plan


class Contracts(unittest.TestCase):
    def policy(self):
        return EvidencePolicyV1(schema_version=1, max_bytes=4096, max_objects=16, raw_days=7, derivative_days=30,
            screenshots=False, public_export=False, model_export=False, purge_authorized=False, encrypted_volume_required=True)

    def test_m5_ac_01_independent_canonical_domain_vector(self):
        record = self.policy()
        expected = b'{"derivative_days":30,"encrypted_volume_required":true,"max_bytes":4096,"max_objects":16,"model_export":false,"public_export":false,"purge_authorized":false,"raw_days":7,"schema_version":1,"screenshots":false}'
        self.assertEqual(expected,canonical_worker_bytes(record))
        self.assertEqual('sha256:'+hashlib.sha256(b'ats:m5:EvidencePolicyV1\0'+expected).hexdigest(),identity(record))
        self.assertEqual(record,decode_record(EvidencePolicyV1,expected))

    def test_m5_ac_01_unknown_future_bool_float_extra_fields(self):
        for changes in ({'schema_version':2},{'schema_version':True},{'max_bytes':True},{'max_bytes':4096.0},
                        {'public_export':0},{'raw_days':True},{'raw_days':8},{'command':'anything'},{'max_objects':65}):
            with self.subTest(changes=changes), self.assertRaises(LifecycleError):
                self.policy().model_copy(update=changes)

    def test_m5_ac_01_byte_depth_node_and_duplicate_boundaries(self):
        for raw in (b'x'*(256*1024+1), b'{"schema_version":1,"schema_version":1}', b'['*17+b'0'+b']'*17,
                    b'{"unknown":['+b','.join([b'0']*10001)+b']}'):
            with self.subTest(length=len(raw)), self.assertRaises(LifecycleError):
                decode_record(EvidencePolicyV1,raw)

    def test_m5_ac_05_cross_platform_path_rejection(self):
        for path in ('../a','a/../b','/a','C:/a','C:a','//host/share','a:stream','CON.txt','a/NUL','a\\b','a//b','a/./b','a.','a\x00b','é.ts','e\u0301.ts'):
            with self.subTest(path=repr(path)), self.assertRaises(LifecycleError):
                validate_logical_paths((path,))
        for paths in (('a.ts','A.ts'),('a','a/b')):
            with self.assertRaises(LifecycleError):
                validate_logical_paths(paths)
        validate_logical_paths(('tests/a.spec.ts','fixtures/data.json'))


class Closure(M5Harness):
    def altered(self, path, raw):
        candidate = copy.deepcopy(self.a.fixture['package'])
        candidate.pop('digest')
        for item in candidate['manifest']['files']:
            if item['path'] == path:
                item.update(size_bytes=len(raw), digest=sha(raw))
        for item in candidate['payloads']:
            if item['path'] == path:
                item['content_base64'] = base64.b64encode(raw).decode('ascii')
        return freeze_artifact_candidate(wire(candidate),parse_plan(wire(self.a.fixture['plan'])),self.a.subject)

    def test_m5_ac_04_original_inventory_digest_and_tamper(self):
        self.assertEqual(self.a.fixture['package']['digest'],self.plan.package_digest)
        self.assertEqual('unverified',self.plan.closure_status)
        candidate = copy.deepcopy(self.a.fixture['package'])
        candidate['payloads'][0]['content_base64'] = base64.b64encode(b'changed').decode('ascii')
        with self.assertRaises(Exception) as caught:
            plan_closure(wire(candidate),self.environment,self.profile)
        self.assertEqual('INTEGRITY_ERROR',caught.exception.code)
        self.start()
        self.plan = self.plan.model_copy(update={'payload_digest':sha(b'tamper')})
        self.register(self.plan)
        self.error('INTEGRITY_ERROR',self.call,'reserve',self.reservation())

    def test_m5_ac_06_dependency_declaration_rejections(self):
        for value in ('^1.58.2','latest','git+https://example.invalid/repo','file:../other','workspace:*','https://example.invalid/payload'):
            with self.subTest(value=value):
                package = self.altered('package.json',wire({'devDependencies':{'@playwright/test':value}}))
                self.error('SCOPE_DENIED',dependency_plan,package,self.profile)
        package = self.altered('package.json',wire({'devDependencies':{'@playwright/test':'1.58.2'},'scripts':{'postinstall':'inert test string'}}))
        self.error('SCOPE_DENIED',dependency_plan,package,self.profile)

    def test_m5_ac_06_lock_and_installed_tree_identity(self):
        package = parse_artifact_package(wire(self.a.fixture['package']))
        self.error('INTEGRITY_ERROR',dependency_plan,package,self.profile.model_copy(update={'lock_digest':sha(b'other')}))
        lock = {'lockfileVersion':3,'packages':{'':{'devDependencies':{'@playwright/test':'1.58.2'}},
                'node_modules/@playwright/test':{'version':'1.58.2','resolved':'https://registry.npmjs.org/test.tgz',
                'integrity':'sha512-Zml4dHVyZQ==','hasInstallScript':True}}}
        raw = wire(lock)
        self.error('SCOPE_DENIED',dependency_plan,self.altered('package-lock.json',raw),self.profile.model_copy(update={'lock_digest':sha(raw)}))

    def test_m5_ac_07_profile_and_toolchain_mismatch(self):
        self.error('AUTHORITY_MISMATCH',plan_closure,wire(self.a.fixture['package']),self.environment,
                   self.profile.model_copy(update={'compiler_digest':sha(b'wrong compiler')}))
        for changes in ({'playwright_version':'1.59.0'},{'node_version':'22.x'},{'chromium_revision':'1209'}):
            with self.subTest(changes=changes), self.assertRaises(LifecycleError):
                self.profile.model_copy(update=changes)
        self.error('INTEGRITY_ERROR',validate_closure_evidence,self.plan,self.closure.model_copy(update={'toolchain_digest':sha(b'other')}))

    def test_m5_ac_08_static_checks_are_required_not_executed_on_host(self):
        for check in ('syntax','types','imports','config'):
            with self.subTest(check=check):
                evidence = self.closure.model_copy(update={'checks_passed':tuple(item for item in self.closure.checks_passed if item!=check)})
                self.error('EVIDENCE_REQUIRED',validate_closure_evidence,self.plan,evidence)
        self.error('SCOPE_DENIED',validate_closure_evidence,self.plan,self.closure.model_copy(update={'source':'guest_supervisor'}))
        self.assertEqual('unverified',self.plan.closure_status)

    def test_m5_ac_09_exact_pair_ids_not_titles(self):
        self.assertEqual(2,len(self.plan.expected))
        for pairs in (self.plan.expected[:1],self.plan.expected+(self.plan.expected[0],),
                      (self.plan.expected[0].model_copy(update={'test_id':'00000000-0000-4000-8000-000000000099'}),)):
            with self.subTest(count=len(pairs)):
                self.error('EVIDENCE_CONFLICT',validate_closure_evidence,self.plan,self.closure.model_copy(update={'cold_collection':pairs}))

    def test_m5_ac_10_repeat_collection_must_match_and_validate_has_no_context(self):
        self.error('EVIDENCE_CONFLICT',validate_closure_evidence,self.plan,self.closure.model_copy(update={'repeat_collection':()}))
        self.start()
        key = self.reserve(kind='validate',closure_evidence_digest=None,reservation=UsageV1(tool_calls=1,runtime_ms=1100))
        self.launch(key)
        self.assertIsNone(self.effect(key).context)
        invocation = self.store.record(self.effect(key).evidence_refs[0],WorkerInvocationV1)
        self.assertFalse(invocation.target_nic)
        self.error('SCOPE_DENIED',invocation.model_copy,update={'target_nic':True})
