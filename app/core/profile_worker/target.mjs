// A trusted deadline for the reviewed binary; no generated code or shell commands.
import fs from 'node:fs';
import {spawn} from 'node:child_process';
const p=JSON.parse(fs.readFileSync('/opt/policy.json','utf8'));
if(process.getuid()!==1000||process.pid!==1)process.exit(3);
const child=spawn('/opt/application',p.arguments,{env:{PATH:'/usr/local/bin:/usr/bin:/bin',HOME:'/data',LANG:'C.UTF-8'},stdio:'ignore'});
let stopped=false;
function stop(code){if(stopped)return;stopped=true;child.kill('SIGTERM');setTimeout(()=>process.exit(code),1000);}
child.once('error',()=>stop(3));child.once('exit',code=>process.exit(code??3));
process.on('SIGTERM',()=>stop(0));process.on('SIGINT',()=>stop(0));setTimeout(()=>stop(124),225000);
