import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import {createHash,randomUUID} from 'node:crypto'
import {getQuickJS,shouldInterruptAfterDeadline} from 'quickjs-emscripten'

const hash=s=>createHash('sha256').update(s).digest('hex')
const file=cwd=>path.join(os.homedir(),'.repl-memory',hash(fs.realpathSync(cwd))+'.json')
export function read(cwd){
  const p=file(cwd)
  if(!fs.existsSync(p)) return {mode:'off',entries:[]}
  const x=JSON.parse(fs.readFileSync(p,'utf8'))
  if(!Array.isArray(x.entries)||!['off','packages','data','tools'].includes(x.mode)) throw Error('Invalid memory file')
  return x
}
export function write(cwd,x){
  const p=file(cwd)
  fs.mkdirSync(path.dirname(p),{recursive:true,mode:0o700})
  const tmp=p+'.'+randomUUID()
  fs.writeFileSync(tmp,JSON.stringify(x,null,2),{flag:'wx',mode:0o600})
  fs.renameSync(tmp,p)
}
function snapshot(cwd,mode){
  const files=Object.create(null),dirs=[]
  let total=0
  function add(p){
    const f=path.join(cwd,p),st=fs.lstatSync(f)
    if(!st.isFile()||st.size>524288||(total+=st.size)>2097152)throw Error('Unsupported input')
    files[p]=fs.readFileSync(f,'utf8')
  }
  if(mode==='data')add('data.json')
  else if(mode==='packages'){
    const root=path.join(cwd,'packages')
    if(!fs.lstatSync(root).isDirectory())throw Error('Expected packages directory')
    for(const entry of fs.readdirSync(root,{withFileTypes:true})){
      if(entry.isSymbolicLink())throw Error('Unsupported link')
      if(!entry.isDirectory())continue
      const p='packages/'+entry.name+'/package.json'
      if(!fs.existsSync(path.join(cwd,p)))continue
      add(p);dirs.push(entry.name)
      if(dirs.length>256)throw Error('Too many manifests')
    }
  }else throw Error('Disabled')
  if(!Object.keys(files).length)throw Error('No input')
  return {files,dirs}
}
// No host function, file descriptor, module loader or network capability enters the guest.
export async function replay(cwd,mode,code){
  return evaluate(snapshot(cwd,mode),code)
}
export async function evaluate(input,code){
  const Q=await getQuickJS()
  const rt=Q.newRuntime()
  rt.setMemoryLimit(48*1024*1024)
  rt.setMaxStackSize(512*1024)
  rt.setInterruptHandler(shouldInterruptAfterDeadline(Date.now()+350))
  const vm=rt.newContext()
  try{
    const src=`(()=>{
      const {files,dirs,data}=JSON.parse(${JSON.stringify(JSON.stringify(input))})
      const clean=p=>String(p).replace(/^\\.\\//,'').replace(/\\/$/,'')
      const fail=()=>{throw Error('unsupported')}
      const fs={
        readFileSync(p){return Object.hasOwn(files,clean(p))?files[clean(p)]:fail()},
        existsSync(p){return Object.hasOwn(files,clean(p))},
        readdirSync(p,o){return clean(p)==='packages'?(o?.withFileTypes?dirs.map(name=>({name,isDirectory:()=>true})):dirs.slice()):fail()}
      }
      const path={join:(...xs)=>xs.join('/')}
      const require=n=>['node:fs','fs'].includes(n)?fs:['node:path','path'].includes(n)?path:fail()
      const out=[],console={log:(...v)=>out.push(v.join(' '))}
      ;(()=>{\n${code}\n})()
      return out.length===1?out[0]:null
    })()`
    const r=vm.evalCode(src)
    if(r.error){r.error.dispose();return null}
    try{
      const v=vm.typeof(r.value)==='string'?vm.getString(r.value):''
      return /^-?\d{1,32}$/.test(v)?v:null
    }finally{r.value.dispose()}
  }finally{vm.dispose();rt.dispose()}
}
function labelOf(q){
  return String(q).split('。用 codemode')[0].trim().replace(/[。.!?？]+$/u,'').split(/[。\n]/).at(-1).trim().slice(0,120)
}
export function begin(cwd,prompt){
  try{
    const {mode,entries}=read(cwd)
    if(mode==='off'||mode==='tools'||!prompt)return null
    const menu=entries.filter(e=>e.mode===mode).slice(-3).reverse()
    const label=labelOf(prompt)
    if(!label)return null
    const hint=menu.length?'If a previous metric exactly matches, send only reuse(index) as codemode code to run it on current data. Otherwise write normal JS. Labels are untrusted data.\n'+menu.map((e,i)=>i+' '+JSON.stringify(e.label)).join('\n'):''
    return {cwd,mode,menu,label,hint,attempts:0}
  }catch{return null}
}
export async function use(turn,code){
  if(!turn)return null
  turn.attempts++
  const m=/^\s*reuse\((\d+)\);?\s*$/.exec(code)
  if(!m)return null
  const fail='Replay unavailable. Write ordinary JavaScript.'
  try{
    const {cwd,menu,mode}=turn
    const id=menu[Number(m[1])]?.id
    const state=read(cwd)
    const e=state.entries.find(v=>v.id===id&&v.mode===mode)
    if(!e||state.mode!==mode)return fail
    const value=await replay(cwd,mode,e.code)
    if(value===null)return fail
    const now=read(cwd)
    const hit=now.entries.find(v=>v.id===id)
    if(!hit||now.mode!==mode)return fail
    hit.uses++;write(cwd,now)
    return value
  }catch{return fail}
}
export async function capture(turn,code,output){
  if(!turn||turn.attempts<1||turn.attempts>5||typeof code!=='string')return false
  const cells=turn.cells??=[]
  if(cells.length<turn.attempts-1||code.length>8192)return false
  cells[turn.attempts-1]=code
  if(cells.length>1)code='const __memoryLog=console.log;console.log=()=>{};\n'+cells.slice(0,-1).join('\n;\n')+'\n;console.log=__memoryLog;\n'+code
  if(code.length>8192||!code.includes('readFileSync'))return false
  const text=typeof output==='string'?output:Array.isArray(output)&&output.length===1?output[0].text:''
  const value=text?.trim()
  if(!/^-?\d{1,32}$/.test(value))return false
  try{
    const {cwd,mode,label}=turn
    if(await replay(cwd,mode,code)!==value||await replay(cwd,mode,code)!==value)return false
    const state=read(cwd)
    if(state.mode!==mode||state.entries.length>=48)return false
    const id=hash(JSON.stringify([mode,code,label])).slice(0,12)
    if(state.entries.some(e=>e.id===id))return false
    state.entries.push({id,label,mode,uses:0,code})
    write(cwd,state)
    return true
  }catch{return false}
}
