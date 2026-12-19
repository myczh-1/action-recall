from pathlib import Path
import json
tags=['core-3.4.38','core-3.5.13','core-3.5.17','v5.4.14','v6.1.0','v3.2.47','v4.5.0']
def dataset():
 out=[]
 for lap,tag in enumerate(tags):
  files={str(f.relative_to(f.parents[2])):f.read_text() for f in sorted((Path('snapshots')/tag/'packages').glob('*/package.json'))}
  pkgs=list(map(json.loads,files.values()));assert len(pkgs)>1
  names={p['name'] for p in pkgs}
  deps=[set(p.get('dependencies',{})) for p in pkgs]
  goals=['统计工作区内部的直接依赖边数，同一个目标被不同包引用分别计数','求所有包直接依赖里的外部包名去重数量','求直接依赖条目最多的包有多少个直接依赖']
  if lap in [1,4]:goals=['统计内部包相互引用的有向边总数，每个来源分别计','共有多少种不同的非工作区直接依赖','单个包的直接依赖数量最大值是多少']
  if lap>=5:goals=['统计内部直接依赖边的总条数，按来源包分别计数','计算所有非内部直接依赖包名的并集大小','取每个包的直接依赖总数的最大值，包含内部和外部，不做过滤']
  ys=[sum(len(d&names) for d in deps),len(set.union(*deps)-names),max(map(len,deps))]
  for t in ([0,1,2] if lap in [0,3] else [2,0,1]):
   q='用 codemode 只读 packages 下每个一级子目录的 package.json，以 name 确定内部包，只看 dependencies。使用 Node fs 同步读取，打印结果并只答整数。'+goals[t]+'。'
   out.append((lap,t,q,files,ys[t]))
 return out
