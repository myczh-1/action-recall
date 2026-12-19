from pathlib import Path
from tasks import dataset
import json,re,csv,statistics
from collections import Counter
import os,sys
os.chdir(Path(__file__).parent)
def read(p):return json.loads(Path(p).read_text())
def usage(x):
 i=x['input_tokens'];o=x['output_tokens'];q=x['input_tokens_details'];r=q.get('cached_tokens',0);w=q.get('cache_write_tokens',0)
 return Counter(inp=i,out=o,read=r,write=w,requests=1,cold=(i*8+o*40)/1e6,usd=((i-r-w)*8+o*40+r*.4+w*10)/1e6)
names=['个人日程','电商运营','客服管理','项目管理','报销辅助','内容运营']
arms='ABCD'
labels=['REPL','REPL Memory','Agent Loop','Agent Loop + Memory']
def collect():
 rows=[]
 for g in arms:
  for i,(l,t,q,data,y) in enumerate(dataset()):
   f=Path(f'{g}/{i}-{g}.json')
   if not f.exists():continue
   j=read(f)
   assert j['expected']==str(15 if i==21 else y) and j['task']==q and j['t']==t
   answer=j['answer'].strip();lines=answer.splitlines()
   ok=bool(lines and re.fullmatch(r'[+-]?\d+',lines[0].strip()) and int(lines[0])==y)
   s=sum((usage(step['usage']) for step in j['trace']),Counter())
   calls=[];repeat=0;good=0;saves=0
   for k,step in enumerate(j['trace']):
    fb=j['trace'][k+1]['feedback'].strip() if k+1<len(j['trace']) else ''
    for a in step['actions']:
     tool=a['tool']
     if tool=='codemode' and re.fullmatch(r'\s*reuse\(\d+\);?\s*',a['args']['code']):tool='reuse'
     calls.append(tool)
     if tool in ('reuse','memory_run'):
      repeat+=1
      good+=int(fb==str(y))
     if tool=='memory_save' and re.fullmatch(r'-?\d+',fb):saves+=1
   note=' '.join(lines[1:]);fmt=bool(len(lines)==2 and re.search('[一-鿿]',note) and not re.search(r'\d',note))
   rows.append(dict(arm=g,i=i,lap=l+1,t=t,domain=names[t],expected=y,originalExpected=j['expected'],first=lines[0] if lines else '',ok=int(ok),fmt=int(fmt),tool=int(bool(calls)),formatOK=int(ok and fmt and bool(calls)),summary=note,menu=int(j['menu']),calls=' '.join(calls),tools=len(calls),repeat=repeat,good=good,saves=saves,elapsed=round(j['elapsed'],3),**{key:round(s[key],8) for key in 'inp out requests read write usd cold'.split()}))
 return rows
def sums(rows):
 return {k:sum(r[k] for r in rows) for k in 'ok fmt tool formatOK menu tools repeat good saves elapsed inp out requests read write usd cold'.split()}
def pct(a,b):return round(100*(1-b/a),2) if a else None
def check(rows):
 assert len(rows)==144
 for g in arms:
  rs=[r for r in rows if r['arm']==g]
  bill=list(map(json.loads,open(g+'/usage.jsonl')))
  assert [s['usage'] for r in rs for s in read(f"{g}/{r['i']}-{g}.json")['trace']]==bill
  assert abs(sum(usage(u)['cold'] for u in bill)-sums(rs)['cold'])<1e-6
if __name__=='__main__':
 rs=collect()
 if '--final' in sys.argv:check(rs)
 with open('detail.csv','w') as f:w=csv.DictWriter(f,fieldnames=rs[0],lineterminator='\n');w.writeheader();w.writerows(rs)
 for g in arms:
  group=[r for r in rs if r['arm']==g]
  print(g,len(group),{k:round(v,5) for k,v in sums(group).items()})
  print('issues',[(r['i'],r['expected'],r['first']) for r in group if not r['formatOK'] or r['good']!=r['repeat']])
 common=set.intersection(*[{r['i'] for r in rs if r['arm']==g} for g in arms])
 for key,filtering in [('all',lambda r:True),('cold',lambda r:r['lap']==1),('reuse',lambda r:r['lap'] in [2,3,5,6]),('switch',lambda r:r['lap']==4)]:
  group=[r for r in rs if r['i'] in common and filtering(r)]
  vs=[sums([r for r in group if r['arm']==g])['cold'] for g in arms]
  print(key,len(group)//4,[round(x,4) for x in vs],pct(*vs[:2]),pct(*vs[2:]))
