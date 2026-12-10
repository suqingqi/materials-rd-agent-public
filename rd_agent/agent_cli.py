"""Plan or execute a bounded research task; no automatic API calls/downloads."""
import argparse,json
from pathlib import Path
from .agent import make_plan,execute,ScientificTools,validate_plan
from .storage import Store


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))
def write(path,obj):
    with open(path,'x',encoding='utf-8') as f: json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='action',required=True)
    a=sub.add_parser('plan');a.add_argument('--task',required=True);a.add_argument('--output',required=True);a.add_argument('--planner',choices=('rule','openai'),default='rule')
    b=sub.add_parser('run');b.add_argument('--plan',required=True);b.add_argument('--approve',required=True);b.add_argument('--db');b.add_argument('--hydrogel-dir');b.add_argument('--output',required=True)
    args=p.parse_args()
    try:
        if args.action=='plan':
            planner=None
            if args.planner=='openai':
                from .llm_planner import openai_route
                planner=openai_route
            plan=make_plan(read(args.task),planner);write(args.output,plan);print(json.dumps(plan,ensure_ascii=False,indent=2));return 0
        plan=read(args.plan);validate_plan(plan)
        if args.approve!=plan['plan_id']: raise ValueError('Approval does not match plan_id')
        if args.db and not Path(args.db).is_file(): raise ValueError('Database must already exist; import using db_cli first')
        if Path(args.output).exists(): raise ValueError('Output already exists; choose a new name')
        result=execute(plan,args.approve,ScientificTools(Store(args.db) if args.db else None,args.hydrogel_dir));write(args.output,result)
        print(json.dumps({'plan_id':plan['plan_id'],'intent':plan['intent'],'outcome':result['outcome'],'executed_steps':result['executed_steps'],'output':args.output},ensure_ascii=False,indent=2))
        return {'COMPLETED':0,'NO_FEASIBLE_DESIGN':3,'INSUFFICIENT_EVIDENCE':3,'INVALID_INPUT':2,'ERROR':1}[result['outcome']]
    except (ValueError,OSError,KeyError,TypeError) as exc: print('Stopped:',str(exc));return 2

if __name__=='__main__': raise SystemExit(main())
