"""Published hydrogel benchmark: provenance, chronological partition and fixed models.
No fabricated data, no use of later outcomes in training or model selection.
"""
import csv
import hashlib
import io
import math
from pathlib import Path
from urllib.request import urlopen

COMMIT = '999f3b2b8445243c81d21d6c822ff7d547303360'
BASE = f'https://raw.githubusercontent.com/sheng-hu/hydrogels/{COMMIT}/data/'
BLOBS = {180:'9859d1df0bb0511c371ef3cd66f1cec0c3e5e834',289:'edb4abc12545e78e3d11c05de02ea96392f56ef4',316:'9edbb9594a7e2f40aea7df885795412b9d9ab9b8',341:'64a1f6a9295f7adeb03074fa98599251a00085df'}
FEATURES = ('Nucleophilic-HEA','Hydrophobic-BA','Acidic-CBEA','Cationic-ATAC','Aromatic-PEA','Amide-AAm')
TARGET = 'Glass (kPa)_max'
MODELS = ('mean','ridge_0.01','knn_5','rbf_kernel_ridge')

def blob_sha(raw):
    return hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()

def verify_blob(raw,n):
    if blob_sha(raw)!=BLOBS[n]: raise ValueError(f'df_{n}.csv: Git blob hash mismatch')

def key(row):
    return tuple(f'{v:.10f}' for v in row[1:7])

def parse_csv(raw, expected):
    reader=csv.reader(io.StringIO(raw.decode('utf-8-sig')))
    if next(reader,None)!=['',*FEATURES,TARGET]: raise ValueError('Unexpected CSV header')
    rows=[]; ids=set(); keys=set()
    for line in reader:
        if len(line)!=8: raise ValueError('Invalid row width')
        r=tuple(map(float,line))
        if not all(map(math.isfinite,r)): raise ValueError('Non-finite field')
        if not r[0].is_integer() or r[0] in ids: raise ValueError('Invalid or duplicate ID')
        if min(r[1:7])<0 or max(r[1:7])>1 or abs(sum(r[1:7])-1)>1e-6: raise ValueError('Invalid composition')
        if r[7]<0: raise ValueError('Negative measured strength')
        if key(r) in keys: raise ValueError('Duplicate composition')
        ids.add(r[0]); keys.add(key(r)); rows.append(r)
    if len(rows)!=expected: raise ValueError('Unexpected dataset size')
    return rows

def acquire(directory):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    for n in BLOBS:
        p=directory/f'df_{n}.csv'
        if p.exists(): verify_blob(p.read_bytes(),n); continue
        with urlopen(BASE+p.name,timeout=30) as response: raw=response.read(2_000_000)
        verify_blob(raw,n); p.write_bytes(raw)

def load(directory):
    data={}
    for n in BLOBS:
        raw=(Path(directory)/f'df_{n}.csv').read_bytes();verify_blob(raw,n);data[n]=parse_csv(raw,n)
    return data

def split_snapshots(data):
    prev={}; increments={}; train=None; later=[]
    for n in sorted(data):
        rows=data[n]; current={key(r):r for r in rows}
        if len(current)!=len(rows): raise ValueError('Duplicate composition')
        for k,r in prev.items():
            if k not in current or max(abs(a-b) for a,b in zip(r[1:],current[k][1:]))>1e-8:
                raise ValueError('Snapshot mismatch')
        new=[r for r in rows if key(r) not in prev]
        increments[n]=len(new)
        if train is None: train=list(rows)
        prev=current
    initial={key(r) for r in train}
    later=[r for r in data[max(data)] if key(r) not in initial]
    return train,later,increments

def predict(name,train,query):
    import numpy as np
    X=np.asarray([r[1:7] for r in train],dtype=float); Y=np.asarray([r[7] for r in train]); Q=np.asarray([r[1:7] for r in query],dtype=float)
    if len(X)<5 or not len(Q): raise ValueError('Insufficient samples')
    m=Y.mean(); dist=lambda a,b: ((a[:,None,:]-b[None,:,:])**2).sum(axis=2)
    if name=='mean': return np.full(len(Q),m)
    if name=='knn_5': return Y[np.argsort(dist(Q,X),axis=1,kind='stable')[:,:5]].mean(axis=1)
    if name=='ridge_0.01':
        mu=X.mean(axis=0); Z=X-mu; w=np.linalg.solve(Z.T@Z+.01*np.eye(6),Z.T@(Y-m));return m+(Q-mu)@w
    if name=='rbf_kernel_ridge':
        k=lambda a,b: np.exp(-dist(a,b)/(2*.2**2)); w=np.linalg.solve(k(X,X)+.1*np.eye(len(X)),Y-m);return m+k(Q,X)@w
    raise ValueError('Unknown model')

def metrics(rows,p):
    import numpy as np
    y=np.asarray([r[7] for r in rows]); p=np.asarray(p); e=p-y; den=((y-y.mean())**2).sum()
    return {'mae':float(abs(e).mean()),'rmse':float(np.sqrt((e**2).mean())), 'r2':float(1-(e**2).sum()/den) if den>0 else None,'bias':float(e.mean())}

def evaluate(data):
    import numpy as np
    train,later,increments=split_snapshots(data)
    if len(train)!=180 or len(later)!=161: raise ValueError('Published benchmark split must be 180/161')
    results={}
    for name in MODELS:
        p=np.empty(len(train))
        for f in range(5):
            a=[r for i,r in enumerate(train) if i%5!=f]; b=[r for i,r in enumerate(train) if i%5==f]
            p[f::5]=predict(name,a,b)
        results[name]={'cv':metrics(train,p)}
    chosen=min(MODELS,key=lambda n:results[n]['cv']['rmse'])
    for name in MODELS: results[name]['later']=metrics(later,predict(name,train,later))
    return {'source_commit':COMMIT,'train':len(train),'later':len(later),'increments':increments,'chosen_by_initial_cv':chosen,'results':results,'notes':['Later data are retrospectively selected experiments, not a random independent population or prospective validation.','RBF kernel ridge is not a Gaussian process uncertainty estimator.','No final model is trained on later labels in this version.']}
