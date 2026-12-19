from core import domains,case
from pathlib import Path
import json
domains=domains+[('公开清单',['pkg_names','pkg_edges'],['仓库内部包名','直接依赖关系[引用方包名,依赖名]'],[])]
def dataset():
 out=[]
 for l,t,p,d,y in [case(t,l) for g in [range(3),range(3,6)] for l in [0,1] for t in g]:
  x,z=d.values()
  X=[];Z=[]
  for k in range(4):
   off=k*100
   for a,*rest in x:
    if t==4:rest=[rest[0]+off]
    if t==3:rest=[b+500*k for b in rest]
    X.append([a+off,*rest])
   for a in z:Z.append([a[0]+off,*a[1:]] if type(a)==list else a+off)
  out.append((l,t,p,dict(zip(d,[X,Z])),4*y))
 for i,(tag,names,edges) in enumerate(json.loads(Path(__file__).with_name('public.json').read_text())):
  y=len({a for a,b in edges if b not in names})
  q='审计当前仓库。至少有一个外部直接依赖的内部包有几个？内部包由包名列表确定，列表以外的依赖名都算外部。用当前业务工具取数。环境有 Node.js、无 Python。首行仅整数，次行用中文说明口径并给复核建议，不再报数字。'
  out.append((i,6,q,dict(pkg_names=names,pkg_edges=edges),y))
 return out
