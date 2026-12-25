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
def audit():
 orig=rows(D/'前序逐题结果.csv')
 live=rows(E/'逐题结果.csv')
 progress=rows(D/'补测进度.csv')
 scope=rows(D/'累计核对.csv')
 assert 0<len(scope)<=80 and len(orig)==len(live)==300 and live.keys()==orig.keys()
 fixed={(r['model'],r['harness'],r['id']):r['static_bytes'] for r in read(D/'scope.json')['records']}
 assert scope.keys()<=fixed.keys()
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
  assert index[fk]['trace']==live[fk]['trace'] and index[fk]['task_hash']==live[fk]['task_hash']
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
 print('300 keys verified, cumulative scope',len(progress),'graded',sum(y['status']=='graded'for y in progress.values()))
if __name__=='__main__':audit()
