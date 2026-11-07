"""Gate before bridge implementation: actual authority writers and V2 commit.

Expected ordering is independently stated here, not returned by a fake authority.
"""
from pathlib import Path
from queue import Empty
import tempfile
import time
import unittest

from m4_support import Authorities
from test_m4_authority_guards import Child
from app.core.lifecycle_service import authority_guards
from app.core.execution_lifecycle_store import ExecutionLifecycleStore
from app.core.package_review_service import assess_package_review


class V2AuthorityFeasibility(unittest.TestCase):
    def test_m5_ac_12_13_real_revokers_ordered_after_v2_T(self):
        for kind in ('m0', 'm2r'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as root:
                authorities = Authorities(root)
                store = ExecutionLifecycleStore(Path(root) / 'v2.sqlite3')
                store.create(store.path, b'{}', b'{}')
                with authority_guards(authorities.baseline, authorities.packages, store.path):
                    child = Child(authorities, kind, long_writer=True)
                    try:
                        self.assertEqual('before_commit', child.get()['stage'])
                        self.assertTrue(assess_package_review(authorities.packages, authorities.baseline,
                                                             authorities.fixture['package']['digest']).package_review_effective)
                        child.commit()
                        with self.assertRaises(Empty):
                            child.get(.25)
                        with store.transaction() as connection:
                            connection.execute('UPDATE state SET content=?', (b'{"T":true}',))
                        at_T = time.perf_counter_ns()
                        self.assertIsNone(child.p.poll())
                    except BaseException:
                        child.close()
                        raise
                try:
                    result = child.get()
                    self.assertEqual('committed', result['stage'])
                    self.assertGreater(result['time'], at_T)
                    self.assertFalse(assess_package_review(authorities.packages, authorities.baseline,
                                                          authorities.fixture['package']['digest']).package_review_effective)
                finally:
                    child.close()

    def test_m5_ac_12_13_revocation_before_v2_transaction_denies(self):
        for kind in ('m0', 'm2r'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as root:
                authorities = Authorities(root)
                store = ExecutionLifecycleStore(Path(root) / 'v2.sqlite3')
                store.create(store.path, b'{}', b'{}')
                child = Child(authorities, kind)
                try:
                    self.assertEqual('before_commit', child.get()['stage'])
                    child.commit()
                    self.assertEqual('committed', child.get()['stage'])
                finally:
                    child.close()
                with authority_guards(authorities.baseline, authorities.packages, store.path):
                    self.assertFalse(assess_package_review(authorities.packages, authorities.baseline,
                                                          authorities.fixture['package']['digest']).package_review_effective)
                    with store.open() as connection:
                        self.assertEqual(b'{}', connection.execute('SELECT content FROM state').fetchone()[0])
