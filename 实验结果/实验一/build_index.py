"""从仓库中的封存记录重建实验一索引。运行 python3 build_index.py，使用 Python 3.9+。"""
import csv
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
BANK = REPO / 'benchmarks/assignment3-workbooks'
DS = 'deepseek-v4.1-flash-1017'
LOCAL = ['qwen3.8-max-0902', 'qwen3.8-flash', 'kimi-k3.1-pro']
TEAM = {'ds4-pro':'deepseek-v4-pro-0813', 'ds4': 'deepseek-v4.1-flash-1214', 'qwen': 'qwen4-max', 'qwen4-35b': 'qwen4-35b-a3b'}
MODELS = [DS, *LOCAL, *TEAM.values()]
SUITES = ['mb10-v4','ops10','audit10','maintenance10','v5-r1']
INFRA = {'provider_error','environment_error','api_error'}
rows = {}
tasks = {}

def read(path):
    return json.loads(path.read_bytes())

def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines() if line.strip()]

def path_of(path):
    return path.relative_to(REPO).as_posix() if path else ''

def check(condition, context):
    if not condition:
        raise ValueError(context)

def save_csv(name, records):
    with (ROOT/name).open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)

def add(p, score, folder, grading, prediction, artifact, run=None):
    model, case = p['model'], p['id']
    key = model, case
    suite, task = tasks[case]
    check(key not in rows and model in MODELS and task['difficulty']==p['difficulty'], key)
    check(not p['simulation'] and not p['simulated_requests'] and p['attempts_used']==1, key)
    check(p['http_requests'] or p['state'] in INFRA, key)
    outcome = read(folder/'outcome.json')
    for field in ('model','id','task_hash','state','turns','elapsed_ms','initial_request_hash'):
        check(outcome[field]==p[field], (key,field))
    if outcome['plan_id']!=p['plan_id']:
        check(model==DS and case in ('M12','M13','M14','M20'),key)
    trace = folder/'trace.json'
    check('calls' in read(trace), trace)
    submitted = p['state']=='submitted'
    check(submitted==bool(artifact) and (submitted or score==0), key)
    digest = ''
    if artifact:
        digest = sha256(artifact.read_bytes()).hexdigest()
        check(digest==p['artifact']['sha256']==outcome['artifact']['sha256'], key)
    if model!=DS:
        check(rows[DS,case]['task_hash']==p['task_hash'], key)
    check((BANK/suite/task['resources']['workbook']['xlsx']).is_file(),case)
    rows[key] = dict(model=model,id=case,suite=suite,difficulty=p['difficulty'],score=score,
        state=p['state'],infra=int(p['state'] in INFRA),submitted=int(submitted),
        **{k:p[k] for k in ('turns','tools','tools_failed','elapsed_ms','http_requests',
            'input_tokens','output_tokens','plan_id','task_hash')},
        outcome_plan_id=outcome['plan_id'],artifact_sha256=digest,trace=path_of(trace),outcome=path_of(folder/'outcome.json'),
        answer=path_of(artifact),grading=path_of(grading),predictions=path_of(prediction),
        plan=path_of(run/'plan.json') if run else '',input=path_of(BANK/suite/task['resources']['workbook']['xlsx']))

def first_repeat():
    for suite in SUITES:
        batch = REPO/'release-package'/suite.replace('mb10-v4','mb10')
        pred = batch/'records/repeat-1.predictions.jsonl'
        scores = {x['id']:x for x in lines(batch/'records/repeat-1.scores.jsonl')}
        for p in lines(pred):
            case = p['id']
            folder = batch/case/'repeat-1'
            result = read(folder/'result.json')
            check(result['repeat']==1 and result['state']==p['state'] and result['id']==case,case)
            score = scores.get(case)
            check(score and score.get('plan_id',p['plan_id'])==p['plan_id'],case)
            check(result['score']==(score['score'] if score else 0),case)
            add(p,result['score'],folder,folder/'result.json',pred,
                folder/result['workbook'] if result['delivered'] else None)

def collect(base, local=False):
    grades = {}
    pattern = 'runs/*/grade/grading-details.json' if local else '*/graded/grading-details.json'
    details = list(base.glob(pattern))
    if base.name == 'ds4-pro':
        details.append(base/'v5-r1/retest/graded/grading-details.json')
    for detail in details:
        scores = {(s['model'],s['id']):s for s in lines(detail.parent/'scores.jsonl')}
        for g in read(detail):
            key = g['model'],g['id']
            check(key not in grades and scores[key]['plan_id']==g['plan_id'],key)
            grades[key] = (scores[key]['score'],g,detail)
    pattern = 'runs/*/predictions.jsonl' if local else '*/live-*/predictions.jsonl'
    predictions = list(base.glob(pattern))
    if base.name == 'ds4-pro':
        retry, = (base/'v5-r1/retest').glob('live-*/predictions.jsonl')
        predictions.append(retry)
    for pred in sorted(predictions):
        run = pred.parent
        meta = read(run/'run.json')
        plan = read(run/'plan.json')
        check(not meta['simulation'] and meta['trace'], run)
        for p in lines(pred):
            case, model = p['id'], p['model']
            check(meta['plan_id']==p['plan_id']==plan['plan_id'],run)
            check(any(t['id']==case and t['task_hash']==p['task_hash'] for t in plan['tasks']),case)
            if (model, case) == ('deepseek-v4-pro-0813', 'SBD10'):
                if p['plan_id'] == '8aa8ba38baaeaf8ea21932c6e278630f4a24435a003f55fe1cf64282a0ecd50a':
                    check(p['state'] == 'provider_error', run)
                    continue
                check(pred == retry and p['state'] not in INFRA, run)
            if not local:
                batch = 'mb10' if case.startswith('MB4-') else tasks[case][0]
                summary = read(base/batch/'summary.json')['tasks'][case]
                check(all(p[k]==summary[k] for k in ['state','turns','tools','elapsed_ms']), (case, run))
            folder = run/p['attempt_dir']/'1'
            if p['state']=='submitted':
                score,g,detail = grades.pop((model,case))
                check(g['artifact_sha256']==p['artifact']['sha256'] and g['plan_id']==p['plan_id'],case)
                add(p,score,folder,detail,pred,run/p['artifact']['path'],run)
            else:
                score = 0
                add(p,score,folder,folder/'outcome.json',pred,None,run)
            if not local:
                check((summary['score'] or 0)==score and summary['infra']==(p['state'] in INFRA),case)
    check(not grades,list(grades))

for suite in SUITES:
    for task in lines(BANK/suite/'tasks.jsonl'):
        tasks[task['id']] = (suite,task)
check(len(tasks)==50,'benchmark')
first_repeat()
collect(ROOT/'百炼',True)
for name in TEAM:
    collect(ROOT/'协作归档'/name)
# 表格按封存文件匹配业务验收明细，原始采集文件只读。
for receipt in sorted((ROOT.parent/'交付验收').glob('实验1-*.json')):
    detail = read(receipt)
    item = rows[detail['model'], detail['id']]
    check(item['artifact_sha256'] == detail['artifact_sha256'] and
          item['grading'] == detail['original_grading'], receipt)
    check(detail['detail']['checked'] > 0, receipt)
    item['score'] = int(item['score'] and not detail['detail']['failure_count'])
    check(item['score'] == detail['score'], receipt)
    item['grading'] = path_of(receipt)
with (ROOT/'百炼/逐题结果.csv').open() as f:
    for x in csv.DictReader(f):
        row = rows[x['model'],x['id']]
        check(all(str(row[k])==x[k] for k in ('state','score','task_hash','plan_id','elapsed_ms')),x['id'])
check(len(rows)==len(MODELS)*50,'coverage')
save_csv('逐题结果.csv',[rows[m,c] for m in MODELS for c in sorted(tasks)])
for m in MODELS:
    group = [rows[m,c] for c in tasks]
    print(m,sum(r['score'] for r in group),Counter(r['state'] for r in group))

matrix = ['# 同题对照','', '点击任一结果进入该模型的逐题档案。✓ 通过，✗ 交卷未通过，限 触及预算，缺 未提交，环 环境故障，接 接口故障。','',
          '|题号|难度|'+'|'.join(f'[{m}](案例/{m}.md)' for m in MODELS)+'|',
          '|---|---|'+'---|'*len(MODELS)]
summary = ['|模型|建模|补全|审计|维护|决策|易|中|难|通过|通过率|交卷未通过|预算耗尽|未提交|环境故障|接口故障|',
           '|---|'+'---:|'*15]
for m in MODELS:
    group = [rows[m,c] for c in sorted(tasks)]
    passed = sum(r['score'] for r in group)
    states = Counter(r['state'] for r in group)
    counts = [sum(r['score'] for r in group if k in (r['suite'],r['difficulty']))
              for k in SUITES+['easy','medium','hard']]
    summary.append(f'|[{m}](案例/{m}.md)|'+'|'.join(map(str,counts))+
        f"|{passed}/50|{2*passed}%|{states['submitted']-passed}|{states['output_limit']+states['turn_limit']}|{states['no_submission']}|{states['environment_error']}|{states['provider_error']+states['api_error']}|")
    page = [f'# {m} · {passed}/50','', '[同题对照](../同题对照.md) · [总表](../README.md)','',
            '在评分文件中搜索题号。未交卷题链接到运行回执，历史批次链接到逐题结果。','',
            '|题号|难度|状态|得分|轮次|工具调用|证据|','|---|---|---|---:|---:|---:|---|']
    for r in group:
        links = ' · '.join(f"[{label}](../../../{url})" for label,k in
            [('输入','input'),('计划','plan'),('预测','predictions'),('轨迹','trace'),('回执','outcome'),
             ('答卷','answer'),('评分','grading')] if (url:=r[k]) and (k!='grading' or url!=r['outcome']))
        state = '接口故障' if r['state'] in {'provider_error','api_error'} else '环境故障' if r['infra'] else r['state']
        page.append(f"|<a id=\"{r['id']}\"></a>{r['id']}|{r['difficulty']}|{state}|{r['score']}|{r['turns']}|{r['tools']}|{links}|")
    (ROOT/'案例').mkdir(exist_ok=True)
    (ROOT/'案例'/f'{m}.md').write_text('\n'.join(page)+'\n')
for c,(suite,task) in tasks.items():
    cells = []
    for m in MODELS:
        r = rows[m,c]
        icon = '接' if r['state'] in {'provider_error','api_error'} else '环' if r['infra'] else '缺' if r['state']=='no_submission' else '限' if not r['submitted'] else '✓' if r['score'] else '✗'
        cells.append(f'[{icon}](案例/{m}.md#{c})')
    matrix.append(f"|[{c}](../../benchmarks/assignment3-workbooks/{suite}/tasks.jsonl)|{task['difficulty']}|"+'|'.join(cells)+'|')
(ROOT/'同题对照.md').write_text('\n'.join(matrix)+'\n')
doc = ROOT/'README.md'
before,_,after = doc.read_text().split('<!-- table -->')
check(len(doc.read_text().split('<!-- table -->'))==3,'table markers')
doc.write_text(before+'<!-- table -->\n'+'\n'.join(summary)+'\n<!-- table -->'+after)
