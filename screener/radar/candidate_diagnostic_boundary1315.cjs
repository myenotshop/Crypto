'use strict';
// AR truthful local candidate diagnostics: real host/R/T+VM actual isolated T/V/W + controlled bridge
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
   const browserCrypto={randomUUID:()=>crypto.randomUUID(),subtle:{digest:async(alg,bytes)=>{
     f.digestCalls=(f.digestCalls||0)+1;
     const mode=f.digestMode;f.digestMode=null;
     if(mode==='hold-reject')return new Promise((resolve,reject)=>f.digestHeld={release:()=>reject(Error('late local digest rejection'))});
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
    if(m.op==='select'&&a==='reject-after')throw Error('lost-after-host');
    return r
   }}},{timeout:2000});return el;
  }
  f.reload=async()=>{f.e=model();await poll(()=>!f.e.Refresh.disabled);return f.e};f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.bytes=()=>[receipt,path.join(gate,'gate.sqlite')].map(p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'));
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,generation,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  f.select=async(mode)=>{f.mode=mode;f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange()};
  f.choose=async sym=>{f.e.Symbol.value=sym;await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{sockets.forEach(s=>s.destroy());if(session){for(let i=0;i<350;i++){try{session.close();break}catch(e){if(e.message!=='graph-busy'||i===349)throw e;await sleep(15)}}}await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}








const sha=s=>crypto.createHash('sha256').update(JSON.stringify(s)).digest('hex');
const T='GET /fixture/time HTTP/1.1',S='GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1',ALT='GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1';
(async()=>{
 await rig(async f=>{
  const reason=()=>f.e.Status.dataset.reason;
  for(const [label,mut] of [
   ['impossible OHLC with coherent SHA',s=>{s.rows.at(-1)[4]=s.rows.at(-1)[2]+1}],
   ['M1 gap with coherent SHA',s=>{s.rows.splice(2,1)}],
   ['M1 misalignment with coherent SHA',s=>{s.rows[1][0]++}],
  ]){
   const n=f.wire.length,r=f.rec(),calls=f.digestCalls||0;
   f.mutate=(s,v)=>{mut(s);v.candidateSha256=sha(s)};
   await f.e.Refresh.onclick();A.equal(f.state(),'bridge_fault');A.equal(reason(),'candidate_shape');f.empty();A.equal(f.e.Refresh.disabled,false);A.equal(f.e.Ack.disabled,true);
   A.equal(f.digestCalls||0,calls);A.deepEqual(f.wire.slice(n),[T,S]);A.deepEqual(f.rec().slice(0,r.length),r);A.equal(f.rec().length,r.length+6);
   A.equal(f.rec().at(-1).detail,sha(f.session.view.snapshot));console.log('PASS',label,'refused before local digest; host candidate unchanged');
  }
  f.digestMode='hold-reject';const old=f.e.Refresh.onclick();A.equal(f.state(),'loading');A.equal(reason(),undefined);await poll(()=>f.digestHeld);A.equal(f.state(),'loading');f.empty();
  const before=f.bytes(),n=f.wire.length;await f.choose('ALTUSDT');A.equal(f.state(),'no_current_snapshot');A.equal(reason(),undefined);A.deepEqual(f.bytes(),before);A.equal(f.wire.length,n);
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.equal(reason(),undefined);A.ok(f.e.Heading.textContent.startsWith('ALTUSDT.P'));A.deepEqual(f.wire.slice(n),[T,ALT]);
  const current=f.e.Canvas.innerHTML,after=f.bytes(),r=f.rec();f.digestHeld.release();await old;A.equal(f.state(),'current_synthetic');A.equal(reason(),undefined);A.equal(f.e.Canvas.innerHTML,current);A.deepEqual(f.bytes(),after);A.deepEqual(f.rec(),r);A.equal(f.wire.length,n+2);A.equal(f.e.Refresh.disabled,false);
  console.log('PASS late local rejection cannot overwrite explicit new ALT; quiet bytes/wire');
 });
 await rig(async f=>{
  f.digestMode='hold-reject';const old=f.e.Refresh.onclick();await poll(()=>f.digestHeld);A.equal(f.state(),'loading');f.empty();const before=f.bytes(),r=f.rec(),n=f.wire.length;
  await old;A.equal(f.state(),'bridge_timeout');A.equal(f.e.Status.dataset.reason,undefined);f.empty();f.digestHeld.release();await sleep(80);A.equal(f.state(),'bridge_timeout');A.equal(f.e.Status.dataset.reason,undefined);f.empty();A.deepEqual(f.bytes(),before);A.deepEqual(f.rec(),r);A.equal(f.wire.length,n);
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.equal(f.e.Status.dataset.reason,undefined);A.deepEqual(f.wire.slice(n),[T,S]);console.log('PASS deadline beats late diagnostic; no late writes or paint; explicit healthy recovery');
 })
})().catch(e=>{console.error(e);process.exitCode=1});
