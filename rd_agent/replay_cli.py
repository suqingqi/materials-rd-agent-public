"""Run the fixed hydrogel replay from exact original CSVs."""
import argparse
import json
from pathlib import Path
from .hydrogel import acquire, load
from .hydrogel_replay import evaluate_replay


def compare_reference(actual, reference, atol=1e-6):
    """Compare all reference fields; allow extra audit trace fields in actual."""
    import math
    def compare(a,b,path):
        if isinstance(b,dict):
            for k,v in b.items():
                if k not in a: raise ValueError(f'Missing reference field: {path}.{k}')
                compare(a[k],v,f'{path}.{k}')
        elif isinstance(b,list):
            if len(a)!=len(b): raise ValueError(f'Length mismatch: {path}')
            for i,(x,y) in enumerate(zip(a,b)): compare(x,y,f'{path}[{i}]')
        elif isinstance(b,float):
            if not math.isclose(a,b,abs_tol=atol,rel_tol=0): raise ValueError(f'Numeric mismatch: {path}: {a} vs {b}')
        elif a!=b: raise ValueError(f'Mismatch: {path}: {a} vs {b}')
    compare(actual,reference,'replay')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data-dir',required=True)
    p.add_argument('--download',action='store_true')
    p.add_argument('--output',required=True)
    p.add_argument('--compare',help='Optional connector reference JSON')
    a=p.parse_args()
    if a.download: acquire(a.data_dir)
    result=evaluate_replay(load(a.data_dir))
    Path(a.output).write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    if a.compare:
        compare_reference(result,json.loads(Path(a.compare).read_text(encoding='utf-8')))
        print('Reference comparison: PASS (absolute tolerance 1e-6; exact batch indices)')
    print(json.dumps({'budget':result['budget'],'initial_best':result['initial_best'],'pool_best':result['pool_best'],'greedy_final':result['greedy']['final'],'ucb_final':result['ucb']['final'],'random_mean_final':result['random']['final_mean'],'output':a.output},indent=2))

if __name__=='__main__': main()
