"""Selected M3 on captured controlled fixtures; no live authority or Docker sends."""
import copy,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
from app.core.baseline_review import freeze_baseline,validate_draft
from app.baseline_contracts import canonical_bytes
from app.selected_plan_contracts import parse_plan
from app.plan_contracts import canonical_plan_bytes
from app.core.selected_api_compiler import build_candidate
from app.selected_artifact_contracts import canonical_package_bytes,SelectedApiPackageV1,selected_digest
from app.core.generation_proposal import proposal_bytes
from app.core.selected_api_results import reconcile_selected_api,render_report
from app.core.api_execution import APIExecution,_Run
from app.result_contracts import ResultError
from app.product_contracts import ProductError

ROOT=Path(__file__).resolve().parents[1]


class SelectedAPIResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=freeze_baseline(validate_draft((ROOT/'examples/realworld/article-ownership/baseline.draft.json').read_bytes()))
        cls.plan=parse_plan((ROOT/'docs/realworld/operator-m1-20261110/plan.json').read_bytes())
        env=proposal_bytes(dict(schema_version=1,environment_ref='realworld-disposable-api-v1',origin='http://realworld-api:3000',
            build_digest='sha256:b2b5103a33fa050212e46e43c1f2624de0d894ece0f7144cadf94a1143f2a58b',status='proposed_not_authorized'))
        parent=SimpleNamespace(plan_review_effective=True,baseline_approval_sequence=1,plan_approval_sequence=1)
        c=build_candidate(cls.plan,cls.base,parent,env)
        cls.package=SelectedApiPackageV1.model_validate(dict(**c.model_dump(mode='python'),digest=selected_digest(c.qualification,c.artifact)))
        assert cls.package.digest=='sha256:a4b47f2896489082ad03a221808a1588168f2fb8ec36de86ab3de13677b2b3fd'

    def receipt(self,code=0):
        return dict(source='controlled_fixture',run_id=str(uuid4()),attempt_id=str(uuid4()),
            baseline_digest=self.base.digest,plan_digest=self.plan.digest,selection_digest=self.package.qualification.selection_digest,
            package_digest=self.package.digest,termination=dict(status='completed',exit_code=code))

    def report(self,case='good',native=None,receipt=None):
        raw=proposal_bytes(native) if native is not None else (ROOT/f'tests/fixtures/results/selected-api-{case}.json').read_bytes()
        return reconcile_selected_api(canonical_bytes(self.base),canonical_plan_bytes(self.plan),canonical_package_bytes(self.package),raw,
            receipt or self.receipt(0 if case=='good' else 1))

    def test_six_controlled_passes_resolve_ids_without_full_plan_cast(self):
        r=self.report()
        self.assertEqual(6,len(r['tests']));self.assertTrue(all(t['outcome']=='passed' for t in r['tests']))
        self.assertEqual(5,sum(c['status']=='passed' for c in r['criteria']))
        self.assertEqual(2,sum(c['status']=='HOLD' for c in r['criteria']))
        self.assertEqual(2,sum(c['status']=='deferred' for c in r['criteria']))
        self.assertEqual(self.package.digest,r['package_digest'])
        self.assertEqual('controlled_fixture',r['source'])
        self.assertEqual([],r['reconciliation']['verified_support_criterion_ids'])
        self.assertFalse(r['execution_authorized'])

    def test_actual_fixture_failure_preserves_downstream_skips_and_oracles(self):
        r=self.report('fail');outcomes=[t['outcome'] for t in r['tests']]
        self.assertEqual((3,1,2),(outcomes.count('passed'),outcomes.count('failed'),outcomes.count('skipped')))
        failed=next(c for c in r['criteria'] if c['status']=='failed')
        self.assertIn('403',failed['expected_outcome']);self.assertIn('forbidden',failed['expected_outcome'])
        self.assertIn('Unadjudicated',r['defect_classification'])

    def test_changed_package_parent_selection_or_baseline_cannot_rebind_results(self):
        for field in ('package_digest','baseline_digest','plan_digest','selection_digest'):
            receipt=self.receipt();receipt[field]='sha256:'+'f'*64
            with self.assertRaises(ResultError):self.report(receipt=receipt)

    def test_native_path_identity_is_qualified_not_basename_title_matching(self):
        native=json.loads((ROOT/'tests/fixtures/results/selected-api-good.json').read_bytes())
        native['config']['rootDir']='/unrelated/specs'
        with self.assertRaises(ResultError):self.report(native=native)
        native=json.loads((ROOT/'tests/fixtures/results/selected-api-good.json').read_bytes())
        native['suites'][0]['specs'][0]['file']='foreign.spec.ts'
        r=self.report(native=native)
        self.assertFalse(r['evidence_eligible']);self.assertFalse(any(c['status']=='passed' for c in r['criteria']))

    def test_report_refuses_retry_repeat_or_foreign_configuration(self):
        for field,value in [('retries',1),('repeatEach',2),('name','foreign')]:
            native=json.loads((ROOT/'tests/fixtures/results/selected-api-good.json').read_bytes())
            native['config']['projects'][0][field]=value
            with self.assertRaises(ResultError):self.report(native=native)

    def test_runner_pass_claim_cannot_replace_host_observed_requests(self):
        receipt=self.receipt();receipt.update(source='owned_realworld_worker',calls=[],final_dataset={'table_counts':{'User':2,'Article':0,'Comment':0,'Tag':0}})
        result=self.report(receipt=receipt)
        self.assertFalse(result['evidence_eligible'])
        self.assertFalse(any(c['status']=='passed' for c in result['criteria']))
        self.assertEqual(6,len(result['host_transcript_issues']))

    def test_render_retains_full_scope_and_escapes_expected_content(self):
        report=self.report();report['criteria'][0]['expected_outcome']='<script>bad</script>|fake [bad](javascript:bad)'
        text=render_report(report).decode()
        self.assertIn('HOLD',text);self.assertIn('deferred',text);self.assertNotIn('<script>',text)
        self.assertIn('&lt;script&gt;',text)
        self.assertIn('\\[bad\\]',text)


class PrivateEvidence(unittest.TestCase):
    def test_qualification_boolean_without_bound_evidence_is_rejected(self):
        from app.core.api_execution import verify_qualification_evidence
        with self.assertRaises(ProductError) as error:
            verify_qualification_evidence({'qualified':True,'evidence_digests':{}})
        self.assertEqual('API_QUALIFICATION_INCOMPLETE',error.exception.code)
    def test_failed_login_response_is_returned_and_recorded_without_adopting_a_session(self):
        from contextlib import nullcontext
        from app.core.scenario_design import DesignStepV1
        import time
        with tempfile.TemporaryDirectory() as folder:
            run=object.__new__(_Run);run.dir=Path(folder);run.secrets=[];run.calls=[{},{}];run.dispatches=2
            run.captures={};run.values={};run.container_ids={'target':'fixture'};run.blocked=False
            run.step_owners=[str(uuid4())];run.started=time.monotonic();run.p=SimpleNamespace(seconds=240)
            run.s=SimpleNamespace(workspace=SimpleNamespace(baseline=None,reviews=None));run.check=lambda:None
            step=DesignStepV1(operation='login',actor='a',session=None,resource=None,payload={},status=200,
                checks=[dict(path='user.token',operator='nonempty',value=None)],saves={'a_session':'user.token'})
            response=dict(status=401,body='{"errors":{"credentials":["invalid"]}}')
            with patch('app.adapters.realworld_execution.authority_guards',return_value=nullcontext()),patch('app.adapters.realworld_execution.docker',return_value=proposal_bytes(response)) as send:
                actual,_=run.send(dict(method='POST',path='/api/users/login',authorization=None,body={}),step)
            self.assertEqual(response,actual);self.assertEqual(1,send.call_count)
            self.assertTrue(run.blocked);self.assertEqual({},run.captures)
            self.assertEqual(401,run.calls[-1]['status']);self.assertFalse(run.calls[-1]['checks'][0]['passed'])

    def test_consumed_claim_with_missing_result_cannot_dispatch_again(self):
        from app.core.baseline_files import write_export
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);rid=str(uuid4())
            service=APIExecution(SimpleNamespace(path=lambda name:root/name))
            service.packet=lambda _:SimpleNamespace(run_id=rid)
            write_export(root/('api-claim-'+rid+'.json'),proposal_bytes({'claimed':True}))
            with patch('app.adapters.realworld_execution.docker',side_effect=AssertionError('NO_SEND')):
                with self.assertRaises(ProductError) as error:service.execute('sha256:'+'b'*64)
            self.assertEqual('API_RUN_UNCERTAIN_NO_RESEND',error.exception.code)

    def test_wrong_actor_or_operation_is_rejected_before_private_pipe(self):
        run=object.__new__(_Run);run.calls=[{},{}];run.values={};run.captures={'a_session':'session-a'}
        run.steps=[SimpleNamespace(operation='read',resource=None,session='a_session',payload={})]
        run.ops={'read':SimpleNamespace(method='GET',route='/api/user')}
        run.send=unittest.mock.Mock(side_effect=AssertionError('NO_PIPE'))
        for method,path,session in [('GET','/api/user','Token session-b'),('DELETE','/api/articles/item','Token session-a')]:
            with self.assertRaises(ProductError):run.handle(dict(kind='request',id=1,method=method,path=path,authorization=session,body={}))
        run.send.assert_not_called()

    def test_only_diagnostic_ansi_is_admitted_and_raw_text_is_retained(self):
        from app.core.selected_api_results import decode_native_report
        value={'errors':[{'message':'\x1b[31mretained failure\x1b[0m'}]}
        self.assertEqual(value,decode_native_report(proposal_bytes(value)))
        for value in [{'title':'\x1b[31mwrong field'}, {'errors':[{'message':'\x1b]unsafe escape'}]}]:
            with self.assertRaises(ResultError):decode_native_report(proposal_bytes(value))

    def test_plain_encoded_attachment_and_hex_credentials_are_rejected(self):
        import base64
        run=object.__new__(_Run);run.secrets=['private-sentinel-12345']
        for raw in [b'private-sentinel-12345',b'707269766174652d73656e74696e656c2d3132333435',
            proposal_bytes(dict(attachment=base64.b64encode(b'{"token":"private-sentinel-12345"}').decode()))]:
            with self.assertRaises(ProductError):run.assert_private_free(raw)
        run.assert_private_free(proposal_bytes(dict(token_nonempty=True)))

    def test_capture_lookup_and_payload_resolution_never_leave_placeholders(self):
        run=object.__new__(_Run);run.values={'email':'synthetic'};run.captures={'session':'captured'}
        self.assertEqual({'user':{'email':'synthetic'}},run.resolve({'user':{'email':'$email'}}))
        self.assertEqual('captured',run.resolve('$session'))
        self.assertEqual('forbidden',run.field({'errors':{'article':['forbidden']}},'errors.article[0]'))

    def test_cached_replay_never_touches_docker_or_authorizes_new_effects(self):
        from app.core.baseline_files import write_export
        from app.core.generation_proposal import proposal_digest
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);run_id=str(uuid4());digest='sha256:'+'a'*64
            workspace=SimpleNamespace(path=lambda name:root/name)
            service=APIExecution(workspace);service.packet=lambda _:SimpleNamespace(run_id=run_id)
            report=proposal_bytes({'outcome':'controlled_fixture_only'})
            write_export(root/'report.json',report)
            result=dict(packet_digest=digest,report_file='report.json',report_digest=proposal_digest(report))
            write_export(root/('api-result-'+run_id+'.json'),proposal_bytes(result))
            with patch('app.adapters.realworld_execution.docker',side_effect=AssertionError('NO_SEND')):
                self.assertEqual(result,service.replay(digest))


class DockerResourcePreflight(unittest.TestCase):
    def test_qualification_directory_cannot_leave_task_artifacts(self):
        from app.core.api_execution import verify_qualification_evidence
        names={'qualification-'+mode+'.json' for mode in ('typecheck','boundary','pipe','pipe_limits','list','good','fail','interrupted')}|{'metadata-preflight.json','focused-verification.json'}
        for directory in ('../outside','app','tmp/../app',str(ROOT/'app'),None):
            with self.subTest(directory=directory),self.assertRaises(ProductError) as error:
                verify_qualification_evidence(dict(evidence_directory=directory,evidence_digests={n:'sha256:'+'a'*64 for n in names}))
            self.assertEqual('API_QUALIFICATION_PATH',error.exception.code)

    def test_name_collisions_never_stop_existing_resources_or_create_new_ones(self):
        import time
        from app.api_execution_contracts import APIExecutionPacketV1
        packet=APIExecutionPacketV1.model_validate(json.loads((ROOT/'docs/realworld/api-execution-20261110/operation.proposed.json').read_bytes())['packet'])
        for collision,launch_attempted in ((n,a) for n in (packet.target_name,packet.worker_name,packet.data_volume) for a in (False,True)):
            with self.subTest(collision=collision,launch_attempted=launch_attempted),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);run=object.__new__(_Run)
                run.p=packet;run.s=SimpleNamespace(_path=lambda name:root/name);run.digest='sha256:'+'a'*64
                run.started=time.monotonic();run.dir=root;run.calls=[];run.dispatches=0;run.container_ids={}
                run.values={};run.secrets=[];run.captures={};run.worker=SimpleNamespace(poll=lambda:0) if launch_attempted else None;run.blocked=False;run.stats=[]
                run.inspect=unittest.mock.Mock(side_effect=ProductError('API_CONTAINER_POLICY_MISMATCH'))
                def read_only(args,**kwargs):
                    if args[:2] in (['container','inspect'],['volume','inspect']):
                        return b'["existing"]' if args[-1]==collision else None
                    if args[0]=='inspect':return b'a'*64
                    raise AssertionError('MUTATION_AFTER_NAME_COLLISION')
                with patch('app.adapters.realworld_execution.docker',side_effect=read_only) as operations:
                    result=run.run()
                self.assertEqual('API_RESOURCE_ALREADY_EXISTS',result['failure'])
                self.assertEqual(0,result['requests'])
                self.assertFalse(any(c.args[0][0] in ('stop','create','run','start','exec') for c in operations.call_args_list))

    def inspect(self,args,stderr,*,missing=True):
        from app.core.api_execution import docker
        process=SimpleNamespace(returncode=1,stdout=b'[]\n',stderr=stderr)
        with patch('app.adapters.realworld_execution.subprocess.run',return_value=process) as invoke:
            result=docker(args,missing=missing)
        self.assertEqual(['docker',*args],invoke.call_args.args[0])
        return result

    def test_exact_missing_container_and_lowercase_missing_volume_are_absent(self):
        for args,stderr in [
            (['container','inspect','fixture-target'],b'Error response from daemon: No such container: fixture-target\n'),
            (['inspect','--format','{{.Id}}','fixture-worker'],b'Error: No such object: fixture-worker\n'),
            (['volume','inspect','fixture-data'],b'Error response from daemon: get fixture-data: no such volume\n'),
        ]:
            with self.subTest(args=args):self.assertIsNone(self.inspect(args,stderr))

    def test_daemon_access_transport_and_foreign_resource_errors_fail_closed(self):
        for stderr in [b'permission denied',b'error during connect: no such file or directory',
            b'Error response from daemon: No such container: other-target\n']:
            with self.subTest(stderr=stderr),self.assertRaises(ProductError):
                self.inspect(['container','inspect','fixture-target'],stderr)

    def test_absence_is_not_accepted_without_explicit_missing_policy(self):
        with self.assertRaises(ProductError):
            self.inspect(['volume','inspect','fixture-data'],
                b'Error response from daemon: get fixture-data: no such volume\n',missing=False)


if __name__=='__main__':unittest.main()
