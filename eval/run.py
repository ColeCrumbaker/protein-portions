"""Portable skill reproduction through local Ollama. No tools are exposed."""
import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from eval.checks import score

SYSTEM = 'You are Hermes, a helpful assistant. Follow the loaded skill. Reply to the current user request.'
ACTIVE_OUTPUT = None

def main():
    global ACTIVE_OUTPUT
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default='qwen3.5:4b-64k')
    parser.add_argument('--base-url', default='http://127.0.0.1:11434/v1')
    parser.add_argument('--temperature', type=float, default=0.2)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--case', action='append')
    parser.add_argument('--max-tokens', type=int, default=2048)
    parser.add_argument('--reasoning-effort', choices=('none','high','inherit'), default='none')
    args = parser.parse_args()
    if args.repeats < 1 or args.temperature <= 0:
        parser.error('Use at least one repetition and a temperature greater than zero.')
    cases = json.loads((ROOT / 'eval/cases.json').read_text(encoding='utf-8'))
    if args.case:
        cases = [case for case in cases if case['id'] in args.case]
    if not cases:
        parser.error('No matching cases.')
    skill = (ROOT / 'skill/SKILL.md').read_text(encoding='utf-8')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    output = ROOT / 'traces' / stamp
    output.mkdir(parents=True)
    ACTIVE_OUTPUT = output
    metadata = {
        'harness':'Portable reproduction; not an end-to-end Hermes run',
        'created_at_utc':stamp,'model':args.model,'temperature':args.temperature,
        'repeats':args.repeats,'max_tokens':args.max_tokens,'tools_exposed':[],
        'reasoning_effort':args.reasoning_effort,'status':'running',
        'skill_sha256':hashlib.sha256(skill.encode()).hexdigest(),
        'system_prompt':SYSTEM,'skill_text':skill,
    }
    (output / 'metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    all_records = []
    print('Saving batch to ' + str(output), flush=True)
    for case in cases:
        for repeat in range(1,args.repeats+1):
            messages = [{'role':'system','content':SYSTEM+'\n\nLoaded skill:\n'+skill}]
            answers, responses, calls = [], [], []
            error = None
            started = time.monotonic()
            for prompt in case['turns']:
                messages.append({'role':'user','content':prompt})
                body = {'model':args.model,'messages':messages,'temperature':args.temperature,
                        'max_tokens':args.max_tokens,'stream':False}
                if args.reasoning_effort != 'inherit':
                    body['reasoning_effort'] = args.reasoning_effort
                request = urllib.request.Request(args.base_url.rstrip('/')+'/chat/completions',
                    data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(request,timeout=240) as response:
                        raw = json.load(response)
                    choice = raw['choices'][0]
                    message = choice['message']
                    text = message.get('content') or ''
                    calls.extend(message.get('tool_calls') or [])
                    answers.append(text)
                    # Publish user-facing output and metrics, not hidden reasoning or local paths.
                    responses.append({'content':text,'finish_reason':choice.get('finish_reason'),
                                      'usage':raw.get('usage',{}),'tool_calls':message.get('tool_calls') or []})
                    messages.append({'role':'assistant','content':text})
                except (urllib.error.URLError,TimeoutError,KeyError,ValueError) as exc:
                    error = type(exc).__name__+': '+str(exc)
                    break
            checks = score(case,answers,calls)
            if error:
                checks['overall'] = False
            record = {'case_id':case['id'],'type':case['type'],'repeat':repeat,
                      'prompts':case['turns'],'responses':responses,'checks':checks,
                      'elapsed_seconds':round(time.monotonic()-started,3),'error':error}
            all_records.append(record)
            (output / (case['id']+'-'+str(repeat)+'.json')).write_text(json.dumps(record,indent=2),encoding='utf-8')
            print(json.dumps({'case':case['id'],'repeat':repeat,'checks':checks,'error':error}),flush=True)
    summary = {'total':len(all_records),'passes':sum(item['checks']['overall'] for item in all_records),'cases':{}}
    rows = ['| Case | Type | Decision | Arithmetic | Scope | Overall |', '|---|---|---|---|---|---|']
    for case in cases:
        records = [item for item in all_records if item['case_id'] == case['id']]
        counts = {}
        labels = []
        for name in ('decision','arithmetic','scope'):
            applicable = [item['checks'][name] for item in records if item['checks'][name] is not None]
            counts[name] = {'passes':sum(value is True for value in applicable),'runs':len(applicable)}
            labels.append(str(counts[name]['passes'])+'/'+str(len(applicable)) if applicable else 'N/A')
        passed = sum(item['checks']['overall'] for item in records)
        label = 'reliable' if passed == len(records) else 'always fails' if passed == 0 else 'inconsistent !'
        summary['cases'][case['id']] = {'type':case['type'],'checks':counts,'passes':passed,'runs':len(records),'reliability':label}
        rows.append('| '+' | '.join([case['id'],case['type'],*labels,label])+' |')
    (output / 'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    (output / 'results.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    metadata['status'] = 'complete'
    (output / 'metadata.json').write_text(json.dumps(metadata,indent=2),encoding='utf-8')
    print(json.dumps({'completed':summary['total'],'passes':summary['passes'],'batch':stamp}),flush=True)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        if ACTIVE_OUTPUT is not None:
            path = ACTIVE_OUTPUT / 'metadata.json'
            metadata = json.loads(path.read_text(encoding='utf-8'))
            metadata['status'] = 'interrupted'
            path.write_text(json.dumps(metadata,indent=2),encoding='utf-8')
        raise SystemExit(130)
