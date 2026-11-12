// Trusted finite target-local HTTP pipe. Private stdin/stdout; never logs bodies.
import http from 'node:http';
import net from 'node:net';
if(process.argv[2]==='ready') {
  let ready=false,attempts=0;
  for(;attempts<20&&!ready;attempts++) {
    ready=await new Promise(resolve=>{const s=net.connect(3000,'127.0.0.1');let done=false;
      function finish(v){if(!done){done=true;s.destroy();resolve(v);}}
      s.once('connect',()=>finish(true));s.once('error',()=>finish(false));s.setTimeout(200,()=>finish(false));});
    if(!ready)await new Promise(resolve=>setTimeout(resolve,200));
  }
  process.stdout.write(JSON.stringify({ready,tcp_checks:attempts}));process.exit(ready?0:2);
}
let input='',size=0;
process.stdin.on('data',chunk=>{size+=chunk.length;if(size>32768)process.exit(2);input+=chunk.toString('utf8');});
process.stdin.on('end',()=>{
 try{
  const value=JSON.parse(input);
  if(Object.keys(value).sort().join(',')!=='authorization,body,method,path'||
    !['GET','POST','PUT','DELETE'].includes(value.method)||typeof value.path!=='string'||
    !(/^\/api\/(users(?:\/login)?|user|articles(?:\/[^/?#\\\s]{1,512})?)$/.test(value.path))||
    (value.authorization!==null&&(typeof value.authorization!=='string'||/[\r\n]/.test(value.authorization)||value.authorization.length>8192)))process.exit(2);
  if ((['/api/users','/api/users/login','/api/articles'].includes(value.path)&&value.method!=='POST')||
      (value.path==='/api/user'&&value.method!=='GET')||
      (value.path.startsWith('/api/articles/')&&!['GET','PUT','DELETE'].includes(value.method)))process.exit(2);
  const body=value.method==='GET'||value.method==='DELETE'?null:Buffer.from(JSON.stringify(value.body));
  const req=http.request({hostname:'127.0.0.1',port:3000,path:value.path,method:value.method,timeout:8000,
    headers:{'accept-encoding':'identity','connection':'close',...(body?{'content-type':'application/json','content-length':body.length}:{}),
      ...(value.authorization?{authorization:value.authorization}:{})}},res=>{
    if(res.headers['content-disposition']||![undefined,'identity'].includes(res.headers['content-encoding']))process.exit(2);
    let size=0,chunks=[];
    res.on('data',b=>{size+=b.length;if(size>65536)process.exit(2);chunks.push(b);});
    res.on('error',()=>process.exit(2));
    res.on('end',()=>process.stdout.write(JSON.stringify({status:res.statusCode,body:Buffer.concat(chunks).toString('utf8')})));
  });
  req.on('timeout',()=>{req.destroy();process.exit(2);});req.on('error',()=>process.exit(2));req.end(body);
 }catch{process.exit(2);}
});
