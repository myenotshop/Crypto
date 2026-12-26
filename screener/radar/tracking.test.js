'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const vm=require('node:vm'),assert=require('node:assert/strict'),{test}=require('node:test');
const normal={AUSDT:0,BUSDT:0,XUSDT:0};
const failures={absent:{AUSDT:0,BUSDT:0},short:{...normal,XUSDT:'short'},error:{...normal,XUSDT:'error'}};
async function run(p,i,pairs){
 p.configure(pairs,i?{closes:{2:102,5:102.5}}:{},T+i*M);
 await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
}
async function scenario(known,cause,late=95,continuous=false){
 const p=page(null,T,new Map()),due=known?5:2;
 await run(p,0,{...normal,AUSDT:.2,XUSDT:.4});
 for(let i=1;i<due;i++)await run(p,i,normal);
 const until=due+late;
 if(cause!=='pause')for(let i=due;i<until;i+=continuous?1:late-1){
   await run(p,i,failures[cause]);
 }
 const before=p.els.paperTracking.textContent;
 await run(p,until,normal);
 const copy=page(null,T+until*M,new Map(p.data));
 const ledger=p.data.get(key),row=JSON.parse(ledger).log[0];
 assert.equal(row.symbol,'XUSDT');
 assert.equal(row.status,late===95?'gap':'closed');
 assert.equal(copy.els.paperRows.innerHTML,p.els.paperRows.innerHTML);
 assert.equal(copy.els.quoteRecent.textContent,p.els.quoteRecent.textContent);
 if(late===95){
   assert.equal(row.net,undefined);
   assert.equal(row.exit,undefined);
   assert.equal(row.entry,known?102:undefined);
 }else assert.ok(Math.abs(row.net-.34985294117647)<1e-10);
 return {ledger,p,copy,before,row};
}

const tracking='enot-paper-tracking-v1';
const rows=p=>p.els.paperRows.innerHTML;
const records=p=>JSON.parse(p.data.get(tracking)).records;
const reload=(p,d)=>page(null,T+d*M,new Map(p.data));
test('same ledger, different evidence, no M1 result imputed from a book or another pair',async()=>{
 for(const known of [false,true]){
   const ledgers=new Set();
   for(const cause of ['error','absent','short','pause']){
     const {ledger,copy}=await scenario(known,cause);
     ledgers.add(ledger);
     assert.match(rows(copy),known?/Выход M1/:/Вход M1/);
     assert.match(copy.els.quoteRecent.textContent,/пробел M1, итог попытки неизвестен/);
     assert.match(copy.els.quoteSummary.textContent,/Сравнимы 0 из 0/);
     assert.match(copy.els.altSummary.textContent,/полных сравнений 0/);
     if(cause==='pause'){
       assert.equal(copy.data.has(tracking),false);
       assert.match(rows(copy),/без подтверждения причины — 95/);
       continue;
     }
     assert.match(rows(copy),/без подтверждения причины — 93/);
     const code={error:500,absent:'absent',short:'invalid'}[cause];
     assert.deepEqual(records(copy)[0][known?'exit':'entry'],[[0,code],[94,code]]);
     if(cause==='error'||cause==='short')assert.match(copy.els.quoteRecent.textContent,known?/по bid\/ask/:/нет расчёта/);
   }
   assert.equal(ledgers.size,1);
 }
});
test('all 95 failed passes and two known runner-up prices survive reload',async()=>{
 const {copy}=await scenario(false,'error',95,true);
 assert.match(rows(copy),/HTTP 500 × 95/);
 assert.match(copy.els.quoteRecent.textContent,/по bid\/ask/);
 assert.doesNotMatch(rows(copy),/без подтверждения причины/);
 assert.match(copy.els.altRecent.textContent,/пробел M1 у лидера · обе цены второй пары записаны/);
 assert.equal(JSON.parse(copy.data.get(tracking)).training_eligible,false);
});
test('one minute earlier still settles on the original closes',async()=>{
 for(const known of [false,true]){
   const {copy,row}=await scenario(known,'short',94);
   assert.match(rows(copy),/непригодный ряд M1 × 2/);
   assert.match(rows(copy),/Итог /);
   assert.doesNotMatch(copy.els.quoteRecent.textContent,/пробел M1/);
   assert.equal(row.entry,102);
   assert.equal(row.exit,102.5);
 }
});
test('changing causes across both legs, retry and duplicate scan',async()=>{
 let p=page();
 await run(p,0,{...normal,XUSDT:.4});
 await run(p,2,failures.absent);
 p=reload(p,2);
 await run(p,2,failures.error);
 await run(p,3,failures.short);
 await run(p,4,normal);
 p=reload(p,5);
 await run(p,5,failures.error);
 await p.scan(normal,{budget:0},T+6*M);
 await run(p,7,normal);
 const q=reload(p,7);
 const [r]=records(q);
 assert.deepEqual(r.entry,[[0,'absent'],[1,'invalid']]);
 assert.deepEqual(r.exit,[[0,500],[1,'budget']]);
 assert.equal(rows(p),rows(q));
 assert.match(rows(q),/нет доступных запросов/);
 assert.match(rows(q),/Итог /);
 let output;
 q.ctx.Blob=class{constructor(parts){output=parts.join('')}};
 q.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 q.ctx.document.createElement=()=>({click(){}});
 q.els.trackingFile.onclick();
 assert.equal(output,q.data.get(tracking));
});
test('device clock alone cannot commit a gap or keep presenting a live plan',async()=>{
 const p=page();
 await run(p,0,{...normal,XUSDT:.4});
 for(const d of [0,2]){
   if(d)await run(p,d,normal);
   const q=reload(p,300);
   assert.match(q.els.paperStatus.textContent,/По часам устройства окно M1 истекло/);
   assert.doesNotMatch(rows(q),/План записан|Ждём выхода/);
   assert.equal(q.data.get(key),p.data.get(key));
   await run(q,300,normal);
   assert.equal(JSON.parse(q.data.get(key)).log[0].status,'gap');
 }
});
test('malformed evidence and another tab cannot rewrite observations or stop the ledger',async()=>{
 const {p}=await scenario(false,'error');
 for(const change of [d=>d.training_eligible=true,d=>d.records.push(d.records[0]),
   (d,r)=>r.side*=-1,(d,r)=>r.now++,(d,r)=>r.symbol='YUSDT',(d,r)=>r.extra=0,
   (d,r)=>r.entry.reverse(),(d,r)=>r.entry[0][1]='<b>',(d,r)=>r.entry[1][0]=95,
   (d,r)=>r.exit=[[0,500]],(d,r)=>r.entry[0][1]=200]){
   const d=JSON.parse(p.data.get(tracking));change(d,d.records[0]);
   const data=new Map(p.data),raw=JSON.stringify(d);
   data.set(tracking,raw);
   const q=page(null,T+97*M,data);
   assert.match(q.els.trackingWarning.textContent,/Не удалось сверить/);
   assert.match(rows(q),/без подтверждения причины — 95/);
   await run(q,98,normal);
   assert.equal(data.get(tracking),raw);
   assert.equal(JSON.parse(data.get(key)).last,T+98*M);
 }
 const q=page();
 await run(q,0,{...normal,XUSDT:.4});
 q.data.set(tracking,'foreign');
 await run(q,2,failures.error);
 assert.equal(q.data.get(tracking),'foreign');
 assert.match(q.els.trackingWarning.textContent,/другой вкладке/);
});
test('out-of-space evidence cannot precede the primary write, retry is recoverable',async()=>{
 for(const fail of [tracking,key]){
   const p=page(),write=p.ctx.localStorage.setItem;
   await run(p,0,{...normal,XUSDT:.4});
   p.ctx.localStorage.setItem=(k,v)=>{if(k===fail)throw Error('quota');write(k,v)};
   await run(p,2,failures.error);
   assert.equal(p.data.has(tracking),false);
   assert.match(p.els.trackingWarning.textContent,/только в этой вкладке/);
   p.ctx.localStorage.setItem=write;
   if(fail===key)p.els.paperRetry.onclick();
   else await run(p,3,normal);
   assert.deepEqual(records(p)[0].entry,[[0,500]]);
   assert.equal(rows(reload(p,3)),rows(p));
 }
});

test('32 affected plans retained without shortening the main history',async()=>{
 const p=page();
 for(let i=0;i<33;i++){
   const n=6*i;
   await p.scan({...normal,XUSDT:.4},{},T+n*M);
   await p.scan(failures.error,{},T+(n+2)*M);
   await p.scan(normal,{},T+(n+5)*M);
 }
 const end=reload(p,6*32+5);
 assert.equal(records(end).length,32);
 assert.equal(records(end)[0].T,T+6*M);
 assert.equal(JSON.parse(end.data.get(key)).log.filter(x=>x.status==='closed').length,33);
 assert.equal(rows(end),rows(p));
 assert.equal(end.els.trackingWarning.textContent,'');
});
