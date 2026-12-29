'use strict';
// AQ swapped intact candidate+digest boundary: actual isolated T/V/W + controlled bridge
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=3000,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ab-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=buildPilot(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let clock=now,hits=0,session,holdWire=false,wireRelease=null,wire=[],mislabel=false,denyTime=false;const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);
  const expected=new Set(['GET /fixture/time HTTP/1.1','GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1','GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1']);
  if(false?line!=='GET /fixture HTTP/1.1':!expected.has(line)){errors.push(line);s.destroy();return}
  const i=hits++;
  const response=denyTime&&line.includes('/fixture/time')?'HTTP/1.1 429 Fixture\r\nContent-Length: 0\r\nConnection: close\r\n\r\n':http(false?(i%2?data(20*(i>>1)):JSON.stringify({serverTime:clock})):line.includes('/fixture/time')?JSON.stringify({serverTime:clock}):mislabel?data(0):data((line.includes('symbol=ALTUSDT')?300:0)+20*(i>>1)));if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:mode!=='legacy'});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={clock:t=>{clock=t},mode:null,held:null,session,binding,source:{frame,page},requests:[],wire,mislabel:()=>{mislabel=true},denyTime:()=>{denyTime=true},gate,hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   // Model actual node replacement: old focused SVG node disappears.
   let canvas='';f.focused=null;f.draws=0;
   Object.defineProperty(el.Canvas,'innerHTML',{get(){return canvas},set(v){canvas=v;f.focused=null;f.draws++}});
   el.Canvas.querySelector=selector=>{const m=selector.match(/^\[data-mark="(\d+)"\]$/);if(!m||!canvas.includes('data-mark="'+m[1]+'"'))return null;return {focus(opts){f.focused=Number(m[1]);f.focusOptions=opts===undefined?null:JSON.parse(JSON.stringify(opts))}}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
    f.requests.push(m); const a=f.mode;f.mode=null;
    if(m.op==='select'&&a==='reject-before')throw Error('lost-before-host');
    if(m.op==='select'&&a==='hold-before')await new Promise(resolve=>f.held={release:resolve});
    const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));if(m.op==='refresh')f.hostReply=JSON.parse(JSON.stringify(r));
    if(m.op==='refresh'&&f.mutate){const change=f.mutate;f.mutate=null;change(r.view.snapshot,r.view);}
    if(m.op==='select'&&a==='reject-after')throw Error('lost-after-host');
    return r
   }}},{timeout:2000});return el;
  }
  f.reload=async()=>{f.e=model();await poll(()=>!f.e.Refresh.disabled);return f.e};f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,generation,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  f.select=async(mode)=>{f.mode=mode;f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange()};
  f.choose=async sym=>{f.e.Symbol.value=sym;await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{sockets.forEach(s=>s.destroy());if(session){for(let i=0;i<350;i++){try{session.close();break}catch(e){if(e.message!=='graph-busy'||i===349)throw e;await sleep(15)}}}await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}





const sha=s=>crypto.createHash('sha256').update(JSON.stringify(s)).digest('hex');
const T='GET /fixture/time HTTP/1.1',S='GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1',ALT='GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1';
(async()=>{await rig(async f=>{
 let e=f.e;
 const capture=()=>JSON.parse(JSON.stringify(f.hostReply));
 const replace=old=>(s,v)=>{v.snapshot=old.view.snapshot;v.candidateSha256=old.view.candidateSha256};
 const assertHost=(oldCount,oldR,route)=>{const v=f.session.view,r=f.rec();A.equal(v.state,'current_synthetic');A.equal(v.candidateSha256,sha(v.snapshot));A.equal(r.at(-1).detail,v.candidateSha256);A.deepEqual(r.slice(0,oldR.length),oldR);A.equal(r.length,oldR.length+6);A.deepEqual(f.wire.slice(oldCount),[T,route]);A.deepEqual(f.hostReply.view.snapshot,v.snapshot);return v};
 const intact=async(sym,route)=>{const n=f.wire.length,r=f.rec();await f.e.Refresh.onclick();const v=assertHost(n,r,route);f.rendered(sym,v.snapshot.rows.at(-1)[4]);if(mode!=='old'){A.deepEqual(v.snapshot.context,v.context);A.deepEqual(v.snapshot.request,{doc:f.hostReply.doc,rev:f.hostReply.rev})}return capture()};
 const replay=async(old,label,sym,route)=>{const n=f.wire.length,r=f.rec(),req=f.requests.length;f.mutate=replace(old);await f.e.Refresh.onclick();const v=assertHost(n,r,route);A.equal(f.requests.length,req+1);A.notEqual(v.snapshot.attempt,old.view.snapshot.attempt);A.notEqual(v.candidateSha256,old.view.candidateSha256);A.equal(sha(old.view.snapshot),old.view.candidateSha256);
  A.notEqual(v.snapshot.rows.at(-1)[4],old.view.snapshot.rows.at(-1)[4]);
  if(mode==='old'){f.rendered(sym,old.view.snapshot.rows.at(-1)[4]);console.log('REPRO AP paints previous intact candidate+digest:',label,'old C',old.view.snapshot.rows.at(-1)[4],'current C',v.snapshot.rows.at(-1)[4]);}
  else{A.equal(f.state(),'bridge_fault');f.empty();A.equal(f.e.Refresh.disabled,false);A.equal(f.e.Ack.disabled,true);console.log('PASS AQ refuses previous intact candidate+digest:',label);}
  return capture();
 };
 let syn=await intact('SYNUSDT',S);await replay(syn,'same symbol, generation, document; new revision','SYNUSDT',S);
 const before=f.wire.length;await f.choose('ALTUSDT');f.empty();A.equal(f.wire.length,before);
 await replay(syn,'old SYN into fresh ALT reply','ALTUSDT',ALT);let alt=await intact('ALTUSDT',ALT);
 // Back and forth within same document changes generation, then reload changes doc.
 await f.choose('SYNUSDT');await f.choose('ALTUSDT');await replay(alt,'same symbol, same document, previous generation','ALTUSDT',ALT);
 alt=await intact('ALTUSDT',ALT);const count=f.wire.length;
 e=await f.reload();f.empty();A.equal(f.wire.length,count);A.equal(e.Symbol.value,'ALTUSDT');
 await replay(alt,'same symbol, retired document','ALTUSDT',ALT);await intact('ALTUSDT',ALT);
 console.log('PASS explicit intact snapshots after every rejection; no extra wire/R activity');
})})().catch(e=>{console.error(e);process.exitCode=1});
