// Numeric phase marks only; never request bodies, credentials or source contents.
const fs=require('node:fs');const {performance}=require('node:perf_hooks');
global.__atsStart={epoch_ms:Date.now(),monotonic_ms:performance.now()};
const Module=require('node:module');const load=Module._load;
Module._load=function(id,parent,isMain){
  if(id==='./lib/program'&&parent?.filename.endsWith('/playwright/cli.js')) {
    const start=performance.now();
    try{return load.apply(this,arguments);}finally{global.__atsProgramLoad=performance.now()-start;}
  }
  return load.apply(this,arguments);
};
process.on('exit',()=>{
  const value={pid:process.pid,node_lifetime_ms:performance.now()-global.__atsStart.monotonic_ms,
    start_epoch_ms:global.__atsStart.epoch_ms,playwright_program_require_ms:global.__atsProgramLoad??0};
  fs.writeFileSync('/tmp/ats-process-'+process.pid+'.json',JSON.stringify(value),{flag:'wx',mode:0o600});
});
