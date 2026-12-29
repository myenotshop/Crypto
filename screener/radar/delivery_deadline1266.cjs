'use strict';
// Independent narrow Y regression: actual local T/V/W + controlled bridge
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=650,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-z-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=buildPilot(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let hits=0,session,holdWire=false,wireRelease=null;const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');if(!b.startsWith('GET /fixture HTTP/1.1')){errors.push('unexpected GET');s.destroy();return}const i=hits++;const response=http(i%2?data(20*(i>>1)):time);if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={mode:null,held:null,received:0,session,hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
    const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));if(m.op==='refresh'){
      f.received++;const a=f.mode;f.mode=null;
      if(a==='hold'){await new Promise(resolve=>f.held={reply:r,resolve});return r}
      if(a==='reject')throw Error('fixture-rejected-after-readback');
    }return r
   }}},{timeout:2000});return el;
  }
  f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.start=async()=>{f.mode='hold';let p=f.e.Refresh.onclick();await poll(()=>f.held);return {p,release:()=>f.held.resolve()}};
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  await run(f);A.deepEqual(errors,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}
(async()=>{
 if(mode==='old'){
  await rig(async f=>{const h=await f.start();await sleep(budget+100);A.equal(f.state(),'loading');A.equal(f.e.Refresh.disabled,true);A.equal(f.hits(),2);h.release();await h.p;A.equal(f.state(),'current_synthetic');console.log('REPRO Y: bridge can wait beyond budget, then late same-context reply paints; no explicit refresh was possible while waiting')});
  await rig(async f=>{const h=await f.start();fs.copyFileSync(f.receipt,f.receipt+'.new');fs.renameSync(f.receipt+'.new',f.receipt);h.release();await h.p;A.equal(f.state(),'current_synthetic');A.equal(f.hits(),2);await f.e.Refresh.onclick();A.equal(f.state(),'receipt_fault');f.empty();A.equal(f.hits(),2);console.log('REPRO Y O1: old receipt identity lost after host reply; snapshot shown, next request fails closed. Not browser.')});
  await rig(async f=>{f.mode='reject';await f.e.Refresh.onclick();A.equal(f.state(),'bridge_fault');A.equal(f.e.Refresh.disabled,true);A.equal(f.hits(),2);console.log('REPRO Y: after bridge rejection explicit refresh disabled (requires selection/reload)')});return
 }
 await rig(async f=>{const h=await f.start();await h.p;A.equal(f.state(),'bridge_timeout');f.empty();A.equal(f.e.Refresh.disabled,false);A.equal(f.hits(),2);const before=f.rec();h.release();await sleep(50);A.equal(f.state(),'bridge_timeout');f.empty();A.deepEqual(f.rec(),before);A.equal(f.hits(),2);
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.ok(f.e.Canvas.innerHTML.includes('C 123'));A.equal(f.hits(),4);console.log('PASS timeout after committed candidate, late reply cannot paint, no auto GET, explicit refresh new data')});
 await rig(async f=>{const h=await f.start();h.release();await h.p;A.equal(f.state(),'current_synthetic');A.ok(f.e.Canvas.innerHTML.includes('C 103'));A.ok(f.e.Status.textContent.includes('после передачи не проверен'));A.equal(f.hits(),2);console.log('PASS timely control and bounded claim: receipt verified before transfer only')});
 await rig(async f=>{const h=await f.start();f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange();A.equal(f.state(),'no_current_snapshot');f.empty();await h.p;A.equal(f.state(),'no_current_snapshot');A.equal(f.e.Refresh.disabled,false);h.release();await sleep(50);A.equal(f.state(),'no_current_snapshot');f.empty();A.equal(f.hits(),2);console.log('PASS old timeout cannot change newer context; old late reply also ignored')});
 await rig(async f=>{f.mode='reject';await f.e.Refresh.onclick();A.equal(f.state(),'bridge_fault');f.empty();A.equal(f.e.Refresh.disabled,false);A.equal(f.hits(),2);await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.equal(f.hits(),4);console.log('PASS explicit refresh recovers from bridge rejection with new GET only by click')});
 await rig(async f=>{
  f.wireHold();const pending=f.e.Refresh.onclick();await poll(f.wireHeld);A.equal(f.hits(),1);await pending;
  A.equal(f.state(),'bridge_timeout');f.empty();A.equal(f.hits(),1);A.equal(f.rec().at(-1).event,'read_intent');
  await f.e.Refresh.onclick();A.equal(f.state(),'busy_current');f.empty();A.equal(f.hits(),1);
  f.wireRelease();await poll(()=>f.rec().at(-1).event==='validated_candidate');A.equal(f.hits(),2);await sleep(50);
  A.equal(f.state(),'busy_current');f.empty();A.equal(f.hits(),2);
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.equal(f.hits(),4);A.ok(f.e.Canvas.innerHTML.includes('C 123'));
  A.equal(f.rec().filter(r=>r.event==='started').length,2);
  console.log('PASS real pending GET at timeout: explicit busy click causes 0 GET, original settles +1, no auto render, next explicit +2; receipt 2 attempts, timeout is not cancellation');
 });
 await rig(async f=>{const h=await f.start();fs.copyFileSync(f.receipt,f.receipt+'.new');fs.renameSync(f.receipt+'.new',f.receipt);h.release();await h.p;A.equal(f.state(),'current_synthetic');A.ok(f.e.Status.textContent.includes('после передачи не проверен'));A.equal(f.hits(),2);await f.e.Refresh.onclick();A.equal(f.state(),'receipt_fault');f.empty();A.equal(f.hits(),2);console.log('BOUNDARY O1 still possible; no false receipt-current claim; next refresh fails closed, zero additional GET')});
})().catch(e=>{console.error(e);process.exitCode=1});
