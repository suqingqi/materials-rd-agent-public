"""Deterministic read-only tool registry for future Agent integration."""
from collections import Counter
from dataclasses import asdict
from .contracts import ToolResult
from .optics import run_optics
from .optical_design import run_design

TARGETS = ('loi','burning_rating','transmittance','haze')
FILTERS = ('origin','matrix','sample_id','record_id')
TOOL_SPECS = {
    'optical_inverse_design': {'description':'Bounded thickness grid, optical constraints, explicit no-feasible outcome. See docs/OPTICAL_DESIGN.md.','optional':(),'required':('structure','layer_index','grid_nm','objective','constraints','top_k')},
    'optical_spectrum': {'description':'Coherent normal-incidence planar optical spectrum; see docs/OPTICS.md.','optional':(),'required':('incident','layers','exit','wavelengths_nm')},
    'query_samples': {'description':'Exact filters; return raw evidence and source classes, never merge data.','optional':FILTERS,'required':()},
    'training_pre_screen': {'description':'Check records for a supported target; never authorize model training.','optional':FILTERS,'required':('target',)},
    'dataset_summary': {'description':'Count data origins and matrices in selected records.','optional':FILTERS,'required':()},
}

class ToolRegistry:
    def __init__(self, store): self.store=store
    def run(self, name, args):
        if not isinstance(name,str) or name not in TOOL_SPECS:
            return ToolResult(str(name),'INVALID_INPUT',warnings=('Unknown tool',))
        if name=='optical_spectrum': return run_optics(args)
        if name=='optical_inverse_design': return run_design(args)
        spec=TOOL_SPECS[name]
        if not isinstance(args,dict) or set(args)-set(spec['optional']+spec['required']) or set(spec['required'])-set(args):
            return ToolResult(name,'INVALID_INPUT',warnings=('Invalid tool arguments',))
        try:
            if any(not isinstance(v,str) or not v.strip() for v in args.values()): raise ValueError('arguments must be nonempty strings')
            if name=='training_pre_screen' and args['target'] not in TARGETS: raise ValueError('unsupported target')
            samples=self.store.query(**{k:v for k,v in args.items() if k in FILTERS})
            if not samples:
                return ToolResult(name,'INSUFFICIENT_EVIDENCE',{'record_count':0},('No matching records',))
            if name=='query_samples':
                return ToolResult(name,'OK',{'record_count':len(samples),'records':[asdict(s) for s in samples]},('Reported and predicted values are not interchangeable.',))
            if name=='dataset_summary':
                return ToolResult(name,'OK',{'record_count':len(samples),'origin_counts':dict(Counter(s.origin.value for s in samples)),'matrix_counts':dict(Counter(s.matrix for s in samples))})
            target=args['target']; rows=[{'record_id':s.record_id,'reasons':s.training_blockers(target)} for s in samples]
            passes=sum(not r['reasons'] for r in rows)
            return ToolResult(name,'OK' if passes else 'INSUFFICIENT_EVIDENCE',{'target':target,'record_count':len(rows),'pre_screen_pass':passes,'records':rows},('Passing a pre-screen is not permission to pool data or train.',))
        except (ValueError,TypeError,KeyError) as exc:
            return ToolResult(name,'INVALID_INPUT',warnings=(str(exc),))
        except Exception as exc:
            # An orchestration layer must receive a failure status, not a fabricated result.
            return ToolResult(name,'ERROR',warnings=(type(exc).__name__+': '+str(exc),))
