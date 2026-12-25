from pathlib import Path
from collections import Counter
import csv,json,hashlib
DOC=Path(__file__).resolve().parent
TOP=DOC.parent
REPO=TOP.parents[1]
def load_csv(f):
 with f.open(encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
def digest(f):
 return hashlib.sha256(f.read_bytes()).hexdigest()
def require(cond,what):
 if not cond: raise ValueError(what)
def item(v):return v['model'],v['harness'],v['id']
def locate(url):
 p=(REPO/url).resolve()
 require(not Path(url).is_absolute() and '..' not in Path(url).parts and p.is_file(),url)
 return p
def run():
 frozen=json.loads((DOC/'冻结范围.json').read_bytes())
 old=load_csv(DOC/'原始逐题结果.csv')
 rows=load_csv(TOP/'方法核对/原始逐题结果.csv')
 queue=load_csv(DOC/'补测清单.csv')
 require(len(set(map(item,queue)))==len(queue)==len(frozen['records'])==28,'repair queue')
 require(sum(int(x['old_score']) for x in queue)==14,'balance')
 require(len(old)==len(rows)==300 and set(map(item,old))==set(map(item,rows)) and len(set(map(item,rows)))==300,'unique scope')
 baseline={item(v):v for v in old}
 revised={item(v):v for v in rows}
 changed=set()
 for i,(s,t) in enumerate(zip(frozen['records'],queue)):
  k=item(s);before=baseline[k];after=revised[k]
  require(k==item(t) and int(t['n'])==i,k)
  require(before['score']==t['old_score'] and before['state']==t['old_state'] and before['trace']==t['old_trace']==s['original_trace'],k)
  require(before['task_hash']==after['task_hash']==t['task_hash']==s['task_hash'],k)
  require(digest(locate(before['trace']))==s['original_sha256'],k)
  if not t['new_trace']:
   require(before==after and not t['new_score'],k)
   continue
  changed.add(k)
  require(after['score']==t['new_score'] and after['state']==t['new_state'] and after['trace']==t['new_trace']!=before['trace'],k)
  require(after['batch']==('tmp-fix-first-valid' if s['action']!='new' else 'repair-first-valid'),k)
  for path in ['trace','predictions','plan','outcome','grading','answer']:
   if before[path]:locate(before[path])
  plan=json.loads(locate(after['plan']).read_bytes())
  require(plan['workbook_image']==frozen['image'] and plan['models']==[k[0]],k)
  pred,=[j for j in map(json.loads,locate(after['predictions']).read_bytes().splitlines()) if j['model']==k[0] and j['id']==k[2]]
  require(pred['state']==after['state'] and pred['attempts_used']==1 and pred['turns']>0 and not pred['simulation'],k)
  if before['plan']:
   original=json.loads(locate(before['plan']).read_bytes())
   require(plan['protocol']['shared']==original['protocol']['shared'] and original['workbook_image']==plan['workbook_image'],k)
   entries=[next(t for t in y['tasks'] if t['id']==k[2]) for y in [original,plan]]
   require(entries[0]==entries[1],k)
  else:
   base=json.loads(locate(before['outcome']).read_bytes())
   require(base['initial_request_hash']==pred['initial_request_hash'],k)
 require(changed=={k for k in baseline if baseline[k]!=revised[k]},'out-of-scope change')
 for r in load_csv(TOP/'方法核对/原版'/'正式结果/分组汇总.csv'):
  group=[v for v in rows if v['harness']==r['harness'] and v['model']==r['model']]
  cnt=Counter(v['state'] for v in group)
  require(len(group)==50 and sum(int(v['score']) for v in group)==int(r['passed']),r['model'])
  require(all(cnt[f]==int(r[f]) for f in list(r)[4:]),r['harness'])
 for v in load_csv(TOP/'方法核对/原版'/'正式结果/同题对照.csv'):
  for h in ('Pi','claude-code','opencode'):
   require(revised[v['model'],h,v['id']]['score']==v[h],v['id'])
 for row in load_csv(TOP/'方法核对/原版'/'正式结果/配对统计.csv'):
  x,y=row['A'],row['B'];m=row['model']
  t=Counter((v[x],v[y]) for v in load_csv(TOP/'方法核对/原版'/'正式结果/同题对照.csv') if v['model']==m)
  require([t[k] for k in [('1','1'),('1','0'),('0','1'),('0','0')]]==[int(row[k]) for k in ['both_pass','A_only','B_only','neither']],(m,x,y))
 print('verified:',len(changed),'of',len(queue),'replacements;',len(rows),'unique outcomes')
if __name__=='__main__':run()
