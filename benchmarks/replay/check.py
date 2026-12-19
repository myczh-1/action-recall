"""Re-run the archived model-written calculations without a provider."""
import csv,json,sys,subprocess
from pathlib import Path
from copy import deepcopy
here=Path(__file__).resolve().parent
base=here.parent/'repeatability'
sys.path.insert(0,str(base/'large'))
from tasks import dataset,case
large=dataset()
def rows(folder):
 with (base/folder/'detail.csv').open() as f:
  return {(r['arm'],int(r['i'])):r for r in csv.DictReader(f)}
tables={k:rows(k) for k in ['.','extra','large','repeat']}
def costs(label,indices):
 for phase in [0,1,None]:
  pairs=[(tables[k]['C',i],tables[k]['D',i]) for k,i in indices if phase is None or i%6//3==phase]
  a,b=[sum(float(pair[j]['usd']) for pair in pairs) for j in [0,1]]
  print(label,phase,len(pairs),round(100*(1-b/a),2),sum(float(d['usd'])<float(c['usd']) for c,d in pairs))
 return round(100*(1-b/a),2)
costs('1x',[('.',30*r+i) for r in range(3) for i in range(12)])
costs('4x',[('extra',i) for i in range(12)])
assert costs('10x',[(k,i) for k,n in [('large',12),('repeat',24)] for i in range(n)])==47.04
cases=[]
for item in json.loads((here/'plans.json').read_text()):
 i=item['row']
 k=item['source']
 _,t,_,data,y=large[i%12]
 _,_,_,start,initial=large[i%12-3]
 native=tables[k]['C',i]
 recorded=tables[k]['D',i]
 assert recorded['only']=='1' and recorded['tool']=='memory_run'
 assert int(native['answer'].split(' / ')[0])==int(item['feedback'])==int(recorded['answer'].split(' / ')[0])==y
 assert list(data)==item['plan']['names']
 tests=[['paired',data,y],['empty',{n:[] for n in data},0]]
 for seed in range(21,41):
  _,_,_,fresh,goal=case(t,1,seed)
  tests.append(['fresh',fresh,goal])
 for kind,val in [('string','1'),('missing',None),('null',None)]:
  bad=deepcopy(data)
  first=next(iter(bad.values()))[0]
  if kind=='missing':first.pop()
  else:first[-1]=val
  tests.append([kind,bad,None])
 cases.append(dict(plan=item['plan'],start=start,initial=initial,tests=tests,ref=f'{k}/{i}'))
assert len(cases)==18 and len({c['ref'] for c in cases})==18
subprocess.run(['node',str(here/'run.mjs')],input=json.dumps(cases),text=True,check=True)
