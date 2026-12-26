'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const vm=require('node:vm'),assert=require('node:assert/strict');
const pairs={AUSDT:0,BUSDT:0,CUSDT:0};
function open(data,n,plan,limit=Infinity){
 const p=page(null,T+n*M,data),get=p.ctx.fetch;
 p.limit=limit;
 p.ctx.localStorage.setItem=(k,v)=>{
   let total=k.length+v.length;
   for(const [other,old] of data)if(other!==k)total+=old.length+other.length;
   if(total>p.limit)throw Object.assign(new Error('quota'),{name:'QuotaExceededError'});
   data.set(k,v);
 };
 p.ctx.fetch=async url=>{
   const reply=await get(url);
   const s=new URL(url).searchParams.get('symbol');
   if(!Object.hasOwn(pairs,s))return reply;
   const [scale,speed,amplitude,prime,flat]={
    AUSDT:[100,.004,.0012,7919,100.123456],BUSDT:[1000,-.0025,.0008,104729,1000.12345],CUSDT:[10,.0018,.0006,15485863,10.123456]
   }[s];
   const rows=await reply.json();
   for(const r of rows){
     const minute=(r[0]-T)/M+1,noise=((minute+5000)*prime>>>7)%1000/1000-.5;
     r[4]=plan?String(Number((scale*Math.exp(speed*minute%2+amplitude*noise)).toFixed(6))):String(flat);
     r[7]='30000.1234';
   }
   return {...reply,json:async()=>rows};
 };
 p.step=async i=>{
   p.configure(pairs,{},T+i*M);
   await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
 };
 p.ctx.Blob=class{constructor(parts){p.out=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.exported=()=>{p.els.paperFile.onclick();return JSON.parse(p.out)};
 return p;
}
const {test}=require('node:test');
const marker='enot-paper-write-v1',runs='enot-paper-runs-v1';
const usage=data=>[...data].reduce((n,[k,v])=>n+k.length+v.length,0);
const warn=p=>p.els.paperWarn.textContent;
const retry=p=>p.els.paperRetry.onclick();
const closed=p=>p.exported().log.filter(x=>x.status==='closed').length;
test('quota at a skip: explicit retry writes the entire JSON once, with no new scan',async()=>{
 const data=new Map(),p=open(data,0,false),events=new Map();
 p.ctx.addEventListener=(event,f)=>events.set(event,f);
 p.ctx.removeEventListener=(event,f)=>{if(events.get(event)===f)events.delete(event)};
 assert.equal(data.size,0);
 await p.step(0);
 const first=data.get(key);
 p.limit=usage(data);
 await p.step(1);await p.step(2);
 assert.match(warn(p),/Не хватает места/);
 assert.match(p.els.paperStorage.textContent,/в этой вкладке до/);
 assert.equal(p.els.paperRetry.hidden,false);
 assert.equal(data.get(marker),'1');
 let blocked=false;
 events.get('beforeunload')({preventDefault(){blocked=true}});
 assert.ok(blocked);
 const expected=p.exported();
 assert.equal(expected.log.length,3);
 retry(p);
 assert.equal(data.get(key),first);
 p.limit=Infinity;retry(p);
 assert.equal(events.size,0);
 assert.equal(p.els.paperRetry.hidden,true);
 assert.equal(data.get(marker),'0');
 const before=new Map(data);
 retry(p);
 const q=open(data,3,false);
 assert.deepEqual(before,data);
 assert.deepEqual(q.exported(),expected);
 assert.equal(warn(q),'');
});
test('auto retry preserves closed outcomes, fees and the original quote observations',async()=>{
 const data=new Map(),p=open(data,0,true);
 await p.step(0);
 p.limit=usage(data);
 for(let n=1;n<=10;n++)await p.step(n);
 assert.equal(closed(p),2);
 assert.match(warn(p),/Скачай JSON/);
 assert.equal(closed(open(new Map(data),11,true)),0);
 p.limit=Infinity;await p.step(11);
 const q=open(data,12,true);
 assert.deepEqual(q.exported(),p.exported());
 assert.equal(closed(q),2);
 assert.equal(warn(q),'');
 const saved=data.get('enot-paper-quotes-v1');
 for(const tab of [p,q]){
   tab.els.quoteFile.onclick();
   assert.equal(tab.out,saved);
   assert.equal(tab.els.quoteWarning.textContent,'');
 }
 assert.match(q.els.quoteSummary.textContent,/Сравнимы 2 из 2/);
});
test('reload with no run trace preserves the warning across the next saved pass',async()=>{
 const data=new Map(),p=open(data,0,false);
 await p.step(0);p.limit=usage(data);await p.step(1);
 data.delete(runs);
 const copy=new Map(data),q=open(data,2,false);
 assert.deepEqual(data,copy);
 assert.match(warn(q),/неполным/);
 assert.match(q.els.paperTotals.textContent,/Возможны пропуски/);
 assert.equal(q.els.paperRetry.hidden,true);
 await q.step(2);
 const r=open(data,3,false);
 assert.match(warn(r),/неполным/);
 assert.deepEqual(r.exported().log.map(x=>x.T),[T,T+2*M]);
 assert.equal(data.get(marker),'2');
});
test('older ledger without marker: only validated accepted scans signal a possible loss',async()=>{
 const data=new Map(),p=open(data,0,false);
 await p.step(0);const first=data.get(key);
 await p.step(1);data.delete(marker);data.set(key,first);
 const older=new Map(data),q=open(data,2,false);
 assert.match(warn(q),/неполным/);
 assert.deepEqual(data,older);
 await q.step(2);
 assert.match(warn(open(data,3,false)),/неполным/);
 const db=JSON.parse(older.get(runs));
 for(const outcome of ['ignored','pending','invalid']){
   const e=db.events.at(-1);e.outcome=outcome;if(outcome==='pending')e.ended=null;
   older.set(runs,JSON.stringify(db));
   assert.equal(warn(open(older,2,false)),'');
 }
});
test('two unsaved tails cannot clear each other’s warning on retry',async()=>{
 const data=new Map(),p=open(data,0,false);
 await p.step(0);
 const q=open(data,1,false);
 p.limit=q.limit=usage(data);
 await p.step(1);await q.step(2);
 assert.equal(data.get(marker),'2');
 p.limit=Infinity;retry(p);
 assert.match(warn(p),/неполным/);
 assert.match(warn(open(data,3,false)),/неполным/);
 assert.deepEqual(JSON.parse(data.get(key)),p.exported());
});
test('a conflicting tab blocks retry even if the old bytes later return',async()=>{
 const data=new Map(),p=open(data,0,false);
 await p.step(0);const first=data.get(key);
 p.limit=usage(data);await p.step(1);p.limit=Infinity;
 const other=open(data,2,false);
 await other.step(2);
 const copy=new Map(data);retry(p);
 assert.match(warn(p),/Другая вкладка/);
 assert.deepEqual(data,copy);
 assert.equal(p.els.paperRetry.hidden,true);
 data.set(key,first);retry(p);await p.step(3);
 assert.equal(data.get(key),first);
 assert.deepEqual(p.exported().log.map(x=>x.T),[T,T+M,T+3*M]);
});
test('no writable key: warn before close, offer the first record and retry when space returns',async()=>{
 const data=new Map(),p=open(data,0,false,0);
 await p.step(0);
 assert.equal(data.size,0);
 assert.match(warn(p),/может исчезнуть/);
 assert.equal(p.exported().log.length,1);
 p.limit=Infinity;retry(p);
 assert.equal(warn(p),'');
 assert.deepEqual(open(data,1,false).exported(),p.exported());
});
test('unknown marker is untouched, damaged or inaccessible main ledger cannot be replaced',async()=>{
 const data=new Map([[marker,'future']]),p=open(data,0,false);
 await p.step(0);
 assert.match(warn(p),/Отметка/);
 assert.equal(data.get(marker),'future');
 data.set(key,'broken');
 const q=open(data,1,false);
 await q.step(1);retry(q);
 assert.match(warn(q),/прочесть/);
 assert.equal(data.get(key),'broken');
 assert.equal(data.get(marker),'future');
 assert.equal(q.els.paperRetry.hidden,true);
});

// Optional full budget replay: PAPER_LONG=1 node --test storage.test.js
if(process.env.PAPER_LONG==='1')for(const plan of [false,true]){
 test('240000 UTF-16 code units, plan='+plan,async()=>{
   const data=new Map(),p=open(data,0,plan,240000),fail=plan?621:1141;
   for(let i=0;i<fail;i++)await p.step(i);
   assert.equal(warn(p),'');
   const first=data.get(key);
   for(let i=fail;i<=fail+60;i++)await p.step(i);
   assert.equal(data.get(key),first);
   const restart=open(new Map(data),fail+61,plan);
   assert.match(warn(restart),/неполным/);
   assert.equal(plan?closed(restart):restart.exported().log.length,plan?124:1141);
   p.limit=Infinity;await p.step(fail+61);
   const q=open(data,fail+62,plan);
   assert.equal(warn(q),'');
   assert.equal(plan?closed(q):q.exported().log.length,plan?136:1203);
   assert.deepEqual(q.exported(),p.exported());
 });
}
