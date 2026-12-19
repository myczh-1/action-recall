import {z} from 'zod'
import {begin,use} from './memory.mjs'
import {fileHint,saveCalculation,saveDescription} from './file-tools.mjs'

export async function fileTools({directory}){
  const turns=new Map()
  return {
    'chat.message':async({sessionID},output)=>{
      const prompt=output.parts.filter(p=>p.type==='text'&&!p.synthetic).map(p=>p.text).join('\n')
      turns.set(sessionID,begin(directory,prompt))
    },
    'experimental.chat.system.transform':async({sessionID},output)=>{
      const turn=turns.get(sessionID)
      if(turn)output.system.push(fileHint(turn))
    },
    event:async({event})=>{
      if(event.type==='session.deleted')turns.delete(event.properties.info.id)
      if(event.type==='server.instance.disposed')turns.clear()
    },
    tool:{
      memory_save:{
        description:saveDescription,
        args:{code:z.string().max(8192)},
        execute:({code},ctx)=>saveCalculation(turns.get(ctx.sessionID),code)
      },
      memory_run:{
        description:'Recalculate a listed metric on current input. Use its zero-based index.',
        args:{index:z.number().int().min(0).max(2)},
        async execute({index},ctx){
          const turn=turns.get(ctx.sessionID)
          if(!turn)return 'Memory disabled.'
          return await use(turn,'reuse('+index+')')??'Unavailable'
        }
      }
    }
  }
}
