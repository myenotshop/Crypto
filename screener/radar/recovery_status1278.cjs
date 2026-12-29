'use strict';
// AF recovery presentation test. Own temporary loopback, own Node process;
// never a real market, power-loss, or native browser assertion.
const A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path'),net=require('node:net'),cp=require('node:child_process'),vm=require('node:vm'),crypto=require('node:crypto'),{performance}=require('node:perf_hooks'),{DatabaseSync}=require('node:sqlite');
const {GraphSession,provisionReceipt}=require('./graph_session1262.cjs'),{buildPilot}=require('./browser_pilot1264.cjs'),{bindPilot}=require('./browser_host1264.cjs');
const html=path.resolve(process.argv[2]),mode=process.argv[3]||'fixed',now=1798531590000,step=60000,base=Math.floor(now/step)*step;
const time=JSON.stringify({serverTime:now}),data=JSON.stringify(Array.from({length:8},(_,i)=>[base-(7-i)*step,''+([101,106,100,108,102,110,103,999][i]-1),''+([101,106,100,108,102,110,103,999][i]+2),''+([101,106,100,108,102,110,103,999][i]-2),''+[101,106,100,108,102,110,103,999][i],'1',base-(7-i)*step+step-1]));
const http=d=>'HTTP/1.1 200 Fixture\r\nContent-Type: application/json\r\nContent-Length: '+Buffer.byteLength(d)+'\r\nConnection: close\r\n\r\n'+d;
const sleep=ms=>new Promise(r=>setTimeout(r,ms)),sha=b=>crypto.createHash('sha256').update(b).digest('hex');
async function poll(fn){for(let i=0;i<400;i++){if(fn())return;await sleep(15)}throw Error('poll timeout')}
function sql(file,q){const d=new DatabaseSync(file,{readOnly:true});try{d.exec('PRAGMA busy_timeout=1000');return d.prepare(q).all()}finally{d.close()}}
if(mode==='child'){
 const [receipt,gate,port]=process.argv.slice(4),s=new GraphSession({receipt,gate,port:Number(port),html,boundRoute:true});
 s.setContext(1,'SYNUSDT');s.refresh().then(()=>{s.close();process.exit(0)},()=>{s.close();process.exit(1)});
}else(async()=>{
 for(const known of [false,true]){
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-af-')),receipt=path.join(dir,'receipt.sqlite'),gate=path.join(dir,'gate');
  A.equal(cp.spawnSync('python3',['-B','-c','import sys; import transport_authority1254 as T; T.provision_synthetic(sys.argv[1])',gate],{cwd:__dirname}).status,0);provisionReceipt(receipt);
  const rec=()=>sql(receipt,'SELECT event,detail FROM receipts ORDER BY seq'),T=()=>sql(path.join(gate,'gate.sqlite'),'SELECT * FROM events ORDER BY seq');
  let hits=0,held,child,session;const sockets=new Set(),wire=[],errors=[];
  const srv=net.createServer(s=>{sockets.add(s);s.on('close',()=>sockets.delete(s));s.on('error',()=>{});let b='';s.on('data',x=>{b+=x;if(!b.includes('\r\n\r\n'))return;s.removeAllListeners('data');let line=b.split('\r\n')[0];wire.push(line);hits++;
   if(line==='GET /fixture/time HTTP/1.1'){s.end(http(time));return}
   if(!/^GET \/fixture\/klines\?symbol=(SYNUSDT|ALTUSDT)&interval=1m&limit=151 HTTP\/1\.1$/.test(line)){errors.push(line);s.destroy();return}
   if(hits===2){held=s;return}s.end(http(data));
  })});
  await new Promise(r=>srv.listen(0,'127.0.0.1',r));const opts={receipt,gate,port:srv.address().port,html,boundRoute:true};
  try{
   child=cp.spawn(process.execPath,[__filename,html,'child',receipt,gate,String(opts.port)],{stdio:'ignore'});
   const exited=new Promise(r=>child.once('exit',(code,signal)=>r({code,signal})));
   await poll(()=>!!held);A.equal(hits,2);const prior=rec();A.deepEqual(prior.map(r=>r.event),['started','read_intent','read_delivered','read_intent']);A.deepEqual(JSON.parse(prior[2].detail),{endpoint:'time',sha256:sha(time),bytes:Buffer.byteLength(time),source:'synthetic_loopback',routeMode:'bound_fixture'});A.equal(T().at(-1).kind,'pending');
   if(known){A.equal(child.kill('SIGSTOP'),true);held.end(http(data));await poll(()=>T().at(-1).kind==='ready');A.deepEqual(rec(),prior)}
   A.equal(child.kill('SIGKILL'),true);A.deepEqual(await exited,{code:null,signal:'SIGKILL'});A.deepEqual(rec(),prior);
   if(!known)await poll(()=>T().at(-1).kind==='unknown');
   A.equal(T().at(-1).kind,known?'ready':'unknown');let gateBefore=T();
   session=new GraphSession(opts);
   const text=buildPilot(html,{replyDeadlineMs:3000}),script=text.match(/<script>([\s\S]+)<\/script>/)[1],url='file:///isolated-recovery.html',frame={url:()=>url},page={mainFrame:()=>frame},binding=bindPilot(session,url);
   const el={};for(const m of text.matchAll(/id="sw(\w+)"/g))el[m[1]]={textContent:'',innerHTML:'',dataset:{},children:[],replaceChildren(){this.innerHTML=''}};
   Object.assign(el.Symbol,{value:'SYNUSDT'});Object.assign(el.Width,{value:'1'});Object.assign(el.Mode,{value:'all'});Object.assign(el.Layer,{checked:true});
   vm.runInNewContext(script,{document:{getElementById:()=>({querySelector:s=>el[s.slice(3)]})},crypto,performance,setTimeout,clearTimeout,window:{enotPilot:m=>binding({frame,page},m)}},{timeout:2000});
   await poll(()=>mode==='old'?!el.Refresh.disabled:el.Status.dataset.state==='historical_delivery_unresolved');const state=()=>el.Status.dataset.state;
   A.equal(hits,2);A.deepEqual(rec(),prior);A.deepEqual(T(),gateBefore);A.equal(el.Canvas.innerHTML,'');
   if(mode==='old'){
    A.equal(state(),'no_current_snapshot');A.equal(el.Ack.disabled,true);
    console.log('REPRO AE',known?'settled':'unknown','after actual child SIGKILL: first open hides incomplete history until Refresh; zero GET');
    await el.Refresh.onclick();
   }else{
    A.equal(state(),'historical_delivery_unresolved');A.equal(el.Ack.disabled,false);A.equal(el.Refresh.disabled,true);A.match(el.Status.textContent,/SYNUSDT/);
    el.Symbol.value='ALTUSDT';await el.Symbol.onchange();A.equal(state(),'historical_delivery_unresolved');A.equal(el.Ack.disabled,false);A.equal(el.Refresh.disabled,true);A.match(el.Status.textContent,/SYNUSDT/);
    A.deepEqual(rec(),prior);A.deepEqual(T(),gateBefore);A.equal(hits,2);A.equal(el.Canvas.innerHTML,'');
   }
   A.equal(state(),'historical_delivery_unresolved');await el.Ack.onclick();A.equal(state(),'no_current_snapshot');A.equal(el.Ack.disabled,true);A.equal(hits,2);A.deepEqual(T(),gateBefore);A.deepEqual(rec().slice(0,4),prior);A.deepEqual({...rec().at(-1)},{event:'unresolved_on_restart',detail:'delivery_unknown_not_no_get'});
   if(mode!=='old')A.match(el.Status.textContent,/не разрешает.*запрос/i);
   await el.Refresh.onclick();
   A.deepEqual(rec().slice(0,4),prior);A.deepEqual(errors,[]);
   if(known){A.equal(state(),'current_synthetic');A.equal(hits,4);A.ok(el.Canvas.innerHTML.includes('C 103'));A.equal(rec().at(-1).event,'validated_candidate')}
   else{A.equal(state(),mode==='old'?'failed_unknown_delivery':'failed_not_dispatched');A.equal(hits,2);A.deepEqual(T(),gateBefore);A.equal(el.Canvas.innerHTML,'');if(mode!=='old')A.match(el.Status.textContent,/последний GET не отправлен/i)}
   if(mode!=='old')console.log('PASS',known?'settled T: explicit refresh +2 GET':'unknown T: explicit refresh +0 GET', 'open/select show history without GET; ack exact row, unchanged T, no old snapshot');
  }finally{if(child?.exitCode===null&&child?.signalCode===null)child.kill('SIGKILL');try{session?.close()}catch{};sockets.forEach(s=>s.destroy());await new Promise(r=>srv.close(r));fs.rmSync(dir,{recursive:true,force:true})}
 }
})().catch(e=>{console.error(e);process.exitCode=1});
