import unittest
from rd_agent.contracts import *
class Contracts(unittest.TestCase):
    def setUp(self): self.e=Evidence('doi:example','Table 1','HUMAN_VERIFIED',3)
    def test_missing_preserved(self): self.assertIsNone(Measurement('loi',None,'%',Origin.LITERATURE).value)
    def test_missing_evidence_rejected(self):
        with self.assertRaises(ValueError): Measurement('loi',30,'%',Origin.LITERATURE)
    def test_invalid_percent(self):
        with self.assertRaises(ValueError): Measurement('loi',101,'%',Origin.LITERATURE,self.e)
    def test_nan(self):
        with self.assertRaises(ValueError): Measurement('loi',float('nan'),'%',Origin.PREDICTION)
    def test_proposal_not_measurement(self):
        with self.assertRaises(ValueError): Measurement('loi',30,'%',Origin.PROPOSAL)
    def test_raw_rating(self):
        for x in ('HB','NR','NC','Fail','V-0','V-1','V-2'): self.assertEqual(Measurement('burning_rating',x,None,Origin.LITERATURE,self.e).value,x)
    def test_mass_balance(self):
        with self.assertRaises(ValueError): Sample('a','a',Origin.LITERATURE,'EVA','wt%',{'EVA':70},True,self.e,())
    def test_unknown_basis(self):
        with self.assertRaises(ValueError): Sample('a','a',Origin.LITERATURE,'EVA',None,{'EVA':100},True,self.e,())
    def test_invalid_page(self):
        with self.assertRaises(ValueError): Evidence('doi:example','Table 1','pending',0)
    def test_prediction_block(self):
        s=Sample('a','a',Origin.PREDICTION,'EVA','wt%',{'EVA':100},True,None,(Measurement('loi',30,'%',Origin.PREDICTION),))
        self.assertIn('origin_not_verified_measurement',s.training_blockers('loi'))
    def test_pending_thickness_blocks(self):
        s=Sample('a','a',Origin.LITERATURE,'EVA','wt%',{'EVA':100},True,self.e,(Measurement('loi',30,'%',Origin.LITERATURE,self.e,{'standard':'example'}),))
        self.assertIn('specimen_thickness_missing',s.training_blockers('loi'))
    def test_complete_pre_screen(self):
        s=Sample('a','a',Origin.LITERATURE,'EVA','wt%',{'EVA':100},True,self.e,(Measurement('loi',30,'%',Origin.LITERATURE,self.e,{'standard':'example','thickness_mm':1}),))
        self.assertEqual(s.training_blockers('loi'),[])
    def test_horizontal_block(self):
        s=Sample('a','a',Origin.LITERATURE,'EVA','wt%',{'EVA':100},True,self.e,(Measurement('burning_rating','HB',None,Origin.LITERATURE,self.e,{'standard':'example','thickness_mm':1,'orientation':'horizontal'}),))
        self.assertIn('vertical_class_scope_unresolved',s.training_blockers('burning_rating'))
    def test_invalid_tool_status(self):
        with self.assertRaises(ValueError): ToolResult('x','made_up')
