// Bounded read-only aggregates. Identifiers come from the reviewed target config.
import fs from 'node:fs';
import {Database} from 'bun:sqlite';
const p=JSON.parse(fs.readFileSync('/opt/policy.json','utf8'));
const valid=v=>typeof v==='string'&&/^[A-Za-z_][A-Za-z0-9_]{0,62}$/.test(v);
if(!/^[A-Za-z0-9_.-]{1,64}\.db$/.test(p.database)||!Array.isArray(p.tables)||p.tables.length>8)process.exit(3);
const db=new Database('/data/'+p.database,{readonly:true});
try {
  const counts={},ids={};
  for(const t of p.tables) {
    if(!valid(t.name)||!valid(t.id_column))throw new Error('IDENTIFIER_DENIED');
    counts[t.name]=db.query(`SELECT count(*) AS n FROM "${t.name}"`).get().n;
    if(!Number.isSafeInteger(counts[t.name])||counts[t.name]<0||counts[t.name]>32)throw new Error('DATASET_LIMIT');
    ids[t.name]=db.query(`SELECT "${t.id_column}" AS id FROM "${t.name}" ORDER BY "${t.id_column}" LIMIT 33`).all().map(v=>v.id);
  }
  console.log(JSON.stringify({kind:'readonly_profile_dataset',integrity:db.query('PRAGMA integrity_check').get().integrity_check,
    table_counts:counts,ids,database_bytes_exported:false}));
}finally{db.close();}
