"""Bounded one-layer thickness inverse design, using the validated forward model.
No interpolation, no material discovery, no experimental claim.
"""
from copy import deepcopy
from math import fsum
from .contracts import ToolResult
from .optics import number, spectrum, optical_index, solve

LIMITS={'max_mean_R':('mean_R','max'),'max_R':('max_R','max'),
        'min_mean_T':('mean_T','min'),'min_T':('min_T','min')}
OBJECTIVES={'min_mean_R':('mean_R',1),'max_mean_T':('mean_T',-1)}
WARNINGS=(
    'Discrete thickness grid only; no claim of a continuous/global material optimum.',
    'Mean is the unweighted arithmetic mean on the supplied wavelength samples; constraints apply only to those samples.',
    'Normal incidence, smooth homogeneous coherent layers, semi-infinite lossless incident/exit media. No scattering, roughness, rear surface, fabrication tolerance or experimental certification.',
    'Database optical constants use k=0 approximation; explicit constants are unverified. Results are physics calculations, not measurements.',
)

def metrics(rows):
    return {'mean_R':fsum(x['R'] for x in rows)/len(rows),'max_R':max(x['R'] for x in rows),
            'mean_T':fsum(x['T'] for x in rows)/len(rows),'min_T':min(x['T'] for x in rows)}

def inverse_design(args):
    if not isinstance(args,dict) or set(args)!={'structure','layer_index','grid_nm','objective','constraints','top_k'}:
        raise ValueError('required: structure, layer_index, grid_nm, objective, constraints, top_k')
    base=deepcopy(args['structure'])
    if not isinstance(base,dict): raise ValueError('structure must be an object')
    layers=base.get('layers'); idx=args['layer_index']
    if not isinstance(layers,list) or not 1<=len(layers)<=32 or type(idx) is not int or not 0<=idx<len(layers):
        raise ValueError('layer_index must identify one existing film (0-based)')
    grid=args['grid_nm']
    if not isinstance(grid,dict) or set(grid)!={'min','max','step'} or any(type(x) is not int for x in grid.values()):
        raise ValueError('grid_nm requires integer min, max, step (nm)')
    lo,hi,step=grid['min'],grid['max'],grid['step']
    if not 0<=lo<=hi<=1000000 or step<=0 or (hi-lo)%step:
        raise ValueError('invalid grid: 0 <= min <= max <= 1000000; positive step; max must lie on grid')
    count=(hi-lo)//step+1
    waves=base.get('wavelengths_nm')
    if not isinstance(waves,list) or not 1<=len(waves)<=2001 or count>2001 or count*len(waves)*len(layers)>250000:
        raise ValueError('grid workload exceeds limit (2001 thicknesses, 2001 wavelengths, 250000 layer-wavelength evaluations)')
    obj=args['objective']; top=args['top_k']; cons=args['constraints']
    if not isinstance(obj,str) or obj not in OBJECTIVES: raise ValueError('unsupported objective')
    if type(top) is not int or not 1<=top<=20: raise ValueError('top_k must be integer 1..20')
    if not isinstance(cons,dict) or set(cons)-set(LIMITS): raise ValueError('unsupported constraints')
    limits={k:number(v,k,0,1) for k,v in cons.items()}
    # Full validation of original stack, including fixed thicknesses, sources and wavelength domain.
    initial=spectrum(base)
    specs=[base['incident']]+[l['medium'] for l in layers]+[base['exit']]
    ds=[l['thickness_nm'] for l in layers]
    cache=[(w,[optical_index(s,w) for s in specs]) for w in waves]
    scan=[]
    for h in range(lo,hi+1,step):
        ds[idx]=h
        m=metrics([solve(w,ns,ds) for w,ns in cache]); violated=[]
        for k,v in limits.items():
            metric,direction=LIMITS[k]
            if (direction=='max' and m[metric]>v) or (direction=='min' and m[metric]<v): violated.append(k)
        scan.append({'thickness_nm':h,**m,'feasible':not violated,'violations':violated})
    key,sign=OBJECTIVES[obj]
    ranked=sorted((r for r in scan if r['feasible']),key=lambda r:(sign*r[key],r['thickness_nm']))
    recommendations=[]
    for row in ranked[:top]:
        candidate=deepcopy(base); candidate['layers'][idx]['thickness_nm']=row['thickness_nm']
        # Full forward call on recommended structure, not merely reusing search metrics.
        verified=spectrum(candidate); recalculated=metrics(verified['spectrum'])
        if any(abs(recalculated[k]-row[k])>1e-12 for k in recalculated): raise ArithmeticError('forward recomputation mismatch')
        recommendations.append({**row,'structure':candidate,'spectrum':verified['spectrum']})
    return {'origin':'physics_calculation','method':'exhaustive_discrete_thickness_grid',
            'outcome':'feasible_designs' if ranked else 'no_feasible_design_on_grid',
            'input':deepcopy(args),'units':{'thickness_nm':'nm','R_T_metrics':'fraction'},
            'sources':initial['sources'],'evaluated_count':count,'feasible_count':len(ranked),
            'scan':scan,'recommendations':recommendations,
            'initial_structure_metrics':metrics(initial['spectrum'])}

def run_design(args):
    try:
        data=inverse_design(args)
        warnings=WARNINGS+ (('No feasible candidate on this grid; do not recommend a violating structure.',) if not data['feasible_count'] else ())
        return ToolResult('optical_inverse_design','OK',data,warnings)
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        return ToolResult('optical_inverse_design','INVALID_INPUT',warnings=(str(exc),))
    except Exception as exc:
        return ToolResult('optical_inverse_design','ERROR',warnings=(str(exc),))
