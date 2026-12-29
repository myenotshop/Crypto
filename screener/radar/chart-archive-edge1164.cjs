'use strict';
// Isolated synthetic DOM; test missing M1+ archive interval and lower-level type guard, no network.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const tail=scripts.at(-1).lastIndexOf('})();');
A.ok(tail>0);
scripts[scripts.length-1]=scripts.at(-1).slice(0,tail)+'\nglobalThis.edge={market,drop:f=>delete archive[f]};\n'+scripts.at(-1).slice(tail);
const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
const other={},calls=[]; const NOW=Date.UTC(2026,11,28,21,7,0),STEP=900000;
const doc={hidden:false,addEventListener(){},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
class Clock extends Date{static now(){return NOW}}
const fetch=async url=>{const u=new URL(url),p=u.pathname.split('/').at(-1);calls.push(p);
 const end=Math.floor(NOW/STEP)*STEP;
 const data=p==='time'?{serverTime:NOW}:Array.from({length:51},(_,i)=>{const t=end-(50-i)*STEP;return [t,100,105,99,102,1,t+STEP-1]});
 return {status:200,ok:true,json:async()=>data};
};
const ctx=vm.createContext({localStorage:require('./chart-pause-test-storage.cjs').memoryStorage(),document:doc,Date:Clock,AbortController,crypto:require('node:crypto'),setTimeout(){},clearTimeout(){},setInterval(){},requestAnimationFrame(){},performance,fetch});
for(const s of scripts)vm.runInContext(s,ctx);
let passed=0,failed=0;const check=(name,v)=>{console.log(v?'PASS':'FAIL',name);v?passed++:failed++};
(async()=>{
 await new Promise(r=>setImmediate(r));
 A.match(ids.swFeed.textContent,/Binance · получено/);
 ids.swArchive.onclick();
 A.match(ids.swMeta.textContent,/^Архив/);
 const before=[ids.swCanvas.innerHTML,ids.swHeading.textContent,ids.swMeta.textContent],n=calls.length;
 ctx.edge.drop('5m');
 await ids.swPeriods.children.find(b=>b.dataset.frame==='5m').onclick();
 check('missing M5: no request, stays on previous archive',calls.length===n&&JSON.stringify(before)===JSON.stringify([ids.swCanvas.innerHTML,ids.swHeading.textContent,ids.swMeta.textContent]));
 check('missing M5: accurate user explanation',/В архиве нет данных для 5 м/.test(ids.swStatus.textContent));
 for(const f of [['15m'],{toString:()=> '15m'},null,15,'toString','2m','15s']){
  let reads=0;await ctx.edge.market('BTCUSDT',f,async()=>{reads++;return {serverTime:NOW}}).catch(()=>{});
  check('lower level rejects non-interval '+JSON.stringify(f),reads===0);
 }
 console.log(passed+'/'+(passed+failed));if(failed)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
