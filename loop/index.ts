import {registerWorkflow} from './tools.ts'
import { Type } from 'typebox'
import { resolve } from 'node:path'
import { begin, use, read } from '../lib/memory.mjs'
import { fileHint,saveDescription,saveCalculation } from '../lib/file-tools.mjs'
import type { ExtensionAPI } from '@earendil-works/pi-coding-agent'

export default function memoryTools(pi: ExtensionAPI) {
  let mode
  try{mode=read(process.cwd()).mode}catch{return}
  if(mode==='tools')return registerWorkflow(pi)
  let turn:ReturnType<typeof begin>
  const result=(text:string)=>({content:[{type:'text' as const,text}],details:{}})
  pi.on('before_agent_start',(event,ctx)=>{
    turn=begin(resolve(ctx.cwd),event.prompt)
    if(!turn)return
    return {systemPrompt:event.systemPrompt+fileHint(turn)}
  })
  pi.registerTool({
    name:'memory_run',label:'Run saved calculation',
    description:'Recalculate a listed metric on current input. Use its zero-based index.',
    parameters:Type.Object({index:Type.Integer({minimum:0,maximum:2})}),
    async execute(_id,{index},_signal,_update,ctx){
      if(!turn||turn.cwd!==resolve(ctx.cwd))return result('Memory disabled.')
      return result(await use(turn,'reuse('+index+')')??'Unavailable')
    }
  })
  pi.registerTool({
    name:'memory_save',label:'Calculate and save',
    description:saveDescription,
    parameters:Type.Object({code:Type.String({maxLength:8192})}),
    async execute(_id,{code},_signal,_update,ctx){
      const t=turn
      if(!t||t.cwd!==resolve(ctx.cwd))return result('Memory disabled.')
      return result(await saveCalculation(t,code))
    }
  })
}
