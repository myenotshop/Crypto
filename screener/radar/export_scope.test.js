'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
function file(p,id){
 let data;
 p.ctx.Blob=class{constructor(parts){data=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return data;
}
async function trial(bundle=true){
 const p=page(null,T,new Map(),{bundle});
 await p.scan({AUSDT:.6,BUSDT:.2});
 const old=p.ctx.fetch;
 p.ctx.fetch=async url=>String(url).includes('bookTicker')?{ok:true,status:200,json:async()=>[]}:old(url);
 for(const n of [2,5])await p.scan({AUSDT:0,BUSDT:0},{closes:{2:101,5:102}},T+n*M);
 return p;
}
async function compare(p,a,b){
 for(const [i,raw] of [a,b].entries())p.els[i?'paperCopyB':'paperCopyA'].files=[{name:'other'+i+'.json',size:Buffer.byteLength(raw),text:async()=>raw}];
 await p.els.paperCopyB.onchange();
 return p.els.paperComparison.textContent;
}

const copy=p=>file(p,'paperPortable');
const flag='enot-paper-write-v1';
test('portable and native journals compare across renamed files and offline restart',async()=>{
 const p=await trial(),raw=file(p,'paperFile'),marked=copy(p),db=JSON.parse(raw);
 assert.equal(raw,p.data.get(key));
 assert.deepEqual(db.log.map(x=>x.status),['closed','skip']);
 assert.equal(db.log[0].entryAudit.first.source,'rest');
 assert.equal(db.log[0].historical,false);
 assert.equal(Object.hasOwn(db,'training_eligible'),false);
 for(const k of ['selectionFile','planSourcesFile'])assert.equal(JSON.parse(file(p,k)).training_eligible,false);
 assert.deepEqual(JSON.parse(marked),{kind:'enot-paper-copy',v:1,training_eligible:false,
    origin:'unverified',completeness:'unverified',scope:'journal',gap_warning:false,journal:db});
 const q=page(null,T+5*M,new Map(p.data),{bundle:true});
 assert.equal(copy(q),marked);
 for(const [left,right] of [[raw,marked],[marked,raw],[marked,marked]]){
   const msg=await compare(q,left,right);
   assert.match(msg,/Записи совпадают/);
   assert.match(msg,/Без обучения/);
   if(left===raw||right===raw)assert.match(msg,/v1 без отметки/);
   assert.match(msg,/не подтверждают происхождение/);
 }
 assert.equal(file(q,'paperFile'),raw);
 assert.deepEqual(q.data,p.data);
});
test('strict copy schema rejects elevated, incomplete, nested or inconsistent content without writing',async()=>{
 const p=await trial(false),before=new Map(p.data),raw=file(p,'paperFile'),marked=copy(p);
 const doc=JSON.parse(marked);
 for(const patch of [{v:2},{training_eligible:true},{training_eligible:undefined},{origin:'market'},
   {kind:'other'},{completeness:'verified'},{scope:'constructor'},{scope:['journal']},
   {gap_warning:0},{extra:null},{journal:doc},{journal:null}]){
   assert.match(await compare(p,marked,JSON.stringify({...doc,...patch})),/Файл B не прошёл/);
 }
 doc.journal.log[0].net=4;
 for(const a of [JSON.stringify(doc),marked.replace('"v":1','"v":2,"v":1'),
   JSON.stringify({...JSON.parse(raw),training_eligible:false})]){
   assert.match(await compare(p,a,raw),/Файл A не прошёл/);
 }
 assert.deepEqual(p.data,before);
 assert.equal(copy(p),marked);
});
test('warning remains attached even when the original bytes and records match',async()=>{
 const p=await trial(),a=copy(p);
 for(const value of ['1','2','bad']){
   const q=page(null,T+5*M,new Map(p.data).set(flag,value));
   assert.equal(file(q,'paperFile'),file(p,'paperFile'));
   assert.equal(JSON.parse(copy(q)).gap_warning,true);
   assert.match(await compare(q,a,copy(q)),/совпадают[\s\S]*B · записей .*возможны пропуски/);
 }
});
test('portable copy is never accepted as local state and remains separate from recovered session',async()=>{
 const raw=copy(await trial()),q=page(raw,T+6*M,null,{bundle:true});
 assert.equal(q.els.paperPortable.disabled,true);
 assert.equal(copy(q),undefined);
 // scan_fixture.scan reads .log from storage, which deliberately stays unreadable here.
 q.configure({AUSDT:.5});
 await require('node:vm').runInContext('scan(new AbortController().signal)',q.ctx);
 assert.equal(q.els.paperPortable.disabled,false);
 const session=JSON.parse(copy(q));
 assert.equal(session.scope,'session');
 assert.deepEqual(session.journal.log.map(r=>r.T),[T+6*M]);
 assert.equal(q.data.get(key),raw);
 assert.equal(file(q,'paperOriginal'),raw);
 assert.match(await compare(q,raw,copy(q)),/расходятся[\s\S]*только новая сессия/);
});
test('export includes pending write, retry clears its warning, competing tab stays distinct',async()=>{
 const p=await trial(),data=p.data,old=data.get(key),a=page(null,T+6*M,data),b=page(null,T+6*M,data);
 const save=a.ctx.localStorage.setItem;
 a.ctx.localStorage.setItem=(k,v)=>{if(k===key)throw Error('quota');save(k,v)};
 await a.scan({AUSDT:.6});
 assert.equal(data.get(key),old);
 const pending=JSON.parse(copy(a));
 assert.equal(pending.scope,'unsaved');
 assert.equal(pending.journal.last,T+6*M);
 a.ctx.localStorage.setItem=save;
 a.els.paperRetry.onclick();
 assert.equal(JSON.parse(copy(a)).scope,'journal');
 const saved=data.get(key);
 assert.deepEqual(JSON.parse(saved),pending.journal);
 await b.scan({BUSDT:-.6});
 assert.equal(JSON.parse(copy(b)).scope,'conflict');
 assert.equal(data.get(key),saved);
 assert.match(await compare(b,copy(a),copy(b)),/расходятся[\s\S]*конфликт вкладок/);
});
