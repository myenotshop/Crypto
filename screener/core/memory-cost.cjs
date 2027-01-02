'use strict';
// node memory-cost.cjs ПАПКА_СРАВНЕНИЯ. Папки с полным кодом screener/core, без файлов истории.
// Сравнение на искусственных входах. По одному прогреву, далее медианы пяти запусков в одном процессе.
const path=require('node:path'),{gzipSync}=require('node:zlib'),{performance}=require('node:perf_hooks');
const M=require('./memory.js'),cur=require('./memory.cjs'),{random}=require('./backtest.js');
if(!process.argv[2])throw Error('Нужна папка исходной версии.');
const old=require(path.resolve(process.argv[2],'memory.cjs'));
const median=a=>+a.sort((a,b)=>a-b)[Math.floor(a.length/2)].toFixed(1),HOUR=36e5;
for(const n of [2000,6000,12000]){
 const rng=random(341),list=Array.from({length:n},(_,i)=>{
  const opened=Date.UTC(2000,0,3)+Math.floor(10*365*24*i/n)*HOUR;
  return {id:'L '+opened,symbol:'L',d:1,opened,closed:opened+HOUR,r:rng()*3-1,x:[rng(),rng(),rng(),rng()]};
 });
 const times=[[],[]],results=[];
 for(let k=0;k<6;k++){
  for(const i of k%2?[0,1]:[1,0]){
   const fn=i?cur:old,start=performance.now();
   results[i]=fn.shadows(list);
   if(k)times[i].push(performance.now()-start);
  }
 }
 const changed=results[0].filter((c,i)=>c.answer!==results[1][i].answer).length;
 const bank=M.pack(list,['L'],list.at(-1).closed);
 const packs=[JSON.stringify(bank.cases.map(([i,d,o,c,r,...x])=>[i,d,o/HOUR,c/HOUR,+r.toFixed(3),...x.map(v=>+v.toFixed(6))])),JSON.stringify(bank.cases)];
 console.log(JSON.stringify({n,ms:times.map(median),changed,rows:bank.cases.length,bytes:packs.map(s=>Buffer.byteLength(s)),gzip:packs.map(s=>gzipSync(s).length)}));
}
