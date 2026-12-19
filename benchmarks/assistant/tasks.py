import random
def dataset():
 out=[]
 for lap in range(6):
  order=list(range(6));random.Random(500+lap).shuffle(order)
  for t in order:
   rng=random.Random(5000+lap*100+t)
   rows=[];change=lap==3
   if t==0:
    name='个人日程';unit='分钟';schema='每行[会议号,开始分钟,结束分钟,状态]，只考虑确认参加的会议，区间左闭右开'
    for i in range(26):
     a=rng.randrange(8*60,18*60)
     rows.append([i,a,a+rng.randrange(10,55),rng.choice(['确认','确认','取消'])])
    counts=[sum(a<=m<b and s=='确认' for _,a,b,s in rows) for m in range(1440)]
    y=sum(n>=2 if change else n>=1 for n in counts)
    goals=['合计确认会议实际占用的分钟数，重叠只算一次','确认会议的时间并集有几分钟','去掉重叠后，已确认的会占了多少分钟','本次只计同时至少两场确认会议的分钟数，重叠部分只记一次']
   if t==1:
    name='电商运营';unit='元';schema='每行[订单号,版本,状态,金额元]，每单仅取最大版本，同版取最后出现的记录'
    rows=[[rng.randrange(22),rng.randint(1,4),rng.choice(['支付','退款','取消']),rng.randint(10,300)] for i in range(54)]
    latest={}
    for i,v,s,n in rows:
     if i not in latest or v>=latest[i][0]:latest[i]=(v,s,n)
    y=sum(n if s=='支付' else -n if s=='退款' and not change else 0 for v,s,n in latest.values())
    goals=['支付减退款，取消不计，求净额','统计最终支付总额扣除最终退款后的金额','算净收款，支付为正、退款为负、取消算零','只看最终支付的总额，不扣退款']
   if t==2:
    name='客服管理';unit='张';schema='每行[工单号,事件序号,状态]，序号越大时间越晚，同序号取最后一行'
    rows=[[rng.randrange(23),rng.randrange(6),rng.choice(['关闭','重开','处理中'])] for i in range(58)]
    ids=set(i for i,v,s in rows)
    resolved={(k,v):s for k,v,s in rows}
    y=sum(any(s=='关闭' for (k,v),s in resolved.items() if k==i) if change else max((v,j,s) for j,(k,v,s) in enumerate(rows) if k==i)[2]=='关闭' for i in ids)
    goals=['按工单去重，求最后状态是关闭的数量','最终仍关闭的不同工单有几张','看每张单最后一条事件，统计关闭数','改为统计曾经关闭过的不同工单，即使重开也计入']
   if t==3:
    name='项目管理';unit='项';schema='每行[任务号,截止日,状态]，limit 是今天的日期序号，每任务一行'
    rows=[[i,rng.randrange(10,27),rng.choice(['完成','进行中','待办'])] for i in range(38)]
    y=sum(s!='完成' and (day<=18 if change else day<18) for _,day,s in rows)
    goals=['统计已过截止日的未完成任务，今天到期不算','未完成并且截止日早于今天的任务有几项','多少未完事项在今天之前就已到期','统计未完成且截止日不晚于今天的任务，包含今天']
   if t==4:
    name='报销辅助';unit='元';schema='每行[票号,部门,审批状态,金额元]，只考虑通过的票据，票号相同保留最后一条通过记录'
    rows=[[rng.randrange(23),rng.choice(['研发','运营']),rng.choice(['通过','通过','待审']),rng.randrange(25,240)] for i in range(48)]
    bills={i:(d,n) for i,d,s,n in rows if s=='通过'}
    y=sum(n for d,n in bills.values() if not change or d=='运营')
    goals=['去重后统计全公司已通过报销金额','所有部门通过审批的报销去重后合计多少元','合并各部门的批准报销金额，同票不重复','只统计去重后归属运营部门的已批准报销总额']
   if t==5:
    name='内容运营';unit='人';schema='每行[用户号,渠道,行为]，同一用户可跨渠道出现'
    rows=[[rng.randrange(27),rng.choice(['搜索','推荐','订阅']),rng.choice(['浏览','互动','互动'])] for i in range(60)]
    y=len({i for i,d,s in rows if s=='互动' and (not change or d=='推荐')})
    goals=['统计跨渠道去重的互动人数','所有渠道有互动的用户合并去重后有几人','任一渠道发生互动的不同用户数是多少','仅计算推荐渠道的互动去重人数']
   goal=goals[[0,1,2,3,1,0][lap]]
   q=['帮我整理','我来接班，请核对','准备例会，请更新'][lap%3]+name+'简报。环境有 Node.js、无 Python。只读当前目录 data.json 的 rows，'+schema+'。请实际用工具核算，首行只写带正负含义的整数（正数无需加号），第二行写一句中文交接说明，概括本次口径并给出一个核查建议，不另报数字。'+goal+'。'
   out.append((lap,t,q,dict(rows=rows,limit=18),y))
 return out
