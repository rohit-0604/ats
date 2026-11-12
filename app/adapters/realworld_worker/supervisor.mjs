// Selected API worker v1: fixed child, private IPC, finite loopback ingress.
// Container isolation and the host's per-operation authority checks are required.
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import { spawn } from 'node:child_process';
import { randomUUID, randomBytes, createHash } from 'node:crypto';
import readline from 'node:readline';

const mode = process.argv[2];
const qualify = mode?.startsWith('qualify_');
const digest = value => 'sha256:' + createHash('sha256').update(value).digest('hex');
const lines = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
const pending = new Map();
let input, initialized;
const initialize = new Promise(resolve => initialized = resolve);
lines.on('line', line => {
  if (line.length > 180000) process.exit(3);
  try {
    const value = JSON.parse(line);
    if (!input && value.kind === 'input') { input = value; initialized(); }
    else if (value.kind === 'response' && pending.has(value.id)) {
      const resolve = pending.get(value.id); pending.delete(value.id); resolve(value);
    } else process.exit(3);
  } catch { process.exit(3); }
});
process.umask(0o077);
const emit = value => process.stdout.write(JSON.stringify(value) + '\n');
const fixtureValues = {
  a_email: 'a@fixture.invalid', a_password: randomBytes(24).toString('hex'), a_username: 'fixture_a',
  b_email: 'b@fixture.invalid', b_password: randomBytes(24).toString('hex'), b_username: 'fixture_b',
  title: 'API controlled fixture', description: 'Qualified mechanics', body: 'Original body', changed_body: 'Changed body',
};
if (qualify) {
  input = {kind:'input',run_id:randomUUID(),fixture_id:randomUUID(),origin:'http://realworld-api:3000',values:fixtureValues};
} else {
  await Promise.race([initialize, new Promise((_, reject) => setTimeout(() => reject(new Error('INPUT_TIMEOUT')), 5000))]);
}
if (!input || input.kind !== 'input' || !input.values || input.origin !== 'http://realworld-api:3000') process.exit(3);
const privateInput = {run_id:input.run_id,fixture_id:input.fixture_id,origin:input.origin,values:input.values};
fs.writeFileSync('/run/ats-api/input.json', JSON.stringify(privateInput), {flag:'wx',mode:0o600});

let requests = 0, article = false, canceled = false, interrupted = false, protocolFailed = false;
const tokens = {a:randomBytes(24).toString('hex'),b:randomBytes(24).toString('hex')};
const slug = 'returned-fixture-slug';
const observations = [];
function controlled(method, path, authorization, body) {
  const values = input.values;
  const actor = authorization === `Token ${tokens.a}` ? 'a' : authorization === `Token ${tokens.b}` ? 'b' : null;
  const expected = [
    ['POST','/api/users/login',null],['GET','/api/user','a'],
    ['POST','/api/users/login',null],['GET','/api/user','b'],
    ['POST','/api/articles','a'],['DELETE',`/api/articles/${slug}`,'b'],
    ['GET',`/api/articles/${slug}`,'b'],['PUT',`/api/articles/${slug}`,'b'],
    ['GET',`/api/articles/${slug}`,'b'],['DELETE',`/api/articles/${slug}`,'a'],
    ['GET',`/api/articles/${slug}`,'a'],
  ][requests - 1];
  if (!expected || JSON.stringify(expected) !== JSON.stringify([method,path,actor])) throw new Error('FIXTURE_BINDING_MISMATCH');
  if (JSON.stringify(body).includes('$')) throw new Error('UNRESOLVED_PLACEHOLDER');
  let status = 200, response;
  if (path === '/api/users/login') {
    const who = requests === 1 ? 'a' : 'b';
    if (JSON.stringify(body) !== JSON.stringify({user:{email:values[who+'_email'],password:values[who+'_password']}})) throw new Error('CREDENTIAL_BINDING_MISMATCH');
    response = {user:{token:tokens[who],username:values[who+'_username']}};
  } else if (path === '/api/user') response = {user:{username:values[actor+'_username']}};
  else if (path === '/api/articles') {
    if (!body.article || body.article.title !== values.title || body.article.description !== values.description || body.article.body !== values.body || article) throw new Error('CREATE_BINDING_MISMATCH');
    article = true; status = 201;
    response = {article:{slug,title:values.title,description:values.description,body:values.body,author:{username:values.a_username}}};
  } else if (method === 'DELETE' && actor === 'a') { article=false; status=204; response=null; }
  else if (method === 'DELETE' || method === 'PUT') {
    if (!article) throw new Error('MISSING_CREATED_RESOURCE');
    if (method==='PUT' && JSON.stringify(body)!==JSON.stringify({article:{body:values.changed_body}})) throw new Error('UPDATE_BINDING_MISMATCH');
    status=403;response={errors:{article:['forbidden']}};
  } else if (article) response={article:{slug,body:values.body}};
  else {status=404;response={errors:{article:['not found']}};}
  if (mode==='qualify_fail' && requests===6) status=200;
  observations.push({ordinal:requests,method,path,actor,status,article_present:article});
  return {status,body:response===null?'':JSON.stringify(response)};
}

const server = http.createServer(async (req, res) => {
  if (canceled || ++requests>11 || req.url.length>512 || !['GET','POST','PUT','DELETE'].includes(req.method)) {protocolFailed=true;res.writeHead(403).end();return;}
  let bytes=0,chunks=[];
  try {
    for await (const chunk of req) {bytes+=chunk.length;if(bytes>16384)throw new Error();chunks.push(chunk);}
    const text=Buffer.concat(chunks).toString('utf8');
    const body=text?JSON.parse(text):{};
    if (mode==='qualify_interrupted' && requests===6) {setTimeout(terminate,100);return;}
    let result;
    if (mode==='qualify_pipe_limits') result={status:200,body:'X'.repeat(65537)};
    else if (qualify) result=controlled(req.method,req.url,req.headers.authorization??null,body);
    else {
      const id=requests;
      const reply=new Promise(resolve=>pending.set(id,resolve));
      // Private transport only, not logging. Docker must use log-driver=none.
      emit({kind:'request',id,method:req.method,path:req.url,authorization:req.headers.authorization??null,body});
      let timer;
      try {result=await Promise.race([reply,new Promise((_,reject)=>{timer=setTimeout(()=>reject(new Error()),12000);})]);}
      finally {clearTimeout(timer);}
      if (result.error) throw new Error();
    }
    res.writeHead(result.status,{'content-type':'application/json','connection':'close'});res.end(result.body);
  } catch {protocolFailed=true;res.writeHead(502).end('{"error":"BOUNDARY_UNAVAILABLE"}');}
});
await new Promise(resolve=>server.listen(3000,'127.0.0.1',resolve));
if(mode==='qualify_pipe'||mode==='qualify_pipe_limits') {
  async function pipe(value) {
    const child=spawn('/usr/local/bin/node',['/opt/pipe.mjs'],{env:{PATH:'/usr/local/bin:/usr/bin:/bin'},stdio:['pipe','pipe','ignore']});
    let out='',size=0;child.stdout.on('data',b=>{size+=b.length;if(size>180000)child.kill();else out+=b.toString();});
    child.stdin.end(JSON.stringify(value));
    const code=await new Promise(resolve=>child.on('exit',resolve));
    return {code,value:out?JSON.parse(out):null};
  }
  let ok=true;
  if(mode==='qualify_pipe') {
    const login=await pipe({method:'POST',path:'/api/users/login',authorization:null,body:{user:{email:input.values.a_email,password:input.values.a_password}}});
    ok=login.code===0&&login.value.status===200;
    const current=await pipe({method:'GET',path:'/api/user',authorization:`Token ${login.value?JSON.parse(login.value.body).user.token:''}`,body:{}});
    ok=ok&&current.code===0&&JSON.parse(current.value.body).user.username===input.values.a_username;
    for(const invalid of [
      {method:'POST',path:'/api/user',authorization:null,body:{}},
      {method:'GET',path:'/api/private',authorization:null,body:{}},
      {method:'GET',path:'/api/user',authorization:'Token wrong\r\nInjected: true',body:{}}]) {
      const denied=await pipe(invalid);ok=ok&&denied.code===2;
    }
    ok=ok&&requests===2;
  } else {
    const oversized=await pipe({method:'GET',path:'/api/user',authorization:null,body:{}});
    ok=oversized.code===2&&requests===1;
  }
  emit({kind:'result',mode,ok,requests,private_token_binding_verified:mode==='qualify_pipe',raw_private_output_exported:false});
  server.closeAllConnections();await new Promise(resolve=>server.close(resolve));lines.close();process.stdin.destroy();process.exit(ok?0:3);
}
if(mode==='qualify_boundary') {
  let readOnly=false;
  try{fs.writeFileSync('/work/package/.denial-probe','denied',{flag:'wx'});}catch(e){readOnly=e.code==='EROFS'||e.code==='EACCES';}
  const denied=async(host,port)=>await new Promise(resolve=>{
    const socket=net.connect({host,port});let done=false;
    function finish(value){if(!done){done=true;socket.destroy();resolve(value);}}
    socket.once('connect',()=>finish(false));socket.once('error',()=>finish(true));socket.setTimeout(1000,()=>finish(true));
  });
  const status=fs.readFileSync('/proc/self/status','utf8');
  const checks={readonly_package:readOnly,nonroot:process.getuid()===1000,
    zero_capabilities:/CapEff:\s+0000000000000000/.test(status),no_new_privileges:/NoNewPrivs:\s+1/.test(status),
    no_docker_socket:!fs.existsSync('/var/run/docker.sock'),no_host_home:!fs.existsSync('/host')&&!fs.existsSync('/Users/rohit'),
    no_default_route:!fs.readFileSync('/proc/net/route','utf8').split('\n').slice(1).some(line=>line.split(/\s+/)[1]==='00000000'),
    public_egress_denied:await denied('1.1.1.1',443),docker_bridge_denied:await denied('172.17.0.1',2375)};
  emit({kind:'result',mode,checks,ok:Object.values(checks).every(Boolean),requests});
  await new Promise(resolve=>server.close(resolve));lines.close();process.stdin.destroy();
  process.exit(Object.values(checks).every(Boolean)?0:3);
}
const childEnvironment = {PATH:'/usr/local/bin:/usr/bin:/bin',HOME:'/tmp',LANG:'C.UTF-8',
  PLAYWRIGHT_BROWSERS_PATH:'/nonexistent',PLAYWRIGHT_JSON_OUTPUT_FILE:'/tmp/report.json',
  PLAYWRIGHT_TEST_CACHE_DIR:'/tmp/pw-cache'};
const args=['/work/package/node_modules/playwright/cli.js','test','--config=/work/package/playwright.config.ts','--output=/tmp/test-results'];
if(mode==='qualify_list')args.push('--list');
if(mode==='qualify_typecheck')args.splice(0,args.length,'/qual/typescript/bin/tsc','--noEmit','--project','/work/package/tsconfig.json');
let stdoutBytes=0,stderrBytes=0,diagnostics='';
const started=Date.now();
const child=spawn('/usr/local/bin/node',args,{cwd:'/tmp',env:childEnvironment,stdio:['ignore','pipe','pipe'],detached:true});
function terminate() {canceled=true;interrupted=true;try{process.kill(-child.pid,'SIGTERM');}catch{} setTimeout(()=>{try{process.kill(-child.pid,'SIGKILL');}catch{}},1500).unref();}
const deadline=setTimeout(terminate,160000);
for (const signal of ['SIGINT','SIGTERM']) process.on(signal,terminate);
child.stdout.on('data', b=>{stdoutBytes+=b.length;if(mode==='qualify_typecheck')diagnostics+=b.toString();if(stdoutBytes>1024*1024)terminate();});
child.stderr.on('data', b=>{stderrBytes+=b.length;if(mode==='qualify_typecheck')diagnostics+=b.toString();if(stderrBytes>1024*1024)terminate();});
const exit=await new Promise(resolve=>{child.on('error',()=>resolve({code:null,signal:'spawn_error'}));child.on('exit',(code,signal)=>resolve({code,signal}));});
clearTimeout(deadline);canceled=true;server.closeAllConnections();await new Promise(resolve=>server.close(resolve));
let report=null;
if(fs.existsSync('/tmp/report.json')) {
  const stat=fs.statSync('/tmp/report.json');if(stat.size>2*1024*1024)process.exit(3);
  report=JSON.parse(fs.readFileSync('/tmp/report.json','utf8'));
}
const privateValues=[...Object.entries(input.values).filter(([k])=>k.includes('password')||k.includes('email')).map(([,v])=>v),...Object.values(tokens)];
const exported=JSON.stringify(report);
if(privateValues.some(v=>exported.includes(v))) {emit({kind:'fatal',code:'PRIVATE_EVIDENCE_REJECTED'});process.exit(3);}
const result={kind:'result',mode,exit,elapsed_ms:Date.now()-started,requests,protocol_failed:protocolFailed,
  interrupted,report,stdout_bytes:stdoutBytes,stderr_bytes:stderrBytes,node_version:process.version};
if(qualify)result.observations=observations;
if(mode==='qualify_typecheck')result.type_diagnostics=diagnostics.slice(0,16000);
emit(result);lines.close();process.stdin.destroy();
