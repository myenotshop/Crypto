'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const assert=require('node:assert/strict'),{test}=require('node:test');
const watch='enot-radar-watch-v1',X='XUSDT',A='AUSDT',pairs={AUSDT:0,BUSDT:0,XUSDT:0,ZUSDT:0};
const full=1200,one=25,none=24;
async function start(pins=[A],pool=pairs){
 const p=page(null,T,new Map([[watch,JSON.stringify(pins)]]));
 const plan=await p.scan({...pool,[X]:.15});
 assert.equal(plan.symbol,X);
 assert.equal(plan.status,'planned');
 return p;
}
async function tick(p,n,budget=one,pool=pairs){
 await p.scan(pool,{budget,closes:{2:102,5:102.5}},T+n*M);
 return JSON.parse(p.data.get(key)).log[0];
}
async function series(budget,restart=false,pool=pairs,pins=[A]){
 let p=await start(pins,pool),row,seen=[];
 for(let n=1;n<=100;n++){
   if(restart)p=page(null,T+n*M,p.data);
   row=await tick(p,n,budget(n),pool);
   seen.push([...p.requested]);
   if(['closed','gap'].includes(row.status))break;
 }
 return {row,seen,p};
}
const vm=require('node:vm');
const tracking=p=>p.els.paperTracking.textContent;
test('open leg precedes pins only at entry and exit, including restored sessions',async()=>{
 const control=await series(()=>full);
 assert.equal(control.row.status,'closed');
 assert.ok(Math.abs(control.row.net-.34985294117647)<1e-11);
 for(const reload of [false,true])for(const budget of [one,27]){
   const {row,seen,p}=await series(()=>budget,reload);
   assert.equal(row.entryAudit.first.T,T+2*M);
   assert.equal(row.exit,102.5);
   assert.equal(row.net,control.row.net);
   assert.deepEqual(row.coverage,control.row.coverage);
   assert.deepEqual(seen.map(s=>s[0]),[A,X,A,A,X]);
   for(const requested of seen){
     assert.equal(requested.length,budget===one?1:2);
     assert.equal(new Set(requested).size,requested.length);
   }
   assert.match(tracking(p),/XUSDT · выход .*ряд по запросу/);
   const next=JSON.parse(p.data.get(key)).log[1];
   assert.equal(next.coverage.attempts,budget===one?1:2);
   assert.equal(next.coverage.total,4);
   assert.equal(next.T,T+5*M);
 }
});
test('25 pinned slots and an already pinned target cannot consume an extra request',async()=>{
 const pins=Array.from({length:25},(_,i)=>'P'+i+'USDT');
 const pool=Object.fromEntries([...pins,X].map(s=>[s,0]));
 for(const list of [pins,[...pins,X]]){
   const p=await start(list,pool);
   const row=await tick(p,2,63,pool);
   assert.equal(row.status,'entered');
   assert.equal(p.requested[0],X);
   assert.equal(p.requested.length,25);
   assert.equal(new Set(p.requested).size,25);
   assert.deepEqual(JSON.parse(p.data.get(watch)),list);
 }
});
test('zero slots cannot be bypassed, expiry stays a gap and cannot displace a new choice',async()=>{
 for(const budget of [0,none]){
   const p=await start();
   assert.equal((await tick(p,2,budget)).status,'planned');
   assert.deepEqual(p.requested,[]);
   assert.match(tracking(p),/нет доступных запросов/);
   assert.match(p.els.paperStatus.textContent,/при выборе · Полный охват/);
   assert.equal((await tick(p,97)).status,'gap');
   assert.deepEqual(p.requested,[A]);
   assert.equal(tracking(p),'');
 }
 const end=await series(()=>none);
 assert.equal(end.row.status,'gap');
 assert.equal(end.seen.length,97);
 assert.ok(end.seen.every(a=>a.length===0));
});
test('last usable close is recovered, without borrowing the present price',async()=>{
 for(const [entered,end] of [[false,97],[true,100]]){
   for(const late of [0,1]){
     const p=await start();
     if(entered)await tick(p,2);
     const row=await tick(p,end-1+late);
     assert.deepEqual(p.requested,[late?A:X]);
     if(late){
       assert.equal(row.status,'gap');assert.equal(row.exit,undefined);
     }else{
       assert.equal(row.entry,102);assert.equal(row.exit,102.5);
       assert.equal(row.status,'closed');
       if(!entered)assert.equal(row.entryAudit.first.T,T+96*M);
     }
   }
 }
});
test('unlisted, incomplete and failed rows remain distinct and retry on the following slice',async()=>{
 for(const [pool,reason] of [[{AUSDT:0},/нет в списке/],[{...pairs,XUSDT:'short'},/непригодный/],[{...pairs,XUSDT:'error'},/HTTP 500/]]){
   const p=await start();
   const missing=await tick(p,2,one,pool);
   assert.deepEqual(p.requested,[pool.XUSDT?X:A]);
   assert.equal(missing.status,'planned');
   assert.match(tracking(p),reason);
   const late=await tick(p,3);
   assert.deepEqual(p.requested,[X]);
   assert.equal(late.entryAudit.first.T,T+3*M);
   assert.equal(late.entry,102);
   await tick(p,4);assert.equal(tracking(p),'');
   assert.equal((await tick(p,5)).status,'closed');
 }
});
test('a live candle does not cost an extra slot or generate a duplicate observation',async()=>{
 const p=await start();
 vm.runInContext(`feed.read=(s,t,prev)=>s==='XUSDT'?MinuteFeed.append(prev,
   {t:t-60000,T:t-1,x:true,i:'1m',c:'102',q:'30000'},t):null`,p.ctx);
 for(let n=1;n<=5;n++){
   const row=await tick(p,n);
   assert.deepEqual(p.requested,[A]);
   if(n===2||n===5)assert.match(tracking(p),/ряд из потока/);
   if(n===5){
     assert.equal(row.entryAudit.first.source,'stream');
     assert.equal(row.exitAudit.source,'stream');
     const c=JSON.parse(p.data.get(key)).log[1].coverage;
     assert.equal(c.attempts,2);assert.equal(c.streamed,1);
   }
 }
});
