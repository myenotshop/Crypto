'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process');
const {DatabaseSync}=require('node:sqlite'),{GraphSession,provisionReceipt}=require('./graph_session1262.cjs');
const html=path.resolve(process.argv[2]),now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}), data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','102','1',base-(7-i)*step+step-1]));
function read(file){const db=new DatabaseSync(file,{readOnly:true});try{return db.prepare('select event,detail from receipts order by seq').all().map(x=>[x.event,x.detail])}finally{db.close()}}
async function fixture(mode){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'term1262-')),gate=path.join(root,'gate'),receipt=path.join(root,'receipt.sqlite');provisionReceipt(receipt);
 const p=cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname,encoding:'utf8'});A.equal(p.status,0,p.stderr);
 if(mode==='terminal'){const db=new DatabaseSync(receipt);db.exec("CREATE TRIGGER abort_terminal BEFORE INSERT ON receipts WHEN NEW.event='validated_candidate' BEGIN SELECT RAISE(ABORT,'synthetic-terminal-refusal'); END;");db.close()}
 let hits=0,sockets=new Set();
 const srv=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x.toString();if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');A.ok(b.startsWith('GET /fixture HTTP/1.1\r\n'));const d=hits++===0?time:data;s.end(`HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: ${Buffer.byteLength(d)}\r\nConnection: close\r\n\r\n${d}`)})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));let g;
 try{
  g=new GraphSession({receipt,gate,port:srv.address().port,html});g.setContext(3,'SYNUSDT');
  if(mode==='terminal'){
   await A.rejects(g.refresh(),/synthetic-terminal-refusal/);A.equal(g.view.state,'receipt_fault');A.equal(g.view.snapshot,null);A.equal(hits,2);
   const h=read(receipt);A.deepEqual(h.map(x=>x[0]),['started','read_intent','read_delivered','read_intent','read_delivered']);
   await A.rejects(g.refresh(),/session-unavailable/);A.equal(hits,2);
   console.log('PASS actual SQLite trigger ABORT validated_candidate, both read deliveries preserved, no view and no repeat');
  }else{
   await g.refresh();A.equal(g.view.state,'current_synthetic');A.equal(hits,2);
   fs.renameSync(receipt,receipt+'.old');if(mode==='replace')provisionReceipt(receipt);
   const seen=g.view;
   A.equal(seen.state,'receipt_fault',mode+' must not retain current snapshot');
   A.equal(seen.snapshot,null);await A.rejects(g.refresh(),/session-unavailable/);A.equal(hits,2);
   console.log('PASS '+mode+' of receipt path after current view: fail closed on first observation, no further GET');
  }
 }finally{if(g)g.close();sockets.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(root,{recursive:true,force:true})}
}
(async()=>{for(const m of ['terminal','replace','missing'])await fixture(m);console.log('PASS 3/3 terminal/identity cases')})().catch(e=>{console.error(e);process.exitCode=1});
