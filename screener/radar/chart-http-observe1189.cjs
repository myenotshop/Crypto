'use strict';
// Isolated test: synthetic DOM, abort-aware fake fetch and deterministic timers.
// Counts simulated dispatch/abort/headers, not actual server packets.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tick=()=>new Promise(r=>setImmediate(r)),NOW=Date.UTC(2026,11,28,21,7);
A.ok(raw.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
function sim(){
 const ids={},other={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=NOW,seq=0,plan=()=>({}),inflight=0,max=0;const calls=[],store=new Map(),timers=new Map(),visibility=[],storageListeners=[];
 const db={get length(){return store.size},key:i=>[...store.keys()][i],getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
 const doc={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visibility.push(f)},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return clock}}
 const later=(f,t)=>{const id=++seq;timers.set(id,{f,at:clock+t});return id},clear=id=>timers.delete(id);
 const fetch=(url,{signal}={})=>{
  const u=new URL(url),p=u.pathname.split('/').at(-1);A.equal(u.origin,'https://fapi.binance.com');A.ok(['time','klines'].includes(p));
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
 return {ids,calls,store,max:()=>max,plan:f=>plan=f,async click(k){ids['sw'+k].onclick();await tick()},async period(p){ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},async hide(v){doc.hidden=v;for(const f of visibility)f();await tick()},async advance(n){const end=clock+n;for(let i=0;i<10000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);next[1].f();await tick()}throw Error('timer loop')}};
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const ck=(s,v,details='')=>{n++;if(!v)bad++;console.log(v?'PASS':'FAIL',s,details)};
async function spam(h,n,step){for(let i=0;i<n;i++){await h.click('Refresh');await h.advance(step)}}
(async()=>{
 for(const [code,ra,step,delay] of [[429,'130',100,150],[429,'130',300,400],[418,null,100,150],[503,'60',100,150],[503,null,100,150],[403,null,100,150]]){
  const h=sim();await tick();h.plan(()=>({code,ra,delay}));const start=h.calls.length;
  await spam(h,Math.ceil(6000/step),step);const got=h.calls.slice(start),observed=got.filter(g=>g.headers!==undefined);
  ck(code+' '+ra+' first dispatched refusal observed despite supersession',got[0]?.headers===delay,JSON.stringify({count:got.length,first:got[0],observed:observed.length,max:h.max()}));
  ck(code+' '+ra+' no storm after first refusal',got.length<=2&&noPrice(h));
  if(code===429||code===418||code===503&&ra!==null)ck(code+' durable shared refusal and stop',h.store.size>0&&stopped(h));
  if(code===503&&ra===null)ck('unexposed 503 late response holds local lower bound',stopped(h)&&/отказ|пауза/i.test(h.ids.swStatus.textContent+' '+h.ids.swFeed.textContent));
  if(code===403)ck('late forbidden stops automatic request stream',stopped(h));
 }
 // Slow but successful superseded requests: no obsolete body parsing, no wrong UI, bounded transport.
 let h=sim();await tick();h.plan(()=>({delay:2500,offset:50}));const start=h.calls.length;
 await spam(h,25,100);h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await h.click('Auto');await h.period('5m');await h.advance(12000);
 const g=h.calls.slice(start);
 ck('bounded pending network with successful churn',h.max()<=2,JSON.stringify({max:h.max(),count:g.length}));
 ck('superseded 200 body not parsed',g.some(x=>x.bodyCancelled&&!x.json));
 ck('last intent ETH M5 becomes live, old data do not repaint',/ETHUSDT/.test(h.ids.swPrice.textContent)&&/5 м/.test(h.ids.swHeading.textContent),h.ids.swHeading.textContent);
 // Hard timeout of a logically cancelled graph transport is not proof of safe response.
 h=sim();await tick();h.plan(()=>({delay:20000}));const start2=h.calls.length;await spam(h,16,100);await h.advance(7000);
 ck('hard timeout bounded, no auto retries after unobserved obsolete status',h.max()<=2&&h.calls.slice(start2).some(x=>x.abort===7000)&&stopped(h)&&noPrice(h),JSON.stringify(h.calls.slice(start2)));
 // The local late-503 backoff cannot be shortened by manual refresh.
 h=sim();await tick();h.plan(()=>({code:503,delay:150}));await spam(h,2,100);await h.advance(100);let bound=h.calls.length;
 h.plan(()=>({}));await h.advance(19849);await h.click('Refresh');
 ck('late 503 without readable header: no GET before 20 s from last refusal',h.calls.length===bound&&stopped(h));
 await h.advance(101);await h.click('Refresh');ck('late 503: no automatic retry, explicit request after bound',h.calls.length===bound+2&&stopped(h)&&noPrice(h));
 // Unknown late transport and forbidden status cannot be cleared by repeated refresh.
 for(const response of [{opaque:true,delay:150},{code:403,delay:150}]){
  h=sim();await tick();h.plan(()=>response);await spam(h,2,100);await h.advance(100);bound=h.calls.length;h.plan(()=>({}));
  await h.advance(300000);await h.click('Refresh');await h.click('Auto');await h.click('Refresh');
  ck('unresolved obsolete transport/forbidden: manual/auto retries blocked',h.calls.length===bound&&stopped(h)&&noPrice(h));
  await h.click('Archive');ck('unresolved obsolete transport: archive retained without GET',h.calls.length===bound&&/Архив/.test(h.ids.swMeta.textContent)&&noPrice(h));
 }
 // A successful header is enough to abort old body promptly when user changes intent.
 h=sim();await tick();h.plan(()=>({bodyDelay:4000}));bound=h.calls.length;await h.click('Refresh');await h.advance(100);await h.click('Archive');await h.advance(4100);
 ck('200 headers observed; logical cancellation stops body and preserves archive',h.calls.length===bound+1&&h.calls[bound].json&&h.calls[bound].bodyAborted&&/Архив/.test(h.ids.swMeta.textContent)&&noPrice(h));
 // K6: after cancelling queued manual refresh via cached interval, label not stale.
 h=sim();await tick();await h.period('5m');await h.period('15m');await h.click('Auto');h.plan(()=>({delay:1000}));await h.click('Refresh');await h.click('Refresh');await h.click('Refresh');const k=h.calls.length;
 await h.period('5m');await h.advance(4000);
 ck('K6: cached interval chosen, no new GET, honest saved snapshot label',h.calls.length===k&&/5 м/.test(h.ids.swHeading.textContent)&&/снимок|сохранённый/i.test(h.ids.swFeed.textContent)&&!/короткая пауза/.test(h.ids.swFeed.textContent)&&noPrice(h),h.ids.swFeed.textContent);
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
