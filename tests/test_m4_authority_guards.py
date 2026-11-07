"""Mandatory feasibility gate: independent real Windows processes, no M4 app code."""
from contextlib import contextmanager
import json
from pathlib import Path
from queue import Queue, Empty
import sqlite3
import subprocess
import sys
import tempfile
from threading import Thread
import time
import unittest
from m4_support import Authorities
from app.core import package_review_service as reviews


@contextmanager
def raw_guards(authorities, read=True):
    connections=[]
    try:
        for path in (authorities.baseline.path, authorities.packages.path):
            header=path.read_bytes()[:100]
            if header[18:20] != b'\x01\x01': raise ValueError('UNSUPPORTED_JOURNAL')
            con=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,isolation_level=None,timeout=.2)
            connections.append(con)
            con.execute('BEGIN')
            if read: con.execute('SELECT name FROM sqlite_master').fetchall()
            if con.execute('PRAGMA journal_mode').fetchone()[0] != 'delete':
                raise ValueError('UNSUPPORTED_JOURNAL')
        yield connections
    finally:
        for con in reversed(connections):con.close()


class Child:
    def __init__(self,a,kind,long_writer=False):
        digest=a.subject.digest if kind=='m0' else a.fixture['package']['digest']
        self.p=subprocess.Popen([sys.executable,'-B',str(Path(__file__).with_name('m4_process_helper.py')),
            'revoke',kind,str(a.root),a.project,digest]+(['long_writer'] if long_writer else []),stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,text=True,encoding='utf-8')
        self.q=Queue()
        def reader():
            for line in self.p.stdout:self.q.put(json.loads(line))
        self.thread=Thread(target=reader,daemon=True);self.thread.start()
    def get(self,timeout=10):return self.q.get(timeout=timeout)
    def commit(self):
        self.p.stdin.write('commit\n');self.p.stdin.flush()
        assert self.get()['stage']=='enter_commit'
    def close(self):
        if self.p.poll() is None:self.p.kill()
        self.p.wait(timeout=10); self.thread.join(timeout=2)
        for stream in (self.p.stdin,self.p.stdout,self.p.stderr):stream.close()


class AuthorityGuardFeasibility(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.a=Authorities(self.tmp.name)
    def child(self,kind,long_writer=False):
        child=Child(self.a,kind,long_writer);self.addCleanup(child.close)
        self.assertEqual('before_commit',child.get()['stage']);return child
    def effective(self):
        return reviews.assess_package_review(self.a.packages,self.a.baseline,self.a.fixture['package']['digest'])
    def test_gate_read_transactions_hold_revocation_through_T(self):
        for kind in ('m0','m2r'):
            with self.subTest(authority=kind):
                if kind=='m2r':
                    # Each subtest needs an approved, independent authority chain.
                    directory=Path(self.tmp.name)/'second';directory.mkdir();self.a=Authorities(directory)
                with raw_guards(self.a):
                    child=self.child(kind)
                    self.assertTrue(self.effective().package_review_effective)
                    child.commit()
                    with self.assertRaises(Empty):child.get(.25)
                    marker=sqlite3.connect(self.a.root/'T.sqlite3',isolation_level=None)
                    try:
                        marker.execute('CREATE TABLE launches(id INTEGER PRIMARY KEY)')
                        marker.execute('BEGIN IMMEDIATE');marker.execute('INSERT INTO launches VALUES(1)')
                        marker.execute('COMMIT');at_T=time.perf_counter_ns()
                    finally:marker.close()
                    self.assertIsNone(child.p.poll())
                result=child.get();self.assertEqual('committed',result['stage'])
                self.assertGreater(result['time'],at_T)
                self.assertFalse(self.effective().package_review_effective)
    def test_gate_revocation_committed_before_guard_denies(self):
        for kind in ('m0','m2r'):
            with self.subTest(authority=kind):
                if kind=='m2r':
                    directory=Path(self.tmp.name)/'second';directory.mkdir();self.a=Authorities(directory)
                child=self.child(kind);child.commit();self.assertEqual('committed',child.get()['stage'])
                with raw_guards(self.a):self.assertFalse(self.effective().package_review_effective)
    def test_gate_BEGIN_without_read_is_not_a_guard(self):
        # Deliberately omit both schema read and journal PRAGMA: BEGIN alone is lazy.
        con=sqlite3.connect(self.a.baseline.path,isolation_level=None)
        try:
            con.execute('BEGIN');child=self.child('m0');child.commit()
            self.assertEqual('committed',child.get()['stage'])
        finally:con.close()
    def test_gate_pending_writer_blocks_new_public_reader_and_releases(self):
        with raw_guards(self.a):
            child=self.child('m0',long_writer=True);child.commit()
            with self.assertRaises(Empty):child.get(.2)
            started=time.monotonic()
            with self.assertRaises(Exception) as caught:self.a.baseline.inspect(self.a.project,self.a.subject.digest)
            self.assertEqual('STORE_BUSY',caught.exception.code)
            self.assertGreaterEqual(time.monotonic()-started,4.5)
        result=child.get()
        self.assertIn(result['stage'],('committed','error'))
        # A timed-out writer may roll back; both cases remain inspectable after release.
        self.a.baseline.inspect(self.a.project,self.a.subject.digest)
    def test_gate_exception_releases_locks(self):
        with self.assertRaisesRegex(RuntimeError,'fixture'):
            with raw_guards(self.a):raise RuntimeError('fixture')
        child=self.child('m2r');child.commit();self.assertEqual('committed',child.get()['stage'])
    def test_gate_WAL_rejected_without_opening_reader_sidecars(self):
        con=sqlite3.connect(self.a.packages.path)
        self.assertEqual('wal',con.execute('PRAGMA journal_mode=WAL').fetchone()[0]);con.close()
        before={p.name:p.read_bytes() for p in self.a.root.iterdir()}
        with self.assertRaisesRegex(ValueError,'UNSUPPORTED_JOURNAL'):
            with raw_guards(self.a):pass
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.a.root.iterdir()})
