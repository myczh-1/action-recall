import {readFileSync} from 'node:fs'
const sum=a=>a.reduce((x,y)=>x+y,0)
function check([lap,t,_,raw]){
 const [x,z]=Object.values(raw),alt=lap===3
 switch(t){
 case 0:{
  const returns=new Map()
  for(const [id,n] of z)returns.set(id,(returns.get(id)||0)+n)
  return sum(x.map(([id,n,p])=>p*(alt?(returns.has(id)?n:0):n-(returns.get(id)||0))))
 }
 case 1:{
  const stock=new Map()
  for(const [id,n] of x)stock.set(id,(stock.get(id)||0)+n)
  return sum(z.map(([id,m])=>Math.max(0,m-(stock.get(id)||0))).filter(Boolean).map(n=>alt?1:n))
 }
 case 2:{
  const closed=new Set()
  for(const [id,status] of x)if(!z.includes(id)){
   if(status)closed.add(id)
   else if(!alt)closed.delete(id)
  }
  return closed.size
 }
 case 3:{
  let last=0,n=0
  for(const [id,a,b] of x.sort((u,v)=>u[1]-v[1]))if(!z.includes(id)){
    n+=alt?b-a:Math.max(0,b-Math.max(last,a));last=Math.max(b,last)
  }
  return n
 }
 case 4:{
  const queue=[...z],seen=new Set(z)
  while(queue.length){
   const u=queue.shift()
   for(const [a,b] of x)if(a===u&&!seen.has(b)){
    seen.add(b);if(!alt)queue.push(b)
   }
  }
  return seen.size-z.length
 }
 case 5:{
  const mask={}
  for(const [id,c] of x)if(!z.includes(id))mask[id]=(mask[id]||0)|(1<<c)
  return Object.values(mask).filter(m=>Boolean(m&(m-1))!==alt).length
 }
 }
}
const tasks=JSON.parse(readFileSync(0,'utf8'))
for(const [i,row] of tasks.entries())if(check(row)!==row[4])throw Error('Mismatch '+i)
console.log('Reference checks passed:',tasks.length)
