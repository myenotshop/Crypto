'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
async function play({side=1,end=5,first=2,restart=false,revised=103,early=null}={}){
 let p=page();
 await p.scan({AUSDT:.14*side});
 const scan=(minute,entry)=>p.scan({AUSDT:0},{closes:{2:entry,5:102.5}},T+minute*M);
 if(first!==null)await scan(first,102);
 if(early!==null)await scan(3,early);
 if(restart)p=page(p.data.get(key),T+end*M);
 await scan(end,revised);
 const raw=p.data.get(key),row=JSON.parse(raw).log[0];
 return {p,raw,row};
}

function reload(raw,end){
 const p=page(raw,T+end*M);
 assert.equal(p.els.paperOriginal.hidden,true);
 return p.els;
}
test('REST reread at exit preserves the first price, flags revisions and respects the 95-bar boundary',async()=>{
 for(const side of [1,-1])for(const restart of [true,false])for(const end of [5,96,97,99]){
   for(const revised of [102,103]){
     const {raw,row,p}=await play({side,end,restart,revised}),els=reload(raw,end);
     assert.equal(row.status,'closed');assert.equal(row.entry,102);assert.equal(row.exit,102.5);
     assert.ok(Math.abs(row.net-(side*100*.5/102-.07*(1+102.5/102)))<1e-10);
     assert.deepEqual(row.entryAudit.first,{T:T+2*M,now:T+2*M+2600,source:'rest'});
     assert.equal(els.paperRows.innerHTML,p.els.paperRows.innerHTML);
     assert.equal(els.paperTotals.textContent,p.els.paperTotals.textContent);
     if(end<=96){
       assert.deepEqual(row.entryAudit.review,{T:T+end*M,now:T+end*M+2600,price:revised});
       if(revised===103){
         assert.match(els.paperRows.innerHTML,/сохранено 102 · при повторе 103/);
         assert.match(els.paperWarn.textContent,/Расхождений цены входа — 1/);
         assert.doesNotMatch(els.paperTotals.textContent,/Вход совпал/);
       }else{
         assert.equal(els.paperWarn.textContent,'');
         assert.match(els.paperTotals.textContent,/Вход совпал при закрытии — 1/);
       }
     }else{
       assert.equal(row.entryAudit.review,undefined);
       assert.match(els.paperRows.innerHTML,/вход вне окна/);
       assert.match(els.paperTotals.textContent,/Без повторной сверки/);
     }
   }
 }
});
test('first discrepancy survives reversion, restart, later missing data and a gap',async()=>{
 for(const end of [5,97,100]){
   const {raw,row}=await play({early:103,revised:102,restart:true,end});
   assert.equal(row.entryAudit.review.price,103);
   assert.equal(row.entryAudit.review.T,T+3*M);
   assert.equal(row.status,end===100?'gap':'closed');
   assert.match(reload(raw,end).paperWarn.textContent,/Расхождений/);
 }
 const {row}=await play({early:102,revised:103});
 assert.equal(row.entryAudit.review.price,103);
 assert.equal(row.entryAudit.review.T,T+5*M);
});
test('late first observation never counts as a second reading',async()=>{
 const {raw,row}=await play({first:null});
 assert.equal(row.entry,103);assert.equal(row.entryAudit.review,undefined);
 assert.ok(Math.abs(row.net+.62509708737864)<1e-10);
 assert.match(reload(raw,5).paperTotals.textContent,/Позднее чтение — 1/);
 const late=await play({first:3,revised:102});
 assert.equal(late.row.entryAudit.review.price,102);
 assert.match(reload(late.raw,5).paperTotals.textContent,/Позднее чтение/);
 const gap=await play({first:null,end:97});
 assert.equal(gap.row.status,'gap');assert.equal(gap.row.entryAudit,undefined);
});
test('stream extensions do not confirm an earlier price',async()=>{
 const p=page();
 await p.scan({AUSDT:.14});
 vm.runInContext(`feed.read=(s,t,prev)=>s==='AUSDT'?MinuteFeed.append(prev,
  {t:t-60000,T:t-1,x:true,i:'1m',c:'102',q:'30000'},t):null`,p.ctx);
 for(let n=1;n<=5;n++){
   await p.scan({AUSDT:0},{},T+n*M);
   assert.deepEqual(p.requested,[]);
 }
 const raw=p.data.get(key),row=JSON.parse(raw).log[0];
 assert.equal(row.entryAudit.first.source,'stream');
 assert.equal(row.entryAudit.review,undefined);
 assert.match(reload(raw,5).paperRows.innerHTML,/вход повторно не сверен/);
});
test('old entered positions compare with REST without inventing their initial source',async()=>{
 const p=page();await p.scan({AUSDT:.14});
 await p.scan({AUSDT:0},{closes:{2:102}},T+2*M);
 const db=JSON.parse(p.data.get(key));delete db.log[0].entryAudit;
 for(const px of [102,103]){
   const q=page(JSON.stringify(db),T+5*M);
   await q.scan({AUSDT:0},{closes:{2:px,5:102.5}},T+5*M);
   const raw=q.data.get(key),audit=JSON.parse(raw).log[0].entryAudit;
   assert.equal(audit.first,null);assert.equal(audit.review.price,px);
   assert.match(reload(raw,5).paperTotals.textContent,px===102?/Нет времени первого чтения/:/Расхождение входа/);
 }
});
test('invalid audit data cannot enter aggregates or overwrite a journal',async()=>{
 const {raw}=await play();
 for(const edit of [
   a=>a.first.T+=1,a=>a.first.T-=M,a=>a.first.source='copy',a=>a.first.source='carried',
   a=>a.first.now=a.first.T-1,a=>a.review.price=0,a=>a.review.price='103',a=>a.review.now--,
   a=>a.review=null,a=>a.review.extra=1,a=>a.first=0,
   a=>{a.review.T=a.first.T;a.review.now=a.first.now}
 ]){
   const db=JSON.parse(raw);edit(db.log[0].entryAudit);
   const bad=JSON.stringify(db),p=page(bad,T+5*M);
   assert.match(p.els.paperTotals.textContent,/недоступны/);
   assert.equal(p.data.get(key),bad);
 }
});
test('matched and disputed attempts have separate denominators after reload',async()=>{
 const p=page();
 for(const n of [0,6]){
   const scan=(delta,pairs,closes)=>p.scan(pairs,{closes},T+(n+delta)*M);
   await scan(0,{AUSDT:.14});
   await scan(2,{AUSDT:0},{[n+2]:102});
   await scan(5,{AUSDT:0},{[n+2]:n?103:102,[n+5]:n?101:102.5});
 }
 const raw=p.data.get(key),db=JSON.parse(raw),els=reload(raw,11);
 assert.equal(db.log.filter(x=>x.status==='closed').length,2);
 assert.match(els.paperTotals.textContent,/Закрыто 2/);
 assert.match(els.paperTotals.textContent,/Вход совпал при закрытии — 1 · среднее после расходов \+0,350%/);
 assert.match(els.paperTotals.textContent,/Расхождение входа — 1 · среднее после расходов -1,120%/);
});
test('a missing row between entry and exit never counts as a review',async()=>{
 const p=page();await p.scan({AUSDT:.14});
 await p.scan({AUSDT:0},{closes:{2:102}},T+2*M);
 await p.scan({AUSDT:'short'},{},T+3*M);
 const raw=p.data.get(key);
 assert.equal(JSON.parse(raw).log[0].entryAudit.review,undefined);
 const q=page(raw,T+5*M);
 await q.scan({AUSDT:0},{closes:{2:103,5:102.5}},T+5*M);
 assert.match(reload(q.data.get(key),5).paperWarn.textContent,/Расхождений/);
});
