'use strict';
// Offline deterministic clock/DOM harness. No network; all prices are artificial.
// Usage: node chart-backoff1173.cjs Enot.html
const vm=require('node:vm'),fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8'),scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const NOW=Date.UTC(2026,11,28,21,7),tick=()=>new Promise(r=>setImmediate(r)),STEP=900000;
function sim(start,store=new Map(),startTime=NOW){
 const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=startTime,mode=start,seq=0,wallDelta=0;const other={},calls=[],timers=new Map(),listeners=[],storageListeners=[];let pending=null;const releases=[];
 const localStorage={get length(){return store.size},key:i=>[...store.keys()][i],getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
 const doc={hidden:false,addEventListener(n,f){if(n==='visibilitychange')listeners.push(f)},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return clock+wallDelta}}
 const fetch=async url=>{const u=new URL(url),p=u.pathname.split('/').at(-1);if(u.origin!=='https://fapi.binance.com'||!['time','klines'].includes(p))throw Error('Unexpected URL');
  calls.push({p,t:clock-NOW,sym:u.searchParams.get('symbol'),frame:u.searchParams.get('interval')});
  if(pending===p){pending=null;await new Promise(r=>releases.push(r))}
  if(mode&&(!mode.at||mode.at===p))return {status:mode.code,ok:false,headers:{get:k=>k==='Retry-After'?(mode.ra??null):null}};
  const step=({'1m':60000,'5m':300000,'15m':STEP,'1h':3600000})[u.searchParams.get('interval')]??STEP;
  const end=Math.floor(clock/step)*step,rows=Array.from({length:51},(_,i)=>{const t=end-(50-i)*step;return [t,'100','105','99','102','1',t+step-1]});
  return {status:200,ok:true,json:async()=>p==='time'?{serverTime:clock}:rows};
 };
 const window={__ENOT_TEST_FIXTURE__:true,addEventListener(n,f){if(n==='storage')storageListeners.push(f)}};
 const ctx=vm.createContext({window,document:doc,Date:Clock,AbortController,localStorage,crypto:require('node:crypto'),setTimeout(f,t){const id=++seq;timers.set(id,{f,at:clock+t});return id},clearTimeout(id){timers.delete(id)},setInterval(){},requestAnimationFrame(){},performance:{now:()=>clock-startTime},fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,calls,store,defer(p){pending=p},release(){if(!releases.length)throw Error('no pending fetch');releases.shift()()},async storage(key,newValue){for(const f of storageListeners)f({key,newValue,storageArea:localStorage});await tick()},mode(v){mode=v},time:()=>clock,timers,jumpWall(n){wallDelta+=n},async advance(n){const end=clock+n;for(let i=0;i<1000;i++){const next=[...timers].sort((a,b)=>a[1].at-b[1].at)[0];if(!next||next[1].at>end){clock=end;await tick();return}clock=next[1].at;timers.delete(next[0]);await next[1].f();await tick()}throw Error('timer loop')},async hide(v){doc.hidden=v;for(const f of listeners)f();await tick()},async click(k){await ids['sw'+k].onclick();await tick()},async period(p){await ids.swPeriods.children.find(b=>b.dataset.frame===p).onclick();await tick()}};
}
const noPrice=h=>!h.ids.swPrice.textContent&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
const stop=h=>h.ids.swAuto.textContent==='Включить рынок';
const times=h=>h.calls.map(x=>x.t).join(',');
let n=0,bad=0;
const check=(s,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',s)};
module.exports={sim,NOW,tick};
if(require.main===module)(async()=>{
 let h=sim({code:503});await tick();
 check('first 503 at 0, no misleading live price',times(h)==='0'&&noPrice(h));
 for(let i=0;i<5;i++){await h.advance(500);await h.hide(true);await h.advance(700);await h.hide(false)}
 check('five rapid real-model visibility toggles: no early GET',times(h)==='0');
 await h.advance(13999);check('before 20s no GET',times(h)==='0');
 await h.advance(1);check('first retry at 20s',times(h)==='0,20000');
 await h.hide(true);await h.advance(15000);await h.hide(false);await h.advance(24999);
 check('second delay survives hiding: no GET before 60',times(h)==='0,20000');
 await h.advance(1);check('second retry at 60s',times(h)==='0,20000,60000');
 await h.hide(true);await h.advance(80001);check('no hidden GET even when deadline passed',times(h)==='0,20000,60000');
 await h.hide(false);check('visible overdue retry once then terminal stop',times(h)==='0,20000,60000,140001'&&stop(h)&&noPrice(h));
 await h.advance(100000);check('terminal 503 no automatic fifth GET',h.calls.length===4);
 h=sim({code:503});await tick();
 await h.advance(2500);await h.click('Refresh');await h.period('1m');
 check('Refresh and timeframe cannot bypass 503 delay',h.calls.length===1);
 await h.click('Auto');check('explicit pause cancels timer',stop(h)&&h.timers.size===0);
 await h.click('Auto');await h.click('Refresh');check('off/on/manual refresh still cannot bypass deadline',h.calls.length===1);
 h.ids.swSymbol.value='SOL';h.ids.swSymbol.oninput();await h.click('Refresh');check('symbol change does not bypass origin delay',h.calls.length===1&&stop(h));
 await h.click('Archive');check('local archive remains available during deadline',h.calls.length===1&&/Архив/.test(h.ids.swMeta.textContent));
 await h.advance(17500);h.mode(null);h.ids.swSymbol.value='BTC';await h.click('Refresh');check('after deadline: explicit one shot with no live price',h.calls.length===3&&noPrice(h)&&stop(h)&&/Разовый снимок/.test(h.ids.swFeed.textContent));
 h=sim(null);await tick();h.mode({code:503,at:'klines'});await h.advance(10000);
 check('503 on klines after good chart drops live price, keeps chart',h.calls.length===4&&noPrice(h)&&!!h.ids.swCanvas.innerHTML);
 await h.hide(true);await h.advance(1000);h.mode(null);await h.hide(false);await h.advance(18999);
 check('recovered backend still waits for deadline',h.calls.length===4&&noPrice(h));
 await h.advance(1);check('automatic success at due time',h.calls.length===6&&/Binance · получено/.test(h.ids.swFeed.textContent)&&!noPrice(h));
 for(const code of [418,429]){
  h=sim({code,ra:'180'});await tick();
  check('known '+code+' 180s exact storage, stopped',h.calls.length===1&&stop(h)&&[...h.store.values()].some(v=>JSON.parse(v).until===NOW+180000));
  h.mode(null);await h.advance(179999);await h.click('Auto');check('known '+code+' no early GET',h.calls.length===1&&stop(h));
  await h.advance(1);await h.click('Auto');check('known '+code+' explicit recovery after deadline',h.calls.length===3&&!stop(h));
  for(const ra of [null,'not-a-date']){
   h=sim({code,ra});await tick();
   check('unknown '+code+' '+ra+' honest status, no exact remote deadline',h.calls.length===1&&stop(h)&&/срок.*неизвестен/i.test(h.ids.swStatus.textContent));
   h.mode(null);await h.advance(181000);await h.click('Auto');await h.click('Refresh');check('unknown '+code+' '+ra+' cannot resume after guessed interval',h.calls.length===1&&stop(h));
   const reload=sim(null,h.store,NOW+300000);await tick();await reload.click('Refresh');check('unknown '+code+' '+ra+' reload shares unresolved hold',reload.calls.length===0&&stop(reload)&&/срок.*неизвестен/i.test(reload.ids.swStatus.textContent));
  }
 }
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
