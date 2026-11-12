// Reuse the pinned bootstrap unchanged, with an independent 240-second bound.
// Its existing signal handler stops Bun and forces termination after five seconds.
const deadline=setTimeout(()=>process.kill(process.pid,'SIGTERM'),235000);
deadline.unref();
await import('/app/ats/entry.mjs');
