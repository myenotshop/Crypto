'use strict';
// Receipt semantic consistency: syntactically valid local SQLite rows can
// contradict the phase/detail emitted by GraphSession. Not authentication.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','103','1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const unknown='delivery_unknown_not_no_get',none='no_complete_candidate',id='00000000-0000-4000-8000-000000000001';
const prefix=[['started','synthetic_loopback'],['read_intent','time'],['read_delivered','time'],['read_intent','klines'],['read_delivered','klines']];
const bad=[
 [1,'failed_no_candidate',none],[3,'failed_no_candidate',none],[2,'failed_unknown_delivery',unknown],
 [1,'failed_unknown_delivery',none],[1,'superseded',none],[2,'superseded',unknown],
 [1,'unresolved_on_restart',none],[4,'failed_no_candidate','market-verified']
];
const good=[
 [0,'failed_no_candidate',none],[2,'failed_no_candidate',none],[4,'failed_no_candidate',none],
 [1,'failed_unknown_delivery',unknown],[3,'failed_unknown_delivery',unknown],
 [0,'superseded',none],[1,'superseded',unknown],[2,'superseded',none],[3,'superseded',unknown],[4,'superseded',none],
 ...[0,1,2,3,4].map(n=>[n,'unresolved_on_restart',unknown]),[4,'validated_candidate','a'.repeat(64)]
];
function query(file){const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare('SELECT * FROM receipts ORDER BY seq').all()}finally{d.close()}}
async function run(c,invalid){
 const [phase,event,detail]=c,dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ak-terminal-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);const db=new DatabaseSync(receipt),ins=db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)');
 for(const [e,d] of [...prefix.slice(0,phase+1),[event,detail]])ins.run(id,1,'SYNUSDT',e,d);
 db.close();
 const prior=query(receipt),r0=fs.readFileSync(receipt),t0=fs.readFileSync(path.join(gate,'gate.sqlite'));
 let wire=[],sockets=new Set(),s;const srv=net.createServer(x=>{sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('error',()=>{});let b='';x.on('data',d=>{b+=d;if(!b.includes('\r\n\r\n'))return;x.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);if(line==='GET /fixture/time HTTP/1.1')x.end(http(time));else if(line.startsWith('GET /fixture/klines?symbol=SYNUSDT&'))x.end(http(data));else x.destroy()})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const open=()=>new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});
 try{
  if(invalid&&!old){A.throws(open,/receipt-terminal/);A.deepEqual(wire,[]);A.deepEqual(fs.readFileSync(receipt),r0);A.deepEqual(fs.readFileSync(path.join(gate,'gate.sqlite')),t0);return}
  s=open();s.setContext(1,'SYNUSDT');A.equal(s.view.state,'no_current_snapshot');A.equal(s.history()[0].done,true);
  await s.refresh();A.equal(s.view.state,'current_synthetic');A.equal(wire.length,2);A.deepEqual(query(receipt).slice(0,prior.length),prior);
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{
 for(const c of bad)await run(c,true);
 console.log(old?'REPRO AJ: '+bad.length+' contradictory terminal rows considered done, each permits explicit new pair (+2 GET)':'PASS '+bad.length+' contradictory terminal rows refused before owner/GET, receipt/T byte-identical');
 if(old)return;
 for(const c of good)await run(c,false);
 console.log('PASS '+good.length+' phase/detail-consistent terminal rows (legacy endpoint detail), each allows explicit isolated synthetic pair; no proof of historical authenticity');
})().catch(e=>{console.error(e);process.exitCode=1});
