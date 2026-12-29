'use strict';
// Model browser adapters and event ordering. NOT real Chromium/IDB durability.
const A=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const api=require('./transport-admission1245.js'),tick=()=>new Promise(r=>setImmediate(r)),copy=v=>v===undefined?undefined:JSON.parse(JSON.stringify(v));
const response=(status=200,ra=null)=>({status,headers:{get:k=>k.toLowerCase()==='retry-after'?ra:null},body:{async cancel(){}}});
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
  get row(){return row},set row(x){row=x},get commits(){return commits},fail:f=>fail=f};
}
let completed=0;const ck=(s,x)=>{A.ok(x,s);completed++;console.log('PASS',s)};
const refused=async(p,reason)=>{try{await p;return false}catch(e){return e.reason===reason}};
(async()=>{
 const l=locks(),s=storage();let m=0,hits=0;
 const create=(extra={})=>api.createBrowser({locks:l,idb:s.idb,mono:()=>m,wall:()=>1798524000000+m,uuid:()=> 'e',queueTimeoutMs:25,...extra});
 const a=create(),b=create(),send=async()=>{hits++;A.equal(s.row.kind,'pending');return response()};
 ck('browser adapter boot and strict pending/ready writes',(await a.run({send})).status===200&&s.commits===2&&s.row.kind==='ready');
 const claim=wait(),hold=l.request(api.NAME,{},()=>claim.promise);await tick();
 ck('queue timeout rejects while another owner holds',await refused(b.run({send}),'queue-timeout')&&hits===1);
 claim.resolve();await hold;await tick();ck('queue timeout did not dispatch later',hits===1);
 ck('queue timeout does not poison storage',(await b.run({send})).status===200&&hits===2);
 const claim2=wait(),hold2=l.request(api.NAME,{},()=>claim2.promise);await tick();const cut=new AbortController(),p=b.run({signal:cut.signal,send});cut.abort();
 ck('native-shaped queue cancel',await refused(p,'intent-cancelled')&&hits===2);claim2.resolve();await hold2;await tick();
 const d=wait(),first=a.run({send:()=>{hits++;return d.promise}});while(s.row.kind!=='pending')await tick();const other=b.run({send});d.resolve(response(503,'2'));await first;
 ck('peer lock sees committed 503 hold',await refused(other,'hold')&&s.row.kind==='hold'&&hits===3);
 m=20000;ck('known hold clears only by observed monotonic duration',(await a.run({send})).status===200&&hits===4);
 const bad=storage({strict:false}),x=api.createBrowser({locks:locks(),idb:bad.idb,uuid:()=> 'bad'});
 ck('strict transaction unsupported refuses without fetch',await refused(x.run({send}),'storage-write-or-readback')&&hits===4);
 const blocked=storage({blocked:true}),y=api.createBrowser({locks:locks(),idb:blocked.idb,uuid:()=> 'blocked'});
 ck('blocked DB refuses without fetch',await refused(y.run({send}),'storage-read')&&hits===4);
 const broken=storage(),z=api.createBrowser({locks:locks(),idb:broken.idb,uuid:()=> 'broken'});broken.fail(op=>op.v?.kind==='pending');
 ck('transaction abort before dispatch fails closed',await refused(z.run({send}),'storage-write-or-readback')&&hits===4);
 // The single-file fixture uses loopback-only URL, no outbound requests in this test.
 const html=fs.readFileSync(process.argv[2],'utf8'),parts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
 const l2=locks(),s2=storage(),calls=[],elem={textContent:''};
 const ctx=vm.createContext({navigator:{locks:l2},indexedDB:s2.idb,performance:{now:()=>0},Date,crypto:{randomUUID:()=> 'fixture'},AbortController,URL,setTimeout,clearTimeout,
  structuredClone,document:{getElementById:()=>elem},fetch:async (url,opts)=>{calls.push({url,opts});return response()}});
 ctx.window=ctx;
 for(const [,code] of parts)vm.runInContext(code,ctx);
 ck('fixture no fetch on open',calls.length===0);
 ck('invalid port refused', (await ctx.enotQA.ask('bad',0)).refused==='invalid-intent'&&calls.length===0);
 const f=await ctx.enotQA.ask('test',34567,{run:'one',st:200,ra:'x',hold:0,other:'http://evil.invalid'});
 ck('fixture valid loopback only',f.status===200&&calls.length===1&&new URL(calls[0].url).origin==='http://127.0.0.1:34567'&&!calls[0].url.includes('evil')&&calls[0].opts.redirect==='error'&&calls[0].opts.credentials==='omit');
 console.log('browser-adapter-model '+completed+'/'+completed)
})().catch(e=>{console.error(e);process.exitCode=1});
