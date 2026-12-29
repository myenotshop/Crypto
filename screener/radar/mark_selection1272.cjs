'use strict';
// AC mark selection: actual isolated T/V/W + controlled bridge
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
   el.Canvas.querySelector=selector=>{const m=selector.match(/^\[data-mark="(\d+)"\]$/);if(!m||!canvas.includes('data-mark="'+m[1]+'"'))return null;return {focus(){f.focused=Number(m[1])}}};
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
  await f.e.Refresh.onclick();f.rendered('SYNUSDT',103);
  const e=f.e,baseline=f.rec(),bridge=f.requests.length;
  const groups=()=>Array.from(e.Canvas.innerHTML.matchAll(/<g data-mark="(\d+)"[^>]*>/g),m=>({i:Number(m[1]),pressed:m[0].match(/aria-pressed="(true|false)"/)?.[1],label:m[0].match(/aria-label="([^"]+)"/)?.[1]}));
  const press=(i,n)=>{const g=groups();A.equal(g.length,n);A.equal(g.filter(x=>x.pressed==='true').length,1);A.equal(g.filter(x=>x.pressed==='false').length,n-1);A.equal(g.find(x=>x.pressed==='true').i,i);A.ok(g.every(x=>x.label));};
  const target=i=>({closest:()=>i===null?null:{dataset:{mark:String(i)}}});
  const click=i=>e.Canvas.onclick({target:target(i)});
  const key=(i,k,repeat=false)=>{let prevented=0;e.Canvas.onkeydown({key:k,repeat,target:target(i),preventDefault(){prevented++}});return prevented};
  A.equal(groups().length,5);const start=e.Note.textContent;A.ok(start.includes('08:06 UTC'));
  if(mode==='old'){
    A.ok(groups().every(x=>x.pressed===undefined));f.focused=1;click(1);
    A.ok(e.Note.textContent.includes('08:03 UTC'));A.equal(f.focused,null);
    A.deepEqual(f.rec(),baseline);A.deepEqual(f.wire,[T,S]);A.equal(f.requests.length,bridge);
    console.log('REPRO AB1: click mark1 updates explanation but replaced node loses focus; all five buttons omit aria-pressed');return;
  }
  press(4,5);f.focused=1;let draws=f.draws;click(1);
  A.equal(f.draws,draws+1);A.equal(f.focused,1);press(1,5);A.ok(e.Note.textContent.startsWith('L ·'));A.ok(e.Note.textContent.includes('08:03 UTC'));
  A.equal(key(2,'Enter'),1);A.equal(f.focused,2);press(2,5);A.ok(e.Note.textContent.includes('08:04 UTC'));
  A.equal(key(3,' '),1);A.equal(f.focused,3);press(3,5);
  A.equal(key(0,' ',true),1);press(3,5);A.equal(f.focused,3);
  A.equal(key(1,'ArrowDown'),0);click(999);click(null);press(3,5);A.equal(f.focused,3);
  console.log('PASS one programmatic pressed mark; click and keyboard select, focus restored on replacement; repeat/invalid ignored');
  e.Mode.value='low';e.Mode.onchange();A.equal(groups().length,2);click(0);press(0,2);A.equal(f.focused,0);A.ok(e.Note.textContent.startsWith('L ·'));
  e.Width.value='3';e.Width.onchange();A.equal(groups().length,0);A.equal(key(0,'Enter'),0);click(0);A.equal(groups().length,0);
  e.Width.value='1';e.Mode.value='all';e.Mode.onchange();e.Layer.checked=false;e.Layer.onchange();A.equal(groups().length,0);click(0);A.equal(key(0,'Enter'),0);A.equal(e.Note.textContent,'Разметка скрыта. Расчёт сохранён.');
  e.Layer.checked=true;e.Layer.onchange();click(0);press(0,5);A.equal(f.focused,0);
  A.deepEqual(f.rec(),baseline);A.deepEqual(f.wire,[T,S]);A.equal(f.requests.length,bridge);
  console.log('PASS filter changes indices, no mark at width3/hidden; local actions add zero bridge/actual GET/receipt');
  await f.choose('ALTUSDT');f.empty();click(0);A.equal(key(0,'Enter'),0);A.equal(groups().length,0);
  A.deepEqual(f.wire,[T,S]);await e.Refresh.onclick();f.rendered('ALTUSDT',123);press(4,5);A.ok(e.Note.textContent.includes('132'));A.deepEqual(f.wire,[T,S,T,ALT]);
  console.log('PASS switch clears selection; explicit ALT refresh has fresh latest pressed mark with actual ALT target');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
