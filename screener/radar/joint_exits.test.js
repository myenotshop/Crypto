'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
const alt='enot-paper-alternative-v1',review='enot-paper-alt-review-v1';
const read=(p,k)=>JSON.parse(p.data.get(k));
const net=(side,entry,exit)=>(100*side*(exit-entry)-.07*(entry+exit))/entry;
async function step(p,d,a=110.55,b=105.04,side=1,entry=104){
 const old=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const response=await old(url),symbol=new URL(url).searchParams.get('symbol');
   if(!['AUSDT','BUSDT'].includes(symbol))return response;
   const rows=await response.json(),leader=symbol==='AUSDT',start=leader?110:104;
   for(const row of rows){
     const i=(row[6]+1-T)/M;
     const px=i===5?(leader?a:b):i===2?(leader?110:entry):start+.25*Math.min(i,0)*(leader?2:1);
     row[4]=(start+side*(px-start)).toFixed(5);
   }
   return {...response,json:async()=>rows};
 };
 try{await p.scan({AUSDT:0,BUSDT:0},{noQuote:d?'AUSDT':undefined},T+d*M)}
 finally{p.ctx.fetch=old}
}
async function pair(side=1,options={}){
 const p=page(null,T,new Map(),options);
 for(const d of [0,2,5])await step(p,d,110.55,105.04,side);
 const x=read(p,key).log[0],y=read(p,alt).records[0];
 assert.deepEqual([x.symbol,x.side,x.status,y.symbol,y.side],['AUSDT',side,'closed','BUSDT',side]);
 return p;
}
const visible=p=>p.els.altRecent.textContent;
function restore(p,d){
 const q=page(null,T+d*M,new Map(p.data));
 assert.equal(visible(p),visible(q));
 assert.deepEqual(p.data,q.data);
 return q;
}

const line=p=>visible(p).split('\n').find(s=>s.startsWith('Оба выхода'));
const label=n=>(n>0?'+':'')+n.toFixed(3).replace('.',',')+' п.п.';
const first=p=>read(p,key).log[0];
const expected=(side,a,b)=>net(side,104,104+side*(b-104))-net(side,110,110+side*(a-110));
for(const side of [1,-1]){
 test('matched exits vs second-only sensitivity, fixed original returns, side '+side,async()=>{
   for(const [a,b] of [[110.11,104.26],[111.1,104.832],[111.32,105.04],
     [110.55,104.26],[110.55,105.04],[110,104]]){
     const p=await pair(side,{bundle:true});
     const previous=first(p),original=p.data.get(alt);
     await step(p,6,a,b,side);
     const q=restore(p,6),leader=first(q),other=read(q,review).records[0];
     assert.equal(leader.net,previous.net);
     assert.equal(leader.exit,previous.exit);
     assert.equal(q.data.get(alt),original);
     assert.equal(other.exit.T,leader.exitAudit.review.T);
     assert.equal(other.exit.now,leader.exitAudit.review.now);
     const diff=expected(side,a,b),initial=expected(side,110.55,105.04);
     assert.ok(q.els.altSummary.textContent.endsWith(label(initial)));
     assert.ok(line(q).includes('разница '+label(diff)),line(q));
     assert.equal(line(q).includes('знак изменился'),diff*initial<0);
     if(b!==105.04){
       const sensitivity=expected(side,110.55,b);
       assert.ok(visible(q).includes('только второй после сверок, лидер по первым ценам · пересчёт разницы '+label(sensitivity)));
     }else assert.doesNotMatch(visible(q),/только второй после сверок/);
   }
 });
}
test('first discrepancies from different scans cannot form a joint pair',async()=>{
 const p=await pair();
 await step(p,6,110.11,105.04);
 await step(p,7,110.55,104.26);
 const q=restore(p,7);
 assert.equal(first(q).exitAudit.review.T,T+6*M);
 assert.equal(read(q,review).records[0].exit.T,T+7*M);
 assert.match(line(q),/нет общего среза/);
 assert.doesNotMatch(line(q),/п\.п\.|знак/);
});
test('stream copies do not independently review old closes',async()=>{
 for(const symbol of ['AUSDT','BUSDT']){
   const p=await pair();
   p.ctx.streamed=symbol;
   vm.runInContext("feed.read=(s,t,a)=>s===streamed?MinuteFeed.append(a,{t:t-60000,T:t-1,x:true,i:'1m',c:'105',q:'30000'},t):null",p.ctx);
   await step(p,6,110.11,104.26);
   const q=restore(p,6);
   assert.match(line(q),/нет общего среза/);
   assert.doesNotMatch(line(q),/п\.п\./);
 }
});
test('a changed second entry cannot leak into a comparison of exits',async()=>{
 const p=await pair();
 await step(p,6,110.11,104.26,1,107);
 const q=restore(p,6);
 assert.equal(read(q,review).records[0].entry.price,107);
 assert.match(line(q),/первые входы · разница \+0,150 п\.п\./);
 assert.ok(visible(q).includes('пересчёт разницы '+label(net(1,107,104.26)-first(q).net)));
});
test('same exchange minute with conflicting observation timestamps is insufficient',async()=>{
 const p=await pair();
 await step(p,6,110.11,104.26);
 const db=read(p,review);
 db.records[0].exit.now++;
 p.data.set(review,JSON.stringify(db));
 const q=page(null,T+6*M,p.data);
 assert.doesNotMatch(visible(q),/Оба выхода .*разница/);
 assert.match(line(q),/нет общего среза/);
});
