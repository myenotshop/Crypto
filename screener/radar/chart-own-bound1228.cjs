'use strict';
// Exact-origin binding: known late temporary and external peer identity; isolated synthetic VM.
// Counts simulated dispatch/abort/headers, not actual server packets.
// Usage: node chart-own-bound1228.cjs Enot-SYNTHETIC.html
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
 const local=[{code:500},{code:503},{code:503,ra:'0'}];
 // Originating actual 503, then a known late temporary from exactly
 // that bound radar batch; local and shared maxima both enforced.
 for(const own of ['2','30'])for(const radar of local)for(const count of [1,14]){
  const h=sim();await tick();let i=0,j=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:own,delay:300}:g.p==='exchangeInfo'?j++===0?{...radar,delay:1000}:{delay:1700}:{});
  await h.click('Refresh');const p=h.radarBatch(count);await h.advance(100);h.normalStop();await h.advance(1800);await Promise.all(p);
  const at=h.calls.length,deadline=Math.max(300+Math.max(20000,+own*1000),21000),name=JSON.stringify([own,radar,count]);
  ck(name+' remains active after own-bound known temporary',!stopped(h)&&noPrice(h),status(h));
  ck(name+' shared and effective local notice',h.guard()&&status(h).includes(h.notice())&&(own!=='2'||/не менее/.test(status(h))),status(h));
  await h.period('1m');await h.advance(deadline-1901);
  ck(name+' no early GET until maximum',h.calls.length===at&&noPrice(h),JSON.stringify(h.calls.slice(at)));
  await h.advance(1001);
  ck(name+' exact latest one cycle',h.calls.length===at+2&&good(h)&&h.calls.at(-1).frame==='1m',JSON.stringify(h.calls.slice(at)));
 }
 // Late local error does not replace the originating wall-clock hold.
 {
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'30',delay:300}:g.p==='exchangeInfo'?{code:500,delay:1000}:{});
  await h.click('Refresh');const p=h.radarBatch(1);await h.advance(100);h.normalStop();await h.advance(400);
  h.wallShift(-5000);await h.advance(700);await Promise.all(p);const at=h.calls.length;
  ck('rollback with late local shows actual shared notice',!stopped(h)&&status(h).includes(h.notice()),status(h));
  await h.advance(29100);ck('rollback no dispatch at monotonic expiry',h.calls.length===at&&h.guard()&&!stopped(h));
  await h.advance(4999);ck('rollback no dispatch before wall expiry',h.calls.length===at&&h.guard());
  await h.advance(101);ck('rollback recovers after both clocks',h.calls.length===at+2&&good(h),JSON.stringify(h.calls.slice(at)));
 }
 // Older graph transport has not returned when current graph gets own503.
 for(const old of [{code:200},...local]){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'?i++===0?{...old,delay:3000}:i===2?{code:503,ra:'2',delay:100}:{}:{});
  await h.click('Refresh');await h.advance(1100);await h.period('1m');await h.advance(2000);
  const at=h.calls.length,deadline=old.code===200?21200:23000;
  ck('older graph '+JSON.stringify(old)+' retained',!stopped(h)&&noPrice(h)&&h.guard(),status(h));
  await h.advance(deadline-3101);ck('older graph no early '+JSON.stringify(old),h.calls.length===at);
  await h.advance(1001);ck('older graph recovery '+JSON.stringify(old),h.calls.length===at+2&&good(h)&&h.calls.at(-1).frame==='1m',JSON.stringify(h.calls.slice(at)));
 }
 // The older graph transport may carry an actual or unknown restriction.
 for(const old of [{code:403},{opaque:true},{code:429,ra:'1'},{code:503,ra:'1'}]){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'?i++===0?{...old,delay:3000}:i===2?{code:503,ra:'2',delay:100}:{}:{});
  await h.click('Refresh');await h.advance(1100);await h.period('1m');await h.advance(2000);
  const at=h.calls.length;await h.advance(130000);h.expire();await tick();
  ck('old graph actual/unknown '+JSON.stringify(old)+' stops',stopped(h)&&noPrice(h)&&h.calls.length===at,status(h));
 }
 // Actual external or unknown overrides provenance; exact same-document
 // reason and already-bound transport must not revive the graph.
 for(const radar of [{code:503,ra:'1'},{code:503,ra:'40'},{code:429,ra:'1'},{code:403},{opaque:true}]){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2',delay:300}:g.p==='exchangeInfo'?{...radar,delay:900}:{});
  await h.click('Refresh');const p=h.radarBatch(1);await h.advance(100);h.normalStop();let at=h.calls.length;
  await h.advance(1500);await Promise.all(p);await h.advance(131000);
  ck('external/unknown '+JSON.stringify(radar)+' stops, no resurrection',stopped(h)&&noPrice(h)&&h.calls.length===at,status(h));
 }
 for(const action of ['manual','archive','symbol','fault','peer-expired']){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2',delay:300}:g.p==='exchangeInfo'?{code:500,delay:2300}:{});
  await h.click('Refresh');const p=h.radarBatch(1);await h.advance(100);h.normalStop();await h.advance(400);
  if(action==='manual')await h.click('Auto');
  if(action==='archive')await h.click('Archive');
  if(action==='symbol'){h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();await tick()}
  if(action==='fault')h.blocked(true);
  if(action==='peer-expired')h.peerHold(NOW+1000,503,false);
  const at=h.calls.length;await h.advance(2500);await Promise.all(p);await h.advance(25000);
  ck('terminal '+action+' no revival',stopped(h)&&h.calls.length===at,status(h));
 }
 // Two simulated documents, shared storage, no artificially delivered
 // storage event. Peer response was dispatched before local own 503.
 // Later peer restriction can be shorter and expire before the only load.
 for(const [ra,delay] of [['1',900],['6',900],['30',300],['40',900]]){
  const db=new Map(),a=sim(false,db),b=sim(false,db);await tick();
  let ai=0,bi=0;
  a.plan(g=>g.p==='klines'&&ai++===0?{code:503,ra:'30',delay:300}:{});
  b.plan(g=>g.p==='klines'&&bi++===0?{code:503,ra,delay}:{});
  await a.click('Refresh');await b.click('Refresh');await a.advance(350);
  const key='enot-radar-pause-v1:'+(NOW+30300),before=db.get(key);const at=a.calls.length;
  await b.advance(delay+5);
  const peerKey='enot-radar-pause-v1:'+(NOW+delay+Number(ra)*1000);
  ck('peer actual durable '+ra+'/'+delay,db.has(peerKey)&&(peerKey!==key||db.get(key)!==before),JSON.stringify([...db].filter(([k])=>k.includes('pause-v1:'))));
  await a.advance(30300-350-1);
  ck('peer '+ra+' no early',a.calls.length===at);
  await a.advance(45000);a.expire();await tick();
  ck('peer differing identity after expiry '+ra+' stops',stopped(a)&&a.calls.length===at&&noPrice(a),status(a));
 }
 // The peer's expired short record may be cleaned before the local
 // document gets another tick. The new observation marker must remain.
 {
  const db=new Map(),a=sim(false,db),b=sim(false,db);await tick();let ai=0,bi=0;
  a.plan(g=>g.p==='klines'&&ai++===0?{code:503,ra:'30',delay:300}:{});
  b.plan(g=>g.p==='klines'&&bi++===0?{code:503,ra:'1',delay:900}:{});
  await a.click('Refresh');await b.click('Refresh');await a.advance(350);
  const at=a.calls.length,marker='enot-radar-pause-observation-v1',prior=db.get(marker);
  await b.advance(905);const peer=db.get(marker),peerKey='enot-radar-pause-v1:'+(NOW+1900);
  await b.advance(1100);db.delete(peerKey); // simulate cleanup of expired record, no event delivered
  ck('expired peer observation persists independently of deadline',typeof peer==='string'&&peer!==prior&&db.get(marker)===peer&&!db.has(peerKey));
  await a.advance(35000);a.expire();await tick();
  ck('expired cleaned peer identity stops without event',stopped(a)&&noPrice(a)&&a.calls.length===at,status(a));
 }
 // Missing or corrupted provenance must not re-arm the old active
 // intent even though all timed restrictions will eventually expire.
 for(const value of [null,'different-identity']){
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2'}:{});
  await h.click('Refresh');const at=h.calls.length;
  if(value===null)h.store.delete('enot-radar-pause-observation-v1');
  else h.store.set('enot-radar-pause-observation-v1',value);
  await h.advance(21000);h.expire();await tick();
  ck('lost provenance '+value+' no automatic recovery',stopped(h)&&h.calls.length===at&&noPrice(h),status(h));
 }
 // Persisting the actual deadline alone is not enough for provenance.
 {
  const h=sim();await tick();let i=0;
  h.plan(g=>g.p==='klines'&&i++===0?{code:503,ra:'2'}:{});
  h.writeFail(k=>k==='enot-radar-pause-observation-v1');
  await h.click('Refresh');const at=h.calls.length;await h.advance(25000);
  ck('marker-specific write failure remains fail closed',stopped(h)&&h.guard()&&h.calls.length===at&&noPrice(h),status(h));
 }
 // Stopped *owned* completed shared notice should remain tracked for a
 // new external hold, with and without storage event. No GET.
 for(const event of [false,true]){
  const h=sim();await tick();h.peerHold(NOW+1000,503);await h.advance(1500);h.expire();await tick();let at=h.calls.length;
  ck('old shared expired '+event,stopped(h)&&/завершена/.test(status(h)),status(h));
  h.peerHold(NOW+5000,503,event);h.expire();await tick();
  ck('new shared updates old completion '+event,stopped(h)&&status(h).includes(h.notice())&&!/завершена/.test(status(h)),status(h));
  await h.advance(4000);h.expire();await tick();
  ck('new shared expires without dispatch '+event,stopped(h)&&h.calls.length===at&&/завершена/.test(status(h)),status(h));
 }
 console.log('own-bound '+(n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
