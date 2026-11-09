// Fixed, bounded setup/owner-cleanup helper. Execute only after exact setup approval.
// It is separate from discovery: registration, login, create and DELETE are writes.
import { randomBytes, randomUUID } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';

process.umask(0o077);
const BASE = 'http://127.0.0.1:3000'; // Container-local, never a caller-supplied URL.
const PUBLIC_ORIGIN = 'http://127.0.0.1:43000';
const RUN = 'rw20261109a';
const ARTICLE = {
  title: `ATS article ${RUN}`, description: 'Synthetic ownership evaluation',
  body: 'Synthetic article body', tagList: ['ats-synthetic'],
};
const started = performance.now();
let attempts = 0, totalBytes = 0, phase = 'admission', completed = [];
const events = [];
const privateValues = new Set();
const action = process.argv[2];
const cap = action === 'seed' ? 8 : 3;

function check(condition) { if (!condition) throw new Error('SETUP_STOPPED'); }
function save(path, value) {
  writeFileSync(path, JSON.stringify(value), { flag: 'wx', mode: 0o600 });
}
function publicValue(value) {
  const raw = JSON.stringify(value);
  for (const item of privateValues) {
    check(![item, Buffer.from(item).toString('base64'), Buffer.from(item).toString('hex'),
            encodeURIComponent(item)].some(secret => raw.includes(secret)));
  }
  return value;
}
async function request(method, path, status, data = undefined, token = undefined) {
  const left = 30000 - (performance.now() - started);
  check(left > 0 && attempts < cap);
  check(['/api/users', '/api/users/login', '/api/user', '/api/articles'].includes(path)
        || /^\/api\/articles\/[A-Za-z0-9_-]{1,256}$/.test(path));
  check((path === '/api/users' || path === '/api/users/login' || path === '/api/articles')
        ? action === 'seed' && method === 'POST'
        : path === '/api/user' ? method === 'GET'
        : method === 'GET' || action === 'cleanup' && method === 'DELETE');
  attempts += 1; // Dispatch uncertainty consumes the attempt. No retry.
  const response = await fetch(BASE + path, {
    method, redirect: 'manual', signal: AbortSignal.timeout(Math.max(1, Math.floor(left))),
    headers: { 'Accept-Encoding': 'identity', ...(data ? { 'Content-Type': 'application/json' } : {}),
               ...(token ? { Authorization: `Token ${token}` } : {}) },
    body: data ? JSON.stringify(data) : undefined,
  });
  check(response.status === status && !response.headers.get('content-disposition')
        && [null, 'identity'].includes(response.headers.get('content-encoding')));
  const reader = response.body?.getReader();
  const chunks = []; let count = 0;
  if (reader) {
    while (true) {
      const part = await reader.read();
      if (part.done) break;
      count += part.value.byteLength; totalBytes += part.value.byteLength;
      check(count <= 65536 && totalBytes <= 262144 && performance.now() - started < 30000);
      chunks.push(Buffer.from(part.value));
    }
  }
  check(performance.now() - started < 30000);
  events.push({ method, path, status, body_bytes: count });
  if (status === 204) { check(count === 0); return null; }
  check(response.headers.get('content-type')?.split(';')[0].trim() === 'application/json');
  return JSON.parse(Buffer.concat(chunks).toString('utf8'));
}
function user(value, expected) {
  check(value?.user?.username === expected.username && value.user.email === expected.email);
  check(typeof value.user.token === 'string' && /^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(value.user.token)
        && value.user.token.length >= 32 && value.user.token.length <= 4096);
  privateValues.add(value.user.token);
  return value.user.token;
}
function article(value, author, slug = undefined) {
  const result = value?.article;
  check(result && result.title === ARTICLE.title && result.description === ARTICLE.description
        && result.body === ARTICLE.body && result.author?.username === author);
  check(typeof result.slug === 'string' && /^[A-Za-z0-9_-]{1,256}$/.test(result.slug));
  publicValue(result.slug);
  if (slug !== undefined) check(result.slug === slug);
  return result.slug; // Capture actual returned slug; never derive it from title.
}

try {
  check(action === 'seed' || action === 'cleanup');
  const proposal = JSON.parse(readFileSync('/app/ats/setup.proposed.json', 'utf8'));
  check(proposal.run_id === RUN && proposal.api_origin === PUBLIC_ORIGIN);
  save(`/ats-private/${action}.claim`, { run_id: RUN, action, no_retry: true });
  if (action === 'seed') {
    const sessions = [];
    for (const [actor, alias] of [['member_a', 'author'], ['member_b', 'other']]) {
      phase = `setup_${actor}`;
      const expected = { username: `ats_${alias}_${RUN}`, email: `ats-${alias}-${RUN}@example.invalid` };
      const password = randomBytes(32).toString('hex');
      privateValues.add(password);
      user(await request('POST', '/api/users', 201, { user: { ...expected, password } }), expected);
      const token = user(await request('POST', '/api/users/login', 200,
                                      { user: { email: expected.email, password } }), expected);
      user(await request('GET', '/api/user', 200, undefined, token), expected);
      sessions.push({ actor_ref: actor, identity_ref: randomUUID(), session_ref: randomUUID(),
        expected_username: expected.username, origin: PUBLIC_ORIGIN, header_name: 'Authorization',
        header_value: `Token ${token}`, expires_at: Math.floor(Date.now() / 1000) + 1800 });
      completed.push(phase);
    }
    check(sessions[0].header_value !== sessions[1].header_value);
    phase = 'create_article';
    const token = sessions[0].header_value.slice(6);
    const slug = article(await request('POST', '/api/articles', 201, { article: ARTICLE }, token),
                         sessions[0].expected_username);
    article(await request('GET', `/api/articles/${slug}`, 200, undefined, token),
            sessions[0].expected_username, slug);
    completed.push(phase);
    save('/ats-private/private-sessions.json', { run_id: RUN, slug, sessions });
    // Fixed public values only; no raw responses, tokens, emails or signing value.
    const receipt = { run_id: RUN, status: 'seeded', api_origin: PUBLIC_ORIGIN,
      baseline_digest: proposal.baseline_digest, api_commit: proposal.api_commit,
      returned_slug: slug, expected_article: { ...ARTICLE, author_username: sessions[0].expected_username },
      actors: sessions.map(({ actor_ref, identity_ref, session_ref, expected_username }) =>
        ({ actor_ref, identity_ref, session_ref, expected_username })),
      requests: attempts, response_bytes: totalBytes, events, generated_tests_executed: false };
    publicValue(receipt); save('/ats-private/public-receipt.json', receipt);
    console.log(JSON.stringify(receipt));
  } else {
    phase = 'owner_cleanup';
    const state = JSON.parse(readFileSync('/ats-private/private-sessions.json', 'utf8'));
    const receipt = JSON.parse(readFileSync('/ats-private/public-receipt.json', 'utf8'));
    check(state.run_id === RUN && receipt.run_id === RUN && receipt.returned_slug === state.slug);
    check(/^[A-Za-z0-9_-]{1,256}$/.test(state.slug));
    const owner = state.sessions[0];
    check(owner.actor_ref === 'member_a' && owner.expected_username === `ats_author_${RUN}`
          && owner.origin === PUBLIC_ORIGIN && owner.header_name === 'Authorization'
          && owner.header_value.startsWith('Token ') && owner.expires_at > Date.now() / 1000);
    const token = owner.header_value.slice(6);
    privateValues.add(token);
    user(await request('GET', '/api/user', 200, undefined, token),
         { username: owner.expected_username, email: `ats-author-${RUN}@example.invalid` });
    await request('DELETE', `/api/articles/${state.slug}`, 204, undefined, token);
    const missing = await request('GET', `/api/articles/${state.slug}`, 404, undefined, token);
    check(missing?.errors?.article?.[0] === 'not found');
    const result = { run_id: RUN, status: 'owner_article_cleaned', returned_slug: state.slug,
                     requests: attempts, response_bytes: totalBytes, events };
    publicValue(result); save('/ats-private/cleanup-receipt.json', result); console.log(JSON.stringify(result));
  }
} catch {
  // Never forward errors, raw HTTP bodies, credentials or Node/Bun exception text.
  console.error(JSON.stringify({ code: 'REALWORLD_SETUP_STOPPED_NO_RETRY', action: action === 'seed' || action === 'cleanup' ? action : 'unsupported',
    phase, requests: attempts, completed, unknown_mutation_possible: true }));
  process.exitCode = 2;
}
