import unittest
from unittest.mock import Mock
from rd_agent.hybrid_extractor import hybrid_extract, expanded_rules
from rd_agent.parameter_extractor import EXAMPLE
from scripts.evaluate_s4 import CASES, normalize, equal, physics

PARA='请为N-BK7玻璃上的MgF2普通光单层膜选取平均反射率最低的厚度。光从空气垂直入射，厚度60至140纳米，每2纳米取一点，波长420至680纳米，每10纳米取一点，平均反射率上限1.7%。'

class HybridTests(unittest.TestCase):
    def test_original_cases(self):
        for case in CASES:
            with self.subTest(id=case['id']):
                r=hybrid_extract(case['request'],allow_llm=False)
                self.assertTrue(equal(normalize(r),case['expected']))
                if case['expected'] is not None: self.assertTrue(physics(r,case['expected'])['pass'])
    def test_no_api_on_valid(self):
        llm=Mock(side_effect=AssertionError('unexpected API'))
        for s in (EXAMPLE, PARA):
            r=hybrid_extract(s,llm=llm);self.assertEqual(r['status'],'READY_FOR_REVIEW');self.assertFalse(r['api_called'])
        llm.assert_not_called()
    def test_evidence_original(self):
        r=expanded_rules(PARA)
        self.assertEqual(r['task']['request'],PARA)
        self.assertTrue(all(v in PARA for v in r['evidence'].values()))
        self.assertEqual(r['task']['parameters']['grid_nm'],{'min':60,'max':140,'step':2})
    def test_new_paraphrase(self):
        s=PARA.replace('选取','确定').replace('60至140','70至130').replace('每2纳米','每3纳米').replace('420至680','450至650').replace('每10纳米','每5纳米').replace('1.7%','1.4%')
        r=hybrid_extract(s,allow_llm=False)
        self.assertEqual(normalize(r)['thickness'],[70,130,3])
        self.assertEqual(normalize(r)['wavelength'],[450,650,5])
        self.assertAlmostEqual(normalize(r)['max_mean_R'],.014)
    def test_unsupported_stays_blocked(self):
        llm=Mock(return_value={'status':'READY_FOR_REVIEW','task':{'fake':True},'llm_proposed':{'task':'fake'}})
        for s in (PARA.replace('单层','双层'),PARA+'；最大反射率不超过2%',PARA.replace('上限','严格低于'),PARA.replace('每2纳米取一点','每2微米取一点'),PARA.replace('MgF2','SiO2'),PARA.replace('垂直','倾斜')):
            with self.subTest(s=s):
                r=hybrid_extract(s,llm=llm);self.assertIsNone(r['task']);self.assertEqual(r['status'],'NEEDS_REVIEW')
        self.assertGreater(llm.call_count,0)
    def test_known_missing_no_api(self):
        llm=Mock()
        self.assertIsNone(hybrid_extract(EXAMPLE.replace('基底为N-BK7；',''),llm=llm)['task'])
        llm.assert_not_called()
    def test_bad_values(self):
        for s in (PARA.replace('60至140','140至60'),PARA.replace('每2纳米','每0纳米'),PARA.replace('420至680','380至680'),PARA.replace('1.7%','101%'),PARA+'；膜厚80–160 nm'):
            with self.subTest(s=s): self.assertIsNone(hybrid_extract(s,allow_llm=False)['task'])
    def test_unbound_step(self):
        s=PARA.replace('厚度60至140纳米，每2纳米取一点','每2纳米取一点，厚度60至140纳米')
        self.assertIsNone(hybrid_extract(s,allow_llm=False)['task'])
    def test_provider_failure(self):
        r=hybrid_extract(PARA.replace('垂直','倾斜'),llm=Mock(side_effect=ValueError('private error')))
        self.assertIsNone(r['task']);self.assertEqual(r['provider_error'],'ValueError')
        self.assertNotIn('private error',str(r))
