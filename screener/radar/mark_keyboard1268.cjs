'use strict';
// AA1 keyboard mark regression: actual local T/V/W + controlled bridge
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=450,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-aa-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=buildPilot(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let hits=0,session,holdWire=false,wireRelease=null,wireResponses=[];const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');if(!b.startsWith('GET /fixture HTTP/1.1')){errors.push('unexpected GET');s.destroy();return}const i=hits++;const response=http(wireResponses.length?wireResponses.shift():(i%2?data(20*(i>>1)):time));if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={mode:null,held:null,session,binding,source:{frame,page},requests:[],responses:xs=>{wireResponses=xs},hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   el.Canvas.querySelector=selector=>{const m=selector.match(/^\[data-mark="(\d+)"\]$/);if(!m||!el.Canvas.innerHTML.includes('data-mark="'+m[1]+'"'))return null;return {focus(){f.focused=Number(m[1])}}};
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
  f.rendered=(symbol,close)=>{A.equal(f.state(),'current_synthetic');A.ok(f.e.Heading.textContent.startsWith(symbol+'.P'));A.ok(f.e.Canvas.innerHTML.includes('C '+close));A.equal(f.rec().at(-1).symbol,symbol);A.equal(f.rec().at(-1).event,'validated_candidate')};
  await run(f);A.deepEqual(errors,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}


(async()=>{
 await rig(async f=>{
  await f.e.Refresh.onclick();f.rendered('SYNUSDT',103);
  const e=f.e, initial=e.Note.textContent,before=f.rec(),bridge=f.requests.length;
  A.ok(initial.includes('Метка доступна с 2026-12-29 08:06 UTC'));
  const key=(k,index,repeat=false)=>{let prevented=0;const target={closest:()=>index===null?null:{dataset:{mark:String(index)}}};
   e.Canvas.onkeydown?.({key:k,repeat,target,preventDefault(){prevented++}});return prevented};
  if(mode==='old'){A.equal(key('Enter',0),0);A.equal(e.Note.textContent,initial);console.log('REPRO AA: role=button/tabindex marks respond only to click, Enter/Space does nothing');return}
  A.equal(key('Enter',0),1);A.ok(e.Note.textContent.includes('Метка доступна с 2026-12-29 08:02 UTC'));A.equal(f.focused,0);
  A.equal(key(' ',1),1);A.ok(e.Note.textContent.startsWith('L ·'));A.ok(e.Note.textContent.includes('Метка доступна с 2026-12-29 08:03 UTC'));A.equal(f.focused,1);
  const saved=e.Note.textContent;A.equal(key('ArrowDown',2),0);A.equal(key('Enter','NaN'),0);A.equal(key(' ',999),0);A.equal(key('Enter',null),0);A.equal(e.Note.textContent,saved);
  A.equal(key(' ',0,true),1);A.equal(e.Note.textContent,saved);
  e.Layer.checked=false;e.Layer.onchange();A.equal(key('Enter',0),0);A.ok(!e.Canvas.innerHTML.includes('data-mark='));
  e.Layer.checked=true;e.Layer.onchange();A.equal(key('Enter',0),1);A.equal(f.focused,0);
  A.deepEqual(f.rec(),before);A.equal(f.hits(),2);A.equal(f.requests.length,bridge);
  console.log('PASS keyboard Enter/Space selects actual visible mark; confirmation times accurate, focus restored on new SVG, repeat guarded, hidden/invalid ignored, 0 bridge/GET/receipt');
  await f.select(null);f.empty();A.equal(key('Enter',0),0);A.equal(f.hits(),2);console.log('PASS context switch empties old mark; keyboard cannot resurrect it');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
