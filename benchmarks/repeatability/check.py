"""Offline only. Run from the benchmark folder, no keys required."""
import csv,json,sys,subprocess,importlib.util,os
from pathlib import Path
from compare import compare,load
os.chdir(Path(__file__).resolve().parent)
total=0
for name,groups,n in [('.','ABCDE',90),('luna','CDE',30),('extra','CDE',19),('lists','CDE',12),('large','CDE',12),('repeat','CDE',24)]:
 base=Path(name)
 sys.modules.pop('core',None)
 sys.path.insert(0,str(base.resolve()))
 spec=importlib.util.spec_from_file_location('suite',base/'tasks.py')
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 tasks=m.dataset()[:n]
 data=load(base/'detail.csv')
 assert len(data)==len(groups)*n
 if name=='extra':
  for row,(_,pkgs,edges) in zip(tasks[12:],json.load(open('extra/public.json')),strict=True):
   assert row[-1]==sum(any(u==p and v not in pkgs for u,v in edges) for p in pkgs)
 if name!='luna':
  subprocess.run(['node','list-check.mjs' if name=='lists' else 'reference.mjs'],input=json.dumps(tasks[:12] if name=='extra' else tasks),text=True,check=True)
 for g in groups:
  for i,(_,t,task,inputs,goal) in enumerate(tasks):
   r=data[g,i]; assert r['expected']==str(goal)
   assert r['domain']==m.domains[t][0]
   if g=='E':assert int(r['size'])==0
   first=r['answer'].split(' / ')[0].strip()
   if name=='lists':
    try:
     value=json.loads(first)
     ok=value==json.loads(goal) and all(type(v)==int for v in value)
    except ValueError:ok=False
   else:
    import re
    ok=bool(re.fullmatch('[+-]?[0-9]+',first)) and int(first)==goal
   assert int(ok)==int(r['number'])
   inp,out,hit,write=(int(r[k]) for k in ('inp','out','hit','write'))
   a,b,c,d=(.1,.5,.01,.125) if name=='luna' else (8,40,.4,10)
   assert abs(float(r['cold'])*1e6-inp*a-out*b)<1e-5
   assert abs(float(r['usd'])*1e6-((inp-hit-write)*a+out*b+hit*c+write*d))<1e-5
   total+=1
 print(name,len(data),'C/D',compare(data,'C','D',range(n)),'E/D',compare(data,'E','D',range(n)))
print('Checked',total,'sessions.')
