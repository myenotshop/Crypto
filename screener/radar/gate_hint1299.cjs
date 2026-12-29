'use strict';
// Actual local synthetic T + host/session, generated page in a DOM stub VM.
// No external network, live source, real browser or authority reset.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,'100','105','99','103','1',base-(7-i)*step+step-1]));
const http=(d,n=Buffer.byteLength(d))=>`HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: ${n}\r\nConnection: close\r\n\r\n${d}`;
const hold='HTTP/1.1 503 Fixture\r\nRetry-After: 120\r\nContent-Length: 0\r\nConnection: close\r\n\r\n',sleep=ms=>new Promise(r=>setTimeout(r,ms));
const query=(file,table)=>{const db=new DatabaseSync(file,{readOnly:true});try{return db.prepare('SELECT * FROM '+table+' ORDER BY seq').all()}finally{db.close()}};
async function test(kind){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-an-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 let wire=[],connections=0,sockets=new Set(),s,ops=[],binding;
 const server=net.createServer(x=>{connections++;sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('error',()=>{});let b='';x.on('data',y=>{b+=y;if(!b.includes('\r\n\r\n'))return;x.removeAllListeners('data');const l=b.split('\r\n')[0];wire.push(l);if(l==='GET /fixture/time HTTP/1.1')x.end(http(time));else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(l))x.end(wire.length===4?(kind==='hold'?hold:http('[1',3)):http(data));else x.destroy()})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 const url='file:///isolated-an.html',frame={url:()=>url},page={mainFrame:()=>frame};
 const open=()=>{s=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:true});binding=bindPilot(s,url)};
 const doc=buildPilot(html),script=doc.match(/<script>([\s\S]+)<\/script>/)[1];
 async function model(){
  const el={};for(const m of doc.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
  Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
  vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:x=>el[x.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m.op);return JSON.parse(JSON.stringify(await binding({frame,page},m)))}}},{timeout:1000});
  for(let i=0;i<100&&el.Refresh.disabled;i++)await sleep(10);A.equal(el.Refresh.disabled,false);return el;
 }
 const state=e=>e.Status.dataset.state;
 const empty=e=>{A.equal(e.Canvas.innerHTML,'');for(const k of ['Meta','Count','Wait','Note'])A.equal(e[k].textContent,'');A.equal(e.Ack.disabled,true)};
 const select=async(e,sym)=>{e.Symbol.value=sym;await e.Symbol.onchange()};
 const hint=(e,sym)=>{A.equal(state(e),'no_current_snapshot');empty(e);A.equal(e.Refresh.disabled,false);A.match(e.Status.textContent,new RegExp('Последний проверенный отказ T в этой сессии: '+sym+', время — '+(kind==='hold'?'ограничение T':'предыдущая доставка T была неизвестна')));A.match(e.Status.textContent,/Текущий допуск не проверен\. Новый явный запрос проверит его отдельно\./);A.doesNotMatch(e.Status.textContent,/действует|секунд|осталось/);A.equal(s.view.lastDispatchDenial.symbol,sym);A.ok(Object.isFrozen(s.view.lastDispatchDenial));};
 try{
  open();let e=await model();A.equal(state(e),'no_current_snapshot');A.equal(wire.length,0);
  await e.Refresh.onclick();A.equal(state(e),'current_synthetic');A.equal(wire.length,2);
  await e.Refresh.onclick();A.equal(state(e),'failed_unknown_delivery');A.equal(wire.length,4);
  const t0=fs.readFileSync(tfile),prior=query(receipt,'receipts');A.equal(prior.length,11);
  await e.Refresh.onclick();A.equal(state(e),'failed_not_dispatched');A.equal(wire.length,4);A.equal(connections,4);A.equal(s.history().at(-1).events.at(-1).event,'failed_not_dispatched');
  const r0=fs.readFileSync(receipt),denied=s.history().at(-1);
  await select(e,'ALTUSDT');
  if(old){A.equal(state(e),'no_current_snapshot');A.doesNotMatch(e.Status.textContent,/Последний проверенный отказ T/);A.equal(s.view.lastDispatchDenial,undefined);A.deepEqual(fs.readFileSync(receipt),r0);A.deepEqual(fs.readFileSync(tfile),t0);A.equal(connections,4);console.log('REPRO AM',kind,'selection drops verified refusal, same generic text');return}
  hint(e,'SYNUSDT');A.equal(s.view.lastDispatchDenial.attempt,denied.id);A.equal(s.view.lastDispatchDenial.generation,denied.generation);
  await select(e,'SYNUSDT');hint(e,'SYNUSDT');e=await model();hint(e,'SYNUSDT');await select(e,'ALTUSDT');hint(e,'SYNUSDT');await sleep(80);
  A.deepEqual(ops,['open','refresh','refresh','refresh','select','select','open','select']);A.deepEqual(fs.readFileSync(receipt),r0);A.deepEqual(fs.readFileSync(tfile),t0);A.equal(connections,4);A.equal(wire.length,4);
  const p=e.Refresh.onclick();A.equal(state(e),'loading');A.doesNotMatch(e.Status.textContent,/Последний проверенный отказ T/);await p;A.equal(state(e),'failed_not_dispatched');
  A.equal(s.history().at(-1).symbol,'ALTUSDT');A.equal(query(receipt,'receipts').length,17);A.deepEqual(query(receipt,'receipts').slice(0,11),prior);
  await select(e,'SYNUSDT');hint(e,'ALTUSDT');A.deepEqual(fs.readFileSync(tfile),t0);A.equal(connections,4);A.equal(wire.length,4);
  const r1=fs.readFileSync(receipt);s.close();open();e=await model();A.equal(state(e),'no_current_snapshot');A.doesNotMatch(e.Status.textContent,/Последний проверенный отказ T/);A.equal(s.view.lastDispatchDenial,undefined);A.deepEqual(fs.readFileSync(receipt),r1);A.deepEqual(fs.readFileSync(tfile),t0);A.equal(connections,4);
  console.log('PASS AN',kind,'same-session switch/reload reprojects historical exact refusal, explicit attempt updates; new session has no hint; 4 total connections/GET, R unchanged on selects and T byte-identical after failure');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{for(const k of ['hold','unknown'])await test(k)})().catch(e=>{console.error(e);process.exitCode=1});
