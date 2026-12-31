'use strict';
const vm=require('node:vm'),assert=require('node:assert/strict'),{test}=require('node:test');
const {page,T,M,key}=require('./scan_fixture.js');
const sel='enot-paper-selection-v1',alt='enot-paper-alternative-v1';
const at=n=>T+n*M;
const get=(store,k)=>JSON.parse(store.get(k));
function frame(n,solo=false){
 const t=at(n),now=t+2200,books=new Map();
 const res=['AUSDT','BUSDT'].map((s,i)=>{
   if(!i||!solo)books.set(s,{time:now,bidPrice:'99.99',askPrice:'100.01'});
   const c=Array.from({length:95},(_,j)=>100+Math.max(0,j-79)*(i ? .3 : .7));
   return [s,{c,v:Array(95).fill(30000),T:t}];
 });
 return {res,T:t,now,streamSymbols:new Set(),books};
}
// Build the prefix with the real state transitions but no DOM redraw per step.
function prefix(firstSolo=false){
 const data=new Map(),p=page(null,at(1280),data);
 const {Paper,paperChoices,paperAlternatives}=vm.runInContext('({Paper,paperChoices,paperAlternatives})',p.ctx);
 let state=Paper.fresh();
 const choices=paperChoices(state,true),pairs=paperAlternatives(state,choices,true);
 for(let i=0;i<256;i++)for(const delta of [0,2]){
   const f=frame(5*i+delta,i%8===3||firstSolo&&i===0);
   let choice,rows;
   state=Paper.step(state,f,false,x=>{choice=x},x=>{rows=x});
   if(choice)choices.add(state.log.at(-1),choice,true);
   pairs.observe(f,rows,choice,true);
 }
 data.set(key,JSON.stringify({...state,costRule:Paper.costRule}));
 const before=new Map(data),loaded=page(null,at(1280),data);
 assert.deepEqual(data,before);
 assert.equal(loaded.els.altWarning.textContent,'');
 assert.equal(loaded.els.selectionWarning.textContent,'');
 assert.match(loaded.els.altSummary.textContent,new RegExp('полных сравнений '+(firstSolo?222:223)+' '));
 return data;
}
function advance(data,n,solo=false){
 const p=page(null,at(n),data);
 assert.equal(vm.runInContext('paperUI',p.ctx).record(frame(n,solo)),true);
 return page(null,at(n),data);
}
function interruption(before,solo=false){
 const after=new Map(before);
 advance(after,1280,solo);
 const torn=new Map(after);
 torn.set(alt,before.get(alt));
 return {after,torn};
}

function download(p,id){
 let result;
 p.ctx.Blob=class{constructor(parts){result=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:test'}static revokeObjectURL(){}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return result;
}
const original=prefix();
test('interrupted alternative write: recover only verified overlap and keep raw download',()=>{
 for(const solo of [false,true]){
   const {after,torn}=interruption(original,solo);
   const clean=page(null,at(1280),after);
   assert.match(clean.els.altSummary.textContent,/полных сравнений 223 /);
   assert.equal(clean.els.altOriginal.hidden,true);
   const before=new Map(torn),p=page(null,at(1280),torn);
   assert.deepEqual(torn,before);
   assert.equal(p.els.altOriginal.hidden,false);
   assert.equal(download(p,'altOriginal'),original.get(alt));
   assert.match(p.els.altWarning.textContent,/Вне окна выбора.*1/);
   assert.match(p.els.altSummary.textContent,/полных сравнений 222 .*ждём 1/);
   assert.equal(p.els.altFile.disabled,false);
   const verified=JSON.parse(download(p,'altFile')).records;
   assert.deepEqual(verified,get(original,alt).records.slice(1));
   vm.runInContext('paperUI',p.ctx).record(frame(1281));
   assert.equal(download(p,'altOriginal'),original.get(alt));
   const q=page(null,at(1281),torn);
   assert.equal(q.els.altWarning.textContent,'');
   assert.match(q.els.altSummary.textContent,/полных сравнений 223 · из них поздних 1/);
   assert.equal(q.els.altOriginal.hidden,true);
   const saved=get(torn,alt).records;
   assert.deepEqual(saved.slice(0,-1),verified.slice(0,-1));
   assert.equal(saved.at(-1).exit.T,at(1281));
   assert.ok(!saved.some(x=>x.T===at(1280)));
   assert.equal(download(q,'altFile'),torn.get(alt));
 }
});
test('single-candidate eviction leaves no orphans',()=>{
 const first=prefix(true);
 for(const solo of [false,true]){
   const {torn}=interruption(first,solo);
   const p=page(null,at(1280),torn);
   assert.equal(p.els.altOriginal.hidden,true);
   assert.equal(p.els.altWarning.textContent,'');
   assert.match(p.els.altSummary.textContent,/полных сравнений 222 /);
   assert.equal(download(p,'altFile'),first.get(alt));
   assert.match(advance(torn,1281).els.altSummary.textContent,/полных сравнений 223 /);
 }
});
test('multiple evictions only trim the head, never accept a hole within the retained window',()=>{
 const {after}=interruption(original);
 advance(after,1285);
 after.set(alt,original.get(alt));
 const p=page(null,at(1285),after);
 assert.match(p.els.altWarning.textContent,/Вне окна выбора.*2/);
 assert.deepEqual(JSON.parse(download(p,'altFile')).records,get(original,alt).records.slice(2));
 const d=get(after,sel);
 d.records.splice(10,1);d.records.unshift(get(original,sel).records[1]);
 after.set(sel,JSON.stringify(d));
 const q=page(null,at(1285),after);
 assert.equal(q.els.selectionWarning.textContent,'');
 assert.match(q.els.altWarning.textContent,/не прошли/);
 assert.equal(q.els.altFile.disabled,true);
});
test('bad identity, evidence, order and incomplete window still fail closed',()=>{
 const {torn}=interruption(original);
 for(const edit of [
   a=>a[0].now++,a=>a[0].leader='OTHERUSDT',a=>a[0].extra=true,
   a=>a[0].side=0,a=>a[0].entry.price=-1,a=>a[0].symbol=a[0].leader,
   a=>a[1].side*=-1,a=>a[1].symbol='OTHERUSDT',a=>a.reverse(),a=>a[2]=a[1],
   (a,s)=>s.shift(),(a,s)=>s.length=0
 ]){
   const data=new Map(torn),db=get(data,alt),choices=get(data,sel);
   edit(db.records,choices.records);
   const raw=JSON.stringify(db);
   data.set(alt,raw);data.set(sel,JSON.stringify(choices));
   const p=page(null,at(1280),data);
   assert.equal(p.els.altFile.disabled,true,String(edit));
   assert.equal(download(p,'altOriginal'),raw);
   assert.match(p.els.altWarning.textContent,/не прошли/);
   assert.match(p.els.paperTotals.textContent,/Закрыто 256/);
   vm.runInContext('paperUI',p.ctx).record(frame(1281));
   assert.equal(data.get(alt),raw);
 }
});
test('concurrent writer wins over a pending repair',()=>{
 const {torn}=interruption(original),p=page(null,at(1280),torn);
 torn.set(alt,'another tab');
 vm.runInContext('paperUI',p.ctx).record(frame(1281));
 assert.equal(torn.get(alt),'another tab');
 assert.equal(download(p,'altOriginal'),original.get(alt));
 assert.match(p.els.altWarning.textContent,/только в этой вкладке/);
});
