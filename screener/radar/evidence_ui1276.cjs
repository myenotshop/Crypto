'use strict';
// AE consumption boundary: actual isolated T/V/W + controlled bridge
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
 let hits=0,session,holdWire=false,wireRelease=null,wire=[],mislabel=false,denyTime=false;const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');const line=b.split('\r\n')[0];wire.push(line);
  const expected=new Set(['GET /fixture/time HTTP/1.1','GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1','GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1']);
  if(mode==='legacy'?line!=='GET /fixture HTTP/1.1':!expected.has(line)){errors.push(line);s.destroy();return}
  const i=hits++;
  const response=denyTime&&line.includes('/fixture/time')?'HTTP/1.1 429 Fixture\r\nContent-Length: 0\r\nConnection: close\r\n\r\n':http(mode==='legacy'?(i%2?data(20*(i>>1)):time):line.includes('/fixture/time')?time:mislabel?data(0):line.includes('symbol=ALTUSDT')?data(20):data(0));if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:mode!=='legacy'});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={mode:null,held:null,session,binding,source:{frame,page},requests:[],wire,mislabel:()=>{mislabel=true},denyTime:()=>{denyTime=true},gate,hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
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
    const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));
    if(m.op==='refresh'&&f.mutate){const change=f.mutate;f.mutate=null;change(r.view.snapshot);}
    if(m.op==='select'&&a==='reject-after')throw Error('lost-after-host');
    return r
   }}},{timeout:2000});return el;
  }
  f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT symbol,generation,event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  f.select=async(mode)=>{f.mode=mode;f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange()};
  f.choose=async sym=>{f.e.Symbol.value=sym;await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{sockets.forEach(s=>s.destroy());if(session){for(let i=0;i<350;i++){try{session.close();break}catch(e){if(e.message!=='graph-busy'||i===349)throw e;await sleep(15)}}}await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}


const T='GET /fixture/time HTTP/1.1',S='GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1',ALT='GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1';
(async()=>{
 await rig(async f=>{
  const e=f.e,click=i=>e.Canvas.onclick({target:{closest:()=>({dataset:{mark:String(i)}})}}),key=(i,k)=>e.Canvas.onkeydown({key:k,repeat:false,target:{closest:()=>({dataset:{mark:String(i)}})},preventDefault(){}});
  await e.Refresh.onclick();f.rendered('SYNUSDT',103);A.deepEqual(f.wire,[T,S]);
  let baseline=f.rec(),bridge=f.requests.length;
  click(1);A.equal(f.focused,1);const mouseFocus=f.focusOptions;key(2,'Enter');A.equal(f.focused,2);const keyboardFocus=f.focusOptions;
  A.deepEqual(f.rec(),baseline);A.equal(f.requests.length,bridge);
  f.mutate=s=>delete s.readEvidence;await e.Refresh.onclick();A.deepEqual(f.wire,[T,S,T,S]);
  // Real host has valid candidate; only serialized UI delivery was modified.
  A.equal(f.session.view.state,'current_synthetic');A.equal(f.session.view.snapshot.readEvidence.length,2);A.equal(f.rec().at(-1).event,'validated_candidate');
  if(mode==='old'){
   f.rendered('SYNUSDT',103);A.equal(mouseFocus,null);A.equal(keyboardFocus,null);
   console.log('REPRO AD: missing readEvidence still paints current_synthetic; mouse focus requests default scroll behavior');return;
  }
  A.deepEqual(mouseFocus,{preventScroll:true});A.equal(keyboardFocus,null);
  A.equal(f.state(),'bridge_fault');f.empty();A.equal(e.Refresh.disabled,false);
  console.log('PASS missing evidence rejected at page; host receipt unchanged; mouse requests preventScroll, keyboard default (VM policy only)');
  const faults=[
    s=>s.readEvidence.reverse(),
    s=>s.readEvidence.pop(),
    s=>s.readEvidence[1].endpoint='time',
    s=>s.readEvidence[0].source='market',
    s=>s.readEvidence[0].sha256='bad',
    s=>s.readEvidence[0].bytes=0,
    s=>s.readEvidence[1].bytes=262145,
    s=>s.readEvidence[0].routeMode='legacy_fixture',
    s=>s.readEvidence[1].routeMode='market',
    s=>s.readEvidence[0].extra='unexpected'
  ];
  for(const mutate of faults){
   let count=f.wire.length,requests=f.requests.length,rows=f.rec().length;
   f.mutate=mutate;await e.Refresh.onclick();A.equal(f.state(),'bridge_fault');f.empty();A.equal(e.Refresh.disabled,false);
   A.deepEqual(f.wire.slice(count),[T,S]);A.equal(f.requests.length,requests+1);A.equal(f.rec().length,rows+6);A.equal(f.rec().at(-1).event,'validated_candidate');
  }
  console.log('PASS ten malformed ordered evidence controls refuse graph without reclassifying host candidate or retry');
  let count=f.wire.length;await f.choose('ALTUSDT');f.empty();A.equal(f.wire.length,count);await e.Refresh.onclick();f.rendered('ALTUSDT',123);A.deepEqual(f.wire.slice(count),[T,ALT]);
  click(1);A.equal(f.focused,1);A.deepEqual(f.focusOptions,{preventScroll:true});key(2,' ');A.equal(f.focused,2);A.equal(f.focusOptions,null);
  A.equal(f.wire.length,count+2);console.log('PASS explicit new context and intact evidence restore candidate; no automatic traffic from marks');
  // AP detects one-field corruption of evidence against the R candidate
  // digest; still no raw bytes or authenticated receipt at the renderer.
  f.mutate=s=>s.readEvidence[1].sha256='0'.repeat(64);await e.Refresh.onclick();A.equal(f.state(),'bridge_fault');f.empty();
  A.notEqual(f.session.view.snapshot.readEvidence[1].sha256,'0'.repeat(64));A.deepEqual(f.wire.slice(count+2),[T,ALT]);
  console.log('PASS valid-shaped false evidence digest refused against candidate digest (not raw authentication)');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
