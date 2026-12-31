'use strict';
// node check.js ПАПКА_CORE — монеты с разным началом: ответ не должен зависеть от имени первой.
const path=require('node:path'),A=require('node:assert/strict');
const {study}=require(path.resolve(process.argv[2],'backtest.js'));
const Q=900000,T0=Date.UTC(2024,0,1);
function coin(symbol,seed,from,n){
 let x=seed,p=50000;const rnd=k=>(x=x*48271%2147483647)%k,rows=[];
 for(let i=0;i<n;i++){const o=p,c=o+rnd(401)-200;rows.push([T0+(from+i)*Q,o,Math.max(o,c)+rnd(90),Math.min(o,c)-rnd(90),c,1]);p=c>20000&&c<90000?c:50000}
 return {symbol,rows,funding:[]};
}
const long=coin('LONG',7,0,96*84),late=coin('LATE',77,96*49,96*35),v={tf:'1h',width:1};
const pick=r=>({trades:r.trades,interval:r.interval,halves:r.halves,curve:r.curve.at(-1),weeks:r.curve.length,total:r.totalR});
const a=pick(study(v,[long,late])),b=pick(study(v,[late,long]));
console.log('первая длинная',JSON.stringify(a));console.log('первая поздняя',JSON.stringify(b));
A.ok(a.trades>20);A.ok(Math.abs(a.curve-a.total)<.01);
// Сами сделки те же, порядок в сумме может дать разницу в последнем знаке.
const near=(x,y)=>[x].flat().forEach((q,i)=>A.ok(Math.abs(q-[y].flat()[i])<1e-9));
try{A.equal(a.weeks,b.weeks);for(const k of ['trades','interval','halves','total'])near(a[k],b[k]);A.ok(Math.abs(b.curve-b.total)<.01)}
catch(e){console.log('ЗАВИСИТ ОТ ПОРЯДКА');process.exit(1)}
console.log('не зависит от порядка');
