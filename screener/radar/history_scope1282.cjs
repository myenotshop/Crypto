'use strict';
// AH: presentation of persistent unfinished history, not a claim about actual
// delivery or source authenticity. Local seeded receipts + real T/V/W, page VM.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const checked=process.argv[3]==='checked';
const build=checked?require('./checked_view1281.cjs').buildChecked:buildPilot;
const binder=checked?require('./checked_view1281.cjs').bindChecked:bindPilot;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','103','1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(f){for(let i=0;i<300&&!f();i++)await sleep(10);A.ok(f(),'poll')}
function sql(file,q){const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare(q).all()}finally{d.close()}}
async function rig(seed,check){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ah-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);const db=new DatabaseSync(receipt);for(let i=0;i<seed.length;i++){
  const [symbol,phase]=seed[i],id='00000000-0000-0000-0000-'+String(i+1).padStart(12,'0');
  const add=(event,detail)=>db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run(id,i,symbol,event,detail);
  add('started','synthetic_loopback');if(phase>=1)add('read_intent','time');if(phase>=2)add('read_delivered','time');if(phase>=3)add('read_intent','klines');if(phase===4)add('failed_unknown_delivery','delivery_unknown_not_no_get');
 }db.close();
 const rec=()=>sql(receipt,'SELECT * FROM receipts ORDER BY seq'),T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT * FROM events ORDER BY seq'),historyBefore=rec(),gateBefore=T();
 let session,wire=[],sockets=new Set(),bad=[],mutate=null,ops=[];
 const srv=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);if(line==='GET /fixture/time HTTP/1.1')s.end(http(time));else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(line))s.end(http(data));else{bad.push(line);s.destroy()}})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));try{
  session=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});
  const text=build(html),script=text.match(/<script>([\s\S]+)<\/script>/)[1],url='file:///isolated-ah.html',frame={url:()=>url},page={mainFrame:()=>frame},bind=binder(session,url);
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m.op+':'+m.sym);let r=JSON.parse(JSON.stringify(await bind({frame,page},m)));return mutate&&m.op!=='confirm'?mutate(r):r}}},{timeout:2000});
   return el;
  }
  let e=model();await until(()=>!!e.Status.dataset.state&&e.Status.dataset.state!=='loading'&&e.Status.textContent!=='Подключение локального стенда');await sleep(20);
  await check({get e(){return e},state:()=>e.Status.dataset.state,blind:()=>{A.deepEqual(rec(),historyBefore);A.deepEqual(T(),gateBefore);A.deepEqual(wire,[]);A.equal(e.Canvas.innerHTML,'')},rec,T,historyBefore,gateBefore,wire,ops,receipt,model:async()=>{e=model();await sleep(30)},mutate:f=>{mutate=f},session});
  A.deepEqual(bad,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{
 if(checked||process.argv[3]==='baseline'){
  await rig([['SYNUSDT',3]],async f=>{
   for(const change of [h=>h[0].symbol='ALTUSDT',h=>h[0].count=2,h=>h.push({symbol:'ZZZUSDT',count:1})]){
    f.mutate(r=>{change(r.view.unknownHistory);return r});
    await f.model();f.blind();
    A.equal(f.state(),checked?'bridge_fault':'historical_delivery_unresolved');
    A.equal(f.e.Ack.disabled,checked);
    if(checked){await f.e.Ack.onclick();f.blind();A.equal(f.e.Ack.disabled,true)}
   }
   f.mutate(null);await f.model();A.equal(f.state(),'historical_delivery_unresolved');A.equal(f.e.Ack.disabled,false);f.blind();
   console.log(checked?'PASS changed symbol/count/extra group blocked, direct ACK refused, reload restores':'REPRO AH plausible wrong symbol/count/extra group enabled ACK');
  });
  if(!checked)return;
  await rig([['SYNUSDT',3]],async f=>{
   // Same symbol and count, different pending identity after the UI read.
   const db=new DatabaseSync(f.receipt);
   try{db.exec("BEGIN IMMEDIATE; INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES('00000000-0000-0000-0000-000000000001',0,'SYNUSDT','unresolved_on_restart','delivery_unknown_not_no_get'),('00000000-0000-0000-0000-000000000002',1,'SYNUSDT','started','synthetic_loopback'); COMMIT")}finally{db.close()}
   const changed=f.rec();A.equal(f.session.history().filter(a=>!a.done).length,1);
   await f.e.Ack.onclick();A.equal(f.state(),'bridge_fault');A.equal(f.e.Ack.disabled,true);
   A.deepEqual(f.rec(),changed);A.deepEqual(f.T(),f.gateBefore);A.deepEqual(f.wire,[]);
   await f.model();A.equal(f.state(),'historical_delivery_unresolved');
   await f.e.Ack.onclick();A.equal(f.state(),'no_current_snapshot');A.equal(f.rec().length,changed.length+1);
   A.equal(f.rec().at(-1).attempt,changed.at(-1).attempt);A.deepEqual(f.wire,[]);
   console.log('PASS changed pending identity refused before ACK, intact reload permits only the new explicit ACK');
  });
 }
 await rig([['SYNUSDT',3]],async f=>{
  const e=f.e;A.equal(f.state(),'historical_delivery_unresolved');e.Symbol.value='ALTUSDT';await e.Symbol.onchange();f.blind();
  if(old){A.equal(e.Refresh.disabled,false);A.ok(!e.Status.textContent.includes('SYNUSDT'));console.log('REPRO AG: ALT heading, unlabelled SYN history, refresh enabled, actual receipt unchanged');return}
  A.equal(e.Refresh.disabled,true);A.equal(e.Ack.disabled,false);A.match(e.Status.textContent,/SYNUSDT \(1\)/);A.doesNotMatch(e.Status.textContent,/ALTUSDT \(1\)/);A.match(e.Status.textContent,/всем незавершённым/i);
  A.equal(f.session.view.context.symbol,'ALTUSDT');A.deepEqual(f.session.view.unknownHistory,[{symbol:'SYNUSDT',count:1}]);
  await e.Refresh.onclick();f.blind();A.equal(f.state(),'historical_delivery_unresolved');A.equal(e.Refresh.disabled,true);
  await e.Ack.onclick();A.equal(f.state(),'no_current_snapshot');A.equal(e.Refresh.disabled,false);A.equal(e.Ack.disabled,true);A.match(e.Status.textContent,/не разрешает.*запрос/i);A.deepEqual(f.T(),f.gateBefore);A.deepEqual(f.wire,[]);
  A.deepEqual(f.rec().slice(0,4),f.historyBefore);A.equal(f.rec().at(-1).symbol,'SYNUSDT');A.equal(f.rec().at(-1).event,'unresolved_on_restart');
  await e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.equal(f.wire.length,2);A.match(f.wire[1],/symbol=ALTUSDT&/);A.match(e.Canvas.innerHTML,/C 103/);
  console.log('PASS single foreign history explicit scope, disabled refresh, ACK +1 old SYN row no T/get, new explicit ALT +2');
 });
 if(old)return;
 await rig([['SYNUSDT',0],['ALTUSDT',1],['SYNUSDT',3],['OTHERUSDT',4]],async f=>{
  const assertSummary=()=>{A.equal(f.state(),'historical_delivery_unresolved');A.match(f.e.Status.textContent,/ALTUSDT \(1\), SYNUSDT \(2\)/);A.doesNotMatch(f.e.Status.textContent,/OTHERUSDT/);A.equal(f.e.Refresh.disabled,true);f.blind()};
  assertSummary();f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange();assertSummary();await f.model();assertSummary();
  await f.e.Ack.onclick();A.equal(f.state(),'no_current_snapshot');A.deepEqual(f.T(),f.gateBefore);A.deepEqual(f.wire,[]);const rows=f.rec();A.deepEqual(rows.slice(0,f.historyBefore.length),f.historyBefore);
  A.deepEqual(rows.slice(f.historyBefore.length).map(x=>[x.symbol,x.event,x.detail]),[['SYNUSDT','unresolved_on_restart','delivery_unknown_not_no_get'],['ALTUSDT','unresolved_on_restart','delivery_unknown_not_no_get'],['SYNUSDT','unresolved_on_restart','delivery_unknown_not_no_get']]);A.equal(f.e.Ack.disabled,true);
  await f.model();A.equal(f.state(),'no_current_snapshot');A.equal(f.e.Refresh.disabled,false);A.deepEqual(f.wire,[]);A.equal(f.rec().length,rows.length);
  console.log('PASS multi-symbol/group counts, closed unrelated excluded, reload stable, all three terminal rows exactly once, no GET/T change');
 });
 const invalid=[
  v=>delete v.unknownHistory,v=>v.unknownHistory=[],v=>v.unknownHistory=[{symbol:'SYNUSDT',count:0}],
  v=>v.unknownHistory=[{symbol:'<bad>',count:1}],v=>v.unknownHistory=[{symbol:'SYNUSDT',count:1},{symbol:'SYNUSDT',count:1}],
  v=>v.unknownHistory=[{symbol:'SYNUSDT',count:'1'}],v=>v.context={symbol:'ALTUSDT',interval:'1m'},v=>v.unknownHistory=[{symbol:'SYNUSDT',count:1,extra:true}]];
 await rig([['SYNUSDT',3]],async f=>{
  for(const change of invalid){
   f.mutate(r=>{change(r.view);return r});await f.model();A.equal(f.state(),'bridge_fault');A.equal(f.e.Ack.disabled,true);f.blind();
  }
  f.mutate(null);await f.model();A.equal(f.state(),'historical_delivery_unresolved');A.equal(f.e.Refresh.disabled,true);f.blind();
  console.log('PASS '+invalid.length+' malformed historical view envelopes refused (no ACK enabled, no GET/receipt/T mutation); intact reload restores');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
