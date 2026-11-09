// Read-only dataset evidence. Run as target uid 1000 after exact setup approval.
// Never export database bytes, usernames, email addresses or password hashes.
import { Database } from 'bun:sqlite';
import { createHash } from 'node:crypto';

let database;
try {
  database = new Database('/data/realworld.db', { readonly: true, strict: true });
  database.run('PRAGMA query_only = ON');
  database.run('BEGIN');
  const integrity = database.query('PRAGMA integrity_check').get();
  if (integrity?.integrity_check !== 'ok') throw new Error('INTEGRITY');
  const counts = {};
  for (const table of ['User', 'Article', 'Comment', 'Tag']) {
    const row = database.query(`SELECT count(*) AS count FROM "${table}"`).get();
    if (!Number.isSafeInteger(row.count) || row.count < 0) throw new Error('COUNTS');
    counts[table] = row.count;
  }
  // SQLite serialization includes the current read transaction/WAL view; hashing
  // only the main file of a live WAL database would omit committed changes.
  const snapshot = database.serialize();
  const digest = createHash('sha256').update(snapshot).digest('hex');
  database.run('ROLLBACK');
  database.close(true); database = undefined;
  console.log(JSON.stringify({ kind: 'readonly_dataset_observation', integrity: 'ok',
    table_counts: counts, sqlite_serialized_sha256: digest, database_bytes_exported: false }));
} catch {
  try { database?.close(true); } catch { /* Fixed failure below; no raw diagnostics. */ }
  console.error('{"code":"REALWORLD_DATASET_OBSERVATION_FAILED"}'); process.exitCode = 2;
}
