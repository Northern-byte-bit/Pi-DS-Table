"""在本地核对正式表、前序轨迹和修正后逐轮计量。"""
from pathlib import Path
import hashlib,csv,json
E=Path(__file__).resolve().parents[2]
ROOT=E.parents[1]
D=Path(__file__).resolve().parent
def rows(f):
 with f.open(encoding='utf-8-sig') as stream:
  items=list(csv.DictReader(stream))
  indexed={(x['model'],x['harness'],x['id']):x for x in items}
  assert len(indexed)==len(items)
  return indexed
def read(f):return json.loads(f.read_bytes())
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def compute(x,credit,net_policy):
 plan=read(ROOT/x['plan'])
 task=next(t for t in plan['tasks']if t['id']==x['id'])
 b=task['budget']
 calls=read(ROOT/x['trace'])['calls']
 amount=raw=first=0
 for i,a in enumerate(calls,1):
  packet=a['request']
  actual=len(pack(dict(messages=packet['messages'],tools=packet['tools'])))
  assert actual==a['context_bytes'] and credit==a['native_overhead_bytes']
  assert 0<actual-credit==a['task_context_bytes']<=b['context_bytes']
  if a['dropped_groups'] and amount+credit+b['context_bytes']>b['input_bytes'] and not first:first=i
  raw+=actual
  amount+=actual-credit if net_policy else actual
  assert amount<=b['input_bytes']
 assert amount==read(ROOT/x['outcome'])['input_bytes']
 if x['state']=='context_limit' and amount+credit+b['context_bytes']>b['input_bytes']and not first:first=len(calls)+1
 return first,raw,raw-credit*len(calls),b['input_bytes']
def check(ok,cause):
 if not ok: raise ValueError(cause)
def prompt(job):
    features=job['resources']
    books='、'.join('/input/'+name for name in features['workbookFiles'])
    extra=('\n\n只读资料：'+books+'。保留所有原始工作表及题面要求保护的内容。'
           '需要联动的结果应通过可重算公式连接。可自行选择本框架提供的工具和处理工作簿的程序。'
           '当前可写工作目录为 /work。检查最终工作簿后保存为 /work/output.xlsx，再结束任务。')
    if 'writeRanges' in features:
        extra+='\n允许修改的工作表及范围：'+json.dumps(features['writeRanges'],ensure_ascii=False)+'。'
    return job['prompt']+extra


def fixed_content(packet, public):
    first=packet['messages'][:2]
    check([x['role']for x in first]==['system','user'], '固定信封')
    check(first[1]['content'].endswith(public) and first[1]['content'].count(public)==1,'任务边界')
    before=pack({'messages':first,'tools':packet['tools']})
    task=pack({'messages':[dict(role='user',content=public)]})
    return len(before)-len(task), hashlib.sha256(before).hexdigest()


def keyrow(x):return (x['model'],x['harness'],x['id'])
def audit():
 orig=rows(D/'前序逐题结果.csv')
 live=rows(D/'补齐前逐题结果.csv')
 official=rows(D.parent/'采集逐题结果.csv')
 extra=rows(D/'窗口补齐.csv')
 interrupted=rows(D.parent/'窗口未取得有效结果.csv')
 progress=rows(D/'补测进度.csv')
 scope=rows(D/'累计核对.csv')
 assert len(scope)==72 and len(orig)==len(live)==300 and live.keys()==orig.keys()
 fixed={(r['model'],r['harness'],r['id']):r['static_bytes'] for r in read(D/'scope.json')['records']}
 assert scope.keys()|extra.keys()==fixed.keys()and scope.keys().isdisjoint(extra)
 assert len(extra)==8 and set(interrupted)==set(extra) and len(progress)==24
 checked=0
 for k,x in orig.items():
  if x['harness']=='Pi':continue
  checked+=1
  if k in scope:continue
  plan=read(ROOT/x['plan'])
  b=next(t['budget'] for t in plan['tasks'] if t['id']==x['id'])
  calls=read(ROOT/x['trace'])['calls']
  assert b['turns']*b['context_bytes']<=b['input_bytes']
  assert len(calls)<=b['turns']
  consumed=0
  for a in calls:
   assert consumed+b['context_bytes']<=b['input_bytes'] and a['context_bytes']<=b['context_bytes']
   consumed+=a['context_bytes']
  assert consumed==read(ROOT/x['outcome'])['input_bytes']
 assert checked==200
 original=rows(D.parent/'原始逐题结果.csv')
 index=rows(D/'窗口来源.csv')
 assert len(index)==len(fixed)==80 and index.keys()==fixed.keys()
 assert {k for k,z in orig.items() if z!=original[k]}==set(scope)
 assert {k for k,v in live.items() if v!=orig[k]}=={k for k,t in progress.items()if t['status']=='graded'}
 for fk,ov in fixed.items():
  assert index[fk]['trace']==official[fk]['trace'] and index[fk]['task_hash']==official[fk]['task_hash'] and index[fk]['plan_id']==official[fk]['plan_id'] and index[fk]['effective']==official[fk]['batch']
  if fk in scope:
   assert orig[fk]['batch']=='native-window-v1'
   assert read(ROOT/orig[fk]['plan'])['harness']['adapter_sha256']==read(D.parent/'scope.json')['adapter']
 for file,expected in read(D/'scope.json')['adapter'].items():assert digest(D/'adapter'/file)==expected
 for k,x in live.items():
  b=orig[k]
  if k not in scope:
   assert x==b
   continue
  r=scope[k]
  assert digest(ROOT/b['trace'])==r['sha256'] and x['task_hash']==b['task_hash']
  hit,gross,net,limit=compute(b,fixed[k],False)
  assert (hit,gross,net,limit)==tuple(int(r[n])for n in ['first_total','gross_bytes','net_bytes','cap_bytes'])
  assert bool(hit)==bool(int(r['selected']))
  if hit:
   if progress[k]["status"]!="graded":
    assert x==b and r["current_state"]==b["state"] and r["current_score"]==b["score"]
    continue
   assert x['batch']=='native-total-v2' and x['plan_id']!=b['plan_id']
   assert read(ROOT/x['plan'])['harness']['adapter_sha256']==read(D/'scope.json')['adapter']
   assert (x['score'],x['state'])==(r['current_score'],r['current_state'])
   assert progress[k]['current_plan_id']==x['plan_id'] and progress[k]['new_trace']==x['trace']
   assert progress[k]['previous_trace']==b['trace'] and progress[k]['previous_score']==b['score']
   p0,p1=[read(ROOT/v['plan'])for v in (b,x)]
   assert p0['protocol']['shared']==p1['protocol']['shared'] and p0['workbook_image']==p1['workbook_image']
   assert next(t for t in p0['tasks']if t['id']==x['id'])==next(t for t in p1['tasks']if t['id']==x['id'])
   receipt=read(ROOT/x['outcome'])
   assert receipt['state']==x['state'] and receipt['plan_id']==x['plan_id']
   pred,=[json.loads(line)for line in (ROOT/x['predictions']).read_text().splitlines()if line.strip()]
   assert pred['attempts_used']==1 and pred['first_valid_attempt']==(1 if x['state']=='submitted'else None) and not pred['simulation'] and pred['plan_id']==x['plan_id']
   compute(x,fixed[k],True)
  else:assert x==b
 assert set(progress)=={k for k,x in scope.items() if int(x['selected'])}
 assert set(official)==set(live) and {k for k,x in live.items()if x!=official[k]}==set(extra)
 assert len(read(D/'scope.json')['records'])==80
 for k,row in extra.items():
  old,new=live[k],official[k]
  assert old==orig[k] and keyrow(new)==k and new['batch']=='native-net8'
  assert old['task_hash']==row['task_hash']==new['task_hash']==interrupted[k]['task_hash']
  assert old['trace']==row['previous_trace']==interrupted[k]['formal_trace'] and digest(ROOT/old['trace'])==row['previous_sha256']
  assert new['trace']==row['new_trace'] and digest(ROOT/new['trace'])==row['new_sha256']
  assert (old['state'],old['score'],old['plan_id'])==(row['previous_state'],row['previous_score'],row['previous_plan'])
  assert (new['state'],new['score'],new['plan_id'])==(row['new_state'],row['new_score'],row['new_plan'])
  earlier,latest=[read(ROOT/v['plan'])for v in (old,new)]
  assert earlier['protocol']['shared']==latest['protocol']['shared'] and earlier['workbook_image']==latest['workbook_image']
  assert latest['harness']['adapter_sha256']==read(D/'scope.json')['adapter']
  assert latest['harness']['context_policy']==read(D/'scope.json')['policy']
  task=next(t for t in latest['tasks']if t['id']==new['id'])
  assert task==next(t for t in earlier['tasks']if t['id']==old['id'])
  p,=[json.loads(line)for line in (ROOT/new['predictions']).read_text().splitlines()if line.strip()]
  assert not p['simulation'] and p['attempts_used']==int(row['first_attempt'])==1
  assert p['state']==new['state'] and p['first_valid_attempt']==(1 if new['state']=='submitted'else None)
  assert p['plan_id']==new['plan_id'] and p['task_hash']==new['task_hash']
  assert new['state']in ('submitted','turn_limit','deadline','context_limit','output_limit','tool_limit','no_submission','invalid_artifact')
  hit,raw,net,cap=compute(new,fixed[k],True)
  calls=read(ROOT/new['trace'])['calls']
  assert (raw,net,cap)==tuple(int(row[q])for q in ['gross_bytes','net_bytes','input_cap'])
  assert len(calls)==int(row['calls']) and sum(len(t['http_status'])for t in calls)==int(new['http_requests'])
  assert max(t['task_context_bytes']for t in calls)==int(row['peak_task_bytes'])<=int(row['window_bytes'])==task['budget']['context_bytes']
  assert int(row['fixed_bytes'])==fixed[k] and raw-net==len(calls)*fixed[k]
  assert all(fixed_content(q['request'],prompt(task['task']))[0]==fixed[k] for q in calls)
  assert new['state']==read(ROOT/new['outcome'])['state']
  assert new['submitted']==row['submitted'] and new['artifact_sha256']==row['artifact']
 assert len({k for k,v in official.items()if v['batch']in ('native-net8','native-total-v2')})==32
 print('8 first outcomes verified; unaffected 292 rows identical')
 print('300 keys verified, cumulative scope',len(progress),'graded',sum(y['status']=='graded'for y in progress.values()))
if __name__=='__main__':audit()
