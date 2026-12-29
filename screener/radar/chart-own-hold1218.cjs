'use strict';
// Originating own 503 restriction + truthful local expiry; synthetic DOM, abort-aware mocked fetch and timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-own-hold1218.cjs Enot-SYNTHETIC.html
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
 // Own 503, then success of already-dispatched radar requests. No external
 // refusal means local policy may retain already active intent, not dispatch early.
 for(const ra of ['2','30'])for(const count of [1,14])for(const normalStop of [false,true]){
  const h=sim();await tick();let once=true;
  h.plan(g=>g.p==='exchangeInfo'?{delay:4000}:g.p==='klines'&&once?(once=false,{code:503,ra,delay:300}):{});
  await h.click('Refresh');const p=h.radarBatch(count);await h.advance(100);
  // Normal stop here is simulated by existing requestPause.show only if held;
  // when requested, stop logically by delaying graph 503 and using actual stop hook.
  if(normalStop)h.normalStop();
  await h.advance(400);const at=h.calls.length;
  ck('own '+ra+' radar '+count+' stop='+normalStop+' remains active but held',!stopped(h)&&noPrice(h)&&h.guard(),status(h));
  await h.click('Refresh');await h.advance(3900);await Promise.all(p);
  const deadline=300+Math.max(20000,+ra*1000);
  await h.advance(deadline-4400-1);
  ck('no new dispatch before own+local deadline '+ra+'/'+count+'/'+normalStop,h.calls.length===at&&noPrice(h)&&!stopped(h),status(h));
  await h.advance(1002);
  ck('only scheduled recovery '+ra+'/'+count+'/'+normalStop,h.calls.length===at+2&&good(h),JSON.stringify(h.calls.slice(at)));
 }
 // Real clock rounding: after integer HTTP target, Date.now is truncated
 // while performance.now can be fractional. User actions cannot turn its own
 // known hold into an external restriction.
 for(const ra of ['2','5','30'])for(const fractional of [.125,.5,.875]){
  const h=sim();await tick();let once=true;h.plan(g=>g.p==='klines'&&once?(once=false,{code:503,ra}):{});
  await h.click('Refresh');let at=h.calls.length;await h.advance(150+fractional);await h.click('Refresh');await h.period('1m');
  ck('fractional own '+ra+'/'+fractional+' no false external',!stopped(h)&&h.calls.length===at&&noPrice(h),status(h));
  await h.advance(Math.max(20000,+ra*1000)-151-fractional);ck('fractional no early '+ra+'/'+fractional,h.calls.length===at);
  await h.advance(1001);ck('fractional recovery '+ra+'/'+fractional,h.calls.length===at+2&&good(h)&&h.calls.at(-1).frame==='1m');
 }
 // External hold even shorter than own, with and without delivered peer event.
 for(const source of ['peer','peer-no-event','radar','radar403','timeout','fault','manual']){
  const h=sim();await tick();let i=0,once=true;
  h.plan(g=>g.p==='exchangeInfo'?i++===0&&source==='radar'?{code:503,ra:'1',delay:800}:i===1&&source==='radar403'?{code:403,delay:800}:{delay:source==='timeout'?8000:2000}:g.p==='klines'&&once?(once=false,{code:503,ra:'5',delay:300}):{});
  await h.click('Refresh');const p=h.radarBatch(2);await h.advance(500);let at=h.calls.length;
  if(source==='peer'||source==='peer-no-event'){h.peerHold(NOW+1500,503,source==='peer');await h.click('Refresh')}
  if(source==='fault')h.blocked(true);
  if(source==='manual')await h.click('Auto');
  await h.advance(9000);await Promise.all(p);await h.advance(25000);
  ck('external/terminal '+source+' no auto resurrection',stopped(h)&&noPrice(h)&&h.calls.length===at,JSON.stringify({extra:h.calls.length-at,auto:h.ids.swAuto.textContent,status:status(h)}));
 }
 // Tracked guard must remain truthful even if user cancels an already
 // stopped intent. Explicit archive/cache/invalid view remains independent.
 for(const action of ['symbol','Range','Prev']){
  const h=sim();await tick();h.peerHold(NOW+5000,503);await h.advance(1000);
  if(action==='symbol'){h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput()}else if(action==='Range'){h.ids.swRange.value='8';h.ids.swRange.oninput({target:{value:'8'}})}else await h.click(action);
  await tick();h.peerHold(NOW+131000,429);await h.advance(200);h.expire();await tick();let at=h.calls.length;
  ck('cancel while stopped '+action+' follows longer shared deadline',status(h).includes(h.notice())&&stopped(h),status(h));
  await h.advance(131000);h.expire();await tick();ck('cancel while stopped '+action+' expiry truthful',/явного запуска/.test(status(h))&&h.calls.length===at&&stopped(h),status(h));
 }
 // Pending external status and local lower bound must both be visible.
 {
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'?{code:500}:g.p==='exchangeInfo'?i++===0?{code:503,ra:'5',delay:600}:{delay:4000}:{});
  const p=h.radarBatch(14);await h.click('Refresh');await h.advance(700);
  ck('external short with bound pending preserves local information',stopped(h)&&/Пауза до/.test(status(h))&&/не менее 20 с/.test(status(h)),status(h));
  await h.advance(4000);await Promise.all(p);
 }
 // Late own 500 after cancellation: local reason expires, never restarts.
 {
  const h=sim();await tick();h.plan(g=>g.p==='klines'?{code:500,delay:700}:{});await h.click('Refresh');await h.advance(100);await h.click('Auto');await h.click('Auto');await h.advance(1000);
  let at=h.calls.length;await h.advance(22000);h.expire();await tick();ck('late own 5xx expiry no stale delay',!/пауза не менее 20 с/.test(status(h))&&stopped(h)&&h.calls.length===at,status(h));
 }
 // Explicit one-shot outside actual shared remains stopped, no false promise.
 {
  const h=sim();await tick();await h.click('Auto');h.plan(g=>g.p==='klines'?{code:503,ra:'2'}:{});await h.click('Refresh');await h.advance(100);let at=h.calls.length;
  ck('one-shot own503 shows actual local deadline',/20 с/.test(status(h))&&stopped(h),status(h));
  await h.advance(22000);h.expire();await tick();ck('one-shot own503 expiry no stale promise',/завершена/.test(status(h))&&!/отложен|жду статусы/.test(feed(h))&&stopped(h)&&h.calls.length===at,status(h)+' | '+feed(h));
 }

 // Own lease expiry cannot authorize transport when wall clock rolled back.
 {
  const h=sim();await tick();let once=true;h.plan(g=>g.p==='klines'&&once?(once=false,{code:503,ra:'30'}):{});
  await h.click('Refresh');let at=h.calls.length;await h.advance(100);h.wallShift(-5000);await h.click('Refresh');
  await h.advance(29900);ck('wall rollback: no dispatch at monotonic deadline while wall hold remains',h.calls.length===at&&h.guard()&&noPrice(h));
  await h.advance(4900);ck('wall rollback: still held just before corrected wall deadline',h.calls.length===at&&h.guard());
  await h.advance(300);ck('wall rollback: only after both clocks permit',h.calls.length===at+2&&good(h));
 }
 // New observed external hold is not the own lease even if duration/deadline
 // is smaller or exactly equal, including a fresh storage read without event.
 for(const [until,event] of [[2000,false],[5000,true],[9000,false]]){
  const h=sim();await tick();let once=true;h.plan(g=>g.p==='klines'&&once?(once=false,{code:503,ra:'5'}):{});
  await h.click('Refresh');let at=h.calls.length;await h.advance(500);
  h.peerHold(NOW+until,503,event);await h.click('Refresh');await h.advance(25000);
  ck('peer '+until+' event='+event+' invalidates exact origin',h.calls.length===at&&stopped(h)&&noPrice(h),status(h));
 }
 // Fault persistence on own restriction cannot preserve active intent.
 for(const outcome of ['write','unknown']){
  const h=sim();await tick();h.plan(g=>g.p==='klines'?{code:503,ra:outcome==='unknown'?'junk':'2'}:{});
  if(outcome==='write')h.writeFail(true);
  await h.click('Refresh');let at=h.calls.length;await h.advance(25000);h.expire();
  ck('own '+outcome+' stays fail closed',h.calls.length===at&&stopped(h)&&noPrice(h)&&h.guard(),status(h));
 }
 // A 40/80 second local ladder stays visible after later radar 5xx.
 for(const rung of [40,80]){
  const h=sim();await tick();let j=0;
  h.plan(g=>g.p==='klines'&&j++<(rung===40?2:3)?{code:500}:g.p==='exchangeInfo'?{code:500,delay:700}:{});
  await h.click('Refresh');await h.advance(20000);if(rung===80)await h.advance(40000);
  const p=h.radarBatch(2);await h.advance(100);h.normalStop();let at=h.calls.length;
  await h.advance(1000);await Promise.all(p);const remaining=rung-1;
  ck('late radar 500 after rung '+rung+' truthful lower bound',status(h).includes('не менее '+Math.ceil(rung-.7)+' с')&&!stopped(h)&&noPrice(h),status(h));
  await h.advance(remaining*1000-101);ck('rung '+rung+' no early dispatch',h.calls.length===at);
  await h.advance(200);ck('rung '+rung+' active recovery',h.calls.length===at+2&&good(h));
 }
 console.log('own-hold '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
