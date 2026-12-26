'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
const A='AUSDT',B='BUSDT',sourceKey='enot-paper-plan-sources-v1',selection='enot-paper-selection-v1';
const dataAt=(data,k)=>JSON.parse(data.get(k));
const price=(s,i)=>(100+Math.max(0,i+15)*(s===A ? .4 : .18)).toFixed(2);
const volume=i=>i===0?'30000':'19900';
function file(p,id){
 let body;
 p.ctx.Blob=class{constructor(parts){body=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return body;
}
async function mixed(stream,options={},before=()=>{},pairs={AUSDT:0,BUSDT:0}){
 const data=new Map(),p=page(null,T-M,data,options),original=p.ctx.fetch;
 let socket;
 p.ctx.WebSocket=class{constructor(){socket=this;this.readyState=1}send(){}close(){}};
 p.ctx.fetch=async url=>{
   const response=await original(url),s=new URL(url).searchParams.get('symbol');
   if(!Object.hasOwn(pairs,s))return response;
   const bars=await response.json();
   for(const row of bars){
     const i=(row[6]+1-T)/M;
     row[4]=price(s,i);row[7]=volume(i);
   }
   return {...response,json:async()=>bars};
 };
 assert.equal((await p.scan(pairs,{},T-M)).status,'skip');
 for(const s of stream){
   const k={s,i:'1m',t:T-M,T:T-1,x:true,c:price(s,0),q:volume(0)};
   socket.onmessage({data:JSON.stringify({e:'kline',s,k})});
 }
 before(p);
 vm.runInContext('const savePlan=paperUI.record;paperUI.record=s=>{globalThis.used=[...s.streamSymbols];return savePlan(s)}',p.ctx);
 const row=await p.scan(pairs,{},T);
 assert.deepEqual([...p.ctx.used].sort(),stream.slice().sort());
 assert.deepEqual(p.requested.sort(),Object.keys(pairs).filter(s=>!stream.includes(s)).sort());
 assert.equal(row.status,'planned');
 assert.equal(row.symbol,A);
 assert.equal(row.coverage.streamed,stream.length);
 assert.equal(row.coverage.usable,Object.keys(pairs).length);
 return p;
}

const reload=p=>page(null,T,new Map(p.data),{bundle:true});
test('swapping feeds changes only the plan source evidence, surviving reload and export',async()=>{
 const one=await mixed([A],{bundle:true}),two=await mixed([B],{bundle:true});
 assert.deepEqual([...one.data].filter(([k,v])=>two.data.get(k)!==v).map(([k])=>k),[sourceKey]);
 const p=reload(one),q=reload(two);
 for(const id of ['paperFile','selectionFile','altFile','quoteFile','exclusionFile']){
   assert.equal(file(p,id),file(q,id));
 }
 for(const [app,a,b] of [[p,'stream','rest'],[q,'rest','stream']]){
   const db=dataAt(app.data,sourceKey),plan=dataAt(app.data,key).log.at(-1);
   assert.equal(db.training_eligible,false);
   assert.deepEqual(db.records,[{T,now:plan.now,top:[{symbol:A,source:a},{symbol:B,source:b}]}]);
   assert.equal(file(app,'planSourcesFile'),app.data.get(sourceKey));
   assert.equal(app.els.planSourcesWarning.textContent,'');
   for(const {symbol,source} of db.records[0].top)
     assert.ok(app.els.paperRows.innerHTML.includes(symbol+' '+(source==='stream'?'поток':'REST')));
   const old=app.data.get(sourceKey);
   await app.scan({AUSDT:.3,BUSDT:.2},{},T+2*M);
   assert.equal(app.data.get(sourceKey),old);
   await app.scan({AUSDT:.3,BUSDT:.2},{},T+5*M);
   assert.deepEqual(dataAt(app.data,sourceKey).records[0],db.records[0]);
   assert.equal(dataAt(app.data,key).log[1].status,'closed');
   assert.equal(page(null,T+5*M,app.data).els.planSourcesWarning.textContent,'');
 }
});
test('old plans: infer only uniform coverage and never write a guessed record',async()=>{
 for(const [stream,label] of [[[],'REST для всех'],[[A,B],'поток для всех'],[[B],'источник неизвестен']]){
   const p=await mixed(stream);
   p.data.delete(sourceKey);
   const q=reload(p);
   assert.ok(q.els.paperRows.innerHTML.includes(label));
   assert.ok(q.els.planSourcesFile.disabled);
   assert.deepEqual(q.data,p.data);
 }
 const only=await mixed([A],{},()=>{},{AUSDT:0});
 assert.deepEqual(dataAt(only.data,sourceKey).records[0].top,[{symbol:A,source:'stream'}]);
 assert.match(reload(only).els.paperRows.innerHTML,/AUSDT поток/);
});
test('source damage cannot rewrite the selection or silently route a different symbol',async()=>{
 const p=await mixed([B]);
 for(const mutate of [d=>d.training_eligible=true,d=>d.records.push(d.records[0]),
   (_,x)=>x.T+=M,(_,x)=>x.now++,(_,x)=>x.top.reverse(),(_,x)=>x.top.pop(),
   (_,x)=>x.top[0].source='stream',(_,x)=>x.top[1].source='rest',(_,x)=>x.top[0].source='unknown',
   (_,x)=>x.top[0].symbol='CUSDT',(_,x)=>x.extra=true]){
   const data=new Map(p.data),db=dataAt(data,sourceKey);
   mutate(db,db.records[0]);
   data.set(sourceKey,JSON.stringify(db));
   const q=reload({data});
   assert.ok(q.els.planSourcesFile.disabled);
   assert.match(q.els.planSourcesWarning.textContent,/сверить/);
   assert.match(q.els.paperRows.innerHTML,/источник неизвестен/);
   assert.equal(file(q,'selectionFile'),p.data.get(selection));
   assert.equal(file(q,'paperFile'),p.data.get(key));
   await q.scan({AUSDT:.4,BUSDT:.3},{},T+5*M);
   assert.equal(q.data.get(sourceKey),data.get(sourceKey));
 }
});
test('failed or competing source write leaves plan and local download usable',async()=>{
 for(const mode of ['quota','conflict']){
   const p=await mixed([A],{},app=>{
     const put=app.ctx.localStorage.setItem;
     if(mode==='conflict')app.data.set(sourceKey,'foreign');
     else app.ctx.localStorage.setItem=(k,v)=>{if(k===sourceKey)throw Error('quota');put(k,v)};
   });
   assert.match(p.els.planSourcesWarning.textContent,/не сохранены/);
   assert.equal(p.data.get(sourceKey),mode==='quota'?undefined:'foreign');
   assert.equal(JSON.parse(file(p,'planSourcesFile')).records[0].top[0].source,'stream');
   assert.equal(dataAt(p.data,key).log.at(-1).status,'planned');
   assert.match(reload(p).els.paperRows.innerHTML,/источник неизвестен/);
 }
});
test('the last 128 plan source records survive rotation and restart',async()=>{
 const p=page(null,T,new Map());
 for(let i=0;i<130;i++)await p.scan({AUSDT:.4,BUSDT:.2},{},T+i*5*M);
 const records=dataAt(p.data,sourceKey).records;
 assert.equal(records.length,128);
 assert.equal(records[0].T,T+10*M);
 assert.equal(records.at(-1).T,T+645*M);
 const q=page(null,T+645*M,p.data);
 assert.equal(q.els.planSourcesWarning.textContent,'');
 assert.equal(file(q,'planSourcesFile'),p.data.get(sourceKey));
});
