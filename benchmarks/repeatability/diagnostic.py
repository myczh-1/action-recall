import csv
from compare import load,compare
def summarize(rows,arm,idx):
 v=[rows[arm,i] for i in idx if (arm,i) in rows]
 def total(k):return sum(float(r[k]) for r in v)
 return [len(v),*[round(total(k),6) for k in 'number passAll requests run replayOK save inp out cold usd'.split()]]
main=load('detail.csv')
for j in range(1,6):
 ids=[i for (g,i),r in main.items() if g=='D' and r['phase']==str(j)]
 print(j,summarize(main,'D',ids),compare(main,'E','D',ids))
for suite in ['extra','large','repeat']:
 x=load(suite+'/detail.csv')
 for i in range(0,24,12):
  if i and suite=='large':break
  print(suite,i,compare(x,'C','D',range(i,i+12)),compare(x,'E','D',range(i,i+12)))
for g in 'ABCDE':
 print(g,summarize(main,g,range(90)))
