'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),assert=require('node:assert/strict');
const X='XUSDT',Y='YUSDT',A='AUSDT',sel='enot-paper-selection-v1';
const pairs={AUSDT:0,BUSDT:0,XUSDT:0,YUSDT:0};
async function run(budget=()=>1200,pins=[],length=60,reload=false){
 const data=new Map([['enot-radar-watch-v1',JSON.stringify(pins)]]);
 const requests=[];
 let p;
 for(let n=0;n<=length;n++){
   if(!p||reload){
     p=page(null,T+n*M,data);
     const fetch=p.ctx.fetch;
     p.ctx.fetch=async url=>{
       const response=await fetch(url),u=new URL(url),s=u.searchParams.get('symbol');
       if(u.pathname.endsWith('klines')&&(s===X||s===Y)){
         const bars=await response.json();
         for(const bar of bars){
           const m=(bar[0]-T)/M+1;
           const rate=s===X?.0015:m<=0?.001:.003;
           bar[4]=String(100*Math.pow(1+rate,m));
         }
         return {...response,json:async()=>bars};
       }
       return response;
     };
   }
   await p.scan(pairs,{budget:n?budget(n):1200},T+n*M);
   requests.push([...p.requested]);
 }
 const before=new Map(data),q=page(null,T+length*M,data);
 assert.deepEqual(before,data);
 for(const el of ['paperRows','paperStatus','altSummary','cohortTables','paperRepeats']){
   const get=e=>e[el].innerHTML??e[el].textContent;
   assert.equal(get(p.els),get(q.els));
 }
 return {p,q,log:JSON.parse(data.get(key)).log,records:JSON.parse(data.get(sel)).records,requests};
}
const vm=require('node:vm');
const summary=q=>q.els.paperRepeats.textContent;
test('twelve repeat decisions at settlement remain visible after reload; full control chooses Y',async()=>{
 for(const [budget,pins,leader,scope] of [
   [()=>1200,[],Y,4],[()=>25,[Y],X,1],[()=>27,[A],X,2],
   [()=>27,[Y],Y,2],[n=>n%5?1200:25,[],X,1]
 ]){
   const {log,records,q,requests}=await run(budget,pins);
   assert.equal(log.length,13);
   assert.equal(log[0].symbol,X);
   assert.equal(log.filter(x=>x.status==='closed').length,12);
   assert.equal(q.els.selectionWarning.textContent,'');
   for(let i=1;i<=12;i++){
     const row=log[i],r=records[i];
     assert.equal(row.symbol,leader);
     assert.equal(row.T,T+5*i*M);
     assert.equal(row.checked,scope);
     assert.equal(row.coverage.attempts,requests[i*5].length);
     assert.equal(row.eligible,r.top.length);
     assert.equal(r.top[0].symbol,row.symbol);
     assert.equal('followRank' in row,false);
     if(scope===4||log[i-1].symbol!==leader)assert.equal(r.followRank,undefined);
     else assert.ok(r.followRank>=1&&r.followRank<=4);
   }
   if(leader===X){
     assert.match(summary(q),/12 из 13 планов · из повторов закрыто 11 · подряд до 12 · неполный охват у 12 повторов, из них с одним кандидатом 12/);
     assert.match(q.els.paperRows.innerHTML,/Повтор №12 .*Единственный кандидат среди проверенных/);
     assert.equal(q.els.paperRows.innerHTML.includes('Единственный запрос альта'),scope===1);
   }else assert.match(summary(q),/11 из 13 планов/);
   if(scope===4)assert.doesNotMatch(q.els.paperRows.innerHTML,/Запрос сопровождения/);
 }
});
test('original REST rank distinguishes first place from a forced move, including reload each pass',async()=>{
 for(const [pins,rank] of [[[Y],4],[[X],1]]){
   const {q,records}=await run(()=>25,pins,5,true);
   assert.equal(records[1].followRank,rank);
   assert.match(q.els.paperRows.innerHTML,rank===1?/уже был первым/:/с места 4 на первое/);
 }
});
test('absence of the diagnostic cannot prove that a symbol was moved',async()=>{
 const {p}=await run(()=>25,[Y],5);
 for(const mode of ['old','lost','damaged','foreign']){
   const data=new Map(p.data),db=JSON.parse(data.get(sel));
   if(mode==='lost')data.delete(sel);
   else{
     if(mode==='old')delete db.records[1].followRank;
     if(mode==='damaged')db.records[1].followRank=5;
     if(mode==='foreign')db.records[0].followRank=2;
     data.set(sel,JSON.stringify(db));
   }
   const before=new Map(data),q=page(null,T+5*M,data);
   assert.deepEqual(before,data);
   assert.equal(q.els.selectionWarning.textContent!=='',['damaged','foreign'].includes(mode));
   assert.match(q.els.paperRows.innerHTML,/Повтор №1/);
   assert.doesNotMatch(q.els.paperRows.innerHTML,/Запрос сопровождения/);
   assert.match(q.els.paperTotals.textContent,/Закрыто 1/);
 }
});
test('a skipped decision, a gap or another symbol breaks a run; a direction change alone does not',()=>{
 const repeats=vm.runInContext('paperRepeats',page().ctx);
 const closed=(symbol=X,side=1)=>({symbol,status:'closed',side});
 const rows=[closed(),closed(X,-1),{status:'skip'},closed(),closed(Y),closed(),
   {symbol:X,status:'gap'},closed(),closed(),{symbol:X,status:'planned'}];
 const result=repeats(rows.map((x,i)=>({...x,T:T+i*M})));
 assert.deepEqual([...result.byTime.values()],[1,1,1,2]);
 assert.match(result.summary,/охват неизвестен у 4/);
});

test('a forced follow-up at the start needs a previous decision even if its selection aged out',async()=>{
 const {p}=await run(()=>25,[Y],5);
 const data=new Map(),db=JSON.parse(p.data.get(key)),choices=JSON.parse(p.data.get(sel));
 db.log.shift();
 choices.records.shift();
 data.set(key,JSON.stringify(db));
 for(const rank of [4,5,null]){
   if(rank===null)delete choices.records[0].followRank;
   else choices.records[0].followRank=rank;
   data.set(sel,JSON.stringify(choices));
   const before=new Map(data),q=page(null,T+5*M,data);
   assert.deepEqual(data,before);
   if(rank===4){
     assert.match(q.els.historyStart.textContent,/сопровождение предыдущего/);
     assert.ok(q.els.selectionWarning.textContent);
   }else assert.equal(q.els.historyStart.textContent,'');
 }
});
