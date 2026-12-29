'use strict';
// Simulated opaque transport, readable HTTP, cooldown, and recovery. No external network.
// node chart-channel-stop1170.cjs Enot.html
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'), scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const STEP=900000,NOW=Date.UTC(2026,11,28,21,7),tick=()=>new Promise(r=>setImmediate(r));
function sim(start='good'){
 const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=NOW,mode=start,timer=null,visibility;const other={},calls=[],store=new Map();
 const localStorage={get length(){return store.size},key:i=>[...store.keys()][i],getItem:k=>store.get(k)??null,setItem:(k,v)=>store.set(k,v),removeItem:k=>store.delete(k)};
 const doc={hidden:false,addEventListener(n,f){if(n==='visibilitychange')visibility=f},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return clock}}
 const fetch=async url=>{const u=new URL(url),p=u.pathname.split('/').at(-1);calls.push([p,clock,mode]);
  if(mode==='opaque'||mode==='opaque-klines'&&p==='klines')throw new TypeError('browser rejected fetch');
  if(typeof mode==='number')return {status:mode,ok:false,headers:{get:k=>k==='Retry-After'&&[418,429].includes(mode)?'180':null}};
  const end=Math.floor(clock/STEP)*STEP;
  const data=p==='time'?{serverTime:clock}:Array.from({length:51},(_,i)=>{const t=end-(50-i)*STEP;return [t,'100','105','99','102','1',t+STEP-1]});
  return {status:200,ok:true,json:async()=>data};
 };
 const ctx=vm.createContext({document:doc,Date:Clock,AbortController,localStorage,crypto:require('node:crypto'),setTimeout(f,t){if(t>=10000)timer={f,t};return timer},clearTimeout(t){if(t===timer)timer=null},setInterval(){},requestAnimationFrame(){},performance:{now:()=>clock-NOW},fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,calls,store,mode(v){mode=v},timer:()=>timer,async run(){if(timer){const p=timer;clock+=p.t;await p.f();await tick()}},async advance(n){clock+=n},hide(v){doc.hidden=v;visibility()}};
}
const live=h=>/^Binance · получено/.test(h.ids.swFeed.textContent);
const stop=h=>/остановлено/.test(h.ids.swFeed.textContent)&&h.ids.swAuto.textContent==='Включить рынок'&&!h.timer();
const noPrice=h=>h.ids.swPrice.textContent===''&&!/data-open=/.test(h.ids.swCanvas.innerHTML||'');
let n=0,bad=0;const check=(name,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',name)};
(async()=>{
 let h=sim('opaque');await tick();
 check('cold opaque stops after one GET, no invented graph or price',stop(h)&&h.calls.length===1&&noPrice(h)&&!h.ids.swCanvas.innerHTML);
 check('opaque status tells HTTP is unknown',/код HTTP неизвестен/.test(h.ids.swStatus.textContent));
 const c=h.calls.length;await h.run();h.hide(true);h.hide(false);await tick();check('opaque no hidden retry or focus retry',h.calls.length===c);
 h.mode('good');if(h.ids.swAuto.textContent==='Пауза')h.ids.swAuto.onclick();
 await h.ids.swRefresh.onclick();await tick();
 check('explicit refresh is a new labelled snapshot, not automatic live',/Разовый снимок Binance/.test(h.ids.swFeed.textContent)&&h.ids.swCanvas.innerHTML&&noPrice(h)&&!h.timer());
 check('snapshot leaves user in manual mode',h.ids.swAuto.textContent==='Включить рынок');
 h.ids.swAuto.onclick();await tick();
 check('explicit recovery restores valid chart',live(h)&&/data-open=/.test(h.ids.swCanvas.innerHTML));
 h=sim('good');await tick();const meta=h.ids.swMeta.textContent;
 h.mode('opaque-klines');await h.run();
 check('opaque klines stops, keeps old closed chart and clears price',stop(h)&&noPrice(h)&&h.ids.swMeta.textContent===meta&&h.calls.length===4);
 h.mode('good');if(h.ids.swAuto.textContent==='Пауза')h.ids.swAuto.onclick();h.ids.swAuto.onclick();await tick();check('manual reenable after opaque klines',live(h));
 h=sim('good');await tick();h.ids.swAuto.onclick();check('pause with actual data is accurate',/сохранённый график/.test(h.ids.swFeed.textContent));
 h=sim(503);await tick();check('readable 503 retry 20 s',h.timer()?.t===20000);h.ids.swAuto.onclick();check('pause before first successful graph does not claim saved view',/график не загружен/.test(h.ids.swFeed.textContent));
 h=sim(503);await tick();await h.run();check('readable 503 second failure backs off 40s',h.timer()?.t===40000);await h.run();check('readable 503 third failure backs off 80s',h.timer()?.t===80000);await h.run();check('readable 503 bounded four attempts',stop(h)&&h.calls.length===4);
 for(const code of [401,403,451]){h=sim(code);await tick();check('visible '+code+' immediate stop and accurate code',stop(h)&&h.calls.length===1&&h.ids.swStatus.textContent.includes('HTTP '+code)&&noPrice(h))}
 for(const code of [418,429]){
  h=sim(code);await tick();check('visible '+code+' immediate stop and durable 180s cooldown',stop(h)&&h.calls.length===1&&[...h.store.values()].some(x=>JSON.parse(x).http===code&&JSON.parse(x).until===NOW+180000));
  h.mode('good');h.ids.swAuto.onclick();await tick();check('explicit retry during cooldown sends zero GET '+code,stop(h)&&h.calls.length===1);
  await h.advance(180000);h.ids.swAuto.onclick();await tick();check('manual recovery after cooldown '+code,live(h)&&h.calls.length===3)
 }
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
