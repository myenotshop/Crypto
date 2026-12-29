'use strict';
// Actual bounded synthetic loopback, distinct previous in-flight failure and
// current pre-dispatch denial by T. No live network, no modification of T.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','103','1',base-(7-i)*step+step-1]));
const http=(d,n=Buffer.byteLength(d))=>`HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: ${n}\r\nConnection: close\r\n\r\n${d}`;
const hold='HTTP/1.1 503 Fixture\r\nRetry-After: 120\r\nContent-Length: 0\r\nConnection: close\r\n\r\n';
function query(file,table){const db=new DatabaseSync(file,{readOnly:true});try{return db.prepare('SELECT * FROM '+table+' ORDER BY seq').all()}finally{db.close()}}
async function test(kind){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'enot-am-deny-')),receipt=path.join(root,'receipt.sqlite'),gate=path.join(root,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 let wire=[],sockets=new Set(),owners=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let buf='';s.on('data',b=>{buf+=b;if(!buf.includes('\r\n\r\n'))return;s.removeAllListeners('data');const l=buf.split('\r\n')[0];wire.push(l);
   if(l==='GET /fixture/time HTTP/1.1')s.end(http(time));else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(l))s.end(wire.length===4?(kind==='unknown'?http('[1',3):hold):http(data));else{s.destroy()}
 })});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const open=()=>{const s=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:true});owners.push(s);return s};
 const R=()=>query(receipt,'receipts'),T=()=>query(tfile,'events');
 try{
  let s=open();s.setContext(1,'SYNUSDT');A.equal((await s.refresh()).state,'current_synthetic');A.equal(wire.length,2);
  await A.rejects(s.refresh(),kind==='unknown'?/body-truncated/:/non-200-header-only/);
  A.equal(s.view.state,'failed_unknown_delivery');A.equal(s.view.snapshot,null);A.equal(wire.length,4);A.equal(s.history().at(-1).phase,3);
  const beforeT=fs.readFileSync(tfile),prior=R();A.equal(T().at(-1).kind,kind);A.equal(prior.length,11);
  for(const sym of ['SYNUSDT','ALTUSDT']){
   s.setContext(sym==='SYNUSDT'?2:3,sym);await A.rejects(s.refresh(),kind==='unknown'?/unknown:transport-opaque:not-dispatched/:/hold:not-dispatched/);
   A.equal(wire.length,4);A.deepEqual(fs.readFileSync(tfile),beforeT);A.equal(s.view.snapshot,null);
   const h=s.history().at(-1);A.equal(h.done,true);A.equal(h.phase,1);
   const expected=old?'failed_unknown_delivery':'failed_not_dispatched';
   A.equal(s.view.state,expected);A.deepEqual(h.events.map(x=>x.event),['started','read_intent',expected]);
   A.equal(h.events.at(-1).detail,old?'delivery_unknown_not_no_get':JSON.stringify({endpoint:'time',reason:'authority-'+kind,source:'synthetic_loopback',routeMode:'bound_fixture'}));
  }
  A.deepEqual(R().slice(0,prior.length),prior);const rows=R(),receiptBytes=fs.readFileSync(receipt);
  s.close();s=open();s.setContext(4,'SYNUSDT');A.equal(s.view.state,'no_current_snapshot');A.deepEqual(R(),rows);A.deepEqual(fs.readFileSync(receipt),receiptBytes);A.equal(wire.length,4);
  A.deepEqual(fs.readFileSync(tfile),beforeT);
  console.log(old?'REPRO AL':'PASS AM',kind,'previous transport failure remains unknown; two new denied intents GET+0, T byte-identical; terminal history preserved at reopen');
 }finally{owners.forEach(s=>{try{s.close()}catch{}});sockets.forEach(x=>x.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
(async()=>{for(const kind of ['unknown','hold'])await test(kind)})().catch(e=>{console.error(e);process.exitCode=1});
