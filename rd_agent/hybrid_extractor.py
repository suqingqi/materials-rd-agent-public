"""Rule-first, bounded optical extraction. LLM suggestions never authorize unknown syntax."""
import argparse
import json
import os
import re
from pathlib import Path
from .parameter_extractor import FIELDS, PATTERNS, COMBINED, clauses, inspect_request, deepseek_extract

# Fully matched clauses only; do not discard qualifiers or extra constraints.
COMPOUND = re.compile(r'(?:请)?为\s*(?:N[-_ ]?)?BK7(?:玻璃)?上的\s*(?:MgF[2₂]|氟化镁)(?:普通光|普通折射率)单层膜(?:选取|寻找|确定|找出)平均反射率最低的(?:膜厚|厚度)', re.I)
STEP = re.compile(r'每\s*(\d+)\s*(?:纳米|nm)\s*取一点', re.I)
INC = re.compile(r'(?:光)?从空气垂直入射', re.I)
UPPER = re.compile(r'平均反射率上限(?:为|[:：])?\s*(\d+(?:\.\d+)?)\s*%', re.I)

def strict_rules(text):
    p=dict.fromkeys(FIELDS)
    for c in clauses(text):
        hits=['task','objective'] if re.fullmatch(COMBINED,c,re.I) else [k for k,v in PATTERNS.items() if re.fullmatch(v,c,re.I)]
        for k in hits:
            if p[k] is None: p[k]=c
    return inspect_request(text,p)

def expanded_rules(text):
    """Normalize only proven meaning-preserving whole clauses, then use original validator."""
    fields, evidence, issues = {}, {}, []
    previous=None
    def add(k,value,c):
        if k in fields: issues.append('重复或冲突参数：'+k)
        else: fields[k]=value; evidence[k]=c
    for c in clauses(text):
        hits=[k for k,v in PATTERNS.items() if re.fullmatch(v,c,re.I)]
        if re.fullmatch(COMBINED,c,re.I):
            add('task','逆向设计单层减反射膜',c)
            add('objective','最小化平均反射率',c)
            previous=None
        elif len(hits)==1:
            k=hits[0]; add(k,c,c)
            previous=k if k in ('thickness','wavelength') else None
        elif COMPOUND.fullmatch(c):
            for k,v in [('task','逆向设计单层减反射膜'),('objective','最小化平均反射率'),('film','膜层为MgF2普通光'),('substrate','基底为N-BK7')]:
                add(k,v,c)
            previous=None
        elif INC.fullmatch(c):
            add('incidence','空气正入射',c); previous=None
        elif UPPER.fullmatch(c):
            add('limit','平均反射率不超过'+UPPER.fullmatch(c)[1]+'%',c); previous=None
        elif STEP.fullmatch(c) and previous in ('thickness','wavelength'):
            k=previous+'_step'
            add(k,('膜厚' if previous=='thickness' else '波长')+'步长'+STEP.fullmatch(c)[1]+' nm',c)
            previous=None
        else:
            issues.append('未识别或超出支持范围：'+c); previous=None
    missing=[k for k in FIELDS if k not in fields]
    result={'status':'NEEDS_REVIEW','evidence':evidence,'missing':missing,'issues':issues,'task':None,'llm_proposed':None,'route':'expanded_rules','api_called':False}
    if missing or issues: return result
    canon='；'.join(fields[k] for k in FIELDS)
    checked=inspect_request(canon,fields)
    result.update(status=checked['status'],issues=checked['issues'],missing=checked['missing'],task=checked['task'])
    if checked['task']:
        result['task']['request']=text
        result['assumptions']=checked['assumptions']
        result['canonical_request']=canon
    return result

def hybrid_extract(text, *, allow_llm=True, llm=None):
    first=strict_rules(text)
    first.update(route='strict_rules',api_called=False,llm_proposed=None)
    if first['status']=='READY_FOR_REVIEW': return first
    second=expanded_rules(text)
    if second['status']=='READY_FOR_REVIEW': return second
    # Unknown wording can be sent for suggestions, but cannot bypass the validator.
    # Known missing/invalid/duplicate fields do not require a remote call.
    unknown=any(s.startswith('未识别或超出支持范围：') for s in second['issues'])
    duplicate=any(s.startswith('重复或冲突参数：') for s in second['issues'])
    if not (allow_llm and unknown and not duplicate): return second
    second.update(route='llm_review_only',api_called=True)
    try:
        ai=(llm or deepseek_extract)(text)
        second['llm_proposed']=ai.get('llm_proposed')
        second['review_note']='AI线索仅供人工补充或重述需求；当前不能生成任务。'
    except (ValueError,OSError) as e:
        second['review_note']='AI辅助不可用；保留本地拦截。'
        second['provider_error']=type(e).__name__
    return second

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--request',required=True);p.add_argument('--offline',action='store_true');p.add_argument('--output')
    a=p.parse_args()
    try:
        r=hybrid_extract(a.request,allow_llm=not a.offline)
        print(json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False))
        if r['status']!='READY_FOR_REVIEW': return 3
        if a.output:
            with Path(a.output).open('x',encoding='utf-8') as f: json.dump(r['task'],f,ensure_ascii=False,indent=2,allow_nan=False)
        return 0
    except (ValueError,OSError) as e:
        print('Stopped:',str(e));return 2

if __name__=='__main__': raise SystemExit(main())
