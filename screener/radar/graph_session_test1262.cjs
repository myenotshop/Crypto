'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process');
const {DatabaseSync}=require('node:sqlite'),{GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const row=(n,i)=>[base-(7-i)*step,''+(100+n),''+(105+n),''+(99+n),''+(102+n),'1',base-(7-i)*step+step-1];
const rows=n=>Array.from({length:8},(_,i)=>row(n,i));
const time=JSON.stringify({serverTime:now}), data=n=>JSON.stringify(rows(n));
function http(data,status=200,extra=''){return `HTTP/1.1 ${status} Fixture\r\nContent-Type: application/json\r\nContent-Length: ${Buffer.byteLength(data)}\r\n${extra}Connection: close\r\n\r\n${data}`}
function py(gate){const r=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname,encoding:'utf8'});A.equal(r.status,0,r.stderr)}
function query(file){const db=new DatabaseSync(file,{readOnly:true});try{return db.prepare('select event,detail from receipts order by seq').all().map(r=>[r.event,r.detail])}finally{db.close()}}
async function test(replies,run){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'graph1262-')),gate=path.join(root,'gate'),receipt=path.join(root,'receipt.sqlite');
 py(gate);provisionReceipt(receipt);let hits=0,bad=0,seenResolve,seen=new Promise(r=>seenResolve=r),held=[],sockets=new Set(),owners=[],atGet=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x.toString();if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');A.ok(b.startsWith('GET /fixture HTTP/1.1\r\n'));atGet.push(query(receipt).at(-1));const r=replies[hits++];seenResolve(hits);if(r==='hold'){held.push(s);return}if(!r){bad++;s.destroy();return}s.end(r)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const open=()=>{const x=new GraphSession({receipt,gate,port:server.address().port,html});owners.push(x);return x};
 try{await run({open,hits:()=>hits,atGet,seen,held,receipt,gate});A.equal(bad,0)}
 finally{owners.forEach(o=>{try{o.close()}catch(_){}});sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
(async()=>{
 await test([http(time),http(data(0)),http(time),http(data(1))],async f=>{
  const s=f.open();s.setContext(5,'SYNUSDT');A.equal(s.view.snapshot,null);const v=await s.refresh();
  A.equal(v.state,'current_synthetic');A.equal(v.snapshot.rows.length,7);A.equal(v.snapshot.rows.at(-1)[0],base-step);A.equal(v.snapshot.rows.at(-1)[4],102);A.ok(Object.isFrozen(v.snapshot.rows[0]));
  A.deepEqual(f.atGet,[['read_intent','time'],['read_intent','klines']]);const hist=s.history()[0];A.equal(hist.events.at(-1).event,'validated_candidate');A.equal(hist.phase,4);
  s.setContext(5,'SYNUSDT');A.equal(s.view.snapshot,null);let v2=await s.refresh();A.equal(v2.snapshot.rows.at(-1)[4],103);A.notEqual(v2.snapshot.attempt,v.snapshot.attempt);
  A.equal(f.hits(),4);A.equal(s.history().length,2);s.close();const fresh=f.open();fresh.setContext(5,'SYNUSDT');A.equal(fresh.view.snapshot,null);A.equal(f.hits(),4);
  console.log('PASS 2 concurrent-free explicit snapshots: durable read intents before actual GET, 7 closed rows, distinct attempts, no historical current after reopen');
 });
 await test([http(time),http(data(0)),http(time),http('[1')],async f=>{
  const s=f.open();s.setContext(1,'SYNUSDT');await s.refresh();const pending=s.refresh();A.equal(s.view.state,'loading');A.equal(s.view.snapshot,null);await A.rejects(pending,/no-packet:invalid-json/);
  A.equal(s.view.state,'failed_invalid_payload');A.equal(s.view.snapshot,null);A.equal(f.hits(),4);
  const last=s.history().at(-1);A.equal(last.events.at(-1).event,'failed_invalid_payload');A.deepEqual(JSON.parse(last.events.at(-1).detail),{endpoint:'klines',reason:'invalid-json',sha256:require('node:crypto').createHash('sha256').update('[1').digest('hex'),bytes:2,source:'synthetic_loopback',routeMode:'legacy_fixture'});A.equal(last.phase,3);
  console.log('PASS failed second payload: previous current erased, receipt identifies complete invalid payload, no repeat');
 });
 await test([http(time),http(JSON.stringify(rows(0).slice(0,3)))],async f=>{
  const s=f.open();s.setContext(1,'SYNUSDT');await A.rejects(s.refresh());A.equal(s.view.state,'failed_no_candidate');A.equal(s.view.snapshot,null);
  A.equal(s.history()[0].phase,4);A.equal(f.hits(),2);console.log('PASS complete receipts but semantic guard invalid: no snapshot');
 });
 await test(['hold',http(time),http(data(2))],async f=>{
  const s=f.open();s.setContext(5,'SYNUSDT');let old=s.refresh();await f.seen;await A.rejects(s.refresh(),/graph-busy/);
  s.setContext(5,'SYNUSDT');A.equal(s.view.snapshot,null);f.held[0].end(http(time));await A.rejects(old);A.equal(s.view.state,'no_current_snapshot');
  A.equal(s.history()[0].events.at(-1).event,'superseded');A.equal(f.hits(),1);
  const got=await s.refresh();A.equal(got.snapshot.rows[0][4],104);A.equal(f.hits(),3);console.log('PASS same-generation switch while read, old attempt superseded, no stale kline/publish, new explicit complete pair');
 });
 await test([http(time),http(data(0))],async f=>{
  let db=new DatabaseSync(f.receipt);db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run('00000000-0000-0000-0000-000000000001',5,'SYNUSDT','started','synthetic_loopback');db.close();
  const s=f.open();s.setContext(5,'SYNUSDT');await A.rejects(s.refresh(),/historical-delivery-unresolved/);A.equal(f.hits(),0);
  s.acknowledgeUnknowns();A.equal(s.history()[0].events.at(-1).event,'unresolved_on_restart');A.equal(s.view.snapshot,null);
  await s.refresh();A.equal(f.hits(),2);console.log('PASS historical incomplete receipt blocked until explicit unknown acknowledgement; no automatic GET or recovered view (seeded valid history, not process crash)');
 });
 await test([],async f=>{
  const s=f.open();s.setContext(1,'SYNUSDT');const db=new DatabaseSync(f.receipt);db.exec('BEGIN IMMEDIATE');
  try{await A.rejects(s.refresh());A.equal(f.hits(),0);A.equal(s.view.state,'receipt_fault');A.equal(s.view.snapshot,null)}finally{db.exec('ROLLBACK');db.close()}
  await A.rejects(s.refresh(),/session-unavailable/);A.equal(f.hits(),0);console.log('PASS real SQLite busy before start: zero GET, sticky receipt fault');
 });
 await test(['hold'],async f=>{
  const s=f.open();s.setContext(1,'SYNUSDT');const p=s.refresh();await f.seen;
  const db=new DatabaseSync(f.receipt);db.exec('BEGIN IMMEDIATE');
  try{f.held[0].end(http(time));await A.rejects(p);A.equal(f.hits(),1);A.equal(s.view.state,'receipt_fault');A.equal(s.view.snapshot,null)}finally{db.exec('ROLLBACK');db.close()}
  const h=query(f.receipt);A.deepEqual(h,[['started','synthetic_loopback'],['read_intent','time']]);await A.rejects(s.refresh());A.equal(f.hits(),1);
  console.log('PASS real SQLite busy after delivered time: no second GET or snapshot; unfinished receipt available for explicit recovery');
 });
 console.log('PASS 7/7 actual synthetic graph session scenarios, no GUI/live claim');
})().catch(e=>{console.error(e);process.exitCode=1});
