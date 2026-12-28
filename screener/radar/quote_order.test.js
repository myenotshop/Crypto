'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const quotes='enot-paper-quotes-v1',symbol='AUSDT';
const quote=vm.runInContext('Radar.quote',page().ctx);
function decimals(shift=0){
 const digits='10899'+'0'.repeat(21);
 const encode=units=>{
   const s=units.toString().padStart(34,'0'),pos=s.length-23+shift;
   return s.slice(0,pos)+'.'+s.slice(pos);
 };
 const x=BigInt(digits);
 return [encode(x),encode(x+1n)];
}
async function attempt(side,minute,prices,age=0){
 const data=new Map(),p=page(null,T,data),fetch=p.ctx.fetch;
 let d;
 p.ctx.fetch=async url=>{
   const res=await fetch(url);
   if(!url.endsWith('bookTicker')||!d)return res;
   if(minute!==d){
     const mid=100+side*(d===2?9:9.5);
     return {...res,json:async()=>[{symbol,time:T+d*M+2600,bidPrice:String(mid-.01),askPrice:String(mid+.01)}]};
   }
   const [bidPrice,askPrice]=prices,time=T+d*M+2600-age;
   return {...res,json:async()=>[{symbol,bidPrice,askPrice,time}]};
 };
 for(d of [0,2,5])await p.scan({[symbol]:d?0:.6*side},{closes:{2:100+side*9,5:100+side*9.5}},T+d*M);
 const before=new Map(data),q=page(null,T+5*M,data);
 assert.deepEqual(data,before);
 for(const id of ['quoteSummary','quoteRecent','quoteWarning','paperTotals'])
   assert.equal(q.els[id].textContent,p.els[id].textContent);
 assert.equal(q.els.quoteWarning.textContent,'');
 const [row,next]=JSON.parse(data.get(key)).log;
 assert.equal(row.status,'closed');assert.equal(row.side,side);
 const leg=JSON.parse(data.get(quotes)).records[0][minute===2?'entry':'exit'];
 return {data,row,leg,coverage:next.coverage,summary:q.els.quoteSummary.textContent,detail:q.els.quoteRecent.textContent};
}

test('exact price order on both legs and sides survives reload without changing the M1 attempt',async()=>{
 for(const side of [1,-1]){
   const baseline=await attempt(side,2,['108.98','109.00']);
   for(const d of [2,5]){
     const check=async(bidPrice,askPrice,order)=>{
       const x=await attempt(side,d,[bidPrice,askPrice]);
       assert.equal(JSON.stringify(x.row),JSON.stringify(baseline.row));
       const spread=quote({time:T,bidPrice,askPrice},T);
       if(d===5)assert.equal(x.coverage.quoted,order<0?0:1);
       if(order<0){
         assert.equal(spread,null);
         assert.equal(x.leg.state,'invalid');
         assert.equal(x.leg.book,null);
         assert.match(x.summary,/Сравнимы 0 из 1.*неверные данные 1/);
         assert.match(x.detail,/нет расчёта/);
         assert.doesNotMatch(x.detail,/по bid\/ask/);
       }else{
         assert.equal(Math.sign(spread),order);
         assert.equal(x.leg.state,'observed');
         assert.match(x.summary,/Сравнимы 1 из 1/);
         assert.match(x.detail,/по bid\/ask/);
       }
     };
     await check('108.98','109.00',1);
     await check('108.99','108.9900',0);
     await check('109','108.99',-1);
     await check('108.9900000000000001','108.99',-1);
     for(const shift of [-8,-4,0,4,8]){
       const [lo,hi]=decimals(shift);
       assert.equal(+lo,+hi);
       await check(hi,lo,-1);
       await check(lo,hi,1);
     }
   }
 }
});
test('price order and quote age stay independent',async()=>{
 const [lo,hi]=decimals();
 for(const d of [2,5])for(const [age,state] of [
   [0,'observed'],[2600,'observed'],[2601,'before'],[5001,'stale'],[-1001,'future']
 ]){
   const good=await attempt(1,d,[lo,hi],age),bad=await attempt(1,d,[hi,lo],age);
   assert.equal(good.leg.state,state);
   assert.equal(bad.leg.state,'invalid');
   assert.equal(bad.leg.book,null);
   assert.deepEqual(good.row,bad.row);
 }
});
test('v1 keeps decimal-only strings and observes exact equal prices without rewriting history',async()=>{
 const padded='1.'+'0'.repeat(126);
 const x=await attempt(1,2,[padded,'1']);
 assert.equal(x.leg.state,'observed');
 assert.deepEqual(x.leg.book,{bid:1,ask:1,time:T+2*M+2600});
 for(const bad of [padded+'0','1e0','+1',' 1',['1'],true]){
   const y=await attempt(1,2,[bad,'1']);
   assert.equal(y.leg.state,'invalid');
   assert.equal(y.leg.book,null);
 }
 const db=JSON.parse(x.data.get(quotes));
 db.records[0].entry.book={bid:108.99,ask:108.99,time:T+2*M+2600};
 x.data.set(quotes,JSON.stringify(db));
 const before=new Map(x.data),reload=page(null,T+5*M,x.data);
 assert.deepEqual(x.data,before);
 assert.match(reload.els.quoteSummary.textContent,/Сравнимы 1 из 1/);
 assert.match(reload.els.quoteRecent.textContent,/\+0,359% по bid\/ask/);
});
