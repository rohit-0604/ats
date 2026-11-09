"""Fake keys only; strict source parsing, environment containment and safe diagnostics."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from app import credential_launcher as launcher


class CredentialLauncherTests(unittest.TestCase):
    def setUp(self):
        self.key = 'gsk_' + 'A'*40

    def test_explicit_same_line_provider_labels_and_quoted_values(self):
        for line in ('Groq '+self.key, 'GROQ_API_KEY = "'+self.key+'"', '- Groq key: `'+self.key+'`'):
            self.assertEqual(launcher.extract_key(line.encode(), 'groq'), self.key)

    def test_duplicates_cross_provider_unlabelled_and_truncated_values_deny(self):
        for raw in (self.key, 'OpenRouter '+self.key, 'Groq '+self.key+'\nGroq '+self.key,
                    'Groq '+self.key+'-unsupported', 'Groq '+self.key+' explanatory text'):
            with self.assertRaises(launcher.CredentialSetupError) as caught:
                launcher.extract_key(raw.encode(), 'groq')
            self.assertNotIn(self.key, str(caught.exception))

    def test_provider_selection_does_not_substitute_other_credentials(self):
        other='sk-or-v1-'+'B'*40
        raw=('OpenRouter '+other+'\nGroq '+self.key+'\nNVIDIA nvapi-'+'C'*40).encode()
        self.assertEqual(launcher.extract_key(raw,'groq'),self.key)
        self.assertEqual(launcher.extract_key(raw,'openrouter'),other)
        with self.assertRaises(launcher.CredentialSetupError):launcher.extract_key(raw,'unknown')

    def test_invalid_utf8_and_oversized_source_deny_without_input_text(self):
        for raw in (b'\xff', b'x'*(2*1024*1024+1)):
            with self.assertRaises(launcher.CredentialSetupError):launcher.extract_key(raw,'groq')

    def test_environment_contains_only_current_provider_and_safe_runtime_fields(self):
        with patch.dict('os.environ', {'OPENROUTER_API_KEY':'other','GROQ_API_KEY':'old',
                'SSLKEYLOGFILE':'unsafe','HTTPS_PROXY':'unsafe','PYTHONPATH':'unsafe',
                'LANGSMITH_API_KEY':'other'}, clear=True):
            env=launcher.child_environment(self.key)
        self.assertEqual(env[launcher.HANDLE],self.key)
        self.assertFalse(set(env)&{'GROQ_API_KEY','OPENROUTER_API_KEY','SSLKEYLOGFILE','HTTPS_PROXY','PYTHONPATH','LANGSMITH_API_KEY'})

    def child(self, stdout, stderr=b'', returncode=0):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        (Path(temp.name)/'project.json').write_text('{}')
        return temp.name,subprocess.CompletedProcess([],returncode,stdout,stderr)

    def test_child_uses_fixed_cli_and_ephemeral_env_without_key_arguments(self):
        workspace,child=self.child(b'{"stage":"plan_review_required"}')
        def run(args,**kwargs):
            self.assertNotIn(self.key,' '.join(args));self.assertIn('send-native-scenario',args)
            self.assertEqual(kwargs['env'][launcher.HANDLE],self.key)
            return child
        with patch.object(launcher.subprocess,'run',side_effect=run):
            code,output=launcher.run_groq_child(self.key,workspace,'11111111-1111-4111-8111-111111111111')
        self.assertEqual(code,0);self.assertEqual(json.loads(output)['stage'],'plan_review_required')

    def test_nested_encoded_secret_in_stdout_or_stderr_is_not_forwarded(self):
        escaped=''.join('\\u%04x'%ord(c) for c in self.key)
        for out,err in ((json.dumps({'content':escaped}).encode(),b''),(b'{}',self.key.encode())):
            workspace,child=self.child(out,err)
            with patch.object(launcher.subprocess,'run',return_value=child):
                with self.assertRaises(launcher.CredentialSetupError) as caught:
                    launcher.run_groq_child(self.key,workspace,'11111111-1111-4111-8111-111111111111')
            self.assertEqual(str(caught.exception),'CREDENTIAL_CHILD_OUTPUT_REJECTED')

    def test_unexpected_stderr_and_timeout_emit_fixed_errors_only(self):
        workspace,child=self.child(b'{}',b'untrusted diagnostics')
        for effect in (child,subprocess.TimeoutExpired(['secret command'],75,output=self.key.encode())):
            kwargs={'side_effect':effect} if isinstance(effect,Exception) else {'return_value':effect}
            with patch.object(launcher.subprocess,'run',**kwargs):
                with self.assertRaises(launcher.CredentialSetupError) as caught:
                    launcher.run_groq_child(self.key,workspace,'11111111-1111-4111-8111-111111111111')
            self.assertNotIn(self.key,str(caught.exception));self.assertIn('RECONCILE_NO_RETRY',str(caught.exception))

    def test_main_never_echoes_parser_or_loader_exception_inputs(self):
        for args in (['unknown-action',self.key],['check']):
            capture=io.StringIO()
            with patch.object(launcher,'load_groq_key',side_effect=ValueError(self.key)),redirect_stdout(capture):
                self.assertEqual(launcher.main(args),2)
            self.assertNotIn(self.key,capture.getvalue())

    def test_check_does_not_launch_or_persist_environment(self):
        capture=io.StringIO()
        with patch.object(launcher,'load_groq_key',return_value=self.key),patch.object(launcher,'run_groq_child') as child,redirect_stdout(capture):
            self.assertEqual(launcher.main(['check']),0)
        child.assert_not_called();self.assertNotIn(self.key,capture.getvalue())
        self.assertEqual(json.loads(capture.getvalue())['inference_requests_sent'],0)
