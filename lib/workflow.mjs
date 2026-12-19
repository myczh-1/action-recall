import {read,write,evaluate} from './memory.mjs'
import {createHash} from 'node:crypto'

// Compact fingerprint for homogeneous arrays of scalars, tuples or flat records.
function shape(value){
  const kind=v=>v===null?'null':Array.isArray(v)?'array':typeof v
  function row(v){
    if(Array.isArray(v))return v.map(kind)
    if(kind(v)==='object')return Object.keys(v).sort().map(k=>[k,kind(v[k])])
    return kind(v)
  }
  const sample=Array.isArray(value)?row(value[0]):row(value)
  if(Array.isArray(value)&&value.some(v=>JSON.stringify(row(v))!==JSON.stringify(sample)))throw Error('Input shape changed')
  return createHash('sha256').update(JSON.stringify([kind(value),sample])).digest('hex')
}

export function callableNames(tools,active){
  return new Set(tools.filter(t=>t.exposure==='codemode'||t.exposure==='deferred'||
    (t.exposure==='direct'&&active.includes(t.name))).map(t=>t.name))
}

export function menuFor(cwd,available){
  let s
  try{s=read(cwd)}catch{return []}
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
  const shapes=names.map(n=>shape(data[n]))
  if(!save&&names.some((n,i)=>!(Array.isArray(data[n])&&!data[n].length)&&shapes[i]!==plan.shapes[i]))throw Error('Input shape changed')
  const input={files:{},dirs:[],data}
  const value=await evaluate(input,code)
  if(value===null||save&&value!==await evaluate(input,code))throw Error('Invalid calculation')
  const s=check()
  const id=createHash('sha256').update(JSON.stringify([names,label,code,save?shapes:plan.shapes])).digest('hex').slice(0,12)
  if(!save&&id!==plan.id)throw Error('Invalid plan')
  const hit=s.entries.find(e=>e.id===id)
  if(hit && save)return value
  if(hit)hit.uses++
  else if(save&&s.entries.length<48)s.entries.push({mode:'tools',id,label,names,code,shapes,uses:0})
  else return value+' (not saved)'
  write(cwd,s)
  return value
}
