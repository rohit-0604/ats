// Generic private proxy and fixed Playwright child. No application-specific branches.
import fs from 'node:fs';
import http from 'node:http';
import net from 'node:net';
import readline from 'node:readline';
import {spawn} from 'node:child_process';
import {randomBytes,randomUUID} from 'node:crypto';
import {performance} from 'node:perf_hooks';
import {isDeepStrictEqual} from 'node:util';
const began=performance.now(),mode=process.argv[2],qualify=mode?.startsWith('qualify_');
const p=JSON.parse(fs.readFileSync('/opt/policy.json','utf8'));
const fixture=JSON.parse(fs.readFileSync('/opt/fixture.json','utf8'));
const emit=v=>process.stdout.write(JSON.stringify(v)+'\n');
let input,initialize;const initialized=new Promise(r=>initialize=r),pending=new Map();
const lines=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
lines.on('line',line=>{try{
  if(line.length>180000)throw new Error();const v=JSON.parse(line);
  if(!input&&v.kind==='input'){input=v;initialize();}
  else if(v.kind==='response'&&pending.has(v.id)){pending.get(v.id)(v);pending.delete(v.id);}
  else process.exit(3);
}catch{process.exit(3);}});
process.umask(0o077);
if(qualify)input={kind:'input',run_id:randomUUID(),fixture_id:randomUUID(),origin:p.origin,
  values:Object.fromEntries(p.initial_keys.map(k=>[k,p.private_keys.includes(k)?randomBytes(24).toString('hex'):'fixture_'+k]))};
else await Promise.race([initialized,new Promise((_,reject)=>setTimeout(()=>reject(new Error('INPUT_TIMEOUT')),5000))]);
if(input?.origin!==p.origin||Object.keys(input.values??{}).sort().join(',')!==p.initial_keys.join(','))process.exit(3);
fs.writeFileSync('/run/ats-api/input.json',JSON.stringify({run_id:input.run_id,fixture_id:input.fixture_id,origin:input.origin,values:input.values}),{flag:'wx',mode:0o600});
let requests=0,canceled=false,interrupted=false,protocolFailed=false;const captures={},timings=[];
let terminate=()=>{};
function resolve(v){if(typeof v==='string'&&v.startsWith('$'))return captures[v.slice(1)]??input.values[v.slice(1)];
  if(Array.isArray(v))return v.map(resolve);if(v&&typeof v==='object')return Object.fromEntries(Object.entries(v).map(([k,x])=>[k,resolve(x)]));return v;}
function set(body,path,value){const tokens=path.match(/[A-Za-z_]\w*|\d+/g);let current=body;
  for(let i=0;i<tokens.length-1;i++)current=current[tokens[i]]??=(/^\d+$/.test(tokens[i+1])?[]:{});
  current[tokens.at(-1)]=value;}
function controlled(method,path,authorization,body){
  const step=fixture.steps[requests-1],op=fixture.operations[step?.operation];
  if(!step||method!==op.method||path!==op.route.replace('{resource}',String(captures[step.resource]))
    ||authorization!==(step.session?p.scheme+' '+captures[step.session]:null)||!isDeepStrictEqual(body,resolve(step.payload)))throw new Error('FIXTURE_BINDING');
  const response={};
  for(const [alias,path]of Object.entries(step.saves)){
    const binding=fixture.bindings[alias];const value=binding.kind==='session'?randomBytes(24).toString('hex'):'fixture_'+alias;
    set(response,path,value);captures[alias]=value;
  }
  for(const c of step.checks){
    if(c.operator==='eq'||c.operator==='contains')set(response,c.path,resolve(c.value));
    else if(c.operator==='positive_integer')set(response,c.path,41);
    else if(c.operator==='nonempty'&&!Object.values(step.saves).includes(c.path))set(response,c.path,'fixture_nonempty');
  }
  if(mode==='qualify_fail'&&requests===1&&step.checks.length)set(response,step.checks[0].path,null);
  return {status:step.status,body:step.status===204?'':JSON.stringify(response)};
}
const server=http.createServer(async(req,res)=>{
  const start=performance.now();
  if(canceled||++requests>p.request_limit||req.url.length>512){protocolFailed=true;res.writeHead(403).end();return;}
  try{
    let size=0,chunks=[];for await(const b of req){size+=b.length;if(size>16384)throw new Error();chunks.push(b);}
    const text=Buffer.concat(chunks).toString('utf8'),body=text?JSON.parse(text):{};
    if(mode==='qualify_interrupted'&&fixture.steps[requests-1]?.status>=400){setTimeout(terminate,100);return;}
    let result;
    if(mode==='qualify_pipe_limits')result={status:200,body:'X'.repeat(65537)};
    else if(qualify)result=controlled(req.method,req.url,req.headers.authorization??null,body);
    else {
      const id=requests,reply=new Promise(r=>pending.set(id,r));
      emit({kind:'request',id,method:req.method,path:req.url,authorization:req.headers.authorization??null,body});
      let timer;try{result=await Promise.race([reply,new Promise((_,reject)=>timer=setTimeout(()=>reject(new Error()),12000))]);}
      finally{clearTimeout(timer);}if(result.error)throw new Error();
    }
    res.writeHead(result.status,{'content-type':'application/json',connection:'close'});res.end(result.body);
  }catch{protocolFailed=true;res.writeHead(502).end('{}');}
  finally{timings.push({ordinal:requests,proxy_ms:performance.now()-start});}
});
await new Promise(r=>server.listen(p.port,'127.0.0.1',r));
async function done(v,code){emit(v);server.closeAllConnections();await new Promise(r=>server.close(r));lines.close();process.stdin.destroy();process.exit(code);}
if(mode==='qualify_boundary'){
  let readonly=false;try{fs.writeFileSync('/work/package/.probe','denied',{flag:'wx'});}catch(e){readonly=['EROFS','EACCES'].includes(e.code);}
  let dependenciesReadonly=false;try{fs.writeFileSync('/work/package/node_modules/.probe','denied',{flag:'wx'});}catch(e){dependenciesReadonly=['EROFS','EACCES'].includes(e.code);}
  const denied=(host,port)=>new Promise(r=>{const s=net.connect({host,port});let ended=false;const finish=v=>{if(!ended){ended=true;s.destroy();r(v);}};
    s.once('connect',()=>finish(false));s.once('error',()=>finish(true));s.setTimeout(1000,()=>finish(true));});
  const status=fs.readFileSync('/proc/self/status','utf8');
  const checks={readonly_package:readonly,readonly_dependencies:dependenciesReadonly,nonroot:process.getuid()===1000,zero_capabilities:/CapEff:\s+0000000000000000/.test(status),
    no_new_privileges:/NoNewPrivs:\s+1/.test(status),no_docker_socket:!fs.existsSync('/var/run/docker.sock'),no_host_home:!fs.existsSync('/host'),
    no_default_route:!fs.readFileSync('/proc/net/route','utf8').split('\n').slice(1).some(l=>l.split(/\s+/)[1]==='00000000'),
    public_egress_denied:await denied('1.1.1.1',443),docker_bridge_denied:await denied('172.17.0.1',2375)};
  await done({kind:'result',mode,checks,ok:Object.values(checks).every(Boolean),requests},Object.values(checks).every(Boolean)?0:3);
}
if(mode==='qualify_pipe'||mode==='qualify_pipe_limits'){
  const step=fixture.steps[0],op=fixture.operations[step.operation];
  const value={method:op.method,path:op.route,authorization:null,body:resolve(step.payload)};
  const run=v=>new Promise(r=>{const child=spawn('/usr/local/bin/node',['/opt/pipe.mjs'],{env:{PATH:'/usr/local/bin:/usr/bin:/bin'},stdio:['pipe','pipe','ignore']});
    let out='',bytes=0;child.stdout.on('data',b=>{bytes+=b.length;if(bytes>180000)child.kill();else out+=b;});child.stdin.end(JSON.stringify(v));child.once('exit',code=>r({code,out}));});
  const first=await run(value);let ok=mode==='qualify_pipe_limits'?first.code===2:first.code===0&&JSON.parse(first.out).status===step.status;
  for(const changed of [{...value,path:'/unreviewed'},{...value,authorization:p.scheme+' unexpected_session'},{...value,authorization:p.scheme+' invalid\r\nHeader: bad'}])ok=ok&&(await run(changed)).code===2;
  await done({kind:'result',mode,ok:ok&&requests===1,requests,raw_private_output_exported:false},ok?0:3);
}
const childEnvironment={PATH:'/usr/local/bin:/usr/bin:/bin',HOME:'/tmp',LANG:'C.UTF-8',PLAYWRIGHT_BROWSERS_PATH:'/nonexistent',
  PLAYWRIGHT_JSON_OUTPUT_FILE:'/tmp/report.json',PLAYWRIGHT_TEST_CACHE_DIR:'/tmp/pw-cache',NODE_OPTIONS:'--require=/opt/timing.cjs'};
const args=['/work/package/node_modules/playwright/cli.js','test','--config=/work/package/playwright.config.ts','--output=/tmp/test-results',
  '--reporter=json,/opt/timing-reporter.cjs'];
if(mode==='qualify_list')args.push('--list');
if(mode==='qualify_typecheck')args.splice(0,args.length,'/qual/typescript/bin/tsc','--noEmit','--project','/work/package/tsconfig.json');
emit({kind:'ready',setup_ms:performance.now()-began});
let stdoutBytes=0,stderrBytes=0,diagnostics='';const started=performance.now();
const child=spawn('/usr/local/bin/node',args,{cwd:'/tmp',env:childEnvironment,stdio:['ignore','pipe','pipe'],detached:true});
terminate=()=>{canceled=true;interrupted=true;try{process.kill(-child.pid,'SIGTERM');}catch{}setTimeout(()=>{try{process.kill(-child.pid,'SIGKILL');}catch{}},1500).unref();};
const deadline=setTimeout(terminate,160000);for(const signal of ['SIGINT','SIGTERM'])process.on(signal,terminate);
for(const [stream,key]of [[child.stdout,'stdout'],[child.stderr,'stderr']])stream.on('data',b=>{
  if(key==='stdout')stdoutBytes+=b.length;else stderrBytes+=b.length;
  if(mode==='qualify_typecheck')diagnostics+=b.toString();if(stdoutBytes>1048576||stderrBytes>1048576)terminate();});
const exit=await new Promise(r=>{child.once('error',()=>r({code:null,signal:'spawn_error'}));child.once('exit',(code,signal)=>r({code,signal}));});
clearTimeout(deadline);canceled=true;
let report=null,phases=null;
if(fs.existsSync('/tmp/report.json')){if(fs.statSync('/tmp/report.json').size>2097152)process.exit(3);report=JSON.parse(fs.readFileSync('/tmp/report.json','utf8'));}
if(fs.existsSync('/tmp/ats-phases.json'))phases=JSON.parse(fs.readFileSync('/tmp/ats-phases.json','utf8'));
const secrets=p.private_keys.map(k=>captures[k]??input.values[k]).filter(v=>typeof v==='string'&&v);
if(secrets.some(v=>JSON.stringify(report).includes(v)))await done({kind:'fatal',code:'PRIVATE_EVIDENCE_REJECTED'},3);
const result={kind:'result',mode,exit,elapsed_ms:performance.now()-started,requests,protocol_failed:protocolFailed,interrupted,report,
  stdout_bytes:stdoutBytes,stderr_bytes:stderrBytes,node_version:process.version,worker_setup_ms:started-began,phases,request_timings:timings};
if(mode==='qualify_typecheck')result.type_diagnostics=diagnostics.slice(0,16000);
await done(result,0);
