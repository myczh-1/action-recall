from core import domains,case
from pathlib import Path
import json
domains=domains+[('公开清单',['pkg_names','pkg_edges'],['仓库内部包名','直接依赖关系[引用方包名,依赖名]'],[])]
def dataset():
 out=[]
 for l,t,p,d,y in [case(t,l) for g in [range(3),range(3,6)] for l in [0,1] for t in g]:
  x,z=d.values()
  X=[];Z=[]
  for k in range(10):
   _,_,_,block,value=case(t,l,k)
   x,z=block.values()
   if k:y+=value
   off=k*100
   for a,*rest in x:
    if t==4:rest=[rest[0]+off]
    if t==3:rest=[b+500*k for b in rest]
    X.append([a+off,*rest])
   for a in z:Z.append([a[0]+off,*a[1:]] if type(a)==list else a+off)
  out.append((l,t,p,dict(zip(d,[X,Z])),y))
 return out*2
