'use strict';
// Own 503 overdue callback and delayed cross-document storage visibility; isolated synthetic VM.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-expiry-stall1236.cjs Enot-SYNTHETIC.html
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
 const db={get length(){read();return store.size},key:i=>{read();return [...store.keys()][i]},getItem:k=>{read();return store.get(k)??null},setItem:(k,v)=>{read();if(typeof writeFail==='function'?writeFail(k,v):writeFail)throw Error('quota');store.set(k,v)},removeItem:k=>{read();store.delete(k)}};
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
 return {ids,other,calls,store,wallShift:v=>wallShift=v,peerHold:(until,http=429,dispatch=true,at=clock)=>{const key='enot-radar-pause-v1:'+until,value=JSON.stringify({at:Math.floor(at),until,http});store.set(key,value);if(dispatch)for(const f of storageListeners)f({key,newValue:value,storageArea:db})},blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),expire:()=>window.qaExpire(),stopRadar:()=>window.qaStop(),normalStop:()=>window.qaNormalStop(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},stall:n=>{clock+=n},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=Math.max(clock,next[1].at);timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};



const status=h=>h.ids.swStatus.textContent||'', feed=h=>h.ids.swFeed.textContent||'';
const good=h=>!stopped(h)&&!noPrice(h);
(async()=>{
 // Delay *visibility* of a peer's actual restriction in this VM; it is
 // already known by the peer at deadline-250. This models the observed
 // stale localStorage view, not actual browser IPC or a proof of atomicity.
 for(const ra of ['2','30'])for(const late of [400,900,5000])for(const mode of ['direct','radar']){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra}:g.p==='exchangeInfo'?{code:500,delay:1000}:g.p==='time'?{delay:50}:{});
  // Use a held time response only after the originating request has completed.
  await h.click('Refresh');await h.advance(60);
  const response=h.calls.find(g=>g.p==='klines'&&g.code===503);A.ok(response);
  let deadline=response.headers+Math.max(20000,+ra*1000);
  if(mode==='radar'){
   // Separate simulation where radar dispatched before the 503 headers.
   const v=sim();await tick();let q=0;
   v.plan(g=>g.p==='klines'&&q++===0?{code:503,ra,delay:100}:g.p==='exchangeInfo'?{code:500,delay:1000}:{});
   await v.click('Refresh');const pending=v.radarBatch(1);await v.advance(50);v.normalStop();await v.advance(1000);await Promise.all(pending);
   const last=Math.max(100+Math.max(20000,+ra*1000),21000);
   const at=v.calls.length;v.plan(g=>g.p==='time'?{delay:40}:{});
   await v.advance(last-1050-500);v.stall(500+late);await v.advance(0);
   const label='radar late '+ra+'/'+late;
   ck(label+' no automatic dispatch with stale peer view',v.calls.length===at&&stopped(v)&&noPrice(v),JSON.stringify(v.calls.slice(at)));
   v.peerHold(NOW+last+7750,503,true,NOW+last-250);
   await v.advance(100);v.expire();await tick();
   ck(label+' peer becomes visible; no additional GET',v.calls.length===at&&stopped(v)&&v.guard()&&!/завершена/.test(status(v)),status(v));
   await v.advance(8000-late);v.expire();await tick();
   ck(label+' no revival after peer expiry',stopped(v)&&v.calls.length===at,JSON.stringify(v.calls.slice(at)));
   continue
  }
  const at=h.calls.length;await h.advance(deadline-60-500);
  h.stall(500+late);await h.advance(0);
  const label='direct late '+ra+'/'+late;
  ck(label+' no automatic dispatch with stale peer view',h.calls.length===at&&stopped(h)&&noPrice(h),JSON.stringify(h.calls.slice(at)));
  h.peerHold(NOW+deadline+7750,503,true,NOW+deadline-250);
  await h.advance(100);h.expire();await tick();
  ck(label+' peer becomes visible; no additional GET',h.calls.length===at&&stopped(h)&&h.guard()&&!/завершена/.test(status(h)),status(h));
  await h.advance(8000-late);h.expire();await tick();
  ck(label+' no revival after peer expiry',stopped(h)&&h.calls.length===at,JSON.stringify(h.calls.slice(at)));
  h.plan(()=>({}));let before=h.calls.length;await h.click('Auto');
  ck(label+' explicit restart after verified hold',h.calls.length===before+2&&good(h),JSON.stringify(h.calls.slice(before)));
 }
 // Threshold controls, no peer. Normal own recovery retains auto.
 for(const late of [0,20,249,250,400]){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2'}:{});
  await h.click('Refresh');const at=h.calls.length;
  await h.advance(19500);h.stall(500+late);await h.advance(0);
  if(late<250)ck('own delay '+late+' normal auto',h.calls.length===at+2&&good(h),status(h));
  else{
   ck('own delay '+late+' conservative stop even without peer',h.calls.length===at&&stopped(h)&&/таймер/.test(feed(h)),feed(h));
   await h.advance(25000);h.expire();await tick();ck('no spontaneous restart '+late,h.calls.length===at&&stopped(h));
   await h.click('Auto');ck('explicit resumes '+late,h.calls.length===at+2&&good(h));
  }
 }
 // After an ordinary local period completes, a new peer hold becomes
 // visible in storage without a storage event. Tick must show the hold.
 for(const ra of ['4','30']){
  const h=sim();await tick();let i=0;await h.click('Auto');
  h.plan(g=>g.p==='klines'&&i++===0?{code:500}:{});
  await h.click('Refresh');await h.advance(21000);h.expire();await tick();
  const at=h.calls.length;ck('local completed before missed event '+ra,stopped(h)&&/Локальная пауза завершена/.test(status(h)),status(h));
  h.peerHold(NOW+21000+Number(ra)*1000,503,false);h.expire();await tick();
  ck('missed event notice updated '+ra,h.calls.length===at&&stopped(h)&&status(h).includes(h.notice())&&!/завершена/.test(status(h)),status(h));
  await h.advance(Number(ra)*1000+100);h.expire();await tick();
  ck('missed event expiry no auto '+ra,h.calls.length===at&&stopped(h)&&/завершена/.test(status(h)),status(h));
 }
 // No own lease: do not impose the new timer restriction on ordinary 500.
 {
  const h=sim();await tick();let i=0;h.plan(g=>g.p==='klines'&&i++===0?{code:500}:{});
  await h.click('Refresh');const at=h.calls.length;await h.advance(19500);h.stall(900);await h.advance(0);
  ck('ordinary temporary late timer still recovers',h.calls.length===at+2&&good(h),status(h));
 }
 // Conservatism is intentionally scoped to auto wake after own 503.
 // If an operator already stopped or chose archive, an elapsed timer
 // cannot restart it.
 for(const action of ['Auto','Archive']){
  const h=sim();await tick();let i=0;h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2'}:{});
  await h.click('Refresh');await h.advance(1000);await h.click(action);
  const at=h.calls.length,view=h.ids.swCanvas.innerHTML;h.stall(20000);await h.advance(0);
  ck('cancelled timer '+action+' no revival',h.calls.length===at&&stopped(h)&&h.ids.swCanvas.innerHTML===view,status(h));
 }
 // Explicit known limitation: a synthetic stale peer view during an
 // almost-on-time wake can still permit a request. This is a witness of
 // missing atomic coordination, deliberately NOT counted as a PASS.
 {
  const h=sim();await tick();let i=0;h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2'}:{});
  await h.click('Refresh');const at=h.calls.length;h.plan(g=>g.p==='time'?{delay:40}:{});
  await h.advance(19500);h.stall(520);await h.advance(0);
  console.log('LIMITATION stale view +20ms (no real IPC): dispatch before delivered peer = '+(h.calls.length-at));
  h.peerHold(NOW+27750,503,true,NOW+19750);await h.advance(100);await tick();
  if(h.calls.length>at+1||!stopped(h))throw Error('even visible peer failed to stop');
 }
 console.log('expiry-stall '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
