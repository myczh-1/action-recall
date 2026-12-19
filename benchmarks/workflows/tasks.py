import random
domains=[
 (['orders','refunds','costs'],'电商经营','已支付订单扣除退款与成本后的利润','已支付订单扣除退款后的净收入','已支付订单额','已退金额','已付成本'),
 (['opened','closed','reopened'],'客服交班','新建加重开再减关闭的工单净增量','新建减关闭的差值，不含重开','新建数','已关闭数','重开数'),
 (['hours','meetings','breaks'],'日程复盘','工作分钟扣除会议和休息后的专注分钟','工作分钟只扣会议的剩余分钟','工作分钟','会议分钟','休息分钟')]
def dataset():
 out=[]
 for lap in range(5):
  for t,(names,topic,main,alt,*desc) in enumerate(domains):
   rng=random.Random(3100+lap*11+t)
   data={name:[rng.randrange(100 if j==0 else 1,160 if j==0 else 45) for _ in range(18)] for j,name in enumerate(names)}
   a,b,c=map(sum,data.values())
   y=a-b+(0 if lap==3 else c if t==1 else -c)
   task=f'{topic}。请用工具核算今天全部网点的{alt if lap==3 else main}。各接口返回各网点的整数数组。首行只写整数，第二行用一句中文说明统计口径并给一个复核建议，不另报数字。'
   out.append((lap,t,task,data,y))
 return out
