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
test('закрытый период отклоняется',()=>{
 const dir=fs.mkdtempSync(path.join(os.tmpdir(),'enot-'));
 try{fs.writeFileSync(path.join(dir,'X.json'),JSON.stringify({symbol:'X',rows:[[Date.UTC(2026,6,1),1,1,1,1,1]],funding:[]}));A.throws(()=>B.load(dir),/закрытый период/)}
 finally{fs.rmSync(dir,{recursive:true})}
});
