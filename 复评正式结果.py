"""逐一复算封存文件。题目和工作簿是评分的唯一输入，原分数仅用于复算后的比对。"""
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
import argparse, csv, hashlib, json, runpy, traceback

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / '实验结果'
BANK = ROOT / 'benchmarks/assignment3-workbooks'
CLI = runpy.run_path(str(BANK / 'score.py'))
TASKS = CLI['published_tasks']()


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def collect_live():
    out = []
    for num, folder in enumerate(['实验一','实验二','实验三'], 1):
        for r in read(RESULTS/folder/'逐题结果.csv'):
            if num == 2 and r['harness']=='Pi':
                continue
            case = r['id']
            released = int(r['score'])
            sha = ''
            if int(r['submitted']):
                p = ROOT / r['answer']
                checksum = r.get('artifact_sha256') if num != 3 else json.loads((ROOT/r['grading']).read_bytes())['workbook_sha256']
                sha = hashlib.sha256(p.read_bytes()).hexdigest()
                if not checksum or sha != checksum:
                    raise ValueError(f'答卷不匹配 {p}')
            elif r['answer'] or released:
                raise ValueError(f'未提交记录异常 {r}')
            out.append(dict(exp=num,model=r['model'],harness=r.get('harness','Pi'),id=case,
                            repeat=int(r.get('repeat',1)),submitted=int(r['submitted']),
                            answer=r['answer'],artifact=sha,state=r['state'],expected=released))
    return out


def collect():
    # The standalone archive stores only the grading inputs and a compact index.
    index = ROOT / '封存答卷' / '清单.csv'
    if index.is_file():
        out = read(index)
        for r in out:
            for key in ('exp', 'repeat', 'submitted', 'expected'):
                r[key] = int(r[key])
            if r['submitted']:
                path = ROOT / r['answer']
                if hashlib.sha256(path.read_bytes()).hexdigest() != r['artifact']:
                    raise ValueError(f'答卷不匹配 {path}')
            elif r['answer'] or r['expected']:
                raise ValueError('未提交记录异常')
    else:
        out = collect_live()
    keys = {(r['exp'], r['harness'], r['model'], r['id'],r['repeat']) for r in out}
    if len(keys)!=len(out) or Counter(r['exp'] for r in out)!={1:400,2:200,3:500}:
        raise ValueError('数据覆盖异常')
    return out


def evaluate(suite, files, image, out, tag):
    from scoring.workbook import sha
    by_case = {c: ROOT / name for c,(name,digest) in files.items()}
    for c,p in by_case.items():
        if sha(p) != files[c][1]:
            raise ValueError('答卷不匹配')
    results = CLI['GRADERS'][suite](by_case, {i:TASKS[i][1] for i in by_case}, image, out/f'{tag}.log')
    if results.keys()!=by_case.keys():
        raise ValueError('评分返回不完整')
    for case,d in results.items():
        if sha(by_case[case])!=files[case][1]:
            raise ValueError('原件变化')
        p = out / (case+'-'+files[case][1]+'.json')
        p.with_suffix('.tmp').write_text(json.dumps(d,ensure_ascii=False,default=str))
        p.with_suffix('.tmp').replace(p)
    return len(results)


def score(p):
    d=json.loads(p.read_text())
    return int(d['score'] if 'score' in d else d['passed'])



def summarize(table, out):
    """Derive each stratum and agreement count directly from the scores just returned."""
    groups = defaultdict(list)
    for r in table:
        groups[r['exp'], r['model'], r['harness']].append(r)
    summary = []
    for (number, model, harness), rows in sorted(groups.items()):
        for part in ('总体', 'mb10-v4', 'ops10', 'audit10', 'maintenance10', 'v5-r1', 'easy', 'medium', 'hard'):
            group = []
            for r in rows:
                suite, (task, _) = TASKS[r['id']]
                suite = 'mb10-v4' if suite.startswith('mb10-') else suite
                if part in ('总体', suite, task['difficulty']):
                    group.append(r)
            counts = Counter()
            for r in group:
                counts[r['id']] += r['rescore']
            if len(counts)*(5 if number == 3 else 1) != len(group):
                raise ValueError(f'题目或运行次数不完整 {number} {model} {part}')
            summary.append(dict(实验=number, 模型=model, 框架=harness, 分组=part, 任务数=len(counts),
                                运行次数=len(group), 提交=sum(r['submitted'] for r in group), 通过=sum(counts.values()),
                                环境故障=sum(r['state']=='environment_error' for r in group),
                                至少一次通过=sum(v>0 for v in counts.values()) if number==3 else '',
                                五次均通过=sum(v==5 for v in counts.values()) if number==3 else '',
                                同题两两分歧=sum(v*(5-v) for v in counts.values()) if number==3 else ''))
    groupfile = out / '复评分组结果.csv'
    with groupfile.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, summary[0].keys(), lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
    baseline = ROOT / '封存答卷' / '报告分组结果.csv'
    if not baseline.is_file():
        baseline = RESULTS / '交付验收' / '报告分组结果.csv'
    if read(groupfile) != read(baseline):
        raise ValueError('复评分组与正式结果有差异，请核对全量.csv 和复评分组结果.csv')
    print('分组核对通过', len(summary))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--work',type=Path,required=True,help='独立的本次复核目录')
    parser.add_argument('--jobs',type=int,default=2)
    parser.add_argument('--suite',nargs='+',choices=sorted(CLI['GRADERS']))
    parser.add_argument('--task', nargs='+', choices=sorted(TASKS), help='按题号复算全部模型和运行')
    parser.add_argument('--check-only',action='store_true',help='从同一轮复算输出汇总，不启动容器')
    args=parser.parse_args()
    from workflow_harness import image_id
    image=None if args.check_only else image_id()
    records=collect()
    suites=set(args.suite or CLI['GRADERS'])
    out=args.work.resolve()
    out.mkdir(exist_ok=True,parents=True)
    selected=[r for r in records if TASKS[r['id']][0] in suites
              and (not args.task or r['id'] in args.task)]
    if not selected or args.jobs < 1:
        parser.error('请核对题号、题组与并发数')
    batches=defaultdict(dict)
    for r in selected:
        if r['submitted']:
            batches[TASKS[r['id']][0]][r['id'],r['artifact']]=r['answer']
    def filepath(r):
        return out/(r['id']+'-'+r['artifact']+'.json')
    if not args.check_only:
        joblist=[]
        for suite,group in batches.items():
            grouped=defaultdict(list)
            for (case,sha),name in group.items():
                grouped[case].append((name,sha))
            for i in range(max(map(len,grouped.values()))):
                files={k:rows[i]for k,rows in grouped.items()if i<len(rows)}
                step=1 if suite.startswith('mb10') else (3 if suite=='maintenance10' else 10)
                for j in range(0,len(files),step):
                    pack=dict(list(files.items())[j:j+step])
                    joblist.append((suite,pack,image,out,f'{suite}-{i:03}-{j}'))
        print('files', {k:len(v) for k,v in batches.items()}, 'batches',len(joblist),flush=True)
        errors=[]
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures={pool.submit(evaluate,*payload):payload[-1] for payload in joblist}
            for job in as_completed(futures):
                try:
                    print(futures[job],job.result(),flush=True)
                except Exception:
                    errors.append(futures[job])
                    traceback.print_exc()
        if errors:
            raise RuntimeError(errors)
    table=[]
    for r in selected:
        got=score(filepath(r)) if r['submitted'] else 0
        table.append({**r,'rescore':got,'match':got==r['expected']})
    name='-'.join(sorted(suites)) if args.suite else '全量'
    if args.task:
        name += '-' + '-'.join(sorted(args.task))
    with (out/f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,table[0].keys());w.writeheader();w.writerows(table)
    mismatch=[r for r in table if not r['match']]
    print('TOTAL',len(table),'submitted',sum(r['submitted']for r in table),'mismatch',len(mismatch),'scores',Counter(r['exp'] for r in table if r['rescore']))
    for r in mismatch:print(r['exp'],r['model'],r['id'],r['repeat'],r['expected'],r['rescore'])
    if mismatch:raise SystemExit(2)
    if not args.suite and not args.task:
        summarize(table, out)


if __name__=='__main__':
    main()
