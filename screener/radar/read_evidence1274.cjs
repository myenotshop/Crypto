'use strict';
// AD: actual isolated synthetic TCP T/V/W + SQLite, no market/authentication.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),crypto=require('node:crypto');
const {DatabaseSync}=require('node:sqlite'),{GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now});
const rows=last=>[101,106,100,108,102,110,103,last].map((n,i)=>[base-(7-i)*step,''+(n-1),''+(n+2),''+(n-2),''+n,'1',base-(7-i)*step+step-1]);
const data=JSON.stringify(rows(999)),other=JSON.stringify(rows(888)),short=JSON.stringify(rows(999).slice(0,3));
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const T='GET /fixture/time HTTP/1.1',S='GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1';
function http(body){return 'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(body)+'\r\nConnection: close\r\n\r\n'+body}
const ev=(endpoint,body,routeMode='bound_fixture')=>({endpoint,sha256:sha(body),bytes:Buffer.byteLength(body),source:'synthetic_loopback',routeMode});
function sql(file,fn){const db=new DatabaseSync(file);try{return fn(db)}finally{db.close()}}
async function test(replies,run,bound=true){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ad-')),gate=path.join(root,'gate'),receipt=path.join(root,'receipt.sqlite');
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname,encoding:'utf8'});A.equal(py.status,0,py.stderr);provisionReceipt(receipt);
 const sockets=new Set(),sessions=[],wire=[],errors=[],atGet=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);if((bound?![T,S].includes(line):line!=='GET /fixture HTTP/1.1')||wire.length>replies.length){errors.push(line);s.destroy();return}
  atGet.push(sql(receipt,db=>db.prepare('SELECT event,detail FROM receipts ORDER BY seq DESC LIMIT 1').get()));s.end(http(replies[wire.length-1]))})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const open=()=>{const x=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:bound});sessions.push(x);return x};
 try{await run({open,wire,receipt,atGet});A.deepEqual(errors,[])}finally{for(const x of sessions){try{x.close()}catch{}}sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
const stored=a=>a.events.filter(x=>x.event==='read_delivered').map(x=>JSON.parse(x.detail));
(async()=>{
 await test([time,data,time,other,time,short],async f=>{
  const s=f.open();s.setContext(1,'SYNUSDT');const v1=await s.refresh(),v2=await s.refresh();
  A.deepEqual(v1.snapshot.rows,v2.snapshot.rows);A.notEqual(sha(data),sha(other));A.deepEqual(f.wire,[T,S,T,S]);
  if(old){
   A.equal(v1.snapshot.readEvidence,undefined);A.equal(v2.snapshot.readEvidence,undefined);
   for(const a of s.history())A.deepEqual(a.events.filter(x=>x.event==='read_delivered').map(x=>x.detail),['time','klines']);
   console.log('REPRO AC: different raw candle bodies yield identical normalized closed rows; receipt retains endpoint names only, no raw identity');return;
  }
  const expected1=[ev('time',time),ev('klines',data)],expected2=[ev('time',time),ev('klines',other)];
  for(const [v,expected,i] of [[v1,expected1,0],[v2,expected2,1]]){
   A.deepEqual(v.snapshot.readEvidence,expected);A.ok(Object.isFrozen(v.snapshot.readEvidence));A.ok(v.snapshot.readEvidence.every(Object.isFrozen));
   const a=s.history()[i];A.deepEqual(stored(a),expected);A.equal(a.events.at(-1).detail,sha(JSON.stringify(v.snapshot)));
  }
  A.deepEqual(f.atGet.map(x=>[x.event,x.detail]),[['read_intent','time'],['read_intent','klines'],['read_intent','time'],['read_intent','klines']]);
  console.log('PASS distinct verified raw identities persist in receipt and snapshot even for identical normalized closed rows; candidate digest binds evidence');
  await A.rejects(s.refresh());A.equal(s.view.state,'failed_no_candidate');A.equal(s.view.snapshot,null);A.deepEqual(stored(s.history()[2]),[ev('time',time),ev('klines',short)]);
  A.deepEqual(f.wire,[T,S,T,S,T,S]);console.log('PASS semantic guard failure preserves received raw identity with no displayed candidate and no retry');
  s.close();const again=f.open();again.setContext(1,'SYNUSDT');A.equal(again.view.snapshot,null);A.deepEqual(stored(again.history()[0]),expected1);A.deepEqual(stored(again.history()[1]),expected2);A.equal(f.wire.length,6);
  again.close();
  const mutate=(seq,detail)=>sql(f.receipt,db=>db.prepare("UPDATE receipts SET detail=? WHERE seq=?").run(detail,seq));
  const orig=JSON.stringify(expected1[0]),kline=JSON.stringify(expected1[1]);
  for(const bad of [JSON.stringify({...expected1[0],sha256:'not-a-digest'}),JSON.stringify({...expected1[0],bytes:262145}),JSON.stringify({...expected1[0],source:'market'}),JSON.stringify({...expected1[0],endpoint:'klines'}),orig+' ']){
   mutate(3,bad);A.throws(()=>f.open(),/receipt-read-evidence/);
  }
  mutate(3,orig);mutate(5,JSON.stringify({...expected1[1],routeMode:'legacy_fixture'}));A.throws(()=>f.open(),/receipt-read-evidence/);
  mutate(5,'klines');A.throws(()=>f.open(),/receipt-read-evidence/);mutate(5,kline);
  const restored=f.open();restored.setContext(1,'SYNUSDT');A.equal(restored.view.snapshot,null);A.deepEqual(stored(restored.history()[0]),expected1);restored.close();
  A.equal(f.wire.length,6);console.log('PASS reopen preserves durable evidence, never snapshot or GET; seven malformed/mixed evidence controls refused');
 });
 if(old)return;
 await test([time,data],async f=>{
  const id='00000000-0000-0000-0000-000000000001';
  sql(f.receipt,db=>{const stmt=db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)');for(const [e,d] of [['started','synthetic_loopback'],['read_intent','time'],['read_delivered','time'],['read_intent','klines'],['read_delivered','klines'],['validated_candidate','0'.repeat(64)]])stmt.run(id,0,'SYNUSDT',e,d)});
  const s=f.open();s.setContext(1,'SYNUSDT');A.equal(s.view.snapshot,null);A.equal(f.wire.length,0);A.deepEqual(s.history()[0].events.filter(x=>x.event==='read_delivered').map(x=>x.detail),['time','klines']);
  const v=await s.refresh();A.deepEqual(v.snapshot.readEvidence,[ev('time',time,'legacy_fixture'),ev('klines',data,'legacy_fixture')]);A.equal(f.wire.length,2);
  console.log('PASS historical endpoint-only receipts remain readable without invented hashes; fresh legacy-route evidence explicitly labelled legacy');
 },false);
})().catch(e=>{console.error(e);process.exitCode=1});
