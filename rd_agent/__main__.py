import argparse,json,sys
from dataclasses import asdict
from pathlib import Path
from collections import Counter
from .adapters import import_case, import_predictions
from .contracts import ToolResult

def audit(root):
    samples=import_case(root)+import_predictions(root)
    blocked=[{'record_id':s.record_id,'reasons':s.training_blockers('loi')} for s in samples]
    data={'record_count':len(samples),'origin_counts':dict(Counter(s.origin.value for s in samples)), 'loi_pre_screen_pass':sum(not b['reasons'] for b in blocked),'loi_blockers':blocked,'records':[asdict(s) for s in samples]}
    return ToolResult('copilot_import_audit','OK',data,('Import success is not training approval.','Original PDFs and model execution not verified.','Do not pool literature and predictions.'))

def main():
    p=argparse.ArgumentParser(description='S0 read-only Copilot import audit')
    p.add_argument('--copilot',required=True,help='extracted Copilot v1.0 project root')
    p.add_argument('--output',default='audit.json'); a=p.parse_args()
    try:
        root=Path(a.copilot).resolve(); out=Path(a.output).resolve()
        if out.is_relative_to(root): raise ValueError('output must not be inside source project')
        if out.exists(): raise ValueError('output already exists; choose a new filename')
        result=audit(root)
        with out.open('x',encoding='utf-8') as f: json.dump(asdict(result),f,ensure_ascii=False,indent=2,allow_nan=False)
        print(json.dumps({k:v for k,v in result.data.items() if k in ('record_count','origin_counts','loi_pre_screen_pass')},ensure_ascii=False,indent=2)); print('Audit:',out)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        print(f'INVALID_INPUT: {exc}',file=sys.stderr); return 2
    return 0
if __name__=='__main__': raise SystemExit(main())
