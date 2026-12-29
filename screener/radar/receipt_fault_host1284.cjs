'use strict';
// AI post-ASK independent host boundary: bypassing the disabled page controls
// must not dispatch on sticky receipt fault, and malformed/stale context remains denied.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{bindPilot}=require('./browser_host1264.cjs');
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
  s=open();const url='file:///isolated-ai.html',frame={url:()=>url},page={mainFrame:()=>frame},src={frame,page},foreign={frame:{url:()=>url},page};
  const bind=bindPilot(s,url),doc='11111111-1111-4111-8111-111111111111',next='22222222-2222-4222-8222-222222222222';
  const send=(op,rev,sym='ALTUSDT',d=doc,source=src)=>bind(source,{op,rev,sym,doc:d});
  A.equal((await send('open',1)).view.state,'historical_delivery_unresolved');
  await A.rejects(send('ack',2,'ALTUSDT',doc,foreign),/pilot-binding-context/);
  await A.rejects(send('ack',1),/pilot-binding-context/);
  await A.rejects(send('ack',2,'SYNUSDT'),/pilot-binding-context/);
  A.deepEqual(rec(),prior);A.deepEqual(T(),t0);
  const fault=await send('ack',2);A.equal(fault.view.state,'receipt_fault');A.equal(fault.view.snapshot,null);A.equal(fault.doc,doc);A.equal(fault.rev,2);
  const rows=rec();A.deepEqual(rows.slice(0,3),prior);A.equal(rows.length,4);A.equal(rows[3].attempt,prior[0].attempt);
  for(const [op,rev,sym] of [['refresh',3,'ALTUSDT'],['ack',4,'ALTUSDT'],['refresh',5,'SYNUSDT'],['select',6,'ALTUSDT']]){
   const r=await send(op,rev,sym);A.equal(r.view.state,'receipt_fault');A.equal(r.view.snapshot,null);A.equal(r.rev,rev);
   A.deepEqual(rec(),rows);A.deepEqual(T(),t0);A.equal(hits,0);
  }
  await A.rejects(send('ack',7),/pilot-binding-context/); // no valid rebind after sticky fault
  A.equal((await send('open',1,'SYNUSDT',next)).view.state,'receipt_fault');
  await A.rejects(send('refresh',8),/pilot-binding-context/); // retired document
  A.equal((await send('refresh',2,'SYNUSDT',next)).view.state,'receipt_fault');
  A.deepEqual(rec(),rows);A.deepEqual(T(),t0);A.equal(hits,0);
  console.log('PASS direct host: wrong frame/stale/wrong-symbol ACK denied; exact single partial closure; direct same/other symbol refresh, ACK, select and new-document fault stay empty; retired doc denied; zero T/GET changes.');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
