/* Candidate R: REST admission, not trading, not wired into the released chart.
 * A single Web Lock covers durable check -> pending write -> fetch headers ->
 * durable outcome. No server/network configuration and no direct fetch here.
 * All participating callers MUST use this same lock and database namespace.
 */
(function(root,factory){
 const api=factory();
 if(typeof module==='object'&&module.exports)module.exports=api;
 else root.EnotTransportAdmission=api;
})(typeof globalThis==='object'?globalThis:this,function(){
 'use strict';
 const NAME='enot-skr5-fapi-rest-admission-v1',KEY='state',STORE='gate';
 const MAX=8640000000000000;
 const error=(reason,remainingMs=0)=>Object.assign(Error('REST admission: '+reason),{fatal:true,issue:'broker',reason,remainingMs});
 const int=n=>Number.isSafeInteger(n)&&n>=0&&n<=MAX;
 const clone=x=>JSON.parse(JSON.stringify(x));
 const same=(a,b)=>a&&b&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&a[k]===b[k]);
 const valid=r=>!!r&&Object.keys(r).length===7&&r.v===1&&typeof r.epoch==='string'&&r.epoch.length>0&&r.epoch.length<=128&&int(r.seq)&&
  ['ready','pending','hold','unknown'].includes(r.kind)&&int(r.durationMs)&&
  (r.kind==='hold'?r.durationMs>0:r.durationMs===0)&&typeof r.reason==='string'&&r.reason.length<=100&&int(r.wallAt);
 function initial(epoch,wallAt){const r={v:1,epoch,seq:0,kind:'ready',durationMs:0,reason:'initialized',wallAt};if(!valid(r))throw error('invalid-initial');return r}
 function httpDate(s){
  if(typeof s!=='string'||!/^(Mon|Tue|Wed|Thu|Fri|Sat|Sun), \d{2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) \d{4} \d{2}:\d{2}:\d{2} GMT$/.test(s))return null;
  const n=Date.parse(s);return int(n)&&new Date(n).toUTCString()===s?n:null;
 }
 function retryAfter(response){
  const raw=response.headers?.get('Retry-After');
  if(raw===null||raw===undefined)return {absent:true,ms:null};
  const s=typeof raw==='string'?raw.replace(/^[ \t]+|[ \t]+$/g,''):'';
  if(/[^\x20-\x7e]/.test(s))return {ms:null};
  if(/^\d+$/.test(s)){const ms=Number(s)*1000;return {ms:int(ms)?ms:null}}
  // A local wall clock cannot prove an absolute server deadline.
  const target=httpDate(s),server=httpDate(response.headers?.get('Date'));
  return {ms:target!==null&&server!==null?Math.max(0,target-server):null};
 }
 function classify(response){
  const status=response?.status;
  const unknown=reason=>({kind:'unknown',durationMs:0,reason});
  const hold=(durationMs,reason)=>({kind:'hold',durationMs,reason});
  if(!Number.isInteger(status)||status<100||status>599)return unknown('unknown-http');
  if([401,403,451].includes(status))return unknown('http-'+status);
  if([418,429,503].includes(status)){
   const p=retryAfter(response),floor=status===503?20000:120000;
   if(p.ms===null&&!(status===503&&p.absent))return unknown('retry-after-unconfirmed-'+status);
   return hold(Math.max(floor,p.ms??0),'http-'+status);
  }
  if(status>=500)return hold(20000,'http-'+status);
  return {kind:'ready',durationMs:0,reason:'http-'+status};
 }
 /* Core uses an exclusive task provider and durable adapter; real browser
    adapter below. Independent deterministic tests inject only these seams. */
 function createCore({exclusive,read,write,mono,wall,setTimer=setTimeout,clearTimer=clearTimeout,transportTimeoutMs=7000}){
  let fault=null,lastMono=-Infinity,observation=null,seenEpoch=null,seenSeq=-1,seenRecord=null;
  function monotonic(){
   const n=mono();if(!Number.isFinite(n)||n<0||n<lastMono){fault='clock-invalid';throw error(fault)}
   lastMono=n;return n;
  }
  function checkRecord(r){
   if(!valid(r)){fault='state-missing-or-corrupt';throw error(fault)}
   // A live document can detect rollback/replacement of durable state.
   if(seenEpoch!==null&&(r.epoch!==seenEpoch||r.seq<seenSeq||(r.seq===seenSeq&&!same(r,seenRecord)))){fault='state-rollback-or-replacement';throw error(fault)}
   seenEpoch=r.epoch;seenSeq=r.seq;seenRecord=clone(r);return r;
  }
  async function get(){try{return checkRecord(await read())}catch(e){fault=fault||'storage-read';throw error(fault)}}
  async function put(prev,kind,durationMs,reason){
   const wallAt=wall(),r={v:1,epoch:prev.epoch,seq:prev.seq+1,kind,durationMs,reason,wallAt};
   if(!valid(r)){fault='state-write-invalid';throw error(fault)}
   try{await write(clone(r));const actual=await read();if(!same(r,actual))throw Error('readback');checkRecord(actual);return r}
   catch(e){fault=fault||'storage-write-or-readback';throw error(fault)}
  }
  function remaining(r){
   const now=monotonic(),key=r.epoch+':'+r.seq;
   // New document, even after apparent wall expiry: wait the ENTIRE
   // known duration from first observation. Never use wall time to grant.
   if(!observation||observation.key!==key)observation={key,at:now};
   return Math.max(0,r.durationMs-(now-observation.at));
  }
  const cancelled=signal=>{if(signal?.aborted)throw error('intent-cancelled')};
  async function run({signal,send}={}){
   if(fault)throw error(fault);
   if(typeof send!=='function')throw error('missing-transport');
   cancelled(signal);
   return exclusive(signal,async()=>{
    if(fault)throw error(fault);
    monotonic();cancelled(signal);
    let r=await get();cancelled(signal);
    if(r.kind==='unknown')throw error('unknown-outcome:'+r.reason);
    if(r.kind==='pending'){
     // Previous owner disappeared before recording a confirmed result.
     // NO automatic time limit or clearing.
     await put(r,'unknown',0,'lost-owner-pending');throw error('unknown-outcome:lost-owner-pending');
    }
    if(r.kind==='hold'){
     const left=remaining(r);if(left>0)throw error('hold',Math.ceil(left));
     // Ready is published only after this document observed an entire
     // monotonic interval. A restart extends availability, not permission.
     r=await put(r,'ready',0,'monotonic-hold-complete');observation=null;
    }
    cancelled(signal);monotonic();
    r=await put(r,'pending',0,'before-dispatch');
    // Cancellation during durable write cannot leak a new dispatch.
    if(signal?.aborted){await put(r,'ready',0,'cancelled-before-dispatch');throw error('intent-cancelled')}
    monotonic();
    // Caller cancellation AFTER dispatch must not destroy the status.
    // A separate transport timer bounds wait for headers; unknown is sticky.
    const controller=new AbortController();let timer,response,failed=false;
    try{
     const timeout=new Promise((_,reject)=>{timer=setTimer(()=>{controller.abort();reject(error('headers-timeout'))},transportTimeoutMs)});
     const sent=send(controller.signal);
     response=await Promise.race([Promise.resolve(sent),timeout]);
    }catch(e){failed=true;await put(r,'unknown',0,e?.reason==='headers-timeout'?'headers-timeout':'transport-opaque');throw error('unknown-outcome:transport')}
    finally{if(timer!==undefined)clearTimer(timer)}
    if(failed)throw error('unknown-outcome:transport');
    let outcome;try{outcome=classify(response)}catch{outcome={kind:'unknown',durationMs:0,reason:'headers-unreadable'}}
    const done=await put(r,outcome.kind,outcome.durationMs,outcome.reason);
    if(done.kind==='hold')remaining(done);
    return response;
   });
  }
  return Object.freeze({run});
 }
 function createBrowser({locks=globalThis.navigator?.locks,idb=globalThis.indexedDB,mono=()=>globalThis.performance.now(),
  wall=()=>Date.now(),uuid=()=>globalThis.crypto.randomUUID(),queueTimeoutMs=8000,transportTimeoutMs=7000}={}){
  if(!locks||typeof locks.request!=='function'||!idb||typeof idb.open!=='function')throw error('shared-primitives-unavailable');
  let dbPromise;
  function db(){
   if(!dbPromise)dbPromise=new Promise((resolve,reject)=>{
    let invalid=false,q;
    try{q=idb.open(NAME,1)}catch(e){reject(e);return}
    q.onupgradeneeded=()=>{
     try{const s=q.result.createObjectStore(STORE);s.add(initial(uuid(),wall()),KEY)}
     catch{invalid=true;q.transaction.abort()}
    };
    q.onblocked=()=>{invalid=true;reject(error('idb-blocked'))};
    q.onerror=()=>reject(q.error);
    q.onsuccess=()=>{const d=q.result;if(invalid){d.close();return}d.onversionchange=()=>d.close();resolve(d)};
   });
   return dbPromise;
  }
  async function tx(mode,fn){
   const d=await db();
   return new Promise((resolve,reject)=>{
    let t,q;
    try{
     t=d.transaction(STORE,mode,mode==='readwrite'?{durability:'strict'}:undefined);
     if(mode==='readwrite'&&t.durability!=='strict'){t.abort();throw error('strict-durability-unavailable')}
     q=fn(t.objectStore(STORE));
    }catch(e){try{t?.abort()}catch{}reject(e);return}
    t.oncomplete=()=>resolve(q.result);
    t.onabort=t.onerror=()=>reject(t.error||error('idb-transaction'));
   });
  }
  function exclusive(signal,task){
   const c=new AbortController(),cancel=()=>c.abort();
   if(signal?.aborted)cancel();else signal?.addEventListener('abort',cancel,{once:true});
   let entered=false,expired=false;
   const timer=setTimeout(()=>{expired=true;c.abort()},queueTimeoutMs);
   return Promise.resolve().then(()=>locks.request(NAME,{mode:'exclusive',signal:c.signal},async lock=>{
    entered=true;clearTimeout(timer);signal?.removeEventListener('abort',cancel);
    if(!lock||c.signal.aborted||signal?.aborted)throw error(expired?'queue-timeout':'intent-cancelled');
    return task();
   })).catch(e=>{if(entered||e?.issue==='broker')throw e;throw error(expired?'queue-timeout':signal?.aborted?'intent-cancelled':'lock-unavailable')})
    .finally(()=>{clearTimeout(timer);signal?.removeEventListener('abort',cancel)});
  }
  return createCore({exclusive,read:()=>tx('readonly',s=>s.get(KEY)),write:r=>tx('readwrite',s=>s.put(r,KEY)),mono,wall,transportTimeoutMs});
 }
 return Object.freeze({NAME,initial,classify,createCore,createBrowser});
});
