'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const vm=require('node:vm'),assert=require('node:assert/strict'),{test}=require('node:test');
const kinds=['move','cash','swing','wide','flatWide','swingWide','cashWide','cashSwingWide','pass'];
const symbol=i=>String.fromCharCode(65+i)+'USDT';
function profile(k){
 const wide=k.toLowerCase().includes('wide'),poor=k.startsWith('cash');
 const flat=k==='move'||k==='flatWide',swing=k.toLowerCase().includes('swing');
 const c=Array.from({length:95},(_,i)=>{
   const t=Math.max(0,i-79);
   return flat?100:swing?(t%3===1?101.6:100):100+.6*t;
 });
 return {T,c,v:Array(95).fill(poor?5000:30000),
   book:{time:T+2600,bidPrice:wide?'99.9':'99.99',askPrice:wide?'100.1':'100.01'}};
}
function scanCase(names,p=page(),at=T){
 const base=p.ctx.fetch,byName=new Map(names.map((k,i)=>[symbol(i),profile(k)]));
 p.ctx.fetch=async url=>{
   const u=new URL(url),response=await base(url),list=await response.json();
   if(u.pathname.endsWith('bookTicker')){
     for(const q of list){
       const {bidPrice,askPrice}=byName.get(q.symbol).book;
       Object.assign(q,{bidPrice,askPrice});
     }
   }
   const sample=byName.get(u.searchParams.get('symbol'));
   if(sample&&u.pathname.endsWith('klines'))list.forEach((row,i)=>{
     row[4]=String(sample.c[i]);row[7]=String(sample.v[i]);
   });
   return {...response,json:async()=>list};
 };
 return p.scan(Object.fromEntries(names.map((_,i)=>[symbol(i),0])),{},at)
   .then(row=>({p,row})).finally(()=>{p.ctx.fetch=base});
}

const extra='enot-paper-exclusions-v1';
const records=p=>JSON.parse(p.data.get(extra)).records;
const show=p=>p.els.exclusionRecent.textContent;
const resume=(p,t=T)=>page(null,t,new Map(p.data));
test('same skip ledger, four different reasons restored independently',async()=>{
 const ledger=new Set(),notes=new Set();
 for(const name of kinds.slice(0,-1)){
   const {p,row}=await scanCase([name]);
   assert.equal(row.status,'skip');
   assert.ok(!('counts' in row));
   ledger.add(p.data.get(key));
   const restored=resume(p);
   assert.equal(show(p),show(restored));
   notes.add(show(restored));
   const legacy=page(p.data.get(key));
   assert.match(show(legacy),/причины не записаны/);
   assert.equal(legacy.data.has(extra),false);
 }
 assert.equal(ledger.size,1);
 assert.equal(notes.size,4);
});

test('first failed check counts once in a mixed pool with a winner',async()=>{
 const {p,row}=await scanCase(kinds);
 assert.equal(row.symbol,'IUSDT');
 const d=JSON.parse(p.data.get(extra));
 assert.equal(d.training_eligible,false);
 assert.deepEqual(d.records[0].counts,{conflict:0,turnover:3,motion:2,direction:2,quote:0,spread:1});
 assert.match(show(p),/исключено 8 из 9/);
 const saved=p.data.get(extra);
 await p.scan({IUSDT:0},{},T+2*M);
 assert.equal(p.data.get(extra),saved);
 assert.equal(show(resume(p,T+2*M)),show(p));
 await p.scan({IUSDT:0},{},T+5*M);
 assert.equal(records(p).length,2);
 assert.equal(show(resume(p,T+5*M)),show(p));
});

test('missing and disputed quotes do not include broken series or stale scans',async()=>{
 const p=page(),base=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const r=await base(url);
   if(!url.endsWith('bookTicker'))return r;
   const list=await r.json();
   list.push({...list[0],askPrice:'101'});
   return {...r,json:async()=>list};
 };
 const row=await p.scan({AUSDT:0,BUSDT:.4,CUSDT:'short',DUSDT:'error'},{noQuote:'BUSDT'});
 assert.equal(row.checked,2);
 assert.deepEqual(records(p)[0].counts,{conflict:1,turnover:0,motion:0,direction:0,quote:1,spread:0});
 const saved=p.data.get(extra);
 await p.scan({AUSDT:0},{late:61000},T+M);
 assert.equal(p.data.get(extra),saved);
 assert.equal(show(resume(p,T+2*M)),show(p));
});

test('aggregate bounds, binding, exact schema and read-only failure',async()=>{
 const {p}=await scanCase(['wide']);
 for(const breakIt of [d=>d.training_eligible=true,d=>d.rule='',d=>d.records.push(d.records[0]),
   (d,r)=>r.now++,(d,r)=>r.symbol='ZUSDT',(d,r)=>r.checked++,(d,r)=>r.eligible++,
   (d,r,c)=>c.spread=0,(d,r,c)=>c.motion=-1,(d,r,c)=>c.more=0,
   (d,r,c)=>{c.spread=0;c.quote=1},(d,r,c)=>{c.spread=0;c.conflict=1},
   (d,r,c)=>{c.motion=.5;c.spread=.5}]){
   const data=new Map(p.data),d=JSON.parse(data.get(extra)),r=d.records[0];
   breakIt(d,r,r.counts);
   const raw=JSON.stringify(d);
   data.set(extra,raw);
   const restored=page(null,T,data);
   assert.match(show(restored),/причины не записаны/);
   assert.match(restored.els.exclusionWarning.textContent,/не прошла/);
   await restored.scan({AUSDT:.4},{},T+M);
   assert.equal(data.get(extra),raw);
   assert.equal(JSON.parse(data.get(key)).log.length,2);
 }
});

test('storage failure does not acquire priority over the ledger or another tab',async()=>{
 for(const fail of [extra,key]){
   const p=page(),write=p.ctx.localStorage.setItem;
   p.ctx.localStorage.setItem=(k,v)=>{if(k===fail)throw Error('quota');write(k,v)};
   p.configure({AUSDT:0});
   await vm.runInContext('scan(new AbortController().signal)',p.ctx);
   assert.equal(p.data.has(extra),false);
   assert.equal(Boolean(p.data.get(key)),fail!==key);
   assert.match(p.els.exclusionWarning.textContent,/только в этой вкладке/);
   p.ctx.localStorage.setItem=write;
   if(fail===key)p.els.paperRetry.onclick();
   else await p.scan({AUSDT:0},{},T+M);
   assert.equal(records(p)[0].T,T);
   assert.equal(show(p),show(resume(p,T+M)));
   p.data.set(extra,'changed');
   await p.scan({AUSDT:0},{},T+2*M);
   assert.equal(p.data.get(extra),'changed');
   assert.match(p.els.exclusionWarning.textContent,/другой вкладке/);
 }
});

test('rolling window leaves the full ledger and a separate export',async()=>{
 const p=page();
 for(let i=0;i<=128;i++)await p.scan({AUSDT:0},{},T+i*M);
 assert.equal(records(p).length,128);
 assert.equal(records(p)[0].T,T+M);
 assert.equal(JSON.parse(p.data.get(key)).log.length,129);
 const re=resume(p,T+128*M);
 assert.equal(show(re),show(p));
 assert.equal(show(re).split('\n').length,5);
 let payload;
 re.ctx.Blob=class{constructor(parts){payload=parts.join('')}};
 re.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 re.ctx.document.createElement=()=>({click(){}});
 re.els.exclusionFile.onclick();
 assert.equal(payload,p.data.get(extra));
});

test('motion subtypes and exact decimal spread use the actual decision path',()=>{
 const {Radar,Paper}=vm.runInContext('({Radar,Paper})',page().ctx);
 const res=[],books=new Map();
 for(const [i,reason] of ['isolated','cooled','quiet','short_history','',''].entries()){
   const s=symbol(i),a=profile('pass');
   a.c=a.c.map((v,j)=>{
     const t=Math.max(0,j-79);
     if(!i)return 100;
     if(i===1)return 100+Math.min(t,10)*.4+Math.max(0,t-10)*.04*(t%2);
     if(i===2)return 100+.4*(t%2);
     if(i===3)return 100+.07*t;
     return v;
   });
   assert.equal(Radar.movement(a).reason,reason);
   books.set(s,i===4?{time:T,bidPrice:'3.999',askPrice:'4.001'}:
     {time:T,bidPrice:'39.99',askPrice:'40.010000000000000001'});
   res.push([s,a]);
 }
 let proof;
 const snap={T,now:T+2600,res,books};
 const state=Paper.step(Paper.fresh(),snap,false,null,null,x=>{proof=x});
 assert.equal(state.log[0].symbol,'EUSDT');
 assert.equal(state.log[0].eligible,1);
 assert.equal(proof.counts.motion,4);
 assert.equal(proof.counts.spread,1);
 for(const [prev,historical] of [[state,false],[Paper.fresh(),true]])
   Paper.step(prev,snap,historical,null,null,()=>assert.fail('unexpected diagnosis'));
});
