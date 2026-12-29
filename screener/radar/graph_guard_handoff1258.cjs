'use strict';
// Reuse, not rewrite, exact existing graph math from a freshly regenerated
// pinned synthetic-only HTML. Execute no DOM/network code; read serves only
// verified V loopback packets and explicit synthetic request context.
// node graph_guard_handoff1258.cjs Enot-SYNTHETIC.html guard-packets.json
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),A=require('node:assert/strict');
const H='ca1cd119eaa4d6fc0e86e8afdf44c5f7d78907c09803297cfa3eb7348fe43bea';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const html=fs.readFileSync(process.argv[2]);
A.equal(sha(html),H,'wrong generated HTML'); const text=html.toString('utf8');
A.ok(text.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
function slice(a,b){A.equal(text.split(a).length,2,'ambiguous start '+a);let i=text.indexOf(a),j=text.indexOf(b,i+a.length);A.ok(j>i);return text.slice(i,j)}
const code=slice("const frames={'1m':'1 м'",'// AI02\x27s equal adjacent bars')+
           '\n'+slice('function decodeKlines(raw,f){','const stamp=')+'\nmarket';
const market=vm.runInNewContext(code,{}, {timeout:1000});
const packets=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
function get(key,expected){
 const p=packets[key]; A.ok(p); A.equal(p.source,'synthetic_loopback');
 A.deepEqual(p.intent,expected); const raw=Buffer.from(p.body64,'base64');A.equal(sha(raw),p.sha256);
 return JSON.parse(raw.toString('utf8'));
}
const current={generation:8,symbol:'SYNUSDT',interval:'1m'};
const time=get('time',{...current,endpoint:'time'}).serverTime; const step=60000, aligned=Math.floor(time/step)*step;
async function run(key,good){
 const calls=[];
 const read=async path=>{
  calls.push(path);
  if(path==='time')return get('time',{...current,endpoint:'time'});
  A.equal(path,'klines?symbol=SYNUSDT&interval=1m&limit=151');
  return get(key,{...current,endpoint:'klines'});
 };
 if(good){
  const rows=await market(current.symbol,current.interval,read,null);
  A.equal(rows.length,7); A.equal(rows.at(-1)[0],aligned-step);
  A.equal(rows[0][0],aligned-7*step); A.equal(rows.at(-1)[4],102);
  for(const row of rows)A.ok(row[0]+step<=time);
  console.log('PASS valid: 7 closed rows, current candle excluded from structure');
 }else{
  await A.rejects(()=>market(current.symbol,current.interval,read,null));
  console.log('PASS existing guard rejected',key);
 }
 A.equal(calls.length,2);
}
(async()=>{
 await run('valid',true);
 for(const key of ['gap','badprice','stale','futuregap','too-few'])await run(key,false);
 const bad={...current,generation:9,endpoint:'klines'};
 A.throws(()=>get('valid',bad));
 A.throws(()=>get('valid',{...current,endpoint:'time'}));
 console.log('PASS 6/6 existing market math + 2/2 context refusals; all synthetic; no DOM/freshness wrapper/radar/live');
})().catch(e=>{console.error(e);process.exitCode=1});
