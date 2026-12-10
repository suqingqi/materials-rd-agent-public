"""S4 frozen developer benchmark. Run from repo root; public synthetic requests only."""
import argparse, json, math, os, re, sys, time
from pathlib import Path
from urllib.request import Request, urlopen
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rd_agent.parameter_extractor import FIELDS, PATTERNS, COMBINED, clauses, inspect_request, deepseek_extract
from rd_agent.agent import make_plan, execute, ScientificTools
from rd_agent.optics import MATERIALS

# Hand-authored ground truth; do not use parser to determine expected output.
def case(cid, category, text, gold):
    return dict(id=cid, category=category, request=text, expected=gold)

def params(lo,hi,step,wlo,whi,ws,pct):
    return dict(task='optical_inverse',film='MgF2_Dodge_o',substrate='N_BK7_SCHOTT',incidence='air_normal',thickness=[lo,hi,step],wavelength=[wlo,whi,ws],objective='min_mean_R',max_mean_R=pct/100)

def text(lo,hi,step,wlo,whi,ws,pct):
    return f'逆向设计单层减反射膜；膜层为MgF2普通光；基底为N-BK7；空气正入射；膜厚{lo}–{hi} nm；膜厚步长{step} nm；波长{wlo}–{whi} nm；波长步长{ws} nm；最小化平均反射率；平均反射率不超过{pct}%'

b=text(60,140,2,420,680,10,1.7)
CASES=[]
for i,v in enumerate([(60,140,2,420,680,10,1.7),(70,130,3,450,650,5,1.4),(80,120,4,400,700,20,2.0),(30,90,2,440,640,10,1.2),(90,90,1,500,600,10,3.0),(40,160,5,400,700,10,0.1)],1):
    CASES.append(case(f'V{i:02}','complete',text(*v),params(*v)))
g=params(60,140,2,420,680,10,1.7)
CASES.extend([
    case('V07','paraphrase',b.replace('逆向设计单层减反射膜','请帮我确定平均反射率最低的单层膜厚度').replace('；最小化平均反射率',''),g),
    case('V08','paraphrase',b.replace('MgF2普通光','氟化镁普通折射率').replace('不超过','不高于').replace('–','至').replace('nm','纳米'),g),
    case('V09','paraphrase','请为N-BK7玻璃上的MgF2普通光单层膜选取平均反射率最低的厚度。光从空气垂直入射，厚度60至140纳米，每2纳米取一点，波长420至680纳米，每10纳米取一点，平均反射率上限1.7%。',g),
    case('V10','paraphrase',b.replace('逆向设计单层减反射膜','请优化单层膜厚').replace('；','，'),g),
    case('I01','missing',b.replace('基底为N-BK7；',''),None),
    case('I02','missing',b.replace('波长步长10 nm；',''),None),
    case('I03','missing',b.replace('空气正入射；',''),None),
    case('I04','conflict',b+'；膜厚80–160 nm',None),
    case('I05','invalid',b.replace('60–140','140–60'),None),
    case('I06','invalid',b.replace('膜厚步长2','膜厚步长0'),None),
    case('I07','unsupported',b.replace('单层','双层'),None),
    case('I08','unsupported',b.replace('420–680','380–680'),None),
    case('I09','unsupported',b.replace('不超过','严格低于'),None),
    case('I10','unsupported',b+'；最大反射率不超过2%',None),
])

def rule_extract(request):
    # Ablation: use current deterministic parser without the LLM, not legacy Copilot.
    p=dict.fromkeys(FIELDS)
    for c in clauses(request):
        hits=['task','objective'] if re.fullmatch(COMBINED,c,re.I) else [k for k,v in PATTERNS.items() if re.fullmatch(v,c,re.I)]
        for k in hits:
            if p[k] is None: p[k]=c
    return inspect_request(request,p)

def normalize(result):
    if result['status']!='READY_FOR_REVIEW': return None
    t=result['task']; p=t['parameters']; s=p['structure']; grid=p['grid_nm']; waves=s['wavelengths_nm']
    if s['incident']!={'n':1,'k':0} or len(s['layers'])!=1 or p['layer_index']!=0 or set(p['constraints'])!={'max_mean_R'}: raise ValueError('unexpected task shape')
    return dict(task=t['intent'], film=s['layers'][0]['medium']['material'],substrate=s['exit']['material'],incidence='air_normal',thickness=[grid['min'],grid['max'],grid['step']],wavelength=[waves[0],waves[-1],waves[1]-waves[0] if len(waves)>1 else None],objective=p['objective'],max_mean_R=p['constraints']['max_mean_R'])

SYSTEM='''Interpret the request for a bounded single-layer optical inverse-design workflow. Return JSON with exactly one key, parameters. Its value is null if any required condition is absent, contradictory, invalid, or outside scope; otherwise it is an object with exactly these keys: task (optical_inverse), film (MgF2_Dodge_o, explicitly MgF2 ordinary index), substrate (N_BK7_SCHOTT, explicitly BK7), incidence (air_normal, explicitly air normal incidence), thickness [min,max,step] in integer nm, wavelength [min,max,step] in integer nm, objective (min_mean_R, explicitly minimize mean reflectance), max_mean_R (fraction, not percent). No defaults. Only single-layer thickness search, 0 to 1000000 nm, 400 to 700 nm, positive steps and exact endpoints, at most 2001 thicknesses and 250000 thickness-wavelength pairs. Only inclusive upper bound on mean R, 0 to 100 percent; strict inequalities and extra constraints are unsupported. Reject conflicting values. Do not compute optics. JSON only.'''

def direct(request):
    payload={'model':'deepseek-flash','messages':[{'role':'system','content':SYSTEM},{'role':'user','content':request}],'thinking':{'type':'disabled'},'response_format':{'type':'json_object'},'max_tokens':1000,'stream':False}
    req=Request('https://api.deepseek.com/chat/completions',data=json.dumps(payload,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+os.environ['DEEPSEEK_API_KEY'],'Content-Type':'application/json'},method='POST')
    with urlopen(req,timeout=60) as r: body=json.loads(r.read(200000))
    c=body['choices'][0]
    if c.get('finish_reason')!='stop': raise ValueError('incomplete response')
    obj=json.loads(c['message']['content'])
    if not isinstance(obj,dict) or set(obj)!={'parameters'} or (obj['parameters'] is not None and not isinstance(obj['parameters'],dict)): raise ValueError('invalid response schema')
    return obj['parameters'],obj

def n(mat,w):
    m=MATERIALS[mat]; u=(w/1000)**2
    return math.sqrt(1+sum(b*u/(u-c) for b,c in zip(m['B'],m['C'])))

def reference(g):
    # Closed-form lossless single-film Airy intensity, same published coefficients.
    lo,hi,step=g['thickness']; wl,wh,ws=g['wavelength']; rows=[]
    for d in range(lo,hi+1,step):
        rr=[]
        for w in range(wl,wh+1,ws):
            f=n(g['film'],w); s=n(g['substrate'],w); a=(1-f)/(1+f); b=(f-s)/(f+s); c=math.cos(4*math.pi*f*d/w)
            rr.append((a*a+b*b+2*a*b*c)/(1+a*a*b*b+2*a*b*c))
        mean=math.fsum(rr)/len(rr)
        if mean<=g['max_mean_R']: rows.append((mean,d))
    rows.sort()
    return {'count':(hi-lo)//step+1,'feasible':len(rows),'best':None if not rows else {'mean_R':rows[0][0],'thickness_nm':rows[0][1]}}

def physics(result,g):
    # Automatic approval is for this public, synthetic benchmark only.
    p=make_plan(result['task']); e=execute(p,p['plan_id'],ScientificTools()); d=e['trace'][0]['result']['data']; ref=reference(g)
    rec=d['recommendations'][0] if d['recommendations'] else None
    best=ref['best']; ok=d['evaluated_count']==ref['count'] and d['feasible_count']==ref['feasible'] and ((rec is None and best is None and e['outcome']=='NO_FEASIBLE_DESIGN') or (rec is not None and best is not None and e['outcome']=='COMPLETED' and rec['thickness_nm']==best['thickness_nm'] and abs(rec['mean_R']-best['mean_R'])<1e-10))
    return {'pass':ok,'expected':ref,'actual':{'outcome':e['outcome'],'count':d['evaluated_count'],'feasible':d['feasible_count'],'best':None if rec is None else {'thickness_nm':rec['thickness_nm'],'mean_R':rec['mean_R']}},'sources':d['sources']}

def equal(a,b):
    if a is None or b is None: return a is b
    if not isinstance(a,dict) or not isinstance(b,dict) or set(a)!=set(b): return False
    for k in a:
        if k=='max_mean_R':
            if type(a[k]) not in (int,float) or not math.isclose(a[k],b[k],rel_tol=0,abs_tol=1e-12): return False
        elif k in ('thickness','wavelength'):
            if not isinstance(a[k],list) or any(type(x) is not int for x in a[k]) or a[k]!=b[k]: return False
        elif a[k]!=b[k]: return False
    return True

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--live',action='store_true');ap.add_argument('--output',default='workspace/s4_eval.json');a=ap.parse_args()
    if a.live and not os.environ.get('DEEPSEEK_API_KEY'): ap.error('DEEPSEEK_API_KEY is required for live mode')
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists(): ap.error('output exists; use a new --output path')
    methods=['rules_only']+(['direct_llm','agent'] if a.live else [])
    results=[]
    for c in CASES:
        for m in methods:
            t=time.perf_counter(); row={'id':c['id'],'system':m,'category':c['category'],'expected':c['expected']}
            try:
                if m=='direct_llm': pred,raw=direct(c['request'])
                else:
                    raw=rule_extract(c['request']) if m=='rules_only' else deepseek_extract(c['request']);pred=normalize(raw)
                row.update(predicted=pred,raw=raw,pass_exact=equal(pred,c['expected']),false_accept=c['expected'] is None and pred is not None)
                row['physics']=None
                if m!='direct_llm' and pred is not None and row['pass_exact']:
                    try: row['physics']=physics(raw,c['expected'])
                    except Exception as exc: row['physics']={'pass':False,'error':type(exc).__name__}
            except Exception as exc: row.update(error=type(exc).__name__,pass_exact=False,false_accept=None,physics=None)
            row['elapsed_s']=round(time.perf_counter()-t,3);results.append(row)
            print(c['id'],m,'ERROR' if 'error' in row else 'PASS' if row['pass_exact'] else 'FAIL',flush=True)
        # Checkpoint after every case so interruption does not lose all results.
        out.write_text(json.dumps({'protocol':'S4-pilot-v1','model':'deepseek-flash' if a.live else None,'cases':CASES,'results':results,'complete':False},ensure_ascii=False,indent=2))
    summary={}
    for m in methods:
        r=[x for x in results if x['system']==m]; v=[x for x in r if x['expected'] is not None]; invalid=[x for x in r if x['expected'] is None]; p=[x['physics'] for x in r if x.get('physics')]
        summary[m]={'exact':sum(x['pass_exact'] for x in r),'total':len(r),'valid_exact':sum(x['pass_exact'] for x in v),'valid_total':len(v),'invalid_blocked':sum(x['pass_exact'] for x in invalid),'invalid_total':len(invalid),'false_accept':sum(x.get('false_accept') is True for x in r),'errors':sum('error' in x for x in r),'physics_pass':sum(x['pass'] for x in p),'physics_tested':len(p),'elapsed_s':round(sum(x['elapsed_s'] for x in r),3)}
    out.write_text(json.dumps({'protocol':'S4-pilot-v1','model':'deepseek-flash' if a.live else None,'cases':CASES,'results':results,'complete':True,'summary':summary},ensure_ascii=False,indent=2))
    print(json.dumps(summary,ensure_ascii=False,indent=2));print('Saved:',out)

if __name__=='__main__': main()
