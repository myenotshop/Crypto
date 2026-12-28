'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const quoteKey='enot-paper-quotes-v1',symbol='AUSDT';
async function pass(data,d,side,{width=.02,offset=0,late=0,missing=false,short=false,conflict=false,move=0}={}){
 const at=T+d*M,p=page(null,at,data),fetch=p.ctx.fetch;
 const entry=100+side*9,exit=entry+side*.5;
 p.ctx.fetch=async url=>{
   const reply=await fetch(url);
   if(!url.endsWith('bookTicker'))return reply;
   const mid=(d===0?109:d===2?entry:exit)+move;
   const time=at+2600+late+offset;
   const q={symbol,time,bidPrice:String(mid-width/2),askPrice:String(mid+width/2)};
   return {...reply,json:async()=>missing?[]:conflict?[q,{...q,time:time-1}]:[q]};
 };
 await p.scan({[symbol]:d===0 ? .6*side:short?'short':0},{late,closes:{2:entry,5:exit}},at);
 return page(null,at+late,data);
}
async function play(side=1,a={},b={},first=2,last=5){
 const data=new Map();
 await pass(data,0,side);
 await pass(data,first,side,a);
 return pass(data,last,side,b);
}
function diagnostic(side,a,b){
 const x=100+side*(9+a/2),y=100+side*(9.5-b/2);
 return (side*(y-x)-.0005*(x+y))*100/x;
}

const record=p=>JSON.parse(p.data.get(quoteKey)).records[0];
test('long and short on opposite sides of the spread, original return stays frozen',async()=>{
 for(const side of [1,-1]){
   const ref=await play(side);
   for(const a of [.02,.5])for(const b of [.02,.5]){
     const p=await play(side,{width:a},{width:b}),x=record(p);
     assert.equal(p.els.quoteWarning.textContent,'');
     assert.equal(p.data.get(key),ref.data.get(key));
     assert.equal(x.entry.at,T+2*M);assert.equal(x.exit.at,T+5*M);
     assert.equal(x.entry.book.time,x.entry.at+2600);
     assert.equal(x.exit.book.time,x.exit.at+2600);
     assert.equal(JSON.parse(p.data.get(quoteKey)).training_eligible,false);
     assert.equal('net' in x,false);
     assert.match(p.els.quoteSummary.textContent,/Сравнимы 1 из 1/);
     assert.ok(p.els.quoteRecent.textContent.includes(diagnostic(side,a,b).toFixed(3).replace('.',',')+'% по bid/ask'));
   }
 }
});
test('each leg has its own closed-minute boundary, pass delay and quote age',async()=>{
 for(const [opts,state] of [
   [{missing:true},'missing'],[{conflict:true},'conflict'],[{width:-.1},'invalid'],
   [{offset:1},'future'],[{offset:-2600},'observed'],[{offset:-2601},'before'],
   [{offset:-5000,late:3000},'observed'],[{offset:-5001,late:3000},'stale'],
   [{late:57399},'observed'],[{late:57400},'late']
 ])for(const k of ['entry','exit']){
   const p=await play(1,k==='entry'?opts:{},k==='exit'?opts:{});
   assert.equal(record(p)[k].state,state);
   assert.equal(record(p)[k==='entry'?'exit':'entry'].state,'observed');
   assert.equal(p.els.quoteWarning.textContent,'');
   assert.match(p.els.quoteSummary.textContent,state==='observed'?/Сравнимы 1 из 1/:/без сравнения 1/);
   if(state!=='observed')assert.match(p.els.quoteRecent.textContent,/нет расчёта/);
 }
});
test('no hindsight for a missed minute even if both closes are recovered',async()=>{
 for(const [a,b] of [[3,5],[2,6],[3,6]]){
   const p=await play(1,{move:5},{move:-3},a,b),x=record(p);
   assert.equal(JSON.parse(p.data.get(key)).log[0].status,'closed');
   for(const leg of [x.entry,x.exit])if(leg.T>leg.at){
     assert.equal(leg.book,null);assert.equal(leg.state,'missed');
   }
   assert.match(p.els.quoteSummary.textContent,/проход пропущен 1/);
   assert.match(p.els.quoteRecent.textContent,/нет расчёта/);
 }
});
test('a later candle does not erase a timely quote, and an old plan is never backfilled',async()=>{
 const data=new Map();
 await pass(data,0,1);
 await pass(data,2,1,{short:true});
 const copy=new Map(data);copy.delete(quoteKey);
 await pass(data,3,1,{move:7});
 const p=await pass(data,5,1);
 assert.equal(record(p).entry.book.ask,109.01);
 assert.equal(JSON.parse(data.get(key)).log[0].entryAudit.first.T,T+3*M);
 assert.match(p.els.quoteSummary.textContent,/Сравнимы 1 из 1/);
 const old=await pass(copy,5,1);
 assert.equal(copy.has(quoteKey),false);
 assert.match(old.els.quoteSummary.textContent,/без записи 1/);
});
test('foreign, damaged or inconsistent records are isolated on reload',async()=>{
 const good=await play();
 for(const edit of [
   x=>x.symbol='BUSDT',x=>x.side=-1,x=>x.now++,x=>x.net=2,x=>x.entry.at++,
   x=>x.exit.T-=M,x=>x.exit.now++,x=>x.exit.book.time++,x=>x.entry.book.bid=0,
   x=>x.entry.book.ask=1,x=>x.entry.book.time-=6000,x=>x.entry.state='missed'
 ]){
   const db=JSON.parse(good.data.get(quoteKey));edit(db.records[0]);
   const bad=JSON.stringify(db),data=new Map(good.data);data.set(quoteKey,bad);
   const p=await pass(data,6,1);
   assert.equal(data.get(quoteKey),bad);
   assert.match(p.els.quoteWarning.textContent,/не прошли/);
   assert.match(p.els.quoteSummary.textContent,/Сравнимы 0 из 1/);
   assert.match(p.els.paperTotals.textContent,/Закрыто 1/);
 }
});
test('concurrent quote storage does not prevent the primary write or overwrite another tab',async()=>{
 const data=new Map(),p=page(null,T,data);
 data.set(quoteKey,'another tab');
 await p.scan({AUSDT:.6});
 assert.equal(data.get(quoteKey),'another tab');
 assert.match(p.els.quoteWarning.textContent,/только в этой вкладке/);
 assert.equal(JSON.parse(data.get(key)).log[0].status,'planned');
});

test('same pass settles the previous symbol and pins a different leader, without borrowing quotes',async()=>{
 const data=new Map();
 await pass(data,0,1);await pass(data,2,1);
 const p=page(null,T+5*M,data);
 await p.scan({AUSDT:0,BUSDT:.7},{closes:{2:109,5:109.5},noQuote:'AUSDT'},T+5*M);
 const q=page(null,T+5*M,data);
 const records=JSON.parse(data.get(quoteKey)).records;
 assert.equal(records.length,2);
 assert.equal(records[0].exit.state,'missing');
 assert.equal(records[1].symbol,'BUSDT');
 assert.equal(records[1].entry,null);
 assert.match(q.els.quoteSummary.textContent,/нет котировки 1/);
});
test('jump from the selection straight beyond both legs never reuses a current quote',async()=>{
 const data=new Map();
 await pass(data,0,-1);
 const p=await pass(data,6,-1),x=record(p);
 assert.equal(x.entry.state,'missed');assert.equal(x.exit.state,'missed');
 assert.equal(x.entry.T,x.exit.T);
 assert.equal(x.entry.book,null);assert.equal(x.exit.book,null);
 assert.match(p.els.quoteSummary.textContent,/проход пропущен 1/);
});
