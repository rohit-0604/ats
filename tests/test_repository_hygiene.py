"""Inventory never traverses links or recommends valid, unpaired or referenced caches."""
import importlib.util,json,os,py_compile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location('repository_hygiene',Path(__file__).resolve().parents[1]/'scripts/repository_hygiene.py')
MODULE=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MODULE)


class HygieneInventory(unittest.TestCase):
    def test_git_roles_do_not_confuse_ignored_generated_data_with_source(self):
        self.assertEqual('source',MODULE.category('app/memory/agent_memory.py','tracked'))
        self.assertEqual('generated_artifacts',MODULE.category('playwright_project/tests/test.spec.ts','ignored'))
        self.assertEqual('test_fixtures',MODULE.category('tests/fixtures/results/example.json','tracked'))

    def test_current_and_changed_source_bytecode_are_distinguished(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'module.py';p.write_text('value=1\n');cache=Path(py_compile.compile(str(p),doraise=True))
            self.assertEqual('valid_timestamp',MODULE.cache_state(cache,p))
            p.write_text('value=100000\n')
            self.assertEqual('stale_source_timestamp',MODULE.cache_state(cache,p))

    def test_reference_and_retention_rules_protect_cached_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'app').mkdir();(root/'tmp').mkdir();p=root/'app/module.py';p.write_text('value=1\n');cache=Path(py_compile.compile(str(p),doraise=True));p.write_text('value=100000\n')
            receipt=root/'tmp/receipt.json';receipt.write_text(json.dumps({'path':cache.name}))
            fakegit=lambda root,*args:{'app/module.py'} if args==('ls-files',) else {cache.relative_to(root).as_posix(),'tmp/receipt.json'}
            result=MODULE.inventory(root,git=fakegit)
            self.assertEqual([],result['cache_candidates']);self.assertEqual(1,result['cache_summary']['directly_referenced'][0]);self.assertIn('tmp/receipt.json',result['protected_file_hashes'])
            self.assertTrue(cache.exists());self.assertTrue(receipt.exists())

    def test_only_stale_paired_caches_get_a_hashed_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'app').mkdir();p=root/'app/module.py';p.write_text('value=1\n');cache=Path(py_compile.compile(str(p),doraise=True));p.write_text('value=100000\n')
            fakegit=lambda root,*args:{'app/module.py'} if args==('ls-files',) else {cache.relative_to(root).as_posix()}
            result=MODULE.inventory(root,git=fakegit);self.assertEqual(1,len(result['cache_candidates']));record=result['cache_candidates'][0]
            self.assertEqual(MODULE.digest_file(p),record['source_sha256']);self.assertEqual(MODULE.digest_file(cache),record['sha256']);self.assertTrue(cache.exists())

    def test_hardlinked_stale_cache_is_protected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'app').mkdir();p=root/'app/module.py';p.write_text('value=1\n')
            cache=Path(py_compile.compile(str(p),doraise=True));p.write_text('value=100000\n')
            os.link(cache,root/'retained-copy.pyc')
            fakegit=lambda root,*args:{'app/module.py'} if args==('ls-files',) else {cache.relative_to(root).as_posix(),'retained-copy.pyc'}
            result=MODULE.inventory(root,git=fakegit)
            self.assertEqual([],result['cache_candidates'])
            self.assertEqual(2,result['cache_summary']['protected_location_or_link'][0])
            self.assertTrue(cache.exists());self.assertTrue((root/'retained-copy.pyc').exists())
