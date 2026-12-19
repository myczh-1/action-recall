import {read,write,evaluate} from './memory.mjs'
import {createHash} from 'node:crypto'

export function callableNames(tools,active){
  return new Set(tools.filter(t=>t.exposure==='codemode'||t.exposure==='deferred'||
    (t.exposure==='direct'&&active.includes(t.name))).map(t=>t.name))
}

export function menuFor(cwd,available){
  const s=read(cwd)
  return s.mode==='tools'?s.entries.filter(e=>e.mode==='tools'&&e.names.every(n=>s.allowed.includes(n)&&available.has(n))).slice(-3).reverse():[]
}

export async function workflow(ctx,plan,save){
  const {cwd}=ctx
  const {names,label,code}=plan
  if(!names.length||names.length>8||new Set(names).size!==names.length||!label.trim()||label.length>160||code.length>8192)throw Error('Invalid plan')
  function check(){
    const s=read(cwd)
    if(s.mode!=='tools'||!names.every(n=>s.allowed.includes(n)&&!n.startsWith('memory_')&&ctx.tools.some(t=>t.name===n)))throw Error('Unavailable')
    if(!save&&!s.entries.some(e=>e.id===plan.id))throw Error('Removed')
    return s
  }
  const data=Object.create(null)
  let size=0
  for(const n of names){
    check()
    const r=await ctx.executeTool(n,{})
    const parts=r.result.content
    if(r.isError||parts.length!==1||parts[0].type!=='text'||(size+=Buffer.byteLength(parts[0].text))>2097152)throw Error('Invalid tool result')
    data[n]=JSON.parse(parts[0].text)
  }
  const input={files:{},dirs:[],data}
  const value=await evaluate(input,code)
  if(value===null||save&&value!==await evaluate(input,code))throw Error('Invalid calculation')
  const s=check()
  const id=createHash('sha256').update(JSON.stringify([names,label,code])).digest('hex').slice(0,12)
  const hit=s.entries.find(e=>e.id===id)
  if(hit && save)return value
  if(hit)hit.uses++
  else if(save&&s.entries.length<48)s.entries.push({mode:'tools',id,label,names,code,uses:0})
  else return value+' (not saved)'
  write(cwd,s)
  return value
}
