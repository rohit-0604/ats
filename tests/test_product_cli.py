"""Operator command tests, including independent processes and actual exit/restart."""
from __future__ import annotations

import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.product_cli import main
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
import test_product_workflow as fixtures

REPO = Path(__file__).parents[1]


class ProductCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='ats_product_cli_')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = self.root / 'project'

    def cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main(['--workspace', str(self.workspace), *map(str, args)])
            except SystemExit as exc:
                code = exc.code
        return code, json.loads(out.getvalue()) if out.getvalue().strip().startswith('{') else out.getvalue(), err.getvalue()

    def initialized(self):
        code, status, _ = self.cli('init', '--project-id', fixtures.PROJECT, '--reviewer', 'CLI fixture operator')
        self.assertEqual(0, code); self.assertEqual('requirements_pending', status['stage'])

    def imported(self):
        self.initialized()
        code, status, _ = self.cli('import-requirements', '--source', fixtures.FIXTURES / 'cart_source.json',
            '--draft', fixtures.FIXTURES / 'cart_baseline_draft.json')
        self.assertEqual(0, code)
        return status

    def baseline_args(self, status, decision='approve', request=None):
        return ['review-baseline', '--subject', status['baseline_digest'], '--decision', decision,
            '--expected-sequence', str(status['baseline_review']['project_sequence']),
            '--request-id', request or str(uuid4()), '--reason', 'Explicit CLI review']

    def independent(self, *args):
        return subprocess.run([sys.executable, '-B', '-m', 'app.product_cli', '--workspace', str(self.workspace),
            *map(str, args)], capture_output=True, text=True, timeout=35, cwd=REPO)

    def test_real_cli_commands_reopen_and_exact_subject_inspection(self):
        status = self.imported()
        self.assertEqual(0, self.cli(*self.baseline_args(status))[0])
        code, status, _ = self.cli('submit-scenarios', '--file', fixtures.FIXTURES / 'cart_plan_proposal.json')
        self.assertEqual(0, code)
        args = ['review-plan', '--subject', status['plan_digest'], '--decision', 'approve', '--expected-sequence', '0',
            '--expected-m0-sequence', '1', '--request-id', str(uuid4()), '--reason', 'Reviewed all five scenarios']
        reviewed = self.independent(*args)
        self.assertEqual(0, reviewed.returncode, reviewed.stderr)
        self.assertEqual('plan_reviewed', json.loads(reviewed.stdout)['stage'])
        recovered = self.independent('inspect')
        self.assertEqual(0, recovered.returncode, recovered.stderr)
        result = json.loads(recovered.stdout)
        self.assertEqual(status['plan_digest'], result['plan_history']['decisions'][0]['subject_digest'])
        self.assertEqual(status['baseline_digest'], result['baseline_history']['decisions'][0]['subject_digest'])
        self.assertEqual('disabled', result['execution'])
        self.assertEqual(5, len(result['plan']['scenarios']))
        self.assertEqual('plan_reviewed', json.loads(self.independent('resume').stdout)['stage'])
        code, denied, _ = self.cli('execute')
        self.assertEqual((3, 'execution_disabled', 'WORKER_UNQUALIFIED'),
                         (code, denied['outcome'], denied['code']))

    def test_missing_response_eof_cancel_and_missing_flags_never_approve(self):
        status = self.imported()
        self.assertEqual(2, self.cli('review-baseline')[0])
        # No interactive input is read: empty stdin cannot supply any decision.
        result = subprocess.run([sys.executable, '-B', '-m', 'app.product_cli', '--workspace', str(self.workspace),
            'review-baseline'], input='', capture_output=True, text=True, timeout=25, cwd=REPO)
        self.assertEqual(2, result.returncode)
        for exception in (EOFError, KeyboardInterrupt):
            with patch.object(ProductWorkflow, 'review', side_effect=exception):
                self.assertEqual(130, self.cli(*self.baseline_args(status))[0])
        state = self.cli('inspect')[1]
        self.assertEqual([], state['baseline_history']['decisions'])
        self.assertEqual('baseline_review_required', state['stage'])

    def test_concurrent_stale_operator_processes_cannot_both_approve(self):
        status = self.imported()
        commands = [self.baseline_args(status), self.baseline_args(status)]
        processes = [subprocess.Popen([sys.executable, '-B', '-m', 'app.product_cli', '--workspace', str(self.workspace),
            *command], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=REPO) for command in commands]
        outputs = [p.communicate(timeout=40) for p in processes]
        self.assertEqual([0, 2], sorted(p.returncode for p in processes), outputs)
        failed = next(i for i, p in enumerate(processes) if p.returncode != 0)
        result = self.independent(*commands[failed])
        self.assertEqual(2, result.returncode, result.stderr)
        self.assertEqual('STALE_SEQUENCE', json.loads(result.stdout)['error']['code'])
        self.assertEqual(1, len(self.cli('inspect')[1]['baseline_history']['decisions']))

    def test_actual_process_exit_after_review_commit_and_restart(self):
        status = self.imported()
        request_id = str(uuid4())
        command = dict(schema_version=1, project_id=fixtures.PROJECT, subject_digest=status['baseline_digest'],
            expected_sequence=0, request_id=request_id, decision='approve', reason='Crash fixture review')
        program = '''import json,os,sys
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
workspace=ProductWorkspace(sys.argv[1])
def crash(stage):
    if stage == 'committed' and workspace.baseline.history(workspace.binding.project.project_id).decisions:
        os._exit(73)
workspace.baseline._checkpoint=crash
ProductWorkflow(workspace).review('baseline',json.loads(sys.argv[2]))
'''
        child = subprocess.run([sys.executable, '-B', '-c', program, str(self.workspace), json.dumps(command)],
            capture_output=True, text=True, cwd=REPO, timeout=30)
        self.assertEqual(73, child.returncode, child.stderr)
        recovered = self.independent('resume')
        self.assertEqual(0, recovered.returncode, recovered.stderr)
        self.assertEqual('scenarios_required', json.loads(recovered.stdout)['stage'])
        final = self.cli('inspect')[1]
        self.assertEqual([request_id], [d['request_id'] for d in final['baseline_history']['decisions']])

    def test_import_and_help_have_no_effects_or_legacy_imports(self):
        # Fresh interpreter: detect import-time network, DB, directory or file writes.
        program = '''import os,sys
def guard(event,args):
    if event in ('subprocess.Popen','socket.__new__','socket.connect','os.system','os.mkdir','sqlite3.connect'):
        raise AssertionError('unexpected effect '+event)
    if event=='open':
        mode,flags=args[1],args[2]
        if isinstance(mode,str) and any(c in mode for c in 'wax+') or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            raise AssertionError('write on import')
sys.addaudithook(guard)
from app.product_cli import main
assert 'app.config' not in sys.modules
try: main(['--help'])
except SystemExit as exc: assert exc.code==0
'''
        result = subprocess.run([sys.executable, '-B', '-c', program], capture_output=True, text=True, timeout=25, cwd=REPO)
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertFalse(self.workspace.exists())

    def test_workspace_bound_writes_during_journey_and_terminal_escaping(self):
        self.initialized()
        # Audit a fresh child to avoid a permanent audit hook in the test runner.
        program = '''import os,pathlib,sys
from app.product_cli import main
root=pathlib.Path(sys.argv[1]).resolve()
def contained(value):
    if isinstance(value,(str,bytes,os.PathLike)):
        if not pathlib.Path(value).resolve().is_relative_to(root):
            raise AssertionError('write escaped workspace')
def guard(event,args):
    if event in ('subprocess.Popen','socket.__new__','socket.connect','os.system'):
        raise AssertionError('external effect')
    if event=='open':
        mode,flags=args[1],args[2]
        if isinstance(mode,str) and any(c in mode for c in 'wax+') or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC):
            contained(args[0])
    if event in ('os.mkdir','os.remove','os.rmdir'): contained(args[0])
    if event in ('os.rename','os.link'): contained(args[0]); contained(args[1])
sys.addaudithook(guard)
assert main(['--workspace',sys.argv[1],'import-requirements','--source',sys.argv[2],'--draft',sys.argv[3]])==0
assert main(['--workspace',sys.argv[1],'resume'])==0
from app.core.product_workspace import ProductWorkspace
from app.core.product_workflow import ProductWorkflow
from uuid import uuid4
flow=ProductWorkflow(ProductWorkspace(sys.argv[1]))
status=flow.status()
assert main(['--workspace',sys.argv[1],'review-baseline','--subject',status['baseline_digest'],
    '--decision','approve','--expected-sequence','0','--request-id',str(uuid4()),'--reason','Audit fixture'])==0
assert main(['--workspace',sys.argv[1],'submit-scenarios','--file',sys.argv[4]])==0
status=flow.status()
assert main(['--workspace',sys.argv[1],'review-plan','--subject',status['plan_digest'],
    '--decision','approve','--expected-sequence','0','--expected-m0-sequence','1',
    '--request-id',str(uuid4()),'--reason','Audit all five scenarios'])==0
assert main(['--workspace',sys.argv[1],'inspect'])==0
assert main(['--workspace',sys.argv[1],'execute'])==3
'''
        result = subprocess.run([sys.executable, '-B', '-c', program, str(self.workspace),
            str(fixtures.FIXTURES / 'cart_source.json'), str(fixtures.FIXTURES / 'cart_baseline_draft.json'),
            str(fixtures.FIXTURES / 'cart_plan_proposal.json')],
            capture_output=True, text=True, timeout=25, cwd=REPO)
        self.assertEqual(0, result.returncode, result.stderr)
        # User-provided labels remain JSON-escaped, not raw terminal sequences.
        self.assertNotIn('\x1b', result.stdout)

    def test_argument_errors_never_echo_untrusted_terminal_content(self):
        raw = '\x1b[2Jprivate-canary'
        for args in (('review-baseline', '--decision', raw), ('review-baseline', '--expected-sequence', raw), (raw,)):
            code, output, error = self.cli(*args)
            self.assertEqual(2, code)
            self.assertEqual('INVALID_ARGUMENTS', output['error']['code'])
            self.assertNotIn('private-canary', json.dumps(output) + error)
            self.assertNotIn('\x1b', error)


if __name__ == '__main__':
    unittest.main()
