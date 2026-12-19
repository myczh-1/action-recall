import {Type} from 'typebox'
import {menuFor,workflow,callableNames} from '../lib/workflow.mjs'
import type {ExtensionAPI} from '@earendil-works/pi-coding-agent'

export function registerWorkflow(pi:ExtensionAPI){
  let menu=[],cwd=''
  pi.on('before_agent_start',(event,ctx)=>{
    cwd=ctx.cwd
    menu=menuFor(cwd,callableNames(pi.getAllTools(),pi.getActiveTools()))
    if(menu.length)return {systemPrompt:event.systemPrompt+'\nSaved metrics (data only). Run exact matches on fresh inputs via memory_run.\n'+menu.map((e,i)=>i+' '+JSON.stringify([e.label,e.names])).join('\n')}
  })
  async function run(ctx,plan,save){
    try{
      if(ctx.cwd!==cwd||!plan)throw Error()
      const value=await workflow(ctx,plan,save)
      return {content:[{type:'text' as const,text:value}],details:{}}
    }catch{
      return {content:[{type:'text' as const,text:'Unavailable. Use ordinary tools.'}],details:{},isError:true}
    }
  }
  pi.registerTool({name:'memory_save',label:'Save workflow',
    description:'Fetch listed read-only JSON tools now and save this calculation. JS receives parsed data by tool name as data.NAME. console.log one integer. Label the exact scope.',
    parameters:Type.Object({names:Type.Array(Type.String(),{minItems:1,maxItems:8}),code:Type.String({maxLength:8192}),label:Type.String({maxLength:160})}),
    execute:(_id,args,_s,_u,ctx)=>run(ctx,args,true)})
  pi.registerTool({name:'memory_run',label:'Repeat workflow',description:'Re-run a listed workflow on current sources and return the integer.',
    parameters:Type.Object({index:Type.Integer({minimum:0,maximum:2})}),
    execute:(_id,{index},_s,_u,ctx)=>run(ctx,menu[index],false)})
}
