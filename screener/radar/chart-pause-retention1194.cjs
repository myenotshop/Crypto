'use strict';
// K7/K8 witness: synthetic DOM, abort-aware fake fetch and deterministic timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tick=()=>new Promise(r=>setImmediate(r)),NOW=Date.UTC(2026,11,28,21,7);
A.ok(raw.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).map(s=>{
 const a='const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));';
 if(!s.includes(a))return s;
 A.equal(s.split(a).length,2);
 return s.replace(a,"window.qaGet=get;window.qaStart=()=>{running=true;ctrl=new AbortController();return ctrl.signal};window.qaGuard=()=>requestPause.refresh();window.qaNotice=()=>requestPause.notice();window.qaRunning=()=>running;"+a)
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
 return {ids,other,calls,store,blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};

const guards=h=>[...h.store.keys()].filter(k=>k.startsWith('enot-radar-pause-v1:'));
(async()=>{
 // Radar short refusal, graph long refusal already in flight (K7).
 let h=sim();await tick();const start=h.calls.length;
 h.plan(g=>g.p==='exchangeInfo'?{code:503,ra:'5',delay:150}:g.p==='klines'?{code:429,ra:'130',delay:600}:{});
 await h.click('Refresh');await h.advance(60);const short=h.radarGet();await h.advance(1000);await short;const k=h.calls.slice(start).find(g=>g.p==='klines');
 ck('K7 radar short / graph long: long refusal observed',k?.code===429&&k.headers===600,JSON.stringify(k));ck('K7 both deadlines recorded',guards(h).length===2,JSON.stringify(guards(h)));
 const bound=h.calls.length;h.plan(()=>({}));await h.advance(4500);await h.click('Auto');await h.click('Refresh');ck('K7 no early new GET after short expiry',h.calls.length===bound&&h.guard()&&stopped(h),JSON.stringify(h.calls.slice(bound)));
 // Symmetric long radar request already sent, current graph sees short 503.
 h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{code:429,ra:'130',delay:600}:g.p==='time'?{code:503,ra:'5',delay:150}:{});
 const begin=h.calls.length,late=h.radarGet('exchangeInfo',true);await h.advance(60);await h.click('Refresh');await h.advance(1000);await late;
 const r=h.calls.slice(begin).find(g=>g.p==='exchangeInfo');ck('reverse K7 long radar headers actually observed',r?.code===429&&r.headers===600,JSON.stringify(r));
 ck('reverse K7 long hold recorded after graph short',guards(h).length===2,JSON.stringify(guards(h)));
 const z=h.calls.length;h.plan(()=>({}));await h.advance(21000);await h.click('Refresh');ck('reverse K7 no premature dispatch after own 20s',h.calls.length===z&&h.guard(),JSON.stringify(h.calls.slice(z)));

 // A short hold expires before the longer graph header becomes observable.
 h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{code:503,ra:'5',delay:150}:g.p==='klines'?{code:429,ra:'130',delay:6000}:{});
 await h.click('Refresh');await h.advance(60);const first=h.radarGet();await h.advance(5300);await first;
 const b=h.calls.length;await h.click('Auto');await h.click('Refresh');
 ck('K7 expiry before late headers: guard pending, zero new GET',h.calls.length===b&&h.guard(),h.notice());
 await h.advance(700);ck('K7 after late headers: long hold retained',guards(h).includes('enot-radar-pause-v1:'+(NOW+136000))&&h.guard(),JSON.stringify(guards(h)));
 // Radar retention must not multiply the fourteen-worker scan pool.
 h=sim();await tick();let i=0;h.plan(g=>g.p==='exchangeInfo'?{code:++i===1?429:200,ra:'130',delay:600}:g.p==='time'?{code:503,ra:'5',delay:150}:{});
 const batch=h.radarBatch(15);await h.advance(60);await h.click('Refresh');await h.advance(1000);await Promise.all(batch);
 ck('radar transport cap fourteen across cancellation',h.calls.filter(g=>g.p==='exchangeInfo').length===14,JSON.stringify(h.calls.filter(g=>g.p==='exchangeInfo').length));
 ck('all radar statuses observed, no stale body parsed',h.calls.filter(g=>g.p==='exchangeInfo').every(g=>g.headers===600&&!g.json),JSON.stringify(h.calls.filter(g=>g.p==='exchangeInfo').map(g=>[g.headers,g.code,g.json])));
 ck('batch long hold survives short graph hold',guards(h).length===2&&h.guard());
 for(const late of [{opaque:true,delay:600},{delay:20000},{code:403,delay:600}]){
  h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?late:g.p==='time'?{code:503,ra:'5',delay:150}:{});
  const deferred=h.radarGet('exchangeInfo',true);await h.advance(60);await h.click('Refresh');await h.advance(8000);await deferred;
  const edge=h.calls.length;h.plan(()=>({}));await h.advance(60000);await h.click('Refresh');await h.click('Auto');
  ck('late radar unknown/forbidden sticky '+JSON.stringify(late),h.calls.length===edge&&h.guard()&&stopped(h),h.notice());
 }
 // K8: lose storage after healthy startup, server refusal is observed.
 h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{code:429,ra:'130',delay:150}:{});const pending=h.radarGet();h.blocked(true);await h.advance(150);await pending;h.guard();h.guard();
 ck('K8 failure warning keeps reload and other doc caution',/перезагруз|другой вклад/i.test(h.other.pauseWarning.textContent||'')&&/сохран|запрет/i.test(h.other.pauseWarning.textContent||''),h.other.pauseWarning.textContent);
 // Reload cannot read any previous hold. Compare startup and explicit actions.
 h=sim(true);await tick();ck('K8 blocked store on cold opening: no GET',h.calls.length===0,JSON.stringify(h.calls));
 await h.click('Refresh');await h.click('Auto');await h.advance(100);ck('K8 cold blocked store: explicit requests fail closed',h.calls.length===0&&stopped(h)&&noPrice(h),JSON.stringify(h.calls));
 await h.click('Archive');ck('K8 cold blocked storage: archive no GET',h.calls.length===0&&/Архив/.test(h.ids.swMeta.textContent)&&noPrice(h));
 h=sim(false,new Map(),true);await tick();await h.click('Auto');await h.click('Refresh');
 ck('K8 readable but write unavailable on startup: zero GET',h.calls.length===0&&h.guard(),h.notice());
 h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{code:429,ra:'130',delay:150}:{});const wr=h.radarGet();h.writeFail(true);await h.advance(150);await wr;
 const w=h.calls.length;h.writeFail(false);h.plan(()=>({}));await h.advance(200000);await h.click('Refresh');await h.click('Auto');
 ck('K8 failed write remains sticky in current doc even after temporary recovery',h.calls.length===w&&h.guard()&&/не сохранена/i.test(h.other.pauseWarning.textContent),h.other.pauseWarning.textContent);
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
