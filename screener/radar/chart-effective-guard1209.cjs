'use strict';
// Effective graph/radar guard presentation; synthetic DOM, abort-aware mocked fetch and timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-effective-guard1209.cjs Enot-SYNTHETIC.html
// No browser or external network requests.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tick=()=>new Promise(r=>setImmediate(r)),NOW=Date.UTC(2026,11,28,21,7);
A.ok(raw.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).map(s=>{
 const a='const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));';
 if(!s.includes(a))return s;
 A.equal(s.split(a).length,2);
 return s.replace(a,"window.qaGet=get;window.qaStart=()=>{running=true;ctrl=new AbortController();return ctrl.signal};window.qaGuard=()=>requestPause.refresh();window.qaNotice=()=>requestPause.notice();window.qaRunning=()=>running;window.qaExpire=()=>requestPause.expire();window.qaStop=()=>{requestPause.show()};"+a)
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
 return {ids,other,calls,store,peerHold:(until,http=429)=>{const key='enot-radar-pause-v1:'+until,value=JSON.stringify({at:clock,until,http});store.set(key,value);for(const f of storageListeners)f({key,newValue:value,storageArea:db})},blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),expire:()=>window.qaExpire(),stopRadar:()=>window.qaStop(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};


const status=h=>h.ids.swStatus.textContent||'', feed=h=>h.ids.swFeed.textContent||'';
const sharedText=h=>h.guard()&&status(h)===h.notice();
(async()=>{
 // Failure of the graph is followed by a longer shared restriction, both own
 // auto refresh and a one-shot refresh. The displayed cause must remain true.
 for(const [own,ra] of [[500,null],[503,'5']]){
  for(const active of [true,false]){
   for(const source of ['radar','peer']){
    const h=sim();await tick();if(!active)await h.click('Auto');
    h.plan(g=>g.p==='klines'?{code:own,ra}:g.p==='exchangeInfo'?{code:429,ra:'130',delay:600}:{});
    const pending=source==='radar'?h.radarGet():null;await tick();
    await h.click('Refresh');await h.advance(700);
    if(source==='peer'){h.peerHold(NOW+130700);await tick()}else await pending;
    const before=h.calls.length;
    ck('own '+own+'/'+ra+' active='+active+' '+source+' late shared notice',sharedText(h),status(h));
    await h.click('Refresh');
    ck('explicit refresh shows shared, not short retry',sharedText(h)&&h.calls.length===before,status(h));
    if(stopped(h))await h.click('Auto');else{await h.click('Auto');await h.click('Auto')}
    ck('explicit start does not promise short retry',sharedText(h)&&stopped(h)&&h.calls.length===before&&!/повтор через/.test(feed(h)),status(h)+' | '+feed(h));
    await h.advance(22000);ck('no dispatch after local retry deadline',h.calls.length===before&&noPrice(h));
   }
  }
 }
 // Own short *shared* 503 must preserve a longer local automatic backoff;
 // this is not a newly observed external 429.
 {
  const h=sim();await tick();h.plan(g=>g.p==='klines'?{code:503,ra:'2'}:{});await h.click('Refresh');let at=h.calls.length;
  await h.advance(500);await h.click('Refresh');h.plan(()=>({}));
  ck('own short 503 keeps local 20s retry and auto intent',!stopped(h)&&/20 с/.test(status(h))&&h.calls.length===at,status(h));
  await h.advance(19000);ck('own 503 no early GET',h.calls.length===at);
  await h.advance(1000);ck('own 503 healthy scheduled resume',!stopped(h)&&!noPrice(h)&&h.calls.length===at+2);
 }
 // A real external short hold is not the graph's own 503. Both reasons
 // stay visible; a tap during the hold must not arm unattended recovery.
 {
  const h=sim();await tick();h.plan(g=>g.p==='klines'?{code:500}:{});await h.click('Refresh');
  await h.advance(100);h.peerHold(NOW+2100,503);await tick();const at=h.calls.length;
  ck('short peer hold plus longer local retry',stopped(h)&&status(h).includes(h.notice())&&/не менее 20 с/.test(status(h)),status(h));
  await h.click('Auto');ck('explicit start during external short hold remains stopped',stopped(h)&&h.calls.length===at&&!/повтор через/.test(feed(h)),status(h)+' | '+feed(h));
  await h.advance(2500);h.expire();await tick();
  ck('after shared expiry local deadline remains visible',stopped(h)&&!h.guard()&&/не менее 18 с/.test(status(h)),status(h));
  await h.advance(18000);h.expire();await tick();
  ck('both expired: truthful notice and no automatic dispatch',stopped(h)&&/Локальная пауза завершена/.test(status(h))&&h.calls.length===at,status(h));
 }
 // After failed persistence and subsequent successful persistence, warning
 // must identify current longer restriction separately from failed write.
 {
  const h=sim();await tick();h.writeFail(true);h.plan(g=>g.p==='exchangeInfo'?{code:503,ra:'2'}:{});
  await h.radarGet();const old=h.other.pauseWarning.textContent;
  h.writeFail(false);h.plan(g=>g.p==='exchangeInfo'?{code:429,ra:'130'}:{});
  // The first hold forbids new dispatch; emulate a second already dispatched
  // status instead, below in the real pending pair.
  ck('first fault is sticky and warning recorded',h.guard()&&!!old&&noPrice(h));
 }
 {
  const h=sim();await tick();let first=true;
  h.plan(g=>g.p==='exchangeInfo'?(first?(first=false,{code:503,ra:'2',delay:50}):{code:429,ra:'130',delay:600}):{});
  const p=h.radarBatch(2);h.writeFail(true);await h.advance(100);h.stopRadar();const old=h.other.pauseWarning.textContent;
  h.writeFail(false);await h.advance(600);await Promise.all(p);
  const warning=h.other.pauseWarning.textContent||'';
  ck('failed T1 then persisted T2: warning updates current known scope',warning!==old&&warning.includes(h.notice())&&/сохран/.test(warning)&&h.guard(),warning);
  await h.advance(131000);h.expire();await tick();
  ck('sticky storage failure still true after known deadline',h.guard()&&/Хранилище/.test(status(h))&&/Хранилище/.test(h.other.msg.textContent||''),status(h)+' | '+h.other.msg.textContent);
 }
 // An observed short hold expires while a cancelled request later reports
 // either success or a sticky unavailable status. Only UI-owned status may change.
 for(const code of [200,403,'timeout']){
  const h=sim();await tick();let first=true;h.plan(g=>g.p==='exchangeInfo'?(first?(first=false,{code:503,ra:'1',delay:50}):{code:code==='timeout'?200:code,delay:code==='timeout'?8000:700}):{});
  const p=h.radarBatch(2);await h.advance(100);h.stopRadar();await h.advance(8000);await Promise.all(p);const at=h.calls.length;h.expire();await tick();
  ck('expiry late radar '+code+' status reconciles',code===200?(/завершена/.test(status(h))&&!h.guard()&&stopped(h)):(/неизвестен|отклонён/.test(status(h))&&h.guard()&&stopped(h)),status(h)+' | '+h.other.msg.textContent);
  ck('expiry late radar '+code+' no accidental automatic dispatch',h.calls.length===at&&noPrice(h));
 }
 // A graph's own late opaque failure blocks that graph after shared expiry,
 // even if radar is otherwise available.
 {
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{code:503,ra:'1',delay:100}:g.p==='klines'?{code:403,delay:600}:{});
  await h.click('Refresh');const p=h.radarGet();await h.advance(750);await p;await h.advance(1500);h.expire();await tick();
  ck('graph-only sticky failure distinguished after shared expiry',/Статус отменённого запроса/.test(status(h))&&!h.guard()&&stopped(h),status(h)+' | '+h.other.msg.textContent);
 }
 // Explicit offline view supersedes guard ownership.
 for(const view of ['Archive','5m','invalid','pause']){
  const h=sim();await tick();await h.period('5m');await h.period('15m');
  h.plan(g=>g.p==='klines'?{code:500}:g.p==='exchangeInfo'?{code:429,ra:'130'}:{});
  await h.click('Refresh');
  if(view==='Archive')await h.click('Archive');else if(view==='5m'){await h.click('Auto');await h.period('5m')}else if(view==='invalid'){h.ids.swSymbol.value='?';h.ids.swSymbol.oninput();await h.click('Refresh')}else await h.click('Auto');
  const snapshot=[status(h),feed(h),h.ids.swMeta.textContent,h.ids.swCanvas.innerHTML].join('|');
  await h.radarGet();h.expire();await tick();
  ck('explicit '+view+' preserved after shared event',snapshot===[status(h),feed(h),h.ids.swMeta.textContent,h.ids.swCanvas.innerHTML].join('|'));
 }
 console.log('effective '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
