'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
const {page,T,M,key}=require('./scan_fixture.js');
const runs='enot-paper-runs-v1';
const events=p=>JSON.parse(p.data.get(runs)).events;
function setup(storage=new Map(),at=T){
 const p=page(null,at,storage),run=js=>vm.runInContext(js,p.ctx);
 const orig=p.ctx.fetch;
 let mode;
 p.ctx.fetch=async(url,options)=>{
   const u=new URL(url),symbol=u.searchParams.get('symbol'),book=u.pathname.endsWith('/bookTicker');
   const result=await orig(url,options);
   if(mode==='btc'&&symbol==='BTCUSDT')return {...result,json:async()=>(await result.json()).slice(1)};
   if((mode==='altStop'&&symbol==='AUSDT')||(mode==='quoteStop'&&book)){
     run('toggle()');options.signal.throwIfAborted();
   }
   if(book&&(mode==='quote'||mode==='limit'))return {ok:false,status:mode==='limit'?429:500,headers:{get:()=>null}};
   return result;
 };
 async function tick(n,kind='ok',candidate=false){
   mode=kind;
   p.configure(candidate?{AUSDT:0,BUSDT:.22}:{AUSDT:n===0?.14:0},{closes:{2:102,5:102.5}},T+n*M);
   if(kind==='pause')return run('toggle()');
   if(!run('running'))run('toggle()');
   await run('cycle()');
 }
 return {...p,tick,run};
}
async function scenario(mode,end=6,reload=false,candidate=false){
 let p=setup();
 for(let n=0;n<=4;n++)await p.tick(n);
 const before=p.data.get(key);
 await p.tick(5,mode,candidate);
 const atStop=p.data.get(key),message=p.els.msg.textContent;
 if(reload)p=setup(p.data,T+end*M);
 await p.tick(end,'ok',candidate);
 const raw=p.data.get(key);
 return {p,before,atStop,message,raw,log:JSON.parse(raw).log};
}

test('five interruptions leave separate evidence without inventing a decision or moving the exit',async()=>{
 const results={
   pause:['idle','user',null],btc:['btc','btc_short',null],quote:['quotes','error',500],
   altStop:['alts','user',null],quoteStop:['quotes','user',null]
 };
 for(const candidate of [false,true]){
   const control=await scenario('ok',6,false,candidate);
   assert.equal(control.log[1].T,T+5*M);
   assert.deepEqual(control.log.map(x=>x.status),candidate?['closed','planned']:['closed','skip','skip']);
   let original;
   for(const [mode,expected] of Object.entries(results))for(const reload of [true,false]){
     const r=await scenario(mode,6,reload,candidate);
     assert.equal(r.before,r.atStop);
     original??=r.raw;assert.equal(r.raw,original);
     assert.deepEqual(r.log.map(x=>x.status),['closed',candidate?'planned':'skip']);
     assert.equal(r.log[0].exit,102.5);assert.equal(r.log[0].net,control.log[0].net);
     assert.equal(r.log[1].T,T+6*M);
     const records=events(r.p),e=records[5];
     assert.equal(records.length,7);assert.equal(records[6].outcome,'accepted');
     assert.deepEqual([e.stage,e.outcome,e.http],expected);
     assert.equal(e.T,mode==='pause'?null:T+5*M);
     const q=setup(r.p.data,T+6*M);
     assert.equal(q.els.runWarning.textContent,'');
     assert.match(q.els.runCounts.textContent,mode==='pause'?/прервано 0 · пауз 1/:/прервано 1 · пауз 0/);
     assert.equal(q.els.runRecent.textContent,r.p.els.runRecent.textContent);
   }
 }
});
test('last recoverable minute and gap have the same boundary with or without a request',async()=>{
 for(const end of [99,100]){
   const a=await scenario('pause',end,true),b=await scenario('quote',end,true);
   assert.equal(a.raw,b.raw);
   assert.equal(a.log[0].status,end===99?'closed':'gap');
   assert.notDeepEqual(events(a.p),events(b.p));
 }
});
test('rate limit records one code and the existing cooldown blocks an immediate second start',async()=>{
 const p=setup();await p.tick(0,'limit');
 const e=events(p)[0];
 assert.deepEqual([e.stage,e.outcome,e.http],['quotes','limit',429]);
 assert.equal(p.run('running'),false);assert.equal(p.data.has(key),false);
 p.run('toggle()');assert.equal(p.run('running'),false);
 assert.equal(events(p).length,1);assert.match(p.els.msg.textContent,/Пауза/);
});
test('storage errors, conflicting tab and malformed trace cannot overwrite each other or suppress a plan',async()=>{
 const bad=JSON.stringify({v:1,training_eligible:false,through:1,events:[{id:1}]});
 for(const kind of ['write','other','malformed']){
   const data=new Map();
   if(kind==='malformed')data.set(runs,bad);
   const p=setup(data);
   if(kind==='write'){
     const store=p.ctx.localStorage,save=store.setItem;
     store.setItem=(k,v)=>{if(k===runs)throw Error('quota');save(k,v)};
   }
   if(kind==='other')data.set(runs,'external');
   const old=data.get(runs);
   await p.tick(0);
   assert.equal(data.get(runs),old);assert.match(p.els.runWarning.textContent,/только в этой вкладке/);
   assert.equal(JSON.parse(data.get(key)).log[0].status,'planned');
 }
});
test('unfinished scan remains unknown on reload, without claiming a crash or a second trade',async()=>{
 const p=setup();
 p.run('runHistory.start();runHistory.progress("quotes",'+T+')');
 const raw=p.data.get(runs),q=setup(p.data,T+M);
 assert.equal(q.data.get(runs),raw);assert.match(q.els.runCounts.textContent,/без завершения 1/);
 assert.equal(q.data.has(key),false);
 await q.tick(1);assert.deepEqual(events(q).map(e=>e.outcome),['pending','accepted']);
 assert.equal(JSON.parse(q.data.get(key)).log.length,1);
});
test('bounded history exports exactly retained events without decision data',async()=>{
 const p=setup();
 p.run('for(let i=0;i<260;i++)runHistory.stop("panel")');
 const q=setup(p.data);
 assert.equal(q.els.runWarning.textContent,'');
 let file;
 q.ctx.Blob=Blob;q.ctx.URL={createObjectURL(b){file=b;return 'local'}};
 q.ctx.document.createElement=()=>({click(){}});
 q.els.runExport.onclick();
 const db=JSON.parse(await file.text());
 assert.equal(db.training_eligible,false);
 assert.deepEqual(db,JSON.parse(p.data.get(runs)));
 assert.equal(db.through,260);assert.equal(db.events.length,256);
 assert.equal(db.events[0].id,5);assert.equal(db.events.at(-1).id,260);
 assert.equal(p.data.has(key),false);
});
test('setup failure has no invented exchange time, duplicate snapshots are not new decisions',async()=>{
 const p=setup();
 p.ctx.fetch=async()=>{throw new TypeError('network')};
 await p.tick(0);assert.equal(p.data.has(key),false);
 assert.deepEqual(events(p).map(e=>[e.stage,e.T,e.outcome]),[['setup',null,'error']]);
 const q=setup();await q.tick(0);
 const before=q.data.get(key),r=setup(q.data);
 await r.tick(0);assert.equal(r.data.get(key),before);
 assert.deepEqual(events(r).map(e=>e.outcome),['accepted','ignored']);
});

test('hiding the tab while quotes are loading produces exactly one interruption',async()=>{
 const p=setup(),fetch=p.ctx.fetch;
 p.ctx.fetch=async(url,options)=>{
   if(url.endsWith('/bookTicker')){
     const doc=p.ctx.document;
     doc.hidden=true;doc.dispatchEvent({type:'visibilitychange'});
     options.signal.throwIfAborted();
   }
   return fetch(url,options);
 };
 await p.tick(0);
 assert.deepEqual(events(p).map(e=>[e.stage,e.outcome]),[['quotes','hidden']]);
 assert.equal(p.data.has(key),false);
});
test('expired data aborts before the decision, unlike a slow but accepted stale pass',async()=>{
 for(const late of [60000,90000]){
   const p=setup();p.configure({AUSDT:.14},{late});
   p.run('toggle()');await p.run('cycle()');
   if(late===60000){
     assert.equal(events(p)[0].outcome,'accepted');
     assert.equal(JSON.parse(p.data.get(key)).log[0].status,'stale');
   }else{
     assert.equal(events(p)[0].outcome,'expired');assert.equal(p.data.has(key),false);
   }
 }
});
