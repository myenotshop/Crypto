'use strict';
// AP independent post-ASK digest race: actual local T/V/W + controlled WebCrypto
// promises, VM DOM stub. No browser claim, no live market, no outside network.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',budget=650,now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=n=>JSON.stringify([101,106,100,108,102,110,103,999].map((c,i)=>[base-(7-i)*step,''+(c+n-1),''+(c+n+2),''+(c+n-2),''+(c+n),'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function poll(fn){for(let i=0;i<180;i++){if(fn())return;await sleep(10)}throw Error('poll timeout')}
async function rig(run){
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-z-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
 const text=buildPilot(html,{replyDeadlineMs:budget}),script=text.match(/<script>([\s\S]+)<\/script>/)[1];
 const py=cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname});A.equal(py.status,0);provisionReceipt(receipt);
 let hits=0,session,holdWire=false,wireRelease=null;const sockets=new Set(),errors=[];
 const server=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');if(!b.startsWith('GET /fixture HTTP/1.1')){errors.push('unexpected GET');s.destroy();return}const i=hits++;const response=http(i%2?data(20*(i>>1)):time);if(holdWire){holdWire=false;wireRelease=()=>s.end(response);return}s.end(response)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 try{
  session=new GraphSession({receipt,gate,port:server.address().port,html});
  const url='file:///isolated-synthetic.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
  const f={mode:null,modeDigest:null,digestHeld:null,received:0,session,hits:()=>hits,receipt,errors,wireHold:()=>{holdWire=true},wireHeld:()=>!!wireRelease,wireRelease:()=>wireRelease()};
  function model(){
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   const browserCrypto={randomUUID:()=>crypto.randomUUID(),subtle:{digest:async(alg,bytes)=>{
     const action=f.modeDigest;f.modeDigest=null;
     if(action==='reject')throw Error('fixture-digest-unavailable');
     if(action==='hold')await new Promise(release=>{f.digestHeld={release}});
     return crypto.subtle.digest(alg,bytes);
   }}};
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto:browserCrypto,performance,setTimeout,clearTimeout,window:{enotPilot:async m=>{
    const r=JSON.parse(JSON.stringify(await binding({frame,page},m)));if(m.op==='refresh'){
      f.received++;f.lastReply=r;const a=f.mode;f.mode=null;
      if(a==='hold'){await new Promise(resolve=>f.held={reply:r,resolve});return r}
      if(a==='reject')throw Error('fixture-rejected-after-readback');
    }return r
   }}},{timeout:2000});return el;
  }
  f.e=model();await poll(()=>!f.e.Refresh.disabled);A.equal(hits,0);
  f.state=()=>f.e.Status.dataset.state;f.empty=()=>{A.equal(f.e.Canvas.innerHTML,'');for(const a of ['Count','Meta','Wait','Note'])A.equal(f.e[a].textContent,'')};
  f.start=async()=>{f.mode='hold';let p=f.e.Refresh.onclick();await poll(()=>f.held);return {p,release:()=>f.held.resolve()}};
  f.bytes=()=>[receipt,path.join(gate,'gate.sqlite')].map(p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'));
  f.rec=()=>{let d=new DatabaseSync(receipt,{readOnly:true});try{return d.prepare('SELECT event,detail FROM receipts ORDER BY seq').all()}finally{d.close()}};
  await run(f);A.deepEqual(errors,[]);
 }finally{try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>server.close(r));fs.rmSync(dir,{recursive:true,force:true})}
}

(async()=>{
 await rig(async f=>{
  f.modeDigest='hold';const p=f.e.Refresh.onclick();await poll(()=>f.digestHeld);A.equal(f.state(),'loading');f.empty();A.equal(f.hits(),2);A.equal(f.rec().at(-1).event,'validated_candidate');
  const before=f.bytes(),r=f.rec();await p;A.equal(f.state(),'bridge_timeout');f.empty();A.equal(f.e.Refresh.disabled,false);
  f.digestHeld.release();await sleep(50);A.equal(f.state(),'bridge_timeout');f.empty();A.deepEqual(f.bytes(),before);A.deepEqual(f.rec(),r);A.equal(f.hits(),2);
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.ok(f.e.Canvas.innerHTML.includes('C 123'));A.equal(f.hits(),4);
  console.log('PASS digest beyond deadline timed out with no late paint/GET/R/T change; next explicit fresh pair succeeds');
 });
 await rig(async f=>{
  f.modeDigest='hold';const p=f.e.Refresh.onclick();await poll(()=>f.digestHeld);A.equal(f.state(),'loading');f.empty();const before=f.bytes(),r=f.rec();
  f.e.Symbol.value='ALTUSDT';await f.e.Symbol.onchange();A.equal(f.state(),'no_current_snapshot');f.empty();A.equal(f.e.Refresh.disabled,false);A.deepEqual(f.bytes(),before);
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.ok(f.e.Canvas.innerHTML.includes('C 123'));A.ok(f.e.Heading.textContent.startsWith('ALTUSDT.P'));
  const current=f.e.Canvas.innerHTML,after=f.bytes();f.digestHeld.release();await p;A.equal(f.state(),'current_synthetic');A.equal(f.e.Canvas.innerHTML,current);A.equal(f.e.Refresh.disabled,false);A.deepEqual(f.bytes(),after);A.equal(f.hits(),4);A.deepEqual(f.rec().slice(0,r.length),r);
  console.log('PASS stale SYN digest cannot overwrite newer explicit ALT snapshot or controls; no extra GET/R/T');
 });
 await rig(async f=>{
  f.modeDigest='hold';const p=f.e.Refresh.onclick();await poll(()=>f.digestHeld);const before=f.bytes();f.lastReply.view.snapshot.rows.at(-1)[4]=104;
  f.digestHeld.release();await p;A.equal(f.state(),'current_synthetic');A.ok(f.e.Canvas.innerHTML.includes('C 103'));A.equal(f.e.Canvas.innerHTML.includes('C 104'),false);A.equal(f.session.view.snapshot.rows.at(-1)[4],103);A.deepEqual(f.bytes(),before);A.equal(f.hits(),2);
  console.log('PASS detached serialized snapshot painted, never mutated bridge object after digest start');
  f.modeDigest='reject';await f.e.Refresh.onclick();A.equal(f.state(),'bridge_fault');f.empty();A.equal(f.e.Refresh.disabled,false);A.equal(f.hits(),4);A.equal(f.rec().at(-1).event,'validated_candidate');
  await f.e.Refresh.onclick();A.equal(f.state(),'current_synthetic');A.ok(f.e.Canvas.innerHTML.includes('C 143'));A.equal(f.hits(),6);
  console.log('PASS rejected WebCrypto fails closed without misclassifying durable host candidate; explicit next succeeds');
 });
})().catch(e=>{console.error(e);process.exitCode=1});
