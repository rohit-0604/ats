// Trusted observer only: bounded read-only aggregate evidence, no credentials/DB export.
import { Database } from 'bun:sqlite';
const database = new Database('/data/vikunja.db', { readonly: true });
try {
  const tables = ['users', 'projects', 'tasks'];
  const counts = Object.fromEntries(tables.map(table => [table, database.query(`SELECT count(*) AS n FROM ${table}`).get().n]));
  const ids = Object.fromEntries(['projects', 'tasks'].map(table => [table, database.query(`SELECT id FROM ${table} ORDER BY id LIMIT 33`).all().map(row => row.id)]));
  if (Object.values(counts).some(n => !Number.isSafeInteger(n) || n < 0 || n > 32)) throw new Error('DATASET_BOUND');
  console.log(JSON.stringify({ kind: 'readonly_vikunja_dataset_observation', integrity: database.query('PRAGMA integrity_check').get().integrity_check,
    table_counts: counts, ids, database_bytes_exported: false }));
} finally { database.close(); }
