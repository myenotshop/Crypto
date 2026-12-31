'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const alt='enot-paper-alternative-v1',audit='enot-paper-alt-review-v1';
const record=(p,k=alt)=>JSON.parse(p.data.get(k)).records[0];
const delta=(s,e,z)=>100*s*(z-e)/e-.07*(1+z/e)-(100*.5/110.8-.07*(1+111.3/110.8));
async function tick(p,d,s=1,edit='',mode='rest'){
 const entry=100+s*(edit==='entry'?7.7:7),exit=100+s*(edit==='exit'?7.3:8);
 const fetch=p.ctx.fetch;
 p.ctx.fetch=async addr=>{
   const resp=await fetch(addr),url=new URL(addr);
   if(!url.pathname.endsWith('klines'))return resp;
   const a=await resp.json(),second=url.searchParams.get('symbol')==='BUSDT';
   for(const bar of a){
     const i=(bar[6]+1-T)/M;
     if(i===2)bar[4]=String(second?entry:110.8);
     if(i===5)bar[4]=String(second?exit:111.3);
   }
   return {...resp,json:async()=>a};
 };
 try{
   return await p.scan(d?{AUSDT:0,BUSDT:mode==='rest'?0:mode}:{AUSDT:.7,BUSDT:.3*s},{},T+d*M);
 }finally{p.ctx.fetch=fetch}
}
async function pair(s=1,early=''){
 const p=page();
 for(const d of [0,2,5])await tick(p,d,s,d===5?early:'');
 const x=record(p);
 assert.equal(x.symbol,'BUSDT');assert.equal(x.side,s);
 assert.equal(x.entry.price,100+s*7);assert.equal(x.exit.price,100+s*8);
 assert.equal(JSON.parse(p.data.get(key)).log[0].status,'closed');
 return p;
}
const reload=(p,d)=>page(null,T+d*M,new Map(p.data));

const visible=p=>p.els.altRecent.textContent;
const summary=p=>p.els.altSummary.textContent;
const fmt=x=>x.toFixed(3).replace('.',',')+' п.п.';
for(const s of [1,-1])test('revised alternative flips relative net without changing first prices, side '+s,async()=>{
 for(const change of ['entry','exit']){
   const p=await pair(s),first=p.data.get(alt),control=reload(p,6);
   await tick(control,6,s);
   await tick(p,6,s,change);
   const q=reload(p,6);
   assert.equal(visible(q),visible(p));
   assert.equal(p.data.get(key),control.data.get(key));
   assert.equal(q.data.get(alt),first);
   const a=record(q,audit);
   assert.equal(a[change].T,T+6*M);
   assert.deepEqual(a[change].first,record(q)[change]);
   const revised=delta(s,a.entry.price,a.exit.price);
   assert.ok(revised<0);
   assert.ok(visible(q).includes('пересчёт разницы '+fmt(revised)));
   assert.match(visible(q),/знак разницы изменился/);
   assert.match(summary(q),/с расхождением у второго 1/);
   assert.ok(summary(q).endsWith(fmt(delta(s,100+s*7,100+s*8))));
   assert.match(visible(control),/вход совпал.*выход совпал/);
   await tick(q,7,s);
   assert.deepEqual(record(q,audit),a);
 }
});
test('entry review before exit and a later return to the original price',async()=>{
 const p=page();
 await tick(p,0);await tick(p,2);
 assert.equal(p.data.has(audit),false);
 await tick(p,3,1,'entry');
 const q=reload(p,3);
 assert.match(visible(q),/107 → 107.7/);
 await tick(q,5);
 const r=reload(q,5);
 assert.equal(record(r,audit).entry.T,T+3*M);
 assert.equal(record(r,audit).exit,null);
 assert.match(visible(r),/выход не сверен.*знак разницы изменился/);
});
test('missing, short or streamed copies are not independent observations',async()=>{
 for(const mode of ['short','error','stream']){
   const p=await pair();
   if(mode==='stream'){
     vm.runInContext("feed.read=(s,t,a)=>s==='BUSDT'?MinuteFeed.append(a,{t:t-60000,T:t-1,x:true,i:'1m',c:'100',q:'30000'},t):null",p.ctx);
   }
   await tick(p,6,1,'exit',mode==='stream'?'rest':mode);
   if(mode==='stream')assert.ok(!p.requested.includes('BUSDT'));
   assert.equal(record(p,audit).exit,null);
   const q=reload(p,6);
   assert.match(visible(q),/выход не сверен/);
   await tick(q,7,1,'exit');
   assert.equal(record(q,audit).exit.T,T+7*M);
   assert.match(visible(q),/знак разницы изменился/);
 }
});
test('the windows expire independently, with no synthetic checks on legacy data',async()=>{
 const p=await pair();
 p.data.delete(audit);
 for(const d of [96,97,99,100]){
   const q=reload(p,d);
   await tick(q,d,1,'exit');
   const r=reload(q,d);
   if(d===100){
     assert.equal(r.data.has(audit),false);
     assert.match(visible(r),/выход не сверен, окно истекло/);
   }else{
     assert.equal(!!record(r,audit).entry,d===96);
     assert.equal(record(r,audit).exit.price,107.3);
   }
 }
});
test('invalid reviews are isolated from the original comparisons',async()=>{
 const p=await pair();await tick(p,6,1,'exit');
 for(const change of [d=>d.training_eligible=true,d=>d.records.push(d.records[0]),
   (d,r)=>r.symbol='ZUSDT',(d,r)=>r.side=-1,(d,r)=>r.now++,(d,r)=>r.leader='ZUSDT',
   (d,r)=>r.entry.first.price++,(d,r)=>r.exit.T=T+5*M,(d,r)=>r.exit.now++,
   (d,r)=>r.exit.price=0,(d,r)=>r.exit.T+=M,(d,r)=>r.entry.first.source='stream']){
   const d=JSON.parse(p.data.get(audit));change(d,d.records[0]);
   const data=new Map(p.data),bad=JSON.stringify(d);data.set(audit,bad);
   const q=page(null,T+6*M,data);
   assert.match(q.els.altReviewWarning.textContent,/Не удалось/);
   assert.match(summary(q),/средняя разница \+0,483/);
   assert.doesNotMatch(visible(q),/пересчёт/);
   await tick(q,7);
   assert.equal(data.get(audit),bad);
   assert.equal(data.get(alt),p.data.get(alt));
 }
});
test('independent export, concurrent changes and storage failure',async()=>{
 for(const mode of ['concurrent','quota']){
   const p=await pair(),write=p.ctx.localStorage.setItem;
   if(mode==='concurrent')p.data.set(audit,'other');
   else p.ctx.localStorage.setItem=(k,v)=>{if(k===audit)throw Error('quota');write(k,v)};
   const before=p.data.get(audit);
   await tick(p,6,1,'exit');
   assert.equal(p.data.get(audit),before);
   assert.equal(JSON.parse(p.data.get(key)).last,T+6*M);
   assert.match(p.els.altReviewWarning.textContent,/только в этой вкладке/);
   let raw;
   p.ctx.Blob=class{constructor(parts){raw=parts.join('')}};
   p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
   p.ctx.document.createElement=()=>({click(){}});
   p.els.altReviewFile.onclick();
   const d=JSON.parse(raw);
   assert.equal(d.training_eligible,false);
   assert.equal(d.records[0].exit.price,107.3);
 }
});
