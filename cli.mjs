#!/usr/bin/env node
import {archive,read,write} from './lib/memory.mjs'
const cwd=process.cwd()
const [cmd,arg]=process.argv.slice(2)
if(cmd==='archive'&&arg==='--yes'){
  console.log('Backup:',archive(cwd))
  process.exit(0)
}
let state
try{state=read(cwd)}catch{
  console.error('Unreadable or incompatible memory. Preserve it with action-recall archive --yes, then enable again.')
  process.exit(1)
}
if(cmd==='on'&&['packages','data'].includes(arg))state.mode=arg
else if(cmd==='on'&&arg==='tools'&&process.argv[4]){
  const names=process.argv.slice(4)
  if(!names.every(n=>/^[a-zA-Z][a-zA-Z0-9_]*$/.test(n)&&!n.startsWith('memory_')))throw Error('Use read-only JSON tool names')
  state.mode='tools';state.allowed=[...new Set(names)]
}
else if(cmd==='off')state.mode='off'
else if(cmd==='list'||!cmd){
  console.log('Mode:',state.mode)
  for(const {id,label,uses,mode} of state.entries)console.log(id,mode,uses,JSON.stringify(label))
  process.exit(0)
}else if(cmd==='export'){console.log(JSON.stringify(state,null,2));process.exit(0)}
else if(cmd==='remove'&&state.entries.some(e=>e.id===arg))state.entries=state.entries.filter(e=>e.id!==arg)
else if(cmd==='clear'&&arg==='--yes')state.entries=[]
else{console.error('action-recall on packages|data or on tools NAME ... / off / list / remove ID / export / clear --yes');process.exit(1)}
write(cwd,state)
console.log('Mode:',state.mode,'Entries:',state.entries.length)
