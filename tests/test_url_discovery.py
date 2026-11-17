"""Focused offline denials; the authorized journey supplies actual browser proof."""
import copy
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch, MagicMock
from uuid import uuid4

from app.baseline_contracts import canonical_bytes, validate_model
from app.browser_discovery_contracts import BrowserDiscoveryPacketV1, BrowserDiscoveryApprovalV1, URLDiscoveryScopeV1
from app.core.browser_evidence import check_binding, recipe_code, redact, render_report
from app.core.url_discovery import admit, BrowserJourney, contained_file, execute, ROOT, safe_destination
from app.product_contracts import ProductError


def scope():
    return validate_model(URLDiscoveryScopeV1, json.loads((ROOT/'examples/browser-discovery/scope.json').read_text()))


class URLDiscoveryTests(unittest.TestCase):
    def test_scope_is_exact_loopback_finite_and_nonmutating(self):
        original = scope().model_dump(mode='json')
        for delta in ({'allowed_origin':'http://localhost:41873'}, {'starting_url':original['starting_url']+'?token=x'},
                      {'navigation_paths':['/','/../delete']}, {'route_budget':False}, {'profile':'live'},
                      {'seconds':121}, {'read_paths':['/library']}, {'actor':'admin'}):
            with self.subTest(delta=delta), self.assertRaises(Exception):
                validate_model(URLDiscoveryScopeV1, original | delta)

    def test_destination_denies_queries_redirect_origins_encoding_and_unreviewed_gets(self):
        s = scope()
        self.assertTrue(safe_destination(s, s.allowed_origin+'/library', navigation=True))
        self.assertTrue(safe_destination(s, s.allowed_origin+'/api/status'))
        for suffix in ('/logout','/library?token=secret','/%6cibrary','//library','/api/status'):
            self.assertFalse(safe_destination(s,s.allowed_origin+suffix,navigation=True))
        for url in ('https://127.0.0.1:41873/library','http://127.0.0.1:41874/library','http://user@127.0.0.1:41873/library','file:///library'):
            self.assertFalse(safe_destination(s,url))

    def test_uniqueness_requires_same_node_and_two_counts_without_tie_breaking(self):
        page=MagicMock(); loc=page.get_by_role.return_value; target=object()
        recipe={'strategy':'role','value':'Save','role':'button'}
        loc.count.return_value=2
        self.assertEqual('ambiguous',check_binding(page,recipe,target)['status'])
        loc.evaluate.assert_not_called()
        loc.count.return_value=0
        self.assertEqual('missing',check_binding(page,recipe,target)['status'])
        loc.count.return_value=1; loc.evaluate.return_value=False; loc.is_visible.return_value=True
        self.assertEqual('unstable_or_wrong_binding',check_binding(page,recipe,target)['status'])
        loc.evaluate.return_value=True
        self.assertEqual('verified',check_binding(page,recipe,target)['status'])
        loc.count.side_effect=[1,2]
        self.assertEqual('unstable_or_wrong_binding',check_binding(page,recipe,target)['status'])
        loc.first.click.assert_not_called(); loc.nth.assert_not_called()

    def test_network_blocks_write_and_unreviewed_read_before_numeric_send(self):
        packet=SimpleNamespace(scope=scope())
        for method,url in (('POST',packet.scope.allowed_origin+'/library'),('GET','http://127.0.0.1:41874/'),('GET',packet.scope.allowed_origin+'/logout')):
            journey=BrowserJourney(packet,time.perf_counter_ns()+10*1000000000)
            route=MagicMock(); route.request.method=method; route.request.url=url; route.request.resource_type='fetch'
            with patch('app.discovery_child.NumericConnection') as connection:
                journey.route(route)
                connection.assert_not_called()
            route.abort.assert_called_once_with('blockedbyclient')
            self.assertEqual('blocked_before_send',journey.network[0]['disposition'])
            self.assertEqual(0,journey.requests)

    def test_safe_report_and_metadata_never_render_active_source_or_secret_values(self):
        raw='Bearer PRIVATEVALUE token=secret https://example.invalid/x?auth=sensitive user@example.invalid\n- textbox "User": private input'
        clean=redact(raw)
        for denied in ('PRIVATEVALUE','token=secret','auth=sensitive','user@example.invalid','private input'):
            self.assertNotIn(denied,clean)
        report=render_report(dict(run_id='<script>alert(1)</script>',status='partial',packet_digest='sha256:x',counts={},states=[],edges=[],network=[],unknowns=['<img src=x onerror=alert(1)>']))
        self.assertNotIn(b'<script>',report);self.assertIn(b'&lt;script&gt;',report)
        self.assertNotIn(b'<img',report)
        self.assertEqual('page.get_by_role("button", name="Save", exact=True)',recipe_code({'strategy':'role','value':'Save','role':'button'}))

    def test_asset_and_review_changes_reject_before_any_process(self):
        packet=SimpleNamespace()
        with patch('app.core.url_discovery.validate_model', side_effect=[packet,SimpleNamespace(packet_digest='sha256:'+'0'*64)]), \
             patch('app.core.url_discovery.canonical_bytes', return_value=b'changed'), \
             patch('app.core.url_discovery.subprocess.run') as child:
            with self.assertRaises(ProductError) as found:
                admit({}, {})
            self.assertEqual('DISCOVERY_REVIEW_DIGEST_MISMATCH',found.exception.code);child.assert_not_called()
        for path in ('../secret','/absolute','C:/secret','app/../secret','app\\secret'):
            with self.assertRaises(Exception):contained_file(path)

    def test_consumed_unknown_claim_never_launches_or_retries(self):
        parent=ROOT/'artifacts/url-discovery'
        parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            output=Path(directory); packet=SimpleNamespace(run_id=str(uuid4()),scope=scope())
            approval=SimpleNamespace(model_dump=lambda **k:{'decision':'test_only'})
            with patch('app.core.url_discovery.admit',return_value=(packet,approval)), \
                 patch('app.core.url_discovery.canonical_bytes',return_value=b'{}'), \
                 patch('app.core.url_discovery.parse_json',return_value={}), \
                 patch('app.core.url_discovery.read_bounded',return_value=b'{}'), \
                 patch('app.core.url_discovery.subprocess.run') as child:
                # Genuine exclusive claim file, absent result. Outcome remains unknown.
                from app.core.product_workspace import byte_digest
                (output/'claim.json').write_text('{}')
                with patch('app.core.url_discovery.parse_json',side_effect=[{}, {}, {'packet_digest':byte_digest(b'{}'),'approval':{'decision':'test_only'}}]):
                    with self.assertRaises(ProductError) as found:execute('packet','approval',output)
                self.assertEqual('DISCOVERY_PREVIOUS_ATTEMPT_UNKNOWN',found.exception.code)
                child.assert_not_called()

    def test_real_integer_claim_publication_and_cached_unknown_replay(self):
        import subprocess
        from app.core.product_workspace import byte_digest
        parent=ROOT/'artifacts/url-discovery';parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as directory:
            packet=validate_model(BrowserDiscoveryPacketV1,dict(schema_version=1,run_id=str(uuid4()),scope=scope(),source_hashes={},
                playwright_version='unit-fixture',browser_executable='fixture',browser_sha256='sha256:'+'0'*64,fixture_routes={},fixture_source_hashes={}))
            approval=validate_model(BrowserDiscoveryApprovalV1,dict(schema_version=1,packet_digest=byte_digest(canonical_bytes(packet)),
                decision='approve_one_bounded_local_discovery',authorization_ref='synthetic_unit_only_not_runtime_authority'))
            with patch('app.core.url_discovery.admit',return_value=(packet,approval)), \
                 patch('app.core.url_discovery.read_bounded',wraps=__import__('app.core.baseline_files',fromlist=['read_bounded']).read_bounded), \
                 patch('app.core.url_discovery.subprocess.run',side_effect=subprocess.TimeoutExpired('unit-fixture',1)) as child:
                p=Path(directory)/'packet.json';a=Path(directory)/'approval.json'
                p.write_bytes(canonical_bytes(packet));a.write_bytes(canonical_bytes(approval))
                first=execute(p,a,directory)
                self.assertEqual('unknown',first['status']);self.assertEqual(1,child.call_count)
                claim=json.loads((Path(directory)/'claim.json').read_text())
                self.assertIs(type(claim['deadline']),int)
                second=execute(p,a,directory)
                self.assertEqual(first,second);self.assertEqual(1,child.call_count)


if __name__=='__main__':unittest.main()
