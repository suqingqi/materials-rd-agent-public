"""CLI for persistent storage; preserves v0.1 audit command."""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from .adapters import import_case,import_predictions
from .storage import Store
from .tools import ToolRegistry,TOOL_SPECS

def main():
    p=argparse.ArgumentParser(description='Local materials evidence store')
    p.add_argument('--db',required=True)
    sub=p.add_subparsers(dest='command',required=True)
    imp=sub.add_parser('import-copilot'); imp.add_argument('--copilot',required=True)
    sub.add_parser('history')
    sub.add_parser('tools')
    call=sub.add_parser('call'); call.add_argument('tool'); call.add_argument('--args',default='{}')
    a=p.parse_args()
    try:
        db=Path(a.db).resolve()
        if a.command=='import-copilot':
            root=Path(a.copilot).resolve()
            if db.is_relative_to(root): raise ValueError('database must not be inside source project')
            samples=import_case(root)+import_predictions(root)
            data=Store(db).import_samples(samples,'Copilot v1.0 case and public candidate exports')
        elif a.command=='tools': data=TOOL_SPECS
        elif a.command=='history':
            if not db.is_file(): raise ValueError('database does not exist; import first')
            data=Store(db).history()
        else:
            if not db.is_file(): raise ValueError('database does not exist; import first')
            r=ToolRegistry(Store(db)).run(a.tool,json.loads(a.args)); data=asdict(r)
            print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)); return {'OK':0,'INSUFFICIENT_EVIDENCE':3,'INVALID_INPUT':2,'ERROR':1}[r.status]
        print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)); return 0
    except Exception as exc:
        print(f'{type(exc).__name__}: {exc}',file=sys.stderr); return 2
if __name__=='__main__': raise SystemExit(main())
