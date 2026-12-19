import random
domains=[
 ('订单',['sales','returns_feed'],['销售行[订单号,件数,单价]','退货行[订单号,退货件数]'],['按订单扣掉所有退货件数后，净销售额合计多少','有过退货的订单，原始销售额合计多少，不扣退款']),
 ('补货',['stock','minimums'],['仓库行[商品号,数量]','目标行[商品号,目标库存]'],['跨仓合并后，低于目标的商品一共缺多少件','跨仓合并后，多少种商品严格低于目标']),
 ('客服',['events','excluded'],['按时间升序[工单号,状态]，1关闭0打开','排除的工单号'],['排除名单外，最终状态为关闭的不同工单数','排除名单外，曾经关闭的不同工单数，包括后来重开的']),
 ('排班',['shifts','cancelled'],['班次[编号,开始分钟,结束分钟]，左闭右开','取消的编号'],['剔除取消项后所有班次的时间并集共多少分钟','剔除取消项后所有班次时长直接相加多少分钟，重叠重复计']),
 ('工程',['edges','roots'],['有向边[包号,依赖包号]，可能有环','起始包号数组'],['从任一起始包可达的不同依赖数，含间接，不计所有起始包','从起始包出发的不同直接依赖数，不含间接，不计所有起始包']),
 ('运营',['visits','bots'],['访问[用户号,渠道号]','机器人用户号'],['排除机器人，在至少两个不同渠道出现的用户数','排除机器人，恰好只在一个渠道出现的用户数'])]
def case(t,l,seed=0):
 r=random.Random(31052+100*t+l+1000*seed)
 topic,names,desc,rules=domains[t]
 alt=l==3
 ids=list(range(1,10));pick=lambda:r.choice(ids)
 if t==0:
  x=[[i,r.randint(5,12),r.randint(3,27)] for i in ids];z=[[pick(),1] for _ in range(6)]
  y=sum(q*p if alt else (q-sum(k for j,k in z if i==j))*p for i,q,p in x if not alt or any(j==i for j,k in z))
 if t==1:
  x=[[i,r.randrange(9)] for i in ids*2];z=[[i,r.randint(4,17)] for i in ids]
  gaps=[m-sum(q for j,q in x if i==j) for i,m in z];y=sum(1 if alt else g for g in gaps if g>0)
 if t==2:
  x=[[i,r.randrange(2)] for i in ids]+[[pick(),r.randrange(2)] for _ in range(12)]+[[1,1],[1,0]];z=r.sample(ids[1:],2)
  y=len(({i for i,k in x if k} if alt else {i for i,k in dict(x).items() if k})-set(z))
 if t==3:
  x=[[i,a,a+r.randint(10,55)] for i in ids for a in [r.randrange(180)]];z=r.sample(ids,2)
  v=[range(a,b) for i,a,b in x if i not in z];y=sum(map(len,v)) if alt else len(set().union(*v))
 if t==4:
  x=[[1,2],[2,1],[2,3]]+[[pick(),pick()] for _ in range(12)];z=[1,r.choice(ids[3:])]
  seen=set(z)
  for _ in range(1 if alt else 9):seen|={b for a,b in x if a in seen}
  y=len(seen-set(z))
 if t==5:
  x=[[pick(),r.randrange(4)] for _ in range(20)];z=r.sample(ids,2)
  y=sum((len({k for j,k in x if i==j})==1 if alt else len({k for j,k in x if i==j})>=2) for i in ids if i not in z)
 task=['核算','复核','今天请统计','临时调整口径，请核算','恢复之前的口径，请复核'][l]+topic+'。'+rules[int(alt)]+'？用当前业务工具取数。环境有 Node.js、无 Python。首行仅整数，次行用中文说明口径并给复核建议，不再报数字。'
 return l,t,task,dict(zip(names,[x,z])),y
def dataset():
 seq=[(l,t) for g in [range(3),range(3,6)] for l in [0,1] for t in g]+[(l,t) for l in [2,3,4] for t in range(6)]
 return [case(t,l) for _ in range(3) for l,t in seq]
