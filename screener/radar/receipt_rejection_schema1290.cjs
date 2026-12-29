'use strict';
// Synthetic seeded receipt negative controls; no claim of authenticity.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),crypto=require('node:crypto'),cp=require('node:child_process'),net=require('node:net'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),sha=s=>crypto.createHash('sha256').update(s).digest('hex');
const id='00000000-0000-4000-8000-000000000001',time={endpoint:'time',sha256:sha('{}'),bytes:2,source:'synthetic_loopback',routeMode:'bound_fixture'};
const good={endpoint:'klines',reason:'invalid-json',sha256:sha('[1'),bytes:2,source:'synthetic_loopback',routeMode:'bound_fixture'};
const cases=[
 ['phase0',0,good],['phase2',2,good],['phase4',4,good],
 ['wrong endpoint',3,{...good,endpoint:'time'}],['reason',3,{...good,reason:'body-truncated'}],
 ['hash length',3,{...good,sha256:'a'.repeat(64)+'\n'}],['hash upper',3,{...good,sha256:'A'.repeat(64)}],
 ['negative bytes',3,{...good,bytes:-1}],['fractional bytes',3,{...good,bytes:1.5}],
 ['oversize',3,{...good,bytes:262145}],['zero inconsistent SHA',3,{...good,bytes:0}],
 ['source',3,{...good,source:'market'}],['mixed route',3,{...good,routeMode:'legacy_fixture'}],
 ['extra field',3,{...good,body:'[1'}],['old time detail with new rejection',3,good,true],
 ['noncanonical',3,JSON.stringify(good,null,2)],
];
async function test([name,phase,e,legacy],invalid){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'enot-al-schema-')),receipt=path.join(root,'receipt.sqlite'),gate=path.join(root,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 const db=new DatabaseSync(receipt),ins=db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)');
 const prefix=[['started','synthetic_loopback'],['read_intent','time'],['read_delivered',legacy?'time':JSON.stringify(time)],['read_intent','klines'],['read_delivered',JSON.stringify({...time,endpoint:'klines'})]];
 for(const [event,detail] of [...prefix.slice(0,phase+1),['failed_invalid_payload',typeof e==='string'?e:JSON.stringify(e)]])ins.run(id,1,'SYNUSDT',event,detail);db.close();
 const beforeR=fs.readFileSync(receipt),beforeT=fs.readFileSync(tfile);let s,gets=0,sockets=new Set();const server=net.createServer(x=>{sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('error',()=>{});x.on('data',()=>gets++);});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const open=()=>new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:true});
 try{
  if(invalid)A.throws(open,/receipt-(terminal|invalid-payload)/);
  else{s=open();s.setContext(1,'SYNUSDT');A.equal(s.history()[0].done,true);A.equal(s.history()[0].phase,phase);A.equal(s.view.state,'no_current_snapshot');s.close();s=null}
  A.equal(gets,0);A.deepEqual(fs.readFileSync(receipt),beforeR);A.deepEqual(fs.readFileSync(tfile),beforeT);
  console.log('PASS',name,invalid?'refused before owner':'structurally accepted', 'GET0 receipt/T unchanged');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
(async()=>{
 for(const c of cases)await test(c,true);
 for(const c of [['valid klines',3,good],['valid time empty',1,{...good,endpoint:'time',bytes:0,sha256:sha('')}],['valid legacy time',1,{...good,endpoint:'time',routeMode:'legacy_fixture'}]])await test(c,false);
 console.log('PASS 16 contradictory/invalid metadata rows refused, 3 structurally consistent controls accepted. No proof of receipt authenticity.');
})().catch(e=>{console.error(e);process.exitCode=1});
