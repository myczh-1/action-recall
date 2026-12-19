from core import domains,case
import json
rules=['列出有退货且扣除全部退货后净销售额超过四十的订单号','跨仓合并后，列出库存严格低于目标的商品号','列出未被排除且最终状态为打开的工单号','剔除取消项后，列出和至少一个其他未取消班次时间重叠的班次编号','列出从任一起始包可达的全部直接和间接依赖号，不含所有起始包','列出排除机器人后在至少两个不同渠道出现的用户号']
def dataset():
 out=[]
 for g in [range(3),range(3,6)]:
  for l in [0,1]:
   for t in g:
    _,_,_,data,_=case(t,l)
    x,z=data.values()
    x.extend([[None,1,1] if t in (0,3) else [None,1], [91,None,4] if t in (0,3) else [91,None]])
    if t<2:z.append([1,None])
    a=[r for r in x if None not in r];b=[r for r in z if t>=2 or None not in r]
    if t==0:y={i for i,q,p in a if any(j==i for j,n in b) and (q-sum(n for j,n in b if j==i))*p>40}
    if t==1:y={i for i,m in b if sum(n for j,n in a if j==i)<m}
    if t==2:y={i for i,s in dict(a).items() if s==0}-set(b)
    if t==3:y={i for i,u,v in a if i not in b and any(j!=i and j not in b and u<w and k<v for j,k,w in a)}
    if t==4:
     seen=set(b)
     for _ in range(9):seen|={j for i,j in a if i in seen}
     y=seen-set(b)
    if t==5:y={i for i,j in a if i not in b and len({c for k,c in a if k==i})>=2}
    task=('今日' if not l else '请复核今天的')+domains[t][0]+'。'+rules[t]+'。含 null 的行整行忽略。用当前业务工具取数。环境有 Node.js、无 Python。首行仅输出升序去重的整数 JSON 数组，次行中文简述口径并给复核建议，不再报数字。'
    out.append((l,t,task,data,json.dumps(sorted(y),separators=(',',':'))))
 return out
