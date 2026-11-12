"""HTTP and projection denials, independent of live targets or private workspaces."""
from contextlib import redirect_stderr
from http.client import HTTPConnection
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest

from app.operator_console import ConsoleServer
from app.core.operator_read_model import ConsoleDataError, OperatorReadModel, child, checks, json_file, text, outcome_counts, scenario_steps, claim_started_at


class Reader:
    def __init__(self):
        self.calls = 0
        self.fail = False

    def snapshot(self):
        self.calls += 1
        if self.fail:
            raise RuntimeError('password=PRIVATE_CANARY C:\\private\\sessions')
        return {'read_only': True, 'source': 'fixture', 'runs': []}


class OperatorHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = Reader()
        cls.server = ConsoleServer(0, cls.reader)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, method='GET', path='/', headers=None):
        con = HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            con.request(method, path, headers=headers or {})
            response = con.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            con.close()

    def cookie(self):
        status, headers, _ = self.request()
        self.assertEqual(status, 200)
        self.assertIn('HttpOnly', headers['Set-Cookie'])
        self.assertIn('SameSite=Strict', headers['Set-Cookie'])
        return headers['Set-Cookie'].split(';')[0]

    def test_navigation_bootstrap_and_security_headers(self):
        status, headers, raw = self.request()
        self.assertEqual(status, 200)
        self.assertIn(b'ATS', raw)
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(headers['X-Frame-Options'], 'DENY')
        self.assertIn("form-action 'none'", headers['Content-Security-Policy'])
        self.assertNotIn('Access-Control-Allow-Origin', headers)

    def test_read_requires_session(self):
        self.assertEqual(self.request(path='/api/snapshot')[0], 403)
        status, _, raw = self.request(path='/api/snapshot', headers={'Cookie': self.cookie()})
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(raw)['read_only'])

    def test_only_reviewed_modules_and_icons_are_served(self):
        for path, mime in [('/executions.js', 'text/javascript'), ('/ui.js', 'text/javascript'),
                           ('/icons/search.svg', 'image/svg+xml')]:
            with self.subTest(path=path):
                status, headers, raw = self.request(path=path)
                self.assertEqual(status, 200)
                self.assertIn(mime, headers['Content-Type'])
                self.assertTrue(raw)
                self.assertIn("default-src 'none'", headers['Content-Security-Policy'])
        for path in ['/icons/provenance.json', '/icons/LICENSE', '/icons/../app.js',
                     '/icons/not-approved.svg', '/app.ts', '/models.js?token=PRIVATE_CANARY']:
            with self.subTest(path=path):
                self.assertEqual(self.request(path=path)[0], 404)

    def test_forged_session_denied(self):
        self.assertEqual(self.request(path='/api/snapshot', headers={'Cookie': 'ats_console=forged'})[0], 403)

    def test_cross_origin_and_rebinding_denied_before_read(self):
        count = self.reader.calls
        for headers in [{'Host': 'attacker.invalid'}, {'Origin': 'https://attacker.invalid'},
                        {'Sec-Fetch-Site': 'cross-site'}, {'Sec-Fetch-Site': 'same-site'}]:
            with self.subTest(headers=headers):
                self.assertEqual(self.request(path='/api/snapshot', headers={**headers, 'Cookie': self.cookie()})[0], 403)
        self.assertEqual(self.reader.calls, count)

    def test_all_mutations_denied_including_legacy_f01(self):
        count = self.reader.calls
        for method in ['POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'TRACE', 'CONNECT', 'HEAD']:
            with self.subTest(method=method):
                self.assertEqual(self.request(method, '/api/repair', {'Cookie': self.cookie()})[0], 405)
        self.assertEqual(self.reader.calls, count)

    def test_no_arbitrary_files_exports_urls_or_legacy_routes(self):
        for path in ['/api/repair', '/repair', '/execute', '/api/review', '/api/run', '/api/export',
                     '/Models_Apis.md', '/.env', '/../../project.json', '/%2e%2e/.env',
                     '/api/snapshot?path=C:/private/secret', '/api/snapshot?run_id=forged',
                     '/api/snapshot?url=https://attacker.invalid', '/?token=PRIVATE_CANARY']:
            with self.subTest(path=path):
                status, _, raw = self.request(path=path, headers={'Cookie': self.cookie()})
                self.assertEqual(status, 404)
                self.assertNotIn(b'PRIVATE_CANARY', raw)

    def test_error_contains_no_private_exception_and_logs_no_request(self):
        capture = io.StringIO()
        self.reader.fail = True
        try:
            with redirect_stderr(capture):
                status, _, raw = self.request(path='/api/snapshot', headers={'Cookie': self.cookie()})
                self.request(path='/?token=PRIVATE_CANARY')
            self.assertEqual(status, 503)
            self.assertNotIn(b'PRIVATE_CANARY', raw)
            self.assertNotIn(b'C:', raw)
            self.assertEqual(capture.getvalue(), '')
        finally:
            self.reader.fail = False

    def test_requests_with_bodies_or_transfer_encoding_denied(self):
        for headers in [{'Content-Length': '1'}, {'Transfer-Encoding': 'chunked'}]:
            self.assertEqual(self.request(headers=headers)[0], 403)

    def test_only_loopback_binding(self):
        self.assertEqual(self.server.server_address[0], '127.0.0.1')


class OperatorProjectionTests(unittest.TestCase):
    def test_admission_time_uses_original_claim_and_matching_packet(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'claim.json'
            path.write_text(json.dumps({'packet_digest': 'exact', 'started_epoch': 0}))
            self.assertEqual(claim_started_at(path, 'exact'), '1970-01-01T00:00:00Z')
            with self.assertRaises(ConsoleDataError):
                claim_started_at(path, 'other')
            path.write_text(json.dumps({'packet_digest': 'exact', 'started_epoch': True}))
            with self.assertRaises(ConsoleDataError):
                claim_started_at(path, 'exact')

    def test_public_https_source_survives_path_redaction(self):
        url = 'https://github.com/realworld-apps/realworld/blob/abc/specs/api/test.hurl'
        self.assertEqual(text(url), url)
        self.assertEqual(text('http://example.invalid/public'), 'http://example.invalid/public')
        self.assertNotIn('PRIVATE_CANARY', text('C:/private/PRIVATE_CANARY'))
        self.assertNotIn('PRIVATE_CANARY', text('\\\\server\\private\\PRIVATE_CANARY'))

    def test_url_credentials_are_withheld(self):
        self.assertNotIn('PRIVATE_CANARY', text('https://user:PRIVATE_CANARY@example.invalid/report'))

    def test_unknown_and_error_outcomes_do_not_disappear_or_pass(self):
        result = outcome_counts(['passed', 'timed_out', 'error', 'unknown', 'skipped', 'not_run'])
        self.assertEqual(sum(result.values()), 6)
        self.assertEqual(result['passed'], 1)
        self.assertEqual((result['timed_out'], result['error'], result['unknown']), (1, 1, 1))

    def test_manual_scenario_keeps_unresolved_design_visible(self):
        value = scenario_steps(['MANUAL DESIGN ONLY: view controls', 'UNRESOLVED: browser session not qualified'])
        self.assertIn('UNRESOLVED', value[1])

    def test_session_values_withheld_but_check_result_preserved(self):
        v = checks([dict(path='user.token', expected='PRIVATE_CANARY', observed='PRIVATE_CANARY', passed=True)])
        self.assertNotIn('PRIVATE_CANARY', json.dumps(v))
        self.assertTrue(v[0]['passed'])
        self.assertEqual(v[0]['observed'], '[value withheld]')

    def test_secrets_and_local_paths_redacted_from_free_text(self):
        values = ['Bearer PRIVATE_CANARY', 'password=PRIVATE_CANARY', 'api_key:PRIVATE_CANARY',
                  'gsk_PRIVATE_CANARY', 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhIn0.signature',
                  'C:\\private\\PRIVATE_CANARY', '-----BEGIN RSA ' + 'PRIVATE KEY-----']
        for value in values:
            with self.subTest(value=value):
                self.assertNotIn('PRIVATE_CANARY', text(value))
                self.assertIn('[redacted]', text(value))

    def test_url_queries_and_fragments_are_not_exported(self):
        self.assertNotIn('PRIVATE_CANARY', text('https://example.invalid/report?key=PRIVATE_CANARY#x'))

    def test_business_checks_retain_operator_and_original_expected(self):
        v = checks([dict(name='delete.status', expected=403, observed=204, passed=False),
                    dict(path='errors.article[0]', operator='contains', expected='forbidden', observed=None, passed=False)])
        self.assertEqual((v[0]['expected'], v[0]['observed'], v[0]['passed']), (403, 204, False))
        self.assertEqual(v[1]['operator'], 'contains')

    def test_missing_corrupt_and_hash_mismatch_fail_explicitly(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'evidence.json'
            with self.assertRaises(Exception):
                json_file(path)
            path.write_bytes(b'corrupt')
            with self.assertRaises(ValueError):
                json_file(path)
            path.write_bytes(b'{"passed":6}')
            with self.assertRaises(ConsoleDataError):
                json_file(path, 'sha256:'+'0'*64)

    def test_stored_reference_cannot_escape(self):
        for name in ['../secret', 'C:/secret', 'https://example.invalid', '..', '/secret', 'a/b.json']:
            with self.subTest(name=name):
                with self.assertRaises(ConsoleDataError):
                    child(Path.cwd(), name)

    def test_absent_catalog_cannot_promote_evidence(self):
        with self.assertRaises(ConsoleDataError):
            OperatorReadModel(Path.cwd())._custody('run:forged', Path.cwd())

    def test_error_projection_is_generic(self):
        e = OperatorReadModel._error('run', 'safe-id')
        self.assertEqual(e['code'], 'EVIDENCE_UNAVAILABLE_OR_CORRUPT')


if __name__ == '__main__':
    unittest.main()
