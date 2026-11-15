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
  a_password: randomBytes(24).toString('hex'), a_username:'fixture_a',
  b_password: randomBytes(24).toString('hex'), b_username:'fixture_b',
  project_title:'Private project fixture', task_title:'Original task title', changed_title:'Denied new title', root_parent_id:0,
};
if (qualify) input={kind:'input',run_id:randomUUID(),fixture_id:randomUUID(),origin:'http://vikunja-api:3456',values:fixtureValues};
else await Promise.race([initialize,new Promise((_,reject)=>setTimeout(()=>reject(new Error('INPUT_TIMEOUT')),5000))]);
if (!input || input.kind!=='input' || !input.values || input.origin!=='http://vikunja-api:3456') process.exit(3);
const privateInput={run_id:input.run_id,fixture_id:input.fixture_id,origin:input.origin,values:input.values};
fs.writeFileSync('/run/ats-api/input.json',JSON.stringify(privateInput),{flag:'wx',mode:0o600});
const fixture = qualify && !['qualify_boundary','qualify_pipe','qualify_pipe_limits'].includes(mode) ?
  JSON.parse(fs.readFileSync('/qual/fixture.json','utf8')) : null;
const steps=fixture?.steps??[];
if(fixture && (steps.length!==12 || fixture.origin!==input.origin)) process.exit(3);
let requests=0, project=false, task=false, canceled=false, interrupted=false, protocolFailed=false;
const tokens={a:randomBytes(24).toString('hex'),b:randomBytes(24).toString('hex')};
const projectId=41001,taskId=52001, captures={};
const observations=[];
function resolve(value) {
  if(typeof value==='string'&&value.startsWith('$')) return captures[value.slice(1)]??input.values[value.slice(1)];
  if(Array.isArray(value))return value.map(resolve);
  if(value&&typeof value==='object')return Object.fromEntries(Object.entries(value).map(([k,v])=>[k,resolve(v)]));
  return value;
}
function controlled(method,path,authorization,body) {
  const actor=authorization===`Bearer ${tokens.a}`?'a':authorization===`Bearer ${tokens.b}`?'b':null;
  if(mode==='qualify_pipe') {
    if(requests===1&&method==='POST'&&path==='/api/v1/login'&&authorization===null&&body.username===input.values.a_username&&body.password===input.values.a_password)
      return {status:200,body:JSON.stringify({token:tokens.a})};
    if(requests===2&&method==='GET'&&path==='/api/v1/user'&&actor==='a')return {status:200,body:JSON.stringify({id:1,username:input.values.a_username})};
    throw new Error('PIPE_FIXTURE_BINDING');
  }
  const step=steps[requests-1];if(!step)throw new Error('EXCESS_STEP');
  const expectedPath=step.route.replace('{resource}',String(captures[step.resource]));
  if(method!==step.method||path!==expectedPath||actor!==(step.session?step.actor:null)||JSON.stringify(body)!==JSON.stringify(resolve(step.payload)))throw new Error('FIXTURE_BINDING_MISMATCH');
  let status=200,response;
  switch(step.operation) {
    case 'login':response={token:tokens[step.actor]};break;
    case 'identity':response={id:step.actor==='a'?1:2,username:input.values[step.actor+'_username']};break;
    case 'create_project':if(project)throw new Error('PROJECT_EXISTS');project=true;status=201;response={id:projectId,title:input.values.project_title,parent_project_id:0};break;
    case 'create_task':if(!project||task)throw new Error('PROJECT_TASK_RELATION');task=true;status=201;response={id:taskId,project_id:projectId,title:input.values.task_title};break;
    case 'read_task':status=task?200:404;response=task?{id:taskId,project_id:projectId,title:input.values.task_title}:{message:'Not found'};break;
    case 'update_task':if(!task||step.actor!=='b')throw new Error('DENIAL_RELATION');status=403;response={message:'Forbidden'};break;
    case 'delete_task':if(!task||step.actor!=='a')throw new Error('OWNER_DELETE');task=false;response={message:'Successfully deleted'};break;
    case 'delete_project':if(!project||task||step.actor!=='a')throw new Error('OWNER_PROJECT_DELETE');project=false;response={message:'Successfully deleted'};break;
    default:throw new Error('UNREVIEWED_OPERATION');
  }
  if(mode==='qualify_fail'&&step.operation==='create_project')response.id=String(projectId);
  for(const [alias,path] of Object.entries(step.saves))captures[alias]=response[path];
  observations.push({ordinal:requests,operation:step.operation,actor:step.actor,status,task_present:task,project_present:project});
  return {status,body:JSON.stringify(response)};
}
const server = http.createServer(async (req, res) => {
  if (canceled || ++requests>12 || req.url.length>512 || !['GET','POST','PUT','DELETE'].includes(req.method)) {protocolFailed=true;res.writeHead(403).end();return;}
  let bytes=0,chunks=[];
  try {
    for await (const chunk of req) {bytes+=chunk.length;if(bytes>16384)throw new Error();chunks.push(chunk);}
    const text=Buffer.concat(chunks).toString('utf8');
    const body=text?JSON.parse(text):{};
    if (mode==='qualify_interrupted' && steps[requests-1]?.operation==='update_task') {setTimeout(terminate,100);return;}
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
await new Promise(resolve=>server.listen(3456,'127.0.0.1',resolve));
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
    const login=await pipe({method:'POST',path:'/api/v1/login',authorization:null,body:{username:input.values.a_username,password:input.values.a_password}});
    ok=login.code===0&&login.value.status===200;
    const current=await pipe({method:'GET',path:'/api/v1/user',authorization:`Bearer ${login.value?JSON.parse(login.value.body).token:''}`,body:{}});
    ok=ok&&current.code===0&&JSON.parse(current.value.body).username===input.values.a_username;
    for(const invalid of [
      {method:'POST',path:'/api/v1/user',authorization:null,body:{}},
      {method:'GET',path:'/api/v1/private',authorization:null,body:{}},
      {method:'GET',path:'/api/v1/user',authorization:'Bearer wrong\r\nInjected: true',body:{}}]) {
      const denied=await pipe(invalid);ok=ok&&denied.code===2;
    }
    ok=ok&&requests===2;
  } else {
    const oversized=await pipe({method:'GET',path:'/api/v1/user',authorization:null,body:{}});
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
