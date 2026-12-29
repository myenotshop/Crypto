'use strict';
// Late known graph/radar 5xx overlap and stale local notice; synthetic DOM, mocked fetch and timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-late-overlap1223.cjs Enot-SYNTHETIC.html
// No browser or external network requests.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tick=()=>new Promise(r=>setImmediate(r)),NOW=Date.UTC(2026,11,28,21,7);
A.ok(raw.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).map(s=>{
 const a='const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));';
 if(!s.includes(a))return s;
 A.equal(s.split(a).length,2);
 return s.replace(a,"window.qaGet=get;window.qaStart=()=>{running=true;ctrl=new AbortController();return ctrl.signal};window.qaGuard=()=>requestPause.refresh();window.qaNotice=()=>requestPause.notice();window.qaRunning=()=>running;window.qaExpire=()=>requestPause.expire();window.qaStop=()=>{requestPause.show()};window.qaNormalStop=()=>stop('QA normal stop');"+a)
});
function sim(initialBlocked=false,initialStore=new Map(),initialWriteFail=false){
 const ids={},other={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=NOW,wallShift=0,seq=0,plan=()=>({}),inflight=0,max=0;let blocked=initialBlocked,writeFail=initialWriteFail;const calls=[],store=initialStore,timers=new Map(),visibility=[],storageListeners=[];
 const read=()=>{if(blocked)throw Error('storage blocked')};
 const db={get length(){read();return store.size},key:i=>{read();return [...store.keys()][i]},getItem:k=>{read();return store.get(k)??null},setItem:(k,v)=>{read();if(writeFail)throw Error('quota');store.set(k,v)},removeItem:k=>{read();store.delete(k)}};
 const doc={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visibility.push(f)},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return Math.floor(clock+wallShift)}}
 const later=(f,t)=>{const id=++seq;timers.set(id,{f,at:clock+t});return id},clear=id=>timers.delete(id);
 const fetch=(url,{signal}={})=>{
  const u=new URL(url),p=u.pathname.split('/').at(-1);A.equal(u.origin,'https://fapi.binance.com');A.ok(['time','klines','exchangeInfo'].includes(p));
  const g={p,t:clock-NOW,sym:u.searchParams.get('symbol'),frame:u.searchParams.get('interval')},r=plan(g)||{};calls.push(g);inflight++;max=Math.max(max,inflight);
  const step=({'1m':60000,'5m':300000,'15m':900000,'1h':3600000})[g.frame]??900000,end=Math.floor(clock/step)*step,b=(g.sym==='ETHUSDT'?200:100)+(r.offset??0);
  return new Promise((resolve,reject)=>{
   let done=false,id;const finish=()=>{if(done)return false;done=true;inflight--;clear(id);signal?.removeEventListener('abort',abort);return true};
   const abort=()=>{if(!finish())return;g.abort=clock-NOW;reject(Object.assign(Error('aborted'),{name:'AbortError'}))};
   const headers=()=>{if(!finish())return;g.headers=clock-NOW;g.code=r.code??200;if(r.opaque)return reject(new TypeError('opaque'));resolve({status:g.code,ok:g.code===200,headers:{get:k=>k==='Retry-After'?(r.ra??null):null},body:{cancel(){g.bodyCancelled=true;return Promise.resolve()}},json:async()=>{g.json=true;
     if(r.bodyDelay)await new Promise((ok,no)=>{
      const aborted=()=>{clear(bodyTimer);g.bodyAborted=true;no(Object.assign(Error('aborted body'),{name:'AbortError'}))};
      const bodyTimer=later(()=>{signal?.removeEventListener('abort',aborted);ok()},r.bodyDelay);
      if(signal?.aborted)aborted();else signal?.addEventListener('abort',aborted,{once:true})
     });
     return p==='time'?{serverTime:Math.floor(NOW+g.t)}:Array.from({length:51},(_,i)=>{const t=end-(50-i)*step;return [t,...[b,b+5,b-1,b+2].map(String),'1',t+step-1]})}})};
   signal?.addEventListener('abort',abort,{once:true});if(signal?.aborted)return abort();if(r.delay>0)id=later(headers,r.delay);else headers();
  })
 };
 const window={__ENOT_TEST_FIXTURE__:true,addEventListener(n,f){if(n==='storage')storageListeners.push(f)}};
 const ctx=vm.createContext({window,document:doc,Date:Clock,AbortController,localStorage:db,crypto:require('node:crypto'),setTimeout:later,clearTimeout:clear,setInterval(){},requestAnimationFrame(){},performance:{now:()=>clock-NOW},fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,other,calls,store,wallShift:v=>wallShift=v,peerHold:(until,http=429,dispatch=true)=>{const key='enot-radar-pause-v1:'+until,value=JSON.stringify({at:Math.floor(clock),until,http});store.set(key,value);if(dispatch)for(const f of storageListeners)f({key,newValue:value,storageArea:db})},blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),expire:()=>window.qaExpire(),stopRadar:()=>window.qaStop(),normalStop:()=>window.qaNormalStop(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};



const status=h=>h.ids.swStatus.textContent||'', feed=h=>h.ids.swFeed.textContent||'';
const good=h=>!stopped(h)&&!noPrice(h);
(async()=>{
 const variants=[{code:500},{code:503},{code:503,ra:'0'}];
 // Radar cancellation initiates the local delay and cancels an overlapping
 // graph read. Both response orders matter; last arrival extends deadline.
 for(const graph of variants)for(const radar of variants)for(const order of ['radar-first','graph-first']){
  const h=sim();await tick();let i=0,j=0;
  const gd=order==='radar-first'?800:400,rd=order==='radar-first'?400:800;
  h.plan(g=>g.p==='klines'&&i++===0?{...graph,delay:gd}:g.p==='exchangeInfo'?j++===0?{...radar,delay:rd}:{delay:1500}:{});
  await h.click('Refresh');const pending=h.radarBatch(14);
  await h.advance(100);h.normalStop();await h.advance(1500);await Promise.all(pending);
  let at=h.calls.length;const name=JSON.stringify([graph,radar,order]);
  ck(name+' retained active, no stale price',!stopped(h)&&noPrice(h)&&!h.guard(),status(h));
  await h.period('1m');await h.advance(19199);
  ck(name+' no early dispatch',h.calls.length===at&&noPrice(h),JSON.stringify(h.calls.slice(at)));
  await h.advance(1001);
  ck(name+' recovery on latest M1 only',h.calls.length===at+2&&good(h)&&h.calls.at(-1).frame==='1m',JSON.stringify(h.calls.slice(at)));
 }
 // Frame change alone cancels a graph read without making an external guard.
 for(const graph of variants){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{...graph,delay:800}:{});
  await h.click('Refresh');await h.advance(100);await h.period('1m');await h.advance(800);
  let at=h.calls.length;
  ck('pure frame '+JSON.stringify(graph)+' active but stale price cleared',!stopped(h)&&noPrice(h),status(h));
  await h.advance(19899);ck('pure frame no early '+JSON.stringify(graph),h.calls.length===at);
  await h.advance(1001);ck('pure frame recovers M1 '+JSON.stringify(graph),h.calls.length===at+2&&good(h)&&h.calls.at(-1).frame==='1m');
 }
 // Repeated refresh on the graph alone, including the /time transport.
 // No current graph intent is silently discarded and no early calls occur.
 for(const graph of variants){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='time'&&i++===0?{...graph,delay:150}:{});
  await h.click('Refresh');await h.advance(100);await h.click('Refresh');await h.advance(200);
  const at=h.calls.length;
  for(let j=0;j<20;j++){await h.click('Refresh');await h.advance(500)}
  ck('spam '+JSON.stringify(graph)+' no GET during bound',h.calls.length===at&&!stopped(h)&&noPrice(h),JSON.stringify(h.calls.slice(at)));
  await h.advance(9849);ck('spam no early before last refusal '+JSON.stringify(graph),h.calls.length===at);
  await h.advance(1001);ck('spam recovers once '+JSON.stringify(graph),h.calls.length===at+2&&good(h));
 }
 // Late graph unknown/forbidden and real 503/429 are not treated as local.
 for(const graph of [{code:403},{opaque:true},{code:503,ra:'2'},{code:429,ra:'1'}]){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{...graph,delay:800}:{});
  await h.click('Refresh');await h.advance(100);await h.period('1m');await h.advance(800);
  const at=h.calls.length;await h.advance(130000);h.expire();await tick();
  ck('late graph real/opaque no automatic retry '+JSON.stringify(graph),stopped(h)&&noPrice(h)&&h.calls.length===at,status(h));
 }
 // Explicit active restart before a late response is still an active
 // intent, not an automatic resurrection of a stopped graph.
 {
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:500,delay:700}:{});
  await h.click('Refresh');await h.advance(100);await h.click('Auto');await h.click('Auto');await h.advance(1000);
  const at=h.calls.length;await h.advance(19599);ck('explicit restart no early retry',h.calls.length===at&&!stopped(h)&&noPrice(h));
  await h.advance(1001);ck('explicit restart recovers on bound expiry',h.calls.length===at+2&&good(h));
 }
 // True prohibition, unknown or opaque late status must not be transformed
 // into a local recoverable pause, including an already-expired bound 503.
 for(const action of ['manual','symbol','archive','peer-expired','peer','late403','opaque','fault','one-shot']){
  const h=sim();await tick();let i=0,j=0;
  if(action==='one-shot')await h.click('Auto');
  h.plan(g=>g.p==='klines'&&i++===0?{code:500,delay:2800}:g.p==='exchangeInfo'&&j++===0?{code:500,delay:400}:g.p==='exchangeInfo'&&action==='late403'?{code:403,delay:1100}:g.p==='exchangeInfo'&&action==='opaque'?{opaque:true,delay:1100}:{delay:g.p==='exchangeInfo'?3500:0});
  await h.click('Refresh');const pending=h.radarBatch(2);
  await h.advance(100);h.normalStop();
  if(action==='manual')await h.click('Auto');
  if(action==='symbol'){h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await tick()}
  if(action==='archive')await h.click('Archive');
  if(action==='peer-expired'||action==='peer')h.peerHold(NOW+(action==='peer-expired'?1100:120000),503);
  if(action==='fault')h.blocked(true);
  const at=h.calls.length;await h.advance(4000);await Promise.all(pending);await h.advance(25000);h.expire();await tick();
  ck('no revival '+action,stopped(h)&&h.calls.length===at,JSON.stringify({extra:h.calls.length-at,auto:h.ids.swAuto.textContent,status:status(h)}));
 }
 // Repeated late failure after expiry of a tracked one-shot local notice.
 {
  const h=sim();await tick();await h.click('Auto');
  h.plan(g=>g.p==='klines'?{code:500}:{});
  await h.click('Refresh');await h.advance(21000);h.expire();await tick();
  ck('one-shot old notice expired',/завершена/.test(status(h))&&stopped(h),status(h));
  h.plan(g=>g.p==='exchangeInfo'?{code:500,delay:700}:{});
  const p=h.radarBatch(2);await h.advance(100);h.normalStop();let at=h.calls.length;
  await h.advance(800);await Promise.all(p);h.expire();await tick();
  ck('second late radar replaces stale completed local notice',/не менее/.test(status(h))&&!/завершена/.test(status(h))&&stopped(h),status(h));
  await h.advance(21000);h.expire();await tick();
  ck('second local expires without dispatch',/завершена/.test(status(h))&&stopped(h)&&h.calls.length===at,status(h));
 }
 // Hidden active intent may remain, but no request while hidden.
 {
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:500,delay:800}:{});
  await h.click('Refresh');await h.advance(100);await h.hide(true);let at=h.calls.length;
  await h.advance(23000);ck('hidden no dispatch',h.calls.length===at&&!stopped(h)&&noPrice(h),status(h));
  await h.hide(false);await h.advance(100);ck('visible only existing active intent resumes',h.calls.length===at+2&&good(h));
 }
 console.log('late-overlap '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
