'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),assert=require('node:assert/strict');
const select='enot-paper-selection-v1',alt='enot-paper-alternative-v1';
const value=(side,a,b)=>100*side*(b-a)/a-.07*(1+b/a);
const read=(p,k=key)=>JSON.parse(p.data.get(k));
async function scan(store,d,pairs,prices={},options={}){
 const time=T+M*d,p=page(null,time,store);
 const fetch=p.ctx.fetch;
 p.ctx.fetch=async address=>{
   const reply=await fetch(address),url=new URL(address);
   if(!url.pathname.endsWith('/klines'))return reply;
   const symbol=url.searchParams.get('symbol'),rows=await reply.json();
   for(const row of rows){
     const i=(row[6]+1-T)/M;
     const price=prices[symbol]?.[i];
     if(price!=null)row[4]=String(price);
   }
   return {...reply,json:async()=>rows};
 };
 await p.scan(pairs,options,time);
 const loaded=page(null,time,store);
 assert.equal(loaded.els.paperFile.disabled,false);
 assert.equal(loaded.els.paperRows.innerHTML,p.els.paperRows.innerHTML);
 return loaded;
}
async function path(side,exit,missing=false){
 const store=new Map(),entry=100+7*side;
 const p=await scan(store,0,{AUSDT:.7,BUSDT:.3*side,CUSDT:.14});
 const selection=read(p,select).records[0];
 assert.deepEqual(selection.top.map(x=>x.symbol),['AUSDT','BUSDT','CUSDT']);
 assert.equal(selection.top[1].side,side);
 const prices={AUSDT:{2:110.8,5:111.3},BUSDT:{2:entry,5:exit},CUSDT:missing?{}:{2:101,5:120}};
 await scan(store,2,{AUSDT:0,BUSDT:0,CUSDT:0},prices);
 return scan(store,5,{AUSDT:0,BUSDT:missing?'short':0,CUSDT:missing ? .7 : 0},prices,{noQuote:'BUSDT'});
}

test('two precommitted candidates: only the new record distinguishes opposite outcomes after restart',async()=>{
 for(const s of [1,-1]){
   const a=await path(s,100+s*8),b=await path(s,100+s*6);
   for(const k of [key,select])assert.equal(a.data.get(k),b.data.get(k));
   assert.notEqual(a.data.get(alt),b.data.get(alt));
   for(const [p,exit] of [[a,100+s*8],[b,100+s*6]]){
     const db=read(p,alt),x=db.records[0];
     assert.equal(db.training_eligible,false);
     assert.equal(x.symbol,'BUSDT');assert.equal(x.side,s);
     assert.equal(x.entry.price,100+s*7);assert.equal(x.exit.price,exit);
     const delta=value(s,x.entry.price,exit)-value(1,110.8,111.3);
     assert.ok(p.els.altSummary.textContent.endsWith(delta.toFixed(3).replace('.',',')+' п.п.'));
     assert.equal('net' in x,false);
     assert.equal(read(p).log[0].symbol,'AUSDT');
     assert.equal(read(p).log[0].status,'closed');
   }
 }
});
test('late catch-up while the next plan is active, no substitution of rank three',async()=>{
 const p=await path(1,108,true);
 assert.equal(read(p,alt).records[0].exit,null);
 assert.equal(read(p).log.at(-1).status,'planned');
 assert.match(p.els.altSummary.textContent,/ждём 1/);
 assert.doesNotMatch(p.els.altSummary.textContent,/средняя/);
 const next=await scan(p.data,6,{BUSDT:0},{BUSDT:{5:108}},{noQuote:'BUSDT'});
 const x=read(next,alt).records[0];
 assert.equal(x.exit.T,T+6*M);assert.equal(x.exit.price,108);
 assert.match(next.els.altSummary.textContent,/из них поздних 1/);
 const later=await scan(next.data,7,{BUSDT:0},{BUSDT:{2:200,5:300}});
 assert.deepEqual(read(later,alt).records[0],x);
});
test('the two windows expire independently, never impute zero',async()=>{
 for(const d of [96,97]){
   const data=new Map();
   await scan(data,0,{AUSDT:.7,BUSDT:.3});
   const p=await scan(data,d,{AUSDT:0,BUSDT:0},{AUSDT:{2:110.8,5:111.3},BUSDT:{2:107,5:108}});
   const x=read(p,alt).records[0];
   if(d===96){
     assert.equal(x.entry.T,x.exit.T);assert.equal(x.entry.price,107);
     assert.match(p.els.altSummary.textContent,/полных сравнений 1/);
   }else{
     assert.equal(x.entry,null);assert.equal(x.exit,null);
     assert.match(p.els.altSummary.textContent,/нет наблюдения 1/);
   }
 }
 for(const d of [99,100]){
   const q=await path(1,108,true);
   const p=await scan(q.data,d,{BUSDT:0},{BUSDT:{5:108}});
   assert.equal(read(p,alt).records[0].exit?.price,d===99?108:undefined);
   assert.equal(p.els.altSummary.textContent.includes('средняя'),d===99);
 }
});
test('gap in leader, single-candidate and skip cannot enter the comparison denominator',async()=>{
 const data=new Map();
 await scan(data,0,{AUSDT:.7,BUSDT:.3});
 await scan(data,5,{BUSDT:0},{BUSDT:{2:107,5:108}});
 const p=await scan(data,97,{CUSDT:.4});
 assert.equal(read(p).log[0].status,'gap');
 assert.match(p.els.altSummary.textContent,/нет наблюдения 1.*один кандидат 1/);
 assert.doesNotMatch(p.els.altSummary.textContent,/средняя/);
 const q=await scan(new Map(),0,{AUSDT:0,BUSDT:0});
 assert.equal(q.data.has(alt),false);
});
test('unlinked, malformed and missing comparisons cannot rewrite the original decision',async()=>{
 const p=await path(1,108);
 for(const change of [x=>x.side=-1,x=>x.symbol='CUSDT',x=>x.leader='BUSDT',x=>x.now++,
     x=>x.exit.T+=M,x=>x.exit.now++,x=>x.exit.source='stream',x=>x.entry.T-=M,x=>x.entry=null,x=>x.exit.price=0,
     x=>x.entry.source='carried',x=>x.net=10,x=>x.exit.source='other']){
   const db=read(p,alt);change(db.records[0]);
   const bad=JSON.stringify(db),store=new Map(p.data);store.set(alt,bad);
   const q=await scan(store,6,{BUSDT:0});
   assert.equal(q.data.get(alt),bad);
   assert.match(q.els.altWarning.textContent,/не прошли/);
   assert.doesNotMatch(q.els.altSummary.textContent,/средняя/);
   assert.deepEqual(read(q).log[0],read(p).log[0]);
 }
 p.data.delete(alt);
 const q=await scan(p.data,6,{BUSDT:0});
 assert.match(q.els.altSummary.textContent,/без записи сравнения 1/);
 assert.equal(q.data.has(alt),false);
});
test('unavailable secondary storage never blocks primary or overwrites a foreign tab',async()=>{
 const data=new Map(),p=page(null,T,data);
 data.set(alt,'other tab');
 await p.scan({AUSDT:.7,BUSDT:.3});
 assert.equal(data.get(alt),'other tab');
 assert.match(p.els.altWarning.textContent,/только в этой вкладке/);
 assert.equal(read(p).log[0].symbol,'AUSDT');
});
