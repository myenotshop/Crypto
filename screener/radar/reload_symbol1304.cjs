'use strict';
// Actual isolated loopback and host with VM DOM model. Not native browser,
// no external requests, no market or trade. Old control reproduces target drift.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),old=process.argv[3]==='old',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1])),time=JSON.stringify({serverTime:now});
const http=d=>`HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: ${Buffer.byteLength(d)}\r\nConnection: close\r\n\r\n${d}`,hold='HTTP/1.1 503 Fixture\r\nRetry-After: 120\r\nContent-Length: 0\r\nConnection: close\r\n\r\n',sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function rig(kind){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ao-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 let wire=[],connections=0,sockets=new Set(),s,binding,ops=[],replies=[],block=false;
 const server=net.createServer(x=>{connections++;sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('error',()=>{});let b='';x.on('data',y=>{b+=y;if(!b.includes('\r\n\r\n'))return;x.removeAllListeners('data');const l=b.split('\r\n')[0];wire.push(l);if(l==='GET /fixture/time HTTP/1.1')x.end(block?hold:http(time));else if(/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(l))x.end(http(data(l.includes('ALTUSDT')?20:0)));else x.destroy()})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const url='file:///isolated-ao.html',frame={url:()=>url},page={mainFrame:()=>frame};
 const open=()=>{s=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:true});binding=bindPilot(s,url)};
 const doc=buildPilot(html),script=doc.match(/<script>([\s\S]+)<\/script>/)[1];
 async function model(){
  const e={};for(const m of doc.matchAll(/id="sw(\w+)"/g))e[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
  Object.assign(e.Symbol,{value:'SYNUSDT'});Object.assign(e.Width,{value:'1'});Object.assign(e.Mode,{value:'all'});Object.assign(e.Layer,{checked:true});
  vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:x=>e[x.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{ops.push(m);const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));replies.push(r);return r}}},{timeout:1000});
  for(let i=0;i<100&&e.Refresh.disabled;i++)await sleep(10);A.equal(e.Refresh.disabled,false);return e;
 }
 const empty=e=>{A.equal(e.Canvas.innerHTML,'');for(const k of ['Meta','Count','Wait','Note'])A.equal(e[k].textContent,'');A.equal(e.Ack.disabled,true)};
 const select=async(e,sym)=>{e.Symbol.value=sym;await e.Symbol.onchange()};
 const check=async(e,sym,expected)=>{A.equal(e.Symbol.value,sym);A.equal(e.Status.dataset.state,expected);A.match(e.Heading.textContent,new RegExp(sym));A.equal(s.view.context.symbol,sym)};
 try{
  open();let e=await model();A.equal(wire.length,0);await e.Refresh.onclick();await check(e,'SYNUSDT','current_synthetic');A.equal(wire.length,2);
  if(kind==='hold'){block=true;await e.Refresh.onclick();A.equal(e.Status.dataset.state,'failed_unknown_delivery');await e.Refresh.onclick();A.equal(e.Status.dataset.state,'failed_not_dispatched');A.equal(wire.length,3)}
  await select(e,'ALTUSDT');await check(e,'ALTUSDT','no_current_snapshot');empty(e);const r0=fs.readFileSync(receipt),t0=fs.readFileSync(tfile),gen=s.view.context.generation,n=connections,op0=ops.length;
  e=await model();empty(e);await sleep(60);A.equal(connections,n);A.deepEqual(fs.readFileSync(receipt),r0);A.deepEqual(fs.readFileSync(tfile),t0);A.equal(ops.length,op0+1);A.equal(ops.at(-1).op,'open');
  if(old){await check(e,'SYNUSDT','no_current_snapshot');if(kind==='ready'){await e.Refresh.onclick();A.match(wire.at(-1),/symbol=SYNUSDT/);A.equal(s.history().at(-1).symbol,'SYNUSDT')};console.log('REPRO AN',kind,'ALT selection resets to SYN on new same-host document; '+(kind==='ready'?'next explicit GET targets SYN':'historical SYN denial still shown'));return}
  await check(e,'ALTUSDT','no_current_snapshot');A.equal(s.view.context.generation,gen+1);A.equal(replies.at(-1).retainedSymbol,'ALTUSDT');
  if(kind==='hold')A.match(e.Status.textContent,/Последний проверенный отказ T в этой сессии: SYNUSDT/);
  await e.Refresh.onclick();A.equal(s.history().at(-1).symbol,'ALTUSDT');
  if(kind==='ready'){await check(e,'ALTUSDT','current_synthetic');A.match(wire.at(-1),/symbol=ALTUSDT/);A.ok(e.Canvas.innerHTML.includes('C 123'));A.equal(connections,n+2)}
  else{A.equal(e.Status.dataset.state,'failed_not_dispatched');A.equal(connections,n);A.deepEqual(fs.readFileSync(tfile),t0)}
  // Another same-binding reload does not restore snapshot/old context; a new
  // binding on a new GraphSession, however, resets to its explicit default.
  const r1=fs.readFileSync(receipt),t1=fs.readFileSync(tfile),n1=connections;
  e=await model();await check(e,'ALTUSDT','no_current_snapshot');empty(e);A.deepEqual(fs.readFileSync(receipt),r1);A.deepEqual(fs.readFileSync(tfile),t1);A.equal(connections,n1);
  s.close();open();e=await model();await check(e,'SYNUSDT','no_current_snapshot');empty(e);A.equal(replies.at(-1).retainedSymbol,undefined);A.equal(s.view.lastDispatchDenial,undefined);A.deepEqual(fs.readFileSync(receipt),r1);A.deepEqual(fs.readFileSync(tfile),t1);A.equal(connections,n1);
  console.log('PASS AO',kind,'same owner ALT retained + fresh context; explicit target ALT, new owner SYN default, reload +0 GET/R/T, no recovered snapshot');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{for(const k of ['ready','hold'])await rig(k)})().catch(e=>{console.error(e);process.exitCode=1});
