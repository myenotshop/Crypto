'use strict';
// AG closed-M1 consumption boundary: actual isolated T/V/W + controlled bridge
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=3000,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run, {build=buildPilot,bind=bindPilot,intercept=null}={}){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-ab-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=build(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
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
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bind(session,url);
  const f={mode:null,held:null,session,binding,source:{frame,page},requests:[],wire,mislabel:()=>{mislabel=true},denyTime:()=>{denyTime=true},gate,hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   // Model actual node replacement: old focused SVG node disappears.
   let canvas='';f.focused=null;f.draws=0;
   Object.defineProperty(el.Canvas,'innerHTML',{get(){return canvas},set(v){canvas=v;f.focused=null;f.draws++}});
   el.Canvas.querySelector=selector=>{const m=selector.match(/^\[data-mark="(\d+)"\]$/);if(!m||!canvas.includes('data-mark="'+m[1]+'"'))return null;return {focus(opts){f.focused=Number(m[1]);f.focusOptions=opts===undefined?null:JSON.parse(JSON.stringify(opts))}}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
    if(intercept)return intercept(f,m,()=>binding({frame,page},m));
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
const sha=s=>crypto.createHash('sha256').update(JSON.stringify(s)).digest('hex');
module.exports={rig,poll,T,S,ALT,sha};
if(require.main===module)(async()=>{
 await rig(async f=>{
  const e=f.e;await e.Refresh.onclick();f.rendered('SYNUSDT',103);
  const faults=[
    ['append open aligned candle',s=>s.rows.push([base,998,1001,997,999])],
    ['truncate latest closed candle',s=>s.rows.pop()],
    ['serverTime missing',s=>delete s.serverTime],
    ['serverTime string',s=>s.serverTime=String(now)],
    ['serverTime earlier than last candle close',s=>s.serverTime=base-1],
    ['serverTime two minutes after final open',s=>s.serverTime=base+step],
    ['missing attempt',s=>delete s.attempt],
    ['arbitrary attempt',s=>s.attempt='not-an-attempt'],
    ['extra row field',s=>s.rows[0].push(999)],
    ['four closed rows',s=>s.rows=s.rows.slice(-4)],
    ['151 closed rows',s=>s.rows=Array.from({length:151},(_,i)=>[base-(151-i)*step,100,102,99,101])]
  ];
  for(const [name,mutate] of faults){
    let hits=f.wire.length,bridge=f.requests.length,r=f.rec();
    f.mutate=mutate;await e.Refresh.onclick();
    A.deepEqual(f.wire.slice(hits),[T,S]);A.equal(f.requests.length,bridge+1);
    A.equal(f.session.view.state,'current_synthetic');const v=f.session.view.snapshot;
    A.equal(v.rows.length,7);A.equal(v.serverTime,now);A.equal(v.rows.at(-1)[0]+step,base);
    const after=f.rec();A.deepEqual(after.slice(0,r.length),r);A.equal(after.length,r.length+6);A.equal(after.at(-1).event,'validated_candidate');A.equal(after.at(-1).detail,sha(v));
    if(mode==='old'){
      A.equal(f.state(),'current_synthetic');A.ok(e.Canvas.innerHTML.includes('<svg'));
      if(name==='append open aligned candle')A.ok(e.Canvas.innerHTML.includes('C 999'));
      console.log('REPRO AF accepted',name,'as current_synthetic');
    }else{
      A.equal(f.state(),'bridge_fault');f.empty();A.equal(e.Refresh.disabled,false);
      A.equal(e.Ack.disabled,true);console.log('PASS refuses',name,'host still candidate');
    }
  }
  let hits=f.wire.length;await f.choose('ALTUSDT');f.empty();A.equal(f.wire.length,hits);
  await e.Refresh.onclick();f.rendered('ALTUSDT',123);A.deepEqual(f.wire.slice(hits),[T,ALT]);
  console.log('PASS explicit intact ALT snapshot restores; no automatic GET');
  if(mode!=='old'){
    // Exactly at and one millisecond before the next close are valid.
    for(const t of [base,base+step-1]){
      const k=f.wire.length;f.mutate=s=>s.serverTime=t;await e.Refresh.onclick();
      f.rendered('ALTUSDT',123);A.deepEqual(f.wire.slice(k),[T,ALT]);
    }
    console.log('PASS latest closed M1 accepts exact close and 1 ms before next close');
    // Boundary: matching plausible clock and prices with altered values are
    // not authenticated by envelope validation.
    f.mutate=s=>{s.rows.at(-1)[4]+=1};await e.Refresh.onclick();
    f.rendered('ALTUSDT',124);A.equal(f.session.view.snapshot.rows.at(-1)[4],123);
    console.log('BOUNDARY plausible OHLC substitution still paints, not authentication');
  }
 });
})().catch(e=>{console.error(e);process.exitCode=1});
