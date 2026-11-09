"""Trusted setup helper behavior in synthetic modules; target execution stays forbidden."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RealWorldSetupTests(unittest.TestCase):
    def probe(self, scenario):
        node = shutil.which('node')
        self.assertIsNotNone(node, 'Node is required for this explicitly scoped helper check')
        environment = {key: value for key, value in os.environ.items()
                       if key.upper() in {'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP'}}
        result = subprocess.run([node, '--experimental-vm-modules', '--disable-warning=ExperimentalWarning',
            str(ROOT/'tests/realworld_setup_probe.mjs'), scenario], cwd=ROOT, env=environment,
            capture_output=True, timeout=12)
        self.assertEqual(0, result.returncode, 'Synthetic helper probe failed; raw outputs withheld')
        self.assertEqual(b'', result.stderr, 'Unexpected probe diagnostics withheld')
        value = json.loads(result.stdout)
        self.assertEqual(0, value['actualNetworkRequests'])
        self.assertFalse(value['actualApplicationExecuted'])
        self.assertTrue(value['privateFilesOnlyInMemory'])
        return value

    def test_fixed_seed_is_eight_requests_and_exact_returned_slug_only(self):
        value = self.probe('seed')
        self.assertEqual((0, 8, 1, 0), (value['exitCode'], value['requestCount'], value['publicCount'], value['diagnosticCount']))
        self.assertEqual('/api/articles/returned-uuid-123', value['requests'][-1]['path'])
        self.assertFalse(any(row['method'] == 'DELETE' for row in value['requests']))

    def test_existing_original_setup_claim_prevents_resend(self):
        value = self.probe('duplicate')
        self.assertEqual((2, 0, 0), (value['exitCode'], value['requestCount'], value['publicCount']))

    def test_wrong_identity_stops_before_article_creation(self):
        value = self.probe('wrong-identity')
        self.assertEqual(2, value['exitCode'])
        self.assertEqual(4, value['requestCount'])
        self.assertEqual(0, value['publicCount'])

    def test_redirect_and_response_byte_limits_stop_without_retry(self):
        for scenario in ('redirect', 'oversized'):
            value = self.probe(scenario)
            self.assertEqual((2, 1, 0), (value['exitCode'], value['requestCount'], value['publicCount']))

    def test_unknown_creation_result_never_retries_or_auto_cleans_up(self):
        value = self.probe('unknown-create')
        self.assertEqual((2, 7, 0), (value['exitCode'], value['requestCount'], value['publicCount']))
        self.assertEqual(1, sum(row == {'path': '/api/articles', 'method': 'POST'} for row in value['requests']))

    def test_a_private_value_as_returned_slug_is_not_followed_or_exported(self):
        value = self.probe('private-slug')
        self.assertEqual((2, 7, 0), (value['exitCode'], value['requestCount'], value['publicCount']))

    def test_cleanup_checks_owner_deletes_only_receipted_slug_and_confirms_absence(self):
        value = self.probe('cleanup')
        self.assertEqual((0, 3, 1), (value['exitCode'], value['requestCount'], value['publicCount']))
        self.assertEqual(['GET', 'DELETE', 'GET'], [row['method'] for row in value['requests']])
        self.assertEqual('/api/user', value['requests'][0]['path'])
        self.assertEqual(value['requests'][1]['path'], value['requests'][2]['path'])

    def test_expired_owner_and_malformed_cleanup_slug_send_nothing(self):
        for scenario in ('expired-cleanup', 'bad-cleanup-slug'):
            value = self.probe(scenario)
            self.assertEqual((2, 0, 0), (value['exitCode'], value['requestCount'], value['publicCount']))

    def test_untrusted_action_is_not_echoed_and_cannot_send(self):
        value = self.probe('unknown-action')
        self.assertEqual((2, 0, 0), (value['exitCode'], value['requestCount'], value['publicCount']))
        self.assertEqual('unsupported', value['diagnosticAction'])


if __name__ == '__main__':
    unittest.main()
