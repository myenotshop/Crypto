'use strict';
// AW: restart after an observed busy receipt fault. Separate journal R closure from T delivery authority.
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=3000,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run){
 let badKlines=false,shortKlines=false;const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ab-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=buildPilot(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let clock=now,hits=0,session,holdWire=false,holdTarget=null,wireRelease=null,wireAbort=null,wire=[],mislabel=false,denyTime=false;const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);
  const expected=new Set(['GET /fixture/time HTTP/1.1','GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1','GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1']);
  if(false?line!=='GET /fixture HTTP/1.1':!expected.has(line)){errors.push(line);s.destroy();return}
  const i=hits++;
  const response=denyTime&&line.includes('/fixture/time')?'HTTP/1.1 429 Fixture\r\nContent-Length: 0\r\nConnection: close\r\n\r\n':http(false?(i%2?data(20*(i>>1)):JSON.stringify({serverTime:clock})):line.includes('/fixture/time')?JSON.stringify({serverTime:clock}):badKlines?'[1':shortKlines?'[]':mislabel?data(0):data((line.includes('symbol=ALTUSDT')?300:0)+20*(i>>1)));if(holdWire&&(!holdTarget||line.includes(holdTarget))){holdWire=false;wireRelease=()=>s.end(response);wireAbort=()=>s.destroy();return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:mode!=='legacy'});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame};let binding=bindPilot(session,url);
  const f={clock:t=>{clock=t},mode:null,held:null,session,binding,source:{frame,page},requests:[],wire,badKlines:()=>{badKlines=true},shortKlines:()=>{shortKlines=true},mislabel:()=>{mislabel=true},denyTime:()=>{denyTime=true},gate,hits:()=>hits,receipt,errors,wireHold:(target=null)=>{holdWire=true;holdTarget=target;wireRelease=null},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease(),wireAbort:()=>wireAbort()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   // Model actual node replacement: old focused SVG node disappears.
   let canvas='';f.focused=null;f.draws=0;
   Object.defineProperty(el.Canvas,'innerHTML',{get(){return canvas},set(v){canvas=v;f.focused=null;f.draws++}});
   el.Canvas.querySelector=selector=>{const m=selector.match(/^\[data-mark="(\d+)"\]$/);if(!m||!canvas.includes('data-mark="'+m[1]+'"'))return null;return {focus(opts){f.focused=Number(m[1]);f.focusOptions=opts===undefined?null:JSON.parse(JSON.stringify(opts))}}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   const browserCrypto={randomUUID:()=>crypto.randomUUID(),subtle:{digest:async(alg,bytes)=>{
     const mode=f.digestMode;f.digestMode=null;
     if(mode==='reject')throw Error('fixture WebCrypto unavailable');
     if(mode==='wrong-size')return new ArrayBuffer(1);
     return crypto.subtle.digest(alg,bytes);
   }}};
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto:browserCrypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
    f.requests.push(m); const a=f.mode;f.mode=null;
    if(m.op==='refresh'&&a==='bridge-reject')throw Error('candidate-digest');
    if(m.op==='select'&&a==='reject-before')throw Error('lost-before-host');
    if(m.op==='select'&&a==='hold-before')await new Promise(resolve=>f.held={release:resolve});
    const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));if(m.op==='refresh')f.hostReply=JSON.parse(JSON.stringify(r));
    if(m.op==='refresh'&&f.mutate){const change=f.mutate;f.mutate=null;change(r.view.snapshot,r.view);}
    if(f.project){const fn=f.project;f.project=null;fn(r,m)}
    if(m.op==='select'&&a==='reject-after')throw Error('lost-after-host');
    return r
   }}},{timeout:2000});return el;
  }
  f.restart=()=>{session=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:mode!=='legacy'});binding=bindPilot(session,url);f.session=session;f.binding=binding};
  f.newModel=()=>{f.e=model();return f.e};f.reload=async()=>{f.e=model();await poll(()=>!f.e.Refresh.disabled);return f.e};f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.bytes=()=>[receipt,path.join(gate,'gate.sqlite')].map(p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'));
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,generation,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  f.select=async(mode)=>{f.mode=mode;f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange()};
  f.choose=async sym=>{f.e.Symbol.value=sym;await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{sockets.forEach(s=>s.destroy());if(session){for(let i=0;i<350;i++){try{session.close();break}catch(e){if(e.message!=='graph-busy'||i===349)throw e;await sleep(15)}}}await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}














(async()=>{
 function rows(file,table){const db=new DatabaseSync(file,{readOnly:true});try{return db.prepare('SELECT * FROM '+table+' ORDER BY seq').all()}finally{db.close()}}
 const R=f=>rows(f.receipt,'receipts'),T=f=>rows(path.join(f.gate,'gate.sqlite'),'events'),hash=x=>crypto.createHash('sha256').update(x).digest('hex');
 for(const endpoint of ['time','klines'])for(const settled of [true,false])await rig(async f=>{
  f.wireHold('/fixture/'+endpoint);const pending=f.e.Refresh.onclick();await poll(f.wireHeld);
  const r0=R(f),t0=T(f),n=f.wire.length;A.equal(n,endpoint==='time'?1:2);A.equal(r0.at(-1).event,'read_intent');A.equal(t0.at(-1).kind,'pending');
  const original=f.receipt+'.original';fs.renameSync(f.receipt,original);fs.copyFileSync(original,f.receipt);
  await f.choose('ALTUSDT');A.equal(f.state(),'receipt_fault');f.empty();A.equal(f.e.Refresh.disabled,true);A.equal(f.e.Ack.disabled,true);
  // A normal close must not close the in-flight T worker, even after R fault.
  A.throws(()=>f.session.close(),/graph-busy/);A.deepEqual(R(f),r0);A.deepEqual(T(f),t0);A.equal(f.wire.length,n);
  fs.unlinkSync(f.receipt);fs.renameSync(original,f.receipt);const before=hash(fs.readFileSync(f.receipt));
  if(settled)f.wireRelease();else f.wireAbort();await pending;await poll(()=>T(f).at(-1).kind===(settled?'ready':'unknown'));
  A.equal(f.session.view.state,'receipt_fault');A.deepEqual(R(f),r0);A.equal(hash(fs.readFileSync(f.receipt)),before);A.equal(f.wire.length,n);
  const t1=T(f);A.equal(t1.length,t0.length+1);A.deepEqual(t1.slice(0,t0.length),t0);
  f.session.close();f.restart();f.newModel();await poll(()=>f.state()==='historical_delivery_unresolved');
  A.equal(f.e.Symbol.value,'SYNUSDT');A.match(f.e.Status.textContent,/SYNUSDT/);A.equal(f.e.Refresh.disabled,true);A.equal(f.e.Ack.disabled,false);f.empty();
  A.deepEqual(R(f),r0);A.deepEqual(T(f),t1);A.equal(f.wire.length,n);
  await f.choose('ALTUSDT');A.equal(f.state(),'historical_delivery_unresolved');A.match(f.e.Status.textContent,/SYNUSDT/);
  A.equal(f.e.Refresh.disabled,true);A.equal(f.e.Ack.disabled,false);A.deepEqual(R(f),r0);A.deepEqual(T(f),t1);A.equal(f.wire.length,n);f.empty();
  await f.e.Ack.onclick();A.equal(f.state(),'no_current_snapshot');A.equal(f.e.Ack.disabled,true);A.equal(f.e.Refresh.disabled,false);
  const r1=R(f);A.equal(r1.length,r0.length+1);A.deepEqual(r1.slice(0,r0.length),r0);A.equal(r1.at(-1).attempt,r0[0].attempt);A.equal(r1.at(-1).symbol,'SYNUSDT');A.equal(r1.at(-1).event,'unresolved_on_restart');A.equal(r1.at(-1).detail,'delivery_unknown_not_no_get');A.deepEqual(T(f),t1);A.equal(f.wire.length,n);f.empty();
  await f.e.Refresh.onclick();
  const r2=R(f),t2=T(f);A.deepEqual(r2.slice(0,r1.length),r1);A.deepEqual(t2.slice(0,t1.length),t1);
  if(settled){
   A.equal(f.state(),'current_synthetic');A.equal(f.wire.length,n+2);A.equal(t2.length,t1.length+4);A.equal(r2.length,r1.length+6);
   A.deepEqual(f.wire.slice(n),['GET /fixture/time HTTP/1.1','GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1']);A.ok(f.e.Canvas.innerHTML.includes('<svg'));
   let v=f.hostReply.view,s=v.snapshot,last=r2.at(-1),req=f.requests.at(-1);
   A.equal(last.event,'validated_candidate');A.equal(last.symbol,'ALTUSDT');A.notEqual(last.attempt,r0[0].attempt);A.equal(last.attempt,s.attempt);
   A.equal(hash(JSON.stringify(s)),last.detail);A.equal(v.candidateSha256,last.detail);A.deepEqual(s.context,v.context);A.equal(s.context.symbol,'ALTUSDT');A.deepEqual(s.request,{doc:req.doc,rev:req.rev});
   A.ok(s.rows.at(-1)[0]+60000<=s.serverTime);
  }else{
   A.equal(f.state(),'failed_not_dispatched');A.equal(f.wire.length,n);A.deepEqual(t2,t1);A.equal(r2.length,r1.length+3);A.equal(r2.at(-1).event,'failed_not_dispatched');A.equal(r2.at(-1).symbol,'ALTUSDT');A.notEqual(r2.at(-1).attempt,r0[0].attempt);f.empty();
  }
  console.log('PASS',endpoint,settled?'T ready':'T unknown','observed R fault -> busy close rejected -> restore -> old T settles -> explicit close/restart -> history blocks -> ACK R +1 T +0 GET +0 -> explicit ALT refresh',settled?'GET +2 R +6 T +4 candidate digest-bound':'GET +0 R +3 T +0 no candidate');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
