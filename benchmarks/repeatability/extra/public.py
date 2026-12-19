from pathlib import Path
import json,sys
tags=['v3.2.47','core-3.4.38','core-3.5.13','core-3.5.17','v4.5.0','v5.4.14','v6.1.0']
out=[]
for d in tags:
 pk=[json.loads(p.read_text()) for p in sorted((Path(sys.argv[1])/d/'packages').glob('*/package.json'))]
 assert pk
 out.append([d,sorted(p['name'] for p in pk),sorted([p['name'],n] for p in pk for n in p.get('dependencies',{}))])
Path('public.json').write_text(json.dumps(out,indent=1))
