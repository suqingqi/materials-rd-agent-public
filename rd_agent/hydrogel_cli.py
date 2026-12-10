"""Reproduce published-data benchmark from pinned original CSVs."""
import argparse,json
from pathlib import Path
from .hydrogel import acquire,load,evaluate

def main():
    p=argparse.ArgumentParser();p.add_argument('--data-dir',required=True);p.add_argument('--download',action='store_true');p.add_argument('--output',required=True);a=p.parse_args()
    if a.download: acquire(a.data_dir)
    result=evaluate(load(a.data_dir));Path(a.output).write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8');print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__': main()
