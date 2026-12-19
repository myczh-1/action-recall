from pathlib import Path
import csv,sys,statistics
def load(path):
 with Path(path).open() as f:
  return {(r['arm'],int(r['i'])):r for r in csv.DictReader(f)}
def compare(d,a,b,ids):
 pairs=[(d[a,i],d[b,i]) for i in ids if (a,i) in d and (b,i) in d]
 if not pairs:return '-'
 def delta(z,k):
  return round(100*(1-sum(float(y[k]) for x,y in z)/sum(float(x[k]) for x,y in z)),2) if z else None
 ok=[(x,y) for x,y in pairs if x['number']==y['number']=='1']
 wins=sum(float(y['cold'])<float(x['cold']) for x,y in pairs)
 return (len(pairs),wins,delta(pairs,'cold'),delta(pairs,'usd'),len(ok),delta(ok,'cold'))
if __name__=='__main__':
 for name,groups,n in [('.',['CD','ED','AB'],90),('luna',['CD','ED'],30),('extra',['CD','ED'],19),('lists',['CD','ED'],12),('large',['CD','ED'],12),('repeat',['CD','ED'],24)]:
  path=Path(name)/'detail.csv'
  if not path.exists():continue
  rows=load(path)
  for g in groups:
   print(name,g,compare(rows,*g,range(n)))
   if name=='.':
    print('cycles',[compare(rows,*g,range(i,i+30)) for i in (0,30,60)])
    print('phases',[compare(rows,*g,[i for i in range(n) if (g[0],i) in rows and rows[g[0],i]['phase']==str(j)]) for j in range(1,6)])
    print('first12',compare(rows,*g,range(12)))
   if name=='extra':print('4x',compare(rows,*g,range(12)),'OSS',compare(rows,*g,range(12,19)))
