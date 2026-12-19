import csv
from pathlib import Path
from tasks import dataset
data=list(csv.DictReader(Path(__file__).with_name('detail.csv').open()))
tasks=dataset()
X={(r['arm'],int(r['cycle']),int(r['i'])):r for r in data}
for (a,j,i),r in X.items():
 assert tasks[i][-1]==int(r['expected'])
 assert int(r['correct'])==int(r['answer'].split(' / ')[0].strip().lstrip('+')==r['expected'])
 cost=8*int(r['inp'])+40*int(r['out'])
 assert abs(cost-1e6*float(r['cold']))<.01
 assert abs(cost-7.6*int(r['hit'])+2*int(r['write'])-1e6*float(r['cached']))<.01
def summary(phase=0,cycle=0):
 keys=[(j,i) for a,j,i in X if a=='O' and ('F',j,i) in X and (not phase or tasks[i][0]+1==phase) and (not cycle or j==cycle)]
 def v(a,k):return sum(float(X[a,j,i][k]) for j,i in keys)
 def pct(k):return round(100*(1-v('F',k)/v('O',k)),2) if keys else None
 return len(keys),*[tuple(round(v(a,k),6) for k in ('correct','checked','reuse','save','req','inp','out','cold','cached')) for a in 'OF'],pct('cold'),pct('cached'),sum(float(X['F',j,i]['cold'])<float(X['O',j,i]['cold']) for j,i in keys)
if __name__=='__main__':
 for l in range(6):print(l,summary(l))
 for j in range(1,4):print('cycle',j,summary(cycle=j))
 assert len(data)==len(X)==180
