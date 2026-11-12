"""Executable denial before legacy config, credential loading or effect imports."""
import ast
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY = ('main', 'app.config', 'app.core.react_controller', 'app.core.evaluator_engine',
          'app.agents.repair_agent', 'app.hitl.hitl_manager', 'app.llm.router')


class SecureFoundationTests(unittest.TestCase):
    def test_each_legacy_entry_denies_before_sensitive_imports_and_effects(self):
        # A new process prevents sys.modules caching from concealing an import.
        code = r'''
import builtins, importlib, json, pathlib, socket, subprocess, sys
sys.path.insert(0, sys.argv[1])
target = sys.argv[2]
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if name in ('dotenv', 'openai', 'playwright', 'langgraph', 'app.config') and name != target:
        raise AssertionError('SENSITIVE_IMPORT_REACHED')
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
def no_effect(*args, **kwargs): raise AssertionError('EFFECT_REACHED')
socket.socket = subprocess.Popen = pathlib.Path.mkdir = no_effect
from app.legacy_boundary import LegacyPathDenied
try:
    importlib.import_module(target)
except LegacyPathDenied as error:
    assert error.code == 'LEGACY_PATH_DISABLED'
else:
    raise AssertionError('LEGACY_ENTRY_NOT_DENIED')
assert 'dotenv' not in sys.modules
print(json.dumps({'denied': target}))
'''
        with tempfile.TemporaryDirectory() as folder:
            for target in LEGACY:
                with self.subTest(target=target):
                    result = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT), target],
                                            cwd=folder, capture_output=True, text=True, timeout=15)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), {'denied': target})
            self.assertEqual(list(Path(folder).iterdir()), [])

    def test_supported_product_imports_have_no_legacy_dependency(self):
        code = r'''
import builtins, sys
sys.path.insert(0, sys.argv[1])
original = builtins.__import__
denied = ('app.config','app.llm.router','app.core.react_controller','app.core.evaluator_engine','app.agents.repair_agent','app.hitl.hitl_manager')
def guarded(name, *args, **kwargs):
    if name in denied: raise AssertionError('LEGACY_IMPORT_FROM_PRODUCT')
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
import app.product_cli, app.operator_console
from app.core.api_execution import APIExecution
from app.core.diagnostic_trials import DiagnosticTrials
from app.adapters.application_profiles import load_profile
assert load_profile('vikunja-task-v1').execution_authorized is False
assert not set(denied) & sys.modules.keys()
'''
        result = subprocess.run([sys.executable, '-B', '-c', code, str(ROOT)],
                                cwd=ROOT, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_cli_denies_even_help_before_configuration(self):
        result = subprocess.run([sys.executable, '-B', str(ROOT/'main.py'), '--help'],
                                cwd=ROOT, capture_output=True, text=True, timeout=15)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('LEGACY_PATH_DISABLED', result.stderr)
        self.assertNotIn('Missing API keys', result.stderr)

    def test_generic_request_boundary_has_no_target_constants(self):
        text = (ROOT/'app/core/application_adapters.py').read_text()
        tree = ast.parse(text)
        literals = [n.value.lower() for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        for value in literals:
            self.assertFalse(any(word in value for word in ('realworld', 'vikunja', '/api/articles', '/api/v1/tasks')))
