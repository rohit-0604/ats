// Trusted finite local transport. Policy and host independently admit each request.
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import {performance} from 'node:perf_hooks';
const p=JSON.parse(fs.readFileSync('/opt/policy.json','utf8'));
if(process.argv[2]==='ready') {
  let ready=false,n=0;
  for(;n<30&&!ready;n++) {
    ready=await new Promise(resolve=>{const s=net.connect(p.port,'127.0.0.1');let done=false;
      const end=v=>{if(!done){done=true;s.destroy();resolve(v);}};
      s.once('connect',()=>end(true));s.once('error',()=>end(false));s.setTimeout(200,()=>end(false));});
    if(!ready)await new Promise(r=>setTimeout(r,200));
  }
  console.log(JSON.stringify({ready,tcp_checks:n}));process.exit(ready?0:2);
}
let text='',bytes=0;
process.stdin.on('data',b=>{bytes+=b.length;if(bytes>32768)process.exit(2);text+=b;});
process.stdin.on('end',()=>{
  try {
    const v=JSON.parse(text);
    if(Object.keys(v).sort().join(',')!=='authorization,body,method,path'||typeof v.path!=='string'
      ||v.path.length>256||v.path.includes('..')||v.path.includes('\\')||v.path.includes('?')||v.path.includes('#')
      ||!p.operations.some(o=>o.method===v.method&&(o.authentication==='none'?v.authorization===null:v.authorization!==null)&&new RegExp('^'+o.path.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')
        .replace('\\{resource\\}','[A-Za-z0-9_-]{1,128}')+'$').test(v.path))
      ||(v.authorization!==null&&(typeof v.authorization!=='string'||!v.authorization.startsWith(p.scheme+' ')
        ||/[\r\n]/.test(v.authorization)||v.authorization.length>8192)))process.exit(2);
    const body=['GET','DELETE'].includes(v.method)?null:Buffer.from(JSON.stringify(v.body));
    const started=performance.now();
    const request=http.request({hostname:'127.0.0.1',port:p.port,path:v.path,method:v.method,timeout:8000,
      headers:{'accept-encoding':'identity',connection:'close',...(body?{'content-type':'application/json','content-length':body.length}:{}),
        ...(v.authorization?{authorization:v.authorization}:{})}},response=>{
      if(response.statusCode>=300&&response.statusCode<400||response.headers['content-disposition']
        ||![undefined,'identity'].includes(response.headers['content-encoding']))process.exit(2);
      let size=0,chunks=[];
      response.on('data',b=>{size+=b.length;if(size>65536)process.exit(2);chunks.push(b);});
      response.on('error',()=>process.exit(2));
      response.on('end',()=>console.log(JSON.stringify({status:response.statusCode,body:Buffer.concat(chunks).toString('utf8'),application_http_ms:performance.now()-started})));
    });
    request.on('timeout',()=>{request.destroy();process.exit(2);});request.on('error',()=>process.exit(2));request.end(body);
  } catch {process.exit(2);}
});
