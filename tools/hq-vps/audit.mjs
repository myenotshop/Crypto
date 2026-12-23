// Read a bounded pilot database offline. Output contains no credentials.
import {DatabaseSync} from 'node:sqlite';
import {name} from './store.mjs';
const db=new DatabaseSync(process.argv[2],{readOnly:true});
db.exec('BEGIN');
const all=q=>db.prepare(q).all();
const series=all(`SELECT k,min(t) first_ms,max(t) last_ms,count(*) n,max(id) last_id,
 max(id)-min(id)+1-count(*) absent,sum(via='rest') repaired,
 round(sum(delta_usdt),4) observed_cvd_usdt FROM flow GROUP BY k ORDER BY k`);
const latency=all(`WITH ordered AS (
 SELECT k,received-t ms,row_number() OVER (PARTITION BY k ORDER BY received-t) r,
 count(*) OVER (PARTITION BY k) n FROM trades WHERE via='ws')
 SELECT k,min(CASE WHEN r*2>=n THEN ms END) p50_raw_ms,
 min(CASE WHEN r*100>=95*n THEN ms END) p95_raw_ms FROM ordered GROUP BY k`);
for(const x of series) {
  Object.assign(x,latency.find(l=>l.k===x.k),{pair:name(x.k)});
  if(x.absent)x.observed_cvd_usdt=null;
}
const oi=all(`WITH a AS (SELECT k,t,error,received-lag(received) OVER
 (PARTITION BY k ORDER BY received) dt FROM oi)
 SELECT k,count(*) polls,sum(error IS NOT NULL) failures,count(distinct t) exchange_times,
 max(dt) largest_interval_ms FROM a GROUP BY k`).map(x=>({...x,pair:name(x.k)}));
const integrity=db.prepare('PRAGMA quick_check').get().quick_check;
const missing=all('SELECT * FROM gaps ORDER BY k,lo');
const health=all("SELECT kind,count(*) n FROM health GROUP BY kind");
const clocks=all("SELECT at,detail FROM health WHERE kind='clock' ORDER BY at DESC LIMIT 8");
const count=series.reduce((s,x)=>s+x.n,0);
const repairs=series.reduce((s,x)=>s+x.repaired,0);
const complete=integrity==='ok'&&series.length===12&&oi.length===6&&
  !missing.length&&series.every(x=>!x.absent)&&oi.every(x=>x.exchange_times>0&&!x.failures);
console.log(JSON.stringify({integrity,count,repairs,missing,health,clocks,series,oi},null,2));
db.exec('COMMIT');db.close();
if(!complete)process.exitCode=2;
