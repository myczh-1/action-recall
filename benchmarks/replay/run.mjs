import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'
import assert from 'node:assert/strict'
import {workflow,menuFor} from '../../lib/workflow.mjs'
import {write} from '../../lib/memory.mjs'

const root=fs.mkdtempSync(path.join(os.tmpdir(),'recall-audit-'))
process.env.HOME=root
const counts={}
try {
 for(const {plan,start,initial,tests,ref} of JSON.parse(fs.readFileSync(0,'utf8'))){
  const cwd=fs.mkdtempSync(path.join(root,'case-'))
  let input=start, calls=[]
  const ctx={cwd,tools:plan.names.map(name=>({name})),async executeTool(name){
   calls.push(name)
   return {result:{content:[{type:'text',text:JSON.stringify(input[name])}]}}
  }}
  write(cwd,{mode:'tools',allowed:plan.names,entries:[]})
  assert.equal(await workflow(ctx,plan,true),String(initial))
  const [saved]=menuFor(cwd,new Set(plan.names))
  for(const [kind,data,expected] of tests){
   input=data
   calls=[]
   let result
   try {result=await workflow(ctx,saved,false)}
   catch(error){
    if(!['Invalid calculation','Input shape changed'].includes(error.message))throw error
   }
   const outcome=result===undefined?'rejected':expected===null?'unchecked':result===String(expected)?'correct':'wrong'
   const key=kind+' '+outcome
   counts[key]=(counts[key]??0)+1
   if(expected===null)assert.equal(outcome,"rejected",ref+" "+kind)
   if(expected!==null){
    assert.deepEqual(calls,plan.names)
    assert.equal(result,String(expected),ref+' '+kind)
   }
   if(kind==='paired')console.log(ref,plan.names[0],initial,'->',result)
  }
 }
 console.log(counts)
} finally {fs.rmSync(root,{recursive:true,force:true})}
