"""Read-only adapters for the exact Copilot v1.0 case/export formats."""
import csv
from pathlib import Path
from .contracts import Evidence, Measurement, Origin, Sample

def read_csv(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))

def number(v):
    return None if v is None or v.strip() in ('','MISSING') else float(v)

def import_case(root):
    root=Path(root)/'examples/two_paper_case'
    rows=read_csv(root/'results/case_formulations_16.csv')
    cone={}
    for r in read_csv(root/'cone_table2.csv'):
        k=(r['doi'],r['pdf_sha256'],r['sample_id'])
        if k in cone: raise ValueError('duplicate CONE source/sample key')
        cone[k]=r
    out=[]; seen=set(); used=set()
    for r in rows:
        key=(r['doi'],r['pdf_sha256'],r['sample_id'])
        if key in seen: raise ValueError('duplicate literature source/sample key')
        seen.add(key)
        def ev(prefix): return Evidence(r['doi'],r[prefix+'_table'],r['review_status'],int(r[prefix+'_page']),r['pdf_sha256'])
        ce,pe=ev('composition'),ev('performance')
        if r['formulation_basis']=='wt%':
            basis='wt%'; components={k.upper():number(r[k]) for k in ('eva','ath','adp') if number(r[k]) is not None}; complete=len(components)==3
        else:
            # POL reports a blend, NOT pure EVA; do not infer mass basis.
            basis=None; components={k:number(r[k]) for k in ('ldpe_eva_blend_reported','app_reported','stvtz_reported') if number(r[k]) is not None}; complete=False
        origin=Origin.LITERATURE
        props=[Measurement('loi',number(r['loi_pct']),'%',origin,pe,{'standard':r['loi_standard'],'thickness_mm':None}),Measurement('burning_rating',r['ul94_rating'],None,origin,pe,{'standard':r['burning_standard'],'orientation':r['burning_orientation'],'thickness_mm':None}),Measurement('transmittance',None,'%',origin)]
        if key in cone:
            c=cone[key]; used.add(key)
            e=Evidence(c['doi'],c['table'],c['review_status'],int(c['pdf_page']),c['pdf_sha256'])
            for k,n,u in [('phrr_kw_m2','phrr','kW/m²'),('tsr_m2_m2','tsr','m²/m²')]: props.append(Measurement(n,number(c[k]),u,origin,e,{'heat_flux_kw_m2':number(c['heat_flux_kw_m2'])}))
        out.append(Sample('|'.join(key),r['sample_id'],origin,r['matrix'],basis,components,complete,ce,tuple(props),{'case':r,'cone':cone.get(key)}))
    if used!=set(cone): raise ValueError('unmatched CONE evidence')
    return out

def import_predictions(root):
    rows=read_csv(Path(root)/'data/eva_project_next_experiments_public_5.csv')
    features=('EVA_content','Polymer_A','Polymer_B','FR_A','FR_B','FR_C','FR_D','Additive_1','Additive_2')
    out=[]; seen=set()
    for r in rows:
        rank=r['Experiment_Rank']; rid='legacy_eva_prediction:'+rank
        if rid in seen: raise ValueError('duplicate candidate rank')
        seen.add(rid); o=Origin.PREDICTION
        e=Evidence('Copilot v1.0 EVA exported candidates','data/eva_project_next_experiments_public_5.csv rank '+rank,'MODEL_OUTPUT_NOT_MEASURED')
        props=(Measurement('loi',number(r['Predicted_LOI']),'%',o,e),Measurement('burning_rating',r['Predicted_UL94'],None,o,e),Measurement('transmittance',number(r['Predicted_Transmittance']),'%',o,e))
        out.append(Sample(rid,rank,o,'anonymous legacy EVA model','wt%',{k:number(r[k]) for k in features},True,e,props,r))
    return out
