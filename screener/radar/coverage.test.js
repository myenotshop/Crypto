'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path');
const code=['radar.js','history.js','feed.js','view.js','journal.js']
 .map(name=>fs.readFileSync(path.join(__dirname,name),'utf8')).join('\n');
const T=1700000040000,M=60000,key='enot-paper-v1';
function page(raw=null,at=T){
 let now=at+2600,settings;
 const data=new Map([[key,raw]]),els={},requested=[];
 const document={hidden:false,addEventListener(){},getElementById(id){
   return els[id]??={value:'',checkValidity:()=>true,classList:{toggle(){},add(){},remove(){}}};
 }};
 const localStorage={getItem:k=>data.get(k)??null,setItem:(k,v)=>data.set(k,v)};
 async function fetch(url){
   const u=new URL(url),route=u.pathname.split('/').at(-1);
   const {pairs,budget=1200,late=0,noQuote}=settings;
   let value,status=200;
   if(route==='time')value={serverTime:now};
   else if(route==='exchangeInfo')value={
     symbols:Object.keys(pairs).map(symbol=>({symbol,status:'TRADING',underlyingType:'COIN',contractType:'PERPETUAL',quoteAsset:'USDT'})),
     rateLimits:[{rateLimitType:'REQUEST_WEIGHT',interval:'MINUTE',intervalNum:1,limit:budget}]
   };
   else if(route==='bookTicker'){
     now+=late;
     value=Object.keys(pairs).filter(s=>s!==noQuote).map(symbol=>({symbol,time:now,bidPrice:'99.99',askPrice:'100.01'}));
   }else if(route==='klines'){
     const s=u.searchParams.get('symbol'),slope=pairs[s]??0,end=Number(u.searchParams.get('endTime'))+1;
     if(s!=='BTCUSDT')requested.push(s);
     if(slope==='error')status=500;
     value=Array.from({length:slope==='short'?94:95},(_,i)=>{
       const t=end-(95-i)*M;
       return [t,0,0,0,String(100+Math.max(0,i-79)*(Number(slope)||0)),0,t+M-1,'30000'];
     });
   }else throw Error(route);
   return {ok:status===200,status,json:async()=>value};
 }
 const ctx=vm.createContext({document,localStorage,fetch,Date:class extends Date{static now(){return now}},
   setTimeout(fn,ms){if(ms<=100){now+=ms;fn()}},setInterval(){},clearTimeout(){},URL,AbortController});
 vm.runInContext(code+"\nfor(const id of Object.keys(fields))$(id).value=fields[id][1];$('mode').value='now';",ctx);
 return {els,requested,data,ctx,async scan(pairs,options={},time=at){
   settings={pairs,...options};now=time+2600;requested.length=0;
   await vm.runInContext('scan(new AbortController().signal)',ctx);
   return JSON.parse(data.get(key)).log.at(-1);
 }};
}
const flat={AUSDT:0},more={...flat,BUSDT:.22},both={AUSDT:.14,BUSDT:.22};

test('complete, clipped and zero attempts survive reload with separate reasons',async()=>{
 const full=page(),part=page(),none=page();
 const a=await full.scan(flat),b=await part.scan(more,{budget:25}),c=await none.scan(flat,{budget:23});
 assert.deepEqual([a.status,b.status,c.status],['skip','skip','skip']);
 assert.deepEqual(part.requested,['AUSDT']);
 assert.deepEqual(b.coverage,{total:2,attempts:1,streamed:0,errors:0,usable:1,quoted:1});
 assert.equal(none.requested.length,0);
 assert.doesNotMatch(none.els.empty.textContent,/доступ/);
 for(const [p,reason] of [[full,/Полный охват · M1 1 из 1/],[part,/Неполный охват · M1 1 из 2 · вне прохода 1/],[none,/ни одна пара/]]){
   const restored=page(p.data.get(key));
   assert.match(restored.els.paperStatus.textContent,reason);
   assert.equal(restored.els.paperStatus.textContent,p.els.paperStatus.textContent);
 }
 const control=await page().scan(more);
 assert.equal(control.symbol,'BUSDT');
});
test('invalid 94 bars, HTTP 500 and missing book are distinguishable',async()=>{
 for(const [v,opts,msg,counts] of [
   ['short',{},/непригодных рядов 1/,[0,0,0]],
   ['error',{},/ошибок загрузки 1/,[1,0,0]],
   [.22,{noQuote:'AUSDT'},/нет свежих котировок/,[0,1,0]]
 ]){
   const p=page(),row=await p.scan({AUSDT:v},opts),c=row.coverage;
   assert.equal(row.status,'skip');
   assert.deepEqual([c.errors,c.usable,c.quoted],counts);
   assert.match(page(p.data.get(key)).els.paperStatus.textContent,msg);
 }
});
test('partial plan keeps original scope through entry, restart and settlement',async()=>{
 const full=await page().scan(both),p=page(),plan=await p.scan(both,{budget:25});
 assert.equal(full.symbol,'BUSDT');assert.equal(plan.symbol,'AUSDT');
 assert.equal(plan.coverage.total,2);
 const entry=await p.scan(flat,{},T+2*M);
 assert.equal(entry.status,'entered');assert.deepEqual(entry.coverage,plan.coverage);
 const q=page(p.data.get(key),T+5*M);
 const next=await q.scan(flat);
 assert.equal(next.coverage.total,1);
 const db=JSON.parse(q.data.get(key));
 assert.equal(db.log[0].status,'closed');assert.equal(db.log[0].net,-.14);
 assert.deepEqual(db.log[0].coverage,plan.coverage);
 const r=page(q.data.get(key),T+5*M);
 assert.match(r.els.paperRows.innerHTML,/Неполный охват · M1 1 из 2/);
 assert.match(r.els.paperStatus.textContent,/Полный охват · M1 1 из 1/);
});
test('expired decision also records input coverage',async()=>{
 const p=page(),row=await p.scan(more,{budget:25,late:60000});
 assert.equal(row.status,'stale');assert.equal(row.coverage.attempts,1);
 assert.match(page(p.data.get(key),T+M).els.paperStatus.textContent,/дольше минуты.*вне прохода 1/);
});
test('old rows have unknown coverage and impossible counters fail closed',async()=>{
 const p=page();await p.scan(both);
 const original=JSON.parse(p.data.get(key));
 for(const patch of [{total:1},{total:0},{attempts:3},{attempts:-1},{errors:1},{streamed:3},
    {usable:1},{quoted:1},{quoted:3},{errors:.5},{total:'2'},{extra:0},{streamed:undefined}]){
   const d=structuredClone(original);
   Object.assign(d.log[0].coverage,patch);
   const raw=JSON.stringify(d),q=page(raw);
   assert.match(q.els.paperTotals.textContent,/недоступны/);
   assert.equal(q.data.get(key),raw);
 }
 delete original.log[0].coverage;
 const legacy=page(JSON.stringify(original));
 assert.match(legacy.els.paperStatus.textContent,/охват неизвестен/);
 await legacy.scan(flat,{},T+5*M);
 assert.match(legacy.els.paperStatus.textContent,/ждём недостающую свечу.*охват неизвестен/);
 await legacy.scan({BUSDT:0},{},T+6*M);
 const reload=page(legacy.data.get(key),T+6*M);
 assert.match(reload.els.paperRows.innerHTML,/охват неизвестен/);
 assert.match(reload.els.paperStatus.textContent,/Полный охват/);
});
test('mixed stream and request count each alt once',async()=>{
 const p=page();await p.scan(flat);
 vm.runInContext(`feed.read=(s,t,prev)=>s==='AUSDT'?MinuteFeed.append(prev,
   {t:t-60000,T:t-1,x:true,i:'1m',c:'100',q:'30000'},t):null`,p.ctx);
 const row=await p.scan(more,{},T+M);
 assert.deepEqual(p.requested,['BUSDT']);
 assert.deepEqual(row.coverage,{total:2,attempts:2,streamed:1,errors:0,usable:2,quoted:2});
 assert.equal(row.symbol,'BUSDT');
 assert.match(page(p.data.get(key),T+M).els.paperStatus.textContent,/Полный охват/);
});

test('selection and coverage agree with independent exchange counts across 288 combinations',async()=>{
let n=0;
for(const a of [0,.14,'short','error'])for(const b of [0,.22,'short','error'])
for(const budget of [23,25,1200])for(const noQuote of [undefined,'AUSDT','BUSDT'])
for(const pin of [true,false]){
 const p=page();if(pin)vm.runInContext("pins.add('BUSDT')",p.ctx);
 const pairs={AUSDT:a,BUSDT:b},row=await p.scan(pairs,{budget,noQuote});
 const order=pin?['BUSDT','AUSDT']:['AUSDT','BUSDT'],req=order.slice(0,budget===23?0:budget===25?1:2);
 const ok=req.filter(s=>typeof pairs[s]==='number'),quoted=ok.filter(s=>s!==noQuote),eligible=quoted.filter(s=>pairs[s]>0);
 assert.deepEqual(p.requested,req);
 assert.deepEqual(row.coverage,{total:2,attempts:req.length,streamed:0,errors:req.filter(s=>pairs[s]==='error').length,usable:ok.length,quoted:quoted.length});
 assert.equal(row.symbol,eligible.includes('BUSDT')?'BUSDT':eligible[0]);
 const reload=page(p.data.get(key));
 assert.equal(reload.els.paperStatus.textContent,p.els.paperStatus.textContent);
 assert.equal(reload.els.paperStatus.textContent.includes('Полный охват'),quoted.length===2);
 n++;
}
assert.equal(n,288);
});
