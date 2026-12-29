'use strict';
// AB optional wire route: actual isolated T/V/W + controlled bridge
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
  if(mode==='old'?line!=='GET /fixture HTTP/1.1':!expected.has(line)){errors.push(line);s.destroy();return}
  const i=hits++;
  const response=denyTime&&line.includes('/fixture/time')?'HTTP/1.1 429 Fixture\r\nContent-Length: 0\r\nConnection: close\r\n\r\n':http(mode==='old'?(i%2?data(20*(i>>1)):time):line.includes('/fixture/time')?time:mislabel?data(0):line.includes('symbol=ALTUSDT')?data(20):data(0));if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html,boundRoute:mode!=='old'});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={mode:null,held:null,session,binding,source:{frame,page},requests:[],wire,mislabel:()=>{mislabel=true},denyTime:()=>{denyTime=true},gate,hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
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
  f.choose=async sym=>{f.e.Symbol.value=sym;await f.e.Symbol.onchange()};
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{sockets.forEach(s=>s.destroy());if(session){for(let i=0;i<350;i++){try{session.close();break}catch(e){if(e.message!=='graph-busy'||i===349)throw e;await sleep(15)}}}await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}


const T='GET /fixture/time HTTP/1.1',S='GET /fixture/klines?symbol=SYNUSDT&interval=1m&limit=151 HTTP/1.1',ALT='GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1';
(async()=>{
 await rig(async f=>{
  await f.e.Refresh.onclick();f.rendered('SYNUSDT',103);A.equal(f.hits(),2);
  await f.select('reject-before');A.equal(f.state(),'bridge_fault');f.empty();A.equal(f.hits(),2);
  await f.e.Refresh.onclick();f.rendered('ALTUSDT',123);A.equal(f.hits(),4);
  await f.choose('SYNUSDT');A.equal(f.state(),'no_current_snapshot');A.equal(f.hits(),4);
  await f.e.Refresh.onclick();
  if(mode==='old'){f.rendered('SYNUSDT',143);A.deepEqual(f.wire,Array(6).fill('GET /fixture HTTP/1.1'));console.log('REPRO AA1: all six HTTP targets identical; SYN->ALT->SYN closes 103,123,143 from ordinal fixture, not target');return}
  f.rendered('SYNUSDT',103);A.deepEqual(f.wire,[T,S,T,ALT,T,S]);
  A.deepEqual(f.rec().filter(r=>r.event==='started').map(r=>r.symbol),['SYNUSDT','ALTUSDT','SYNUSDT']);
  A.equal(f.rec().filter(r=>r.event==='validated_candidate').length,3);
  console.log('PASS actual request lines: SYN→lost ALT select→explicit ALT→SYN; time global, exact symbol M1 limit151, fixture serves by target, C103/123/103, receipt matches, no auto GET');
 });
 if(mode==='old')return;
 await rig(async f=>{
  f.wireHold();const p=f.e.Refresh.onclick();await poll(f.wireHeld);A.deepEqual(f.wire,[T]);
  await f.select('reject-before');await f.e.Refresh.onclick();A.equal(f.state(),'busy_current');A.deepEqual(f.wire,[T]);f.empty();
  f.wireRelease();await p;await poll(()=>f.rec().at(-1).event==='superseded');A.deepEqual(f.wire,[T]);
  await f.e.Refresh.onclick();f.rendered('ALTUSDT',123);A.deepEqual(f.wire,[T,T,ALT]);
  console.log('PASS held old time read, lost select, busy explicit rebind +0; old no klines, next explicit only ALT target');
 });
 await rig(async f=>{
  const rec=f.rec();for(const sym of ['BTCUSDT','SYNUSDT?x=1','synusdt','ALTUSDT\r\nX: y'])A.throws(()=>f.session.setContext(2,sym),/invalid-(bound-fixture-)?context/);
  A.deepEqual(f.rec(),rec);A.deepEqual(f.wire,[]);
  await f.e.Refresh.onclick();f.rendered('SYNUSDT',103);A.deepEqual(f.wire,[T,S]);
  console.log('PASS unsupported/injection context denied before wire/receipt; valid prior context unaffected');
 });
 await rig(async f=>{
  await f.choose('ALTUSDT');f.mislabel();await f.e.Refresh.onclick();f.rendered('ALTUSDT',103);A.deepEqual(f.wire,[T,ALT]);
  console.log('BOUNDARY valid but wrong-symbol candles served for correct ALT target still accepted: route proof is not payload authentication');
 });
 await rig(async f=>{
  f.denyTime();await f.e.Refresh.onclick();A.equal(f.state(),'failed_unknown_delivery');f.empty();A.deepEqual(f.wire,[T]);
  const gateState=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; print(T.Authority(sys.argv[1]).inspect().kind)',f.gate],{cwd:__dirname,encoding:'utf8'});
  A.equal(gateState.status,0,gateState.stderr);A.equal(gateState.stdout.trim(),'unknown');
  await f.choose('ALTUSDT');await f.e.Refresh.onclick();f.empty();A.equal(f.state(),'failed_unknown_delivery');A.deepEqual(f.wire,[T]);
  A.equal(f.rec().filter(r=>r.event==='validated_candidate').length,0);
  console.log('PASS actual route 429 without Retry-After: one time GET then T unknown; changing symbol and explicit refresh cannot bypass gate, no klines/candidate');
 });
 const py=cp.spawnSync('python3',['-B','-c',String.raw`
import tempfile, pathlib
import loopback_body1258 as V, transport_authority1254 as T
with tempfile.TemporaryDirectory() as d:
 gate=pathlib.Path(d)/"gate"; T.provision_synthetic(gate); a=T.Authority(gate)
 for i in (V.Intent(1,"BTCUSDT","1m","time"),V.Intent(1,"BTCUSDT","1m","klines")):
  try: V.acquire_fixture(a,i,1,bound_route=True)
  except ValueError as e: assert str(e)=="unsupported-bound-fixture-intent"
  else: raise AssertionError("unsupported accepted")
 assert V._bound_request(V.Intent(1,"ALTUSDT","1m","klines"))==b"GET /fixture/klines?symbol=ALTUSDT&interval=1m&limit=151 HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
`],{cwd:__dirname,encoding:'utf8'});A.equal(py.status,0,py.stderr); console.log('PASS Python route boundary refuses nonwhitelist before transport even if called directly');
})().catch(e=>{console.error(e);process.exitCode=1});
