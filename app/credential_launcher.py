"""Local-only credential loading into one trusted ATS CLI child; never an issuer.

Only explicit provider-labelled single-line credentials are supported. No dotenv,
credential arguments, persistent environment writes, provider probing or fallback.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from uuid import UUID

from app.core.baseline_files import read_bounded, validate_path
from app.core.groq_proposal_transport import _contains_credential

ROOT = Path(__file__).resolve().parents[1]
HANDLE = 'ATS_GROQ_FIRST_CALL_KEY'
PATTERNS = {
    'groq': r'gsk_[A-Za-z0-9]{20,252}',
    'openrouter': r'sk-or-v1-[A-Za-z0-9_-]{20,256}',
    'nvidia': r'nvapi-[A-Za-z0-9_-]{20,256}',
}


class CredentialSetupError(Exception):
    """Codes only. Never attach input, exception text or secret values."""


def extract_key(raw: bytes, provider: str) -> str:
    if provider not in PATTERNS or len(raw) > 2 * 1024 * 1024:
        raise CredentialSetupError('CREDENTIAL_FORMAT_UNSUPPORTED')
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeError:
        raise CredentialSetupError('CREDENTIAL_FORMAT_UNSUPPORTED') from None
    token = PATTERNS[provider]
    # An extra occurrence, even an identical repeated key, is ambiguous.
    if len(re.findall(token, text)) != 1:
        raise CredentialSetupError('CREDENTIAL_MISSING_OR_AMBIGUOUS')
    label = re.escape(provider) + r'(?:[ _-]*(?:api[ _-]*)?(?:key|token))?'
    line_pattern = (r'\s*(?:[-*]\s+)?' + label + r'\s*[:=\-]?\s*'
                    r'(?P<quote>[`\"\x27]?)(?P<value>' + token + r')(?P=quote)\s*')
    matches = [m for line in text.splitlines()
               if (m := re.fullmatch(line_pattern, line, re.IGNORECASE))]
    if len(matches) != 1:
        raise CredentialSetupError('CREDENTIAL_LABEL_MISMATCH')
    value = matches[0]['value']
    # Prefix matching is case-sensitive, as it is in the native resolver.
    if re.fullmatch(token, value) is None or provider == 'groq' and len(value) > 256:
        raise CredentialSetupError('CREDENTIAL_FORMAT_UNSUPPORTED')
    return value


def load_groq_key() -> str:
    source = validate_path(ROOT / 'Models_Apis.md', exists=True)
    tracked = subprocess.run(['git', 'ls-files', '--', 'Models_Apis.md'], cwd=ROOT,
        capture_output=True, timeout=10, check=False)
    ignored = subprocess.run(['git', 'check-ignore', '--quiet', '--', 'Models_Apis.md'],
        cwd=ROOT, capture_output=True, timeout=10, check=False)
    if tracked.returncode != 0 or tracked.stdout.strip() or ignored.returncode != 0:
        raise CredentialSetupError('CREDENTIAL_SOURCE_NOT_PRIVATE')
    before = source.stat()
    value = extract_key(read_bounded(source, 2*1024*1024), 'groq')
    after = source.stat()
    if (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns) != (
            after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns):
        raise CredentialSetupError('CREDENTIAL_SOURCE_CHANGED')
    return value


def child_environment(key: str) -> dict[str, str]:
    # Do not inherit provider keys, tracing settings, PYTHONPATH, proxies or TLS logs.
    system = os.environ.get('SystemRoot', r'C:\Windows')
    result = {'SystemRoot': system, 'WINDIR': system,
              'PATH': str(Path(system) / 'System32'),
              'PYTHONNOUSERSITE': '1', 'PYTHONDONTWRITEBYTECODE': '1', HANDLE: key}
    for name in ('TEMP', 'TMP'):
        if value := os.environ.get(name):
            result[name] = value
    return result


def run_groq_child(key: str, workspace: str, request_id: str) -> tuple[int, bytes]:
    # Fixed executable/module/action: no arbitrary program, provider, endpoint or key arg.
    path = validate_path(Path(workspace) / 'project.json', exists=True).parent
    if str(UUID(request_id)) != request_id:
        raise CredentialSetupError('CREDENTIAL_LAUNCH_ARGUMENTS_INVALID')
    environment = child_environment(key)
    try:
        child = subprocess.run([str(ROOT / '.venv/Scripts/python.exe'), '-B', '-m',
            'app.product_cli', '--workspace', str(path), 'send-native-scenario',
            '--request-id', request_id], cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True, timeout=75,
            check=False)
    except subprocess.TimeoutExpired:
        raise CredentialSetupError('CREDENTIAL_CHILD_TIMEOUT_RECONCILE_NO_RETRY') from None
    except Exception:
        raise CredentialSetupError('CREDENTIAL_CHILD_LAUNCH_FAILED') from None
    finally:
        environment.pop(HANDLE, None)
    # Never forward raw stderr or exception messages, including timeout diagnostics.
    if len(child.stdout) > 131072 or len(child.stderr) > 131072:
        raise CredentialSetupError('CREDENTIAL_CHILD_OUTPUT_REJECTED')
    if _contains_credential(child.stdout, key) or _contains_credential(child.stderr, key):
        raise CredentialSetupError('CREDENTIAL_CHILD_OUTPUT_REJECTED')
    if child.stderr:
        raise CredentialSetupError('CREDENTIAL_CHILD_STDERR_REDACTED_RECONCILE_NO_RETRY')
    try:
        data = json.loads(child.stdout)
        if not isinstance(data, dict):
            raise ValueError()
    except (ValueError, UnicodeError):
        raise CredentialSetupError('CREDENTIAL_CHILD_OUTPUT_REJECTED') from None
    if child.returncode not in (0, 2, 3, 130):
        raise CredentialSetupError('CREDENTIAL_CHILD_FAILED_RECONCILE_NO_RETRY')
    return child.returncode, json.dumps(data, ensure_ascii=True, sort_keys=True).encode('ascii')


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        raise CredentialSetupError('CREDENTIAL_LAUNCH_ARGUMENTS_INVALID')


def main(argv=None) -> int:
    try:
        parser = SafeParser(description='Private local key loading; no persistent configuration.')
        actions = parser.add_subparsers(dest='action', required=True)
        actions.add_parser('check', help='Validate local Groq credential without printing it or sending')
        send = actions.add_parser('send-groq-scenario', help='One existing admitted ATS operation; no retry')
        send.add_argument('--workspace', required=True)
        send.add_argument('--request-id', required=True)
        args = parser.parse_args(argv)
        key = load_groq_key()
        if args.action == 'check':
            print(json.dumps(dict(credential_setup='ready', provider='groq', handle=HANDLE,
                configuration_scope='trusted_child_process_only', raw_values_emitted=False,
                source_modified=False, inference_requests_sent=0), sort_keys=True))
            return 0
        code, output = run_groq_child(key, args.workspace, args.request_id)
        sys.stdout.buffer.write(output + b'\n')
        return code
    except CredentialSetupError as error:
        print(json.dumps({'error': {'code': str(error)}}, sort_keys=True))
        return 2
    except (Exception, KeyboardInterrupt):
        # A fixed diagnostic instead of repr, traceback, argv or input-bearing errors.
        print('{"error":{"code":"CREDENTIAL_SETUP_FAILED"}}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
