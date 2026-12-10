import json, os, tempfile, threading, unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from rd_agent.workbench import Workspace, make_server
from rd_agent.adapters import import_case, import_predictions
from rd_agent.storage import Store

class WorkbenchTest(unittest.TestCase):
    def setUp(self):
        self.ws=Workspace(); self.server=make_server(self.ws,0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    def request(self,path,body=None,headers=None):
        h={'X-Workbench-Token':self.ws.token,'Content-Type':'application/json'};h.update(headers or {})
        with urlopen(Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers=h),timeout=20) as r:
            return r.read(),r.headers
    def get(self,path): return json.loads(self.request(path)[0])
    def post(self,path,obj,headers=None): return json.loads(self.request(path,obj,headers)[0])
    def plan(self,key): return self.post('/api/plan',next(c['task'] for c in self.get('/api/settings')['cases'] if c['key']==key))
    def run_case(self,key):
        p=self.plan(key);return self.post('/api/run',{'plan_id':p['plan_id'],'approval':p['plan_id']})
    def rejected(self,code,path,obj=None,headers=None):
        with self.assertRaises(HTTPError) as ctx: self.request(path,obj,headers)
        self.assertEqual(ctx.exception.code,code)
    def test_page_assets(self):
        body,h=self.request('/');self.assertIn('材料智能研发工作台',body.decode());self.assertIn('frame-ancestors',h['Content-Security-Policy']);self.assertIn(b'fetch',self.request('/app.js')[0]);self.assertIn(b'.layout',self.request('/style.css')[0])
    def test_settings(self):
        s=self.get('/api/settings');self.assertEqual(len(s['cases']),7);self.assertFalse(s['evidence_configured']);self.assertFalse(s['hydrogel_verified'])
    def test_forward(self):
        e=self.run_case('forward');self.assertEqual(e['result']['outcome'],'COMPLETED');self.assertEqual(len(e['result']['trace'][0]['result']['data']['spectrum']),61)
    def test_inverse(self):
        e=self.run_case('inverse');d=e['result']['trace'][0]['result']['data'];self.assertEqual(d['recommendations'][0]['thickness_nm'],94);self.assertEqual(d['feasible_count'],32)
    def test_infeasible(self): self.assertEqual(self.run_case('infeasible')['result']['outcome'],'NO_FEASIBLE_DESIGN')
    def test_missing_data(self):
        for c in ('evidence','readiness','benchmark','replay'): self.assertEqual(self.run_case(c)['result']['outcome'],'INSUFFICIENT_EVIDENCE')
    def test_wrong_approval(self):
        p=self.plan('forward');self.rejected(400,'/api/run',{'plan_id':p['plan_id'],'approval':'fake'});self.assertEqual(self.get('/api/history'),[])
    def test_unknown_plan(self): self.rejected(400,'/api/run',{'plan_id':'fake','approval':'fake'})
    def test_history(self):
        e=self.run_case('forward');self.assertEqual(self.get('/api/history/'+e['run_id']),e);self.assertEqual(self.get('/api/history')[0]['outcome'],'COMPLETED')
    def test_unknown_history(self): self.rejected(404,'/api/history/unknown')
    def test_invalid_task(self): self.rejected(400,'/api/plan',{'intent':'arbitrary'})
    def test_token(self): self.rejected(403,'/api/plan',{}, {'X-Workbench-Token':'invalid'})
    def test_origin(self): self.rejected(403,'/api/settings',headers={'Origin':'https://external.example'})
    def test_host(self): self.rejected(403,'/api/settings',headers={'Host':'external.example'})
    def test_unknown_route(self): self.rejected(404,'/etc/passwd')
    def test_no_paths_in_run(self):
        p=self.plan('forward');self.rejected(400,'/api/run',{'plan_id':p['plan_id'],'approval':p['plan_id'],'db':'/tmp/unknown'})
    def test_invalid_db(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'missing.sqlite';self.assertRaises(ValueError,Workspace,p);self.assertFalse(p.exists())
    def test_edit_generates_distinct_approval(self):
        old=self.plan('forward'); task=next(c['task'] for c in self.get('/api/settings')['cases'] if c['key']=='forward');task['parameters']['layers'][0]['thickness_nm']=120
        new=self.post('/api/plan',task);self.assertNotEqual(old['plan_id'],new['plan_id']);self.rejected(400,'/api/run',{'plan_id':new['plan_id'],'approval':old['plan_id']})
        r=self.post('/api/run',{'plan_id':new['plan_id'],'approval':new['plan_id']});self.assertEqual(r['result']['plan']['steps'][0]['arguments']['layers'][0]['thickness_nm'],120)
    def test_empty_db_not_initialized(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'empty.sqlite';p.touch();self.assertRaises(ValueError,Workspace,p);self.assertEqual(p.stat().st_size,0)
    @unittest.skipUnless(os.environ.get('COPILOT_ROOT'),'actual Copilot project required')
    def test_actual_copilot(self):
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'materials.sqlite3'; root=os.environ['COPILOT_ROOT']; Store(db).import_samples(import_case(root)+import_predictions(root),'integration')
            self.ws.db=db;self.ws.store=Store(db)
            e=self.run_case('evidence');rec=e['result']['trace'][0]['result']['data']['records'][0];self.assertEqual(rec['sample_id'],'EVA5');self.assertEqual(rec['properties'][0]['value'],37.8)
            r=self.run_case('readiness')['result'];self.assertEqual(r['outcome'],'INSUFFICIENT_EVIDENCE');self.assertEqual(r['trace'][-1]['result']['data']['pre_screen_pass'],0)
