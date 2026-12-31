'use strict';
// node null.cjs — проверка самой проверки. На 60 случайных рынках пользы нет, и доля побед над монеткой
// должна ложиться ровно от 0 до 1. Перекос означал бы ошибку в движке или сравнении. Около минуты.
const {Worker,isMainThread,parentPort,workerData}=require('node:worker_threads'),B=require('./backtest.js');
function walk(seed,n){
 const r=B.random(seed),rows=[];let p=100;
 for(let i=0;i<n;i++){let c=p,h=p,l=p;for(let k=0;k<15;k++){c*=1+(r()-.5)*.004;h=Math.max(h,c);l=Math.min(l,c)}rows.push([i*900000,p,h,l,c,1]);p=c}
 return rows;
}
const markets=k=>[1,2,3].map(s=>({symbol:'T'+s+'USDT',rows:walk(k+s,96*210),funding:[]}));
module.exports={walk,markets};
if(!isMainThread&&workerData?.nulls)for(const k of workerData.nulls)parentPort.postMessage(B.study({tf:'15m',width:1},markets(1000+k*10)));
else if(require.main===module){
 const out=[],jobs=[0,1,2,3].map(w=>Array.from({length:15},(_,i)=>i*4+w));
 Promise.all(jobs.map(nulls=>new Promise((ok,no)=>new Worker(__filename,{workerData:{nulls}}).on('message',m=>out.push(m)).once('error',no).once('exit',ok)))).then(()=>{
  const tens=new Array(10).fill(0);for(const x of out)tens[Math.min(9,Math.floor(x.coin.beaten*10))]++;
  const f=k=>(out.reduce((s,x)=>s+k(x),0)/out.length).toFixed(3);
  console.log('рынков',out.length,'· доля побед по десяткам',tens.join(' '),'· среднее',f(x=>x.coin.beaten),'· правило',f(x=>x.netR),'· монетка',f(x=>x.coin.mean));
  console.log('ложных побед над 95% монеток:',out.filter(x=>x.coin.beaten>=.95).length,'из',out.length);
 });
}
