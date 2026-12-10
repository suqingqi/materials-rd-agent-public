"""Bounded scientific agent: plan -> explicit approval -> tools -> trace.
The planner may select an intent, never invent scientific parameters or execute code.
"""
import hashlib
import json
import re
from dataclasses import asdict
from pathlib import Path
from .contracts import ToolResult
from .tools import ToolRegistry, TOOL_SPECS
from .storage import canonical_json

INTENTS = {
    'evidence_search': ('query_samples',),
    'data_summary': ('dataset_summary',),
    'training_readiness': ('query_samples', 'training_pre_screen'),
    'optical_forward': ('optical_spectrum',),
    'optical_inverse': ('optical_inverse_design',),
    'hydrogel_benchmark': ('hydrogel_benchmark',),
    'hydrogel_replay': ('hydrogel_replay',),
}
EXTRA = {'hydrogel_benchmark': {'required': (), 'optional': ()},
         'hydrogel_replay': {'required': (), 'optional': ()}}
# Only explicit task descriptions; no scientific values extracted from prose.
PATTERNS = {
    'evidence_search': r'查询|检索|查找|query|search|evidence',
    'data_summary': r'统计|数据概况|数据库概况|summary|dataset summary',
    'training_readiness': r'训练资格|训练预审|能否.*训练|是否.*训练|training readiness|pre.screen',
    'optical_forward': r'正向|计算.*光谱|光谱计算|forward|optical spectrum',
    'optical_inverse': r'逆向|反推.*膜厚|inverse|thickness optimization',
    'hydrogel_benchmark': r'水凝胶.*(建模|预测评测)|hydrogel.*benchmark',
    'hydrogel_replay': r'实验回放|主动学习|hydrogel.*replay|active learning',
}


def digest(obj):
    return hashlib.sha256(canonical_json(obj).encode('utf-8')).hexdigest()


def validate_request(task):
    if not isinstance(task,dict) or set(task)-{'task_id','request','intent','parameters'} or not {'task_id','request','parameters'}<=set(task):
        raise ValueError('task requires task_id, request, parameters; optional intent')
    if any(not isinstance(task[k],str) or not task[k].strip() or len(task[k])>4000 for k in ('task_id','request')):
        raise ValueError('task_id and request must be nonempty strings (max 4000 chars)')
    if not isinstance(task['parameters'],dict): raise ValueError('parameters must be an object')
    if 'intent' in task and (not isinstance(task['intent'],str) or task['intent'] not in INTENTS): raise ValueError('unsupported explicit intent')
    if len(canonical_json(task))>150_000: raise ValueError('task too large')


def route(request):
    hits=[k for k,p in PATTERNS.items() if re.search(p,request,re.I)]
    if len(hits)!=1: raise ValueError('ambiguous or unsupported request; select one supported intent explicitly')
    return hits[0]


def validate_args(name,args):
    spec=(TOOL_SPECS|EXTRA)[name]
    if not isinstance(args,dict) or set(args)-set(spec['required']+spec['optional']) or set(spec['required'])-set(args):
        raise ValueError(f'{name}: missing/unknown parameter keys; required={spec["required"]}')


def make_plan(task, planner=None):
    """planner(request, parameter_keys) -> exactly one supported intent or None.
    Explicit intent overrides planner. No planner-supplied scientific values accepted.
    """
    validate_request(task)
    if 'intent' in task: intent,mode=task['intent'],'explicit'
    elif planner is None: intent,mode=route(task['request']),'rule'
    else: intent,mode=planner(task['request'],tuple(sorted(task['parameters']))),'external_planner'
    if not isinstance(intent,str) or intent not in INTENTS: raise ValueError('planner returned unsupported intent')
    params=json.loads(canonical_json(task['parameters']))
    names=INTENTS[intent]
    # Validate terminal tool before any execution; dependencies use exact same filters.
    validate_args(names[-1],params)
    steps=[]
    for name in names:
        args={k:v for k,v in params.items() if k!='target'} if name=='query_samples' and intent=='training_readiness' else params
        validate_args(name,args)
        steps.append({'tool':name,'arguments':args})
    plan={'schema_version':1,'task_id':task['task_id'],'request':task['request'],'intent':intent,'planner':mode,'steps':steps}
    return {**plan,'plan_id':digest(plan)}


def validate_plan(plan):
    if not isinstance(plan,dict) or set(plan)!={'schema_version','task_id','request','intent','planner','steps','plan_id'} or plan['schema_version']!=1:
        raise ValueError('invalid plan schema')
    if plan['planner'] not in ('explicit','rule','external_planner'): raise ValueError('invalid planner mode')
    if not isinstance(plan['steps'],list) or not plan['steps'] or any(not isinstance(s,dict) or set(s)!={'tool','arguments'} for s in plan['steps']): raise ValueError('invalid steps')
    expected=make_plan({'task_id':plan['task_id'],'request':plan['request'],'intent':plan['intent'],'parameters':plan['steps'][-1]['arguments']})
    if plan['steps']!=expected['steps']: raise ValueError('plan steps outside allowed workflow')
    if plan['plan_id']!=digest({k:v for k,v in plan.items() if k!='plan_id'}): raise ValueError('plan digest mismatch')


class ScientificTools:
    def __init__(self, store=None, hydrogel_dir=None):
        self.store=store
        self.hydrogel_dir=Path(hydrogel_dir) if hydrogel_dir is not None else None

    def run(self,name,args):
        if name not in TOOL_SPECS and name not in EXTRA: return ToolResult(str(name),'INVALID_INPUT',warnings=('Unknown tool',))
        try:
            validate_args(name,args)
            if name in EXTRA:
                if self.hydrogel_dir is None: return ToolResult(name,'INSUFFICIENT_EVIDENCE',warnings=('Configure local pinned hydrogel dataset; no automatic download.',))
                from .hydrogel import BLOBS,load,evaluate
                if not all((self.hydrogel_dir/f'df_{n}.csv').is_file() for n in BLOBS):
                    return ToolResult(name,'INSUFFICIENT_EVIDENCE',warnings=('Pinned hydrogel CSV files missing.',))
                data=load(self.hydrogel_dir) # checks actual Git blob hashes
                if name=='hydrogel_replay':
                    from .hydrogel_replay import evaluate_replay
                    result=evaluate_replay(data)
                else: result=evaluate(data)
                return ToolResult(name,'OK',result,('Retrospective evaluation of published measurements; not prospective experiments.',))
            if self.store is None and name not in ('optical_spectrum','optical_inverse_design'):
                return ToolResult(name,'INSUFFICIENT_EVIDENCE',warnings=('Configure local evidence database.',))
            return ToolRegistry(self.store).run(name,args)
        except (ValueError,TypeError,KeyError) as exc: return ToolResult(name,'INVALID_INPUT',warnings=(str(exc),))
        except Exception as exc: return ToolResult(name,'ERROR',warnings=(type(exc).__name__,))


def execute(plan, approval, tools):
    """Approval binds exact plan, then execute read-only tools. Never rewrite inputs."""
    validate_plan(plan)
    if approval!=plan['plan_id']: raise ValueError('approval must match exact plan_id; review plan before executing')
    trace=[]; outcome='COMPLETED'
    for step in plan['steps']:
        name=step['tool']
        try:
            result=tools.run(name,json.loads(canonical_json(step['arguments'])))
            if not isinstance(result,ToolResult) or result.tool!=name: raise ValueError('invalid tool result')
            payload=asdict(result)
            canonical_json(payload) # reject non-finite/invalid serialized outputs
        except Exception as exc:
            result=ToolResult(name,'ERROR',warnings=('Tool failed: '+type(exc).__name__,));payload=asdict(result)
        trace.append({'step':len(trace)+1,'tool':name,'arguments':step['arguments'],'result':payload,'result_sha256':digest(payload)})
        if result.status!='OK': outcome=result.status;break
        if name=='optical_inverse_design' and result.data.get('outcome')=='no_feasible_design_on_grid': outcome='NO_FEASIBLE_DESIGN';break
    # Use deterministic status and raw scientific results, not a generated narrative.
    return {'schema_version':1,'plan':plan,'outcome':outcome,'executed_steps':len(trace),'trace':trace,
            'limitations':['No automatic write, training authorization or prospective experimental claim.', 'Review source/tool warnings and applicability before using any recommendation.']}
