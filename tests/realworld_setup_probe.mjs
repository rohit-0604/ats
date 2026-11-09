// Trusted helper exercised with synthetic modules and an in-memory target only.
// This is not a VM security boundary or evidence of real network containment.
import { readFileSync } from 'node:fs';
import { SourceTextModule, SyntheticModule, createContext } from 'node:vm';

const root = new URL('../', import.meta.url);
const source = readFileSync(new URL('examples/realworld/article-ownership/local-setup/seed.mjs', root), 'utf8');
const proposal = readFileSync(new URL('examples/realworld/article-ownership/local-setup/setup.proposed.json', root), 'utf8');
const scenario = process.argv[2];
const files = new Map([['/app/ats/setup.proposed.json', proposal]]);
let articlePresent = false;
const accounts = new Map();

async function invoke(action) {
  const requests = [], output = [], diagnostics = [];
  let exitCode = 0, sequence = 0;
  const now = Date.now();
  const fakeFs = {
    readFileSync(path) { if (!files.has(path)) throw new Error('MISSING'); return files.get(path); },
    writeFileSync(path, value, options) {
      if (options.flag !== 'wx' || options.mode !== 0o600 || files.has(path)) throw new Error('EXCLUSIVE');
      files.set(path, value);
    },
  };
  const fakeCrypto = {
    randomBytes() { return Buffer.alloc(32, 17); },
    randomUUID() { return `10000000-0000-4000-8000-${String(++sequence).padStart(12, '0')}`; },
  };
  const environment = createContext({ Buffer, performance, Date, AbortSignal,
    process: { argv: ['bun', 'seed.mjs', action], umask() {}, set exitCode(value) { exitCode = value; } },
    console: { log(value) { output.push(value); }, error(value) { diagnostics.push(value); } },
    async fetch(url, options) {
      if (!url.startsWith('http://127.0.0.1:3000/') || options.redirect !== 'manual') throw new Error('DESTINATION');
      const path = url.slice('http://127.0.0.1:3000'.length);
      requests.push({ path, method: options.method });
      if (scenario === 'unknown-create' && options.method === 'POST' && path === '/api/articles') throw new Error('UNKNOWN');
      let body, status = 200;
      if (path === '/api/users' || path === '/api/users/login') {
        const user = JSON.parse(options.body).user;
        if (path === '/api/users') {
          status = 201;
          accounts.set(user.email, { ...user, token: `${user.username}.synthetic_payload_0123456789.synthetic_signature_0123456789` });
        }
        const account = accounts.get(user.email);
        body = { user: { ...account } };
        if (scenario === 'wrong-identity' && user.email.includes('-other-')) body.user.username = 'wrong_actor';
      } else if (path === '/api/user') {
        const token = options.headers.Authorization.slice(6);
        body = { user: { ...[...accounts.values()].find(user => user.token === token) } };
      } else if (path === '/api/articles') {
        status = 201; articlePresent = true;
        body = { article: { ...JSON.parse(options.body).article, slug: 'returned-uuid-123',
                          author: { username: 'ats_author_rw20261109a' } } };
        if (scenario === 'private-slug') body.article.slug = Buffer.alloc(32, 17).toString('hex');
      } else if (options.method === 'DELETE') {
        articlePresent = false; status = 204; body = null;
      } else if (articlePresent) {
        body = { article: { title: 'ATS article rw20261109a', description: 'Synthetic ownership evaluation',
          body: 'Synthetic article body', tagList: ['ats-synthetic'], slug: 'returned-uuid-123',
          author: { username: 'ats_author_rw20261109a' } } };
      } else { status = 404; body = { errors: { article: ['not found'] } }; }
      if (scenario === 'redirect') status = 302;
      const bytes = Buffer.from(status === 204 ? '' : JSON.stringify(body));
      let read = false;
      return { status, headers: { get(name) { return name === 'content-type' ? 'application/json' : null; } },
        body: { getReader() { return { async read() {
          if (read || bytes.length === 0) return { done: true };
          read = true;
          return { done: false, value: scenario === 'oversized' ? Buffer.alloc(65537, 32) : bytes };
        } }; } } };
    },
  });
  const module = new SourceTextModule(source, { context: environment });
  await module.link(async identifier => {
    const values = identifier === 'node:fs' ? fakeFs : identifier === 'node:crypto' ? fakeCrypto : null;
    if (!values) throw new Error('IMPORT_DENIED');
    return new SyntheticModule(Object.keys(values), function() {
      for (const [key, value] of Object.entries(values)) this.setExport(key, value);
    }, { context: environment });
  });
  await module.evaluate({ timeout: 1000 });
  if (Date.now() - now > 5000) throw new Error('PROBE_DEADLINE');
  // No private values are forwarded even if an assertion in the outer test fails.
  return { exitCode, requestCount: requests.length, requests,
    publicCount: output.length, diagnosticCount: diagnostics.length,
    diagnostic: diagnostics[0] ? JSON.parse(diagnostics[0]).code : null,
    diagnosticAction: diagnostics[0] ? JSON.parse(diagnostics[0]).action : null,
    publicReceipt: output[0] ? JSON.parse(output[0]) : null };
}

try {
  let result;
  if (scenario === 'duplicate' || scenario === 'cleanup' || scenario === 'expired-cleanup' || scenario === 'bad-cleanup-slug') {
    const initial = await invoke('seed');
    if (initial.exitCode !== 0 || initial.requestCount !== 8) throw new Error('PREPARATION');
    if (scenario === 'expired-cleanup' || scenario === 'bad-cleanup-slug') {
      const state = JSON.parse(files.get('/ats-private/private-sessions.json'));
      if (scenario === 'expired-cleanup') state.sessions[0].expires_at = 0;
      else {
        state.slug = '../escape';
        const receipt = JSON.parse(files.get('/ats-private/public-receipt.json'));
        receipt.returned_slug = state.slug;
        files.set('/ats-private/public-receipt.json', JSON.stringify(receipt));
      }
      files.set('/ats-private/private-sessions.json', JSON.stringify(state));
    }
    result = await invoke(scenario === 'duplicate' ? 'seed' : 'cleanup');
  } else result = await invoke(scenario === 'unknown-action' ? 'untrusted-argument' : 'seed');
  delete result.publicReceipt;
  console.log(JSON.stringify({ scenario, ...result, actualNetworkRequests: 0,
    actualApplicationExecuted: false, privateFilesOnlyInMemory: true }));
} catch {
  console.error('{"code":"SETUP_PROBE_FAILED"}'); process.exitCode = 2;
}
