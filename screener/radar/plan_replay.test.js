'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const select='enot-paper-selection-v1',alt='enot-paper-alternative-v1';
const read=(store,k)=>JSON.parse(store.get(k));
const open=(store,minute)=>page(null,T+minute*M,store,{bundle:true});

// The tape exists before the first scan. The request itself must enforce
// the cut, even if the fixture could serve data beyond that minute.
function price(symbol,i,side,outcome){
 if(symbol==='BTCUSDT')return 100;
 const leader=symbol==='AUSDT';
 const s=leader?side:-side;
 if(i<=0)return 100+s*Math.max(0,15+i)*(leader ? .20 : .12);
 return 100+s*(i<=2?0:outcome*(leader?2:-1));
}
async function pass(store,d,side,outcome,missing=false){
 const p=open(store,d),fetch=p.ctx.fetch,requests=[];
 p.ctx.fetch=async address=>{
   const url=new URL(address),resp=await fetch(address);
   if(!url.pathname.endsWith('/klines'))return resp;
   const symbol=url.searchParams.get('symbol'),rows=await resp.json();
   requests.push([symbol,url.searchParams.get('endTime'),url.searchParams.get('limit')]);
   for(const row of rows)row[4]=price(symbol,(row[6]+1-T)/M,side,outcome).toFixed(2);
   return {...resp,json:async()=>rows};
 };
 await p.scan({AUSDT:missing?'short':0,BUSDT:0},{},T+d*M);
 assert.deepEqual(requests.sort(),['AUSDT','BTCUSDT','BUSDT'].map(s=>[s,String(T+d*M-1),'95']));
 const copy=new Map(store),restored=open(store,d);
 assert.deepEqual(store,copy);
 for(const id of ['paperRows','paperStatus','paperTotals','altSummary']){
   const field=id==='paperRows'?'innerHTML':'textContent';
   assert.equal(restored.els[id][field],p.els[id][field],id);
 }
 return restored.els.paperRows.innerHTML;
}
const first=store=>read(store,key).log[0];
const ranked=store=>read(store,select).records[0];
const second=store=>read(store,alt).records[0];
async function start(side,outcome){
 const store=new Map(),html=await pass(store,0,side,outcome),x=first(store);
 assert.equal(x.status,'planned');
 assert.deepEqual([x.symbol,x.side,x.T,x.entryAt,x.exitAt],['AUSDT',side,T,T+2*M,T+5*M]);
 for(const k of ['entry','exit','net'])assert.ok(!(k in x));
 assert.equal(read(store,select).training_eligible,false);
 assert.equal(read(store,alt).training_eligible,false);
 assert.deepEqual(ranked(store).top.map(x=>[x.symbol,x.side]),[['AUSDT',side],['BUSDT',-side]]);
 assert.equal(second(store).entry,null);
 assert.equal(second(store).exit,null);
 assert.match(html,/План записан/);
 return {store,html};
}
function unchanged(store,initial){
 const x=first(store);
 for(const [k,value] of Object.entries(first(initial))){
   if(k!=='status')assert.deepEqual(x[k],value,k);
 }
 assert.deepEqual(ranked(store),ranked(initial));
}
for(const side of [1,-1]){
 test('bundle keeps an identical plan across two opposite futures, side '+side,async()=>{
   const positive=await start(side,1),negative=await start(side,-1);
   assert.deepEqual(positive,negative);
   const initial=new Map(positive.store);
   for(const [outcome,{store}] of [[1,positive],[-1,negative]]){
     await pass(store,2,side,outcome);
     assert.equal(first(store).status,'entered');
     assert.equal(first(store).entry,100);
     assert.ok(!('exit' in first(store)));
     unchanged(store,initial);
     const html=await pass(store,5,side,outcome);
     unchanged(store,initial);
     const x=first(store),exit=100+2*side*outcome;
     assert.equal(x.status,'closed');
     assert.equal(x.exit,exit);
     const net=2*outcome-(100+exit)*.0007;
     assert.ok(Math.abs(x.net-net)<1e-12);
     assert.equal(second(store).exit.price,100+side*outcome);
     assert.match(html,/Итог/);
   }
 });
 test('bundle leaves a missing entry unresolved until a new scan, side '+side,async()=>{
   const {store}=await start(side,1),initial=new Map(store);
   await pass(store,2,side,1,true);
   await pass(store,5,side,1,true);
   assert.equal(first(store).status,'planned');
   assert.equal(second(store).exit.price,100+side);
   const before=new Map(store);
   assert.match(open(store,97).els.paperRows.innerHTML,/Нужен новый проход/);
   assert.deepEqual(store,before);
   const html=await pass(store,97,side,1);
   unchanged(store,initial);
   const x=first(store);
   assert.equal(x.status,'gap');
   for(const k of ['entry','exit','net'])assert.ok(!(k in x));
   assert.match(html,/Нет данных/);
 });
 test('last recoverable minute preserves delayed observation, side '+side,async()=>{
   const {store}=await start(side,1),initial=new Map(store);
   await pass(store,2,side,1,true);
   await pass(store,5,side,1,true);
   await pass(store,96,side,1);
   unchanged(store,initial);
   const x=first(store);
   assert.equal(x.status,'closed');
   assert.equal(x.entryAudit.first.T,T+96*M);
   assert.equal(x.entryAudit.first.source,'rest');
   assert.equal(x.entry,100);
   assert.equal(x.exit,100+side*2);
   assert.equal(read(store,key).log[1].T,T+96*M);
 });
}

test('a flat prefix remains a skip after reload',async()=>{
 const store=new Map();
 await pass(store,0,0,1);
 const x=first(store);
 assert.equal(x.status,'skip');
 assert.equal(x.eligible,0);
 assert.equal(read(store,'enot-paper-exclusions-v1').records[0].counts.motion,2);
 for(const k of ['symbol','entry','exit','net'])assert.ok(!(k in x));
});
