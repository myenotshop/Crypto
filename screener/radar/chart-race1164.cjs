'use strict';
// Isolated delayed HTTP promise tests; no actual network, no exchange, no lessons.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const STEP=900000,BASE=Date.UTC(2026,11,28,21,7,0);
const tick=()=>new Promise(r=>setImmediate(r));
function sim(){
 const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 const other={},calls=[];let timer,clock=BASE,visible,held=null,release=null;
 const doc={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visible=f},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date {static now(){return clock}}
 const fetch=async (url,opts)=>{
  const u=new URL(url),kind=u.pathname.split('/').at(-1),sym=u.searchParams.get('symbol'),f=u.searchParams.get('interval'),ts=clock;
  calls.push([kind,sym,f]);
  const s={'1m':60000,'15m':STEP,'5m':300000}[f]??STEP,end=Math.floor(ts/s)*s,p=sym==='ETHUSDT'?200:100;
  const data=kind==='time'?{serverTime:ts}:Array.from({length:51},(_,i)=>{const t=end-(50-i)*s;return [t,p+i,p+i+8,p+i-1,p+i+2,1,t+s-1]});
  let fail=false;
  if(held&&held.kind===kind){const h=held;held=null;await h.wait;fail=h.fail;A.equal(opts.signal.aborted,false,'superseded graph transport waits for headers, bounded by timeout')}
  if(fail)throw new TypeError('late transport error');
  return {status:200,ok:true,json:async()=>data};
 };
 const ctx=vm.createContext({localStorage:require('./chart-pause-test-storage.cjs').memoryStorage(),document:doc,AbortController,crypto:require('node:crypto'),Date:Clock,setTimeout:(f,t)=>{if(t>=10000)timer={f,t};return timer},clearTimeout:id=>{if(timer===id)timer=null},setInterval(){},requestAnimationFrame(){},performance,fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,calls,delay(kind,fail=false){A.equal(held,null);held={kind,fail,wait:new Promise(r=>release=r)}},release(){release();release=null},change(s){ids.swSymbol.value=s;ids.swSymbol.oninput()},setClock(t){clock=t},hide(v){doc.hidden=v;visible()},button:f=>ids.swPeriods.children.find(b=>b.dataset.frame===f),timer:()=>timer,
 shot:()=>JSON.stringify(['Heading','Meta','Price','Feed','Status','Count','Canvas','Note','Wait'].map(k=>[ids['sw'+k].textContent,ids['sw'+k].innerHTML]))};
}
const live=h=>/^Binance · получено/.test(h.ids.swFeed.textContent);
let pass=0,fail=0;const check=(name,v)=>{console.log(v?'PASS':'FAIL',name);v?pass++:fail++};
(async()=>{
 for(const outcome of [false,true]){
  let h=sim();await tick();A.ok(live(h));
  h.delay('klines',outcome);const pending=h.ids.swRefresh.onclick();await tick();h.change('ETH');h.setClock(BASE+1000);h.ids.swAuto.onclick();await tick();A.ok(live(h));A.match(h.ids.swHeading.textContent,/ETH/);
  const snap=h.shot(),timer=h.timer(),meta=h.ids.swMeta.textContent;h.release();await pending;
  if(outcome){
   check('late unknown BTC error stops new stream but cannot repaint ETH closed snapshot',h.ids.swMeta.textContent===meta&&/ETH/.test(h.ids.swHeading.textContent)&&h.ids.swPrice.textContent===''&&h.ids.swAuto.textContent==='Включить рынок'&&!h.timer());
   const n=h.calls.length;await h.ids.swRefresh.onclick();check('manual repeat after unknown obsolete status cannot send network GET',h.calls.length===n);
   h.ids.swArchive.onclick();check('explicit archive remains available offline',/Архив/.test(h.ids.swMeta.textContent)&&h.calls.length===n)
  }else{
   check('late BTC success cannot repaint ETH or change its timer',snap===h.shot()&&timer===h.timer());
   await h.timer().f();check('ETH timer continues',live(h)&&h.calls.at(-1)[1]==='ETHUSDT');
  }
 }
 let h=sim();await tick();h.delay('time');let old=h.ids.swRefresh.onclick();await tick();h.change('ETH');h.ids.swAuto.onclick();await tick();let n=h.calls.length,snap=h.shot();h.release();await old;check('late time cannot begin old klines request',h.calls.length===n&&snap===h.shot());
 h=sim();await tick();h.delay('klines');old=h.ids.swRefresh.onclick();await tick();await h.button('1m').onclick();snap=h.shot();const timer=h.timer();h.release();await old;check('old M15 does not repaint new M1',snap===h.shot()&&timer===h.timer()&&/1 м/.test(h.ids.swHeading.textContent));
 h=sim();await tick();h.delay('klines');old=h.ids.swRefresh.onclick();await tick();h.ids.swArchive.onclick();snap=h.shot();h.release();await old;check('late live cannot repaint explicit archive',snap===h.shot()&&/Архив/.test(h.ids.swMeta.textContent)&&h.ids.swPrice.textContent==='');
 h=sim();await tick();h.delay('klines');old=h.ids.swRefresh.onclick();await tick();h.hide(true);snap=h.shot();h.release();await old;check('hidden-tab late response leaves paused presentation',snap===h.shot()&&/скрыта/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent==='');h.hide(false);await tick();check('visibility return restores current live',live(h));
 h=sim();await tick();h.delay('klines');old=h.ids.swRefresh.onclick();await tick();h.ids.swAuto.onclick();snap=h.shot();h.release();await old;check('manual pause rejects old response',snap===h.shot()&&/Пауза/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent==='');
 console.log(pass+'/'+(pass+fail));if(fail)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
