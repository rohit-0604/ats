"""Deterministic rule qualification and real fixed-worker IPC with fake responses.

These tests are not application-defect detection trials.
"""
import copy,json,os,subprocess,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from app.diagnosis_contracts import FailureObservationV1,DiagnosticProbeV1,DiagnosisInputV1
from app.core.failure_diagnosis import classify_failure,repair_proposal,render_diagnosis
from app.core.diagnostic_trials import DiagnosticTrials,probe_digest
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.core.baseline_files import write_export
from app.product_contracts import ProductError

ROOT=Path(__file__).resolve().parents[1]
GOOD='sha256:'+'a'*64;BAD='sha256:'+'b'*64;ORACLE='sha256:'+'c'*64;ARTIFACT='sha256:'+'d'*64
PROJECT=str(uuid4());CRITERION=str(uuid4());TEST=str(uuid4());BASELINE='sha256:'+'e'*64


def observation(**updates):
    value=dict(schema_version=1,observation_id=str(uuid4()),run_id=str(uuid4()),project_id=PROJECT,baseline_digest=BASELINE,
        parent_package_digest=ARTIFACT,criterion_id=CRITERION,test_id=TEST,oracle_digest=ORACLE,oracle_text='B DELETE is forbidden; the article survives.',
        build_digest=GOOD,environment_digest=GOOD,artifact_digest=ARTIFACT,fixture_class_digest=ORACLE,
        source='controlled_offline_fixture',custody='fixture_only',original_failure='delete.status failed',operation='DELETE article as B',
        requested_resource='/api/articles/returned',intended_resource='/api/articles/returned',actor_verified=True,target_ready=True,
        transport_error=None,checks=[dict(name='delete.status',expected=403,observed=204,passed=False)],
        evidence=[dict(kind='host_receipt',digest=GOOD,pointer='fixture')])
    value.update(updates);return FailureObservationV1.model_validate(value)


def control(**updates):
    return observation(original_failure='',checks=[dict(name='delete.status',expected=403,observed=403,passed=True)],**updates)


def intervention(kind,before=GOOD,after=BAD,**updates):
    value=dict(kind=kind,before_digest=before,after_digest=after,manifest_digest=ORACLE,
        source_delta=dict(kind='source_delta',digest=ORACLE,pointer='/fixture'),precommitted=True,exact_delta_verified=True)
    value.update(updates);return value


def diagnose(o,controls=(),changes=()):
    return classify_failure(dict(schema_version=1,observation=o,controls=controls,interventions=changes))


def probe(suffix=''):
    return DiagnosticProbeV1(schema_version=1,profile='diagnostic-delete-probe-v1',parent_package_digest=ARTIFACT,
        baseline_digest=BASELINE,criterion_id=CRITERION,test_id=TEST,oracle_digest=ORACLE,resource_suffix=suffix,
        expected_status=403,expected_error='forbidden',error_operator='contains',expected_survival_status=200,no_retry=True)


class FailureDiagnosisRules(unittest.TestCase):
    def categories(self,r):return {f['category'] for f in r['findings']}
    def test_assertion_failure_alone_abstains(self):
        r=diagnose(observation());self.assertEqual({'unknown'},self.categories(r));self.assertFalse(r['oracle_changed'])
    def test_source_bound_seeded_build_and_independent_good_control_support_application_layer(self):
        r=diagnose(observation(build_digest=BAD),[control()],[intervention('ownership_guard_disabled')])
        self.assertEqual({'application_defect'},self.categories(r))
        self.assertEqual('supported_in_fixture',r['findings'][0]['state']);self.assertFalse(r['production_trust_qualified'])
    def test_historical_cross_build_pass_without_verified_delta_is_only_suspicion(self):
        r=diagnose(observation(build_digest=BAD),[control()])
        self.assertEqual('suspected',r['findings'][0]['state'])
    def test_wrong_path_on_correct_build_is_automation_not_application(self):
        r=diagnose(observation(requested_resource='/api/articles/returned-ats-missing',artifact_digest=BAD,
            checks=[dict(name='delete.status',expected=403,observed=404,passed=False)]),[control()],
            [intervention('wrong_resource_suffix',ARTIFACT,BAD)])
        self.assertEqual({'automation_defect'},self.categories(r))
    def test_wrong_oracle_project_and_test_mechanism_cannot_supply_application_control(self):
        for change in [dict(oracle_digest=GOOD),dict(project_id=str(uuid4())),dict(artifact_digest=BAD)]:
            with self.subTest(change=change):
                r=diagnose(observation(build_digest=BAD),[control(**change)],[intervention('ownership_guard_disabled')])
                self.assertNotIn('application_defect',self.categories(r))
    def test_unknown_actor_cannot_confirm_application_or_automation_fault(self):
        for resource in ('/api/articles/returned','/api/articles/returned-ats-missing'):
            r=diagnose(observation(actor_verified=False,build_digest=BAD,requested_resource=resource),[control()],
                [intervention('ownership_guard_disabled'),intervention('wrong_resource_suffix')])
            self.assertEqual({'unknown'},self.categories(r))
    def test_unavailable_target_is_environment_and_does_not_assert_application_behavior(self):
        r=diagnose(observation(target_ready=False,actor_verified=False,transport_error='target_not_running',checks=[],
            evidence=[dict(kind='infrastructure',digest=GOOD,pointer='/stopped')]))
        self.assertEqual({'environment_failure'},self.categories(r));self.assertEqual([],r['observation']['checks'])
    def test_independently_supported_causes_can_coexist(self):
        r=diagnose(observation(requested_resource='/api/articles/wrong',target_ready=False,transport_error='target_not_running',
            evidence=[dict(kind='infrastructure',digest=GOOD,pointer='/stopped')]),[control()],
            [intervention('wrong_resource_suffix')])
        self.assertEqual({'automation_defect','environment_failure'},self.categories(r))
    def test_correct_application_pass_is_not_misreported_as_defect(self):
        r=diagnose(control(),[],[intervention('ownership_guard_disabled')]);self.assertEqual([],r['findings'])
        self.assertEqual('no_failure_observed',r['outcome'])
    def test_missing_assertion_evidence_is_unknown_not_a_pass(self):
        r=diagnose(observation(checks=[]));self.assertEqual('abstained',r['outcome'])
    def test_unverified_origin_abstains_even_with_convincing_labels_and_controls(self):
        o=observation(source='external_unverified',custody='unverified',build_digest=BAD)
        r=diagnose(o,[control()],[intervention('ownership_guard_disabled')]);self.assertEqual({'unknown'},self.categories(r))
    def test_fixture_and_external_sources_cannot_self_promote_custody(self):
        for source in ('controlled_offline_fixture','external_unverified'):
            with self.assertRaises(ProductError):observation(source=source,custody='local_host_reference_verified')
    def test_existing_disagreement_is_suspected_nondeterminism_without_running_again(self):
        r=diagnose(observation(),[control()]);self.assertEqual({'nondeterministic_result'},self.categories(r))
        self.assertEqual('suspected',r['findings'][0]['state'])
    def test_oracle_revision_requires_independent_approved_baseline_witness(self):
        self.assertNotIn('requirement_mismatch',self.categories(diagnose(observation(),[],[intervention('approved_oracle_revision')])))
        o=observation(evidence=[dict(kind='approved_baseline',digest=GOOD,pointer='/review')])
        self.assertIn('requirement_mismatch',self.categories(diagnose(o,[],[intervention('approved_oracle_revision')])))
    def test_model_confidence_is_not_accepted_as_evidence(self):
        with self.assertRaises(Exception):DiagnosisInputV1.model_validate(dict(schema_version=1,observation=observation(),controls=[],interventions=[],llm_confidence=1.0))
    def test_report_escapes_untrusted_failure_text(self):
        r=diagnose(observation(original_failure='<script>bad</script>|injected'))
        text=render_diagnosis(r).decode();self.assertNotIn('<script>',text);self.assertIn('&lt;script&gt;',text)


class SafeRepairAndReplay(unittest.TestCase):
    def test_minimal_proposal_preserves_oracle_ids_and_requires_exact_new_review(self):
        r=repair_proposal(probe('-ats-missing'),probe(),GOOD)
        self.assertEqual(['resource_suffix'],r['changed_fields']);self.assertEqual(ORACLE,r['oracle_digest'])
        self.assertTrue(r['requires_new_exact_package_review']);self.assertFalse(r['automatically_applied'])
        self.assertEqual([],r['validation_evidence'])
    def test_oracle_or_criterion_changes_cannot_be_relabelled_as_mechanical_repair(self):
        for field,value in [('oracle_digest',BAD),('criterion_id',str(uuid4())),('test_id',str(uuid4()))]:
            with self.subTest(field=field),self.assertRaises(ProductError):repair_proposal(probe('-ats-missing'),probe().model_copy(update={field:value}),GOOD)
        with self.assertRaises(Exception):probe().model_copy(update={'expected_status':404})
    def test_changed_effective_package_has_new_digest(self):
        self.assertNotEqual(probe_digest(probe()),probe_digest(probe('-ats-missing')))
    def test_worker_cannot_forge_passes_or_drop_assertions_against_host_observations(self):
        from app.core.diagnostic_trials import validate_worker_report
        checks=[dict(name='status',operator='eq',expected=403,observed=204,passed=False)]
        value=dict(kind='result',requests=2,transport_error=None,checks=checks)
        self.assertEqual(value,validate_worker_report(value,checks,2,'probe'))
        for changed in [dict(value,checks=[dict(checks[0],passed=True)]),dict(value,checks=[]),dict(value,requests=1)]:
            with self.assertRaises(ProductError):validate_worker_report(changed,checks,2,'probe')
    def test_boolean_qualification_without_source_and_evidence_files_is_denied(self):
        from app.core.api_execution import asset_digest,file_digest
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'q.json';path.write_bytes(proposal_bytes(dict(assets_digest=asset_digest(),worker_digest=file_digest(ROOT/'app/adapters/realworld_worker/diagnostic.mjs'),
                failures=0,errors=0,skips=0,source_unchanged=True,wire_cases=['good','application_failure','automation_failure','environment_failure'])))
            with self.assertRaises(ProductError):DiagnosticTrials(None).qualification(path)
    def test_consumed_batch_claim_without_result_never_resends(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);bid=str(uuid4());s=DiagnosticTrials(SimpleNamespace(path=lambda n:root/n));s.packet=lambda _:SimpleNamespace(batch_id=bid)
            write_export(root/('diagnostic-claim-'+bid+'.json'),b'{}')
            with patch('app.adapters.realworld_diagnostic_trials.docker',side_effect=AssertionError('NO_SEND')),self.assertRaises(ProductError) as error:s.execute(GOOD)
            self.assertEqual('DIAG_UNCERTAIN_NO_RESEND',error.exception.code)
    def test_completed_batch_replay_is_read_only_even_after_source_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);bid=str(uuid4());s=DiagnosticTrials(SimpleNamespace(path=lambda n:root/n));s.packet=lambda _:SimpleNamespace(batch_id=bid);s.root=lambda _:root
            (root/'execution').mkdir();raw=b'{"outcome":"fixture"}';(root/'execution/report.json').write_bytes(raw)
            result=dict(packet_digest=GOOD,report_digest=proposal_digest(raw),execution='finished')
            write_export(root/('diagnostic-result-'+bid+'.json'),proposal_bytes(result))
            with patch('app.adapters.realworld_diagnostic_trials.docker',side_effect=AssertionError('NO_SEND')):self.assertEqual(result,s.execute(GOOD))


WIRE_RESULTS=[]
def wire_cases():
    if WIRE_RESULTS:return WIRE_RESULTS
    for case,suffix in [('good',''),('application_failure',''),('automation_failure','-ats-missing'),('environment_failure','')]:
        env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP')}
        process=subprocess.Popen(['node',str(ROOT/'app/adapters/realworld_worker/diagnostic.mjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        sentinel='private-wire-sentinel-'+str(uuid4())
        process.stdin.write(proposal_bytes(dict(kind='start',mode='environment' if case=='environment_failure' else 'probe',probe=probe(suffix).model_dump(mode='json'),values=dict(token=sentinel,slug='returned')))+b'\n');process.stdin.flush()
        requests=[];result=None
        while True:
            line=process.stdout.readline();assert line,'missing worker response'
            value=json.loads(line)
            if value['kind']=='result':result=value;break
            requests.append({k:value[k] for k in ('id','method','path')})
            assert value['authorization']=='Token '+sentinel
            if case=='environment_failure':reply=dict(kind='response',id=value['id'],error='target_not_running')
            else:
                deleting=value['method']=='DELETE'
                status=(204 if case=='application_failure' else 404 if case=='automation_failure' else 403) if deleting else (404 if case=='application_failure' else 200)
                body=None if status==204 else {'errors':{'article':['action forbidden by owner policy']}} if status==403 else {'errors':{'article':['not found']}} if status==404 else {'article':{'slug':'returned'}}
                reply=dict(kind='response',id=value['id'],status=status,body='' if body is None else json.dumps(body))
            process.stdin.write(proposal_bytes(reply)+b'\n');process.stdin.flush()
        process.stdin.close();process.wait(timeout=5);stderr=process.stderr.read();assert process.returncode==0 and not stderr
        process.stdout.close();process.stderr.close()
        assert sentinel.encode() not in proposal_bytes(result)
        WIRE_RESULTS.append(dict(case=case,requests=requests,result=result,private_values_exported=False,network_operations=0))
    return WIRE_RESULTS


class DiagnosticWorkerWire(unittest.TestCase):
    def test_actual_fixed_worker_protocol_preserves_pass_failure_and_transport_boundaries(self):
        results=wire_cases();self.assertEqual(4,len(results))
        for r in results:
            with self.subTest(case=r['case']):
                checks=r['result']['checks']
                if r['case']=='good':self.assertTrue(all(c['passed'] for c in checks))
                elif r['case']=='environment_failure':self.assertEqual('target_not_running',r['result']['transport_error']);self.assertEqual([],checks)
                else:self.assertTrue(any(not c['passed'] for c in checks))
                if r['case']=='automation_failure':self.assertEqual('/api/articles/returned-ats-missing',r['requests'][0]['path'])
                self.assertFalse(r['private_values_exported'])


if __name__=='__main__':unittest.main()
