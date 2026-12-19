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
