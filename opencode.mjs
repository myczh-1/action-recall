import v2 from './oc/src/index.mjs'
import {BunReplRuntime} from './oc/src/bun-repl.mjs'
import {begin,capture,use} from './lib/memory.mjs'
import {z} from 'zod'

// OpenCode 1.x has add-on tools, but no v2 catalog transformer.
async function server({directory},options){
  if(options?.mode==='loop'){
    const {fileTools}=await import('./lib/opencode-loop.mjs')
    return fileTools({directory})
  }
  const sessions=new Map()
  function get(id){
    if(!sessions.has(id))sessions.set(id,{})
    return sessions.get(id)
  }
  return {
    'chat.message':async({sessionID},output)=>{
      const prompt=output.parts.filter(p=>p.type==='text'&&!p.synthetic).map(p=>p.text).join('\n')
      get(sessionID).turn=begin(directory,prompt)
    },
    'experimental.chat.system.transform':async({sessionID},output)=>{
      const hint=get(sessionID).turn?.hint
      if(hint)output.system.push(hint)
    },
    event:async({event})=>{
      if(event.type==='session.deleted'){
        const id=event.properties.info.id
        await sessions.get(id)?.runtime?.close()
        sessions.delete(id)
      }
      if(event.type==='server.instance.disposed'){
        await Promise.allSettled([...sessions.values()].map(s=>s.runtime?.close()))
        sessions.clear()
      }
    },
    tool:{
      codemode:{
        description:'Execute persistent JavaScript. Use console.log for results. Synchronous node:fs reads are supported.',
        args:{code:z.string()},
        async execute({code},ctx){
          const state=get(ctx.sessionID),turn=state.turn
          const hit=await use(turn,code)
          if(hit!==null)return hit
          state.runtime??=new BunReplRuntime({cwd:directory,bunBin:process.env.OPENCODE_REPL_BUN_BIN||process.execPath})
          const result=await state.runtime.execute(code,{signal:ctx.abort})
          if(!result.isError)await capture(turn,code,result.content)
          return typeof result.content==='string'?result.content:result.content.map(p=>p.text||'').join('\n')
        }
      }
    }
  }
}
export default {id:'action-recall',setup:v2.setup,server}
