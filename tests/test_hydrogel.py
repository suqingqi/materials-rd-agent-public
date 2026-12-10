import unittest
from rd_agent.hydrogel import *

def row(i,t,y):return (i,t,1-t,0,0,0,0,y)
def csv_bytes(rows):return (','.join(['',*FEATURES,TARGET])+'\n'+'\n'.join(','.join(map(str,r)) for r in rows)+'\n').encode()
class HydrogelTests(unittest.TestCase):
    def test_parse(self):self.assertEqual(len(parse_csv(csv_bytes([row(0,.2,1)]),1)),1)
    def test_invalid_composition(self):
        with self.assertRaises(ValueError):parse_csv(csv_bytes([(0,1,1,0,0,0,0,1)]),1)
    def test_duplicate(self):
        with self.assertRaises(ValueError):parse_csv(csv_bytes([row(0,.2,1),row(1,.2,2)]),2)
    def test_nonfinite(self):
        with self.assertRaises(ValueError):parse_csv(csv_bytes([row(0,.2,float('nan'))]),1)
    def test_negative(self):
        with self.assertRaises(ValueError):parse_csv(csv_bytes([row(0,.2,-1)]),1)
    def test_blob_reject(self):
        with self.assertRaises(ValueError):verify_blob(b'bad',180)
    def test_snapshot_reordering(self):
        a,b,c=row(0,.1,10),row(1,.2,20),row(0,.3,30)
        tr,te,inc=split_snapshots({2:[a,b],3:[c,b,a]});self.assertEqual(te,[c]);self.assertEqual(inc,{2:2,3:1})
    def test_snapshot_changed_target(self):
        with self.assertRaises(ValueError):split_snapshots({1:[row(0,.1,1)],2:[row(0,.1,2),row(1,.2,3)]})
    def test_snapshot_missing(self):
        with self.assertRaises(ValueError):split_snapshots({1:[row(0,.1,1)],2:[row(0,.2,1),row(1,.3,3)]})
    def test_mean(self):self.assertAlmostEqual(predict('mean',[row(i,i/10,10+i) for i in range(6)],[row(0,.2,0)])[0],12.5)
    def test_knn(self):self.assertAlmostEqual(predict('knn_5',[row(i,i/10,i) for i in range(6)],[row(0,0,0)])[0],2)
    def test_ridge_constant(self):self.assertAlmostEqual(predict('ridge_0.01',[row(i,i/10,42) for i in range(6)],[row(0,.4,0)])[0],42)
    def test_rbf_constant(self):self.assertAlmostEqual(predict('rbf_kernel_ridge',[row(i,i/10,42) for i in range(6)],[row(0,.4,0)])[0],42)
    def test_no_query_label_use(self):
        tr=[row(i,i/10,10+i) for i in range(6)]
        for name in MODELS:self.assertAlmostEqual(predict(name,tr,[row(0,.2,0)])[0],predict(name,tr,[row(0,.2,9999)])[0])
    def test_metrics(self):self.assertEqual(metrics([row(0,.1,1),row(1,.2,3)],[1,3])['r2'],1)
    def test_small_split_rejected(self):
        with self.assertRaises(ValueError):evaluate({1:[row(0,.1,1)],2:[row(0,.1,1),row(1,.2,3)]})
