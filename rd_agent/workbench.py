"""Local, single-user research workbench. Local scientific execution; optional explicit DeepSeek extraction sends only the request text."""
import argparse
import os
import json
import secrets
import hmac
import time
import sqlite3
from contextlib import closing
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
from .agent import make_plan, execute, ScientificTools
from .storage import Store, canonical_json
from .parameter_extractor import EXAMPLE
from .hybrid_extractor import hybrid_extract as deepseek_extract

ROOT = Path(__file__).resolve().parent.parent
WEB = Path(__file__).resolve().parent / 'web_ui'
CASES = (
    ('evidence', '文献配方查询', 'evidence_search', 'agent_evidence.json'),
    ('readiness', '训练数据资格审查', 'training_readiness', 'agent_readiness.json'),
    ('forward', '光学正向计算', 'optical_forward', 'agent_mgf2_bk7.json'),
    ('inverse', '光学逆向设计', 'optical_inverse', 'agent_mgf2_inverse.json'),
    ('infeasible', '光学不可行目标测试', 'optical_inverse', 'agent_mgf2_infeasible.json'),
    ('benchmark', '水凝胶模型评测', 'hydrogel_benchmark', 'agent_hydrogel.json'),
    ('replay', '水凝胶实验回放', 'hydrogel_replay', 'agent_hydrogel.json'),
)
MAX_BODY = 200_000
MAX_HISTORY = 12

class Workspace:
    def __init__(self, db=None, hydrogel_dir=None):
        self.db = Path(db).resolve() if db else None
        if self.db is not None and not self.db.is_file():
            raise ValueError('Database must already exist; use db_cli import-copilot first.')
        if self.db is not None:
            with closing(sqlite3.connect(self.db.as_uri()+"?mode=ro",uri=True)) as con:
                if con.execute("PRAGMA user_version").fetchone()[0]!=1:
                    raise ValueError("Database must be an initialized RD Agent v1 store.")
        self.store = Store(self.db) if self.db else None
        self.hydrogel_dir = Path(hydrogel_dir).resolve() if hydrogel_dir else None
        self.token = secrets.token_urlsafe(32)
        self.plans = OrderedDict()
        self.extractions = {}
        self.history = OrderedDict()

    def settings(self):
        from .hydrogel import BLOBS, blob_sha
        import importlib.util
        data_ok = False
        if self.hydrogel_dir:
            try:
                data_ok = all((self.hydrogel_dir/f'df_{n}.csv').is_file() and (self.hydrogel_dir/f'df_{n}.csv').stat().st_size < 2_000_000 and blob_sha((self.hydrogel_dir/f'df_{n}.csv').read_bytes()) == sha for n,sha in BLOBS.items())
            except OSError:
                pass
        cases=[]
        for key,label,intent,file in CASES:
            task=json.loads((ROOT/'examples'/file).read_text(encoding='utf-8'))
            task.update(task_id=key, intent=intent)
            if key=='benchmark': task['request']='水凝胶预测评测'
            cases.append({'key':key,'label':label,'task':task})
        return {'token':self.token,'cases':cases,'evidence_configured': self.store is not None,'hydrogel_verified':data_ok,'numpy_available':importlib.util.find_spec('numpy') is not None,'planner':'explicit/offline','nl_enabled':bool(os.environ.get('DEEPSEEK_API_KEY')), 'nl_example':EXAMPLE,'history_limit':MAX_HISTORY}

    def plan(self, task):
        plan=make_plan(task)
        self.plans[plan['plan_id']]=plan
        self.plans.move_to_end(plan['plan_id'])
        self.extractions.pop(plan['plan_id'], None)
        while len(self.plans)>MAX_HISTORY:
            old,_=self.plans.popitem(last=False)
            self.extractions.pop(old,None)
        return plan

    def extract_plan(self, body):
        if not isinstance(body,dict) or set(body)!={'request','consent'} or body['consent'] is not True:
            raise ValueError('需要明确同意发送研发需求至 DeepSeek。')
        text=body['request']
        if not isinstance(text,str) or not text.strip() or len(text)>4000:
            raise ValueError('研发需求必须为1–4000字符。')
        if not os.environ.get('DEEPSEEK_API_KEY'):
            raise ValueError('请在启动工作台的终端设置 DEEPSEEK_API_KEY。')
        result=deepseek_extract(text)
        plan=None
        if result['status']=='READY_FOR_REVIEW' and result.get('task') is not None:
            plan=self.plan(result['task'])
            self.extractions[plan['plan_id']]=result
        return {'extraction':result,'plan':plan}

    def run(self, body):
        if not isinstance(body,dict) or set(body)!={'plan_id','approval'} or not all(isinstance(v,str) for v in body.values()):
            raise ValueError('plan_id and approval required')
        pid=body['plan_id']
        if pid not in self.plans or not hmac.compare_digest(pid,body['approval']):
            raise ValueError('请先生成并审核当前计划。')
        start=time.perf_counter()
        # A removed DB must not be silently recreated during execution.
        store=self.store if self.db and self.db.is_file() else None
        result=execute(self.plans[pid],body['approval'],ScientificTools(store,self.hydrogel_dir))
        run_id=secrets.token_hex(12)
        entry={'run_id':run_id,'created_at':datetime.now(timezone.utc).isoformat(),'elapsed_seconds':round(time.perf_counter()-start,4),'result':result}
        if pid in self.extractions:
            entry['parameter_extraction']=self.extractions[pid]
        self.history[run_id]=entry
        while len(self.history)>MAX_HISTORY: self.history.popitem(last=False)
        return entry

    def summaries(self):
        return [{'run_id':x['run_id'],'created_at':x['created_at'],'request':x['result']['plan']['request'],'outcome':x['result']['outcome'],'elapsed_seconds':x['elapsed_seconds']} for x in reversed(self.history.values())]


def make_server(workspace, port=8765):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,status,payload,kind='application/json; charset=utf-8'):
            raw=payload if isinstance(payload,bytes) else canonical_json(payload).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type',kind)
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('X-Frame-Options','DENY')
            self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(raw)
        def allowed(self):
            expected=f'127.0.0.1:{self.server.server_port}'
            return self.headers.get('Host')==expected and self.headers.get('Origin') in (None,'http://'+expected)
        def do_GET(self):
            if not self.allowed(): return self.send(403,{'error':'Local host only'})
            path=urlsplit(self.path).path
            assets={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
            if path in assets:
                f,kind=assets[path]; return self.send(200,(WEB/f).read_bytes(),kind)
            if path=='/api/settings': return self.send(200,workspace.settings())
            if path=='/api/history': return self.send(200,workspace.summaries())
            if path.startswith('/api/history/'):
                entry=workspace.history.get(path.rsplit('/',1)[-1]); return self.send(200,entry) if entry else self.send(404,{'error':'Run not found'})
            return self.send(404,{'error':'Not found'})
        def do_POST(self):
            if not self.allowed() or not hmac.compare_digest(self.headers.get('X-Workbench-Token',''),workspace.token):
                return self.send(403,{'error':'Invalid local request token'})
            if self.headers.get_content_type()!='application/json': return self.send(415,{'error':'JSON required'})
            try:
                length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=MAX_BODY: raise ValueError('Invalid request size')
                body=json.loads(self.rfile.read(length),parse_constant=lambda v: (_ for _ in ()).throw(ValueError('Non-finite JSON')))
                path=urlsplit(self.path).path
                if path=='/api/extract-plan': return self.send(200,workspace.extract_plan(body))
                if path=='/api/plan': return self.send(200,workspace.plan(body))
                if path=='/api/run': return self.send(200,workspace.run(body))
                return self.send(404,{'error':'Not found'})
            except (ValueError,TypeError,KeyError,OverflowError) as exc:
                return self.send(400,{'error':str(exc)})
            except Exception as exc:
                return self.send(500,{'error':'Execution failed: '+type(exc).__name__})
    return HTTPServer(('127.0.0.1',port),Handler)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db');p.add_argument('--hydrogel-dir');p.add_argument('--port',type=int,default=8765)
    a=p.parse_args()
    with make_server(Workspace(a.db,a.hydrogel_dir),a.port) as server:
        print(f'工作台: http://127.0.0.1:{server.server_port}  (Ctrl+C 停止)',flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

if __name__=='__main__': main()
