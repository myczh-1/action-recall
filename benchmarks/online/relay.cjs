const lines=require('readline').createInterface({input:process.stdin})
let pending
lines.on('line',s=>{const [status,body]=JSON.parse(s);pending.writeHead(status,{'Content-Type':'text/event-stream'});pending.end(body);pending=null})
require('http').createServer(async(req,res)=>{
 if(pending||req.url!='/v1/chat/completions')return res.writeHead(400).end()
 let body='';for await(const chunk of req)body+=chunk
 pending=res;console.log(JSON.stringify([req.headers['x-opencode-session'],JSON.parse(body)]))
}).listen(17890,'127.0.0.1',()=>console.log('ready'))
lines.on('close',()=>process.exit(0))
