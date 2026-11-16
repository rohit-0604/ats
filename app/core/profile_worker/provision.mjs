// Exact fresh volumes only. CHOWN is the sole added capability; no host writes.
import fs from 'node:fs';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
if(process.getuid()!==0||fs.readdirSync('/data').length)process.exit(3);
fs.chmodSync('/data',0o700);fs.chownSync('/data',1000,1000);
let runtime=false;
if(process.argv[2]==='local_archive') {
  if(fs.readdirSync('/runtime').length)process.exit(3);
  process.umask(0o022);fs.chmodSync('/runtime',0o755);
  const policy=JSON.parse(fs.readFileSync('/opt/policy.json','utf8'));
  const digest='sha256:'+createHash('sha256').update(fs.readFileSync('/opt/runtime.tar')).digest('hex');
  if(digest!==policy.runtime_archive_digest)process.exit(3);
  const result=spawnSync('/bin/tar',['--extract','--file','/opt/runtime.tar','--directory','/runtime','--no-same-owner','--no-same-permissions'],
    {env:{PATH:'/usr/bin:/bin'},timeout:15000,stdio:'ignore'});
  if(result.status!==0)process.exit(3);runtime=true;
}
console.log(JSON.stringify({fresh_volume:true,uid:fs.statSync('/data').uid,runtime_materialized:runtime,host_files_touched:false}));
