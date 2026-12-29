'use strict';
// Late radar refusal, latest frame and explicit one-shot intent: synthetic DOM, abort-aware fake fetch and deterministic timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-intent-recovery1213.cjs Enot-SYNTHETIC.html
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


const status=h=>h.ids.swStatus.textContent||'', feed=h=>h.ids.swFeed.textContent||'';
const fresh=h=>!stopped(h)&&!noPrice(h);
(async()=>{
 // One late 5xx from the stopped radar is local to graph recovery, not a
 // healthy status, not an exchange-wide deadline and not a reason to lose intent.
 for(const [code,ra] of [[500,null],[503,null],[503,'0']])for(const waiting of [true,false]){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='exchangeInfo'?i++===0?{delay:700,code,ra}:{delay:2000}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();if(waiting)await h.click('Refresh');const at=h.calls.length;
  await h.advance(2200);await Promise.all(p);
  ck('late '+code+'/'+ra+' waiting='+waiting+' active local backoff',!stopped(h)&&noPrice(h)&&!h.guard()&&h.calls.length===at,status(h)+' | '+feed(h));
  await h.period('1m');await h.click('Refresh');await h.advance(18000);
  ck('no dispatch before 20s from late '+code+'; latest 1m selected',h.calls.length===at&&noPrice(h));
  await h.advance(500);ck('one scheduled 1m recovery',fresh(h)&&h.calls.length===at+2&&h.calls.at(-1).frame==='1m',JSON.stringify(h.calls.slice(at)));
 }
 // Two late temporary failures extend the local lower bound; neither a
 // user refresh nor visibility return may shorten it or queue many GETs.
 {
  const h=sim();await tick();let i=0;h.plan(g=>g.p==='exchangeInfo'?i++===0?{code:500,delay:500}:i===2?{code:503,ra:'0',delay:3000}:{delay:1000}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.click('Refresh');const at=h.calls.length;
  await h.advance(3300);await Promise.all(p);await h.hide(true);await h.advance(100);await h.hide(false);await h.click('Refresh');
  await h.advance(19400);ck('second failure extends 20s, visibility/refresh no bypass',h.calls.length===at&&!stopped(h));
  await h.advance(200);ck('one recovery after second deadline',h.calls.length===at+2&&fresh(h),JSON.stringify(h.calls.slice(at)));
 }
 // A local wait cannot resurrect explicit cancellations and must not
 // silently extend a shared hold into automatic recovery.
 for(const action of ['Auto','Archive','symbol','hidden','peer','late429','late403','fault']){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='exchangeInfo'?i++===0?{code:500,delay:500}:i===2&&action==='late429'?{code:429,ra:'130',delay:1500}:i===2&&action==='late403'?{code:403,delay:1500}:{delay:2000}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.click('Refresh');let at=h.calls.length;await h.advance(700);
  if(action==='symbol'){h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await tick()}
  else if(action==='hidden')await h.hide(true);
  else if(action==='peer')h.peerHold(NOW+3100,503);
  else if(action==='fault')h.blocked(true);
  else if(!action.startsWith('late')){if(action==='Auto'&&stopped(h)){/* original candidate already lost active intent */}else await h.click(action)}
  await h.advance(24000);await Promise.all(p);
  ck('no revival after '+action,h.calls.length===at&&noPrice(h)&&(action==='hidden'||stopped(h)),JSON.stringify({extra:h.calls.length-at,auto:h.ids.swAuto.textContent,status:status(h)}));
 }
 // Actually observed short shared refusal cannot turn back into benign
 // late 5xx when its wall deadline has passed before the last header.
 {
  const h=sim();await tick();let i=0;h.plan(g=>g.p==='exchangeInfo'?i++===0?{code:503,ra:'1',delay:100}:{code:500,delay:3000}:{});
  const p=h.radarBatch(14);await h.advance(150);const at=h.calls.length;await h.advance(25000);await Promise.all(p);
  ck('real short hold then late 5xx: no auto resurrection',h.calls.length===at&&stopped(h)&&noPrice(h));
 }
 // Frame selected during pending is not the displayed previous f.
 for(const action of ['Refresh','Auto','Enter']){
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{delay:2000}:{});const p=h.radarBatch(14);await h.advance(100);h.stopRadar();await h.period('1m');const at=h.calls.length;
  if(action==='Auto'){await h.click('Auto');await h.click('Auto')}else if(action==='Enter'){h.ids.swSymbol.onkeydown({key:'Enter'});await tick()}else await h.click('Refresh');
  await h.advance(2400);await Promise.all(p);
  ck('selected frame survives '+action,h.calls.length===at+2&&h.calls.at(-1).frame==='1m'&&fresh(h),JSON.stringify(h.calls.slice(at)));
 }
 // One-shot is one explicit network refresh, not automatic mode or stale wait.
 for(const action of ['none','Archive','symbol','hidden','peer','late500','fault','timeout']){
  const h=sim();await tick();await h.click('Auto');let i=0;h.plan(g=>g.p==='exchangeInfo'?i++===0&&action==='late500'?{code:500,delay:700}:action==='timeout'?{delay:8000}:{delay:2000}:{});
  const p=h.radarBatch(14);await h.advance(100);h.stopRadar();h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await h.period('1m');await h.click('Refresh');const at=h.calls.length;
  if(action==='Archive')await h.click('Archive');else if(action==='symbol'){h.ids.swSymbol.value='SOL';h.ids.swSymbol.oninput();await tick()}else if(action==='hidden')await h.hide(true);else if(action==='peer')h.peerHold(NOW+130000);else if(action==='fault')h.blocked(true);
  await h.advance(25000);await Promise.all(p);
  const good=action==='none'?h.calls.length===at+2&&h.calls.at(-1).sym==='ETHUSDT'&&h.calls.at(-1).frame==='1m'&&stopped(h)&&/Разовый снимок/.test(feed(h))&&!/жду статусы/.test(status(h)):
   h.calls.length===at&&stopped(h)&&noPrice(h)&&!(/жду статусы/.test(status(h))&&action!=='peer')&&!/жду статусы/.test(feed(h));
  ck('one-shot '+action,good,JSON.stringify({extra:h.calls.slice(at),auto:h.ids.swAuto.textContent,status:status(h),feed:feed(h)}));
 }
 // Offline archive selection during a late temporary result never starts market.
 {
  const h=sim();await tick();await h.click('Archive');h.plan(g=>g.p==='exchangeInfo'?{code:500,delay:700}:{});const p=h.radarBatch(14);await h.advance(100);h.stopRadar();const at=h.calls.length;
  await h.period('1m');await h.advance(25000);await Promise.all(p);
  ck('offline archive remains offline after late 500',h.calls.length===at&&stopped(h)&&/Архив/.test(feed(h)),JSON.stringify({extra:h.calls.slice(at),feed:feed(h)}));
 }
 console.log('intent-recovery '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
