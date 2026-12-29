'use strict';
// AH: presentation of persistent unfinished history, not a claim about actual
// delivery or source authenticity. Local seeded receipts + real T/V/W, page VM.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','103','1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(f){for(let i=0;i<300&&!f();i++)await sleep(10);A.ok(f(),'poll')}
function sql(file,q){const d=new DatabaseSync(file,{readOnly:true});try{return d.prepare(q).all()}finally{d.close()}}
async function rig(seed,trigger,check){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ah-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);const db=new DatabaseSync(receipt);for(let i=0;i<seed.length;i++){
  const [symbol,phase]=seed[i],id='00000000-0000-0000-0000-'+String(i+1).padStart(12,'0');
  const add=(event,detail)=>db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run(id,i,symbol,event,detail);
  add('started','synthetic_loopback');if(phase>=1)add('read_intent','time');if(phase>=2)add('read_delivered','time');if(phase>=3)add('read_intent','klines');if(phase===4)add('failed_unknown_delivery','delivery_unknown_not_no_get');
 }db.exec(trigger);db.close();
 const rec=()=>sql(receipt,'SELECT * FROM receipts ORDER BY seq'),T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT * FROM events ORDER BY seq'),historyBefore=rec(),gateBefore=T();
 let session,wire=[],sockets=new Set(),bad=[],mutate=null,ops=[];
 const srv=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);if(line==='GET /fixture/time HTTP/1.1')s.end(http(time));else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(line))s.end(http(data));else{bad.push(line);s.destroy()}})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));try{
  session=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});
  const text=buildPilot(html,{replyDeadlineMs:400}),script=text.match(/<script>([\s\S]+)<\/script>/)[1],url='file:///isolated-ah.html',frame={url:()=>url},page={mainFrame:()=>frame},bind=bindPilot(session,url);
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m.op+':'+m.sym);let r=JSON.parse(JSON.stringify(await bind({frame,page},m)));return mutate?await mutate(r,m):r}}},{timeout:2000});
   return el;
  }
  let e=model();await until(()=>!!e.Status.dataset.state&&e.Status.dataset.state!=='loading'&&e.Status.textContent!=='Подключение локального стенда');await sleep(20);
  await check({get e(){return e},state:()=>e.Status.dataset.state,blind:()=>{A.deepEqual(rec(),historyBefore);A.deepEqual(T(),gateBefore);A.deepEqual(wire,[]);A.equal(e.Canvas.innerHTML,'')},rec,T,historyBefore,gateBefore,wire,ops,model:async()=>{e=model();await sleep(30)},newModel:()=>{e=model();return e},mutate:f=>{mutate=f},session,receipt});
  A.deepEqual(bad,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}


(async()=>{
 const partial="CREATE TRIGGER injected_failure BEFORE INSERT ON receipts WHEN NEW.event='unresolved_on_restart' AND NEW.symbol='ALTUSDT' BEGIN SELECT RAISE(ABORT,'injected acknowledgement failure'); END;";
 const normal="CREATE TRIGGER injected_failure BEFORE INSERT ON receipts WHEN NEW.event='read_delivered' BEGIN SELECT RAISE(ABORT,'injected post-read failure'); END;";
 await rig([['SYNUSDT',0],['ALTUSDT',1],['SYNUSDT',3]],partial,async f=>{
  const e=f.e;A.equal(f.state(),'historical_delivery_unresolved');await e.Ack.onclick();A.equal(f.state(),'receipt_fault');A.match(e.Status.textContent,/частично/);
  const rows=f.rec();A.equal(rows.length,f.historyBefore.length+1);A.deepEqual(rows.slice(0,-1),f.historyBefore);A.equal(rows.at(-1).attempt,f.historyBefore[0].attempt);
  let release,arrived=false;f.mutate(async (r,m)=>{if(m.op==='select'){arrived=true;await new Promise(x=>release=x)}return r});
  e.Symbol.value='ALTUSDT';let p=e.Symbol.onchange();await until(()=>arrived);
  if(old){A.equal(f.state(),'no_current_snapshot');A.match(e.Status.textContent,/Нужен явный запрос/);release();await p;console.log('REPRO AI: known sticky fault replaced by inviting text during delayed select');}
  else{A.equal(f.state(),'receipt_fault');A.match(e.Status.textContent,/частично/);A.equal(e.Refresh.disabled,true);A.equal(e.Ack.disabled,true);release();await p;}
  A.equal(f.state(),'receipt_fault');
  // Actual host refuses; intentionally drop its newest reply (bridge failure).
  f.mutate((r,m)=>{if(m.op==='select')throw Error('fixture-delivery-reject');return r});e.Symbol.value='SYNUSDT';await e.Symbol.onchange();
  if(old){A.equal(f.state(),'bridge_fault');A.equal(e.Refresh.disabled,false);console.log('REPRO AI: lost select reply hides known receipt fault and re-enables Refresh')}
  else {A.equal(f.state(),'receipt_fault');A.match(e.Status.textContent,/частично/);A.equal(e.Refresh.disabled,true);A.equal(e.Ack.disabled,true);}
  if(!old){
   let late,seen=false;f.mutate(async(r,m)=>{if(m.op==='select'){seen=true;await new Promise(x=>late=x)}return r});
   e.Symbol.value='ALTUSDT';const timed=e.Symbol.onchange();await until(()=>seen);await timed;
   A.equal(f.state(),'receipt_fault');A.equal(e.Refresh.disabled,true);late();await sleep(30);A.equal(f.state(),'receipt_fault');
   // An unrelated valid-shaped healthy response cannot unlock a document
   // that has already observed a sticky journal fault.
   f.mutate((r,m)=>m.op==='select'?{...r,view:{state:'no_current_snapshot',source:'synthetic_loopback',context:{symbol:m.sym,interval:'1m'},snapshot:null}}:r);
   e.Symbol.value='SYNUSDT';await e.Symbol.onchange();A.equal(f.state(),'receipt_fault');A.equal(e.Refresh.disabled,true);
  }
  f.mutate(null);await f.model();A.equal(f.state(),'receipt_fault');A.match(f.e.Status.textContent,/частично/);
  A.deepEqual(f.rec(),rows);A.deepEqual(f.T(),f.gateBefore);A.deepEqual(f.wire,[]);
  if(!old)console.log('PASS known ACK fault remains truthful over delayed/rejected select; reload same host retains ACK marker, T/GET untouched');
 });
 await rig([],normal,async f=>{
  const e=f.e;A.equal(f.state(),'no_current_snapshot');await e.Refresh.onclick();A.equal(f.state(),'receipt_fault');A.equal(e.Refresh.disabled,true);A.equal(e.Ack.disabled,true);A.equal(e.Canvas.innerHTML,'');
  A.equal(f.wire.length,1);A.equal(f.wire[0],'GET /fixture/time HTTP/1.1');const rows=f.rec();A.deepEqual(rows.map(x=>x.event),['started','read_intent']);A.equal(f.session.view.snapshot,null);
  const t=f.T();A.equal(t.length,f.gateBefore.length+2);
  if(old){A.match(e.Status.textContent,/частично/);console.log('REPRO AI: post-GET receipt write failure falsely implies a mark may be partial although no ACK');return}
  A.doesNotMatch(e.Status.textContent,/отметка|частично/i);A.match(e.Status.textContent,/Ошибка журнала/);A.equal(f.session.view.markMayBePartial,undefined);
  let release,arrived=false;f.mutate(async(r,m)=>{if(m.op==='open'){arrived=true;await new Promise(x=>release=x)}return r});
  const newE=f.newModel();await until(()=>arrived);A.equal(f.state(),'checking_context');A.doesNotMatch(newE.Status.textContent,/Нужен явный запрос/);A.equal(newE.Refresh.disabled,true);A.equal(newE.Ack.disabled,true);release();await until(()=>f.state()==='receipt_fault');
  A.doesNotMatch(f.e.Status.textContent,/отметка|частично/i);A.equal(f.e.Refresh.disabled,true);A.deepEqual(f.rec(),rows);A.deepEqual(f.T(),t);A.equal(f.wire.length,1);
  console.log('PASS post-time-GET receipt write failure distinguishes non-ACK; neutral new-page pending, no second GET/receipt/T mutation');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
