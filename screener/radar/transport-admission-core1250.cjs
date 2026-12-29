'use strict';
// Independent synthetic contract test; no browser, no market, no network.
const A=require('node:assert/strict'),{createCore,initial,classify,createBrowser}=require('./transport-admission1250.js');
const tick=()=>new Promise(r=>setImmediate(r)), copy=x=>JSON.parse(JSON.stringify(x));
const resp=(status,ra=null,date=null)=>({status,type:'basic',headers:{get(k){return k.toLowerCase()==='retry-after'?ra:k.toLowerCase()==='date'?date:null}}});
let passed=0;
const ok=(label,condition)=>{A.ok(condition,label);passed++;console.log('PASS',label)};
const reject=async(p,reason)=>{try{await p;return false}catch(e){return e.issue==='broker'&&e.reason===reason}};
const def=()=>{let resolve,reject;const promise=new Promise((a,b)=>{resolve=a;reject=b});return {promise,resolve,reject}};
function world(){
 let record=initial('epoch-A',1798524000000),chain=Promise.resolve(),t=0,wall=1798524000000,active=0,max=0,writeHook=null,readHook=null,sent=[];
 const exclusive=(signal,fn)=>{const p=chain.then(async()=>{if(signal?.aborted)throw Object.assign(Error('cancel'),{issue:'broker',reason:'intent-cancelled'});return fn()});chain=p.catch(()=>{});return p};
 const create=({offset=0,monoOverride,timeout=7000}={})=>createCore({exclusive,read:async()=>{let r=record===undefined?undefined:copy(record);return readHook?readHook(r):r},
  write:async r=>{if(writeHook)await writeHook(r);record=copy(r)},mono:monoOverride||(()=>t+offset),wall:()=>wall,transportTimeoutMs:timeout});
 const send=(id,result=resp(200))=>async signal=>{A.equal(record.kind,'pending','confirmed pending before dispatch');sent.push({id,t});active++;max=Math.max(max,active);
  try{return await (typeof result==='function'?result(signal):result)}finally{active--}};
 return {create,send,sent,advance(ms){t+=ms;wall+=ms},shift(ms){wall+=ms},get state(){return record},set state(r){record=r},get max(){return max},
  failWrite:f=>writeHook=f,failRead:f=>readHook=f};
}
(async()=>{
 // Classification is deliberately more conservative than Q for local-only 5xx.
 const dates=['Tue, 29 Dec 2026 06:00:30 GMT','Tue, 29 Dec 2026 06:00:00 GMT'];
 for(const [status,ra,date,kind,ms] of [
  [200,null,null,'ready',0],[400,null,null,'ready',0],[418,'2',null,'hold',120000],[429,'900',null,'hold',900000],
  [503,'2',null,'hold',20000],[503,'30',null,'hold',30000],[503,'0',null,'hold',20000],[503,null,null,'hold',20000],
  [500,null,null,'hold',20000],[599,null,null,'hold',20000],[503,' 60\t',null,'hold',60000],
  [503,dates[0],dates[1],'hold',30000],[503,dates[0],null,'unknown',0],[503,'1.5',null,'unknown',0],
  [429,null,null,'unknown',0],[418,'',null,'unknown',0],[503,'99999999999999999999',null,'unknown',0],
  [503,'\u00a030',null,'unknown',0],[401,null,null,'unknown',0],[403,null,null,'unknown',0],[451,null,null,'unknown',0],
  [0,null,null,'unknown',0],[503,'Mon, 29 Dec 2026 06:00:30 GMT',dates[1],'unknown',0]]){
   const x=classify(resp(status,ra,date));ok('HTTP '+status+' '+String(ra)+' '+String(date),x.kind===kind&&x.durationMs===ms)
 }
 {
  const w=world(),a=w.create(),b=w.create(),d=def();
  const one=a.run({send:w.send('A',d.promise)});await tick();
  const two=b.run({send:w.send('B')});await tick();
  ok('one pending headers, other not sent',w.sent.length===1&&w.state.kind==='pending');
  d.resolve(resp(503,'2'));await one;
  ok('peer serialized behind known refusal',await reject(two,'hold')&&w.sent.length===1&&w.state.kind==='hold');
  w.advance(19999);ok('no early through 19999ms',await reject(a.run({send:w.send('early')}),'hold'));
  w.advance(1);ok('owner exactly after monotonic 20s', (await a.run({send:w.send('A2')})).status===200);
  ok('other doc sees rematerialized ready', (await b.run({send:w.send('B2')})).status===200&&w.max===1&&w.sent.length===3)
 }
 for(const shift of [-3600000,3600000,864000000]){
  const w=world(),a=w.create();await a.run({send:w.send('A',resp(429,'130'))});w.advance(1000);w.shift(shift);
  const b=w.create({offset:900});ok('new doc, wall shift '+shift+' no early',await reject(b.run({send:w.send('B')}),'hold')&&w.sent.length===1);
  w.advance(129999);ok('new observer before full duration '+shift,await reject(b.run({send:w.send('B2')}),'hold')&&w.sent.length===1);
  w.advance(1);ok('new observer full monotonic duration '+shift,(await b.run({send:w.send('after')})).status===200)
 }
 {
  const w=world(),a=w.create();await a.run({send:w.send('A',resp(503,'30'))});w.advance(100000);
  const b=w.create();ok('restart after apparent wall expiry still conservative',await reject(b.run({send:w.send('B')}),'hold'));
  w.advance(30000);ok('known restart hold eventually opens',(await b.run({send:w.send('after')})).status===200)
 }
 {
  const w=world();w.state={...w.state,seq:1,kind:'pending',reason:'before-dispatch'};
  const b=w.create();ok('lost owner converts pending to sticky unknown',await reject(b.run({send:w.send('B')}),'unknown-outcome:lost-owner-pending')&&w.state.kind==='unknown');
  w.advance(1000000);w.shift(864000000);const c=w.create();
  ok('not the ACK arbitrary 5s, no auto after restart',await reject(c.run({send:w.send('C')}),'unknown-outcome:lost-owner-pending')&&w.sent.length===0)
 }
 {
  const w=world(),a=w.create();await a.run({send:w.send('A',resp(451))});w.advance(120000);const b=w.create();
  ok('451 sticky no retry',await reject(b.run({send:w.send('B')}),'unknown-outcome:http-451')&&w.sent.length===1)
 }
 {
  const w=world(),a=w.create({timeout:15}),b=w.create(),d=def();let aborted=false;
  const p=a.run({send:w.send('A',signal=>{signal.addEventListener('abort',()=>aborted=true);return d.promise})});const q=b.run({send:w.send('B')});
  ok('hung headers timeout persisted unknown',await reject(p,'unknown-outcome:headers-timeout')&&aborted&&w.state.kind==='unknown');
  ok('queued other client cannot follow timeout',await reject(q,'unknown-outcome:headers-timeout')&&w.sent.length===1);
  d.resolve(resp(200));await tick();ok('late success cannot clear unknown',w.state.kind==='unknown')
 }
 {
  const w=world(),a=w.create(),b=w.create(),c=new AbortController(),d=def();
  const p=a.run({send:w.send('A',d.promise)});await tick();const q=b.run({signal:c.signal,send:w.send('B')});c.abort();d.resolve(resp(200));await p;
  ok('cancelled queued intent never dispatches',await reject(q,'intent-cancelled')&&w.sent.length===1);
  ok('cancelled queue did not poison ready',(await b.run({send:w.send('C')})).status===200)
 }
 {
  const w=world(),a=w.create(),c=new AbortController();
  w.failWrite(r=>{if(r.kind==='pending')c.abort()});
  ok('cancel after pending write before transport',await reject(a.run({signal:c.signal,send:w.send('A')}),'intent-cancelled')&&w.sent.length===0&&w.state.kind==='ready')
 }
 {
  const w=world(),a=w.create(),b=w.create(),c=new AbortController(),d=def();
  const p=a.run({signal:c.signal,send:w.send('A',d.promise)});await tick();c.abort();const q=b.run({send:w.send('B')});d.resolve(resp(503,'60'));await p;
  ok('cancel after dispatch retains actual refusal',await reject(q,'hold')&&w.state.durationMs===60000&&w.sent.length===1)
 }
 {
  const w=world(),a=w.create();w.failWrite(r=>{if(r.kind==='pending')throw Error('quota')});
  ok('pending write failure blocks before dispatch',await reject(a.run({send:w.send('A')}),'storage-write-or-readback')&&w.sent.length===0);
  w.failWrite(null);ok('local storage fault sticky',await reject(a.run({send:w.send('A2')}),'storage-write-or-readback'))
 }
 {
  const w=world(),a=w.create();w.failWrite(r=>{if(r.kind==='hold')throw Error('failure')});
  ok('outcome write failure leaves pending',await reject(a.run({send:w.send('A',resp(503,'90'))}),'storage-write-or-readback')&&w.state.kind==='pending');
  w.failWrite(null);const b=w.create();ok('next owner cannot forget missing outcome',await reject(b.run({send:w.send('B')}),'unknown-outcome:lost-owner-pending')&&w.sent.length===1)
 }
 {
  const w=world(),a=w.create();w.failRead(r=>r.kind==='pending'?{...r,reason:'tampered'}:r);
  ok('pending readback mismatch blocks dispatch',await reject(a.run({send:w.send('A')}),'storage-write-or-readback')&&w.sent.length===0)
 }
 for(const data of [undefined,null,{v:1},{...initial('e',1000),durationMs:5},{...initial('e',1000),kind:'hold',durationMs:NaN},{...initial('e',1000),seq:-1}]){
  const w=world();w.state=data;const a=w.create();
  ok('corrupt/missing state '+JSON.stringify(data),await reject(a.run({send:w.send('A')}),'state-missing-or-corrupt')&&w.sent.length===0)
 }
 {
  const w=world(),a=w.create(),old=copy(w.state);await a.run({send:w.send('A')});w.state=old;
  ok('live document detects sequence rollback',await reject(a.run({send:w.send('B')}),'state-rollback-or-replacement')&&w.sent.length===1)
 }
 {
  const w=world(),a=w.create();await a.run({send:w.send('A')});w.state=initial('another-epoch',1000);
  ok('live document detects DB replacement',await reject(a.run({send:w.send('B')}),'state-rollback-or-replacement')&&w.sent.length===1)
 }
 {
  const w=world();let m=10;const a=w.create({monoOverride:()=>m});await a.run({send:w.send('A',resp(503,'30'))});m=5;
  ok('backward monotonic fails closed',await reject(a.run({send:w.send('B')}),'clock-invalid')&&w.sent.length===1)
 }
 {
  const w=world(),a=w.create(),b=w.create();const results=await Promise.all(Array.from({length:80},(_,i)=>(i%2?a:b).run({send:w.send(i)})));
  ok('normal 80 requests admitted without overlap',results.every(r=>r.status===200)&&w.sent.length===80&&w.max===1&&w.state.kind==='ready')
 }
 try{createBrowser({locks:null,idb:null});ok('unsupported APIs reject',false)}catch(e){ok('unsupported APIs reject',e.reason==='shared-primitives-unavailable')}
 console.log('transport-admission S '+passed+'/'+passed);
})().catch(e=>{console.error(e);process.exitCode=1});
