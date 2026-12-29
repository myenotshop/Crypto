'use strict';
// Post-ASK: already-open GraphSession encountering a same-inode external
// contradiction before a new operation. Simulated corruption, not supported
// concurrent writers, not proof of tamper resistance.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]);
async function run(op){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ak-preflight-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);let hits=0,sockets=new Set(),s;
 const srv=net.createServer(x=>{sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('data',()=>{hits++;x.destroy()});x.on('error',()=>{})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 try{
  s=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});s.setContext(1,'SYNUSDT');A.equal(s.view.state,'no_current_snapshot');
  const ino=fs.statSync(receipt).ino;
  const d=new DatabaseSync(receipt),insert=d.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)'),id='00000000-0000-4000-8000-000000000001';
  for(const [event,detail] of [['started','synthetic_loopback'],['read_intent','time'],['failed_no_candidate','no_complete_candidate']])insert.run(id,1,'SYNUSDT',event,detail);
  d.close();A.equal(fs.statSync(receipt).ino,ino);
  const r0=fs.readFileSync(receipt),t0=fs.readFileSync(path.join(gate,'gate.sqlite'));
  if(op==='refresh')await A.rejects(s.refresh(),/receipt-terminal/);
  else if(op==='ack')A.throws(()=>s.acknowledgeUnknowns(),/receipt-terminal/);
  else s.setContext(2,'ALTUSDT');
  A.equal(s.view.state,'receipt_fault');A.equal(s.view.snapshot,null);A.equal(s.view.markMayBePartial,undefined);
  A.throws(()=>s.setContext(3,'SYNUSDT'),/session-unavailable/);await A.rejects(s.refresh(),/session-unavailable/);A.throws(()=>s.acknowledgeUnknowns(),/session-unavailable/);
  A.deepEqual(fs.readFileSync(receipt),r0);A.deepEqual(fs.readFileSync(path.join(gate,'gate.sqlite')),t0);A.equal(hits,0);
  console.log('PASS',op,'already-open receipt semantic preflight sticky fault, no mark claim, no GET or receipt/T mutation');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{for(const op of ['refresh','ack','select'])await run(op)})().catch(e=>{console.error(e);process.exitCode=1});
