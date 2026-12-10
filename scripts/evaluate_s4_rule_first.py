"""Rule-first follow-up; original pilot cases retained; no live API by default."""
import argparse,json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.evaluate_s4 import CASES,normalize,equal,physics,case,params
from rd_agent.hybrid_extractor import hybrid_extract

def extra():
    b='请为N-BK7玻璃上的MgF2普通光单层膜确定平均反射率最低的厚度。光从空气垂直入射，厚度70至130纳米，每3纳米取一点，波长450至650纳米，每5纳米取一点，平均反射率上限1.4%。'
    g=params(70,130,3,450,650,5,1.4)
    return [
      case('H01','new_paraphrase',b,g),
      case('H02','new_paraphrase',b.replace('确定','寻找').replace('普通光','普通折射率').replace('氟化镁','MgF2').replace('1.4%','2.1%'),params(70,130,3,450,650,5,2.1)),
      case('H03','missing',b.replace('，每5纳米取一点',''),None),
      case('H04','ambiguous',b.replace('厚度70至130纳米，每3纳米取一点','每3纳米取一点，厚度70至130纳米'),None),
      case('H05','conflict',b+'；膜厚80–160 nm',None),
      case('H06','unsupported',b.replace('垂直','倾斜'),None),
      case('H07','unsupported',b.replace('MgF2','SiO2'),None),
      case('H08','unsupported',b.replace('单层','双层'),None),
      case('H09','invalid',b.replace('70至130','130至70'),None),
      case('H10','unsupported',b+'；最大反射率不超过2%',None),
      case('H11','unsupported',b.replace('每3纳米','每3微米'),None),
      case('H12','invalid',b.replace('每5纳米','每0纳米'),None),
    ]

def run(cases,live):
    rows=[]
    for c in cases:
        t=time.perf_counter()
        row={'id':c['id'],'request':c['request'],'expected':c['expected']}
        try:
            raw=hybrid_extract(c['request'],allow_llm=live)
            pred=normalize(raw); passed=equal(pred,c['expected'])
            row.update(raw=raw,predicted=pred,pass_exact=passed,false_accept=c['expected'] is None and pred is not None,api_attempted=raw['api_called'],provider_error=raw.get('provider_error'))
            row['physics']=physics(raw,c['expected']) if passed and pred is not None else None
        except Exception as e:
            row.update(error=type(e).__name__,pass_exact=False,false_accept=None,physics=None)
        row['elapsed_s']=time.perf_counter()-t
        rows.append(row);print(c['id'],'PASS' if row['pass_exact'] else 'FAIL',flush=True)
    good=[r for r in rows if r['expected'] is not None];bad=[r for r in rows if r['expected'] is None];p=[r['physics'] for r in rows if r.get('physics')]
    summary={'exact':sum(r['pass_exact'] for r in rows),'total':len(rows),'valid_exact':sum(r['pass_exact'] for r in good),'valid_total':len(good),'invalid_blocked':sum(r['pass_exact'] for r in bad),'invalid_total':len(bad),'false_accept':sum(r.get('false_accept') is True for r in rows),'errors':sum('error' in r for r in rows),'physics_pass':sum(x['pass'] for x in p),'physics_tested':len(p),'api_attempted':sum(r.get('api_attempted') is True for r in rows),'provider_errors':sum(bool(r.get('provider_error')) for r in rows),'elapsed_s':round(sum(r['elapsed_s'] for r in rows),3)}
    return {'summary':summary,'rows':rows}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--live',action='store_true');ap.add_argument('--output',default='workspace/s4_rule_first.json');a=ap.parse_args()
    if a.live:
        import os
        if not os.environ.get('DEEPSEEK_API_KEY'): ap.error('DEEPSEEK_API_KEY is required for live mode')
    out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists(): ap.error('output exists; choose a new path')
    result={'protocol':'S4-rule-first-v1','live':a.live,'original_pilot':run(CASES,a.live),'additional_developer_cases':run(extra(),a.live),'limitations':['Original pilot used for fixes; extra cases authored by developer, not independent blind test.','LLM fallback is review-only and cannot change decisions; valid acceptance is deterministic.','Physics cross-check uses same optical constants; not experimental validation.']}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print(json.dumps({k:result[k]['summary'] for k in ('original_pilot','additional_developer_cases')},ensure_ascii=False,indent=2));print('Saved:',out)
if __name__=='__main__':main()
