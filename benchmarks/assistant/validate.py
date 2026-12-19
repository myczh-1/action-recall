"""Second scoring implementation. Never executes agent-generated code."""
from tasks import dataset
from collections import defaultdict
def oracle(t,data,alternate):
 rows=data['rows']
 if t==0:
  sets=[set(range(a,b)) for _,a,b,status in rows if status=='确认']
  return len(set.union(set(),*(a&b for i,a in enumerate(sets) for b in sets[:i]))) if alternate else len(set.union(set(),*sets))
 if t in (1,2):
  states=defaultdict(list)
  for key,seq,*details in rows:states[key].append((seq,*details))
  last=[sorted(log,key=lambda x:x[0])[-1] for log in states.values()]
  if t==1:return sum(n for v,s,n in last if s=='支付')-(0 if alternate else sum(n for v,s,n in last if s=='退款'))
  if alternate:
   count=0
   for events in states.values():
    seen=set()
    for seq,status in reversed(events):
     if seq in seen:continue
     seen.add(seq)
     if status=='关闭':
      count+=1
      break
   return count
  return [s for _,s in last].count('关闭')
 if t==3:
  finish=data['limit']-int(not alternate)
  return len([k for k,end,status in rows if status in ('进行中','待办') and end<=finish])
 if t==4:
  seen=set();amount=0
  for k,dept,status,n in rows[::-1]:
   if status!='通过' or k in seen:continue
   seen.add(k)
   if not alternate or dept=='运营':amount+=n
  return amount
 return sum(any(uid==x and action=='互动' and (not alternate or c=='推荐') for uid,c,action in rows) for x in set(u for u,_,_ in rows))
if __name__=='__main__':
 for i,(l,t,q,d,y) in enumerate(dataset()):
  assert oracle(t,d,l==3)==y
  if l in (3,4):print(i,t,y,oracle(t,d,l!=3))
 print('Independent references agree on all 36 prompts.')
