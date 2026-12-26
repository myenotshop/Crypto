'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const closes='enot-paper-plan-closes-v1',selection='enot-paper-selection-v1';
const read=(p,k)=>JSON.parse(p.data.get(k));
const A='AUSDT',B='BUSDT';
function file(p,id){
 let data;
 p.ctx.Blob=class{constructor(parts){data=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return data;
}
async function trial({a=1,b=1,last='100.00000000',side=1,bundle=false,before=()=>{}}={}){
 const p=page(null,T,new Map(),{bundle}),old=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const r=await old(url),s=new URL(url).searchParams.get('symbol');
   if(![A,B].includes(s))return r;
   const bars=await r.json(),factor=s===A?a:b;
   for(const [i,row] of bars.entries()){
     row[4]=(factor*(100-side*Math.min(15,94-i)*(s===A?0.7:0.6))).toFixed(8);
   }
   if(s===B&&b===1)bars.at(-1)[4]=last;
   return {...r,json:async()=>bars};
 };
 before(p);
 const x=await p.scan({AUSDT:0,BUSDT:0});
 assert.deepEqual([x.status,x.symbol,x.side,x.eligible],['planned',A,side,2]);
 assert.equal(read(p,selection).records[0].ties,2);
 const q=page(null,T,new Map(p.data),{bundle});
 assert.deepEqual(p.data,q.data);
 return q;
}

const text=p=>p.els.planClosesRecent.textContent;
const reload=p=>page(null,T,new Map(p.data),{bundle:true});
test('distinct M1 closes at the same score survive offline restart and export',async()=>{
 const p=await trial({bundle:true});
 for(const opt of [{last:'100.005'},{a:2,b:4},{a:1.00009,b:1.00009}]){
   const q=await trial({...opt,bundle:true});
   assert.deepEqual([...q.data].filter(([k,v])=>p.data.get(k)!==v).map(([k])=>k),[closes]);
   for(const id of ['paperFile','selectionFile','planSourcesFile','altFile','quoteFile']){
     assert.equal(file(p,id),file(q,id));
   }
   const snapshot=read(q,closes),row=read(q,key).log[0];
   assert.equal(snapshot.training_eligible,false);
   assert.equal(file(q,'planClosesFile'),q.data.get(closes));
   assert.deepEqual(snapshot.records,[{T,now:row.now,top:[
     {symbol:A,close:(100*(opt.a||1)).toFixed(8)},
     {symbol:B,close:opt.last||(100*opt.b).toFixed(8)}]}]);
   assert.notEqual(text(q),text(p));
   assert.equal(text(q),text(reload(q)));
   assert.ok(!('entry' in row));
 }
});
test('initial close is not a fill, later entry and exit cannot overwrite it',async()=>{
 const raw='100.0000000000000000001';
 const q=await trial({side:-1,last:raw});
 assert.ok(text(q).includes('BUSDT '+raw));
 const original=read(q,closes).records[0];
 for(const d of [2,5])await q.scan({AUSDT:0,BUSDT:0},{closes:{0:501,2:97,5:96}},T+d*M);
 const loaded=page(null,T+5*M,new Map(q.data));
 assert.deepEqual(read(loaded,closes).records[0],original);
 assert.ok(text(loaded).includes('BUSDT '+raw));
 assert.equal(read(loaded,key).log[0].entry,97);
 assert.equal(read(loaded,key).log[0].exit,96);
});
test('a streamed final close keeps its source string, including sub-Number precision',async()=>{
 let socket;
 const Socket=class{constructor(){socket=this;this.readyState=1}send(){}close(){}};
 const c='105.000000000000000001',s=A;
 // Build enough previous movement without admitting a plan before T.
 const p=page(null,T-M,new Map(),{bundle:true});
 p.ctx.WebSocket=Socket;
 await p.scan({AUSDT:.3},{noQuote:A},T-M);
 socket.onmessage({data:JSON.stringify({e:'kline',s,k:{s,i:'1m',t:T-M,T:T-1,x:true,c,q:'30000'}})});
 const x=await p.scan({AUSDT:0},{},T);
 assert.equal(x.status,'planned');
 assert.deepEqual(p.requested,[]);
 assert.deepEqual(read(reload(p),closes).records[0].top,[{symbol:A,close:c}]);
});
test('legacy and damaged evidence never guess a price or corrupt the plan',async()=>{
 const p=await trial(),old=new Map(p.data);
 old.delete(closes);
 const legacy=page(null,T,old);
 assert.match(text(legacy),/цена при выборе неизвестна/);
 assert.equal(old.has(closes),false);
 assert.equal(legacy.els.planClosesFile.disabled,true);
 for(const change of [x=>x.now++,x=>x.T+=M,x=>x.top.reverse(),x=>x.top.pop(),
   ...[0,Infinity,'0','bad','1e2','',null,true,{},[]].map(v=>x=>x.top[0].close=v)]){
   const db=read(p,closes),data=new Map(p.data);
   change(db.records[0]);
   data.set(closes,JSON.stringify(db));
   const q=page(null,T,new Map(data));
   assert.deepEqual(q.data,data);
   assert.match(text(q),/цена при выборе неизвестна/);
   assert.match(q.els.planClosesWarning.textContent,/сверить/);
   assert.equal(q.els.planSourcesWarning.textContent,'');
   assert.equal(file(q,'paperFile'),p.data.get(key));
   await q.scan({AUSDT:.7,BUSDT:.6},{},T+5*M);
   assert.equal(q.data.get(closes),data.get(closes));
 }
});
test('a quota failure keeps the live close exportable and old keys usable',async()=>{
 let live;
 const restored=await trial({before:p=>{
   live=p;
   const write=p.ctx.localStorage.setItem;
   p.ctx.localStorage.setItem=(k,v)=>{if(k===closes)throw Error('quota');write(k,v)};
 }});
 assert.match(live.els.planClosesWarning.textContent,/не сохранены/);
 assert.equal(JSON.parse(file(live,'planClosesFile')).records.length,1);
 assert.match(text(restored),/цена при выборе неизвестна/);
 assert.equal(restored.els.planSourcesWarning.textContent,'');
 assert.equal(read(restored,key).log[0].status,'planned');
});
test('bounded close snapshots retain the last 128 plans in order',async()=>{
 const p=page(null,T,new Map());
 for(let i=0;i<130;i++)await p.scan({AUSDT:.4,BUSDT:.2},{},T+i*5*M);
 const loaded=page(null,T+645*M,p.data);
 const rows=read(loaded,closes).records;
 assert.equal(rows.length,128);
 assert.equal(rows[0].T,T+10*M);
 assert.equal(rows.at(-1).T,T+645*M);
 assert.equal(text(loaded).split('\n').length,5);
 assert.equal(loaded.els.planClosesWarning.textContent,'');
});
