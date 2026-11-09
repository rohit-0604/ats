// Fixed trusted target bootstrap. Not an ATS worker or generated-test runner.
import { chmodSync, copyFileSync, existsSync } from 'node:fs';
import { constants } from 'node:fs';
import { randomBytes } from 'node:crypto';
import { spawn } from 'node:child_process';

process.umask(0o077);
try {
  if (existsSync('/data/realworld.db')) throw new Error('DATASET_ALREADY_EXISTS');
  copyFileSync('/app/ats-empty.db', '/data/realworld.db', constants.COPYFILE_EXCL);
  chmodSync('/data/realworld.db', 0o600);
  // Never put a JWT signing value in Docker arguments, image layers, Docker
  // config/environment metadata, an .env file, stdout or a receipt.
  const child = spawn('/usr/local/bin/bun', ['/app/.output/server/index.mjs'], {
    cwd: '/app',
    env: {
      PATH: '/usr/local/bin:/usr/bin:/bin', NODE_ENV: 'production',
      HOST: '0.0.0.0', PORT: '3000', DATABASE_URL: 'file:/data/realworld.db',
      JWT_SECRET: randomBytes(32).toString('hex'),
    },
    // Raw target diagnostics can contain private request data. The controller
    // receives fixed exit diagnostics; target logs are not exported as evidence.
    stdio: ['ignore', 'ignore', 'ignore'],
  });
  let force;
  function stop(signal = 'SIGTERM') {
    child.kill(signal);
    if (!force) {
      force = setTimeout(() => child.kill('SIGKILL'), 5000);
      force.unref();
    }
  }
  const lifetime = setTimeout(() => stop(), 1800000);
  lifetime.unref();
  for (const signal of ['SIGINT', 'SIGTERM']) process.on(signal, () => stop(signal));
  child.on('error', () => {
    console.error('{"code":"REALWORLD_SERVER_LAUNCH_FAILED"}'); process.exit(2);
  });
  child.on('exit', (code, signal) => {
    clearTimeout(lifetime);
    clearTimeout(force);
    console.error(JSON.stringify({ code: 'REALWORLD_SERVER_STOPPED', exit_code: code, signal }));
    process.exit(code === 0 ? 0 : 2);
  });
} catch {
  console.error('{"code":"REALWORLD_BOOTSTRAP_STOPPED_NO_RESET"}'); process.exit(2);
}
