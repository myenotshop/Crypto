'use strict';
// Normal radar stop / graph pending-only witness: synthetic DOM, abort-aware fake fetch and deterministic timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-pending-radar1213.cjs Enot-SYNTHETIC.html
// Mock dispatch, logical cancellation and timers only; no actual browser packets.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tick=()=>new Promise(r=>setImmediate(r)),NOW=Date.UTC(2026,11,28,21,7);
A.ok(raw.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).map(s=>{
 const a='const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));';
 if(!s.includes(a))return s;
 A.equal(s.split(a).length,2);
 return s.replace(a,"window.qaGet=get;window.qaStart=()=>{running=true;ctrl=new AbortController();return ctrl.signal};window.qaGuard=()=>requestPause.refresh();window.qaNotice=()=>requestPause.notice();window.qaRunning=()=>running;window.qaStop=()=>stop('QA normal stop');"+a)
});
function sim(initialBlocked=false,initialStore=new Map(),initialWriteFail=false){
 const ids={},other={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=NOW,seq=0,plan=()=>({}),inflight=0,max=0;let blocked=initialBlocked,writeFail=initialWriteFail;const calls=[],store=initialStore,timers=new Map(),visibility=[],storageListeners=[];
 const read=()=>{if(blocked)throw Error('storage blocked')};
 const db={get length(){read();return store.size},key:i=>{read();return [...store.keys()][i]},getItem:k=>{read();return store.get(k)??null},setItem:(k,v)=>{read();if(writeFail)throw Error('quota');store.set(k,v)},removeItem:k=>{read();store.delete(k)}};
 const doc={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visibility.push(f)},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return clock}}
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
     return p==='time'?{serverTime:NOW+g.t}:Array.from({length:51},(_,i)=>{const t=end-(50-i)*step;return [t,...[b,b+5,b-1,b+2].map(String),'1',t+step-1]})}})};
   signal?.addEventListener('abort',abort,{once:true});if(signal?.aborted)return abort();if(r.delay>0)id=later(headers,r.delay);else headers();
  })
 };
 const window={__ENOT_TEST_FIXTURE__:true,addEventListener(n,f){if(n==='storage')storageListeners.push(f)}};
 const ctx=vm.createContext({window,document:doc,Date:Clock,AbortController,localStorage:db,crypto:require('node:crypto'),setTimeout:later,clearTimeout:clear,setInterval(){},requestAnimationFrame(){},performance:{now:()=>clock-NOW},fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,other,calls,store,peerHold:(until,http=429)=>{const key='enot-radar-pause-v1:'+until,value=JSON.stringify({at:clock,until,http});store.set(key,value);for(const f of storageListeners)f({key,newValue:value,storageArea:db})},blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),stopRadar:()=>window.qaStop(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};


(async()=>{
 for(const reason of ['manual','visibility','commit']){
  for(const code of [200,429,403,'timeout']){
   const h=sim();await tick();let radar=false;
   h.plan(g=>g.p==='exchangeInfo'?{code:code==='timeout'?200:code,ra:code===429?'130':null,delay:code==='timeout'?8000:3000}:reason==='commit'&&g.p==='klines'?{delay:600}:{});
   if(reason==='commit'){await h.click('Refresh');await h.advance(100)}
   const pending=h.radarBatch(14);await h.advance(100);
   if(reason==='visibility'){await h.hide(true);await h.advance(200);await h.hide(false)}
   else {h.stopRadar();if(reason==='manual')await h.click('Refresh');else await h.advance(600)}
   const before=h.calls.length;
   ck(reason+' '+code+' pending: no stale price, gate held',h.guard()&&noPrice(h));
   await h.advance(1000);
   ck(reason+' '+code+' pending: no new dispatch',h.calls.length===before);
   await h.advance(8000);await Promise.all(pending);
   let healthy=code===200;
   ck(reason+' '+code+' settled: healthy auto or fail-closed',healthy?(!stopped(h)&&!noPrice(h)&&!h.guard()&&h.calls.length>before):(stopped(h)&&noPrice(h)&&h.guard()&&h.calls.length===before),JSON.stringify({auto:h.ids.swAuto.textContent,price:h.ids.swPrice.textContent,extra:h.calls.length-before,notice:h.notice()}));
  }
 }
 // User intent must supersede a deferred refresh, without dispatch at settlement.
 for(const action of ['Auto','Archive','symbol','hidden']){
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{delay:3000}:{});const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.click('Refresh');
  const start=h.calls.length;
  if(action==='symbol'){h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await tick()}
  else if(action==='hidden')await h.hide(true);else await h.click(action);
  await h.advance(12000);await Promise.all(p);
  ck('deferred '+action+' prevents new GET while paused/hidden/archive',h.calls.length===start&&noPrice(h),JSON.stringify({extra:h.calls.length-start,auto:h.ids.swAuto.textContent}));
 }
 // Ordinary scheduled tick must defer rather than silently disable auto.
 {
  const h=sim();await tick();await h.advance(9100);h.plan(g=>g.p==='exchangeInfo'?{delay:2500}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();let at=h.calls.length;
  await h.advance(1000);
  ck('scheduled update while pending: no GET/no price',h.calls.length===at&&noPrice(h));
  await h.advance(2000);await Promise.all(p);
  ck('scheduled update resumes after healthy headers',!stopped(h)&&!noPrice(h)&&h.calls.length===at+2);
 }
 // A new explicit frame while waiting is a latest intent, not a queued series.
 {
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{delay:2500}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.click('Refresh');let at=h.calls.length;
  await h.period('5m');await h.period('1m');await h.advance(3000);await Promise.all(p);
  ck('latest period only after wait',h.calls.length===at+2&&h.calls.at(-1).frame==='1m'&&!stopped(h)&&!noPrice(h),JSON.stringify(h.calls.slice(at)));
 }
 // Storage can fail while pending: must not auto-resume even if all headers are good.
 {
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{delay:2500}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.click('Refresh');let at=h.calls.length;h.blocked(true);await h.advance(3000);await Promise.all(p);h.blocked(false);await h.advance(11000);
  ck('storage fault during normal wait remains sticky',h.calls.length===at&&h.guard()&&stopped(h)&&noPrice(h));
 }
 // Non-successful late radar headers are never evidence of a healthy stop.
 // K policy: previously active graph keeps intent with a 20s local lower bound.
 // This replaces only the 1205 expectations for known late temporary 5xx; all other cases retained.
 for(const [code,ra] of [[500,null],[503,null],[503,'0']]){
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{delay:2500,code,ra}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.click('Refresh');const at=h.calls.length;
  await h.advance(3100);await Promise.all(p);
  ck('late '+code+'/'+ra+' keeps active intent, no immediate GET',h.calls.length===at&&!stopped(h)&&noPrice(h));
  await h.click('Refresh');await h.advance(10000);
  ck('late '+code+'/'+ra+' graph local 20s lower bound',h.calls.length===at&&noPrice(h));
  await h.advance(12000);
  ck('late '+code+'/'+ra+' graph retry only after local delay',h.calls.length>at&&!stopped(h)&&!noPrice(h));
 }
 // Pending following an actual 503 short hold must not become automatic restart just because timer expires.
 const h=sim();await tick();let i=0;h.plan(g=>g.p==='exchangeInfo'?i++===0?{delay:100,code:503,ra:'1'}:{delay:3000,code:200}:{});const p=h.radarBatch(14);await h.advance(150);const before=h.calls.length;await h.advance(5000);await Promise.all(p);
 ck('actual server hold: no automatic restart on successful late headers',stopped(h)&&noPrice(h)&&h.calls.length===before);
 console.log('pending '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
