'use strict';
// AA context recovery regression: actual local T/V/W + controlled bridge
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=450,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-aa-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=buildPilot(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let hits=0,session,holdWire=false,wireRelease=null,wireResponses=[];const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');if(!b.startsWith('GET /fixture HTTP/1.1')){errors.push('unexpected GET');s.destroy();return}const i=hits++;const response=http(wireResponses.length?wireResponses.shift():(i%2?data(20*(i>>1)):time));if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={mode:null,held:null,session,binding,source:{frame,page},requests:[],responses:xs=>{wireResponses=xs},hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
    f.requests.push(m); const a=f.mode;f.mode=null;
    if(m.op==='select'&&a==='reject-before')throw Error('lost-before-host');
    if(m.op==='select'&&a==='hold-before')await new Promise(resolve=>f.held={release:resolve});
    const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));
    if(m.op==='select'&&a==='reject-after')throw Error('lost-after-host');
    return r
   }}},{timeout:2000});return el;
  }
  f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,generation,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  f.select=async(mode)=>{f.mode=mode;f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}

(async()=>{
 await rig(async f=>{
  await f.e.Refresh.onclick();f.rendered('SYNUSDT',103);A.equal(f.hits(),2);
  await f.select('reject-before');A.equal(f.state(),'bridge_fault');f.empty();A.equal(f.e.Refresh.disabled,false);A.equal(f.hits(),2);
  await f.e.Refresh.onclick();
  if(mode==='old'){
   A.equal(f.state(),'bridge_fault');A.equal(f.hits(),2);f.empty();
   await f.e.Refresh.onclick();A.equal(f.state(),'bridge_fault');A.equal(f.hits(),2);
   console.log('REPRO OBS: lost select before host, enabled refresh repeatedly rejects (0 GET, 0 new receipts)');return
  }
  f.rendered('ALTUSDT',123);A.equal(f.hits(),4);
  A.deepEqual(f.rec().filter(r=>r.event==='started').map(r=>r.symbol),['SYNUSDT','ALTUSDT']);
  console.log('PASS lost select before host: no auto GET, one explicit refresh +2 and ALT receipt/SVG');
 });
 if(mode==='old')return;
 await rig(async f=>{
  await f.e.Refresh.onclick();f.rendered('SYNUSDT',103);
  await f.select('hold-before');A.equal(f.state(),'bridge_timeout');f.empty();A.equal(f.hits(),2);
  await f.e.Refresh.onclick();f.rendered('ALTUSDT',123);const before=f.rec();
  f.held.release();await sleep(80);f.rendered('ALTUSDT',123);A.equal(f.hits(),4);A.deepEqual(f.rec(),before);
  await A.rejects(f.binding(f.source,f.requests.find(m=>m.op==='select')),/pilot-binding-context/);
  console.log('PASS select delayed before host past UI deadline, newer explicit refresh wins, late old rev rejected');
 });
 await rig(async f=>{
  await f.e.Refresh.onclick();await f.select('reject-after');A.equal(f.state(),'bridge_fault');f.empty();A.equal(f.hits(),2);
  await f.e.Refresh.onclick();f.rendered('ALTUSDT',123);A.equal(f.hits(),4);
  const old=f.requests.at(-1),history=f.rec();await A.rejects(f.binding(f.source,{...old,op:'ack',rev:old.rev+1,sym:'SYNUSDT'}),/pilot-binding-context/);
  A.equal(f.session.view.context.symbol,'ALTUSDT');A.deepEqual(f.rec(),history);A.equal(f.hits(),4);
  console.log('PASS lost select after host, same context refresh; mismatched ack refuses without rebind/GET/receipt');
 });
 await rig(async f=>{
  f.responses([time,time,data(20)]);f.wireHold();const p=f.e.Refresh.onclick();await poll(f.wireHeld);A.equal(f.hits(),1);
  await f.select('reject-before');A.equal(f.state(),'bridge_fault');f.empty();
  await f.e.Refresh.onclick();A.equal(f.state(),'busy_current');f.empty();A.equal(f.hits(),1);
  f.wireRelease();await p;await poll(()=>f.rec().at(-1).event==='superseded');
  A.equal(f.hits(),1);A.equal(f.state(),'busy_current');f.empty();
  await f.e.Refresh.onclick();f.rendered('ALTUSDT',123);A.equal(f.hits(),3);
  A.deepEqual(f.rec().filter(r=>r.event==='started').map(r=>r.symbol),['SYNUSDT','ALTUSDT']);
  console.log('PASS real pending wire: explicit refresh rebinds but busy causes 0 GET, old attempt superseded, next explicit +2');
 });
 // Failure-injection at the synchronous setContext boundary; no wire.
 const url='file:///fixture',frame={url:()=>url},page={mainFrame:()=>frame},source={frame,page},doc='12345678-1234-1234-1234-123456789abc';
 let reject=false,context=null,refreshes=0;const session={setContext(generation,symbol){if(reject)throw Error('context-injected');context={generation,symbol,interval:'1m'}},refresh(){refreshes++},acknowledgeUnknowns(){throw Error('unexpected ack')},get view(){return {state:'no_current_snapshot',context,snapshot:null}}};
 const bound=bindPilot(session,url),m=(rev,op,sym)=>({doc,rev,op,sym});
 await bound(source,m(1,'open','SYNUSDT'));reject=true;
 await A.rejects(bound(source,m(2,'select','ALTUSDT')),/context-injected/);
 await A.rejects(bound(source,m(3,'refresh','ALTUSDT')),/context-injected/);
 await A.rejects(bound(source,m(4,'ack','ALTUSDT')),/pilot-binding-context/);
 A.equal(refreshes,0);A.equal(context.symbol,'SYNUSDT');reject=false;
 await bound(source,m(5,'refresh','ALTUSDT'));A.equal(refreshes,1);A.equal(context.symbol,'ALTUSDT');
 console.log('PASS setContext throw cannot authorize stale symbol or ack; later explicit refresh binds first');
})().catch(e=>{console.error(e);process.exitCode=1});
