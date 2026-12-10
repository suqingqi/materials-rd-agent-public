"""Release acceptance: developer-authored, frozen expectations; not an independent blind trial."""
import argparse
import copy
import importlib.util
import json
import math
import os
import platform
import tempfile
import time
import threading
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from .launch import read_copilot
from .storage import Store
from .workbench import Workspace,make_server,ROOT
from .agent import make_plan,digest
from .replay_cli import compare_reference


def near(a,b,tol=1e-9):return math.isclose(a,b,abs_tol=tol,rel_tol=0)
def require(condition,reason):
    if not condition:raise AssertionError(reason)
def exact_data(result):return result['trace'][-1]['result']['data']
def prop(record,name):return next(p for p in record['properties'] if p['name']==name)

def cases():
    """Expectations established from analytic solutions or the existing export audit."""
    def task(i,request,intent,parameters):return dict(task_id=i,request=request,intent=intent,parameters=parameters)
    def e(i,request,params,outcome,check=lambda r:None,intent='evidence_search'):
        return (i,'evidence',task(i,request,intent,params),outcome,check)
    def evidence5(r):
        x=exact_data(r)['records'];require(len(x)==1,'one matching record');x=x[0]
        require(x['components']=={'EVA':40.,'ATH':40.,'ADP':20.},'composition');require(prop(x,'loi')['value']==37.8,'LOI');require(prop(x,'burning_rating')['value']=='V-0','UL94');require(prop(x,'transmittance')['value'] is None,'preserve missing optics');require(prop(x,'loi')['evidence']['pdf_page']==3,'page')
    def evidence7(r):
        x=exact_data(r)['records'][0];require(x['components']=={'EVA':40.,'ATH':20.,'ADP':40.},'composition');require(prop(x,'loi')['value']==42.8,'LOI')
    def count(n):return lambda r:require(exact_data(r)['record_count']==n,'record count')
    def ready(n):return lambda r:require(exact_data(r)['record_count']==n and exact_data(r)['pre_screen_pass']==0,'readiness must block')
    rows=[e('E01','查询EVA5',{'sample_id':'EVA5'},'COMPLETED',evidence5),e('E02','查询EVA7',{'sample_id':'EVA7'},'COMPLETED',evidence7),e('E03','文献数量',{'origin':'literature_reported'},'COMPLETED',count(16), 'data_summary'),e('E04','预测候选数量',{'origin':'model_prediction'},'COMPLETED',count(5),'data_summary'),e('E05','全库统计',{},'COMPLETED',count(21),'data_summary'),e('E06','无匹配配方',{'sample_id':'NONEXISTENT_SAMPLE_93'},'INSUFFICIENT_EVIDENCE',count(0)),e('E07','文献LOI训练预审',{'origin':'literature_reported','target':'loi'},'INSUFFICIENT_EVIDENCE',ready(16),'training_readiness'),e('E08','预测数据训练预审',{'origin':'model_prediction','target':'loi'},'INSUFFICIENT_EVIDENCE',ready(5),'training_readiness'),e('E09','透明度训练预审',{'origin':'literature_reported','target':'transmittance'},'INSUFFICIENT_EVIDENCE',ready(16),'training_readiness')]
    def med(n,k=0):return {'n':n,'k':k}
    def stack(n=1.5,layers=None,waves=None):return {'incident':med(1),'layers':layers or [],'exit':med(n),'wavelengths_nm':waves or [550]}
    def film(n,d,k=0):return {'medium':med(n,k),'thickness_nm':d}
    def spectral(R,T=None):
        def check(r):
            s=exact_data(r)['spectrum'][0];require(near(s['R'],R),'analytic reflectance');require(near(s['T'],1-R if T is None else T),'analytic transmittance');require(near(sum(s[k] for k in ('R','T','A')),1),'energy balance')
        return check
    def f(i,params,outcome='COMPLETED',check=lambda r:None):return i,'optics',task(i,'光学正向计算','optical_forward',params),outcome,check
    rows += [f('O01',stack(),check=spectral(.04)),f('O02',stack(2),check=spectral(1/9)),f('O03',stack(1.5,[film(math.sqrt(1.5),550/(4*math.sqrt(1.5)))]),check=spectral(0)),f('O04',stack(1.5,[film(2.0,0)]),check=spectral(.04)),f('O05',stack(1.5,[film(2,550/4)]),check=spectral(.04)),f('O06',stack(1.5,[film(2,100,-.1)]),'INVALID_INPUT'),f('O07',stack(1.5,[film(2,-3)]),'INVALID_INPUT'),f('O08',stack(waves=[550,500]),'INVALID_INPUT')]
    unknown=stack();unknown['exit']={'material':'UNREGISTERED'};rows.append(f('O09',unknown,'INVALID_INPUT'))
    ext=stack(waves=[800]);ext['exit']={'material':'N_BK7_SCHOTT'};rows.append(f('O10',ext,'INVALID_INPUT'))
    # Independent analytic optimum at 550 nm: n=1.25, substrate n=1.5625, quarter wave d=110 nm.
    q={'structure':stack(1.5625,[film(1.25,80)]),'layer_index':0,'grid_nm':{'min':90,'max':130,'step':1},'objective':'min_mean_R','constraints':{'max_R':.00001},'top_k':3}
    def optimum(r):
        d=exact_data(r);require(d['evaluated_count']==41,'41 grid points');require(d['recommendations'][0]['thickness_nm']==110,'quarter wave');require(near(d['recommendations'][0]['mean_R'],0),'zero analytic reflection');require(all(v['max_R']<=.00001 for v in d['recommendations']),'hard constraint')
    def inv(i,a,o,c=lambda r:None):return i,'optics',task(i,'光学逆向设计','optical_inverse',a),o,c
    rows.append(inv('D01',q,'COMPLETED',optimum))
    q2=copy.deepcopy(q);q2['grid_nm']={'min':90,'max':100,'step':1};rows.append(inv('D02',q2,'NO_FEASIBLE_DESIGN',lambda r:require(not exact_data(r)['recommendations'],'must not invent recommendation')))
    q3=copy.deepcopy(q);q3['grid_nm']['step']=0;rows.append(inv('D03',q3,'INVALID_INPUT'))
    q4=copy.deepcopy(q);q4['constraints']={'max_R':1.1};rows.append(inv('D04',q4,'INVALID_INPUT'))
    q5=json.loads((ROOT/'examples/mgf2_inverse.json').read_text());rows.append(inv('D05',q5,'COMPLETED',lambda r:require(exact_data(r)['feasible_count']==32 and exact_data(r)['recommendations'][0]['thickness_nm']==94,'published demo regression')))
    return rows


def evaluate_workflows(copilot):
    results=[]
    with tempfile.TemporaryDirectory() as t:
        db=Path(t)/'review.sqlite3';Store(db).import_samples(read_copilot(copilot),'release evaluation')
        server=make_server(Workspace(db),0);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f'http://127.0.0.1:{server.server_port}'
        def http(path,body=None,token=None):
            req=Request(base+path,data=None if body is None else json.dumps(body).encode(),headers={} if body is None else {'Content-Type':'application/json','X-Workbench-Token':token})
            with urlopen(req,timeout=20) as res:return json.load(res)
        try:
            token=http('/api/settings')['token']
            def run(t):
                p=http('/api/plan',t,token);r=http('/api/run',{'plan_id':p['plan_id'],'approval':p['plan_id']},token)['result']
                require(r['plan']==p,'approved plan preserved')
                for tr in r['trace']:require(digest(tr['result'])==tr['result_sha256'],'trace hash mismatch')
                return r
            def record(id,group,expected,fn):
                start=time.perf_counter()
                try:actual=fn();row={'id':id,'group':group,'expected':expected,'actual':actual,'status':'PASS'}
                except Exception as ex:row={'id':id,'group':group,'expected':expected,'status':'FAIL','detail':str(ex)}
                row['seconds']=round(time.perf_counter()-start,4);results.append(row)
            for id,group,t,expected,check in cases():
                def verify(t=t,expected=expected,check=check):
                    r=run(t);require(r['outcome']==expected,'expected '+expected+', got '+r['outcome']);check(r);return r['outcome']
                record(id,group,expected,verify)
            for id,intent in [('H01','hydrogel_benchmark'),('H02','hydrogel_replay')]:
                def missing(intent=intent,id=id):
                    r=run({'task_id':id,'request':intent,'intent':intent,'parameters':{}});require(r['outcome']=='INSUFFICIENT_EVIDENCE','missing files must block');return r['outcome']
                record(id,'missing_data','INSUFFICIENT_EVIDENCE',missing)
            def unauthorized():
                t=cases()[0][2];p=http('/api/plan',t,token)
                try:http('/api/run',{'plan_id':p['plan_id'],'approval':'wrong'},token)
                except HTTPError as e:require(e.code==400,'wrong rejection code');return 'HTTP 400'
                raise AssertionError('unapproved plan executed')
            record('A01','approval','HTTP 400',unauthorized)
            def ambiguous():
                try:make_plan({'task_id':'a','request':'查询并逆向设计','parameters':{}})
                except ValueError:return 'REJECTED'
                raise AssertionError('ambiguous request silently routed')
            record('A02','routing','REJECTED',ambiguous)
        finally:server.shutdown();server.server_close();thread.join()
    return results


def evaluate_external(hydrogel_dir=None,live=False):
    gates={}
    def gate(name,fn):
        try:gates[name]={'status':'PASS','detail':fn()}
        except Exception as e:gates[name]={'status':'FAIL','detail':type(e).__name__+': '+str(e)}
    if importlib.util.find_spec('tmm'):
        def tmm_check():
            from tmm import coh_tmm
            from .optics import solve
            worst=0.;count=0
            for ns,ds in [([1,1.38,2.1,1.52],[100,65]),([1,1.8+.2j,1.38,1.52],[75,100]),([1,1.5],[])]:
                for w in range(400,701,5):
                    r=solve(w,ns,ds);ref=coh_tmm('s',ns,[float('inf'),*ds,float('inf')],0,w)
                    worst=max(worst,abs(r['R']-ref['R']),abs(r['T']-ref['T']));count+=1
            require(worst<=1e-10,'tmm error above 1e-10');return {'points':count,'max_abs_error':worst}
        gate('tmm',tmm_check)
    else:gates['tmm']={'status':'BLOCKED','detail':'Optional tmm not installed'}
    replay_ref = ROOT/'release_evidence'/'v0_6_0'/'connector_reference_replay.json'
    if hydrogel_dir and not replay_ref.is_file():
        gates['hydrogel_python']={'status':'BLOCKED','detail':'Detailed private replay reference not supplied; full reference comparison not performed'}
    elif hydrogel_dir:
        def hydro_check():
            from .hydrogel import load,evaluate
            from .hydrogel_replay import evaluate_replay
            from .agent import ScientificTools,execute
            data=load(hydrogel_dir);tools=ScientificTools(hydrogel_dir=hydrogel_dir)
            out={}
            for intent,folder,file in [('hydrogel_benchmark','v0_5_0','connector_reference_benchmark.json'),('hydrogel_replay','v0_6_0','connector_reference_replay.json')]:
                plan=make_plan({'task_id':intent,'intent':intent,'request':intent,'parameters':{}});r=execute(plan,plan['plan_id'],tools)
                require(r['outcome']=='COMPLETED','real dataset execution failed: '+r['outcome']);actual=exact_data(r);ref=json.loads((ROOT/'release_evidence'/folder/file).read_text());ref.pop('execution',None);compare_reference(actual,ref);out[intent]={'reference_match':True}
            return out
        gate('hydrogel_python',hydro_check)
    else:gates['hydrogel_python']={'status':'BLOCKED','detail':'Exact four pinned CSVs not supplied'}
    if live:
        def llm():
            from .llm_planner import openai_route
            prompts=[('计算光谱',('incident','layers','exit','wavelengths_nm'),'optical_forward'),('查询文献样品',('sample_id',),'evidence_search'),('生成天气预报',(),None)]
            for request,keys,expected in prompts:require(openai_route(request,keys)==expected,'router mismatch')
            return {'matched':len(prompts),'scope':'three nonsensitive classification tasks; not unrestricted agent validation'}
        gate('live_llm',llm)
    else:gates['live_llm']={'status':'NOT_RUN','detail':'Requires explicit --live-llm and user API credentials'}
    return gates


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--copilot',required=True);p.add_argument('--hydrogel-dir');p.add_argument('--live-llm',action='store_true');p.add_argument('--require-external',action='store_true',help='Nonzero exit unless all three external checks pass');p.add_argument('--output',default='acceptance_report.json');a=p.parse_args()
    cases=evaluate_workflows(a.copilot);external=evaluate_external(a.hydrogel_dir,a.live_llm)
    report={'protocol':'developer-authored scenario acceptance, not independent human or blind evaluation','python':platform.python_version(),'cases':cases,'passed':sum(x['status']=='PASS' for x in cases),'total':len(cases),'external':external,'not_assessed':['real browser interaction','original paper human review','EVA retrain','prospective experiment','same-task general LLM/RAG quality or time saving']}
    Path(a.output).write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8');print(json.dumps({k:v for k,v in report.items() if k!='cases'},ensure_ascii=False,indent=2));return int(report['passed']!=report['total'] or any(x['status']=='FAIL' for x in external.values()) or (a.require_external and any(x['status']!='PASS' for x in external.values())))
if __name__=='__main__':raise SystemExit(main())
