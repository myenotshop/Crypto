'use strict';
// K9 and rapid-cycle witness: synthetic DOM, abort-aware fake fetch and deterministic timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-pause-display-rate1199.cjs Enot-SYNTHETIC.html [display|rate|all]
// display is the accepted K9 regression. rate is an experimental acceptance
// matrix: deliberately fails on unchanged G/H1, not a release criterion passed.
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
 return {ids,other,calls,store,peerHold:(until,http=429)=>{const key='enot-radar-pause-v1:'+until,value=JSON.stringify({at:clock,until,http});store.set(key,value);for(const f of storageListeners)f({key,newValue:value,storageArea:db})},blocked:v=>blocked=v,writeFail:v=>writeFail=v,guard:()=>window.qaGuard(),notice:()=>window.qaNotice(),radar:()=>window.qaRunning(),radarBatch:n=>{const signal=window.qaStart();return Array.from({length:n},()=>window.qaGet('exchangeInfo',signal).catch(e=>e))},radarGet:(p='exchangeInfo',start=false)=>window.qaGet(p,start?window.qaStart():new AbortController().signal).catch(e=>e),max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};

const guards=h=>[...h.store.keys()].filter(k=>k.startsWith('enot-radar-pause-v1:'));

const mode=process.argv[3]||'display';
A.ok(['display','rate','all'].includes(mode));
(async()=>{
 if(mode==='display'||mode==='all'){
 // K9: the already visible shared pause must track a later longer one
 // without a manual refresh; guard and displayed deadline must agree.
 for(const [code,ra,delay,short] of [[429,'130',600,'5'],[503,'30',600,'5'],[429,'130',3000,'1'],[418,null,600,'5']]){
  const h=sim();await tick();h.plan(g=>g.p==='exchangeInfo'?{code:503,ra:short,delay:150}:g.p==='klines'?{code,ra,delay}:{});
  await h.click('Refresh');await h.advance(60);const p=h.radarGet();await h.advance(200);await p;const before=h.ids.swStatus.textContent;
  const edge=h.calls.length;await h.advance(delay);const after=h.ids.swStatus.textContent;
  ck('K9 '+code+'/'+ra+' after '+short+'s: displayed deadline follows guard',before!==after&&after===h.notice()&&after===h.other.msg.textContent&&h.guard()&&h.calls.length===edge&&stopped(h)&&noPrice(h),JSON.stringify({before,after,notice:h.notice()}));
 }
 for(const view of ['Archive','5m']){
  const h=sim();await tick();await h.period('5m');await h.period('15m');h.plan(g=>g.p==='exchangeInfo'?{code:503,ra:'5',delay:150}:g.p==='klines'?{code:429,ra:'130',delay:600}:{});
  await h.click('Refresh');await h.advance(60);const p=h.radarGet();await h.advance(200);await p;
  if(view==='Archive')await h.click('Archive');else await h.period(view);
  const snap=[h.ids.swFeed.textContent,h.ids.swStatus.textContent,h.ids.swMeta.textContent,h.ids.swCanvas.innerHTML].join('|');
  const n=h.calls.length;await h.advance(600);ck('K9 late hold leaves intentional '+view+' display unchanged',snap===[h.ids.swFeed.textContent,h.ids.swStatus.textContent,h.ids.swMeta.textContent,h.ids.swCanvas.innerHTML].join('|')&&h.guard()&&h.calls.length===n);
 }
 // Writer status changes while graph stopped; a storage event must update
 // an existing shared status without turning an intentional cache into a pause.
 let peer=sim();await tick();peer.peerHold(NOW+120000);await tick();const shortNotice=peer.ids.swStatus.textContent;
 peer.peerHold(NOW+180000);await tick();ck('K9 peer event extends an already visible shared deadline',shortNotice!==peer.ids.swStatus.textContent&&peer.ids.swStatus.textContent===peer.notice()&&stopped(peer)&&noPrice(peer));
 peer=sim();await tick();peer.plan(()=>({code:429,ra:'130'}));await peer.click('Refresh');const own=peer.ids.swStatus.textContent;
 peer.peerHold(NOW+180000);await tick();ck('K9 own current 429 then longer peer hold: tracked status updates',own!==peer.ids.swStatus.textContent&&peer.ids.swStatus.textContent===peer.notice()&&stopped(peer));
 let badStore=sim();await tick();badStore.plan(g=>g.p==='exchangeInfo'?{code:503,ra:'5',delay:150}:g.p==='klines'?{code:429,ra:'130',delay:600}:{});
 await badStore.click('Refresh');await badStore.advance(60);const ps=badStore.radarGet();await badStore.advance(200);await ps;
 const initial=badStore.ids.swStatus.textContent;badStore.blocked(true);await badStore.advance(600);
 ck('K9 storage fails after first hold: longer in-document notice and critical warning',badStore.ids.swStatus.textContent!==initial&&badStore.ids.swStatus.textContent===badStore.notice()&&/сохранена/.test(badStore.other.pauseWarning.textContent||'')&&badStore.guard());
 }
 if(mode==='rate'||mode==='all'){
 // Fast successful complete cycles: 120 refreshes in 6s, no pending before next click.
 let h=sim();await tick();let at=h.calls.length;
 for(let i=0;i<120;i++){await h.click('Refresh');await h.advance(50)}
 let sent=h.calls.slice(at);ck('fast complete cycles <= 16 simulated GET/6s',sent.length<=16,JSON.stringify({calls:sent.length,max:h.max()}));
 await h.advance(1100);
 ck('latest choice restores live graph after burst',!stopped(h)&&!noPrice(h));
 // Long pending first refusal and fast following 200s, before status is visible.
 h=sim();await tick();let first=true;h.plan(g=>g.p==='klines'&&first?(first=false,{code:429,ra:'130',delay:5000}):{});
 at=h.calls.length;for(let i=0;i<120;i++){await h.click('Refresh');await h.advance(50)}
 sent=h.calls.slice(at);const late=sent.find(g=>g.code===429);
 ck('held 429 observed and no more than 14 simulated GET before status',!!late&&sent.filter(g=>g.t<late.headers).length<=14,JSON.stringify({calls:sent.length,header:late?.headers}));
 ck('held 429: zero dispatch after status, no stale price',!!late&&sent.every(g=>g.t<=late.headers)&&h.guard()&&stopped(h)&&noPrice(h));
 for(const stop of ['Auto','Archive','hidden']){
  h=sim();await tick();await h.click('Refresh');await h.click('Refresh');const q=h.calls.length;
  const wasQueued=/жду последний выбор/.test(h.ids.swStatus.textContent||'');
  if(stop==='hidden')await h.hide(true);else await h.click(stop);
  await h.advance(2000);ck('rate queue cancelled by '+stop,wasQueued&&h.calls.length===q&&noPrice(h),JSON.stringify({wasQueued,delta:h.calls.length-q}));
 }
 h=sim();await tick();await h.click('Refresh');await h.click('Refresh');let q=h.calls.length;
 h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await h.click('Auto');await h.period('5m');
 await h.advance(1100);
 ck('rate queue latest symbol/period, no stale dispatch',h.calls.length===q+2&&h.calls.at(-1).sym==='ETHUSDT'&&h.calls.at(-1).frame==='5m'&&/ETHUSDT/.test(h.ids.swPrice.textContent||''),JSON.stringify(h.calls.slice(q)));
 // Idle refill is capped to burst 2; clocks do not accumulate unbounded credit.
 h=sim();await tick();await h.click('Auto');await h.advance(100000);h.plan(()=>({}));q=h.calls.length;
 for(let i=0;i<20;i++)await h.click('Refresh');
 ck('rate idle refill bounded: at most two complete cycles in immediate burst',h.calls.length-q<=4,JSON.stringify({delta:h.calls.length-q}));
 await h.advance(1100);ck('queued intent runs only after refill',h.calls.length===q+6&&/Разовый снимок/.test(h.ids.swFeed.textContent||''),JSON.stringify({delta:h.calls.length-q}));

 }
 console.log(mode+' '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
