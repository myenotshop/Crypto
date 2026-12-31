'use strict';
const test=require('node:test'),A=require('node:assert/strict'),fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const B=require('./backtest.js'),Q=900000;
const {walk,markets}=require('./null.cjs');
test('старшие свечи только полные и по границам UTC',()=>{
 const rows=walk(9,103).slice(3),h=B.group(rows,'1h');A.equal(h[0][0],4*Q);A.equal(h.length,24);
 A.equal(h[0][1],rows[1][1]);A.equal(h[0][4],rows[4][4]);A.equal(h[0][2],Math.max(...rows.slice(1,5).map(r=>r[2])));
});
test('на случайных рынках правило в среднем не отличается от монетки, повтор даёт то же самое',()=>{
 const all=[0,10,20,30].map(k=>B.study({tf:'15m',width:1},markets(k)));
 A.deepEqual(B.study({tf:'15m',width:1},markets(0)),all[0]);
 for(const a of all){
  A.ok(a.trades>200);A.ok(a.interval[0]<a.netR&&a.netR<a.interval[1]);A.ok(Math.abs(a.grossR)<.15);
  A.ok(a.netR<a.grossR);A.ok(Math.abs(a.grossR-a.costR-a.fundingR-a.netR)<1e-9);
 }
 // Один рынок может попасть в хвост, поэтому смотрим среднее. Полная проверка на 60 рынках в null.cjs.
 const mean=all.reduce((x,a)=>x+a.coin.beaten,0)/4;A.ok(mean>.1&&mean<.9,String(mean));
});
test('монеты с разным началом: ответ не зависит от имени первой, сделки не теряются',()=>{
 const T0=Date.UTC(2024,0,1),coin=(symbol,seed,from,n)=>{
  let x=seed,p=50000;const rnd=k=>(x=x*48271%2147483647)%k,rows=[];
  for(let i=0;i<n;i++){const o=p,c=o+rnd(401)-200;rows.push([T0+(from+i)*Q,o,Math.max(o,c)+rnd(90),Math.min(o,c)-rnd(90),c,1]);p=c>20000&&c<90000?c:50000}
  return {symbol,rows,funding:[]};
 };
 const long=coin('LONG',7,0,96*84),late=coin('LATE',77,96*49,96*35),v={tf:'1h',width:1};
 const [a,b]=[[long,late],[late,long]].map(s=>B.study(v,s));
 A.ok(a.trades>20);A.equal(a.trades,b.trades);A.equal(a.curve.length,b.curve.length);
 for(const r of [a,b])A.ok(Math.abs(r.curve.at(-1)-r.totalR)<.01);
 for(const k of ['interval','halves'])a[k].forEach((q,i)=>A.ok(Math.abs(q-b[k][i])<1e-9));
});
test('закрытый период отклоняется',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-'));
 try{fs.writeFileSync(path.join(dir,'X.json'),JSON.stringify({symbol:'X',rows:[[Date.UTC(2026,6,1),1,1,1,1,1]],funding:[]}));A.throws(()=>B.load(dir),/закрытый период/)}
 finally{fs.rmSync(dir,{recursive:true})}
});
