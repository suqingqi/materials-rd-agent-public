"""Run offline S5 acceptance; save evidence locally. No API calls from pilot."""
import json, os, subprocess, sys, re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out = ROOT / 'workspace' / ('s5_acceptance_' + stamp)
    out.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ)
    bypass = ','.join(filter(None, [env.get('no_proxy',''), env.get('NO_PROXY',''), 'localhost,127.0.0.1,::1']))
    env.update(no_proxy=bypass, NO_PROXY=bypass)
    # These offline tests must not use live credentials.
    for key in ('DEEPSEEK_API_KEY','OPENAI_API_KEY'):
        env.pop(key, None)
    def run(args, log):
        result = subprocess.run([sys.executable, *args], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace')
        (out / log).write_text(result.stdout, encoding='utf-8')
        print(result.stdout[-1800:])
        return result
    tests = run(['-m','unittest','discover','-s','tests','-v'], 'tests.txt')
    pilot = run(['scripts/evaluate_s4_rule_first.py','--output',str(out/'pilot.json')], 'pilot.txt')
    checks = {}
    if pilot.returncode == 0:
        data = json.loads((out/'pilot.json').read_text(encoding='utf-8'))
        for key, total, valid, invalid in [('original_pilot',20,10,10),('additional_developer_cases',12,2,10)]:
            s = data[key]['summary']
            checks[key] = all(s.get(k)==v for k,v in {'total':total,'exact':total,'valid_exact':valid,'invalid_blocked':invalid,'false_accept':0,'errors':0,'physics_pass':valid,'physics_tested':valid,'api_attempted':0}.items())
    match = re.search(r'Ran (\d+) tests?', tests.stdout)
    gate = tests.returncode == 0 and match is not None and int(match.group(1)) >= 205 and pilot.returncode == 0 and len(checks)==2 and all(checks.values())
    report = {'status':'PASS_OFFLINE' if gate else 'FAIL_OFFLINE','python':sys.version.split()[0],'test_exit_code':tests.returncode,'tests_collected':int(match.group(1)) if match else None,'pilot_exit_code':pilot.returncode,'checks':checks,'not_verified':['real browser export and missing input','live fallback','external data and optional dependency skips','hosted CI','publication authorization','independent blind and physical experimental validation']}
    (out/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2)); print('Saved:',out)
    return 0 if gate else 1
if __name__=='__main__': raise SystemExit(main())
