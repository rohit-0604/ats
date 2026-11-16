const fs=require('node:fs');const {performance}=require('node:perf_hooks');
class Timing {
  constructor(){this.configured=performance.now();this.marks={playwright_startup_to_reporter_ms:this.configured-global.__atsStart.monotonic_ms,
    playwright_program_require_ms:global.__atsProgramLoad??0};}
  onBegin(config,suite){this.marks.collection_ms=performance.now()-this.configured;this.marks.collected_tests=suite.allTests().length;}
  onTestBegin(){if(this.marks.first_test_ms===undefined)this.marks.first_test_ms=performance.now()-global.__atsStart.monotonic_ms;}
  onEnd(){this.marks.main_process_ms=performance.now()-global.__atsStart.monotonic_ms;
    fs.writeFileSync('/tmp/ats-phases.json',JSON.stringify(this.marks),{flag:'wx',mode:0o600});}
}
module.exports=Timing;
