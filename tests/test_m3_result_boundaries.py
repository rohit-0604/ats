"""M3 adversarial, retry, provenance, and strict boundary acceptance families."""
from __future__ import annotations

import copy
import json
from unittest.mock import patch

from test_m3_results import ResultHarness, wire, sha
from app.result_contracts import (
    ResultError, ObservationBatchV1, EvidenceRefV1, TestObservationV1,
    canonical_result_bytes, decode_result_json, MAX_INPUT, MAX_OBSERVATIONS,
    MAX_ISSUES, MAX_DISCREPANCIES, MAX_PAIRS, checked_tree,
)
from app.core.result_reconciliation import reconcile_results, _expected_inventory


class M3Boundaries(ResultHarness):
    def test_m3_ac_19_foreign_pair_and_context(self):
        self.pairs(1,2);self.a['manifest']['tests'][0]['configuration_keys']=['config0'];self.rebuild()
        self.raw['observations']=self.raw['observations'][1:];r=self.result()
        self.assertTrue(any(d.code=='FOREIGN_PAIR' for d in r.discrepancies));self.assertEqual((),r.metrics.execution_completeness.numerator)
        self.setUp();self.sync();self.batch['binding']['context']['attempt_id']='20000000-0000-4000-8000-000000000002'
        self.batch['binding']['context_digest']=sha(wire(self.batch['binding']['context']))
        self.err('AUTHORITY_MISMATCH',lambda:self.result(sync=False))

    def test_m3_ac_20_identical_duplicates_preserved_and_order_invariant(self):
        self.raw['observations']*=2;r=self.result()
        self.assertEqual('conflicted',r.pairs[0].state);self.assertEqual(2,len(r.pairs[0].observation_references))
        self.assertEqual(2,len([d for d in r.discrepancies if d.code=='DUPLICATE_OBSERVATION']))
        self.assertFalse(r.metrics.execution_completeness.numerator)

    def test_m3_ac_21_contradictions_and_native_collisions(self):
        extra=dict(self.raw['observations'][0],outcome='failed',native_status='failed');self.raw['observations'].append(extra)
        first=self.result();self.raw['observations'].reverse();second=self.result()
        self.assertEqual(first.pairs[0].state,second.pairs[0].state);self.assertIsNone(second.pairs[0].final_outcome)
        self.assertNotEqual(first.input_digest,second.input_digest)
        self.setUp();self.pairs(2)
        for o in self.raw['observations']:o['runner_test_id']='same-native'
        self.assertTrue(any(d.code=='RUNNER_ID_CONFLICT' for d in self.result().discrepancies))

    def test_m3_ac_22_missing_empty_skipped_and_truncated(self):
        self.raw['observations']=[];self.assertEqual('missing',self.result().pairs[0].state)
        self.setUp();self.native();self.entry()['results']=[];self.assertEqual('incomplete',self.result().pairs[0].state)
        self.setUp();self.outcome('skipped','expected_skip');self.assertEqual('skipped',self.result().pairs[0].final_outcome)
        self.err('INVALID_INPUT',lambda:decode_result_json(b'{'))

    def test_m3_ac_23_retry_chain_retains_individual_attempts(self):
        first=self.raw['observations'][0];first.update(outcome='failed',native_status='failed')
        self.raw['observations'].append(dict(first,retry_index=1,outcome='passed',native_status='passed'))
        r=self.result();self.assertEqual('flaky',r.pairs[0].retry_class)
        self.assertEqual(['failed','passed'],[v.outcome for v in r.pairs[0].retries]);self.assertEqual('passed',r.pairs[0].final_outcome)
        self.assertEqual(1,len(r.metrics.execution_completeness.numerator))

    def test_m3_ac_24_gaps_bad_indices_and_illegal_retries(self):
        self.raw['observations'][0]['retry_index']=1;r=self.result()
        self.assertEqual('incomplete',r.pairs[0].state);self.assertTrue(any(d.code=='RETRY_GAP' for d in r.discrepancies))
        for index in (-1,True,10):
            self.setUp();self.raw['observations'][0]['retry_index']=index;self.err('INVALID_INPUT')
        self.setUp();self.raw['observations'].append(dict(self.raw['observations'][0],retry_index=1))
        self.assertTrue(any(d.code=='INVALID_RETRY_CHAIN' for d in self.result().discrepancies))
        self.setUp();self.outcome('failed','expected_failure');self.raw['observations'].append(dict(self.raw['observations'][0],retry_index=1))
        self.assertTrue(any(d.code=='INVALID_RETRY_CHAIN' for d in self.result().discrepancies))

    def test_m3_ac_25_termination_claims_are_not_finality_proof(self):
        self.batch['termination'].update(status='unknown',exit_code=None,evidence=None)
        self.raw['termination'].update(status='unknown',exit_code=None)
        r=self.result();self.assertEqual('incomplete',r.pairs[0].state);self.assertIsNone(r.pairs[0].final_outcome)
        self.assertEqual('passed',r.pairs[0].retries[0].outcome)
        for status in ('interrupted','infrastructure_failed'):
            self.setUp();self.batch['termination'].update(status=status,exit_code=130);self.raw['termination'].update(status=status,exit_code=130)
            r=self.result();self.assertEqual('partial',r.attempt_accounting);self.assertEqual('passed',r.pairs[0].final_outcome)

    def test_m3_ac_26_exit_claims_and_infrastructure_errors(self):
        self.outcome('failed');self.assertEqual('complete',self.result().attempt_accounting)
        self.batch['termination']['exit_code']=0;self.raw['termination']['exit_code']=0
        self.assertTrue(any(d.code=='TERMINATION_CONFLICT' for d in self.result().discrepancies))
        self.setUp();self.batch['termination']['exit_code']=1;self.raw['termination']['exit_code']=1
        self.assertTrue(any(d.code=='TERMINATION_CONFLICT' for d in self.result().discrepancies))

    def test_m3_ac_27_completeness_and_pass_fraction_differ(self):
        self.pairs(10);self.raw['observations']=self.raw['observations'][:1];r=self.result()
        self.assertEqual(0.1,r.metrics.execution_completeness.fraction)
        self.assertEqual(1.0,r.metrics.raw_final_pass_fraction.fraction)
        self.assertEqual(9,len([p for p in r.pairs if p.state=='missing']))

    def test_m3_ac_28_full_scope_gaps_are_not_hidden(self):
        criterion=copy.deepcopy(self.b['criteria'][0]);criterion.update(criterion_id='20000000-0000-4000-8000-000000000003',automation_support='unsupported',support_reason='Human observation')
        self.b['criteria'].append(criterion)
        req=copy.deepcopy(self.b['requirements'][0]);req['requirement_id']='20000000-0000-4000-8000-000000000004';self.b['requirements'].append(req)
        self.b['digest']=sha(wire({k:v for k,v in self.b.items() if k!='digest'}))
        self.p['dispositions'].append(dict(criterion_id=criterion['criterion_id'],status='unsupported',reason='Human observation'));self.rebuild()
        r=self.result();self.assertEqual(2,len(r.criterion_rollups));self.assertEqual((),r.verified_support_criterion_ids)
        self.assertTrue({'CRITERION_UNSUPPORTED','REQUIREMENT_NO_CRITERIA'}<={g.code for g in r.gaps})

    def test_m3_ac_29_pytest_semantic_fixture_retains_phases(self):
        obs=self.raw['observations'][0];obs.update(outcome='skipped',expectation='expected_failure',native_status='pytest:xfail strict=True',runner_test_id='file.py::case[param]')
        self.raw['observations'].append(dict(obs,phase='teardown',outcome='error',native_status='pytest:teardown failed'))
        r=self.result();self.assertEqual('pytest:xfail strict=True',r.pairs[0].retries[0].native_status)
        self.assertTrue(r.runner_issues);self.assertEqual((),r.metrics.execution_completeness.numerator)

    def test_m3_ac_30_junit_abort_container_and_dynamic_foreign(self):
        self.outcome('aborted');self.raw['observations'][0].update(native_status='ABORTED',runner_test_id='[engine:junit-jupiter]/[test:one]')
        r=self.result();self.assertEqual('aborted',r.pairs[0].final_outcome);self.assertEqual((),r.metrics.execution_completeness.numerator)
        self.raw['runner_issues']=[dict(schema_version=1,code='COLLECTION_ERROR',phase='collection',test_id=None,configuration_key=None)]
        self.raw['observations'].append(dict(self.raw['observations'][0],test_id='20000000-0000-4000-8000-000000000099',outcome='passed',native_status='SUCCESSFUL'))
        r=self.result();self.assertTrue(r.runner_issues);self.assertTrue(any(d.code=='UNKNOWN_TEST' for d in r.discrepancies))

    def test_m3_ac_31_no_framework_adapter_fallback(self):
        for adapter in ('pytest','junit','automatic'):
            b=copy.deepcopy(self.batch);b['binding']['adapter_id']=adapter
            self.err('UNSUPPORTED_PROFILE',lambda:ObservationBatchV1.model_validate(b))
        self.err('INVALID_INPUT',lambda:decode_result_json(b'<testsuite/>'))

    def test_m3_ac_32_pinned_native_shapes_only(self):
        for mode in ('version','repeat','shard','filter','extra'):
            self.setUp();self.native()
            if mode=='version':self.raw['config']['version']='1.59.0'
            if mode=='repeat':self.raw['config']['projects'][0]['repeatEach']=2
            if mode=='shard':self.raw['config']['shard']={'current':1,'total':2}
            if mode=='filter':self.raw['config']['grep']='selected'
            if mode=='extra':self.raw['config']['projects'][0]['dependencies']=['setup']
            self.err('UNSUPPORTED_VERSION' if mode=='version' else 'UNSUPPORTED_PROFILE')

    def test_m3_ac_33_caller_can_forge_binding_but_not_trust(self):
        before=self.result();self.batch['provenance']='untrusted_import'
        self.raw['context']['attempt_id']='20000000-0000-4000-8000-000000000005'
        self.batch['binding']['context']['attempt_id']=self.raw['context']['attempt_id'];self.rebuild()
        after=self.result();self.assertNotEqual(before.input_digest,after.input_digest)
        self.assertEqual('untrusted_import',after.provenance);self.assertFalse(after.execution_authorized)
        self.assertEqual('unverified',after.closure_status);self.assertFalse(after.verified_support_criterion_ids)

    def test_m3_ac_34_strict_and_finite_boundaries(self):
        self.assertEqual({},decode_result_json(b'{}'+b' '*(MAX_INPUT-2)))
        self.err('LIMIT_EXCEEDED',lambda:decode_result_json(b'{}'+b' '*(MAX_INPUT-1)))
        for raw in (b'\xef\xbb\xbf{}',b'{"x":1,"x":2}',b'"\xff"',b'NaN',b'"\\ud800"'):
            self.err('INVALID_INPUT',lambda raw=raw:decode_result_json(raw))
        self.assertIsNotNone(decode_result_json(b'['*32+b'0'+b']'*32))
        self.err('LIMIT_EXCEEDED',lambda:decode_result_json(b'['*33+b'0'+b']'*33))
        self.assertEqual(99999,len(decode_result_json(b'['+b'0,'*99998+b'0]')))
        self.err('LIMIT_EXCEEDED',lambda:decode_result_json(b'['+b'0,'*99999+b'0]'))
        self.assertEqual('x'*16384,decode_result_json(wire('x'*16384)))
        self.err('LIMIT_EXCEEDED',lambda:decode_result_json(wire('x'*16385)))
        ref=EvidenceRefV1(schema_version=1,document_digest='sha256:'+'0'*64,pointer='/'+'x'*2047)
        self.err('LIMIT_EXCEEDED',lambda:ref.model_copy(update={'pointer':ref.pointer+'x'}))
        for value in (True,2):
            b=copy.deepcopy(self.batch);b['schema_version']=value
            self.err('INVALID_INPUT' if value is True else 'UNSUPPORTED_VERSION',lambda:ObservationBatchV1.model_validate(b))
        b=copy.deepcopy(self.batch);b['observations']*=MAX_OBSERVATIONS+1
        self.err('LIMIT_EXCEEDED',lambda:ObservationBatchV1.model_validate(b))
        self.assertEqual(20000,MAX_DISCREPANCIES);self.assertEqual(5000,MAX_PAIRS)

    def test_m3_ac_35_exact_evidence_and_safe_exports(self):
        self.sync();self.batch['observations'][0]['evidence']['pointer']='/missing'
        self.err('INVALID_REFERENCE',lambda:self.result(sync=False))
        self.setUp();self.sync();self.batch['binding']['raw_report_digest']='sha256:'+'0'*64
        self.err('INTEGRITY_ERROR',lambda:self.result(sync=False))
        self.setUp();self.native();self.entry()['results'][0]['attachments']=[{'path':'../../secret.txt','body':'c2VjcmV0','name':'private'}]
        with patch('builtins.open',side_effect=AssertionError('No attachment access')):
            r=self.result()
        encoded=canonical_result_bytes(r);self.assertNotIn(b'secret.txt',encoded);self.assertNotIn(b'c2VjcmV0',encoded)

    def test_m3_ac_36_existing_contracts_and_authority_unchanged(self):
        r=self.result()
        for v in (True,0,1,'false'):
            self.err('INVALID_INPUT',lambda v=v:r.model_copy(update={'execution_authorized':v}))
        self.err('INVALID_INPUT',lambda:r.model_copy(update={'closure_status':'verified'}))
        self.err('LIMIT_EXCEEDED',lambda:r.model_copy(update={'verified_support_criterion_ids':(r.pairs[0].criterion_id,)}))
        self.assertEqual(self.f['package']['digest'],r.binding.context.package_digest)

    def test_pair_limit_checked_before_results(self):
        from app.artifact_contracts import ArtifactPackageV1
        self.pairs(79,64)
        last=self.a['manifest']['tests'][-1];last['configuration_keys']=last['configuration_keys'][:8];self.rebuild()
        package=ArtifactPackageV1.model_validate(self.a);self.assertEqual(5000,len(_expected_inventory(package)))
        last['configuration_keys'].append('config9');self.rebuild()
        self.err('LIMIT_EXCEEDED')

    def test_auxiliary_count_aggregate_and_tamper(self):
        self.aux={sha(wire({'i':i})):wire({'i':i}) for i in range(8)};self.assertEqual('complete',self.result().attempt_accounting)
        self.aux[sha(wire({'i':8}))]=wire({'i':8});self.err('LIMIT_EXCEEDED')
        self.setUp();self.sync()
        raw1=b'{"i":1}'+b' '*(MAX_INPUT-7);n=2*MAX_INPUT-len(wire(self.raw))-len(raw1)
        raw2=b'{"i":2}'+b' '*(n-7);self.aux={sha(raw1):raw1,sha(raw2):raw2}
        self.assertEqual('complete',self.result().attempt_accounting)
        self.aux={sha(raw1):raw1,sha(raw2+b' '):raw2+b' '};self.err('LIMIT_EXCEEDED')
        self.setUp();self.aux={'sha256:'+'0'*64:b'{}'};self.err('INTEGRITY_ERROR')

    def test_native_malformed_status_types_are_safe(self):
        for field in ('status','expectedStatus'):
            self.setUp();self.native();self.entry()[field]=[];self.err('UNSUPPORTED_PROFILE')
        self.setUp();self.native();self.entry()['results'][0]['status']={};self.err('UNSUPPORTED_PROFILE')

    def test_native_pass_with_errors_and_no_output_override(self):
        self.native();self.entry()['results'][0]['errors']=[{'message':'test sentinel only'}]
        r=self.result();self.assertEqual('conflicted',r.pairs[0].state);self.assertFalse(r.metrics.execution_completeness.numerator)
        self.setUp();override=copy.deepcopy(self.batch['observations']);self.native();self.batch['observations']=override;self.err('INVALID_INPUT')

    def test_duplicate_annotation_references_keep_original_indices(self):
        self.native();ids=self.entry()['annotations'];self.entry()['annotations']=[{'type':'note','description':'synthetic'},*ids,*copy.deepcopy(ids)]
        refs=[d.evidence.pointer for d in self.result().discrepancies if d.code=='DUPLICATE_OBSERVATION']
        self.assertTrue(any(p.endswith('/annotations/1') for p in refs));self.assertTrue(any(p.endswith('/annotations/2') for p in refs))
        self.assertFalse(any(p.endswith('/annotations/0') for p in refs))

    def test_output_and_python_model_bounds(self):
        self.sync();o=TestObservationV1.model_validate(self.batch['observations'][0]);o=o.model_copy(update={'native_status':'x'*512})
        self.err('LIMIT_EXCEEDED',lambda:o.model_copy(update={'native_status':'x'*513}))
        r=self.result();size=len(canonical_result_bytes(r))
        with patch('app.result_contracts.MAX_INPUT',size):self.assertEqual(size,len(canonical_result_bytes(r)))
        with patch('app.result_contracts.MAX_INPUT',size-1):self.err('LIMIT_EXCEEDED',lambda:canonical_result_bytes(r))
        cyc=[];cyc.append(cyc);self.err('LIMIT_EXCEEDED',lambda:checked_tree(cyc))

    def test_unsupported_teardown_cannot_turn_call_pass_into_final_pass(self):
        self.raw['observations'].append(dict(self.raw['observations'][0],phase='teardown',outcome='error',native_status='teardown error'))
        r=self.result();self.assertIsNone(r.pairs[0].final_outcome);self.assertEqual('incomplete',r.pairs[0].state)
        self.assertFalse(r.metrics.execution_completeness.numerator)

    def test_mixed_nonpassing_retry_is_not_consistent(self):
        self.outcome('failed');self.raw['observations'].append(dict(self.raw['observations'][0],retry_index=1,outcome='timed_out',native_status='timedOut'))
        r=self.result();self.assertEqual('timed_out',r.pairs[0].final_outcome);self.assertEqual('unknown',r.pairs[0].retry_class)

    def test_derived_output_cannot_be_forged_by_copy(self):
        r=self.result()
        self.err('INVALID_INPUT',lambda:r.model_copy(update={'pairs':()}))
        self.err('INVALID_INPUT',lambda:r.pairs[0].model_copy(update={'final_outcome':None}))
        self.err('INVALID_INPUT',lambda:r.metrics.execution_completeness.model_copy(update={'fraction':1}))

    def test_accounting_disposition_cannot_be_relabelled(self):
        r=self.result();self.err('INVALID_INPUT',lambda:r.model_copy(update={'attempt_accounting':'empty_inventory'}))
        self.raw['termination']['exit_code']=1;self.batch['termination']['exit_code']=1
        r=self.result();self.assertEqual('invalid_evidence',r.attempt_accounting)
        self.err('INVALID_INPUT',lambda:r.model_copy(update={'attempt_accounting':'complete'}))

    def test_issue_count_bound_and_complete_fixture_candidate(self):
        self.sync();b=copy.deepcopy(self.batch)
        issue=dict(schema_version=1,code='RUNNER_ERROR',phase='runner',test_id=None,configuration_key=None,evidence=b['observations'][0]['evidence'])
        b['runner_issues']=[issue]*MAX_ISSUES;self.assertEqual(MAX_ISSUES,len(ObservationBatchV1.model_validate(b).runner_issues))
        b['runner_issues'].append(issue);self.err('LIMIT_EXCEEDED',lambda:ObservationBatchV1.model_validate(b))
        # Complete all scenario mappings without weakening existing golden inputs.
        self.p['scenarios']=[s for s in self.p['scenarios'] if s['scenario_id']==self.a['manifest']['tests'][0]['scenario_id']]
        self.a['manifest']['scenario_dispositions']=[d for d in self.a['manifest']['scenario_dispositions'] if d['status']=='mapped'];self.rebuild()
        r=self.result();self.assertTrue(r.criterion_rollups[0].candidate_normal_pass);self.assertEqual((),r.verified_support_criterion_ids)
