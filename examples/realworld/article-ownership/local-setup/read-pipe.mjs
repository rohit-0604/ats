// Fixed trusted GET helper. Private request on stdin; private response on stdout.
// No logs, dynamic origins, redirects, refresh, shell, writes or retries.
import http from 'node:http';
const articlePath = process.argv[1];
let size = 0, input = [], sent = false;
const deadline = setTimeout(() => process.exit(2), 4000);
process.stdin.on('data', chunk => {
  size += chunk.length;
  if (size > 8192) process.exit(2);
  input.push(chunk);
});
process.stdin.on('end', () => {
  try {
    const value = JSON.parse(Buffer.concat(input).toString('utf8'));
    if (!/^\/api\/articles\/[A-Za-z0-9_-]{1,256}$/.test(articlePath)
        || Object.keys(value).sort().join(',') !== 'authorization,max_bytes,path'
        || !['/api/user', articlePath].includes(value.path)
        || typeof value.authorization !== 'string' || !Number.isInteger(value.max_bytes)
        || value.max_bytes < 1 || value.max_bytes > 65536
        || !/^Token [A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(value.authorization)) {
      process.exit(2);
    }
    if (sent) process.exit(2);
    sent = true;
    const request = http.request({ hostname: '127.0.0.1', port: 3000, family: 4,
      path: value.path, method: 'GET', agent: false, maxHeaderSize: 8192,
      headers: { Authorization: value.authorization, 'Accept-Encoding': 'identity', Connection: 'close' }
    }, response => {
      const headers = response.headers;
      const pairs = [];
      for (let i = 0; i < response.rawHeaders.length; i += 2) pairs.push(response.rawHeaders.slice(i, i + 2));
      function finish(body) {
        process.stdout.write(JSON.stringify({ status: response.statusCode, headers: pairs,
          body: body.toString('base64') }), () => clearTimeout(deadline));
      }
      if (response.statusCode !== 200 || headers['content-type']?.split(';')[0].trim() !== 'application/json'
          || headers['content-disposition'] || ![undefined, 'identity'].includes(headers['content-encoding'])) {
        // Preserve actual denial metadata without following a Location or reading
        // a download/error body. ATS applies its own authoritative interpretation.
        response.destroy(); finish(Buffer.alloc(0)); return;
      }
      let bytes = 0, chunks = [];
      response.on('data', chunk => {
        bytes += chunk.length;
        if (bytes > value.max_bytes) { response.destroy(); process.exit(2); }
        chunks.push(chunk);
      });
      response.on('error', () => process.exit(2));
      response.on('end', () => {
        finish(Buffer.concat(chunks));
      });
    });
    request.on('error', () => process.exit(2));
    request.end();
  } catch { process.exit(2); }
});
process.stdin.on('error', () => process.exit(2));
