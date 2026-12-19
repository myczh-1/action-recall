#!/usr/bin/env node
import {read,write} from './lib/memory.mjs'
const cwd=process.cwd(),state=read(cwd)
const [cmd,arg]=process.argv.slice(2)
if(cmd==='on'&&['packages','data'].includes(arg))state.mode=arg
else if(cmd==='off')state.mode='off'
else if(cmd==='list'||!cmd){
  console.log('Mode:',state.mode)
  for(const {id,label,uses,mode} of state.entries)console.log(id,mode,uses,JSON.stringify(label))
  process.exit(0)
}else if(cmd==='export'){console.log(JSON.stringify(state,null,2));process.exit(0)}
else if(cmd==='remove'&&state.entries.some(e=>e.id===arg))state.entries=state.entries.filter(e=>e.id!==arg)
else if(cmd==='clear'&&arg==='--yes')state.entries=[]
else{console.error('repl-memory on packages|data / off / list / remove ID / export / clear --yes');process.exit(1)}
write(cwd,state)
console.log('Mode:',state.mode,'Entries:',state.entries.length)
