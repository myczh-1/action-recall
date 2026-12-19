import {Type} from 'typebox'
import fs from 'node:fs'
export default function(pi){
 const {data,labels}=JSON.parse(fs.readFileSync('/lab/fixture.json','utf8'))
 for(const name of Object.keys(data))pi.registerTool({name,label:name,description:labels[name]+'，返回今天全部网点的整数数组 JSON 文本。',
 parameters:Type.Object({}),async execute(id){
 fs.appendFileSync('/lab/access',JSON.stringify([id,name])+'\n')
 return {content:[{type:'text',text:JSON.stringify(data[name])}],details:{}}
 }})
}
