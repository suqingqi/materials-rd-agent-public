import json,os,threading,unittest
from unittest.mock import patch
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from rd_agent.workbench import Workspace,make_server
from rd_agent.parameter_extractor import EXAMPLE,FIELDS,clauses,inspect_request

class NLWorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ,{'DEEPSEEK_API_KEY':'test-only'});self.env.start();self.addCleanup(self.env.stop)
        self.ws=Workspace();self.server=make_server(self.ws,0);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join()
    def call(self,path,body=None,token=None):
        with urlopen(Request(self.base+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','X-Workbench-Token':self.ws.token if token is None else token}),timeout=20) as r:return json.load(r)
    def draft(self,body=None):return self.call('/api/extract-plan',body or {'request':EXAMPLE,'consent':True})
    def reject(self,code,body,token=None):
        with self.assertRaises(HTTPError) as ctx:self.call('/api/extract-plan',body,token)
        self.assertEqual(ctx.exception.code,code)
    def test_settings_no_secret(self):
        s=self.call('/api/settings');self.assertTrue(s['nl_enabled']);self.assertNotIn('test-only',json.dumps(s))
    def test_no_consent(self):
        with patch('rd_agent.workbench.deepseek_extract') as fn:
            self.reject(400,{'request':EXAMPLE,'consent':False});fn.assert_not_called()
    def test_no_key(self):
        with patch.dict(os.environ,{'DEEPSEEK_API_KEY':''}),patch('rd_agent.workbench.deepseek_extract') as fn:
            self.reject(400,{'request':EXAMPLE,'consent':True});fn.assert_not_called()
    def test_token(self):
        with patch('rd_agent.workbench.deepseek_extract') as fn:
            self.reject(403,{'request':EXAMPLE,'consent':True},'wrong');fn.assert_not_called()
    def test_bad_shape(self):
        with patch('rd_agent.workbench.deepseek_extract') as fn:
            self.reject(400,{'request':EXAMPLE,'consent':True,'api_key':'x'});fn.assert_not_called()
    def test_missing(self):
        p=dict(zip(FIELDS,clauses(EXAMPLE)));p['substrate']=None;text=EXAMPLE.replace('基底为N-BK7；','')
        with patch('rd_agent.workbench.deepseek_extract',return_value=inspect_request(text,p)):
            r=self.draft({'request':text,'consent':True});self.assertIsNone(r['plan']);self.assertIn('substrate',r['extraction']['missing']);self.assertEqual(len(self.ws.plans),0);self.assertEqual(len(self.ws.history),0)
    def test_provider_error(self):
        with patch('rd_agent.workbench.deepseek_extract',side_effect=ValueError('External extraction failed: TimeoutError')):
            self.reject(400,{'request':EXAMPLE,'consent':True});self.assertEqual(len(self.ws.plans),0)
    def test_approved_workflow(self):
        p=dict(zip(FIELDS,clauses(EXAMPLE)));extraction=inspect_request(EXAMPLE,p)
        with patch('rd_agent.workbench.deepseek_extract',return_value=extraction) as fn:
            r=self.draft();fn.assert_called_once_with(EXAMPLE)
        self.assertEqual(r['extraction']['status'],'READY_FOR_REVIEW');pid=r['plan']['plan_id'];self.assertEqual(self.call('/api/history'),[])
        with self.assertRaises(HTTPError):self.call('/api/run',{'plan_id':pid,'approval':'wrong'})
        result=self.call('/api/run',{'plan_id':pid,'approval':pid});self.assertEqual(result['result']['outcome'],'COMPLETED');self.assertEqual(result['result']['trace'][0]['result']['data']['recommendations'][0]['thickness_nm'],94);self.assertEqual(result['parameter_extraction'],extraction)
