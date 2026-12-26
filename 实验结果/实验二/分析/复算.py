"""只读取已发布的正式成绩、评分、轨迹及草稿验收明细。默认逐字核对，--write 才更新本目录派生表。"""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from statistics import median

OUT = Path(__file__).resolve().parent
EXP = OUT.parent
ROOT = EXP.parents[1]
DRAFT = EXP / '辅助材料/六组未交卷草稿复评'
MODELS = {'deepseek-v4.1-flash-1017': 'DeepSeek V4.1 Flash 1017', 'qwen4-max': 'Qwen4 Max'}
APPS = {'Pi': 'Pi', 'claude-code': 'Claude Code', 'opencode': 'OpenCode'}
GROUPS = dict(zip(('mb10-v4','ops10','audit10','maintenance10','v5-r1'), ('建模','补全','审计','维护','决策')))
LIMITS = ('turn_limit','context_limit','deadline','output_limit','tool_limit')
DRAFT_FLAGS = {'无封存标记':'无标记','封存失败':'封存失败','有摘要，缺原件':'缺原件','已核验':'已核验'}


def read(file):
    return json.loads(file.read_bytes())


def table(file):
    with file.open(encoding='utf-8-sig', newline='') as fp:
        return list(csv.DictReader(fp))


def check(ok, key):
    if not ok:
        raise ValueError(key)


def export(filename, records, write):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    content = stream.getvalue().encode('utf-8-sig')
    if write:
        (OUT / filename).write_bytes(content)
    check((OUT / filename).read_bytes() == content, filename)


def evidence(row):
    details = read(ROOT / row['grading'])
    if isinstance(details, list):
        details, = [t for t in details if t['id'] == row['id'] and t['model'] == row['model']
                    and t['artifact_sha256'] == row['artifact_sha256']]
    detail = details.get('detail', details.get('grading_detail', details))
    if detail.get('rule'):
        return ' '.join([detail['rule'], detail.get('detail') or ','.join(detail.get('errors',[]))]).strip()
    failures = detail.get('checkpoints',{}).get('scenarios',{}).get('base',{}).get('failures',[])
    if not failures:
        failures = detail.get('worlds',{}).get('0',{}).get('failures',[])
    if failures:
        u = failures[0]
        cell = u.get('cell') or 'R{}C{}'.format(u['row'],u['column'])
        return '{}{}：期望 {}，实际 {}'.format(u.get('sheet','')+'!' if u.get('sheet') else '', cell, u['expected'], u['actual'])
    return '见原始评分文件'


def main(write=False):
    official = EXP / '逐题结果.csv'
    check(hashlib.sha256((EXP/'方法核对/采集逐题结果.csv').read_bytes()).hexdigest() == read(DRAFT/'核验依据.json')['official_table_sha256'], '草稿与正式表版本不符')
    groups = {}
    for source in table(official):
        model, app, case = source['model'], source['harness'], source['id']
        check(model in MODELS and app in APPS and (model,app,case) not in groups, (model,app,case))
        groups[model,app,case] = source
    ids = sorted({i for _,_,i in groups})
    check(len(ids)==50 and set(groups)==set(product(MODELS,APPS,ids)), '300 rows')
    check(all(len({groups[m,h,i]['task_hash'] for m,h in product(MODELS,APPS)})==1 for i in ids),'same task hashes')
    names = {v:k for k,v in MODELS.items()}
    clients = {v:k for k,v in APPS.items()}
    drafts = {}
    for x in table(DRAFT/'全部未交卷清单.csv'):
        k = names[x['模型']], clients[x['框架']], x['题号']
        row = groups[k]
        check(k not in drafts and row['submitted']=='0' and row['score']=='0', k)
        check((row['trace'],row['task_hash'],row['plan_id'])==(x['轨迹'],x['任务摘要'],x['计划摘要']), k)
        check((x['封存情况']=='已核验') == (x['草稿复评分'] in ('0','1')), k)
        if x['草稿复评分']:
            ev = read(DRAFT/x['评分依据'])
            check((ev['model'],ev['harness'],ev['id'])==k and ev['draft_sha256']==x['草稿摘要'], k)
            grade = ev['grading_detail']
            check(ev['diagnostic_only'] and int(grade.get('score',grade.get('passed')))==int(x['草稿复评分']), k)
        drafts[k] = x
    check(set(drafts)=={k for k,v in groups.items() if v['submitted']=='0'}, 'unsubmitted')
    def status(k):
        if k not in drafts:
            return '正式通过' if groups[k]['score']=='1' else '交卷未通过'
        info = drafts[k]
        if info['草稿复评分']:
            return '草稿通过' if info['草稿复评分']=='1' else '草稿未通过'
        return DRAFT_FLAGS[info['封存情况']]

    def flag(k):
        return int(status(k) in ('正式通过','草稿通过'))

    # 即使终止状态相同，工作簿也可能一份正确、另一份错误。单独保留两个字段。
    summary, by_suite, matrix, failures, index = [], [], [], [], []
    trimmed, sets = {}, []
    for m, title in MODELS.items():
        for h, name in APPS.items():
            keys = [(m,h,i) for i in ids]
            states = Counter(groups[k]['state'] for k in keys)
            result = Counter(status(k) for k in keys)
            accepted = result['正式通过']
            scored = accepted + result['交卷未通过']
            check(scored == states['submitted'] and sum(states.values())==50, (m,h))
            check(sum(states[x] for x in LIMITS)+states['invalid_artifact']+scored==50,states)
            first, multi, turns, tool_calls = [], 0, 0, 0
            for k in keys:
                row = groups[k]
                tr = read(ROOT/row['trace'])
                calls = tr['calls']
                trimmed[k] = bool(read(ROOT / row['outcome'])['dropped_groups'])
                check(trimmed[k] == any(call.get('dropped_groups') or call.get('dropped') for call in calls),k)
                first.append(calls[0]['usage']['prompt_tokens'])
                multi += any(len(t.get('output',{}).get('tool_calls',[]))>=2 for t in calls)
                turns += int(row['turns'])
                tool_calls += int(row['tools'])
            summary.append(dict(模型=title,框架=name,正式通过=accepted,交卷=scored,交卷未通过=result['交卷未通过'],
                         轮次耗尽=states['turn_limit'],上下文超限=states['context_limit'],整题超时=states['deadline'],
                         输出超限=states['output_limit'],交付物无效=states['invalid_artifact'],草稿通过=result['草稿通过'],
                         草稿未通过=result['草稿未通过'],有摘要缺件=result['缺原件'],封存失败=result['封存失败'],
                         无标记=result['无标记'],假设通过=accepted+result['草稿通过'],分母=len(keys),
                         首次请求输入token中位数=median(first),曾在同一回复调用多个工具的题数=multi,
                         总回复轮次=turns,总工具数=tool_calls))
            for code, label in GROUPS.items():
                suite = [k for k in keys if groups[m,'Pi',k[2]]['suite']==code]
                check(len(suite)==10, code)
                by_suite.append(dict(模型=title,框架=name,题型=label,题数=len(suite),
                    通过=sum(int(groups[k]['score']) for k in suite),
                    交卷后未通过=sum(status(k)=='交卷未通过' for k in suite),
                    未交卷=sum(k in drafts for k in suite),通过草稿=sum(status(k)=='草稿通过' for k in suite)))
        for a,b in combinations(APPS,2):
            paired = Counter()
            for case in ids:
                left, right = (m,a,case),(m,b,case)
                x,y=groups[left],groups[right]
                both = x['submitted']==y['submitted']=='1'
                if both:
                    sets.append(dict(模型=title, 题号=case, 甲=APPS[a], 乙=APPS[b],
                        甲通过=x['score'], 乙通过=y['score'], 甲有裁剪=int(trimmed[left]),
                        乙有裁剪=int(trimmed[right]), 双方均无历史裁剪=int(not trimmed[left] and not trimmed[right])))
                    if not trimmed[left] and not trimmed[right]:
                        paired['保留']+=1
                        paired['甲全历史']+=int(x['score'])
                        paired['乙全历史']+=int(y['score'])
                paired['同交']+=both
                paired['甲交卷']+=both and x['score']=='1'
                paired['乙交卷']+=both and y['score']=='1'
                paired['甲正式']+=int(x['score'])
                paired['乙正式']+=int(y['score'])
                paired['甲假设']+=flag(left)
                paired['乙假设']+=flag(right)
                if x['score']==y['score']:
                    continue
                winner,loser=(left,right) if x['score']=='1' else (right,left)
                r=groups[loser]
                side='甲' if winner==left else '乙'
                paired[side+'单过']+=1
                paired[side+'单过且均交']+=both
                paired[side+'单过且草稿过']+=status(loser)=='草稿通过'
                bucket=r['state']
                if a=='Pi' and winner==left and both:
                    meta=read(ROOT/r['outcome'])
                    plan=read(ROOT/r['plan'])
                    cap=next(t['budget'] for t in plan['tasks'] if t['id']==case)
                    trace=read(ROOT/r['trace'])['calls']
                    check(meta['state']=='submitted' and not meta['reason'] and trace[-1]['finish']=='stop' and not trace[-1]['output'].get('tool_calls'),loser)
                    check(meta['turns']<cap['turns'] and meta['elapsed_ms']<cap['seconds']*1000 and meta['tools']<cap['tools'] and max(req.get('task_context_bytes',req['context_bytes']) for req in trace)<=cap['context_bytes'] and meta['input_bytes']<=cap['input_bytes'] and meta['output_tokens']<cap['output_total'],loser)
                    failures.append(dict(模型=title,题号=case,框架=APPS[b],最后回复=trace[-1]['finish'],轮数=meta['turns'],轮次上限=cap['turns'],
                       时间毫秒=meta['elapsed_ms'],限时秒=cap['seconds'],工具数=meta['tools'],工具上限=cap['tools'],工具报错=meta['tools_failed'],
                       窗口计入峰值字节=max(req.get('task_context_bytes',req['context_bytes'])for req in trace),请求峰值字节=max(t['context_bytes']for t in trace),累计请求字节=sum(t['context_bytes']for t in trace),窗口字节=cap['context_bytes'],累计计入字节=meta['input_bytes'],累计输入限额=cap['input_bytes'],
                       累计输出token=meta['output_tokens'],输出总限额=cap['output_total'],删除历史组数=meta['dropped_groups'],
                       首项错误=evidence(r),答卷=r['answer'],评分=r['grading'],轨迹=r['trace'],回执=r['outcome'],计划=r['plan'],Pi答卷=x['answer']))
                if a=='Pi' or b=='Pi':
                    index.append(dict(模型=title,题号=case,框架=APPS[b],通过方=APPS[winner[1]],未过方=APPS[loser[1]],未过方终止=bucket,未过方验收=status(loser),Pi正式=x['score'],对方正式=y['score'],Pi假设=flag(left),对方假设=flag(right),Pi轨迹=x['trace'],对方轨迹=y['trace'],未过方评分=r['grading'] or drafts[loser]['评分依据']))
            for side in '甲乙':
                paired[side+'未交卷差异']=paired[side+'单过']-paired[side+'单过且均交']
            bothdiff=paired['甲单过且均交']-paired['乙单过且均交']
            otherdiff=paired['甲未交卷差异']-paired['乙未交卷差异']
            gap=paired['甲正式']-paired['乙正式']
            check(bothdiff+otherdiff==gap==paired['甲单过']-paired['乙单过'],(m,a,b))
            hgap=paired['甲假设']-paired['乙假设']
            check(hgap==gap-paired['甲单过且草稿过']+paired['乙单过且草稿过']+sum(flag((m,a,c))-flag((m,b,c)) for c in ids if groups[m,a,c]['score']==groups[m,b,c]['score']=='0'),(m,a,b))
            matrix.append(dict(模型=title,甲=APPS[a],乙=APPS[b],甲正式=paired['甲正式'],乙正式=paired['乙正式'],正式净差=gap,
               甲单独通过=paired['甲单过'],乙单独通过=paired['乙单过'],共同交卷题数=paired['同交'],其中甲通过=paired['甲交卷'],其中乙通过=paired['乙交卷'],
               双方交卷的净差=bothdiff,仅一方交卷的净差=otherdiff,甲独过且乙草稿通过=paired['甲单过且草稿过'],乙独过且甲草稿通过=paired['乙单过且草稿过'],
               甲假设=paired['甲假设'],乙假设=paired['乙假设'],假设净差=hgap,共同交卷且未裁剪=paired['保留'],未裁剪子集甲通过=paired['甲全历史'],未裁剪子集乙通过=paired['乙全历史']))
    for name, records in [('六组交卷与预算',summary),('分题型',by_suite),('配对分差',matrix),('共同交卷逐题核对',sets),('相对Pi的全部异分题',index),('正常交卷失分证据',failures)]:
        export(name+'.csv',records,write)
    print('核对完成：300 条正式结果，%d 条未交卷，%d 个相对 Pi 的异分组合，%d 份正常交卷失分证据。'%(len(drafts),len(index),len(failures)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='仅重建本目录派生 CSV，不修改正式成绩')
    main(parser.parse_args().write)
