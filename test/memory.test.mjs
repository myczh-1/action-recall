import {test,after} from 'node:test'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import {execFileSync} from 'node:child_process'
import {begin,capture,use,replay,read} from '../lib/memory.mjs'
const tmp=fs.mkdtempSync(path.join(os.tmpdir(),'rm-test-'))
process.env.HOME=tmp
after(()=>fs.rmSync(tmp,{recursive:true,force:true}))
const dir=key=>{const p=path.join(tmp,key);fs.mkdirSync(p);return p}
const cli=(cwd,...args)=>execFileSync(process.execPath,[path.resolve('cli.mjs'),...args],{cwd,encoding:'utf8'})
const code="console.log(JSON.parse(require('fs').readFileSync('data.json','utf8')).n)"
test('opt-in, two replays, changed data and CLI',async()=>{
 const p=dir('a'),data=path.join(p,'data.json')
 fs.writeFileSync(data,'{"n":1}')
 assert.equal(begin(p,'n'),null)
 cli(p,'on','data')
 assert.equal(begin(p,'统计订单数。只输出整数。').label,'统计订单数。只输出整数')
 assert.notEqual(begin(p,'统计总金额。只输出整数。').label,begin(p,'统计订单数。只输出整数。').label)
 const t=begin(p,'n')
 assert.equal(await use(t,code),null)
 assert.equal(await capture(t,code,'2'),false)
 assert.equal(await capture(t,code,'1'),true)
 fs.writeFileSync(data,'{"n":0}')
 const next=begin(p,'n')
 assert.match(next.hint,/reuse/)
 assert.equal(await use(next,'reuse(0)'),'0')
 const e=JSON.parse(cli(p,'export')).entries[0]
 assert.equal(e.uses,1)
 assert.equal(begin(dir('b'),'n'),null)
 cli(p,'off')
 assert.match(await use(next,'reuse(0)'),/unavailable/)
 cli(p,'remove',e.id)
 assert.equal(read(p).entries.length,0)
})
test('unavailable modules, multiple prints, unsupported paths and time limit',async()=>{
 const p=dir('sandbox')
 fs.writeFileSync(path.join(p,'data.json'),'{}')
 for(const src of ["require('child_process')","console.log(1);console.log(2)","require('fs').readFileSync('../x')","console.log(process.env)","while(true){}"])assert.equal(await replay(p,'data',src),null)
})
test('real manifest paths, changes and symlink refusal',async()=>{
 const p=dir('manifest')
 const src="const f=require('node:fs');console.log(f.readdirSync('packages',{withFileTypes:true}).filter(x=>x.isDirectory()).map(x=>JSON.parse(f.readFileSync(require('path').join('packages',x.name,'package.json'),'utf8'))).length)"
 for(const [i,name] of ['a','b'].entries()){
  const d=path.join(p,'packages',name)
  fs.mkdirSync(d,{recursive:true});fs.writeFileSync(path.join(d,'package.json'),'{}')
  assert.equal(await replay(p,'packages',src),String(i+1))
 }
 fs.symlinkSync(p,path.join(p,'packages','bad'),'dir')
 await assert.rejects(replay(p,'packages',src))
})
test('stable selection under list changes, stale id refused',async()=>{
 const p=dir('order')
 cli(p,'on','data');fs.writeFileSync(path.join(p,'data.json'),'{"n":7}')
 const t=begin(p,'first');await use(t,code);await capture(t,code,'7')
 const a=begin(p,'second'),other=code.replace('.n)', '.n+1)')
 await use(a,other);await capture(a,other,'8')
 assert.equal(await use(a,'reuse(0)'),'7')
 cli(p,'clear','--yes')
 assert.match(await use(a,'reuse(0)'),/unavailable/)
})
test('several cells reuse current input, not a prior preview',async()=>{
 const p=dir('cells'),f=path.join(p,'data.json')
 fs.writeFileSync(f,'{"n":3}')
 cli(p,'on','data')
 const t=begin(p,'metric')
 for(const [src,output,match] of [["const a=JSON.parse(require('fs').readFileSync('data.json')).n;console.log('preview')",'preview',false],['const b=a+2','',false],['console.log(b*2)','10',true]]){
   await use(t,src)
   assert.equal(await capture(t,src,output),match)
 }
 fs.writeFileSync(f,'{"n":5}')
 assert.equal(await use(begin(p,'metric'),'reuse(0)'),'14')
})
test('workflow checks every permission before access and re-fetches JSON',async()=>{
 const {workflow,menuFor}=await import('../lib/workflow.mjs')
 const cwd=dir('flows'),names=['orders','refunds'],values={orders:50,refunds:11}
 const calls=[]
 const ctx={cwd,tools:names.map(name=>({name})),async executeTool(name){
   calls.push(name)
   return {result:{content:[{type:'text',text:JSON.stringify(values[name])}]}}
 }}
 const plan={names,label:'net',code:'console.log(data.orders-data.refunds)'}
 cli(cwd,'on','tools',...names)
 await assert.rejects(workflow(ctx,{...plan,names:['orders','other']},true))
 assert.deepEqual(calls,[])
 assert.equal(await workflow(ctx,plan,true),'39')
 assert.deepEqual(calls,names)
 assert.equal(await workflow(ctx,plan,true),'39')
 assert.equal(read(cwd).entries[0].uses,0)
 calls.length=0
 values.orders=90
 const saved=menuFor(cwd,new Set(names))[0]
 assert.equal(await workflow(ctx,saved,false),'79')
 assert.deepEqual(calls,names)
 assert.equal(read(cwd).entries[0].uses,1)
 ctx.executeTool=async()=>({isError:true,result:{content:[]}})
 await assert.rejects(workflow(ctx,saved,false))
 cli(cwd,'off')
 await assert.rejects(workflow(ctx,saved,false))
 assert.equal(menuFor(cwd,new Set(names)).length,0)
})
test('filter on host exposure and allowlist before taking three newest workflows',async()=>{
 const {menuFor,callableNames}=await import('../lib/workflow.mjs')
 const {write}=await import('../lib/memory.mjs')
 const cwd=dir('routing')
 const tools=['direct','codemode','deferred','hidden','model-only','direct','direct'].map((exposure,i)=>({name:'t'+i,exposure}))
 const available=callableNames(tools,['t0','t3','t4','t6'])
 assert.deepEqual([...available],['t0','t1','t2','t6'])
 const {workflow}=await import('../lib/workflow.mjs')
 const ctx={cwd,tools,async executeTool(){return {result:{content:[{type:'text',text:'1'}]}}}}
 write(cwd,{mode:'tools',allowed:tools.map(t=>t.name),entries:[]})
 for(const [id,names] of [['t0'],['t1'],['t2'],['t0','t2'],['t3'],['t4'],['t0','t5'],['t6']].entries()){
   await workflow(ctx,{names,label:String(id),code:'console.log(1)'},true)
 }
 cli(cwd,'on','tools','t0','t1','t2','t3','t4','t5')
 assert.deepEqual(menuFor(cwd,available).map(e=>e.label),['3','2','1'])
 assert.deepEqual(menuFor(cwd,new Set()),[])
})

test('corrupt, altered, legacy and future stores fail closed without rewriting',async()=>{
 const {menuFor}=await import('../lib/workflow.mjs')
 const {createHash}=await import('node:crypto')
 const cwd=dir('corrupt')
 cli(cwd,'on','data')
 fs.writeFileSync(path.join(cwd,'data.json'),'{"n":7}')
 const t=begin(cwd,'first')
 await use(t,code)
 assert.equal(await capture(t,code,'7'),true)
 const turn=begin(cwd,'repeat'),s=read(cwd)
 const file=path.join(tmp,'.repl-memory',createHash('sha256').update(fs.realpathSync(cwd)).digest('hex')+'.json')
 for(const raw of ['{','null',JSON.stringify({...s,format:undefined}),JSON.stringify({...s,format:42}),
   JSON.stringify({...s,runtime:'0'}),JSON.stringify({...s,entries:[null]}),
   JSON.stringify({...s,entries:[{...s.entries[0],code:'console.log(123)'}]})]){
  fs.writeFileSync(file,raw)
  assert.equal(begin(cwd,'test'),null)
  assert.deepEqual(menuFor(cwd,new Set()),[])
  assert.match(await use(turn,'reuse(0)'),/unavailable/)
  assert.equal(fs.readFileSync(file,'utf8'),raw)
 }
 const backup=cli(cwd,'archive','--yes').trim().slice('Backup: '.length)
 assert.equal(JSON.parse(fs.readFileSync(backup)).entries[0].code,'console.log(123)')
 assert.equal(read(cwd).mode,'off')
})

test('tool replay handles size changes, rejects drift and never counts failed reads',async()=>{
 const {workflow,menuFor}=await import('../lib/workflow.mjs')
 const cwd=dir('drift')
 cli(cwd,'on','tools','sales')
 let rows=[[4,7]]
 const ctx={cwd,tools:[{name:'sales'}],async executeTool(){
  return {result:{content:[{type:'text',text:JSON.stringify(rows)}]}}
 }}
 const plan={names:['sales'],label:'sum',code:'console.log(data.sales.reduce((s,r)=>s+r[1],0))'}
 assert.equal(await workflow(ctx,plan,true),'7')
 const [saved]=menuFor(cwd,new Set(plan.names))
 rows=Array(50000).fill([1,2])
 assert.equal(await workflow(ctx,saved,false),'100000')
 for(rows of [[[4,'7']],[[4]],[[4,null]],[[4,7],[5]],{total:7},Array(400000).fill([1,2])]){
  await assert.rejects(workflow(ctx,saved,false),/Input shape changed|Invalid tool result/)
 }
 assert.equal(read(cwd).entries[0].uses,1)
 rows=[]
 assert.equal(await workflow(ctx,saved,false),'0')
})
