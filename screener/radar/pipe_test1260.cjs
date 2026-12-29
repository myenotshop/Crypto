'use strict';
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),vm=require('node:vm'),crypto=require('node:crypto');
const {spawnSync}=require('node:child_process');
const {PipeOwner}=require('./pipe_client1260.cjs');
const here=__dirname, html=fs.readFileSync(process.argv[2]), sha=b=>crypto.createHash('sha256').update(b).digest('hex');
A.equal(sha(html),'ca1cd119eaa4d6fc0e86e8afdf44c5f7d78907c09803297cfa3eb7348fe43bea');
const text=html.toString('utf8'); A.ok(text.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
function slice(a,b){A.equal(text.split(a).length,2);const i=text.indexOf(a),j=text.indexOf(b,i+a.length);A.ok(j>i);return text.slice(i,j)}
const market=vm.runInNewContext(slice("const frames={'1m':'1 м'","// AI02's equal adjacent bars")+'\n'+slice('function decodeKlines(raw,f){','const stamp=')+'\nmarket',{}, {timeout:1000});
const now=1798531590000,step=60000,aligned=Math.floor(now/step)*step;
const rows=Array.from({length:8},(_,i)=>[aligned-(7-i)*step,'100','105','99','102','1',aligned-(7-i)*step+step-1]);
const k='klines?symbol=SYNUSDT&interval=1m&limit=151';
function response(data,status=200,header=''){
  const b=Buffer.from(data);return Buffer.concat([Buffer.from(`HTTP/1.1 ${status} Fixture\r\nContent-Type: application/json\r\nContent-Length: ${b.length}\r\n${header}Connection: close\r\n\r\n`),b]);
}
function provision(gate){
 const r=spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:here,encoding:'utf8'});A.equal(r.status,0,r.stderr);
}
function disk(gate){
 const r=spawnSync('python3',['-B','-c','import sys,json,sqlite3; d=sqlite3.connect(sys.argv[1]); print(json.dumps(d.execute("select kind,reason from events order by seq desc limit 1").fetchone()))',path.join(gate,'gate.sqlite')],{cwd:here,encoding:'utf8'});A.equal(r.status,0,r.stderr);return JSON.parse(r.stdout);
}
async function fixture(replies,run){
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'pipe1260-')),gate=path.join(root,'g');provision(gate);
 let hits=0,unexpected=0, sockets=new Set(),owners=[],seenResolve,seen=new Promise(r=>seenResolve=r),held=[];
 const server=net.createServer(s=>{
  sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});
  let buf='';s.on('data',b=>{
   buf+=b.toString('ascii');if(!buf.includes('\r\n\r\n'))return;
   s.removeAllListeners('data');
   A.ok(buf.startsWith('GET /fixture HTTP/1.1\r\n'));
   const reply=replies[hits++];seenResolve(hits);
   if(reply==='hold'){held.push(s);return}
   if(!reply){unexpected++;s.destroy();return}
   s.end(reply);
  });
 });
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 function owner(){const p=new PipeOwner(gate,server.address().port);owners.push(p);return p}
 try{await run({owner,seen,held,hits:()=>hits,disk:()=>disk(gate)});A.equal(unexpected,0)}
 finally{owners.forEach(o=>o.close());sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(root,{force:true,recursive:true})}
}
(async()=>{
 await fixture([response(JSON.stringify({serverTime:now})),response(JSON.stringify(rows))],async f=>{
  const o=f.owner(), c=o.setContext(8,'SYNUSDT');const got=await market('SYNUSDT','1m',c.read,null);let rendered;
  c.publish(got,x=>rendered=x);A.equal(rendered.length,7);A.equal(rendered.at(-1)[0],aligned-step);A.equal(f.hits(),2);A.deepEqual(f.disk(),['ready','http-200']);
  console.log('PASS actual 2 GET → one T/V child → pinned market math, 7 closed M1, synchronous context publish');
 });
 await fixture([response('',503,'Retry-After: 40\r\n')],async f=>{
  const c=f.owner().setContext(8,'SYNUSDT');
  await A.rejects(c.read('time'),/no-packet:non-200/);await A.rejects(c.read(k),/no-packet:hold/);A.equal(f.hits(),1); A.equal(f.disk()[0],'hold');
  console.log('PASS time 503 hold shared with klines, only one GET');
 });
 await fixture([response('[1')],async f=>{
  const c=f.owner().setContext(8,'SYNUSDT');await A.rejects(c.read('time'),/no-packet:invalid-json/);A.equal(f.hits(),1);A.deepEqual(f.disk(),['ready','http-200']);
  console.log('PASS committed status 200 invalid JSON, no data or retry');
 });
 await fixture(['hold',response(JSON.stringify({serverTime:now+step}))],async f=>{
  const o=f.owner(), a=o.setContext(8,'SYNUSDT'), old=a.read('time');
  await f.seen; await A.rejects(a.read(k),/owner-busy/);
  const b=o.setContext(8,'SYNUSDT'); // exactly identical generation/symbol/interval
  await A.rejects(a.read(k),/stale-context/);
  f.held[0].end(response(JSON.stringify({serverTime:now})));
  await A.rejects(old,/stale-context/);A.equal(f.hits(),1);A.deepEqual(f.disk(),['ready','http-200']);
  const result=await b.read('time');A.equal(result.serverTime,now+step);A.equal(f.hits(),2);
  o.setContext(8,'SYNUSDT');A.throws(()=>b.publish(result,()=>A.fail('stale published')),/stale-context/);
  console.log('PASS in-flight same-generation reuse, busy, stale closure and final publication refused; new explicit GET sees new bytes');
 });
 await fixture(['hold'],async f=>{
  const o=f.owner(), c=o.setContext(8,'SYNUSDT');let p=c.read('time');await f.seen;
  A.deepEqual(f.disk(),['pending','before-dispatch']);o.close();await A.rejects(p,/owner-closed/);
  // Independent new child shares durable gate. Explicit request can only fail closed.
  const b=f.owner().setContext(8,'SYNUSDT');await A.rejects(b.read('time'),/no-packet:(unknown:lost-owner-pending|queue-timeout)/);
  A.equal(f.hits(),1);
  console.log('PASS own child closed during pending; new owner no GET, no packet');
 });
 await fixture([response(JSON.stringify({serverTime:now})),response(JSON.stringify({serverTime:now+step}))],async f=>{
  const o=f.owner(), a=o.setContext(8,'SYNUSDT');const old=await a.read('time');o.close();
  const q=f.owner(),b=q.setContext(8,'SYNUSDT');A.throws(()=>a.publish(old,()=>A.fail('retired data')),/stale-context/);
  const val=await b.read('time');A.equal(val.serverTime,now+step);A.equal(f.hits(),2);
  console.log('PASS child retirement and replacement same generation, old capability not publishable');
 });
 console.log('PASS 6/6 W actual loopback IPC cases; no UI/radar/live-market claims');
})().catch(e=>{console.error(e);process.exitCode=1});
