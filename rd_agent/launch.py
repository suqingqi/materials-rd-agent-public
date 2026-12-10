"""Prepare optional local data and launch the single-user workbench."""
import argparse
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from .adapters import import_case, import_predictions
from .storage import Store
from .workbench import Workspace, make_server

COPILOT_FILES = (
    'examples/two_paper_case/results/case_formulations_16.csv',
    'examples/two_paper_case/cone_table2.csv',
    'data/eva_project_next_experiments_public_5.csv',
)

def read_copilot(path):
    """Read only the three required exports. Never execute or extract archive paths."""
    path=Path(path)
    if path.is_dir():
        return import_case(path)+import_predictions(path)
    with zipfile.ZipFile(path) as z, tempfile.TemporaryDirectory() as t:
        names=z.infolist(); root=Path(t)
        prefix=None
        for rel in COPILOT_FILES:
            matches=[i for i in names if i.filename==rel or i.filename.endswith('/'+rel)]
            if len(matches)!=1 or matches[0].file_size>5_000_000 or matches[0].is_dir():
                raise ValueError('Expected exactly one bounded Copilot export: '+rel)
            current=matches[0].filename[:-len(rel)]
            if prefix is None: prefix=current
            if prefix!=current: raise ValueError('Copilot exports must share one project root')
            target=root.joinpath(*PurePosixPath(rel).parts);target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(z.read(matches[0]))
        return import_case(root)+import_predictions(root)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--copilot',help='Existing Copilot v1.0.0 ZIP or extracted project directory')
    p.add_argument('--workspace',default='workspace',help='Local directory for DB and data')
    p.add_argument('--hydrogel-dir',help='Existing pinned CSV directory')
    p.add_argument('--download-hydrogel',action='store_true',help='Explicitly download the four public pinned CSV files')
    p.add_argument('--prepare-only',action='store_true',help='Prepare data without starting server')
    p.add_argument('--port',type=int,default=8765)
    a=p.parse_args(); root=Path(a.workspace);root.mkdir(parents=True,exist_ok=True)
    db=root/'materials.sqlite3'; hydro=Path(a.hydrogel_dir) if a.hydrogel_dir else root/'hydrogel_data'
    if a.copilot:
        records=read_copilot(a.copilot)
        print('Copilot import:', Store(db).import_samples(records,'Copilot v1.0 local export'),flush=True)
    if a.download_hydrogel:
        from .hydrogel import acquire,load
        acquire(hydro);load(hydro);print('Pinned hydrogel CSVs verified.',flush=True)
    if a.prepare_only:return
    with make_server(Workspace(db if db.is_file() else None,hydro if hydro.is_dir() else None),a.port) as server:
        print(f'工作台: http://127.0.0.1:{server.server_port}  (Ctrl+C 停止)',flush=True)
        try:server.serve_forever()
        except KeyboardInterrupt:pass

if __name__=='__main__':main()
