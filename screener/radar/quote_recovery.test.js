'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const quote='enot-paper-quotes-v1',timeline=[0,2,5,6,8,11];
const open=(data=new Map(),n=0)=>page(null,T+n*M,data,{bundle:true});
const restart=(p,n=11)=>open(new Map(p.data),n);
const summary=p=>p.els.quoteSummary.textContent;
const warning=p=>p.els.quoteWarning.textContent;
const records=p=>JSON.parse(p.data.get(quote)).records;
function file(p,id){
 let data;
 p.ctx.Blob=class{constructor(parts){data=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return data;
}

const exportQuotes=p=>file(p,'quoteFile');
async function scan(p,n,missing=false){
 const pairs={AUSDT:n===0 ? .6 : 0,BUSDT:n===6?-.55:0};
 await p.scan(pairs,{closes:n===2||n===5?{2:109,5:109.5}:n===8||n===11?{8:92,11:91}:{},noQuote:missing?'AUSDT':undefined},T+n*M);
}
function setup(failAt=-1){
 const p=open(),write=p.ctx.localStorage.setItem;
 let minute,failed=false;
 const writes=[];
 p.ctx.localStorage.setItem=(k,v)=>{
   if(k===quote){
     writes.push(minute);
     if(minute===failAt&&!failed){failed=true;throw Error('simulated temporary failure')}
   }
   write(k,v);
 };
 return {p,writes,async step(n,missing){minute=n;await scan(p,n,missing)}};
}

async function finish(fault=-1,missing=false){
 const trial=setup(fault);
 for(const n of timeline)await trial.step(n,missing&&n===2);
 return trial;
}
for(const minute of timeline)test('single rejected quote write at +'+minute+' recovers the exact original observations',async()=>{
 const {p:control}=await finish(),{p,step,writes}=setup(minute);
 for(const n of timeline){
   await step(n);
   if(n===minute){
     assert.match(warning(p),/только в этой вкладке/);
     assert.equal(p.els.quoteRetry.hidden,false);
   }
 }
 assert.equal(p.data.get(key),control.data.get(key));
 if(minute===11){
   assert.match(summary(restart(p)),/1 из 2/);
   await step(12); // No new plan or quote observation.
   assert.equal(writes.at(-1),12);
 }
 assert.equal(p.data.get(quote),control.data.get(quote));
 assert.equal(p.els.quoteRetry.hidden,true);
 assert.equal(warning(p),'');
 const q=restart(p,12);
 assert.equal(exportQuotes(q),exportQuotes(control));
 assert.match(summary(q),/2 из 2/);
 assert.equal(q.els.quoteMeans.textContent,control.els.quoteMeans.textContent);
});
test('last leg can be retried locally, without another scan, network or change to the ledger',async()=>{
 const {p,writes,step}=setup(11),events=new Set();
 p.ctx.addEventListener=(k,fn)=>{if(k==='beforeunload')events.add(fn)};
 p.ctx.removeEventListener=(k,fn)=>{if(k==='beforeunload')events.delete(fn)};
 for(const n of timeline)await step(n);
 assert.equal(events.size,1);
 const before=new Map(p.data),out=exportQuotes(p),count=writes.length;
 let network=0;
 p.ctx.fetch=async()=>{network++;throw Error('unexpected request')};
 p.els.quoteRetry.onclick();
 p.els.quoteRetry.onclick();
 assert.equal(network,0);
 assert.equal(events.size,0);
 assert.equal(writes.length,count+1);
 before.set(quote,out);
 assert.deepEqual(p.data,before);
 assert.equal(exportQuotes(restart(p)),out);
 assert.equal(warning(p),'');
});
test('missing market data stays missing, reload before retry never backfills the lost leg',async()=>{
 const {p}=await finish(2,true);
 assert.equal(records(p)[0].entry.state,'missing');
 assert.match(summary(restart(p)),/нет котировки 1/);
 const f=setup(2);
 await f.step(0);await f.step(2);
 const q=restart(f.p,2);
 for(const n of [5,6,8,11])await scan(q,n);
 assert.equal(records(q)[0].entry,null);
 assert.equal(records(q)[0].exit.state,'observed');
 assert.match(summary(restart(q)),/1 из 2 закрытых.*без записи 1/);
});
for(const target of [key,quote])test('a concurrent change blocks manual retry even if old bytes return: '+target,async()=>{
 const {p,writes}=await finish(11),old=p.data.get(target),size=writes.length;
 const live=exportQuotes(p);
 p.data.set(target,old+' ');
 p.els.quoteRetry.onclick();
 assert.equal(p.data.get(target),old+' ');
 assert.match(warning(p),/заблокирован/);
 assert.equal(p.els.quoteRetry.hidden,true);
 p.data.set(target,old);
 p.els.quoteRetry.onclick();
 await scan(p,12);
 assert.equal(writes.length,size);
 assert.equal(exportQuotes(p),live);
 assert.equal(p.data.get(quote)===live,false);
});
test('manual retry of the main ledger releases pending quote data only after success',async()=>{
 const {p,step,writes}=setup();
 await step(0);
 const save=p.ctx.localStorage.setItem;
 p.ctx.localStorage.setItem=(k,v)=>{if(k===key)throw Error('quota');save(k,v)};
 await step(2);
 assert.equal(records(p)[0].entry,null);
 assert.equal(p.els.quoteRetry.hidden,true);
 p.els.quoteRetry.onclick();p.els.paperRetry.onclick();
 assert.deepEqual(writes,[0]);
 p.ctx.localStorage.setItem=save;
 p.els.paperRetry.onclick();
 assert.deepEqual(writes,[0,2]);
 assert.equal(records(p)[0].entry.book.time,T+2*M+2622);
 assert.equal(warning(p),'');
 assert.equal(exportQuotes(restart(p,2)),exportQuotes(p));
});
test('failed readback, silent no-op and persistent quota never cause a false success',async()=>{
 const {p,step}=setup();
 await step(0);
 const save=p.ctx.localStorage.setItem,read=p.ctx.localStorage.getItem;
 p.ctx.localStorage.setItem=(k,v)=>{if(k!==quote)save(k,v)};
 await step(2);
 assert.match(warning(p),/вкладке/);
 p.ctx.localStorage.setItem=()=>{throw Error('full')};
 p.els.quoteRetry.onclick();
 assert.equal(records(p)[0].entry,null);
 assert.match(warning(p),/вкладке/);
 let written=false;
 p.ctx.localStorage.setItem=(k,v)=>{save(k,v);written=true};
 p.ctx.localStorage.getItem=k=>{if(k===quote&&written)throw Error('readback');return read(k)};
 p.els.quoteRetry.onclick();
 assert.match(warning(p),/вкладке/);
 p.ctx.localStorage.getItem=read;
 p.els.quoteRetry.onclick();
 assert.equal(warning(p),'');
 assert.equal(p.data.get(quote),exportQuotes(p));
});
test('damaged data remains isolated with no retry action',async()=>{
 const p=open(new Map([[quote,'broken']]));
 for(const n of timeline)await scan(p,n);
 assert.equal(p.els.quoteRetry.hidden,true);
 p.els.quoteRetry.onclick();
 assert.match(warning(p),/не прошли/);
 assert.equal(p.data.get(quote),'broken');
 assert.equal(JSON.parse(exportQuotes(p)).records.length,2);
});
