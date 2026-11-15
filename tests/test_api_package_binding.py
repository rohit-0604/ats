"""Exact mounted-package custody; temporary files only, no containers or target."""
import base64,hashlib,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.adapters import realworld_execution as execution
from app.core.generation_proposal import proposal_bytes,proposal_digest
from app.product_contracts import ProductError


class MountedPackageBinding(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name);self.directory=self.root/'tmp/fresh'
        self.base=self.directory/'qualification';(self.base/'package/specs').mkdir(parents=True)
        self.raw=b'approved business assertions'
        (self.base/'package/specs/exact.spec.ts').write_bytes(self.raw)
        self.package=SimpleNamespace(payloads=[SimpleNamespace(path='specs/exact.spec.ts',content_base64=base64.b64encode(self.raw).decode())])
        self.q=dict(profile=execution.PACKAGE_BOUND_QUALIFICATION,evidence_directory='tmp/fresh',
            package_digest='sha256:'+'a'*64,assets_digest='sha256:'+'b'*64)
        self.patch=patch.object(execution,'ROOT',self.root);self.patch.start();self.addCleanup(self.patch.stop)
        self.seal_runtime()

    def seal_runtime(self):
        files={p.relative_to(self.base).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in self.base.rglob('*') if p.is_file()}
        raw=proposal_bytes(dict(files=files));(self.directory/'runtime-manifest.json').write_bytes(raw)
        self.q['runtime_digest']=proposal_digest(raw)

    def evidence(self):
        for mode in ('typecheck','boundary','pipe','pipe_limits','list','good','fail','interrupted'):
            record=dict(mode='qualify_'+mode,requests=0,exit={'code':0},ok=True,
                **{key:self.q[key] for key in ('package_digest','runtime_digest','assets_digest')})
            if mode=='good':record.update(requests=11,report={'stats':{'expected':6}})
            if mode=='fail':record.update(requests=6,exit={'code':1},report={'stats':{'skipped':2}})
            if mode=='interrupted':record.update(requests=6,exit={'code':1},interrupted=True)
            (self.directory/f'qualification-{mode}.json').write_bytes(proposal_bytes(record))
        (self.directory/'metadata-preflight.json').write_bytes(proposal_bytes({'fixture_only':True}))
        (self.directory/'focused-verification.json').write_bytes(proposal_bytes(dict(failures=0,errors=0,skips=0,source_unchanged=True)))
        self.q['evidence_digests']={p.name:proposal_digest(p.read_bytes()) for p in self.directory.glob('*.json') if p.name!='runtime-manifest.json'}

    def test_new_assets_are_exact_and_legacy_location_is_preserved(self):
        self.assertEqual(self.base,execution.verify_runtime_assets(self.q,self.package,self.q['runtime_digest']))
        legacy=execution.qualification_assets({'profile':'owned-selected-api-worker-v1'})
        self.assertEqual(self.root/'tmp/api-run-20261110/qualification',legacy[0])

    def test_self_consistent_manifest_cannot_substitute_old_package(self):
        (self.base/'package/specs/exact.spec.ts').write_bytes(b'old package with different assertions');self.seal_runtime()
        with self.assertRaises(ProductError) as error:execution.verify_runtime_assets(self.q,self.package,self.q['runtime_digest'])
        self.assertEqual('API_MOUNTED_PACKAGE_CHANGED',error.exception.code)

    def test_extra_mounted_payload_is_rejected_even_with_new_manifest(self):
        (self.base/'package/specs/foreign.spec.ts').write_bytes(b'foreign');self.seal_runtime()
        with self.assertRaises(ProductError) as error:execution.verify_runtime_assets(self.q,self.package,self.q['runtime_digest'])
        self.assertEqual('API_MOUNTED_PACKAGE_CHANGED',error.exception.code)

    def test_runtime_mutation_cannot_reuse_qualified_digest(self):
        (self.base/'package/specs/exact.spec.ts').write_bytes(b'mutation')
        with self.assertRaises(ProductError) as error:execution.verify_runtime_assets(self.q,self.package,self.q['runtime_digest'])
        self.assertEqual('API_RUNTIME_CHANGED',error.exception.code)

    def test_fresh_modes_match_package_runtime_and_source(self):
        self.evidence();execution.verify_qualification_evidence(self.q)
        for key in ('package_digest','runtime_digest','assets_digest'):
            altered=dict(self.q);altered[key]='sha256:'+'f'*64
            with self.subTest(key=key),self.assertRaises(ProductError) as error:execution.verify_qualification_evidence(altered)
            self.assertEqual('API_QUALIFICATION_SUBJECT_CHANGED',error.exception.code)

    def test_relabelled_historical_mode_records_are_rejected(self):
        self.evidence();path=self.directory/'qualification-good.json';record=json.loads(path.read_bytes())
        for key in ('package_digest','runtime_digest','assets_digest'):record.pop(key)
        path.write_bytes(proposal_bytes(record));self.q['evidence_digests'][path.name]=proposal_digest(path.read_bytes())
        with self.assertRaises(ProductError) as error:execution.verify_qualification_evidence(self.q)
        self.assertEqual('API_QUALIFICATION_SUBJECT_CHANGED',error.exception.code)

    def test_qualification_paths_and_unknown_profiles_fail_closed(self):
        for directory in ('tmp/../fresh','../fresh',str(self.directory),'app',None):
            with self.subTest(directory=directory),self.assertRaises(ProductError):
                execution.qualification_assets(dict(self.q,evidence_directory=directory))
        with self.assertRaises(ProductError):execution.qualification_assets(dict(self.q,profile='unknown'))

    def test_runtime_manifest_cannot_read_parent_paths(self):
        raw=proposal_bytes({'files':{'../outside':hashlib.sha256(b'outside').hexdigest()}})
        (self.directory/'runtime-manifest.json').write_bytes(raw)
        with self.assertRaises(ProductError):execution.verify_runtime_assets(self.q,self.package,proposal_digest(raw))


if __name__=='__main__':unittest.main()
