'use strict';
// Offline deterministic DOM / network / storage model. No browser or external network.
// node chart-pause-same-doc1185.cjs Enot-SYNTHETIC.html
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'),tick=()=>new Promise(r=>setImmediate(r)),NOW=Date.UTC(2026,11,28,21,7);
assert(raw.includes('СИНТЕТИКА · ТЕСТОВЫЙ ФАЙЛ · НЕ РЫНОК'));
function inject(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,()=>b)}
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]).map(s=>s.includes('const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));')?inject(s,'const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));','window.qaGet=get;window.qaRadar=()=>running;window.qaStartRadar=()=>{running=true};const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));'):s);
function sim(){
 const ids={},other={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=NOW,seq=0,blocked=false,offset=0,mode=null,pending=null;const calls=[],store=new Map(),timers=new Map(),storageListeners=[],releases=[];
 const db={get length(){if(blocked)throw Error('blocked');return store.size},key:i=>[...store.keys()][i],getItem:k=>{if(blocked)throw Error('blocked');return store.get(k)??null},setItem:(k,v)=>{if(blocked)throw Error('blocked');store.set(k,v)},removeItem:k=>store.delete(k)};
 const doc={hidden:false,addEventListener(){},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return clock}}
 const fetch=async url=>{const u=new URL(url),p=u.pathname.split('/').at(-1);assert.equal(u.origin,'https://fapi.binance.com');assert(['time','klines','exchangeInfo'].includes(p));
  calls.push({p,clock});if(pending===p){pending=null;await new Promise(r=>releases.push(r))}
  if(mode&&mode.at===p)return {status:mode.code,ok:false,headers:{get:k=>k==='Retry-After'?(mode.ra??null):null}};
  const step=({'1m':60000,'5m':300000,'15m':900000})[u.searchParams.get('interval')]??900000,end=Math.floor(clock/step)*step;
  return {status:200,ok:true,json:async()=>p==='time'?{serverTime:clock}:Array.from({length:51},(_,i)=>{const t=end-(50-i)*step;return [t,...[100,105,99,102].map(x=>String(x+offset)),'1',t+step-1]})}
 };
 const window={__ENOT_TEST_FIXTURE__:true,addEventListener(n,f){if(n==='storage')storageListeners.push(f)}};
 const ctx=vm.createContext({window,document:doc,Date:Clock,AbortController,localStorage:db,crypto:require('node:crypto'),setTimeout(f,t){const id=++seq;timers.set(id,{f,at:clock+t});return id},clearTimeout(id){timers.delete(id)},setInterval(){},requestAnimationFrame(){},performance:{now:()=>clock-NOW},fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 assert.equal(typeof window.qaGet,'function');
 return {ids,other,calls,store,mode:v=>mode=v,blocked:v=>blocked=v,offset:v=>offset=v,defer:p=>pending=p,release(){assert(releases.length);releases.shift()()},
  async refusal(code,ra){mode={at:'exchangeInfo',code,ra};try{await window.qaGet('exchangeInfo',new AbortController().signal);throw Error('expected refusal')}catch(e){assert.equal(e.http,code)}finally{mode=null}await tick()},
  radar:()=>window.qaRadar(),startRadar:()=>window.qaStartRadar(),
  async storage(key,value){store.set(key,value);for(const f of storageListeners)f({key,newValue:value,storageArea:db});await tick()},
  async click(k){await ids['sw'+k].onclick();await tick()},
  async period(p){await ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()},
  async advance(n){const end=clock+n;for(let i=0;i<1000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);await next[1].f();await tick()}throw Error('timer loop')}
 };
}
const stopped=h=>h.ids.swAuto.textContent==='Включить рынок',noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
const saved=h=>[h.ids.swMeta.textContent,h.ids.swCanvas.innerHTML.replace(/<g data-open="1">[\s\S]*?<\/g>/g,'')];
let n=0,bad=0;const check=(name,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',name)};
(async()=>{
 for(const [code,ra] of [[429,'180'],[418,null],[503,'60'],[503,'bad']]){
  for(const blocked of [false,true]){
   const h=sim();await tick();check(code+' initial current chart',!noPrice(h)&&h.calls.length===2);
   const meta=h.ids.swMeta.textContent;if(blocked){h.defer('exchangeInfo');const pending=h.refusal(code,ra);await tick();h.blocked(true);h.release();await pending}else await h.refusal(code,ra);const k=h.calls.length;
   check(code+' radar get refusal, immediate graph stop (storage blocked='+blocked+')',stopped(h)&&noPrice(h)&&/общая пауза/.test(h.ids.swFeed.textContent));
   check(code+' retains closed graph metadata',meta===h.ids.swMeta.textContent&&!!h.ids.swCanvas.innerHTML);
   await h.advance(1000);check(code+' no GET before next normal poll',h.calls.length===k);
  }
 }
 for(const endpoint of ['time','klines']){
  const h=sim();await tick();const meta=h.ids.swMeta.textContent;h.offset(50);h.defer(endpoint);const held=h.click('Refresh');await tick();await h.refusal(429,'180');const k=h.calls.length;
  check(endpoint+' same document refusal cancels an in-flight graph before late response',stopped(h)&&noPrice(h));
  h.release();await held;await tick();check(endpoint+' late response cannot commit or start new GET',stopped(h)&&noPrice(h)&&h.ids.swMeta.textContent===meta&&h.calls.length===k);
 }
 let h=sim();await tick();await h.click('Archive');const a=saved(h),feed=h.ids.swFeed.textContent;await h.refusal(429,'180');
 check('archive unaffected',JSON.stringify(saved(h))===JSON.stringify(a)&&h.ids.swFeed.textContent===feed&&noPrice(h));
 h=sim();await tick();h.startRadar();h.mode({at:'time',code:503,ra:'60'});await h.click('Refresh');h.mode(null);
 check('graph-origin 503 stops other radar consumer immediately',!h.radar());
 check('graph-origin known 503 keeps its own bounded automatic retry',!stopped(h)&&noPrice(h));
 const k=h.calls.length;await h.advance(59999);check('no early graph GET',h.calls.length===k);await h.advance(1);check('graph retries at own deadline',h.calls.length===k+2&&!noPrice(h));
 h=sim();await tick();h.defer('time');const old=h.click('Refresh');await tick();await h.click('Refresh');
 check('new graph completes ahead of cancelled old request',!noPrice(h)&&!stopped(h));
 h.mode({at:'time',code:429,ra:'180'});h.release();await old;await tick();h.mode(null);
 check('refusal observed in superseded job stops current fresh-looking graph',stopped(h)&&noPrice(h));
 h=sim();await tick();h.defer('time');const j1=h.click('Refresh');await tick();h.defer('time');const j2=h.click('Refresh');await tick();await h.click('Refresh');
 await h.refusal(429,'180');const q=h.calls.length;h.release();h.release();await j1;await j2;await h.advance(1000);
 check('same-document radar refusal cancels pending burst intent',h.calls.length===q&&stopped(h)&&noPrice(h));
 h=sim();await tick();await h.refusal(503,'0');check('already elapsed 503 is not a fictitious common pause',!stopped(h)&&!noPrice(h));
 // K4 proof of limitation: storage write invisible to recipient until after release.
 // Both worlds look identical to recipient before event; no model of cross-process timing.
 h=sim();await tick();const before=h.ids.swCanvas.innerHTML;h.defer('klines');const late=h.click('Refresh');await tick();h.offset(50);
 const key='enot-radar-pause-v1:'+(NOW+180000),value=JSON.stringify({at:NOW,until:NOW+180000,http:429});
 const writerStore=new Map([[key,value]]);assert(writerStore.has(key)&&!h.store.has(key));
 h.release();await late;await tick();const leaked=h.ids.swPrice.textContent.includes('152');const changed=h.ids.swCanvas.innerHTML!==before;
 await h.storage(key,value);
 check('K4 model: delayed visibility allows prior observable commit and event later clears price',leaked&&changed&&stopped(h)&&noPrice(h));
 const badChart=h.ids.swCanvas.innerHTML;await h.period('15m');
 check('K4 model: late closed snapshot persists through cache selection (known unresolved witness)',badChart===h.ids.swCanvas.innerHTML&&badChart!==before);
 console.log((n-bad)+'/'+n+'; K4 witness means NOT fixed');if(bad)process.exitCode=2
})().catch(e=>{console.error(e);process.exitCode=1});
