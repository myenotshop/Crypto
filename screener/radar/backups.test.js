'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const assert=require('node:assert/strict'),vm=require('node:vm');
function launch(data=new Map()){
 const p=page(null,T+200*M,data);
 p.ctx.Blob=class{constructor(items){p.out=items.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:copy'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.snapshot=()=>{
   p.els.paperFile.onclick();
   const db=JSON.parse(p.out);
   assert.ok(vm.runInContext('validPaperHistory',p.ctx)(db,T+200*M));
   return db;
 };
 p.tick=async(n,pairs={AUSDT:0},closes={2:100.3,5:102})=>{
   await p.scan(pairs,{closes},T+n*M);
   return p.snapshot();
 };
 return p;
}
async function samples(){
 const p=launch();
 const plan=await p.tick(0,{AUSDT:.14}),same=p.snapshot(),copy=new Map(p.data);
 const wait=await p.tick(1),entry=await p.tick(2),confirmed=await p.tick(3);
 const close=await p.tick(5),review=await p.tick(6),later=await p.tick(7);
 const mismatch=await p.tick(8,{AUSDT:0},{5:91}),frozen=await p.tick(9);
 const r=launch(new Map(copy)),other=await r.tick(2);
 const otherPrice=launch(new Map(copy));
 await otherPrice.tick(2,{AUSDT:0},{2:102});await otherPrice.tick(5);
 const different=await otherPrice.tick(6);
 const q=launch(new Map(copy));await q.tick(2);await q.tick(5);
 for(const i of [8,9,10])await q.tick(i);
 const skipped=q.snapshot();
 const gap=await launch(new Map(copy)).tick(98);
 return {plan,same,wait,entry,confirmed,close,review,later,mismatch,frozen,other,different,skipped,gap};
}
const {test}=require('node:test');
const {comparePaperCopies:check}=vm.runInContext('({comparePaperCopies})',launch().ctx);
const source=samples();
test('all genuine pairs across plan, entry, close and reviews are compatible in both orders',async()=>{
 const x=await source;
 const order=['plan','wait','entry','confirmed','close','review','later','mismatch','frozen'].map(k=>x[k]);
 for(const [i,a] of order.entries()){
   assert.equal(check(a,JSON.parse(JSON.stringify(a))).kind,'equal');
   for(const b of order.slice(i+1)){
     assert.equal(check(a,b).kind,'compatible');
     assert.equal(check(a,b).lead,'B');
     assert.equal(check(b,a).lead,'A');
   }
 }
 assert.deepEqual(x.plan,x.same);
 assert.deepEqual(x.entry,x.other); // The intervening wait is not recorded.
 assert.equal(check(x.plan,x.gap).kind,'compatible');
 assert.equal(check(x.entry,x.gap).kind,'different');
});
test('longer branch loses a decision, first entry changes, later audit overwrites a conflict',async()=>{
 const x=await source;
 assert.ok(x.skipped.last>x.review.last&&x.skipped.log.length>x.review.log.length);
 assert.equal(check(x.review,x.skipped).index,2);
 assert.equal(check(x.skipped,x.review).index,2);
 assert.equal(check(x.entry,x.different).kind,'different');
 assert.equal(check(x.mismatch,x.frozen).kind,'compatible');
 const p=launch();
 await p.tick(0,{AUSDT:.14});await p.tick(1);await p.tick(2);await p.tick(3);
 for(let i=5;i<=8;i++)await p.tick(i);
 const normal=await p.tick(9);
 assert.equal(check(x.mismatch,normal).index,0);
 const changed=await launch().tick(0,{BUSDT:.15});
 assert.equal(check(x.plan,changed).index,0);
});
test('new evidence at or before the cutoff is not an extension',async()=>{
 const x=await source;
 const p=launch();await p.tick(0,{AUSDT:.14});
 const missing=await p.tick(2,{BUSDT:0});
 assert.equal(missing.log[0].status,'planned');
 assert.equal(check(missing,x.confirmed).kind,'different');
 const legacy=structuredClone(x.confirmed);delete legacy.log[0].entryAudit;
 assert.equal(check(missing,legacy).kind,'unknown');
 const q=launch();await q.tick(0,{AUSDT:.14});await q.tick(2);
 const noReview=await q.tick(3,{BUSDT:0});
 const oldReview=await pFrom(x.confirmed).tick(4,{BUSDT:0});
 assert.equal(check(noReview,oldReview).kind,'different');
 const lost=await pFrom(x.close).tick(6,{BUSDT:0});
 const later=await pFrom(x.review).tick(7,{BUSDT:0});
 assert.equal(check(lost,later).kind,'different');
});
function pFrom(d){return launch(new Map([[key,JSON.stringify(d)]]))}
test('legacy audit additions preserve unknown origin, frozen observations cannot change',async()=>{
 const x=await source;
 const legacy=structuredClone(x.entry);delete legacy.costRule;delete legacy.log[0].entryAudit;
 const reviewed=await pFrom(legacy).tick(3);
 assert.equal(reviewed.log[0].entryAudit.first,null);
 assert.equal(check(legacy,reviewed).kind,'compatible');
 assert.equal(check(legacy,x.confirmed).kind,'different');
 const closed=structuredClone(x.close);delete closed.costRule;delete closed.log[0].exitAudit;
 const updated=await pFrom(closed).tick(6);
 assert.equal(updated.log[0].exitAudit.source,null);
 assert.equal(check(closed,updated).kind,'compatible');
 assert.equal(check(closed,x.review).kind,'different');
 const disputed=await pFrom(x.entry).tick(3,{AUSDT:0},{2:80});
 assert.equal(check(disputed,x.close).kind,'different');
});
const file=db=>{const text=typeof db==='string'?db:JSON.stringify(db);return {size:Buffer.byteLength(text),text:async()=>text}};
function inspector(){
 const p=launch(new Map([[key,JSON.stringify({v:1,last:T,log:[{T,now:T+M,status:'stale'}]})]]));
 const {paperCopyA:a,paperCopyB:b,paperClear:reset}=p.els;
 const result=p.ctx.document.getElementById('paperComparison');
 const before=new Map(p.data),ledger=p.snapshot();
 const read=async(f,g)=>{
   a.files=[f];b.files=[g];await b.onchange();
   assert.deepEqual(p.data,before);assert.deepEqual(p.snapshot(),ledger);
   return result.textContent;
 };
 return {read,a,b,result,reset};
}
test('preview compares native exports only and never replaces the active ledger',async()=>{
 const {plan,review,skipped}=await source,{read}=inspector();
 assert.match(await read(file(plan),file(plan)),/совпадают/);
 assert.match(await read(file(review),file(plan)),/В A более поздний.*не доказаны/);
 assert.match(await read(file(review),file(skipped)),/расходятся.*\nЗапись №3/);
 const altered=structuredClone(review);altered.log[0].net=5;
 for(const bad of [altered,'{','<svg>',{records:[]},'{"v":1,'+JSON.stringify(plan).slice(1)]){
   assert.match(await read(file(plan),file(bad)),/Файл B не прошёл/);
 }
 let called=false;
 assert.match(await read({size:16*1024*1024+1,text:()=>{called=true}},file(plan)),/больше 16/);
 assert.equal(called,false);
});
test('superseded or cleared file reads cannot publish stale success or failure',async()=>{
 const {plan,close}=await source,{read,reset,result}=inspector();
 let resolve,reject;
 const slow={size:10,text:()=>new Promise((yes,no)=>{resolve=yes;reject=no})};
 const old=read(slow,file(close));
 const fresh=await read(file(plan),file(plan));
 reject(Error('old failure'));await old;
 assert.equal(result.textContent,fresh);
 const replaced=read(file(plan),slow);await Promise.resolve();
 reset.onclick();resolve(JSON.stringify(close));await replaced;
 assert.equal(result.textContent,'');
});

test('mixed synthetic sessions preserve every earlier decision after reload and gaps',async()=>{
 let seed=106;
 const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 for(let run=0;run<4;run++){
   let p=launch();
   const past=[];
   for(let n=0;n<180;n+=random()<.05?96:1+Math.floor(random()*4)){
     if(random()<.25)p=launch(new Map(p.data));
     const next=await p.tick(n,{AUSDT:random()<.2?'short':random()<.5?0:.14,BUSDT:random()<.6?-.2:0},{});
     for(const old of past)assert.equal(check(old,next).kind,'compatible');
     past.push(next);
   }
 }
});
