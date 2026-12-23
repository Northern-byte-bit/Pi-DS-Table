#!/usr/bin/env python3
"""Grade sealed Ops10, V5-R1, Maintenance10, Audit10 and MB10 workbook submissions without a model API."""

import argparse
import base64
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

BENCHMARK = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCHMARK.parents[1]))
sys.path.insert(0, str(BENCHMARK))

import protocol as p
from deliverables import normalize
from reporting import summarize
from workflow_harness import GRADING_ENGINE, image_platform, inputs, verify

from scoring import maintenance, mb10, ops10, v5_r1
from audit10 import grader as audit10_grader

# Suite name -> public task manifest (MB10 is frozen in two A/B batch manifests).
SUITE_TASKS = {
    'ops10': 'ops10/tasks.jsonl',
    'v5-r1': 'v5-r1/tasks.jsonl',
    'maintenance10': 'maintenance10/tasks.jsonl',
    'audit10': 'audit10/tasks.jsonl',
    'mb10-a': 'mb10-v4/tasks-A.jsonl',
    'mb10-b': 'mb10-v4/tasks-B.jsonl',
}

GRADERS = {'ops10': ops10.grade, 'v5-r1': v5_r1.grade, 'maintenance10': maintenance.grade,
           'audit10': audit10_grader.grade, 'mb10-a': mb10.grade, 'mb10-b': mb10.grade}


def published_tasks():
    tasks = {}
    for suite, rel in SUITE_TASKS.items():
        for task, assets in inputs(BENCHMARK / rel):
            case = task['id']
            p.require(case not in tasks, f'题库中有重复题号 {case}')
            tasks[case] = (suite, (task, assets))
    return tasks


def match_plan(plan, tasks):
    for entry in plan['tasks']:
        case = entry['id']
        p.require(case in tasks, f'{case} 不属于本版公开题库')
        _, (task, assets) = tasks[case]
        frozen = entry['assets']
        p.require(set(frozen) == set(assets), f'{case} 的冻结附件名不一致')
        for key, raw in assets.items():
            p.require(frozen[key]['sha256'] == p.sha(raw) and
                      base64.b64decode(frozen[key]['data'], validate=True) == raw,
                      f'{case} 的冻结附件内容不一致 {key}')
        spec = normalize(task['deliverable'])
        resources = dict(task['resources'])
        if spec['name'] != 'output.xlsx':
            resources['deliveryName'] = spec['name']
        p.require(entry['task'] == {'id': case, 'prompt': task['prompt'], 'resources': resources}
                  and entry['deliverable'] == spec and entry['difficulty'] == task['difficulty']
                  and entry.get('capability') == task.get('capability'),
                  f'{case} 的题面或交付契约不一致')


def grade_run(run, out):
    run, out = run.resolve(), out.resolve()
    plan = verify(p.read(run / 'plan.json'), code=False)
    meta = p.read(run / 'run.json')
    p.require(plan.get('grading_engine') == GRADING_ENGINE, '该运行未冻结本版复算协议')
    p.require(meta['plan_id'] == plan['plan_id'] and meta['simulation'] is False,
              '需要与冻结计划匹配的真实运行')
    tasks = published_tasks()
    match_plan(plan, tasks)
    rows = p.jsonl(run / 'predictions.jsonl')
    summarize(plan, rows)
    entries = {entry['id']: entry for entry in plan['tasks']}
    for row in rows:
        p.require(row.get('simulation') is False and row.get('task_hash') == entries[row['id']]['task_hash'],
                  f"{row['id']} 的运行记录或题目摘要不一致")
    image = plan['workbook_image']
    p.require(isinstance(image, str) and re.fullmatch(r'sha256:[a-f0-9]{64}', image),
              '冻结计划须包含完整的镜像摘要')
    p.require(image_platform(image) == plan['workbook_platform'], '镜像架构与冻结计划不一致')
    out.mkdir(parents=True, exist_ok=False)

    with TemporaryDirectory(prefix='pids-score-sealed-', dir='/tmp') as temp:
        groups = defaultdict(dict)
        for row in rows:
            if row['state'] != 'submitted':
                continue
            case, model = row['id'], row['model']
            suite, _ = tasks[case]
            artifact = row['artifact']
            path = (run / artifact['path']).resolve()
            p.require(path.is_relative_to(run) and path.is_file(), f'{case} 的封存答卷缺失或越界')
            raw = path.read_bytes()
            p.require(p.sha(raw) == artifact['sha256'], f'{case} 的封存答卷摘要不符')
            sealed = Path(temp) / (p.digest([model, case]) + '.xlsx')
            sealed.write_bytes(raw)
            groups[model, suite][case] = sealed

        results = {}
        for (model, suite), answers in groups.items():
            log = out / f'{suite}-{p.digest(model)[:12]}-recalc.log'
            graded = GRADERS[suite](answers, {case: tasks[case][1] for case in answers}, image, log)
            p.require(graded.keys() == answers.keys(), f'{suite} 返回的评分题号不完整')
            results.update({(model, case): detail for case, detail in graded.items()})

    scores, details = [], []
    for row in rows:
        case, model = row['id'], row['model']
        if (model, case) not in results:
            continue
        detail = results[model, case]
        score = detail.get('score')
        if score is None:
            score = int(detail['passed'])
        identity = {'id': case, 'model': model, 'plan_id': plan['plan_id']}
        scores.append({**identity, 'score': score})
        details.append({**identity, 'suite': tasks[case][0], 'artifact_sha256': row['artifact']['sha256'],
                        'detail': detail})
    summary = summarize(plan, rows, scores)
    summary.update(plan_id=plan['plan_id'], protocol_id=plan['protocol_id'],
                   grading_engine=GRADING_ENGINE, workbook_image=image)
    p.write(out / 'grading-details.json', details)
    p.write(out / 'graded-summary.json', summary)
    with (out / 'scores.jsonl').open('x', encoding='utf-8') as file:
        for score in scores:
            file.write(json.dumps(score, ensure_ascii=False) + '\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True, help='包含 plan.json 与封存答卷的运行目录')
    parser.add_argument('--out', type=Path, required=True, help='新建离线评分目录')
    args = parser.parse_args()
    try:
        summary = grade_run(args.run, args.out)
    except (ValueError, KeyError, OSError, RuntimeError) as error:
        parser.exit(2, f'评分未完成：{error}\n')
    print(f"评分状态 {summary['status']}，输出 {args.out}")
    return 0 if summary['complete'] else 2


if __name__ == '__main__':
    sys.exit(main())
