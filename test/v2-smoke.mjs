import plugin from '../opencode.mjs'
import assert from 'node:assert/strict'
import fs from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {write} from '../lib/memory.mjs'
const tmp=fs.mkdtempSync(join(tmpdir(),'action-recall-v2-'))
if(!process.env.REPL_TEST_CHILD){
 const r=Bun.spawnSync([process.execPath,import.meta.path],{env:{...process.env,HOME:tmp,REPL_TEST_CHILD:'1'},stdout:'inherit',stderr:'inherit'})
 fs.rmSync(tmp,{recursive:true,force:true})
 process.exit(r.exitCode)
}
write(tmp,{mode:'data',entries:[]})
let tool;const hooks={}
const close=await plugin.setup({location:{directory:tmp},tool:{transform:cb=>cb({list:()=>[],add:t=>tool=t})},session:{hook:(k,cb)=>hooks[k]=cb}})
try{
 for(let i=1;i<=2;i++){
  const sessionID='v2-'+i
  const input={messages:[{role:'user',content:'sum rows'}],system:[],tools:{},sessionID}
  hooks.context(input)
  fs.writeFileSync(join(tmp,'data.json'),JSON.stringify({rows:[i,6]}))
  const code=i===1?"console.log(JSON.parse(require('fs').readFileSync('data.json','utf8')).rows.reduce((a,b)=>a+b))":"reuse(0)"
  if(i===2)assert.match(JSON.stringify(input.system),/reuse\(/)
  const r=await tool.execute({code},{sessionID})
  console.log(r.content)
  assert.equal(String(r.content).trim(),String(i+6))
 }
}finally{await close();fs.rmSync(tmp,{recursive:true,force:true})}
