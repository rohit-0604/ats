// Trusted one-shot provisioning of the exact fresh owned Docker volume only.
import fs from 'node:fs';
if (process.getuid() !== 0 || fs.readdirSync('/data').length !== 0) process.exit(3);
fs.mkdirSync('/data/files', { mode: 0o700 });
fs.chownSync('/data/files', 1000, 1000);
fs.chmodSync('/data', 0o700);
fs.chownSync('/data', 1000, 1000);
console.log(JSON.stringify({ fresh_volume: true, uid: fs.statSync('/data').uid, host_files_touched: false }));
