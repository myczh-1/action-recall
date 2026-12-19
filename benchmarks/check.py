"""Offline usage audit. Pass --snapshots for independent reference scoring."""
import csv,json,sys
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
def audit():
 rows=list(csv.DictReader(open('detail.csv')))
 assert len(rows)==21
 if '--snapshots' in sys.argv:
  from tasks import dataset
  examples=dataset()
 for group in 'AB':
  bill=list(map(json.loads,open(group+'/usage.jsonl')))
  assert len(bill)==43
  stream=[]
  for i,r in enumerate(rows):
   j=json.loads(Path(f'{group}/{i}-{group}.json').read_text())
   if '--snapshots' in sys.argv:
    _,t,q,_,y=examples[i]
    assert (t,q,str(y))==(int(r['metric']),j['task'],r['expected'])
   assert j['expected']==r['expected'] and j['answer']==r[group+'ans']
   assert int(j['answer'].replace(' ','')==j['expected'])==int(r[group+'ok'])
   us=[s['usage'] for s in j['trace']]
   if i==17:us.insert(0,bill[34])
   stream.extend(us)
   if group=='B':
    assert int(r['reuse'])==int(any(c.strip().startswith('reuse(') for s in j['trace'] for c in s['code']))
   a,b=[sum(x[k] for x in us) for k in ('input_tokens','output_tokens')]
   assert (int(r[group+'in']),int(r[group+'out']),int(r[group+'calls']))==(a,b,len(us))
   assert abs(float(r[group+'usd'])-(8*a+40*b)/1e6)<1e-8
  assert stream==bill
 for label,z in [('all',rows),('both correct',[r for r in rows if r['Aok']==r['Bok']=='1']),('cold start',[r for r in rows if not int(r['reuse'])]),('warm',[r for r in rows if int(r['reuse'])]),('additional',rows[15:])]:
  a,b=[sum(float(x[g+'usd']) for x in z) for g in 'AB']
  print(label,len(z),round(a,6),round(b,6),f'{100*(1-b/a):.2f}%')
if __name__=='__main__':audit()
