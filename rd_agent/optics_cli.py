"""Run a scientific calculation without a database or an API key."""
import argparse,json
from dataclasses import asdict
from pathlib import Path
from .optics import run_optics

def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',required=True); p.add_argument('--output'); a=p.parse_args()
    try:
        result=run_optics(json.loads(Path(a.input).read_text(encoding='utf-8')))
        out=json.dumps(asdict(result),ensure_ascii=False,indent=2,allow_nan=False)
        if a.output:
            with open(a.output,'x',encoding='utf-8') as f: f.write(out+'\n')
        print(out)
        return {'OK':0,'INVALID_INPUT':2,'ERROR':1}[result.status]
    except (ValueError,OSError) as exc:
        print(str(exc)); return 2
if __name__=='__main__': raise SystemExit(main())
