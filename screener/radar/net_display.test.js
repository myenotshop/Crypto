'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const assert=require('node:assert/strict'),{test}=require('node:test'),vm=require('node:vm');
async function play(side,ticks){
 const p=page(),entry=side===1?99.93:100.07;
 for(const [i,tick] of ticks.entries()){
   const at=i*6,exit=((side===1?1000700:999300)+tick*side)/10000;
   const closes={[at+2]:entry,[at+5]:exit};
   await p.scan({AUSDT:side*.25,BUSDT:side*.14},{},T+at*M);
   for(const time of [2,5])await p.scan({AUSDT:0,BUSDT:0},{closes},T+(time+at)*M);
 }
 const before=new Map(p.data),q=page(null,T+ticks.length*6*M,p.data);
 assert.deepEqual(before,q.data);
 const text=e=>[e.paperRows.innerHTML,e.paperTotals.textContent,e.cohortTables.innerHTML,e.altRecent.textContent,e.quoteRecent.textContent];
 assert.deepEqual(text(p.els),text(q.els));
 const rows=JSON.parse(p.data.get(key)).log.filter(r=>r.status==='closed');
 assert.equal(rows.length,ticks.length);
 return {rows,visible:text(q.els),p};
}
const {paperResult,paperCohorts,paperSum}=vm.runInContext('({paperResult,paperCohorts,paperSum})',page().ctx);
for(const side of [1,-1])test('decimal break-even, sign, cells, second candidate and quote comparison short/long '+side,async()=>{
 for(const t of [0,1,-1,4,-4,6,-6,100,-100]){
   const {rows:[r],visible:v}=await play(side,[t]);
   assert.equal(r.side,side);
   const a=Math.round(r.entry*10000),b=Math.round(r.exit*10000);
   // Exact integer numerator with prices scaled by 10,000 and 7 bp per leg.
   const numerator=10000*side*(b-a)-7*(a+b);
   assert.equal(numerator,t*(10000-7*side));
   const ratio=r.exit/r.entry;
   assert.equal(r.net,100*side*(ratio-1)-.05*(1+ratio)-.02*(1+ratio));
   const expected=t===0?'≈0,000%':(t>0?'+':'-')+
     ({1:'0,0001%',4:'0,0004%',6:'0,001%',100:'0,010%'})[Math.abs(t)];
   const color=t===0?'neutral':t>0?'yes':'no';
   assert.ok(v[0].includes('class="'+color+'"><b>Итог '+expected+'</b>'));
   assert.ok(v[1].includes('среднее после расходов '+expected));
   assert.ok(v[2].includes('<td>'+expected+' <small>n = 1'));
   assert.ok(v[3].includes(expected+' / '+expected+' · разница 0,000 п.п.'));
   assert.ok(v[4].includes('по M1 '+expected));
 }
});
test('opposite moves in one cohort cancel without changing stored values',async()=>{
 for(const side of [1,-1]){
   const {rows,visible:v}=await play(side,[1,-1]);
   assert.ok(rows[0].net>0&&rows[1].net<0);
   assert.match(v[1],/среднее после расходов ≈0,000%/);
   assert.match(v[2],/≈0,000% <small>n = 2/);
 }
});
test('display boundary is symmetric, literal zero is distinct, signs survive under 0.0005',()=>{
 for(const x of [0,-0])assert.equal(paperResult(x),'0,000%');
 for(const side of [1,-1]){
   assert.equal(paperResult(side*9.99e-13),'≈0,000%');
   const sign=side>0?'+':'-';
   assert.equal(paperResult(side*1e-12),sign+'0,000000000001%');
   assert.equal(paperResult(side*.00049,' п.п.'),sign+'0,00049 п.п.');
   assert.equal(paperResult(side*.00051),sign+'0,001%');
 }
 assert.equal(paperResult(Infinity),'нет расчёта');
});
test('compensated summation retains the residual on long runs in either order',async()=>{
 const sum=paperSum();
 for(let i=0;i<10000;i++)for(const x of [1e12,.00001,-1e12])sum.add(x);
 assert.ok(Math.abs(sum.sum-.1)<1e-11);
 const {rows}=await play(1,[1,-1]);
 for(const order of [rows,rows.slice().reverse()]){
   const many=order.flatMap(row=>Array(12000).fill(row));
   const [[,group]]=paperCohorts(many);
   assert.equal(group.count,24000);
   assert.equal(paperResult(group.sum/group.count),'≈0,000%');
 }
});
test('positive tiny bid/ask return is explicit in the diagnostic line',async()=>{
 const p=page(),fetch=p.ctx.fetch;
 let n=0;
 p.ctx.fetch=async url=>{
   const reply=await fetch(url);
   if(!url.endsWith('bookTicker')||!n)return reply;
   const q=(await reply.json())[0];
   const bid=n===2?99.94:100.0501;
   return {...reply,json:async()=>[{...q,bidPrice:String(bid),askPrice:String(bid+.01)}]};
 };
 await p.scan({AUSDT:.18});
 for(n of [2,5])await p.scan({AUSDT:0},{},T+n*M);
 assert.match(p.els.quoteRecent.textContent,/\+0,0001% по bid\/ask/);
});
