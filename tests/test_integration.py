import os,unittest
from rd_agent.adapters import import_case,import_predictions
from rd_agent.__main__ import audit
from rd_agent.contracts import Origin
@unittest.skipUnless(os.environ.get('COPILOT_ROOT'),'set COPILOT_ROOT to actual v1.0 directory')
class Integration(unittest.TestCase):
    def setUp(self): self.root=os.environ['COPILOT_ROOT']; self.case=import_case(self.root)
    def test_case_count(self): self.assertEqual(len(self.case),16)
    def test_prediction_count(self): self.assertEqual(len(import_predictions(self.root)),5)
    def test_eva5(self):
        s=next(s for s in self.case if s.sample_id=='EVA5'); p={p.name:p for p in s.properties}
        self.assertEqual(p['loi'].value,37.8); self.assertEqual(p['loi'].evidence.pdf_page,3); self.assertEqual(p['phrr'].evidence.pdf_page,4); self.assertIsNone(p['transmittance'].value)
    def test_pol_basis(self):
        s=next(s for s in self.case if s.sample_id=='LDPE/EVA'); self.assertIsNone(s.basis); self.assertFalse(s.composition_complete); self.assertNotIn('EVA',s.components); self.assertEqual(s.properties[1].value,'HB')
    def test_prediction_distinct(self):
        for s in import_predictions(self.root): self.assertEqual(s.origin,Origin.PREDICTION); self.assertTrue(s.training_blockers('loi'))
    def test_audit(self):
        r=audit(self.root); self.assertEqual(r.status,'OK'); self.assertEqual(r.data['record_count'],21); self.assertEqual(r.data['loi_pre_screen_pass'],0)
