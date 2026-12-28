'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),vm=require('node:vm'),assert=require('node:assert/strict');
const start=T+2600,runs='enot-paper-runs-v1';
const limited=(status,sec)=>({ok:false,status,headers:{get:n=>n==='Retry-After'?String(sec):null}});
function tab(data,elapsed=0){
 const p=page(null,T+elapsed,data),run=s=>vm.runInContext(s,p.ctx),calls=[];
 const orig=p.ctx.fetch;
 let responses=[];
 p.ctx.fetch=async url=>{
   calls.push(new URL(url).pathname.split('/').at(-1));
   return responses.shift()??orig(url);
 };
 const at=n=>p.configure({AUSDT:.35},{},T+n);
 const click=async(n,...replies)=>{
   calls.length=0;at(n);responses=replies;
   p.els.run.onclick();
   await run('cycle()');
   return calls.length;
 };
 return {...p,run,at,calls,click,msg:()=>p.els.msg.textContent};
}

const prefix='enot-radar-pause-v1:';
const records=d=>[...d.keys()].filter(k=>k.startsWith(prefix));
test('418 and 429 protect a reload, an existing peer and the original tab up to the exact deadline',async()=>{
 for(const [status,sec] of [[418,1800],[429,600]]){
   const data=new Map(),peer=tab(data),p=tab(data),end=sec*1000;
   assert.equal(await p.click(0,limited(status,sec)),2);
   const before=new Map(data),saved=JSON.parse(data.get(runs)).events;
   assert.equal(saved.length,1);
   assert.equal(saved[0].http,status);assert.equal(saved[0].outcome,'limit');
   assert.equal(data.has(key),false);
   for(const elapsed of [2000,60000,end-1]){
     const reload=tab(data,elapsed);
     assert.match(reload.msg(),/Пауза до/);
     for(const t of [p,peer,reload]){
       assert.equal(await t.click(elapsed),0);
       assert.equal(t.msg(),p.run('requestPause.notice()'));
       assert.equal(t.run('cooldown'),start+end);
     }
     assert.deepEqual(data,before);
   }
   const fresh=tab(data,end);
   assert.equal(await fresh.click(end),5);
   assert.equal(JSON.parse(data.get(key)).log.length,1);
   assert.equal(JSON.parse(data.get(runs)).events.length,2);
 }
});
test('two delivered limits never shorten the deadline or display the shorter pause',async()=>{
 for(const sec of [[600,130],[130,600]]){
   const data=new Map(),p=tab(data);
   await p.click(0,...sec.map(n=>limited(429,n)));
   assert.equal(p.run('cooldown'),start+600000);
   assert.equal(p.msg(),p.run('kyivExact(cooldown)').replace(/^/,'Пауза до ')+' по Киеву.');
   assert.equal(await p.click(131000),0);
   const copy=tab(data,131000);
   assert.equal(await copy.click(599999),0);
   assert.equal(await copy.click(600000,limited(418,180)),2);
   assert.equal(records(data).length,1);
   assert.equal(copy.run('cooldown'),start+780000);
 }
});
test('a pause from a peer blocks an in-progress scan before another request',async()=>{
 const data=new Map(),p=tab(data),peer=tab(data);
 const fetch=p.ctx.fetch;
 p.ctx.fetch=async url=>{
   const response=await fetch(url);
   if(url.includes('BTCUSDT'))await peer.click(0,limited(418,600));
   return response;
 };
 assert.equal(await p.click(0),3);
 assert.deepEqual(p.calls,['exchangeInfo','time','klines']);
 assert.equal(p.run('running'),false);
 assert.match(p.msg(),/Пауза до/);
 assert.equal(data.has(key),false);
 const event=JSON.parse(data.get(runs)).events.at(-1);
 assert.equal(event.outcome,'cooldown');assert.equal(event.http,null);
 assert.equal(tab(data).els.runWarning.textContent,'');
});
test('blocked storage preserves the current pause, a broken marker does not extend forever',async()=>{
 const data=new Map(),p=tab(data),storage=p.ctx.localStorage,save=storage.setItem;
 storage.setItem=(k,v)=>{if(k.startsWith(prefix))throw Error('quota');save(k,v)};
 await p.click(0,limited(429,900));
 assert.match(p.els.pauseWarning.textContent,/не сохранена/);
 assert.equal(await p.click(140000),0);
 storage.key=()=>{throw Error('denied')};
 assert.equal(await p.click(899999),0);
 assert.match(p.els.pauseWarning.textContent,/прочесть/);
 const broken=new Map([[prefix+'bad','{']]),q=tab(broken);
 assert.equal(await q.click(119999),0);
 assert.equal(await q.click(120000),5);
 assert.equal(broken.get(prefix+'bad'),'{');
});
test('minimum, fractional delay and explicit HTTP date stay separate from the local paper history',async()=>{
 for(const [value,ms] of [['1',120000],['broken',120000],['121.25',121250],
   [new Date(start+600400).toUTCString(),600400]]){
   const data=new Map(),p=tab(data);
   await p.click(0,limited(429,value));
   assert.equal(p.run('cooldown'),start+ms);
   const q=tab(data,ms-1);
   assert.equal(await q.click(ms-1),0);
   assert.equal(q.run('cooldown'),start+ms);
   q.at(ms);q.run('requestPause.expire()');
   assert.match(q.msg(),/Пауза завершена/);
   assert.equal(data.has(key),false);
 }
});

test('storage events stop a scheduled pass, even if the longer record is followed by a shorter one',async()=>{
 const data=new Map(),p=tab(data),peer=tab(data);
 p.els.run.onclick();
 assert.equal(p.run('running'),true);
 await peer.click(0,limited(418,600));
 const notify=k=>p.ctx.document.dispatchEvent({type:'storage',key:k,newValue:data.get(k)});
 notify(records(data)[0]);
 assert.equal(p.run('running'),false);
 assert.equal(p.msg(),peer.msg());
 const short=prefix+(start+130000);
 data.set(short,JSON.stringify({at:start,until:start+130000,http:429}));
 notify(short);
 assert.equal(p.msg(),peer.msg());
 assert.equal(await p.click(131000),0);
 assert.equal(await tab(data,131000).click(131000),0);
 assert.equal(JSON.parse(data.get(runs)).events.length,1);
});
test('a backward clock shift warns and cannot cancel the saved deadline',async()=>{
 const data=new Map(),p=tab(data);
 await p.click(0,limited(429,600));
 const q=tab(data,-2*M);
 assert.match(q.els.pauseWarning.textContent,/часы/);
 assert.equal(await q.click(-2*M),0);
 assert.equal(await q.click(600000-1),0);
 assert.equal(await q.click(600000),5);
});
