"""Run optical inverse design from JSON. Exit 3 if no design satisfies constraints."""
import argparse,json
from dataclasses import asdict
from pathlib import Path
from .optical_design import run_design

def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',required=True); p.add_argument('--output'); a=p.parse_args()
    try:
        r=run_design(json.loads(Path(a.input).read_text(encoding='utf-8')))
        out=json.dumps(asdict(r),ensure_ascii=False,indent=2,allow_nan=False)
        if a.output:
            with open(a.output,'x',encoding='utf-8') as f: f.write(out+'\n')
        print(out)
        if r.status=='OK' and not r.data['feasible_count']: return 3
        return {'OK':0,'INVALID_INPUT':2,'ERROR':1}[r.status]
    except (ValueError,OSError) as exc:
        print(str(exc)); return 2
if __name__=='__main__': raise SystemExit(main())
