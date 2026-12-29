'use strict';
// Synthetic response validation in compiled graph. No real network, prices, trades or lesson evidence.
// node chart-kline-guard1167.cjs Enot.html
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8'), scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const STEP=900000, NOW=Date.UTC(2026,11,28,21,7);
const tick=()=>new Promise(r=>setImmediate(r));
function sim(){
 const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
 for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
 ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=false;ids.swSymbol.value='BTC';
 let clock=NOW,mut=x=>x; const other={},calls=[];
 const doc={hidden:false,addEventListener(){},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
 class Clock extends Date{static now(){return clock}}
 const fetch=async url=>{const u=new URL(url),p=u.pathname.split('/').at(-1);calls.push(p);
  const end=Math.floor(clock/STEP)*STEP;
  const data=p==='time'?{serverTime:clock}:mut(Array.from({length:51},(_,i)=>{const t=end-(50-i)*STEP;return [t,'100.000','105.00','99.0','102.00','1',t+STEP-1]}));
  return {status:200,ok:true,json:async()=>data};
 };
 const ctx=vm.createContext({localStorage:require('./chart-pause-test-storage.cjs').memoryStorage(),document:doc,Date:Clock,AbortController,crypto:require('node:crypto'),setTimeout(){},clearTimeout(){},setInterval(){},requestAnimationFrame(){},performance,fetch});
 for(const s of scripts)vm.runInContext(s,ctx);
 return {ids,calls,mutate(f){mut=f},advance(){clock+=STEP}};
}
const live=h=>/^Binance · получено/.test(h.ids.swFeed.textContent);
const open=h=>/data-open="1"/.test(h.ids.swCanvas.innerHTML||'');
const stale=h=>/Нет свежих данных|остановлено/.test(h.ids.swFeed.textContent)&&h.ids.swPrice.textContent===''&&!open(h);
const cell=(i,j,v)=>x=>{x.at(i)[j]=v;return x};
const tests=[
 ['closed boolean low',cell(-2,3,true)],
 ['closed array open',cell(-2,1,['100'])],
 ['closed hex string',cell(-2,1,'0x64')],
 ['closed padded string',cell(-2,1,' 100 ')],
 ['closed null',cell(-2,3,null)],
 ['closed empty string',cell(-2,3,'')],
 ['open boolean low',cell(-1,3,true)],
 ['open array close',cell(-1,4,['102'])],
 ['open object high',cell(-1,2,{price:105})],
 ['open hex string',cell(-1,4,'0x66')],
 ['open padded string',cell(-1,4,'102 ')],
 ['duplicate open row',x=>{x.push([...x.at(-1)]);return x}],
 ['conflicting duplicate open row',x=>{let r=[...x.at(-1)];r[4]='103';x.push(r);return x}],
 ['malformed trailing row',x=>{x.push([]);return x}],
 ['open wrong end',x=>{x.at(-1)[6]+=1;return x}],
 ['open string timestamp',x=>{x.at(-1)[0]=String(x.at(-1)[0]);return x}],
 ['future malformed row',x=>{let r=[...x.at(-1)];r[0]+=STEP;r[6]+=STEP;r[3]=true;x.push(r);return x}],
 ['future gap row',x=>{let r=[...x.at(-1)];r[0]+=2*STEP;r[6]+=2*STEP;x.push(r);return x}],
 ['closed gap',x=>{x.splice(-3,1);return x}],
 ['non-array root',()=>({error:'not candles'})]
];
let n=0,bad=0;const check=(name,ok)=>{n++;if(!ok)bad++;console.log(ok?'PASS':'FAIL',name)};
(async()=>{
 for(const [name,mut] of tests){
  const h=sim();await tick();A.ok(live(h)&&open(h),'initial valid fixture');
  const meta=h.ids.swMeta.textContent,heading=h.ids.swHeading.textContent;
  h.advance();h.mutate(mut);await h.ids.swRefresh.onclick();
  check(name+' refused, previous closed view retained',stale(h)&&h.ids.swMeta.textContent===meta&&h.ids.swHeading.textContent===heading);
  h.mutate(x=>x);await h.ids.swRefresh.onclick();
  check(name+' recovery',live(h)&&open(h)&&h.ids.swMeta.textContent!==meta);
 }
 const h=sim();await tick();
 check('valid decimal strings and open',live(h)&&open(h)&&/102 USDT/.test(h.ids.swPrice.textContent));
 h.advance();h.mutate(x=>x.map(r=>[r[0],...r.slice(1,5).map(Number),r[5],r[6]]));await h.ids.swRefresh.onclick();
 check('valid numeric OHLC',live(h)&&open(h));
 h.advance();h.mutate(x=>x.slice(0,-1));await h.ids.swRefresh.onclick();
 check('valid closed-only response, no invented price/draft',live(h)&&!open(h)&&/цена недоступна/.test(h.ids.swPrice.textContent));
 h.advance();h.mutate(x=>{let r=[...x.at(-1)];r[0]+=STEP;r[6]+=STEP;x.push(r);return x});await h.ids.swRefresh.onclick();
 check('valid contiguous future row not painted from sampled future',live(h)&&!open(h)&&/цена недоступна/.test(h.ids.swPrice.textContent));
 console.log((n-bad)+'/'+n);if(bad)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
