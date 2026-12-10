import json, tempfile, unittest, os
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from rd_agent.agent import make_plan, execute, ScientificTools, digest, route, validate_plan
from rd_agent.contracts import Evidence, Measurement, Origin, Sample, ToolResult
from rd_agent.storage import Store
from rd_agent.llm_planner import openai_route

ROOT=Path(__file__).resolve().parents[1]
def task(request='查询样品',parameters=None,**kw): return {'task_id':'t1','request':request,'parameters':parameters or {},**kw}
def example(name): return json.loads((ROOT/'examples'/f'agent_{name}.json').read_text())
def run(t,tools=None):
    p=make_plan(t);return execute(p,p['plan_id'],tools or ScientificTools())

class AgentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=Store(Path(self.tmp.name)/'test.db')
        e=Evidence('fixture','table','PENDING',1)
        self.store.import_samples([Sample('r','EVA5',Origin.LITERATURE,'EVA','wt%',{'EVA':100},True,e,(Measurement('loi',30,'%',Origin.LITERATURE,e),))],'test fixture')
    def test_route_evidence(self): self.assertEqual(route('查询EVA5'),'evidence_search')
    def test_route_summary(self): self.assertEqual(route('数据库概况'),'data_summary')
    def test_route_readiness(self): self.assertEqual(route('LOI训练预审'),'training_readiness')
    def test_route_optical_forward(self): self.assertEqual(route('计算多层膜光谱'),'optical_forward')
    def test_route_optical_inverse(self): self.assertEqual(route('逆向设计'),'optical_inverse')
    def test_route_hydrogel_benchmark(self): self.assertEqual(route('水凝胶预测评测'),'hydrogel_benchmark')
    def test_route_replay(self): self.assertEqual(route('主动学习'),'hydrogel_replay')
    def test_ambiguous(self):
        with self.assertRaises(ValueError): make_plan(task('查询后做逆向设计'))
    def test_unsupported(self):
        with self.assertRaises(ValueError): make_plan(task('预测一切材料的性能'))
    def test_no_inferred_params(self):
        with self.assertRaises(ValueError): make_plan(task('逆向设计100nm'))
    def test_unknown_keys(self):
        with self.assertRaises(ValueError): make_plan(task(parameters={'force':True}))
    def test_nonfinite_reject(self):
        with self.assertRaises(ValueError): make_plan(task(parameters={'sample_id':float('nan')}))
    def test_explicit_override(self): self.assertEqual(make_plan(task('其他',intent='data_summary'))['planner'],'explicit')
    def test_planner_only_intent(self):
        t=task('任意描述',{'sample_id':'EVA5'});p=make_plan(t,lambda r,k:'evidence_search');self.assertEqual(p['steps'][0]['arguments'],t['parameters']);self.assertEqual(p['planner'],'external_planner')
    def test_bad_planner(self):
        for ret in (None,{'intent':'evidence_search','arguments':{}},'shell'):
            with self.assertRaises(ValueError): make_plan(task(),lambda r,k:ret)
    def test_approval_before_calls(self):
        p=make_plan(task());
        class NoCall:
            def run(self,*a): raise AssertionError('must not call')
        with self.assertRaises(ValueError): execute(p,'wrong',NoCall())
    def test_modified_args(self):
        p=make_plan(task(parameters={'sample_id':'EVA5'}));p['steps'][0]['arguments']['sample_id']='other'
        with self.assertRaises(ValueError): validate_plan(p)
    def test_rehashed_tool_injection(self):
        p=make_plan(task());p['steps'][0]['tool']='shell';p['plan_id']=digest({k:v for k,v in p.items() if k!='plan_id'})
        with self.assertRaises(ValueError): validate_plan(p)
    def test_evidence(self):
        r=run(example('evidence'),ScientificTools(self.store));self.assertEqual(r['outcome'],'COMPLETED');self.assertEqual(r['trace'][0]['result']['data']['record_count'],1)
        self.assertEqual(r['trace'][0]['result_sha256'],digest(r['trace'][0]['result']))
    def test_training_two_steps(self):
        r=run(example('readiness'),ScientificTools(self.store));self.assertEqual(r['executed_steps'],2);self.assertEqual(r['outcome'],'INSUFFICIENT_EVIDENCE');self.assertEqual(r['trace'][1]['result']['data']['pre_screen_pass'],0)
    def test_stop_on_missing(self):
        r=run(task('训练预审',{'target':'loi','sample_id':'missing'}),ScientificTools(self.store));self.assertEqual(r['executed_steps'],1);self.assertEqual(r['outcome'],'INSUFFICIENT_EVIDENCE')
    def test_no_db(self): self.assertEqual(run(example('evidence'))['outcome'],'INSUFFICIENT_EVIDENCE')
    def test_forward(self): self.assertEqual(run(example('mgf2_bk7'))['outcome'],'COMPLETED')
    def test_inverse(self):
        r=run(example('mgf2_inverse'));self.assertEqual(r['trace'][0]['result']['data']['recommendations'][0]['thickness_nm'],94)
    def test_infeasible(self): self.assertEqual(run(example('mgf2_infeasible'))['outcome'],'NO_FEASIBLE_DESIGN')
    def test_bad_optics(self):
        t=example('mgf2_bk7');t['parameters']['wavelengths_nm']=[100];self.assertEqual(run(t)['outcome'],'INVALID_INPUT')
    def test_hydrogel_missing(self): self.assertEqual(run(example('hydrogel'))['outcome'],'INSUFFICIENT_EVIDENCE')
    def test_hydrogel_partial(self):
        p=Path(self.tmp.name);(p/'df_180.csv').write_text('bad');self.assertEqual(run(example('hydrogel'),ScientificTools(hydrogel_dir=p))['outcome'],'INSUFFICIENT_EVIDENCE')
    def test_hydrogel_wrong_hash(self):
        p=Path(self.tmp.name)
        for n in (180,289,316,341): (p/f'df_{n}.csv').write_text('bad')
        self.assertEqual(run(example('hydrogel'),ScientificTools(hydrogel_dir=p))['outcome'],'INVALID_INPUT')
    def test_tool_crash(self):
        class Crash:
            def run(self,*a): raise RuntimeError('error')
        self.assertEqual(run(task(),Crash())['outcome'],'ERROR')
    def test_wrong_result(self):
        class Wrong:
            def run(self,*a): return ToolResult('wrong','OK')
        self.assertEqual(run(task(),Wrong())['outcome'],'ERROR')
    def test_mock_llm(self):
        class Response:
            def __enter__(self):return self
            def __exit__(self,*a):pass
            def read(self,*a):return json.dumps({'choices':[{'message':{'content':'{"intent":"optical_forward"}'}}]}).encode()
        def opener(req,timeout):
            self.assertEqual(req.full_url,'https://api.openai.com/v1/chat/completions');body=json.loads(req.data);self.assertEqual(json.loads(body['messages'][1]['content']),{'request':'计算','parameter_keys':['layers']});return Response()
        with patch.dict(os.environ,{'OPENAI_API_KEY':'test-only','RD_AGENT_OPENAI_MODEL':'test-model'}): self.assertEqual(openai_route('计算',('layers',),opener=opener),'optical_forward')
    def test_llm_no_key(self):
        with patch.dict(os.environ,{'OPENAI_API_KEY':'','RD_AGENT_OPENAI_MODEL':''}):
            with self.assertRaises(ValueError): openai_route('test',())

if __name__=='__main__': unittest.main()
