"""Use an installed tgz and a loopback model stub. Run in a disposable workspace."""
import json,os,subprocess,sys,tempfile,threading
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

class Handler(BaseHTTPRequestHandler):
 def do_POST(self):
  q=json.loads(self.rfile.read(int(self.headers['content-length'])))
  names=[x['function']['name'] for x in q.get('tools',[])]
  hit='reuse(' in str(q.get('messages'))
  last=q['messages'][-1]
  code='reuse(0)' if hit else "console.log(JSON.parse(require('fs').readFileSync('data.json','utf8')).rows.reduce((s,n)=>s+n,0))"
  tool=('memory_run' if 'memory_run' in names and '0 "Sum rows"' in str(q.get('messages')) else 'memory_save') if host=='loop' else 'codemode'
  if host=='shop':
   tool='memory_run' if '0 ["net"' in str(q.get('messages')) else 'memory_save'
  args=dict(code=code)
  if host=='shop':args=dict(label='net',names=['orders','refunds','costs'],code='const sum=a=>a.reduce((x,y)=>x+y);console.log(sum(data.orders)-sum(data.refunds)-sum(data.costs))')
  call=last['role']!='tool' and tool in names
  if last['role']=='tool':results.append(str(last['content']))
  if call:codes.append(tool if host in ['loop','shop'] else code)
  delta=dict(role='assistant',tool_calls=[dict(index=0,id='call_t',type='function',function=dict(name=tool,arguments=json.dumps(dict(index=0) if tool=='memory_run' else args)))]) if call else dict(role='assistant',content='Done')
  self.send_response(200);self.send_header('Content-type','text/event-stream');self.end_headers()
  for d,f in [(delta,None),({},'tool_calls' if call else 'stop')]:
   self.wfile.write(('data: '+json.dumps(dict(id='chatcmpl-demo',model='demo',object='chat.completion.chunk',created=1,choices=[dict(index=0,delta=d,finish_reason=f)]))+'\n\n').encode())
  self.wfile.write(b'data: [DONE]\n\n')

if __name__=='__main__':
 host=sys.argv[1]
 assert host in ['pi','opencode','loop','shop']
 tarball=Path(sys.argv[2]).resolve(strict=True)
 results=[];codes=[]
 srv=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 threading.Thread(target=srv.serve_forever,daemon=True).start()
 url=f'http://127.0.0.1:{srv.server_port}/v1'
 with tempfile.TemporaryDirectory() as tmp:
  home=Path(tmp)/'home';app=Path(tmp)/'app'
  home.mkdir();app.mkdir()
  (app/'package.json').write_text('{"private":true}')
  subprocess.run(['npm','install','--ignore-scripts','--no-fund','--no-audit',str(tarball)],cwd=app,check=True)
  env=dict(PATH=os.environ['PATH'],HOME=str(home),PI_OFFLINE='1',PI_CODING_AGENT_DIR=str(home/'pi'),OPENCODE_DISABLE_MODELS_FETCH='1',OPENCODE_DISABLE_AUTOUPDATE='1',OPENCODE_DISABLE_DEFAULT_PLUGINS='1',NO_PROXY='localhost,127.0.0.1')
  for k in ['CONFIG','CACHE','DATA','STATE']:env['XDG_'+k+'_HOME']=str(home/k)
  cli=app/'node_modules/.bin/repl-memory'
  subprocess.run([cli,'on',*(['tools','orders','refunds','costs'] if host=='shop' else ['data'])],cwd=app,env=env,check=True)
  if host in ['pi','loop','shop']:
   (home/'pi').mkdir(exist_ok=True)
   (home/'pi/models.json').write_text(json.dumps(dict(providers=dict(lab=dict(baseUrl=url,api='openai-completions',apiKey='dummy',models=[dict(id='demo',name='demo',contextWindow=100000,maxTokens=4000)])))))
   cmd=[os.getenv('PI_BIN','pi'),'-e',str(app/'node_modules/repl-memory/pi/src/index.ts'),'--no-session','--no-skills','--provider','lab','--model','demo','-p','Sum rows']
   if host in ['loop','shop']:
    cmd[2]=str(app/'node_modules/repl-memory/loop/index.ts')
    cmd[3:3]=['--tools','read,bash,memory_run,memory_save']
    if host=='shop':
     cmd[4]='orders,refunds,costs,memory_run,memory_save'
     cmd[3:3]=['-e',str(app/'node_modules/repl-memory/examples/shop.ts')]
  else:
   (app/'opencode.json').write_text(json.dumps(dict(plugin=['./node_modules/repl-memory/opencode.mjs'],enabled_providers=['lab'],provider={'lab':dict(npm='@ai-sdk/openai-compatible',name='lab',options=dict(baseURL=url,apiKey='dummy'),models={'demo':dict(name='Demo')})})))
   cmd=['opencode','run','--format','json','-m','lab/demo','Sum rows']
  for i in [3,10]:
   env['SHOP_DAY']='1' if i==3 else '2'
   (app/'data.json').write_text(json.dumps(dict(rows=[i,4],limit=1)))
   subprocess.run(cmd,cwd=app,env=env,check=True,timeout=140,stdout=subprocess.DEVNULL)
  assert len(codes)==2 and codes[-1]==('memory_run' if host in ['loop','shop'] else 'reuse(0)') and results==['7','14'],(codes,results)
  print(host,'PASS',results)
