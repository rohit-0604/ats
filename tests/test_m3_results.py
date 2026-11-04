"""Independent synthetic M3 acceptance vectors; no runner or target invocation."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import unittest
from uuid import UUID, uuid5

from app.result_contracts import (
    AttemptContextV1, ObservationBatchV1, ResultError, canonical_result_bytes,
    MAX_INPUT, MAX_PAIRS, MAX_OBSERVATIONS, MAX_ISSUES, MAX_DISCREPANCIES,
    decode_result_json, EvidenceRefV1,
)
from app.core.result_reconciliation import reconcile_results


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def sha(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()


class ResultHarness(unittest.TestCase):
    def setUp(self):
        self.f = json.loads((Path(__file__).parent/'fixtures/results/golden.json').read_text(encoding='utf-8'))
        self.b = self.f['baseline']; self.p = self.f['plan']; self.a = self.f['package']
        self.raw = self.f['raw']; self.batch = self.f['batch']; self.aux = {}

    def rebuild(self):
        """Independent identity calculations; expected accounting is never inferred here."""
        self.p['baseline_digest'] = self.b['digest']
        self.p['scenarios'].sort(key=lambda v:v['scenario_id'])
        self.p['dispositions'].sort(key=lambda v:v['criterion_id'])
        self.p['digest'] = sha(wire({k:v for k,v in self.p.items() if k!='digest'}))
        m = self.a['manifest']; m['baseline_digest'] = self.b['digest']; m['plan_digest'] = self.p['digest']
        for field,key in [('files','path'),('configurations','configuration_key'),('tests','test_id'),('scenario_dispositions','scenario_id')]:
            m[field].sort(key=lambda v:v[key])
        for t in m['tests']:
            t['configuration_keys'].sort(); t['assertions'].sort(key=lambda x:(x['path'],x['start_byte'],x['end_byte'],x['criterion_id']))
        self.a['digest'] = sha(wire(m))
        c=self.batch['binding']['context']; c.update(baseline_digest=self.b['digest'],plan_digest=self.p['digest'],package_digest=self.a['digest'])
        self.batch['binding']['context_digest']=sha(wire(c))
        self.raw['context']=copy.deepcopy(c)

    def sync(self):
        h=sha(wire(self.raw)); self.batch['binding']['raw_report_digest']=h
        def ref(pointer): return dict(schema_version=1,document_digest=h,pointer=pointer)
        if self.batch['binding']['adapter_id']=='synthetic-observations-v1':
            self.batch['observations']=[dict(o,evidence=ref('/observations/'+str(i))) for i,o in enumerate(self.raw['observations'])]
            self.batch['runner_issues']=[dict(o,evidence=ref('/runner_issues/'+str(i))) for i,o in enumerate(self.raw['runner_issues'])]
        if self.batch['binding']['adapter_id']=='synthetic-observations-v1' and self.batch['termination']['status']!='unknown':
            self.batch['termination']['evidence']=ref('/termination')

    def result(self, sync=True):
        if sync:self.sync()
        return reconcile_results(wire(self.b),wire(self.p),wire(self.a),wire(self.batch),wire(self.raw),self.aux)

    def err(self,code,fn=None):
        with self.assertRaises(ResultError) as raised:(fn or self.result)()
        self.assertEqual(code,raised.exception.code)
        self.assertEqual('',raised.exception.as_dict()['pointer'])
        return raised.exception

    def pairs(self,n=1,configs=1):
        m=self.a['manifest']; template=copy.deepcopy(m['tests'][0]); conf=copy.deepcopy(m['configurations'][0])
        m['configurations']=[dict(conf,configuration_key='config'+str(i),project_name='Project '+str(i)) for i in range(configs)]
        m['tests']=[]
        for i in range(n):
            key='case'+str(i); tid=str(uuid5(UUID(template['scenario_id']),wire(['ats-test-v1',m['project_id'],key]).decode()))
            m['tests'].append(dict(copy.deepcopy(template),test_key=key,test_id=tid,configuration_keys=[c['configuration_key'] for c in m['configurations']]))
        self.batch['binding']['configuration_bindings']=[dict(configuration_key=c['configuration_key'],runner_project_id='project-'+str(i),runner_project_name=c['project_name']) for i,c in enumerate(m['configurations'])]
        self.rebuild()
        ob=self.f['raw']['observations'][0].copy()
        self.raw['observations']=[dict(ob,test_id=t['test_id'],configuration_key=c,runner_test_id='native-'+str(i)+'-'+c) for i,t in enumerate(m['tests']) for c in t['configuration_keys']]

    def outcome(self,value,expectation='normal'):
        self.raw['observations'][0].update(outcome=value,native_status=value,expectation=expectation)
        self.raw['termination']['exit_code']=1 if value=='failed' and expectation=='normal' else 0
        self.batch['termination']['exit_code']=self.raw['termination']['exit_code']

    def native(self):
        t=self.a['manifest']['tests'][0]
        bindings=self.batch['binding']['configuration_bindings'];first=bindings[0]
        self.raw={'config':{'version':'1.58.2','shard':None,'projects':[{'id':c['runner_project_id'],'name':c['runner_project_name'],'repeatEach':1,'retries':1} for c in bindings]},
            'suites':[{'title':'outer','file':'suite.spec.ts','specs':[], 'suites':[{'title':'inner','file':'suite.spec.ts','specs':[{'id':'native-0','title':'Same display title','file':'suite.spec.ts','tests':[{'projectId':'project-0','projectName':'Synthetic project','annotations':[{'type':'ats.test_id','description':t['test_id']}], 'expectedStatus':'passed','status':'expected','results':[{'status':'passed','retry':0,'errors':[],'annotations':[]}]}]}]}]}],
            'errors':[],'stats':{'expected':1,'unexpected':0,'skipped':0,'flaky':0}}
        self.entry()['projectId']=first['runner_project_id'];self.entry()['projectName']=first['runner_project_name']
        self.batch['binding'].update(adapter_id='playwright-test-json-1.58.2-v1',runner_version='1.58.2')
        self.batch.update(observations=[],runner_issues=[],provenance='untrusted_import')
        term=wire(dict(status='completed',exit_code=0)); h=sha(term);self.aux={h:term}
        self.batch['termination']['evidence']=dict(schema_version=1,document_digest=h,pointer='')

    def entry(self):return self.raw['suites'][0]['suites'][0]['specs'][0]['tests'][0]


class M3Results(ResultHarness):
    def test_m3_ac_01_frozen_chain_exact_inventory(self):
        r=self.result()
        self.assertEqual(self.f['expected_pairs'],[[p.test_id,p.configuration_key] for p in r.pairs])
        self.assertEqual('complete',r.attempt_accounting)
        self.assertEqual(self.p['scenarios'][0]['criterion_id'],r.pairs[0].criterion_id)

    def test_m3_ac_02_independent_golden_and_replay(self):
        c=AttemptContextV1.model_validate(self.batch['binding']['context'])
        self.assertEqual(self.f['context_canonical'].encode(),canonical_result_bytes(c))
        r=self.result(); self.assertEqual(self.f['input_digest'],r.input_digest)
        self.assertEqual(canonical_result_bytes(r),canonical_result_bytes(self.result()))
        self.assertEqual(wire(r.model_dump(mode='json')),canonical_result_bytes(r))

    def test_m3_ac_03_shared_byte_revision_preserves_test_identity(self):
        import base64
        old=self.result(); file=self.a['manifest']['files'][0]; payload=next(p for p in self.a['payloads'] if p['path']==file['path'])
        raw=base64.b64decode(payload['content_base64'])+b'changed'; payload['content_base64']=base64.b64encode(raw).decode(); file.update(digest=sha(raw),size_bytes=len(raw))
        self.rebuild(); new=self.result()
        self.assertNotEqual(old.input_digest,new.input_digest);self.assertEqual(old.pairs[0].test_id,new.pairs[0].test_id)
        self.assertNotEqual(old.binding.context.package_digest,new.binding.context.package_digest)

    def test_m3_ac_04_tampered_or_foreign_subjects(self):
        self.a['payloads'][0]['content_base64']='eA=='
        e=self.err('INTEGRITY_ERROR'); self.assertEqual('m2',e.source)
        self.setUp(); self.p['digest']='sha256:'+'0'*64
        self.assertEqual('m1',self.err('PLAN_DIGEST_MISMATCH').source)

    def test_m3_ac_05_empty_and_retained_gaps(self):
        m=self.a['manifest']; m['tests']=[]
        for f in m['files']:
            if f['role']=='spec':f['role']='data'
        for d in m['scenario_dispositions']:d.update(status='unbuilt',reason='Deferred fixture')
        self.raw['observations']=[];self.rebuild();r=self.result()
        self.assertEqual('empty_inventory',r.attempt_accounting);self.assertIsNone(r.metrics.execution_completeness.fraction)
        self.assertTrue(any(g.code=='SCENARIO_UNBUILT' for g in r.gaps))

    def test_m3_ac_06_multiple_required_pairs_no_cartesian_invention(self):
        self.pairs(2,2);self.a['manifest']['tests'][0]['configuration_keys'].pop();self.rebuild()
        allowed={(t['test_id'],c) for t in self.a['manifest']['tests'] for c in t['configuration_keys']}
        self.raw['observations']=[o for o in self.raw['observations'] if (o['test_id'],o['configuration_key']) in allowed]
        r=self.result();self.assertEqual(3,len(r.pairs));self.assertEqual(3,len(r.metrics.execution_completeness.denominator))

    def test_m3_ac_07_run_attempt_conflict_comparison(self):
        first=self.result();c=self.batch['binding']['context'];c['run_id']='20000000-0000-4000-8000-000000000001';self.rebuild()
        second=self.result();self.assertNotEqual(first.input_digest,second.input_digest)
        self.assertEqual(first.binding.context.attempt_id,second.binding.context.attempt_id)

    def test_m3_ac_08_historical_reconciliation_has_no_store_dependency(self):
        from unittest.mock import patch
        with patch('sqlite3.connect',side_effect=AssertionError('No authority database access')):
            r=self.result()
        self.assertEqual(self.a['digest'],r.binding.context.package_digest)
        self.assertFalse(r.execution_authorized)

    def test_m3_ac_09_no_trust_or_authority_upgrade(self):
        r=self.result();self.assertEqual('synthetic',r.provenance);self.assertEqual((),r.verified_support_criterion_ids)
        for change in ({'provenance':'trusted_worker'},{'execution_authorized':True},{'bundle_approved':True}):
            b=copy.deepcopy(self.batch);b.update(change)
            self.err('UNKNOWN_FIELD' if len(change.keys()-{'provenance'}) else 'INVALID_INPUT',lambda:ObservationBatchV1.model_validate(b))

    def test_m3_ac_10_every_outcome_and_unknown_enum(self):
        for state in ('passed','failed','timed_out','skipped','interrupted','aborted','error','unknown'):
            with self.subTest(state=state):
                self.setUp();self.outcome(state);self.assertEqual(state,self.result().pairs[0].final_outcome)
        self.outcome('green');self.err('INVALID_INPUT')

    def test_m3_ac_11_expected_failure_skip_and_unexpected_pass(self):
        for outcome,expect,verdict in [('failed','expected_failure','met'),('skipped','expected_skip','met'),('passed','expected_failure','unmet')]:
            self.setUp();self.outcome(outcome,expect);r=self.result();self.assertEqual(verdict,r.pairs[0].expectation_result)
            self.assertEqual((),r.verified_support_criterion_ids);self.assertFalse(r.criterion_rollups[0].candidate_normal_pass)

    def test_m3_ac_12_phase_and_runner_errors_survive_pass(self):
        o=copy.deepcopy(self.raw['observations'][0]);o.update(phase='teardown',outcome='error',native_status='failed')
        self.raw['observations'].append(o);r=self.result()
        self.assertTrue(any(i.code=='UNSUPPORTED_PHASE_COMPOSITION' for i in r.runner_issues))
        self.assertNotEqual('complete',r.attempt_accounting)

    def test_m3_ac_13_decisive_is_not_timeout_or_error(self):
        for state in ('failed','timed_out','error','aborted','interrupted','unknown'):
            self.setUp();self.outcome(state);r=self.result()
            self.assertEqual(1 if state=='failed' else 0,len(r.metrics.execution_completeness.numerator))

    def test_m3_ac_14_nested_suites_duplicate_titles(self):
        self.pairs(2);tests=self.a['manifest']['tests'];self.native()
        specs=self.raw['suites'][0]['suites'][0]['specs'];clone=copy.deepcopy(specs[0]);clone['id']='native-other';clone['tests'][0]['annotations'][0]['description']=tests[1]['test_id'];specs.append(clone)
        self.raw['stats']['expected']=2;r=self.result()
        self.assertEqual(2,len(r.metrics.execution_completeness.numerator));self.assertEqual('complete',r.attempt_accounting)

    def test_m3_ac_15_annotations_and_spec_paths(self):
        for mode in ('missing','duplicate','runtime','path'):
            self.setUp();self.native();t=self.entry()
            if mode=='missing':t['annotations']=[]
            if mode=='duplicate':t['annotations']*=2
            if mode=='runtime':t['results'][0]['annotations']=[{'type':'ats.test_id','description':'20000000-0000-4000-8000-000000000002'}]
            if mode=='path':self.raw['suites'][0]['suites'][0]['specs'][0]['file']='foreign.spec.ts'
            r=self.result();self.assertTrue(r.discrepancies);self.assertNotEqual('complete',r.attempt_accounting)

    def test_m3_ac_16_exact_project_binding(self):
        self.native();self.entry()['projectId']='unknown';self.assertTrue(self.result().discrepancies)
        self.setUp();self.native();self.raw['config']['projects'][0]['name']='Foreign'
        self.err('AUTHORITY_MISMATCH')

    def test_m3_ac_17_summary_and_top_level_errors(self):
        self.native();self.raw['stats']['expected']=99;r=self.result()
        self.assertTrue(any(d.code=='SUMMARY_MISMATCH' for d in r.discrepancies))
        self.setUp();self.native();self.raw['errors']=[{'message':'synthetic secret must remain raw'}];r=self.result()
        self.assertTrue(r.runner_issues);self.assertNotIn(b'synthetic secret',canonical_result_bytes(r))

    def test_m3_ac_18_foreign_ids_never_inflate(self):
        self.raw['observations'][0]['test_id']='20000000-0000-4000-8000-000000000099';r=self.result()
        self.assertEqual(0,len(r.metrics.execution_completeness.numerator));self.assertEqual(1,len(r.pairs))
        self.assertTrue(any(d.code=='UNKNOWN_TEST' for d in r.discrepancies))
