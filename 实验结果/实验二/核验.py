"""从仓库根目录或本目录运行 python3 核验.py，无需访问模型。"""
from pathlib import Path
import csv
import hashlib
import json
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODELS = ['deepseek-v4.1-flash-1017','qwen4-max']
APPS = ['Pi','claude-code','opencode']

def require(ok, context):
    if not ok:
        raise ValueError(context)

def table(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def read(path):
    return json.loads(path.read_bytes())

def check_fields(obj, row, fields):
    for k in fields.split():
        require(str(obj[k]) == row[k], (row['harness'],row['model'],row['id'],k))

def main():
    records = table(HERE/'逐题结果.csv')
    baseline = {(x['model'],x['id']):x for x in table(HERE.parent/'实验一/逐题结果.csv') if x['model'] in MODELS}
    tasks = {case:r['task_hash'] for (_,case),r in baseline.items()}
    require(len(tasks)==50 and len(baseline)==100, 'Pi scope')
    pending = {(m,h,c) for m in MODELS for h in APPS for c in tasks}
    counts = defaultdict(Counter)
    manifest = {x['trace']: x for x in table(HERE/'辅助材料/轨迹校验.csv')}
    require(len(manifest)==300, 'trace count')
    for r in records:
        m,h,c = r['model'],r['harness'],r['id']
        pending.remove((m,h,c))
        require(r['task_hash']==tasks[c] and r['score'] in ('0','1'), (m,h,c))
        if h=='Pi':
            if r['batch']=='repair-first-valid':
                require(m==MODELS[0] and c in ('M11','M19') and baseline[m,c]['state']=='environment_error',(m,c))
                check_fields(baseline[m,c],r,'id model task_hash input difficulty suite')
                base=read(ROOT/baseline[m,c]['outcome'])
                current=read(ROOT/r['outcome'])
                require(current['initial_request_hash']==base['initial_request_hash'],(m,c,'initial'))
                plan=read(ROOT/r['plan'])
                require(plan['plan_id']==r['plan_id']==current['plan_id'] and plan['models']==[m],(m,c))
                require(plan['tasks'][0]['task_hash']==r['task_hash'] and plan['tasks'][0]['id']==c,c)
            else:
                check_fields(baseline[m,c],r,' '.join(baseline[m,c].keys() & r.keys()))
        else:
            plan = read(ROOT/r['plan'])
            meta = read((ROOT/r['plan']).with_name('run.json'))
            require(not meta['simulation'] and meta['trace'] and plan['harness']['name']==h,(h,c))
            require(plan['plan_id']==meta['plan_id']==r['plan_id'] and plan['models']==[m],(h,c))
            require(any(t['id']==c and t['task_hash']==tasks[c] for t in plan['tasks']),c)
        preds = [json.loads(l) for l in (ROOT/r['predictions']).read_bytes().splitlines() if l.strip()]
        pred, = [v for v in preds if v['id']==c and v['model']==m]
        result = read(ROOT/r['outcome'])
        for obj in (pred,result):
            check_fields(obj,r,'model id task_hash state turns tools elapsed_ms')
        require(not pred['simulation'] and pred['simulated_requests']==0,(m,h,c))
        trace_raw = (ROOT/r['trace']).read_bytes()
        require(hashlib.sha256(trace_raw).hexdigest()==manifest[r['trace']]['trace_sha256'],(m,h,c))
        tr = json.loads(trace_raw)
        calls = tr['calls']
        require(calls and (ROOT/r['input']).is_file(),(m,h,c))
        if h=='Pi':
            require(tr['messages'] and tr['end'] and len(calls)==int(r['turns']),(m,h,c))
        else:
            check_fields(pred,r,'plan_id http_requests')
            require(tr['client']==h and result['plan_id']==r['plan_id'],(m,h,c))
            require(all(t['request']['model']==m and t['request']['messages'] for t in calls),(m,h,c))
            require(sum(len(t['http_status']) for t in calls)==int(r['http_requests']),(m,h,c))
            require(sum('output' in t for t in calls)==int(r['turns']),(m,h,c))
            require(len(calls)==int(r['turns']) or (r['state']=='deadline' and len(calls)==int(r['turns'])+1 and 'output' not in calls[-1]),(m,h,c))
        stat = counts[m,h]
        stat['total']+=1
        stat['passed']+=int(r['score'])
        if r['state']=='submitted':
            sha = hashlib.sha256((ROOT/r['answer']).read_bytes()).hexdigest()
            require(sha==r['artifact_sha256']==result['artifact']['sha256']==pred['artifact']['sha256'],(m,h,c))
            g = read(ROOT/r['grading'])
            if isinstance(g,list):
                g, = [v for v in g if v['id']==c and v['artifact_sha256']==sha and v['model']==m]
                require(g['plan_id']==r['plan_id'],(m,h,c))
                scores = (ROOT/r['grading']).with_name('scores.jsonl')
                score, = [s for s in map(json.loads,scores.read_bytes().splitlines()) if s['id']==c and s['model']==m]
                check_fields(score,r,'plan_id score')
            else:
                require(g['id']==c and str(g['score'])==r['score'] and g.get('workbook_sha256',g.get('artifact_sha256'))==sha,(m,h,c))
            stat['submitted']+=1
        else:
            require(not r['answer'] and r['score']=='0' and r['state'] in {'environment_error','deadline','turn_limit','context_limit','output_limit','invalid_artifact'},(m,h,c))
    require(not pending,pending)
    for k,v in sorted(counts.items()):
        print(*k,dict(v))

if __name__=='__main__':
    main()
