import {readFileSync} from 'node:fs'
for(const [lap,t,_,raw,key] of JSON.parse(readFileSync(0,'utf8'))){
 const [rows,exclude]=Object.values(raw).map(a=>a.filter(v=>!Array.isArray(v)||v.every(Number.isInteger)))
 const counts=new Map(),res=new Set()
 if(t===0){
  for(const [id,n] of exclude)counts.set(id,(counts.get(id)||0)+n)
  for(const [id,q,p] of rows)if(counts.has(id)&&(q-counts.get(id))*p>40)res.add(id)
 }
 if(t===1){
  for(const [id,n] of rows)counts.set(id,(counts.get(id)||0)+n)
  for(const [id,n] of exclude)if((counts.get(id)||0)<n)res.add(id)
 }
 if(t===2)for(const [id,status] of rows)if(status||exclude.includes(id))res.delete(id);else res.add(id)
 if(t===3){
  for(const [id,a,b] of rows)if(!exclude.includes(id)){
   for(let m=a;m<b;m++){
    if(counts.has(m)){res.add(id);res.add(counts.get(m))}
    counts.set(m,id)
   }
  }
 }
 if(t===4){
  const seen=new Set()
  function visit(v){
   if(seen.has(v))return
   seen.add(v)
   if(!exclude.includes(v))res.add(v)
   for(const [i,j] of rows)if(i===v)visit(j)
  }
  exclude.forEach(visit)
 }
 if(t===5)for(const [id,c] of rows)if(!exclude.includes(id)){
  if(counts.has(id)&&counts.get(id)!==c)res.add(id)
  counts.set(id,c)
 }
 if(JSON.stringify([...res].sort((a,b)=>a-b))!==key)throw Error('Incorrect list '+lap+' '+t)
}
console.log('List reference validated')
