"""Retrospective check of the data-volume signal on experiment 52. No model calls."""
import csv,json,sys,importlib.util
from pathlib import Path
from statistics import median
root=Path(sys.argv[1])
for sub in ['.','extra','large']:
 path=root/sub
 sys.modules.pop('core',None);sys.path.insert(0,str(path.resolve()))
 spec=importlib.util.spec_from_file_location('scenario',path/'tasks.py')
 mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 tasks=mod.dataset()
 rows=list(csv.DictReader((path/'detail.csv').open()))
 lengths=[];flags=[];fees=[]
 for i,(_,t,q,data,y) in enumerate(tasks[:12]):
  pair={r['arm']:r for r in rows if int(r['i'])==i}
  assert set(pair['C']['sources'].split())==set(data) if 'sources' in pair['C'] else pair['C']['bothSources']=='1'
  I=sum(len(json.dumps(arr,separators=(',',':'))) for arr in data.values())
  R=len(str(y))
  lengths.append(I)
  flags.append(I>=10*R and I-R>=1000)
  fees.append(float(pair['D']['cold'])<float(pair['C']['cold']))
 print(sub,'median payload',median(lengths),'volume signals',sum(flags),'D wins',sum(fees))
