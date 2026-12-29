'use strict';
// Separate after-ASK test: one explicit global acknowledgement can encounter
// a real SQLite error between per-attempt transactions. No actual crash or
// power loss; inject a deterministic local SQL trigger with a temp receipt.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]);
const sql=(file,q)=>{const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare(q).all()}finally{d.close()}};
(async()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ah-partial-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);const d=new DatabaseSync(receipt);
 const insert=d.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)');
 for(let i=0;i<3;i++)insert.run('00000000-0000-0000-0000-'+String(i+1).padStart(12,'0'),i,i===1?'ALTUSDT':'SYNUSDT','started','synthetic_loopback');
 d.exec("CREATE TRIGGER injected_failure BEFORE INSERT ON receipts WHEN NEW.event='unresolved_on_restart' AND NEW.symbol='ALTUSDT' BEGIN SELECT RAISE(ABORT,'injected acknowledgement failure'); END;");d.close();
 const rec=()=>sql(receipt,'SELECT * FROM receipts ORDER BY seq'),T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT * FROM events ORDER BY seq'),prior=rec(),t0=T();
 let hits=0,sockets=new Set(),s;const srv=net.createServer(x=>{sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('data',()=>{hits++;x.destroy()});x.on('error',()=>{})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const open=()=>new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});
 try{
  s=open();s.setContext(1,'ALTUSDT');A.deepEqual(s.view.unknownHistory,[{symbol:'ALTUSDT',count:1},{symbol:'SYNUSDT',count:2}]);
  A.throws(()=>s.acknowledgeUnknowns(),/injected acknowledgement failure/);A.equal(s.view.state,'receipt_fault');A.equal(s.view.snapshot,null);
  A.deepEqual(rec().slice(0,3),prior);A.equal(rec().length,4);A.equal(rec()[3].attempt,prior[0].attempt);A.equal(rec()[3].event,'unresolved_on_restart');A.deepEqual(T(),t0);
  await A.rejects(s.refresh(),/session-unavailable/);A.throws(()=>s.acknowledgeUnknowns(),/session-unavailable/);A.equal(hits,0);s.close();s=null;
  // Explicitly remove only injected fault. Never recreate or reset T/receipt.
  const repair=new DatabaseSync(receipt);repair.exec('DROP TRIGGER injected_failure');repair.close();
  s=open();s.setContext(2,'SYNUSDT');A.equal(s.view.state,'historical_delivery_unresolved');A.deepEqual(s.view.unknownHistory,[{symbol:'ALTUSDT',count:1},{symbol:'SYNUSDT',count:1}]);
  const before=rec();s.acknowledgeUnknowns();A.equal(s.view.state,'no_current_snapshot');A.deepEqual(rec().slice(0,4),before);
  A.deepEqual(rec().slice(3).map(x=>x.attempt),prior.map(x=>x.attempt));A.equal(rec().length,6);A.deepEqual(T(),t0);A.equal(hits,0);
  s.close();s=open();s.setContext(3,'ALTUSDT');A.equal(s.view.state,'no_current_snapshot');A.equal(s.view.snapshot,null);A.equal(rec().length,6);A.deepEqual(T(),t0);A.equal(hits,0);
  console.log('PASS partial ACK: first commit survives second SQL abort, session sticky, on explicit reopen only 2 remaining shown and closed once, prior receipts/T unchanged and zero GET. Not atomic all-or-nothing or crash/power-loss proof.');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
