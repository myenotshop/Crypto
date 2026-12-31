'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,M,key,T}=require('./scan_fixture.js');
const fold=Date.parse('2024-10-27T00:57Z');
async function replay(start,steps=[0,2,5],reload=true){
 const data=new Map();
 let p;
 for(const n of steps){
   const at=start+n*M;
   if(!p||reload)p=page(null,at,data);
   const prices={[2+(start-T)/M]:110.2,[5+(start-T)/M]:112};
   p.configure(n===0?{AUSDT:.65,BUSDT:-.20}:{AUSDT:0,BUSDT:0},{closes:prices},at);
   await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
 }
 const q=page(null,start+steps.at(-1)*M,data);
 const row=JSON.parse(data.get(key)).log[0];
 const view=el=>[el.paperRows.innerHTML,el.altRecent.textContent,el.quoteRecent.textContent,
   el.runRecent.textContent,el.paperStatus.textContent];
 assert.deepEqual(view(p.els),view(q.els));
 return {row,data,ctx:q.ctx,text:view(q.els)};
}
test('same civil minute an hour apart is distinct on every paper surface',async()=>{
 const a=await replay(fold-27*M),b=await replay(fold+33*M);
 assert.equal(b.row.T-a.row.T,60*M);
 for(const [i,label] of ['attempt','alternative','quotes','runs','status'].entries()){
   assert.notEqual(a.text[i],b.text[i],label);
   assert.match(a.text[i],/UTC\+03:00/,label);
   assert.match(b.text[i],/UTC\+02:00/,label);
   if(i!==4)assert.ok(a.text[i].includes('27.10.2024 03:30:00 UTC+03:00'),label);
 }
});
test('autumn fold: observations and plan markers use the instant offset',async()=>{
 const {text:[card],ctx,row}=await replay(fold);
 assert.ok(card.includes('Вход · закрытие 27.10.2024 03:59:00 UTC+03:00'));
 assert.ok(card.includes('Выход · закрытие 27.10.2024 03:02:00 UTC+02:00'));
 const ui=vm.runInContext('paperUI',ctx),closes=Array(51).fill(100);
 closes[46]=row.entry;closes[49]=row.exit;
 const marks=Array.from(ui.chart(row.symbol,row.exitAt,closes,false));
 assert.deepEqual(marks.map(m=>m.t),[row.T,row.entryAt,row.exitAt]);
 assert.match(ui.chartLabel(marks[1]),/03:59:00 UTC\+03:00/);
 assert.match(ui.chartLabel(marks[2]),/03:02:00 UTC\+02:00/);
 assert.equal(row.exitAt-row.entryAt,3*M);
});
test('a late read after a repeated hour measures elapsed UTC time, including milliseconds',async()=>{
 const {text:[card],row}=await replay(fold,[0,62]);
 assert.ok(card.includes('03:59:02,622 UTC+02:00 · позднее чтение через 60 мин 2,622 с'));
 assert.ok(card.includes('позднее чтение через 57 мин 2,622 с'));
 assert.equal(row.entryAudit.first.now-row.entryAt,3602622);
});
test('spring jump, midnight and new year preserve dates without an invented hour of delay',async()=>{
 for(const [start,before,after] of [
   ['2024-03-31T00:57Z','31.03.2024 02:59:00 UTC+02:00','31.03.2024 04:02:00 UTC+03:00'],
   ['2024-10-26T20:57Z','26.10.2024 23:59:00 UTC+03:00','27.10.2024 00:02:00 UTC+03:00'],
   ['2024-12-31T21:57Z','31.12.2024 23:59:00 UTC+02:00','01.01.2025 00:02:00 UTC+02:00']
 ]){
   const {text:[card]}=await replay(Date.parse(start));
   assert.ok(card.includes(before)&&card.includes(after),start);
   assert.doesNotMatch(card,/позднее чтение/);
 }
});
test('identical market inputs keep the same net and byte-identical storage after reload',async()=>{
 for(const start of [fold,Date.parse('2024-10-16T12:00Z'),Date.parse('2024-10-26T20:57Z')]){
   for(const steps of [[0,2,5],[0,62],[0,2,65],[0,2,5,65]]){
     const r=await replay(start,steps);
     assert.equal(r.row.net,1.4922504537205055);
     assert.deepEqual(r.data,(await replay(start,steps,false)).data);
   }
 }
});
