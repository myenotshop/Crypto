'use strict';
// Real compiled scripts in synthetic DOM; no network, not a real browser test.
// node chart-freshness1158.cjs Enot.html
const vm=require('node:vm'), A=require('node:assert/strict'), fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
const STEP=900000, BASE=50*STEP+2000;
const tick=()=>new Promise(resolve=>setImmediate(resolve));
function sandbox(local, server) {
 const ids={}, make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 Object.assign(ids.swWidth,{value:'2'});ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 const other={},calls=[];
 const doc={hidden:false,addEventListener(){},getElementById(id){return id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})},createElement:make};
 let timer=null, gap=false, release=null, hold=null;
 class Clock extends Date { static now(){return local;} }
 const mock=async url=>{
  const u=new URL(url),path=u.pathname.split('/').at(-1);calls.push([path,u.searchParams.get('symbol')]);
  if(path==='klines'&&hold){const wait=hold;hold=null;await wait;}
  const end=Math.floor(server/STEP)*STEP, p=u.searchParams.get('symbol')==='ETHUSDT'?200:100;
  return {status:200,ok:true,json:async()=>path==='time'?{serverTime:server}:Array.from({length:gap?50:51},(_,i)=>[end-(50-i)*STEP,p+i,p+i+8,p+i-1,p+i+2,1,end-(50-i)*STEP+STEP-1]).filter((_,i)=>!gap||i!==48)};
 };
 const later=(f,t)=>{if(t>=10000)timer={f,t};return timer};
 const ctx=vm.createContext({localStorage:require('./chart-pause-test-storage.cjs').memoryStorage(),document:doc,AbortController,crypto:require('node:crypto'),Date:Clock,setTimeout:later,clearTimeout:id=>{if(timer===id)timer=null},setInterval(){},requestAnimationFrame(){},performance,fetch:mock});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,calls,clock(l,s){local=l;server=s;},gap(v){gap=v},delay(){hold=new Promise(resolve=>{release=resolve;})},release(){release();release=null;},timer:()=>timer};
}
const accepted=h=>/^Binance · получено/.test(h.ids.swFeed.textContent);
const stopped=h=>/Нет свежих данных|остановлено/.test(h.ids.swFeed.textContent);
const state=h=>({feed:h.ids.swFeed.textContent,meta:h.ids.swMeta.textContent,price:h.ids.swPrice.textContent,status:h.ids.swStatus.textContent});
async function main(){
 let count=0, failures=0;
 const check=(name,pass,h)=>{console.log(name,pass?'PASS':'FAIL',JSON.stringify(state(h)));count++;if(!pass)failures++;};
 const cold=sandbox(BASE,BASE-3*STEP);await tick();
 check('cold_old_clock',stopped(cold)&&!cold.ids.swCanvas.innerHTML&&cold.ids.swPrice.textContent==='',cold);
 const h=sandbox(BASE,BASE);await tick();
 check('valid_initial',accepted(h)&&/data-open=/.test(h.ids.swCanvas.innerHTML),h);
 const initial=h.ids.swMeta.textContent;
 h.delay();let pending=h.ids.swRefresh.onclick();await tick();
 check('pending_no_old_open_bar',h.ids.swPrice.textContent===''&&!/data-open=/.test(h.ids.swCanvas.innerHTML)&&h.ids.swMeta.textContent===initial,h);
 h.release();await pending;
 check('pending_restored',accepted(h)&&/data-open=/.test(h.ids.swCanvas.innerHTML),h);
 h.clock(BASE+STEP,BASE+STEP);await h.timer().f();
 check('new_closed_bar',accepted(h)&&h.ids.swMeta.textContent!==initial,h);
 const fresh=h.ids.swMeta.textContent;
 h.clock(BASE+STEP+5,BASE+2*STEP);await h.ids.swRefresh.onclick();
 check('future_clock_refused',stopped(h)&&h.ids.swMeta.textContent===fresh&&h.ids.swPrice.textContent==='',h);
 // internally consistent old time + old candles, not merely missing/invalid OHLC.
 h.clock(BASE+STEP+10,BASE-STEP);await h.ids.swRefresh.onclick();
 check('older_clock_does_not_paint',stopped(h)&&h.ids.swMeta.textContent===fresh&&h.ids.swPrice.textContent===''&&!/data-open=/.test(h.ids.swCanvas.innerHTML),h);
 // valid clock skew but regression relative to previous accepted serverTime.
 h.clock(BASE+STEP+10,BASE+STEP-100);await h.ids.swRefresh.onclick();
 check('small_backward_clock',stopped(h)&&h.ids.swMeta.textContent===fresh&&h.ids.swPrice.textContent==='',h);
 h.clock(BASE+STEP+20,BASE+STEP+20);await h.ids.swRefresh.onclick();
 check('restored',accepted(h)&&h.ids.swMeta.textContent===fresh&&/data-open=/.test(h.ids.swCanvas.innerHTML),h);
 h.ids.swSymbol.value='ETH';h.ids.swSymbol.oninput();h.clock(BASE+STEP+30,BASE+STEP-200);h.ids.swAuto.onclick();await tick();
 check('cross_pair_backwards',stopped(h)&&/BTCUSDT/.test(h.ids.swHeading.textContent)&&h.ids.swPrice.textContent==='',h);
 h.clock(BASE+STEP+40,BASE+STEP+40);await h.ids.swRefresh.onclick();
 check('new_pair_valid',accepted(h)&&/ETHUSDT/.test(h.ids.swHeading.textContent)&&/ETHUSDT/.test(h.ids.swPrice.textContent),h);
 const ether=h.ids.swMeta.textContent;
 h.clock(BASE+2*STEP,BASE+2*STEP);h.gap(true);await h.ids.swRefresh.onclick();
 check('gap_refused',stopped(h)&&h.ids.swMeta.textContent===ether&&h.ids.swPrice.textContent==='',h);
 const n=h.calls.length;h.ids.swArchive.onclick();
 check('explicit_archive',/Архив/.test(h.ids.swMeta.textContent)&&h.ids.swPrice.textContent===''&&h.calls.length===n,h);
 console.log((count-failures)+'/'+count);
 if(failures)process.exitCode=2;
}
main().catch(e=>{console.error(e);process.exitCode=1});
