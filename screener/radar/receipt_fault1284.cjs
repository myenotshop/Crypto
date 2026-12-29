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
async function rig(seed,check){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ah-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);
 provisionReceipt(receipt);const db=new DatabaseSync(receipt);for(let i=0;i<seed.length;i++){
  const [symbol,phase]=seed[i],id='00000000-0000-0000-0000-'+String(i+1).padStart(12,'0');
  const add=(event,detail)=>db.prepare('INSERT INTO receipts(attempt,generation,symbol,event,detail) VALUES(?,?,?,?,?)').run(id,i,symbol,event,detail);
  add('started','synthetic_loopback');if(phase>=1)add('read_intent','time');if(phase>=2)add('read_delivered','time');if(phase>=3)add('read_intent','klines');if(phase===4)add('failed_unknown_delivery','delivery_unknown_not_no_get');
 }db.exec("CREATE TRIGGER injected_failure BEFORE INSERT ON receipts WHEN NEW.event='unresolved_on_restart' AND NEW.symbol='ALTUSDT' BEGIN SELECT RAISE(ABORT,'injected acknowledgement failure'); END;");db.close();
 const rec=()=>sql(receipt,'SELECT * FROM receipts ORDER BY seq'),T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT * FROM events ORDER BY seq'),historyBefore=rec(),gateBefore=T();
 let session,wire=[],sockets=new Set(),bad=[],mutate=null,ops=[];
 const srv=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);if(line==='GET /fixture/time HTTP/1.1')s.end(http(time));else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(line))s.end(http(data));else{bad.push(line);s.destroy()}})});
 await new Promise(r=>srv.listen(0,'127.0.0.1',r));try{
  session=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});
  const text=buildPilot(html),script=text.match(/<script>([\s\S]+)<\/script>/)[1],url='file:///isolated-ah.html',frame={url:()=>url},page={mainFrame:()=>frame},bind=bindPilot(session,url);
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m.op+':'+m.sym);let r=JSON.parse(JSON.stringify(await bind({frame,page},m)));return mutate?mutate(r):r}}},{timeout:2000});
   return el;
  }
  let e=model();await until(()=>!!e.Status.dataset.state&&e.Status.dataset.state!=='loading'&&e.Status.textContent!=='Подключение локального стенда');await sleep(20);
  await check({get e(){return e},state:()=>e.Status.dataset.state,blind:()=>{A.deepEqual(rec(),historyBefore);A.deepEqual(T(),gateBefore);A.deepEqual(wire,[]);A.equal(e.Canvas.innerHTML,'')},rec,T,historyBefore,gateBefore,wire,ops,model:async()=>{e=model();await sleep(30)},mutate:f=>{mutate=f},session,receipt});
  A.deepEqual(bad,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}

(async()=>{
 await rig([['SYNUSDT',0],['ALTUSDT',1],['SYNUSDT',3]],async f=>{
  const e=f.e;A.equal(f.state(),'historical_delivery_unresolved');A.equal(e.Refresh.disabled,true);
  await e.Ack.onclick();
  const rows=f.rec(),prior=f.historyBefore,after=f.ops.length;
  A.deepEqual(rows.slice(0,prior.length),prior);A.equal(rows.length,prior.length+1);A.equal(rows.at(-1).attempt,prior[0].attempt);A.equal(rows.at(-1).event,'unresolved_on_restart');
  A.deepEqual(f.T(),f.gateBefore);A.deepEqual(f.wire,[]);A.equal(f.session.view.state,'receipt_fault');
  if(old){A.equal(f.state(),'bridge_fault');A.equal(e.Refresh.disabled,false);console.log('REPRO AH: receipt fault after partial durable mark is presented as retryable bridge fault; Refresh enabled, actual data unchanged except first terminal');return}
  const fault=()=>{A.equal(f.state(),'receipt_fault');A.match(f.e.Status.textContent,/частично/);A.match(f.e.Status.textContent,/перезапуск/i);A.equal(f.e.Refresh.disabled,true);A.equal(f.e.Ack.disabled,true);A.equal(f.e.Canvas.innerHTML,'');A.deepEqual(f.rec(),rows);A.deepEqual(f.T(),f.gateBefore);A.deepEqual(f.wire,[])};
  fault();
  // Direct handler invocation is included as an adversarial VM control,
  // not a claim about native browser events on disabled controls.
  await e.Refresh.onclick();await e.Ack.onclick();A.equal(f.ops.length,after);fault();
  e.Symbol.value='ALTUSDT';await e.Symbol.onchange();fault();
  await f.model();fault();
  A.equal(f.ops.at(-1),'open:SYNUSDT');
  console.log('PASS actual SQLite ACK partial fault: sticky explicit receipt fault, no retry handlers, select/reload retain guard, no T/GET, exactly one committed closure');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
