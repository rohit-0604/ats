// Trusted finite loopback pipe in the owned target's private namespace.
import http from 'node:http';
import net from 'node:net';
if (process.argv[2] === 'ready') {
  let ready = false, attempts = 0;
  for (; attempts < 30 && !ready; attempts++) {
    ready = await new Promise(resolve => {
      const socket = net.connect(3456, '127.0.0.1'); let done = false;
      const finish = value => { if (!done) { done = true; socket.destroy(); resolve(value); } };
      socket.once('connect', () => finish(true)); socket.once('error', () => finish(false));
      socket.setTimeout(200, () => finish(false));
    });
    if (!ready) await new Promise(resolve => setTimeout(resolve, 200));
  }
  console.log(JSON.stringify({ ready, tcp_checks: attempts })); process.exit(ready ? 0 : 2);
}
let input = '', size = 0;
process.stdin.on('data', chunk => { size += chunk.length; if (size > 32768) process.exit(2); input += chunk; });
process.stdin.on('end', () => {
  try {
    const value = JSON.parse(input);
    if (Object.keys(value).sort().join(',') !== 'authorization,body,method,path' ||
        typeof value.path !== 'string' || value.path.length > 256 ||
        !/^\/api\/v1\/(register|login|user|projects(?:\/[1-9][0-9]*)?(?:\/tasks)?|tasks\/[1-9][0-9]*)$/.test(value.path) ||
        !['GET', 'POST', 'PUT', 'DELETE'].includes(value.method) ||
        (value.authorization !== null && (typeof value.authorization !== 'string' ||
          !value.authorization.startsWith('Bearer ') || /[\r\n]/.test(value.authorization) || value.authorization.length > 8192))) process.exit(2);
    const path = value.path, method = value.method;
    const allowed = path === '/api/v1/register' || path === '/api/v1/login' ? ['POST'] : path === '/api/v1/user' ? ['GET'] :
      path === '/api/v1/projects' || /^\/api\/v1\/projects\/[1-9][0-9]*\/tasks$/.test(path) ? ['PUT'] :
      /^\/api\/v1\/projects\/[1-9][0-9]*$/.test(path) ? ['DELETE'] : ['GET', 'POST', 'DELETE'];
    if (!allowed.includes(method)) process.exit(2);
    const body = method === 'GET' || method === 'DELETE' ? null : Buffer.from(JSON.stringify(value.body));
    const request = http.request({ hostname: '127.0.0.1', port: 3456, path, method, timeout: 8000,
      headers: { 'accept-encoding': 'identity', connection: 'close', ...(body ? { 'content-type': 'application/json', 'content-length': body.length } : {}),
        ...(value.authorization ? { authorization: value.authorization } : {}) } }, response => {
      if (response.headers['content-disposition'] || ![undefined, 'identity'].includes(response.headers['content-encoding'])) process.exit(2);
      let total = 0, chunks = [];
      response.on('data', chunk => { total += chunk.length; if (total > 65536) process.exit(2); chunks.push(chunk); });
      response.on('error', () => process.exit(2));
      response.on('end', () => console.log(JSON.stringify({ status: response.statusCode, body: Buffer.concat(chunks).toString('utf8') })));
    });
    request.on('timeout', () => { request.destroy(); process.exit(2); });
    request.on('error', () => process.exit(2)); request.end(body);
  } catch { process.exit(2); }
});
