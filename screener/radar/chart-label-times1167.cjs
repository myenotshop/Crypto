'use strict';
// Independent all-M1+ clock semantics on artificial OHLC, no network/no lesson.
const vm=require('node:vm'),fs=require('node:fs'),A=require('node:assert/strict');
const raw=fs.readFileSync(process.argv[2],'utf8');
const scripts=[...raw.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(x=>x[1]);
const cut=scripts.at(-1).lastIndexOf('})();');A.ok(cut>0);
scripts[scripts.length-1]=scripts.at(-1).slice(0,cut)+'globalThis.qa={setView,current:()=>current};\n'+scripts.at(-1).slice(cut);
const ids={},make=()=>({children:[],dataset:{},appendChild(b){this.children.push(b)},setAttribute(k,v){this[k]=v}});
for(const m of raw.matchAll(/id="(sw\w+)"/g))ids[m[1]]=make();
ids.swWidth.value='2';ids.swMode.value='low';ids.swLayer.checked=true;ids.swSymbol.value='BTC';
const other={},doc={hidden:false,addEventListener(){},createElement:make,getElementById:id=>id==='enotSwing'?{querySelector:s=>ids[s.slice(1)]}:(other[id]??={...make(),value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}},getContext:()=>new Proxy({},{get:()=>()=>{},set:()=>true})})};
let calls=0;const ctx=vm.createContext({document:doc,AbortController,crypto:require('node:crypto'),setTimeout(){},clearTimeout(){},setInterval(){},requestAnimationFrame(){},performance,fetch:async()=>{calls++;throw Error('offline')}});
for(const s of scripts)vm.runInContext(s,ctx);
const B=[110,108,106,100,105,108,112,104,90,94,90,99,104,107,95,101,106,109];
const minutes={'1m':1,'3m':3,'5m':5,'15m':15,'1h':60,'4h':240,'1d':1440,'1w':10080};
const frames=Object.keys(minutes).concat('1M'),fmt=d=>d.toISOString().slice(0,16).replace('T',' ');
let pass=0,fail=0;const check=(name,v)=>{console.log(v?'PASS':'FAIL',name);v?pass++:fail++};
(async()=>{
 await new Promise(r=>setImmediate(r));ids.swSymbol.oninput();
 const initialCalls=calls;
 for(const interval of frames){
  // Cross Feb 29, month lengths, Monday boundaries and UTC sub-day boundaries.
  const d=interval==='1M'?new Date(Date.UTC(2024,0,1)):interval==='1w'?new Date(Date.UTC(2024,0,1)):new Date(Date.UTC(2024,1,28,0,0));
  const at=i=>interval==='1M'?new Date(Date.UTC(d.getUTCFullYear(),d.getUTCMonth()+i,1)):new Date(+d+i*minutes[interval]*60000);
  const rows=B.map((l,i)=>[+at(i),l+2,l+4,l,l+3]);
  ctx.qa.setView('BTCUSDT',interval,rows,'Синтетика');
  const t=ids.swNote.textContent;
  check(interval+' exact close times and full context',t.includes('Метка доступна с '+fmt(at(17))+' UTC')&&t.includes('минимум 100 · свеча '+fmt(at(3))+' UTC, доступен с '+fmt(at(6))+' UTC')&&t.includes(fmt(at(0))+' — '+fmt(at(18))+' UTC, закрытых свечей 18')&&t.includes('Равные минимумы 90 · '+fmt(at(8))+' и '+fmt(at(10))+' UTC'));
  // At prefix 14 target low 95 not yet observed. At prefix 17 it is not confirmed.
  ids.swRange.value='16';ids.swRange.oninput({target:{value:'16'}});
  check(interval+' cut forbids later mark and later window',!ids.swNote.textContent.includes('95 · свеча')&&ids.swNote.textContent.includes('закрытых свечей 16')&&ids.swNote.textContent.includes('Более поздние свечи скрыты'));
  ids.swRange.oninput({target:{value:'18'}});
  check(interval+' no future price or network',calls===initialCalls&&!ids.swNote.textContent.includes('Открытая свеча'));
 }
 console.log(pass+'/'+(pass+fail));if(fail)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
