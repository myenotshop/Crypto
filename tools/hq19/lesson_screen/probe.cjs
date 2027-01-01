'use strict';
const {test}=require('node:test'),A=require('node:assert/strict');
const {core,base,a9,conf,both,bos,b3,rise,b3sure,mirror,quiet,long,eth,run}=require('./cases.cjs');
const Market=require(require('node:path').join(core,'market.js'));
for(const side of [1,-1]){
 const map=rows=>side===1?rows:mirror(rows),p=v=>side===1?v:200-v,tag=side===1?'HH':'LL';
 const get=rows=>run(map(rows)).snapshots;
 test(tag+' до и после подтверждения и А9',()=>{
   const s=get(a9);
   A.equal(s[1].guard,null);A.equal(s[2].guard,p(90));A.equal(s[4].lead,null);
   A.deepEqual(s[4].marks,[]);
   for(let k=5;k<8;k++)A.deepEqual(s[k].marks,[[tag,3,5,p(110)]]);
   A.equal(s[7].lead,p(110));A.equal(s[8].lead,p(114));
   A.deepEqual(s[8].marks,[[tag,6,8,p(114)]]);A.deepEqual(s[8].events,[]);
   A.equal(s[8].direction,0);A.equal(get(rise).at(-1).direction,side);
 });
 test(tag+' префиксы без будущего и повтор с заменой хвоста',()=>{
   for(const rows of [a9,conf,both,bos,b3,b3sure]){
    const s=get(rows);
    for(let i=1;i<=rows.length;i++)A.deepEqual(get(rows.slice(0,i)).at(-1),s[i-1]);
    A.deepEqual(s.slice(0,6),get(base));
   }
 });
 test(tag+' CONF раньше А9 и раньше одновременного BOS. Отдельный BOS',()=>{
   for(const [rows,name,from,at,line] of [[conf,'продолжение',3,8,110],[both,'продолжение',3,10,110],[bos,'слом',0,10,90]]){
    const s=get(rows);A.deepEqual(s[at-1].events,[]);
    A.deepEqual(s[at].events,[[name,from,at,p(line)]]);
    A.deepEqual(s[at].marks[0],[tag,3,5,p(110)]);
   }
 });
 test(tag+' Б3 до и после установления направления',()=>{
  for(const [rows,price] of [[b3,110],[b3sure,124]]){
    const s=get(rows.concat(quiet(3)));const n=rows.length-1;
    A.equal(s[n-1].short,false);A.equal(s[n].events.at(-1)[0],'слом');
    for(const r of s.slice(n)){
      A.equal(r.direction,0);A.equal(r.guard,p(price));A.equal(r.short,true);
      A.ok(r.doubt.some(t=>t.includes('место линии слома не определено')));
    }
  }
 });
}
test('1021 закрытая свеча против последних 999. Слияние сохраняет основу',()=>{
 const s=run(long).snapshots;A.deepEqual(s.at(-1).marks,s[5].marks);
 A.equal(s.at(-1).guard,90);A.equal(s.at(-1).lead,110);
 const rows=long.map((r,i)=>[i*900000,...r]);
 A.deepEqual(Market.merge(rows.slice(0,999),rows.slice(-49),'15m'),rows);
 A.deepEqual(run(long.slice(-999)).snapshots.at(-1).marks,[]);
});
test('77-034 Б3 на реальном фрагменте',()=>{
 const rows=eth(),s=run(rows,1e7).snapshots;
 A.deepEqual(s[125].marks.at(-1),['HH',87,89,0.6416]);
 A.equal(rows[124][1],0.644);A.equal(s[125].guard,0.6218);
 A.deepEqual(s[126].events.at(-1),['слом',53,126,0.6218]);
 for(const state of s.slice(126)){
   A.equal(state.guard,0.6416);A.equal(state.direction,0);A.match(state.why,/место линии слома не определено/);
 }
});
