'use strict';
// Test-only manipulated bridge replies, actual host/binding and local T.
// VM document model; no native browser, no external network or market.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{bindPilot}=require('./browser_host1264.cjs'),{buildPilot}=require('./browser_pilot1264.cjs');
const html=path.resolve(process.argv[2]),sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(fn){for(let i=0;i<200;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
(async()=>{
 const root=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ao-boundary-')),receipt=path.join(root,'receipt.sqlite'),gate=path.join(root,'gate'),tfile=path.join(gate,'gate.sqlite');
 A.equal(cp.spawnSync('python3',['-B','-c','import sys;import transport_authority1254 as T;T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
 let connections=0,sockets=new Set(),s,ops=[],mutate=null,holdOpen=false,release=null,bound;
 const srv=net.createServer(x=>{connections++;sockets.add(x);x.on('close',()=>sockets.delete(x));x.on('error',()=>{});x.destroy()});await new Promise(r=>srv.listen(0,'127.0.0.1',r));
 const url='file:///ao-boundary.html',frame={url:()=>url},page={mainFrame:()=>frame},source={frame,page},doc=buildPilot(html),script=doc.match(/<script>([\s\S]+)<\/script>/)[1];
 function model(){
  const e={};for(const m of doc.matchAll(/id="sw(\w+)"/g))e[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
  Object.assign(e.Symbol,{value:'SYNUSDT'});Object.assign(e.Width,{value:'1'});Object.assign(e.Mode,{value:'all'});Object.assign(e.Layer,{checked:true});
  vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:x=>e[x.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
   ops.push(m);let r=JSON.parse(JSON.stringify(await bound(source,m)));
   if(m.op==='open'&&holdOpen){holdOpen=false;await new Promise(res=>release=res)}
   if(mutate)r=mutate(r,m);
   return r;
  }}},{timeout:1000});return e;
 }
 const state=e=>e.Status.dataset.state;
 const select=async(e,x)=>{e.Symbol.value=x;await e.Symbol.onchange()};
 const check=(e,sym,st)=>{A.equal(e.Symbol.value,sym);A.equal(state(e),st);A.equal(e.Canvas.innerHTML,'');A.match(e.Heading.textContent,new RegExp(sym));A.equal(e.Ack.disabled,true)};
 try{
  s=new GraphSession({receipt,gate,port:srv.address().port,html,boundRoute:true});bound=bindPilot(s,url);const r0=fs.readFileSync(receipt),t0=fs.readFileSync(tfile);
  let e=model();await until(()=>!e.Refresh.disabled);await select(e,'ALTUSDT');check(e,'ALTUSDT','no_current_snapshot');
  const retired=ops.slice(-1)[0].doc;
  // The host handles reload (retains ALT); response is delayed. Explicit
  // newer choices accepted in this document must win over that old response.
  holdOpen=true;e=model();await until(()=>!!release);A.equal(state(e),'checking_context');A.equal(e.Refresh.disabled,true);
  A.equal(s.view.context.symbol,'ALTUSDT');await select(e,'ALTUSDT');await select(e,'SYNUSDT');check(e,'SYNUSDT','no_current_snapshot');
  const gen=s.view.context.generation;release();await sleep(80);check(e,'SYNUSDT','no_current_snapshot');A.equal(s.view.context.generation,gen);A.equal(s.view.context.symbol,'SYNUSDT');
  await A.rejects(bound(source,{doc:retired,rev:999,sym:'ALTUSDT',op:'select'}),/pilot-binding-context/);
  console.log('PASS real same-binding delayed retained open cannot overwrite newer explicit ALT then SYN; old document retired');
  await select(e,'ALTUSDT');
  const bad=[
   r=>({...r,retainedSymbol:'BTCUSDT'}),r=>({...r,retainedSymbol:null}),r=>({...r,retainedSymbol:'SYNUSDT'}),
   r=>{delete r.retainedSymbol;return r},r=>({...r,view:{...r.view,context:null}}),
   r=>({...r,view:{...r.view,context:{...r.view.context,symbol:'SYNUSDT'}}}),
   r=>({...r,view:{...r.view,context:{...r.view.context,interval:'5m'}}}),
   r=>({...r,view:{...r.view,context:{...r.view.context,generation:-1}}}),
   r=>({...r,view:{...r.view,context:{...r.view.context,generation:1.5}}}),
   r=>({...r,view:{...r.view,snapshot:{}}}),r=>({...r,view:{...r.view,source:'market'}}),
   r=>({...r,view:{...r.view,state:'current_synthetic'}}),r=>({...r,doc:crypto.randomUUID()}),r=>({...r,rev:2}),
   r=>({...r,view:{...r.view,state:'historical_delivery_unresolved',unknownHistory:[]}})
  ];
  for(const f of bad){
   mutate=(r,m)=>m.op==='open'?f(r):r;e=model();await until(()=>state(e)==='bridge_fault');check(e,'SYNUSDT','bridge_fault');A.equal(e.Refresh.disabled,true);const count=ops.length;
   await e.Refresh.onclick();await e.Ack.onclick();A.equal(ops.length,count);
  }
  mutate=null;e=model();await until(()=>!e.Refresh.disabled);check(e,'ALTUSDT','no_current_snapshot');
  // A retained field is only legal on open. It cannot change explicit select.
  mutate=(r,m)=>m.op==='select'?{...r,retainedSymbol:'ALTUSDT'}:r;await select(e,'SYNUSDT');check(e,'SYNUSDT','bridge_fault');A.equal(s.view.context.symbol,'SYNUSDT');
  mutate=null;await select(e,'ALTUSDT');check(e,'ALTUSDT','no_current_snapshot');
  A.equal(connections,0);A.deepEqual(fs.readFileSync(receipt),r0);A.deepEqual(fs.readFileSync(tfile),t0);
  console.log('PASS',bad.length,'malformed/mismatched open replies disable refresh + direct handlers, valid open and explicit select recover; unexpected retained on select refused, 0 connection/GET, R/T byte-identical');
 }finally{try{s?.close()}catch{};sockets.forEach(x=>x.destroy());await new Promise(r=>srv.close(r));fs.rmSync(root,{recursive:true,force:true})}
})().catch(e=>{console.error(e);process.exitCode=1});
