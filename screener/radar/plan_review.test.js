'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const original='enot-paper-plan-closes-v1',review='enot-paper-plan-review-v1';
const get=(p,k)=>JSON.parse(p.data.get(k));
const reopen=(p,n=1)=>page(null,T+n*M,new Map(p.data),{bundle:true});
async function pass(p,n,change={},single=false,opts={}){
 const base=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const result=await base(url),s=new URL(url).searchParams.get('symbol');
   if(!['AUSDT','BUSDT'].includes(s))return result;
   const series=await result.json(),step=s==='AUSDT'?(single ? .1 : .2):(single?0:.199);
   for(const bar of series){
     const age=(T-1-bar[6])/M;
     if(age===0&&Object.hasOwn(change,s))bar[4]=change[s];
     else bar[4]=(age<0?100.05:100-step*Math.min(age,15)).toFixed(3);
   }
   return {...result,json:async()=>series};
 };
 try{return await p.scan({AUSDT:0,BUSDT:0,...opts.pairs},{budget:opts.budget},T+n*M)}
 finally{p.ctx.fetch=base}
}
const fresh=()=>page(null,T,new Map(),{bundle:true});
const cases=[[{AUSDT:'99.950'},false,'BUSDT'],[{BUSDT:'100.050'},false,'BUSDT'],[{AUSDT:'99.970'},true,undefined]];
function file(p,id){
 let data;
 p.ctx.Blob=class{constructor(parts){data=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return data;
}

const text=p=>p.els.planReviewRecent.textContent;
const data=p=>get(p,review).records[0];
for(const [fix,single,winner] of cases)test('a revised T only changes evidence: '+JSON.stringify(fix),async()=>{
 const first=await pass(fresh(),0,fix,single);
 assert.equal(first.symbol,winner);
 if(!winner)assert.equal(first.status,'skip');
 const p=fresh(),row=await pass(p,0,{},single);
 assert.equal(row.symbol,'AUSDT');
 assert.match(text(p),/ожидается/);
 const a=reopen(p,0),b=reopen(p,0);
 await pass(a,1,fix,single);
 await pass(b,1,{},single);
 assert.deepEqual(a.requested,b.requested);
 assert.deepEqual([...a.data].filter(([k,v])=>b.data.get(k)!==v).map(x=>x[0]),[review]);
 const q=reopen(a),ctl=reopen(b),symbol=Object.keys(fix)[0];
 assert.deepEqual(get(q,key).log,[row]);
 assert.equal(q.data.get(original),p.data.get(original));
 assert.equal(file(q,'planReviewFile'),q.data.get(review));
 assert.equal(get(q,review).training_eligible,false);
 assert.equal(text(q),text(a));
 assert.match(text(q),/расхождение/);
 assert.match(text(ctl),/совпало/);
 const record=data(q);
 assert.equal(record.at,T+M);
 assert.equal(record.now,row.now);
 assert.deepEqual(record.top.find(x=>x.symbol===symbol),{symbol,original:'100.000',source:'rest',price:fix[symbol]});
 for(const n of [2,5])await pass(q,n,{[symbol]:'101'},single);
 assert.deepEqual(data(reopen(q,5)),record);
 assert.equal(get(q,key).log[0].status,'closed');
});
test('stream carry, HTTP failure, incomplete array, no slot and skipped minute never claim a match',async()=>{
 for(const kind of ['stream','short','error','budget','jump']){
   const p=fresh();await pass(p,0);
   if(kind==='stream')require('node:vm').runInContext("feed.read=(s,t,a)=>s==='BUSDT'?MinuteFeed.append(a,{t:t-60000,T:t-1,x:true,i:'1m',c:'100.05',q:'30000'},t):null",p.ctx);
   if(kind==='jump'){
     await pass(p,2,{BUSDT:'102'});
     assert.equal(p.data.has(review),false);
     assert.match(text(reopen(p,2)),/нет записи/);
     continue;
   }
   const opts=kind==='budget'?{budget:25}:kind==='stream'?{}:{pairs:{BUSDT:kind}};
   await pass(p,1,{},false,opts);
   const q=reopen(p),[a,b]=data(q).top;
   assert.equal(a.source,'rest');
   assert.equal(b.source,kind==='stream'?'stream':'missing');
   assert.equal(b.price,null);
   assert.match(text(q),kind==='stream'?/поток без сверки/:/нет пригодного ряда/);
   assert.equal(p.requested.includes('BUSDT'),['short','error'].includes(kind));
 }
});
test('compare preserved decimals without Number collapse or formatting noise',async()=>{
 const p=fresh();await pass(p,0);
 await pass(p,1,{AUSDT:'100.0000000000000000001',BUSDT:'0100.00'});
 assert.match(text(reopen(p)),/AUSDT расхождение 100.000 → 100.0000000000000000001 · BUSDT совпало/);
});
test('untrusted review cannot replace the ledger or the original observations',async()=>{
 const p=fresh();await pass(p,0);await pass(p,1);
 for(const change of [x=>x.at+=M,x=>x.seen=x.at-1,x=>x.now++,x=>x.top.reverse(),
   x=>x.top[0].price='NaN',x=>x.top[0].original='250',x=>x.top[1].source='stream',
   x=>x.top[1].extra=true,x=>x.top.pop()]){
   const db=get(p,review);
   change(db.records[0]);
   const bad=JSON.stringify(db),q=page(null,T+M,new Map(p.data).set(review,bad));
   assert.match(q.els.planReviewWarning.textContent,/связать/);
   assert.equal(q.els.planReviewFile.disabled,true);
   assert.match(text(q),/нет записи/);
   assert.equal(q.data.get(key),p.data.get(key));
   assert.equal(q.data.get(original),p.data.get(original));
   await pass(q,2);
   assert.equal(q.data.get(review),bad);
 }
});
test('quota and external edits leave live evidence exportable and never overwrite stored evidence',async()=>{
 for(const mode of ['quota','other']){
   const p=fresh();await pass(p,0);
   const set=p.ctx.localStorage.setItem;
   if(mode==='quota')p.ctx.localStorage.setItem=(k,v)=>{if(k===review)throw Error('full');set(k,v)};
   else p.data.set(review,'external');
   await pass(p,1,{AUSDT:'99.950'});
   assert.match(p.els.planReviewWarning.textContent,/не сохранены/);
   assert.match(text(p),/расхождение/);
   assert.equal(JSON.parse(file(p,'planReviewFile')).records[0].top[0].price,'99.950');
   assert.equal(p.data.get(review),mode==='quota'?undefined:'external');
   assert.equal(get(p,key).last,T+M);
   assert.match(text(reopen(p)),/нет записи/);
 }
});
test('128 plan bound follows original snapshots even when some T+1 passes are absent',async()=>{
 const p=page(null,T,new Map());
 for(let i=0;i<130;i++){
   const row=await p.scan({AUSDT:.4,BUSDT:.2},{},T+5*i*M);
   assert.equal(row.status,'planned');
   if(i!==3)await p.scan({AUSDT:.4,BUSDT:.2},{},T+(5*i+1)*M);
 }
 const q=reopen(p,646),records=get(q,review).records;
 assert.equal(records.length,127);
 assert.equal(records[0].T,T+10*M);
 assert.equal(records.at(-1).T,T+645*M);
 assert.equal(q.els.planReviewWarning.textContent,'');
 assert.equal(text(q).split('\n').length,5);
});
