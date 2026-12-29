'use strict';
// Distinguish completed bounded invalid JSON from real incomplete transport.
// Synthetic loopback only; actual receipt and T, not a market or native UI.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','103','1',base-(7-i)*step+step-1]));
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const http=(d,n=Buffer.byteLength(d))=>`HTTP/1.1 200 X\r\nContent-Type: application/json\r\nContent-Length: ${n}\r\nConnection: close\r\n\r\n${d}`;
function query(file,table){const db=new DatabaseSync(file,{readOnly:true});try{return db.prepare('SELECT * FROM '+table+' ORDER BY seq').all()}finally{db.close()}}
const evidence=(body,endpoint)=>({endpoint,reason:'invalid-json',sha256:sha(body),bytes:Buffer.byteLength(body),source:'synthetic_loopback',routeMode:'bound_fixture'});
async function fixture(kind,run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-al-invalid-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 let hits=[],owners=[],sockets=new Set(),bad=[];
 const srv=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',d=>{b+=d;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];hits.push(line);
  if(line==='GET /fixture/time HTTP/1.1')s.end(http(kind==='empty'&&hits.length===1?'':time));
  else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(line)){
   if(hits.length===2&&kind==='complete')s.end(http('[1'));
   else if(hits.length===2&&kind==='truncated')s.end(http('[1',3));
   else s.end(http(data));
  }else{bad.push(line);s.destroy()}
 })});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const open=()=>{const s=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});owners.push(s);return s};
 const T=()=>query(path.join(gate,'gate.sqlite'),'events'),R=()=>query(receipt,'receipts');
 try{await run({open,T,R,hits,receipt,gate});A.deepEqual(bad,[])}
 finally{owners.forEach(s=>{try{s.close()}catch{}});sockets.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{
 for(const kind of ['complete','truncated','empty'])await fixture(kind,async f=>{
  const s=f.open();s.setContext(1,'SYNUSDT');await A.rejects(s.refresh(),kind==='truncated'?/body-truncated/:/no-packet:invalid-json/);
  const last=s.history()[0],expected=kind==='truncated'||old?'failed_unknown_delivery':'failed_invalid_payload';
  A.equal(s.view.state,expected);A.equal(s.view.snapshot,null);A.equal(last.done,true);A.equal(last.phase,kind==='empty'?1:3);
  A.equal(last.events.at(-1).event,expected);A.equal(last.events.at(-1).detail,expected==='failed_unknown_delivery'?'delivery_unknown_not_no_get':JSON.stringify(evidence(kind==='empty'?'':'[1',kind==='empty'?'time':'klines')));
  const count=kind==='empty'?1:2;A.equal(f.hits.length,count);A.equal(f.T().at(-1).kind,kind==='truncated'?'unknown':'ready');const beforeR=f.R(),beforeT=f.T();
  s.close();const fresh=f.open();fresh.setContext(2,'ALTUSDT');A.equal(fresh.view.state,'no_current_snapshot');A.deepEqual(f.R(),beforeR);A.deepEqual(f.T(),beforeT);A.equal(f.hits.length,count);
  if(kind==='truncated'){await A.rejects(fresh.refresh(),/unknown/);A.equal(f.hits.length,count);A.deepEqual(f.T(),beforeT);A.equal(fresh.view.state,old?'failed_unknown_delivery':'failed_not_dispatched')}
  else{A.equal((await fresh.refresh()).state,'current_synthetic');A.equal(f.hits.length,count+2)}
  A.deepEqual(f.R().slice(0,beforeR.length),beforeR);
  console.log(old?'REPRO AK':'PASS AL',kind,expected,'T='+beforeT.at(-1).kind,'GET='+count,'reopen preserved previous rows, explicit next checked');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
