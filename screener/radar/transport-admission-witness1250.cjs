'use strict';
// Synthetic native-shaped storage/lock fault model. Never skips actual native QA.
const A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const api=require('./transport-admission1250.js'),R=require('./transport-admission1245.js');
const tick=()=>new Promise(r=>setImmediate(r)),copy=v=>v===undefined?undefined:JSON.parse(JSON.stringify(v));
const response=(status=200,ra=null,type='cors',date=null)=>({status,type,headers:{get:k=>k.toLowerCase()==='retry-after'?ra:k.toLowerCase()==='date'?date:null},body:{async cancel(){}}});
const wait=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
function locks(){
 let active=false,queue=[];
 function pump(){
  if(active)return;const j=queue.shift();if(!j)return;
  j.signal?.removeEventListener('abort',j.abort);
  if(j.signal?.aborted){j.reject(Error('aborted'));pump();return}
  active=true;Promise.resolve().then(()=>j.cb({name:j.name})).then(j.resolve,j.reject).finally(()=>{active=false;pump()});
 }
 return {request(name,{signal}={},cb){return new Promise((resolve,reject)=>{
  const j={name,signal,cb,resolve,reject,abort:()=>{const i=queue.indexOf(j);if(i>=0){queue.splice(i,1);reject(Error('aborted'));pump()}}};
  if(signal?.aborted){reject(Error('aborted'));return}queue.push(j);signal?.addEventListener('abort',j.abort,{once:true});pump();
 })}};
}
function storage({strict=true,blocked=false}={}){
 let row,opened=false,commits=0,fail=null;
 const db={createObjectStore(){return {add(v){row=copy(v)}}},close(){},
  transaction(name,mode,opt){
   A.equal(name,'gate');let ended=false,op=null;
   const t={durability:mode==='readwrite'&&strict?opt?.durability:'relaxed',error:null,
    abort(){if(ended)return;ended=true;t.onabort?.()},
    objectStore(){return {get(){op={read:true};return op},put(v){op={v:copy(v)};return op}}}};
   setImmediate(()=>{if(ended)return;ended=true;
    if(!op||fail?.(op)){t.error=Error('transaction failed');t.onabort?.();return}
    if(op.read)op.result=copy(row);else{row=copy(op.v);commits++}t.oncomplete?.()
   });
   return t
  }};
 return {idb:{open(name,version){A.equal(name,api.NAME);A.equal(version,1);const q={result:db,transaction:{abort(){q.error=Error('bootstrap');q.onerror?.()}}};
  setImmediate(()=>{if(blocked){q.onblocked?.();return}if(!opened){opened=true;q.onupgradeneeded?.()}q.onsuccess?.()});return q}},
  get row(){return row},set row(x){row=x},get commits(){return commits},reset(){row=undefined;opened=false},fail:f=>fail=f};
}
function marker(){
 let value=null,fail=false,drop=false;
 return {getItem(k){A.equal(k,api.WITNESS);if(fail==='read')throw Error('read');return value},
  setItem(k,v){A.equal(k,api.WITNESS);if(fail==='write')throw Error('write');if(!drop)value=v},
  get value(){return value},set value(v){value=v},fail(v){fail=v},drop(v){drop=v}};
}
let n=0;const ok=(s,x)=>{A.ok(x,s);console.log('PASS '+s);n++};
const reason=async p=>{try{await p;return 'allowed'}catch(e){return e.reason||'error'}};
function world(){
 const l=locks(),s=storage(),w=marker();let t=0,hits=0,epoch=0;
 const cli=(extra={})=>api.createBrowser({locks:l,idb:s.idb,witness:w,mono:()=>t,wall:()=>1798524000000+t,uuid:()=> 'epoch-'+(++epoch),queueTimeoutMs:40,transportTimeoutMs:12,...extra});
 const rcli=()=>R.createBrowser({locks:l,idb:s.idb,mono:()=>t,wall:()=>1798524000000+t,uuid:()=> 'R-'+(++epoch),queueTimeoutMs:40,transportTimeoutMs:12});
 const send=(r=response())=>async signal=>{hits++;A.equal(s.row.kind,'pending');return typeof r==='function'?r(signal):r};
 const boot=async()=>{await cli({syntheticProvision:true}).provisionSynthetic();return cli()};
 return {l,s,w,cli,rcli,send,boot,advance(v){t+=v},get hits(){return hits}};
}
(async()=>{
 // Same exact legacy R, independently reconstruct three witnessed counterexamples.
 {
  const x=world(),a=x.rcli();await a.run({send:x.send(response(503,'40'))});x.s.reset();
  ok('R counterexample: auto-created DB dispatches within 40s',(await x.rcli().run({send:x.send()})).status===200&&x.hits===2);
  ok('R counterexample: hidden RA 503 becomes 20s',R.classify(response(503,null)).durationMs===20000);
  ok('R counterexample: visible RA 504 40 becomes 20s',R.classify(response(504,'40')).durationMs===20000);
 }
 // No automatic trust on cold/corrupt storage; only isolated fixture may provision.
 {
  const x=world(),a=x.cli();
  ok('S fresh absent both cannot dispatch',await reason(a.run({send:x.send()}))==='not-provisioned'&&x.hits===0);
  ok('production API no provision or reset',!a.provisionSynthetic&&!a.reset);
  ok('inspect blocked reflects same local fault',(await a.inspect()).reason==='not-provisioned');
  const b=await x.boot();ok('explicit synthetic first provision yields normal',(await b.run({send:x.send()})).status===200&&x.hits===1&&x.s.row.v===2);
  ok('duplicate provision rejected',await reason(x.cli({syntheticProvision:true}).provisionSynthetic())==='provision-refused-existing-state');
  ok('existing S state unreadable by old R',await reason(x.rcli().run({send:x.send()}))==='state-missing-or-corrupt'&&x.hits===1);
 }
 for(const kind of ['hold','unknown','ready','pending']){
  const x=world(),a=await x.boot();if(kind==='hold')await a.run({send:x.send(response(503,'40'))});
  if(kind==='unknown')await a.run({send:x.send(response(503,null))});
  if(kind==='pending'){const r={...x.s.row,kind:'pending',reason:'before-dispatch',seq:1};x.s.row=r;x.w.value=JSON.stringify(r)}
  const h=x.hits;x.s.reset();const b=x.cli();
  ok('S DB replacement after '+kind,await reason(b.run({send:x.send()}))==='state-or-witness-missing-or-corrupt'&&x.hits===h);
  ok('S no reprovision when witness survives '+kind,await reason(x.cli({syntheticProvision:true}).provisionSynthetic())==='provision-refused-existing-state');
 }
 for(const mode of ['missing-witness','malformed-witness','rollback-idb','rollback-witness','both-absent','legacy-R']){
  const x=world(),a=await x.boot(),old=copy(x.s.row),oldw=x.w.value;
  await a.run({send:x.send(response(503,'60'))});const h=x.hits;
  if(mode==='missing-witness')x.w.value=null;
  if(mode==='malformed-witness')x.w.value='bad';
  if(mode==='rollback-idb')x.s.row=old;
  if(mode==='rollback-witness')x.w.value=oldw;
  if(mode==='both-absent'){x.s.reset();x.w.value=null}
  if(mode==='legacy-R'){x.s.row={...old,v:1};x.w.value=null}
  ok('S fresh-client fails closed '+mode,await reason(x.cli().run({send:x.send()}))!=='allowed'&&x.hits===h);
 }
 // Write failures before dispatch and after status; mismatched witnesses prevent silent retries.
 for(const stage of ['witness-read','witness-write','witness-silent','idb-pending','idb-outcome']){
  const x=world(),a=await x.boot();
  if(stage==='witness-read')x.w.fail('read');
  if(stage==='witness-write')x.w.fail('write');
  if(stage==='witness-silent')x.w.drop(true);
  if(stage==='idb-pending')x.s.fail(op=>op.v?.kind==='pending');
  if(stage==='idb-outcome')x.s.fail(op=>op.v?.kind==='hold');
  const e=await reason(a.run({send:x.send(response(503,'60'))}));
  ok('S fault '+stage,e!=='allowed'&&x.hits===(stage==='idb-outcome'?1:0));
  x.w.fail(false);x.w.drop(false);x.s.fail(null);
  if(stage.startsWith('idb-'))ok('S peer mismatch after '+stage,await reason(x.cli().run({send:x.send()}))==='state-witness-mismatch'&&x.hits===(stage==='idb-outcome'?1:0));
 }
 // An unconfirmed CORS Retry-After is never guessed; any visible 5xx honors full duration.
 for(const st of [500,502,503,504,599]){
  ok('S hidden RA '+st,api.classify(response(st,null)).kind==='unknown');
  ok('S visible RA '+st,api.classify(response(st,'40')).durationMs===40000);
  ok('S malformed RA '+st,api.classify(response(st,'NaN')).kind==='unknown');
  ok('S same-origin known absence '+st,api.classify(response(st,null,'basic')).durationMs===20000);
 }
 {
  const x=world(),a=await x.boot();await a.run({send:x.send(response(504,'40'))});const b=x.cli();
  ok('S 504 peer blocked',await reason(b.run({send:x.send()}))==='hold');
  x.advance(39999);ok('S full known 40s protects peer',await reason(b.run({send:x.send()}))==='hold'&&x.hits===1);
  x.advance(1);ok('S known peer eventual normal',(await b.run({send:x.send()})).status===200&&x.hits===2);
  await b.run({send:x.send(response(503,null))});x.advance(1e9);
  ok('S hidden RA durable sticky no arbitrary timeout',await reason(x.cli().run({send:x.send()}))==='unknown-outcome:retry-after-unconfirmed-503'&&x.hits===3);
  ok('S inspect shows unknown cause without network',(await x.cli().inspect()).reason==='retry-after-unconfirmed-503'&&x.hits===3);
  ok('S no synthetic provision clears unknown',await reason(x.cli({syntheticProvision:true}).provisionSynthetic())==='provision-refused-existing-state');
 }
 for(const model of ['R','S']){
  const x=world(),a=model==='R'?x.rcli():await x.boot();
  const fail=signal=>new Promise((resolve,reject)=>signal.addEventListener('abort',()=>reject(Error('fetch aborted')),{once:true}));
  const e=await reason(a.run({send:fail}));
  ok(model+' timeout race exact cause',model==='R'?x.s.row.reason==='transport-opaque':x.s.row.reason==='headers-timeout'&&e==='unknown-outcome:headers-timeout');
 }
 // Test fake lock queue and cancellation, normal positive control.
 {
  const x=world(),a=await x.boot(),b=x.cli(),d=wait();
  const p=a.run({send:x.send(d.promise)});while(x.hits!==1)await tick();
  const c=new AbortController(),q=reason(b.run({signal:c.signal,send:x.send()}));c.abort();d.resolve(response(503,'2'));await p;
  ok('S cancelled queued intent no dispatch',await q==='intent-cancelled'&&x.hits===1);
  ok('S peer sees hold',await reason(b.run({send:x.send()}))==='hold');
  x.advance(20000);ok('S peer eventually passes',(await b.run({send:x.send()})).status===200);
 }
 {
  const x=world(),a=await x.boot(),d=wait(),c=new AbortController();
  const p=a.run({signal:c.signal,send:x.send(d.promise)});while(x.hits!==1)await tick();c.abort();d.resolve(response(503,'40'));await p;
  ok('S post-dispatch caller cancel records true hold',x.s.row.kind==='hold'&&x.s.row.durationMs===40000);
 }
 // Fixture is standalone and loopback-only; fake fetch, zero outside network.
 const html=fs.readFileSync(process.argv[2],'utf8'),parts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)],l=locks(),s=storage(),w=marker(),calls=[];
 const ctx=vm.createContext({navigator:{locks:l},indexedDB:s.idb,localStorage:w,performance:{now:()=>0},Date,crypto:{randomUUID:()=> 'fixture'},AbortController,URL,setTimeout,clearTimeout,structuredClone,document:{getElementById:()=>({textContent:''})},fetch:async(url,opts)=>{calls.push({url,opts});return response()}});
 ctx.window=ctx;for(const [,code] of parts)vm.runInContext(code,ctx);
 ok('fixture no fetch on load',calls.length===0);
 ok('fixture inspect fresh blocked',(await ctx.enotQA.inspect()).reason==='not-provisioned');
 ok('fixture ask before explicit provision blocked',(await ctx.enotQA.ask('cold',34567)).refused==='not-provisioned'&&calls.length===0);
 ok('fixture explicit synthetic provision no fetch',(await ctx.enotQA.provision()).kind==='ready'&&calls.length===0);
 const f=await ctx.enotQA.ask('example',34567,{other:'https://evil.invalid'});
 ok('fixture only loopback after explicit provision',f.status===200&&calls.length===1&&new URL(calls[0].url).origin==='http://127.0.0.1:34567'&&!calls[0].url.includes('evil')&&calls[0].opts.redirect==='error'&&calls[0].opts.credentials==='omit');
 console.log('witness model '+n+'/'+n);
})().catch(e=>{console.error(e);process.exitCode=1});
