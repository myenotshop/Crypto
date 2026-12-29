'use strict';
// Own 503 post-expiry confirmation and manual rearm; isolated synthetic VM.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-recovery-confirm1241.cjs Enot-SYNTHETIC.html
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
async function init(ra='2',rearm=false){
 const h=sim();await tick();let i=0;
 h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra}:g.p==='time'&&i>0?{delay:40}:{});
 await h.click('Refresh');const at=h.calls.length;
 A.equal(h.calls.at(-1).code,503);const W=Math.max(20000,+ra*1000);
 if(rearm){await h.advance(5000);await h.click('Auto');await h.click('Auto');A.equal(h.calls.length,at)}
 return {h,at,W,elapsed:rearm?5000:0};
}
(async()=>{
 for(const ra of ['2','30'])for(const late of [0,20,60,120,180,230,249,250,400,1500])for(const rearm of (ra==='2'?[false,true]:[false])){
  const {h,at,W,elapsed}=await init(ra,rearm);
  await h.advance(W-elapsed-500);h.stall(500+late);await h.advance(0);
  const tag=ra+'/'+late+'/'+(rearm?'rearmed':'original');
  ck(tag+' no new dispatch at stale wake',h.calls.length===at&&noPrice(h),JSON.stringify(h.calls.slice(at)));
  // Peer write occurred in a separate document near W, invisible to this VM
  // until three milliseconds after the scheduled callback actually runs.
  await h.advance(3);h.peerHold(NOW+W+8000,503,true,NOW+W-5);
  await h.advance(600);h.expire();await tick();
  ck(tag+' delivery within confirmation stops/no klines',h.calls.length===at&&stopped(h)&&h.guard(),status(h));
  await h.advance(9000);h.expire();await tick();
  ck(tag+' no automatic revival after peer expiry',h.calls.length===at&&stopped(h));
 }
 for(const [ra,rearm] of [['2',false],['2',true],['30',false]]){
  const {h,at,W,elapsed}=await init(ra,rearm);
  await h.advance(W-elapsed);ck('no peer '+ra+'/'+rearm+' at deadline',h.calls.length===at&&!stopped(h)&&/Проверка восстановления/.test(status(h)),status(h));
  await h.advance(499);ck('no peer before confirm '+ra+'/'+rearm,h.calls.length===at);
  await h.advance(1);ck('no peer after confirm '+ra+'/'+rearm,h.calls.length===at+1&&!stopped(h));
  await h.advance(40);ck('no peer recovers normally '+ra+'/'+rearm,h.calls.length===at+2&&good(h));
 }
 for(const action of ['Refresh','period','hide','Auto','Archive']){
  const {h,at,W}=await init();await h.advance(W+200);
  if(action==='period')await h.period('5m');else if(action==='hide')await h.hide(true);else await h.click(action);
  await h.advance(300);ck(action+' cancelled earlier confirmation',h.calls.length===at,status(h));
  if(action==='Refresh'||action==='period'){
   await h.advance(240);ck(action+' one latest dispatch',h.calls.length===at+2&&good(h)&&(action!=='period'||h.calls.at(-1).frame==='5m'),JSON.stringify(h.calls.slice(at)));
  }else if(action==='hide'){
   await h.hide(false);await h.advance(499);ck('visible again waits full window',h.calls.length===at);
   await h.advance(41);ck('visible recovers',h.calls.length===at+2&&good(h));
  }else{await h.advance(30000);ck(action+' remains stopped',h.calls.length===at&&stopped(h));}
 }
 {
  const {h,at,W}=await init();await h.advance(W+400);h.stall(500);await h.advance(0);
  ck('stall in confirmation fails closed',stopped(h)&&h.calls.length===at&&/таймер/.test(feed(h)),feed(h));
  await h.click('Auto');await h.advance(499);ck('explicit after failed confirmation waits',h.calls.length===at);
  await h.advance(41);ck('explicit resumes after confirm',h.calls.length===at+2&&good(h));
 }
 {
  const {h,at,W}=await init();await h.click('Auto');await h.advance(W);await h.click('Refresh');
  ck('manual snapshot waits even after own stop',h.calls.length===at&&stopped(h));
  await h.advance(540);ck('manual snapshot does not enable auto',h.calls.length===at+2&&stopped(h));
 }
 {
  const h=sim();await tick();let i=0;h.plan(g=>g.p==='klines'&&i++===0?{code:500}:{});
  await h.click('Refresh');const at=h.calls.length;await h.advance(20000);
  ck('ordinary HTTP500 unaffected',h.calls.length===at+2&&good(h));
 }

 // A peer can become visible without delivery of a storage event. The
 // callback must still re-read guard state; provenance may not be dropped
 // merely because an initial eligible read succeeded.
 for(const event of [true,false]){
  const {h,at,W}=await init();await h.advance(W+100);
  h.peerHold(NOW+W+8000,503,event,NOW+W-5);
  await h.advance(500);
  ck('peer visible during confirmation event='+event,h.calls.length===at&&stopped(h)&&h.guard(),status(h));
 }
 {
  const {h,at,W}=await init();await h.advance(W+100);h.blocked(true);
  await h.advance(500);
  ck('storage becomes unreadable during confirmation',h.calls.length===at&&stopped(h),status(h));
 }
 {
  const {h,at,W}=await init();await h.click('Auto');await h.advance(W);await h.click('Refresh');await h.hide(true);await h.advance(1000);
  ck('one-shot hidden cancels confirmation',h.calls.length===at&&stopped(h));
  await h.hide(false);await h.advance(1000);
  ck('one-shot visibility return cannot revive intent',h.calls.length===at&&stopped(h));
 }
 // Late radar status moves the effective local lower bound, and Q waits
 // after that actual deadline instead of the old graph timer.
 {
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2',delay:100}:g.p==='exchangeInfo'?{code:500,delay:1000}:{});
  await h.click('Refresh');const pending=h.radarBatch(1);await h.advance(50);h.normalStop();await h.advance(1000);await Promise.all(pending);
  const at=h.calls.length;await h.advance(19450);ck('late radar effective deadline still held',h.calls.length===at);
  await h.advance(500);ck('late radar opens confirmation not transport',h.calls.length===at&&/Проверка восстановления/.test(status(h)),status(h));
  await h.advance(500);ck('late radar quiet recovery',h.calls.length===at+2&&good(h));
 }
 // Separate witness: if a peer record stays unseen through the entire
 // confirmation window, Q still dispatches. Not counted as a PASS.
 {
  const {h,at,W}=await init();await h.advance(W+500);
  console.log('LIMITATION peer view stale >500ms: early dispatch='+String(h.calls.length-at));
  h.peerHold(NOW+W+8000,503,true,NOW+W-5);await h.advance(100);
  A.ok(stopped(h));
 }
 console.log('recovery-confirm '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
