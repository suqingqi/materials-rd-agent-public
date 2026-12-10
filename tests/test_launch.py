import os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from rd_agent.launch import read_copilot,COPILOT_FILES
from rd_agent.acceptance import cases,evaluate_external
from rd_agent.storage import Store

class LaunchTests(unittest.TestCase):
    def test_zip_missing(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'empty.zip'
            with zipfile.ZipFile(p,'w') as z:z.writestr('other','abc')
            with self.assertRaises(ValueError):read_copilot(p)
    def test_zip_duplicate(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'duplicate.zip'
            with zipfile.ZipFile(p,'w') as z:
                for prefix in ('first/','second/'):
                    for rel in COPILOT_FILES:z.writestr(prefix+rel,'bad')
            with self.assertRaises(ValueError):read_copilot(p)
    def test_zip_inconsistent_roots(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'wrong.zip'
            with zipfile.ZipFile(p,'w') as z:
                for i,rel in enumerate(COPILOT_FILES):z.writestr(str(i)+'/'+rel,'bad')
            with self.assertRaises(ValueError):read_copilot(p)
    def test_case_identifiers(self):
        xs=cases();self.assertEqual(len(xs),24);self.assertEqual(len({x[0] for x in xs}),24)
    def test_blocked_is_not_pass(self):
        with patch('rd_agent.acceptance.importlib.util.find_spec',return_value=None):r=evaluate_external()
        self.assertEqual(r['hydrogel_python']['status'],'BLOCKED');self.assertEqual(r['tmm']['status'],'BLOCKED');self.assertEqual(r['live_llm']['status'],'NOT_RUN')
    @unittest.skipUnless(os.environ.get('COPILOT_ZIP'),'actual ZIP required')
    def test_actual_zip(self):
        records=read_copilot(os.environ['COPILOT_ZIP']);self.assertEqual(len(records),21)
        with tempfile.TemporaryDirectory() as t:
            s=Store(Path(t)/'local.sqlite3');self.assertEqual(s.import_samples(records,'test')['inserted'],21);self.assertEqual(s.import_samples(records,'test')['unchanged'],21)
