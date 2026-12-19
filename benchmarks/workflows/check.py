import json,csv
from pathlib import Path
from tasks import dataset,domains
base=Path(__file__).resolve().parent
tasks=dataset()
def check(name,groups,n):
 rows=list(csv.DictReader((base/(name+'.csv')).open()))
 assert len(rows)==len(groups)*n
 for g in groups:
  batch=[r for r in rows if r['arm']==g]
  assert [int(r['i']) for r in batch]==list(range(n))
  for i,r in enumerate(batch):
   if name!='cells':
    lap,t,p,data,y=tasks[i]
    if name in ("clean","fresh"):p=p.replace("请用工具核算","环境有 Node.js、无 Python。请用工具核算")
    expected=sum((a-b if lap==3 else (a+c-b if t==1 else a-b-c)) for a,b,c in zip(*data.values()))
    assert expected==y==int(r['expected']) and p==r['task']
    sources=set(r['sources'].split())
    assert set(domains[t][0][:2 if lap==3 else 3])<=sources
   assert int(r['correct'])==int(r['answer'].split(' / ')[0].strip().lstrip('+')==r['expected'])
   assert abs(8*int(r['inp'])+40*int(r['out'])-1e6*float(r['cold']))<.01
  print(name,g,*(round(sum(float(r[k]) for r in batch),6) for k in ['correct','requests','replay','cold','usd']))
check('flow','ABCD',15)
check('cells','AB',36)
check('clean','CD',15)
check('fresh','D',15)
