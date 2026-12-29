'use strict';
// Stopped notice: new restrictions after completed shared/local status; isolated synthetic VM.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-notice-transition1233.cjs Enot-SYNTHETIC.html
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
 return {ids,other,calls,store,wallShift:v=>wallShift=v,peerHold:(until,http=429,dispatch=true)=>{const key='enot-radar-pause-v1:'+until,value=JSON.stringify({at:Math.floor(clock),until,http});store.set(key,value);if(dispatch)for(const f of storageListeners)f({key,newValue:value,storageArea:db})},blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),expire:()=>window.qaExpire(),stopRadar:()=>window.qaStop(),normalStop:()=>window.qaNormalStop(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};



const status=h=>h.ids.swStatus.textContent||'', feed=h=>h.ids.swFeed.textContent||'';
const good=h=>!stopped(h)&&!noPrice(h);
(async()=>{
 const cases=[{code:500},{code:503},{code:503,ra:'0'},{code:503,ra:'4'},{code:403},{opaque:true}];
 const completed=/пауза завершена/i, local=/до следующего запроса не менее (\d+) с/;
 for(const origin of ['shared','local'])for(const response of cases)for(const count of [1,14]){
  const h=sim();await tick();
  if(origin==='shared'){h.peerHold(NOW+1000,503);await h.advance(1500);h.expire();await tick()}
  else{
   // Create a genuine one-shot failure after explicit stop.
   await h.click('Auto');let i=0;h.plan(g=>g.p==='klines'&&i++===0?{code:500}:{});
   await h.click('Refresh');await h.advance(21000);h.expire();await tick()
  }
  const label=origin+' '+JSON.stringify(response)+' n='+count;
  ck(label+' initial completion',stopped(h)&&completed.test(status(h)),status(h));
  let i=0;h.plan(g=>g.p==='exchangeInfo'?i++===0?{...response,delay:700}:{delay:1700}:{});
  const p=h.radarBatch(count);await h.advance(100);h.normalStop();await h.advance(601);
  const at=h.calls.length,first=status(h),known=response.code===500||response.code===503&&(!response.ra||response.ra==='0'),timed=response.code===503&&response.ra==='4';
  ck(label+' immediately truthful',stopped(h)&&!completed.test(first)&&(known?local.test(first):timed?first.includes('Пауза'):first.includes('остановлен')),first);
  await h.advance(1000);await Promise.all(p);h.expire();await tick();
  ck(label+' after tick and settling',stopped(h)&&!completed.test(status(h))&&(known?Number(status(h).match(local)?.[1])>=18:timed?status(h).includes('Пауза'):status(h).includes('остановлен')),status(h));
  if(known||timed){
   const duration=known?20000:4000;
   await h.advance(duration-1002);h.expire();await tick();
   ck(label+' before expiry no dispatch',h.calls.length===at&&stopped(h)&&!completed.test(status(h)),status(h));
   await h.advance(1002);h.expire();await tick();
   ck(label+' after expiry stopped completion',h.calls.length===at&&stopped(h)&&completed.test(status(h)),status(h));
   h.plan(()=>({}));await h.click('Refresh');
   ck(label+' explicit one shot only',stopped(h)&&h.calls.length===at+2,JSON.stringify(h.calls.slice(at)));
  }else{
   await h.advance(131000);h.expire();await tick();
   ck(label+' sticky remains stopped',h.calls.length===at&&stopped(h)&&!completed.test(status(h)),status(h));
   await h.click('Refresh');ck(label+' explicit blocked',h.calls.length===at&&stopped(h),status(h));
  }
 }
 // An independent archive remains untouched even though guard advances.
 for(const resp of cases){
  const h=sim();await tick();h.peerHold(NOW+1000,503);await h.advance(1500);h.expire();await tick();
  await h.click('Archive');const before=[status(h),feed(h),h.ids.swCanvas.innerHTML];
  h.plan(g=>g.p==='exchangeInfo'?{...resp,delay:700}:{});
  const p=h.radarBatch(1);await h.advance(100);h.normalStop();const at=h.calls.length;
  await h.advance(25000);await Promise.all(p);h.expire();await tick();
  ck('archive stays independent '+JSON.stringify(resp),stopped(h)&&h.calls.length===at&&JSON.stringify(before)===JSON.stringify([status(h),feed(h),h.ids.swCanvas.innerHTML]),status(h));
 }
 console.log('notice-transition '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
