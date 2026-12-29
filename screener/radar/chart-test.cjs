const vm=require('node:vm'),A=require('node:assert/strict'),fs=require('node:fs');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(r=>r[1]);
for(const s of scripts)new vm.Script(s);
const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
for(const match of raw.matchAll(/id="(sw\w+)"/g))ids[match[1]]=make();
ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
const other={};
const doc={hidden:false,addEventListener(){},getElementById(id){return id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})},createElement:make};

let calls=[],timer,mono=0;
const mock=async url=>{
 calls.push(url);
 // Readable temporary server error must retain bounded backoff; opaque failure is checked separately.
 if(calls.length===5)return {status:503,ok:false};
 if(calls.length>=7)return {status:403,ok:false};
 return {status:200,ok:true,json:async()=>url.endsWith('/time')?{serverTime:900000*50+3000}:Array.from({length:51},(_,i)=>[i*900000,20,25,14+i%5,20+calls.length/2,1,(i+1)*900000-1])}
};
const later=(f,t)=>{if(t>=10000)timer={f,t};return timer};
class FixtureClock extends Date { static now(){return 900000*50+3000;} }
const env=vm.createContext({localStorage:require('./chart-pause-test-storage.cjs').memoryStorage(),Date:FixtureClock,document:doc,AbortController,crypto:require('node:crypto'),setTimeout:later,clearTimeout:id=>{if(timer===id)timer=null},setInterval(){},requestAnimationFrame(){},performance:{now:()=>mono},fetch:mock});
for(const s of scripts)vm.runInContext(s,env);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
 await tick();
 A.equal(calls.length,2);
 A.doesNotMatch(ids.swCanvas.innerHTML,/data-mark=/);
 A.match(ids.swCanvas.innerHTML,/data-open=/);
 ids.swLayer.checked=true;ids.swLayer.onchange();
 A.match(ids.swCanvas.innerHTML,/data-mark=/);
 A.doesNotMatch(ids.swMeta.textContent,/Архив/);
 A.match(ids.swPrice.textContent,/21 USDT/);
 A.match(ids.swCount.textContent,/50 . 50/);
 A.equal(timer.t,10000);mono+=timer.t;await timer.f();
 A.match(ids.swPrice.textContent,/22 USDT/);
 mono+=timer.t;await timer.f();A.equal(timer.t,20000);
 A.match(ids.swFeed.textContent,/Нет свежих/);A.equal(ids.swPrice.textContent,'');A.doesNotMatch(ids.swCanvas.innerHTML,/data-open=/);
 mono+=timer.t;await timer.f();A.match(ids.swFeed.textContent,/остановлено/);A.equal(timer,null);
 calls=[];ids.swSymbol.value='SOL';ids.swAuto.onclick();await tick();
 A.match(calls.at(-1),/symbol=SOLUSDT&/);
 A.match(ids.swPrice.textContent,/SOLUSDT/);
 ids.swPrev.onclick();A.equal(timer,null);A.match(ids.swCount.textContent,/49 . 50/);
 ids.swArchive.onclick();A.match(ids.swMeta.textContent,/Архив/);A.equal(timer,null);
 A.equal(calls.length,2);
 console.log('market auto, incomplete bar exclusion, retry, failure, pause, SOL, replay OK')
})().catch(e=>{console.error(ids.swStatus.textContent,e);process.exitCode=1})
