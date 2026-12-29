'use strict';
// AW busy read: validate receipt before rebinding a context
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
 const tRows=f=>{const d=new DatabaseSync(path.join(f.gate,'gate.sqlite'),{readOnly:true});try{return d.prepare('SELECT * FROM events ORDER BY seq').all()}finally{d.close()}};
 const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
 async function reload(f,want){f.newModel();await poll(()=>f.state()==='receipt_fault');A.equal(f.e.Symbol.value,want);A.equal(f.e.Refresh.disabled,true);A.equal(f.e.Ack.disabled,true);f.empty()}
 await rig(async f=>{
  await f.choose('ALTUSDT');f.wireHold('/fixture/time');const pending=f.e.Refresh.onclick();await poll(f.wireHeld);
  const old=f.requests.at(-1),r0=f.rec(),t0=tRows(f);fs.renameSync(f.receipt,f.receipt+'.original');fs.copyFileSync(f.receipt+'.original',f.receipt);
  const bytes=hash(f.receipt);await reload(f,'ALTUSDT');const open=f.requests.at(-1);
  await A.rejects(f.binding(f.source,{doc:old.doc,rev:old.rev+1,op:'refresh',sym:'ALTUSDT'}),/pilot-binding-context/);
  await A.rejects(f.binding(f.source,{doc:open.doc,rev:2,op:'ack',sym:'ALTUSDT'}),/pilot-binding-context/);
  f.wireAbort();await pending;await poll(()=>tRows(f).at(-1).kind==='unknown');
  await reload(f,'ALTUSDT');A.equal(f.wire.length,1);A.deepEqual(f.rec(),r0);A.equal(hash(f.receipt),bytes);
  const t1=tRows(f);A.deepEqual(t1.slice(0,t0.length),t0);A.equal(t1.length,t0.length+1);
  console.log('PASS actual new document during held ALT time + inode fault: retired/unbound denied, abort settles prior T unknown, no new GET or R; ALT historical only');
 });
 await rig(async f=>{
  f.wireHold('/fixture/klines');const pending=f.e.Refresh.onclick();await poll(f.wireHeld);
  const r0=f.rec(),t0=tRows(f);A.equal(r0.length,4);fs.renameSync(f.receipt,f.receipt+'.original');
  await f.choose('ALTUSDT');A.equal(f.state(),'receipt_fault');fs.renameSync(f.receipt+'.original',f.receipt);const bytes=hash(f.receipt);
  f.wireRelease();await pending;A.equal(f.session.view.state,'receipt_fault');await reload(f,'SYNUSDT');
  A.equal(f.wire.length,2);A.deepEqual(f.rec(),r0);A.equal(hash(f.receipt),bytes);A.ok(!f.rec().some(r=>r.event==='validated_candidate'));
  const t1=tRows(f);A.deepEqual(t1.slice(0,t0.length),t0);A.equal(t1.length,t0.length+1);
  console.log('PASS transient absence at held klines, original restored before valid response: sticky R fault, no read_delivered/candidate, prior T settles, no snapshot');
 });
 await rig(async f=>{
  f.wireHold('/fixture/time');const pending=f.e.Refresh.onclick();await poll(f.wireHeld);
  let d=new DatabaseSync(f.receipt);d.exec("UPDATE receipts SET detail='wrong' WHERE event='read_intent'");d.close();
  await f.choose('ALTUSDT');A.equal(f.state(),'receipt_fault');
  d=new DatabaseSync(f.receipt);d.exec("UPDATE receipts SET detail='time' WHERE event='read_intent'");d.close();
  const r0=f.rec(),t0=tRows(f),bytes=hash(f.receipt);
  f.wireRelease();await pending;await reload(f,'SYNUSDT');
  A.equal(f.wire.length,1);A.deepEqual(f.rec(),r0);A.equal(hash(f.receipt),bytes);
  const t1=tRows(f);A.deepEqual(t1.slice(0,t0.length),t0);A.equal(t1.length,t0.length+1);
  console.log('PASS same-inode semantic corruption observed then repaired before time completion: no resume, no klines, unchanged repaired R, confirmed SYN only');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
