"""从正式结果表复算表 1 至 3。默认检查，--write 导出汇总，均不调用模型。"""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

BASE = Path(__file__).resolve().parent
REPO = BASE.parent
CHECK = BASE / "交付验收"


def read_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def require(ok, context):
    if not ok:
        raise ValueError(context)


def read(p):
    return json.loads(p.read_bytes())


def export(rows, write):
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data = out.getvalue().encode("utf-8-sig")
    p = CHECK / "报告分组结果.csv"
    if write:
        p.write_bytes(data)
    require(data == p.read_bytes(), p)


def main(write=False):
    one = read_csv(BASE / "实验一/逐题结果.csv")
    two = [r for r in read_csv(BASE / "实验二/逐题结果.csv") if r['harness'] != 'Pi']
    three = read_csv(BASE / "实验三/逐题结果.csv")
    require([len(one), len(two), len(three)] == [400, 200, 500], "实验范围")
    ids = {r["id"]: (r["suite"], r["difficulty"]) for r in one}
    require(len(ids) == 50, "任务数")
    validation = read(CHECK / '业务检查.json')
    by_book = {(c['id'], c['artifact_sha256']): c for c in validation['checks']}
    require(len(by_book) == len(validation['checks']), "重复的验收凭据")
    seen = set()
    first = {}
    summary = []
    for exp, records, n in [(1, one, 1), (2, two, 1), (3, three, 5)]:
        groups = defaultdict(list)
        for r in records:
            m, k, h = r['model'], r['id'], r.get('harness', 'Pi')
            groups[m, h].append(r)
            require(k in ids and r['difficulty'] == ids[k][1], (m, k, h))
            score = int(r['score'])
            require(score in (0, 1) and score <= int(r['submitted']), (m, k, h))
            if exp == 3:
                g = read(REPO / r['grading'])
                require((g['id'], g['repeat'], g['score'], g['delivered'], g['state']) ==
                        (k, int(r['repeat']), score, bool(int(r['submitted'])), r['state']), r['grading'])
                sha = g.get('workbook_sha256')
            else:
                sha = r['artifact_sha256']
            if r['answer']:
                require(hashlib.sha256((REPO / r['answer']).read_bytes()).hexdigest() == sha, r['answer'])
                if (k, sha) in by_book:
                    c = by_book[k, sha]
                    seen.add((k, sha))
                    require(c['checked'] > 0 and int(c['failed'] == 0) == score, r['answer'])
                    if c['failed']:
                        gr = read(REPO / r['grading'])
                        detail = gr['grading_detail']['business_check'] if exp == 3 else gr['detail']
                        require(detail['input'] == validation['conditions'][k] and
                                detail['failure_count'] == c['failed'] and
                                detail['failures'][:3] == c['examples'], r['grading'])
                elif k in validation['conditions']:
                    require(not score, r['answer'])
            if exp == 1:
                first[m, k] = score, sha or ''
            if exp == 3 and int(r['repeat']) == 1:
                require(first[m, k] == (score, sha or ''), (m, k, '首次运行'))
        require(len(groups) == {1: 8, 2: 4, 3: 2}[exp], exp)
        for (model, harness), group in sorted(groups.items()):
            require(len(group) == 50 * n and len({(r['id'], r.get('repeat')) for r in group}) == len(group), model)
            for part in ('总体','mb10-v4','ops10','audit10','maintenance10','v5-r1','easy','medium','hard'):
                rows = [r for r in group if part == '总体' or part in ids[r['id']]]
                successes = Counter()
                for r in rows:
                    successes[r['id']] += int(r['score'])
                require(len(rows) == n * len(successes) > 0, (model, part))
                summary.append(dict(实验=exp,模型=model,框架=harness,分组=part,任务数=len(successes),
                                    运行次数=len(rows),提交=sum(int(r['submitted']) for r in rows),
                                    通过=sum(successes.values()),环境故障=sum(r['state']=='environment_error' for r in rows),
                                    至少一次通过=sum(v>0 for v in successes.values()) if n==5 else '',
                                    五次均通过=sum(v==5 for v in successes.values()) if n==5 else '',
                                    同题两两分歧=sum(v*(n-v) for v in successes.values()) if n==5 else ''))
        print('实验', exp, '通过', sum(int(r['score']) for r in records), '/',len(records))
    require(seen == set(by_book), '缺少对应答卷')
    pairs = read_csv(BASE/'实验二/正式结果/配对统计.csv')
    scores = {(r['model'],r['harness'],r['id']):r['score'] for r in two}
    for r in pairs:
        if r['A']=='Pi' or r['B']=='Pi':
            continue
        counts = Counter(scores[r['model'],r['A'],k]+scores[r['model'],r['B'],k] for k in ids)
        require([counts[k] for k in ('11','10','01','00')]==
                [int(r[k]) for k in ('both_pass','A_only','B_only','neither')], r)
    export(summary,write)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    main(parser.parse_args().write)
