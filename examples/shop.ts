import {Type} from 'typebox'
import type {ExtensionAPI} from '@earendil-works/pi-coding-agent'

// Synthetic read-only feeds. Change the sample between sessions with SHOP_DAY=2.
export default function(pi:ExtensionAPI){
  const day=process.env.SHOP_DAY==='2'?1:0
  const feeds={orders:[[20,10],[30,15]],refunds:[[2,1],[3,2]],costs:[[10,10],[12,14]]}
  for(const [name,values] of Object.entries(feeds)){
    pi.registerTool({name,label:name,description:'Today’s '+name+' as a JSON array, one amount per shop.',
      parameters:Type.Object({}),
      async execute(){return {content:[{type:'text' as const,text:JSON.stringify(values[day])}],details:{}}}
    })
  }
}
