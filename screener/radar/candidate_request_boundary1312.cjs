'use strict';
// AQ post-ASK direct and coherent malformed candidate boundary: actual isolated T/V/W + controlled bridge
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
  f.bytes=()=>[receipt,path.join(gate,'gate.sqlite')].map(p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'));
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,generation,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  f.select=async(mode)=>{f.mode=mode;f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange()};
  f.choose=async sym=>{f.e.Symbol.value=sym;await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{sockets.forEach(s=>s.destroy());if(session){for(let i=0;i<350;i++){try{session.close();break}catch(e){if(e.message!=='graph-busy'||i===349)throw e;await sleep(15)}}}await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}






const sha=s=>crypto.createHash('sha256').update(JSON.stringify(s)).digest('hex');
const T='GET /fixture/time HTTP/1.1',S='GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1';
(async()=>{await rig(async f=>{
 const e=f.e;
 const goodDoc=crypto.randomUUID();
 const invalid=[{},[],{doc:goodDoc,rev:1},{doc:goodDoc,rev:2,other:1},{doc:'a'.repeat(36),rev:2},{doc:goodDoc,rev:2.5},{doc:goodDoc,rev:Number.MAX_SAFE_INTEGER+1},'request'];
 const bytes=f.bytes(),before=f.rec();
 for(const bad of invalid){await A.rejects(f.session.refresh(bad),/candidate-request/);A.deepEqual(f.bytes(),bytes);A.deepEqual(f.rec(),before);A.equal(f.wire.length,0)}
 await A.rejects(f.binding(f.source,{doc:'a'.repeat(36),rev:1,sym:'SYNUSDT',op:'open'}),/pilot-binding-context/);
 A.deepEqual(f.bytes(),bytes);A.equal(f.wire.length,0);
 console.log('PASS 8 malformed direct binding tags and malformed private open UUID refused before R/T/GET');
 const direct=await f.session.refresh();A.equal(direct.state,'current_synthetic');A.equal(direct.snapshot.request,null);A.deepEqual(direct.snapshot.context,direct.context);A.equal(sha(direct.snapshot),direct.candidateSha256);A.equal(f.rec().at(-1).detail,direct.candidateSha256);A.deepEqual(f.wire,[T,S]);
 f.mutate=(s,v)=>{v.snapshot=direct.snapshot;v.candidateSha256=direct.candidateSha256};await e.Refresh.onclick();A.equal(f.state(),'bridge_fault');f.empty();A.equal(e.Refresh.disabled,false);A.equal(f.wire.length,4);
 console.log('PASS direct candidate with explicit null browser provenance valid in R but cannot paint as browser response');
 const changes=[
  ['context missing',s=>delete s.context],['wrong symbol',s=>s.context.symbol='ALTUSDT'],['wrong generation',s=>s.context.generation++],
  ['wrong interval',s=>s.context.interval='3m'],['extra context key',s=>s.context.extra=true],
  ['request missing',s=>delete s.request],['request null',s=>s.request=null],['other document',s=>s.request.doc=crypto.randomUUID()],
  ['other revision',s=>s.request.rev++],['extra request key',s=>s.request.extra=true]
 ];
 for(const [label,mut] of changes){
  const n=f.wire.length,r=f.rec(),calls=f.requests.length;
  f.mutate=(s,v)=>{mut(s);v.candidateSha256=sha(s)};
  await e.Refresh.onclick();A.equal(f.state(),'bridge_fault');f.empty();A.equal(e.Refresh.disabled,false);A.equal(e.Ack.disabled,true);
  A.deepEqual(f.wire.slice(n),[T,S]);A.equal(f.requests.length,calls+1);const after=f.rec();A.deepEqual(after.slice(0,r.length),r);A.equal(after.length,r.length+6);
  A.equal(after.at(-1).detail,sha(f.session.view.snapshot));console.log('PASS coherent recomputed hash still cannot override schema/command:',label);
 }
 await e.Refresh.onclick();A.equal(f.state(),'current_synthetic');const v=f.session.view;A.equal(sha(v.snapshot),v.candidateSha256);A.deepEqual(v.snapshot.context,v.context);A.deepEqual(v.snapshot.request,{doc:f.hostReply.doc,rev:f.hostReply.rev});
 // Malicious coherent rewrite of source contents with the same correct tags
 // remains beyond the checksum boundary; no auth claim.
 f.mutate=(s,v)=>{s.rows.at(-1)[4]++;v.candidateSha256=sha(s)};await e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.ok(e.Canvas.innerHTML.includes('C '+(f.session.view.snapshot.rows.at(-1)[4]+1)));
 console.log('BOUNDARY coordinated content+digest replacement with correct tags still paints; no authentication claim');
})})().catch(e=>{console.error(e);process.exitCode=1});
