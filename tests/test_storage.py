from contextlib import closing
import os,sqlite3,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from rd_agent.contracts import Evidence,Measurement,Origin,Sample
from rd_agent.storage import Store,RecordConflict
from rd_agent.tools import ToolRegistry
from rd_agent.adapters import import_case,import_predictions

class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.sqlite3'; self.store=Store(self.path)
        e=Evidence('example','Table 1','HUMAN_VERIFIED',2)
        self.sample=Sample('r1','s1',Origin.LITERATURE,'EVA','wt%',{'EVA':100},True,e,(Measurement('loi',30,'%',Origin.LITERATURE,e,{'standard':'example','thickness_mm':1}),Measurement('transmittance',None,'%',Origin.LITERATURE)),{'original':'NR'})
        self.pred=Sample('r2','s1',Origin.PREDICTION,'EVA','wt%',{'EVA':100},True,None,(Measurement('loi',35,'%',Origin.PREDICTION),))
    def seed(self): self.store.import_samples([self.sample,self.pred],'unit fixture')
    def test_roundtrip(self):
        self.seed(); self.assertEqual(Store(self.path).query(record_id='r1'),[self.sample])
    def test_missing_preserved(self):
        self.seed(); self.assertIsNone(self.store.query(record_id='r1')[0].properties[1].value)
    def test_idempotent(self):
        a=self.store.import_samples([self.sample,self.pred],'first'); b=self.store.import_samples([self.pred,self.sample],'repeat')
        self.assertEqual((a['inserted'],b['inserted'],b['unchanged']),(2,0,2)); self.assertEqual(a['batch_sha256'],b['batch_sha256']); self.assertEqual(len(self.store.history()),2)
    def test_atomic_conflict(self):
        self.seed()
        with self.assertRaises(RecordConflict): self.store.import_samples([replace(self.sample,record_id='new'),replace(self.sample,matrix='other')],'conflict')
        self.assertEqual(len(self.store.query()),2); self.assertEqual(len(self.store.history()),1)
    def test_duplicate_batch(self):
        with self.assertRaises(ValueError): self.store.import_samples([self.sample,self.sample],'duplicate')
        self.assertEqual(self.store.query(),[])
    def test_empty_batch(self):
        with self.assertRaises(ValueError): self.store.import_samples([],'empty')
    def test_filters(self):
        self.seed(); self.assertEqual(self.store.query(origin='model_prediction',matrix='EVA',sample_id='s1'),[self.pred])
    def test_filter_sql_injection(self):
        self.seed(); self.assertEqual(self.store.query(sample_id="' OR 1=1 --"),[])
    def test_bad_origin(self):
        with self.assertRaises(ValueError): self.store.query(origin='realish')
    def test_tampered_record(self):
        self.seed()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE records SET payload='{}' WHERE record_id='r1'")
        with self.assertRaises(ValueError): self.store.query(record_id='r1')
    def test_tampered_index(self):
        self.seed()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE records SET matrix='other' WHERE record_id='r1'")
        with self.assertRaises(ValueError): self.store.query(record_id='r1')
    def test_unknown_schema(self):
        with closing(sqlite3.connect(self.path)) as c, c: c.execute('PRAGMA user_version=99')
        with self.assertRaises(ValueError): Store(self.path)
    def test_unrelated_db(self):
        other=Path(self.tmp.name)/'other.db'
        with closing(sqlite3.connect(other)) as c, c: c.execute('CREATE TABLE unrelated (x)')
        with self.assertRaises(ValueError): Store(other)
    def test_unknown_tool(self): self.assertEqual(ToolRegistry(self.store).run('train',{}).status,'INVALID_INPUT')
    def test_invalid_tool_args(self):
        reg=ToolRegistry(self.store)
        for args in ({'target':'unknown'},{},{'target':'loi','force':True},{'target':None}): self.assertEqual(reg.run('training_pre_screen',args).status,'INVALID_INPUT')
    def test_missing_data_tool(self): self.assertEqual(ToolRegistry(self.store).run('query_samples',{}).status,'INSUFFICIENT_EVIDENCE')
    def test_summary(self):
        self.seed(); result=ToolRegistry(self.store).run('dataset_summary',{}); self.assertEqual(result.data['origin_counts'],{'literature_reported':1,'model_prediction':1})
    def test_screen_prediction(self):
        self.seed(); r=ToolRegistry(self.store).run('training_pre_screen',{'target':'loi','origin':'model_prediction'}); self.assertEqual(r.status,'INSUFFICIENT_EVIDENCE'); self.assertEqual(r.data['pre_screen_pass'],0)
    def test_screen_not_authorization(self):
        self.seed(); r=ToolRegistry(self.store).run('training_pre_screen',{'target':'loi','origin':'literature_reported'}); self.assertEqual(r.status,'OK'); self.assertEqual(r.data['pre_screen_pass'],1); self.assertTrue(r.warnings)

@unittest.skipUnless(os.environ.get('COPILOT_ROOT'),'set COPILOT_ROOT for actual release data')
class ActualStoreTests(unittest.TestCase):
    def test_actual_roundtrip_and_reimport(self):
        root=os.environ['COPILOT_ROOT']; samples=import_case(root)+import_predictions(root)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'real.db'; s=Store(path); a=s.import_samples(samples,'actual release'); b=Store(path).import_samples(samples,'repeat')
            self.assertEqual((a['inserted'],b['inserted'],b['unchanged']),(21,0,21)); self.assertEqual(sorted(samples,key=lambda x:x.record_id),Store(path).query())
            registry=ToolRegistry(Store(path)); self.assertEqual(registry.run('dataset_summary',{}).data['origin_counts'],{'literature_reported':16,'model_prediction':5}); r=registry.run('training_pre_screen',{'target':'loi'}); self.assertEqual(r.status,'INSUFFICIENT_EVIDENCE'); self.assertEqual(r.data['pre_screen_pass'],0)
            r=registry.run('query_samples',{'sample_id':'EVA5'}); self.assertEqual(r.data['record_count'],1); self.assertEqual(r.data['records'][0]['properties'][0]['value'],37.8)
