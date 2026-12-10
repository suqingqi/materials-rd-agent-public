"""Optional live LLM router, explicit opt-in. Sends request and parameter names only.
No local data, paths, scientific results or database contents are sent by this adapter.
"""
import json
import os
from urllib.request import Request, urlopen
from .agent import INTENTS


def openai_route(request, parameter_keys, *, opener=urlopen):
    key=os.environ.get('OPENAI_API_KEY'); model=os.environ.get('RD_AGENT_OPENAI_MODEL')
    if not key or not model: raise ValueError('Set OPENAI_API_KEY and RD_AGENT_OPENAI_MODEL explicitly')
    return _route(request, parameter_keys, key, model, 'https://api.openai.com/v1/chat/completions', opener=opener)


def deepseek_route(request, parameter_keys, *, opener=urlopen):
    key = os.environ.get('DEEPSEEK_API_KEY')
    if not key:
        raise ValueError('Set DEEPSEEK_API_KEY explicitly')
    return _route(request, parameter_keys, key, 'deepseek-flash', 'https://api.deepseek.com/chat/completions', opener=opener, extra={'thinking': {'type': 'disabled'}})


def _route(request, parameter_keys, key, model, url, *, opener, extra=None):
    system=('Classify the user request into exactly one supported intent. Return only a JSON object with key intent. '
            'Return null intent if ambiguous, unsupported, or multiple tasks. Never supply tool parameters. '
            'Supported: '+json.dumps(INTENTS,ensure_ascii=False))
    payload={'model':model,'messages':[{'role':'system','content':system},{'role':'user','content':json.dumps({'request':request,'parameter_keys':parameter_keys},ensure_ascii=False)}]}
    payload.update(extra or {})
    req=Request(url,data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'},method='POST')
    try:
        with opener(req,timeout=30) as res: body=json.loads(res.read(200_000))
        decision=json.loads(body['choices'][0]['message']['content'])
    except Exception as exc:
        # No remote error bodies or credentials in output/logs.
        raise ValueError('External planner failed: '+type(exc).__name__) from None
    if not isinstance(decision,dict) or set(decision)!={'intent'} or (decision['intent'] is not None and (not isinstance(decision['intent'],str) or decision['intent'] not in INTENTS)):
        raise ValueError('Invalid planner response')
    return decision['intent']
