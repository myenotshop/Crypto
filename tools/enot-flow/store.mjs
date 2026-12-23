import { DatabaseSync, backup } from 'node:sqlite';
import { mkdirSync } from 'node:fs';
import { join } from 'node:path';
import assert from 'node:assert/strict';

export const pairs = ['BTCUSDT','ETHUSDT','SOLUSDT','XRPUSDT','DOGEUSDT','LINKUSDT'];
export const markets = ['spot','um'];
export function code(m,s) {
  if (!markets.includes(m) || !pairs.includes(s)) throw Error('unknown series');
  return markets.indexOf(m)*pairs.length+pairs.indexOf(s);
}
export const name = k => markets[Math.floor(k/pairs.length)]+'/'+pairs[k%pairs.length];
const positive = n => Number.isSafeInteger(n) && n>0;
export function decimal(s) {
  if (typeof s!=='string' || !/^\d+(\.\d+)?$/.test(s) || !(Number(s)>0) || !Number.isFinite(+s)) throw Error('bad decimal');
  return s;
}

export function openStore(file) {
  const db = new DatabaseSync(file);
  db.exec(`PRAGMA journal_mode=WAL; PRAGMA synchronous=FULL; PRAGMA busy_timeout=3000;
    CREATE TABLE IF NOT EXISTS trades(
      k INTEGER,id INTEGER,t INTEGER,received INTEGER,price TEXT,qty TEXT,
      maker INTEGER,via TEXT,PRIMARY KEY(k,id)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS gaps(k INTEGER,lo INTEGER,hi INTEGER,PRIMARY KEY(k,lo)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS oi(k INTEGER,received INTEGER,t INTEGER,value TEXT,error TEXT,
      PRIMARY KEY(k,received)) WITHOUT ROWID;
    CREATE TABLE IF NOT EXISTS health(at INTEGER,kind TEXT,detail TEXT);
    CREATE VIEW IF NOT EXISTS flow AS SELECT k,id,t,received,via,
      (CASE maker WHEN 1 THEN -1 ELSE 1 END)*CAST(price AS REAL)*qty AS delta_usdt FROM trades;`);
  const sql = s => db.prepare(s);
  const last = sql('SELECT max(id) AS id FROM trades WHERE k=?');
  const insert = sql('INSERT OR IGNORE INTO trades VALUES(?,?,?,?,?,?,?,?)');
  const addGap = sql('INSERT INTO gaps VALUES(?,?,?)');
  const remove = sql('DELETE FROM gaps WHERE k=? AND lo=?');
  const within = sql('SELECT lo,hi FROM gaps WHERE k=? AND lo<=? AND hi>=? LIMIT 1');
  const read = sql('SELECT * FROM trades WHERE k=? AND id=?');
  const log = sql('INSERT INTO health VALUES(?,?,?)');
  const oi = sql('INSERT INTO oi VALUES(?,?,?,?,?)');
  function batch(rows) {
    if (!rows.length) return 0;
    let added=0;
    db.exec('BEGIN IMMEDIATE');
    try {
      for(const {k,x,via,received} of rows) {
        if(!Number.isInteger(k)||k<0||k>=12 || !positive(x.a)||!positive(x.T)||
           !positive(received)||typeof x.m!=='boolean'||!['ws','rest'].includes(via)) throw Error('bad event');
        const prev=last.get(k).id;
        if(!insert.run(k,x.a,x.T,received,decimal(x.p),decimal(x.q),+x.m,via).changes) {
          const old=read.get(k,x.a);
          if(old.t!==x.T || +old.price!==+x.p || +old.qty!==+x.q || old.maker!==+x.m) throw Error('conflicting trade '+name(k)+' '+x.a);
          continue;
        }
        added++;
        if (prev!==null && x.a>prev+1) {
          addGap.run(k,prev+1,x.a-1);
          log.run(received,'gap',JSON.stringify([name(k),prev+1,x.a-1]));
        } else if(prev!==null && x.a<prev) {
          const hole=within.get(k,x.a,x.a);
          if(hole) {
            remove.run(k,hole.lo);
            if(hole.lo<x.a) addGap.run(k,hole.lo,x.a-1);
            if(x.a<hole.hi) addGap.run(k,x.a+1,hole.hi);
          }
        }
      }
      db.exec('COMMIT');
      return added;
    } catch(err) { db.exec('ROLLBACK'); throw err; }
  }
  return {db,batch,log:(kind,msg)=>log.run(Date.now(),kind,msg),
    holes:()=>sql('SELECT * FROM gaps ORDER BY k,lo').all(),
    interest:(s,received,x,err=null)=>{
      if(!err && (x.symbol!==s||!positive(x.time))) throw Error('bad OI');
      oi.run(code('um',s),received,err?null:x.time,err?null:decimal(x.openInterest),err);
    }};
}

// Offsets are never fabricated. A gap in IDs is reported until REST supplies every ID.
export function signature(db) {
  return ['SELECT k,count(*) n,max(id) id FROM trades GROUP BY k ORDER BY k',
    'SELECT k,count(*) n,max(received) at FROM oi GROUP BY k ORDER BY k',
    'SELECT * FROM gaps ORDER BY k,lo','SELECT count(*) n FROM health'].map(q=>db.prepare(q).all());
}
export async function snapshot(db,dir) {
  // Caller holds exclusive writer lock. Never replace an older backup.
  mkdirSync(dir,{mode:0o700});
  const target=join(dir,'enot.sqlite');
  await backup(db,target);
  const check=new DatabaseSync(target,{readOnly:true});
  try {
    assert.equal(check.prepare('PRAGMA quick_check').get().quick_check,'ok');
    assert.deepEqual(signature(check),signature(db));
    return signature(check)[0];
  } finally {check.close();}
}
