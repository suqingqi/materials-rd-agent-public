"""Normal-incidence coherent planar optics. No external dependencies.

Convention N=n+ik; forward wave exp(+i 2 pi N z/lambda).
Incident and exit media must be non-absorbing, semi-infinite. A is film
absorption only. No scattering, roughness, incoherent thick substrate or angles.
"""
import cmath
import math
from .contracts import ToolResult

# Sellmeier coefficients, wavelength in micrometres; deliberately restricted
# to the visible 400-700 nm band for the first public example.
MATERIALS = {
    'MgF2_Dodge_o': {
        'B': (0.48755108, 0.39875031, 2.3120353),
        'C': (0.04338408**2, 0.09461442**2, 23.793604**2),
        'source': 'https://refractiveindex.info/?book=MgF2&page=Dodge-o&shelf=main',
        'reference': 'Dodge 1984, ordinary index, bulk single crystal; scalar approximation',
    },
    'N_BK7_SCHOTT': {
        'B': (1.03961212, 0.231792344, 1.01046945),
        'C': (0.00600069867, 0.0200179144, 103.560653),
        'source': 'https://refractiveindex.info/?book=BK7&page=SCHOTT&shelf=popular_glass',
        'reference': 'SCHOTT N-BK7 Sellmeier coefficients',
    },
}

def number(x, name, lower, upper):
    if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) or not lower <= x <= upper:
        raise ValueError(f'{name} must be finite in [{lower}, {upper}]')
    return float(x)

def optical_index(spec, wavelength_nm):
    if not isinstance(spec, dict): raise ValueError('medium must be an object')
    if set(spec)=={'material'} and isinstance(spec['material'],str):
        material=spec['material']
        if material not in MATERIALS: raise ValueError('unknown material')
        number(wavelength_nm,'material wavelength_nm',400,700)
        m=MATERIALS[material]; w2=(wavelength_nm/1000)**2
        # k=0 is an explicit approximation, not a database measurement.
        return complex(math.sqrt(1+sum(b*w2/(w2-c) for b,c in zip(m['B'],m['C']))),0)
    if set(spec)=={'n','k'}:
        return complex(number(spec['n'],'n',0.01,20), number(spec['k'],'k',0,20))
    raise ValueError('medium must have material OR explicit n and k')

def solve(wavelength_nm, indices, thickness_nm):
    """Stable reflection/transmission recursion; all internal films coherent."""
    w=number(wavelength_nm,'wavelength_nm',200,2500)
    if len(indices)!=len(thickness_nm)+2 or len(thickness_nm)>32:
        raise ValueError('number of indices must equal film count + 2; max 32 films')
    ns=[complex(x) for x in indices]
    for z in ns:
        number(z.real,'n',0.01,20); number(z.imag,'k',0,20)
    if ns[0].imag or ns[-1].imag: raise ValueError('incident and exit media must be lossless')
    ds=[number(d,'thickness_nm',0,1e6) for d in thickness_nm]
    def boundary(a,b): return (a-b)/(a+b),2*a/(a+b)
    r,t=boundary(ns[-2],ns[-1])
    for j in range(len(ds)-1,-1,-1):
        rij,tij=boundary(ns[j],ns[j+1]); p=cmath.exp(2j*math.pi*ns[j+1]*ds[j]/w)
        den=1+rij*r*p*p
        r,t=(rij+r*p*p)/den,tij*t*p/den
    R=abs(r)**2; T=ns[-1].real/ns[0].real*abs(t)**2; A=1-R-T
    if not all(math.isfinite(x) for x in (R,T,A)) or min(R,T,A)<-1e-9 or max(R,T,A)>1+1e-9:
        raise ArithmeticError('nonphysical R/T/A; calculation rejected')
    return {'R':R,'T':T,'A':max(0.,A)}

def spectrum(args):
    if not isinstance(args,dict) or set(args)!={'incident','layers','exit','wavelengths_nm'}:
        raise ValueError('required fields: incident, layers, exit, wavelengths_nm')
    waves=args['wavelengths_nm']; layers=args['layers']
    if not isinstance(waves,list) or not 1<=len(waves)<=2001: raise ValueError('1–2001 wavelengths required')
    waves=[number(w,'wavelength_nm',200,2500) for w in waves]
    if any(a>=b for a,b in zip(waves,waves[1:])): raise ValueError('wavelengths must be strictly increasing')
    if not isinstance(layers,list) or len(layers)>32: raise ValueError('layers must be a list of at most 32 films')
    for l in layers:
        if not isinstance(l,dict) or set(l)!={'medium','thickness_nm'}: raise ValueError('layer requires medium and thickness_nm')
    specs=[args['incident']]+[l['medium'] for l in layers]+[args['exit']]
    ds=[number(l['thickness_nm'],'thickness_nm',0,1e6) for l in layers]
    rows=[]
    for w in waves:
        ns=[optical_index(s,w) for s in specs]
        rows.append({'wavelength_nm':w,**solve(w,ns,ds)})
    sources=[{'material':s['material'],'source':MATERIALS[s['material']]['source'],'reference':MATERIALS[s['material']]['reference']} for s in specs if 'material' in s]
    return {'origin':'physics_calculation','method':'coherent_normal_incidence_fresnel_recursion','units':{'wavelength_nm':'nm','R':'fraction','T':'fraction','A':'fraction'},'input':args,'sources':sources,'spectrum':rows}

def run_optics(args):
    try:
        data=spectrum(args)
        warnings=['Normal incidence; smooth homogeneous scalar layers; semi-infinite lossless incident/exit media. T is power entering exit medium, not whole-glass transmittance.', 'Database n uses visible-band Sellmeier; k=0 is an explicit approximation. User constants are unverified. No scattering/haze or certification. A is inferred by balance.']
        return ToolResult('optical_spectrum','OK',data,tuple(warnings))
    except (ValueError, TypeError, KeyError, OverflowError) as exc:
        return ToolResult('optical_spectrum','INVALID_INPUT',warnings=(str(exc),))
    except Exception as exc:
        return ToolResult('optical_spectrum','ERROR',warnings=(str(exc),))
