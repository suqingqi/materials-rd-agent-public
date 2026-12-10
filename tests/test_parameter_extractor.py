import io
import json
import os
import unittest
from unittest.mock import patch
from rd_agent.parameter_extractor import FIELDS, EXAMPLE, clauses, inspect_request, deepseek_extract
from rd_agent.agent import make_plan, execute, ScientificTools


def proposal(text=EXAMPLE):
    return dict(zip(FIELDS, clauses(text)))

class ExtractorTests(unittest.TestCase):
    def test_complete_workflow(self):
        r=inspect_request(EXAMPLE,proposal())
        self.assertEqual(r['status'],'READY_FOR_REVIEW')
        self.assertEqual(r['task']['parameters']['constraints'],{'max_mean_R':.015})
        plan=make_plan(r['task'])
        with self.assertRaises(ValueError): execute(plan,'wrong',ScientificTools())
        result=execute(plan,plan['plan_id'],ScientificTools())
        self.assertEqual(result['outcome'],'COMPLETED')
        self.assertEqual(result['trace'][0]['result']['data']['recommendations'][0]['thickness_nm'],94)
    def test_missing(self):
        p=proposal();p['substrate']=None
        r=inspect_request(EXAMPLE.replace('基底为N-BK7；',''),p)
        self.assertIn('substrate',r['missing']);self.assertIsNone(r['task'])
    def test_fabricated(self):
        p=proposal();p['thickness']='膜厚50–200 nm'
        self.assertIsNone(inspect_request(EXAMPLE,p)['task'])
    def test_ambiguous(self):
        self.assertIsNone(inspect_request(EXAMPLE+'；膜厚80–150 nm',proposal())['task'])
    def test_strict_bound(self):
        text=EXAMPLE.replace('不超过','低于');self.assertIsNone(inspect_request(text,proposal(text))['task'])
    def test_unsupported_constraint(self):
        self.assertIsNone(inspect_request(EXAMPLE+'；最大反射率不超过2%',proposal())['task'])
    def test_unit(self):
        text=EXAMPLE.replace('50–150 nm','50–150 μm');self.assertIsNone(inspect_request(text,proposal(text))['task'])
    def test_outside_domain(self):
        text=EXAMPLE.replace('400–700 nm','300–700 nm');self.assertIsNone(inspect_request(text,proposal(text))['task'])
    def test_zero_step(self):
        text=EXAMPLE.replace('膜厚步长1 nm','膜厚步长0 nm');self.assertIsNone(inspect_request(text,proposal(text))['task'])
    def test_mock_api(self):
        def opener(req,timeout):
            self.assertEqual(req.full_url,'https://api.deepseek.com/chat/completions')
            payload=json.loads(req.data);self.assertEqual(payload['messages'][1]['content'],EXAMPLE)
            return io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':json.dumps(proposal())}}]}).encode())
        with patch.dict(os.environ,{'DEEPSEEK_API_KEY':'test-only'}):
            self.assertEqual(deepseek_extract(EXAMPLE,opener=opener)['status'],'READY_FOR_REVIEW')

class NaturalLanguageRegressionTests(unittest.TestCase):
    def natural(self):
        text=EXAMPLE.replace('逆向设计单层减反射膜', '请帮我寻找平均反射率最低的单层膜厚度').replace('；最小化平均反射率', '')
        p=proposal()
        p['task']=p['objective']='请帮我寻找平均反射率最低的单层膜厚度'
        return text,p
    def test_combined_task_objective(self):
        text,p=self.natural()
        result=inspect_request(text,p)
        self.assertEqual(result['status'],'READY_FOR_REVIEW')
        self.assertEqual(result['task']['parameters']['objective'],'min_mean_R')
        self.assertEqual(result['task']['parameters']['constraints'],{'max_mean_R':.015})
    def test_verbatim_aliases(self):
        text,p=self.natural()
        p.update(film='MgF2普通光', substrate='N-BK7', objective='平均反射率最低')
        self.assertEqual(inspect_request(text,p)['status'],'READY_FOR_REVIEW')
    def test_fabricated_alias(self):
        text,p=self.natural();p['substrate']='N-SF11'
        self.assertIsNone(inspect_request(text,p)['task'])
    def test_missing_objective_proposal(self):
        text,p=self.natural();p['objective']=None
        self.assertIsNone(inspect_request(text,p)['task'])
    def test_unsupported_multi_layer(self):
        text,p=self.natural();text=text.replace('单层','多层');p['task']=p['objective']=p['task'].replace('单层','多层')
        self.assertIsNone(inspect_request(text,p)['task'])
    def test_conflicting_objective(self):
        text,p=self.natural();text+='；最大化平均反射率'
        self.assertIsNone(inspect_request(text,p)['task'])
    def test_reversed_range(self):
        text,p=self.natural();text=text.replace('50–150','150–50');p['thickness']='膜厚150–50 nm'
        self.assertIsNone(inspect_request(text,p)['task'])
