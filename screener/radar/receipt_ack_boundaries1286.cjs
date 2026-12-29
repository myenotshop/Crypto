'use strict';
// Post-ASK boundary check: actual SQLite refusal before first/at last terminal
// plus receipt identity loss before any ACK write. No native UI, crash or market.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]);
function sql(file,q){const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare(q).all()}finally{d.close()}}
async function run(mode){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-aj-boundary-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);const db=new DatabaseSync(receipt);
 for(let i=0;i<3;i++)db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run('00000000-0000-0000-0000-'+String(i+1).padStart(12,'0'),i,i===1?'ALTUSDT':'SYNUSDT','started','synthetic_loopback');
 if(mode!=='identity')db.exec(`CREATE TRIGGER fail_terminal BEFORE INSERT ON receipts WHEN NEW.event='unresolved_on_restart' AND (SELECT count(*) FROM receipts WHERE event='unresolved_on_restart')=${mode} BEGIN SELECT RAISE(ABORT,'injected terminal'); END;`);
 db.close();
 const rec=()=>sql(receipt,'SELECT * FROM receipts ORDER BY seq'),T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT * FROM events ORDER BY seq'),prior=rec(),t0=T();
 let hits=0,sockets=new Set(),s;const srv=net.createServer(x=>{sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('data',()=>{hits++;x.destroy()});x.on('error',()=>{})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const open=()=>new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});
 try{
  s=open();s.setContext(1,'ALTUSDT');A.equal(s.view.state,'historical_delivery_unresolved');
  if(mode==='identity'){fs.copyFileSync(receipt,receipt+'.new');fs.renameSync(receipt+'.new',receipt);}
  A.throws(()=>s.acknowledgeUnknowns(),mode==='identity'?/receipt-replaced/:/injected terminal/);
  A.equal(s.view.state,'receipt_fault');A.equal(s.view.snapshot,null);A.equal(s.view.markMayBePartial,mode==='identity'?undefined:true);
  const n=mode==='identity'?0:mode,rows=rec();A.deepEqual(rows.slice(0,prior.length),prior);A.equal(rows.length,3+n);
  A.deepEqual(rows.slice(3).map(x=>x.attempt),prior.slice(0,n).map(x=>x.attempt));A.deepEqual(T(),t0);A.equal(hits,0);
  A.throws(()=>s.acknowledgeUnknowns(),/session-unavailable/);await A.rejects(s.refresh(),/session-unavailable/);A.deepEqual(rec(),rows);A.deepEqual(T(),t0);A.equal(hits,0);
  s.close();s=null;
  if(mode!=='identity'){
   const d=new DatabaseSync(receipt);d.exec('DROP TRIGGER fail_terminal');d.close();
   s=open();s.setContext(2,'SYNUSDT');A.equal(s.view.state,'historical_delivery_unresolved');
   const counts=new Map();prior.slice(n).forEach(x=>counts.set(x.symbol,(counts.get(x.symbol)||0)+1));
   A.deepEqual(s.view.unknownHistory,[...counts.keys()].sort().map(symbol=>({symbol,count:counts.get(symbol)})));
   s.acknowledgeUnknowns();A.equal(s.view.state,'no_current_snapshot');A.deepEqual(rec().slice(0,rows.length),rows);
   A.deepEqual(rec().slice(3).map(x=>x.attempt),prior.map(x=>x.attempt));A.equal(rec().length,6);A.deepEqual(T(),t0);A.equal(hits,0);
  }
  console.log('PASS',mode,'committed before fault',n,'markMayBePartial',mode==='identity'?'absent':'true','GET0 / T unchanged');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{for(const m of [0,2,'identity'])await run(m)})().catch(e=>{console.error(e);process.exitCode=1});
