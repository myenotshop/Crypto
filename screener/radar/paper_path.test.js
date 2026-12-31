'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const {page,T,M,key}=require('./scan_fixture.js');
const pathKey='enot-paper-path-v1';
const read=(p,k=key)=>JSON.parse(p.data.get(k));
const open=(at=0,data=new Map())=>page(null,T+at*M,data,{bundle:true});
const reload=(p,at=6)=>open(at,new Map(p.data));
function tape(p,side=1,deep=true){
 const base=p.ctx.fetch;
 const path=[3,3,3,deep?1:3.05,deep ? .5 : 3.1,3.3];
 p.ctx.fetch=async url=>{
   const r=await base(url),s=new URL(url).searchParams.get('symbol');
   if(!['AUSDT','BUSDT'].includes(s))return r;
   const bars=await r.json();
   for(const bar of bars){
     const i=(bar[6]+1-T)/M;
     const delta=i<0?Math.max(0,15+i)/5:path[Math.min(5,i)];
     bar[4]=(100+side*delta*(s==='AUSDT'?1:.6)).toFixed(4);
     bar[7]=i>0?'100':'25000';
   }
   return {...r,json:async()=>bars};
 };
 return p;
}
const step=(p,n,a=0)=>p.scan({AUSDT:a,BUSDT:0},{},T+n*M);
async function run(side,deep,steps=[0,1,2,3,4,5,6]){
 const p=tape(open(),side,deep);
 for(const n of steps)await step(p,n);
 return reload(p,steps.at(-1));
}
function file(p,id){
 let data;
 p.ctx.Blob=class{constructor(parts){data=parts.join('')}};
 p.ctx.URL=class extends URL{static createObjectURL(){return 'blob:fixture'}};
 p.ctx.document.createElement=()=>({click(){}});
 p.els[id].onclick();
 return data;
}

const points=p=>read(p,pathKey).records[0].points;
const detail=p=>p.els.pathRecent.textContent;
for(const side of [1,-1])test('same net, distinct intermediate closes after offline restart, side '+side,async()=>{
 const calm=await run(side,false),deep=await run(side,true);
 const row=read(deep).log[0];
 assert.equal(row.status,'closed');
 assert.equal(row.side,side);
 assert.equal(row.symbol,'AUSDT');
 assert.ok(Math.abs(row.net-(side===1 ? .1510582524 : .1694948454))<1e-9);
 assert.deepEqual([...deep.data].filter(([k,v])=>calm.data.get(k)!==v).map(x=>x[0]),[pathKey]);
 assert.equal(file(deep,'paperFile'),file(calm,'paperFile'));
 assert.equal(file(deep,'pathFile'),deep.data.get(pathKey));
 assert.equal(read(deep,pathKey).training_eligible,false);
 const path=points(deep);
 assert.deepEqual(path.map(x=>x.price),side===1?['101.0000','100.5000']:['99.0000','99.5000']);
 for(const [i,p] of path.entries()){
   assert.equal(p.at,T+(i+3)*M);
   assert.equal(p.T,p.at);
   assert.ok(p.now>=p.T&&p.now<p.T+M);
   assert.equal(p.source,'rest');
 }
 assert.match(detail(calm),/· 0,000%/);
 assert.match(detail(deep),side===1?/-2,427%/ : /-2,577%/);
});
test('skipped scans keep the actual recovery time, never backdate or use a missing close as zero',async()=>{
 for(const n of [4,5,40,97,98,99,100]){
   const p=await run(1,true,n===4?[0,2,4,5]:[0,2,n]);
   assert.equal(read(p).log[0].status,n===100?'gap':'closed');
   assert.equal(p.els.pathWarning.textContent,'');
   for(const [i,x] of points(p).entries()){
     if(n>=98+i)assert.equal(x,null);
     else {assert.equal(x.T,T+n*M);assert.equal(x.source,'rest');assert.equal(x.at,T+(3+i)*M)}
   }
   assert.equal((detail(p).match(/поздно/g)||[]).length,n===4||n===98?1:n>=99?0:2);
   assert.match(detail(p),n>=98?/неизвестно/ : /-2,427%/);
 }
 const late=await run(-1,true,[0,5]);
 assert.equal(read(late).log[0].entryAudit.first.T,T+5*M);
 assert.deepEqual(points(late).map(x=>x.T),[T+5*M,T+5*M]);
});
test('earlier reads survive later revisions, the exit itself may be the worst close',async()=>{
 const p=tape(open());
 for(const n of [0,2,3])await step(p,n);
 const q=tape(reload(p,3),1,false);
 await step(q,4);
 assert.deepEqual(points(q)[0],points(p)[0]);
 assert.equal(points(q)[1].price,'103.1000');
 const base=q.ctx.fetch;
 q.ctx.fetch=async url=>{
   const r=await base(url);
   if(new URL(url).searchParams.get('symbol')==='AUSDT')(await r.json()).at(-1)[4]='98';
   return r;
 };
 await step(q,5);
 assert.match(detail(reload(q)),/-4,854%/);
});
test('streamed close keeps its source and a transient storage failure preserves the first read',async()=>{
 const p=tape(open());
 for(const n of [0,2,3])await step(p,n);
 require('node:vm').runInContext("feed.read=(s,t,a)=>s==='AUSDT'?MinuteFeed.append(a,{t:t-60000,T:t-1,x:true,i:'1m',c:'100.50000000000000001',q:'100'},t):null",p.ctx);
 await step(p,4);
 assert.deepEqual(points(p).map(x=>x.source),['rest','stream']);
 assert.equal(points(p)[1].price,'100.50000000000000001');
 assert.equal(p.requested.includes('AUSDT'),false);
 // A lost auxiliary write must not be fabricated as a timely observation.
 const q=tape(open());
 for(const n of [0,2])await step(q,n);
 const set=q.ctx.localStorage.setItem;
 q.ctx.localStorage.setItem=(k,v)=>{if(k===pathKey)throw Error('quota');set(k,v)};
 await step(q,3);
 assert.equal(q.data.has(pathKey),false);
 assert.match(q.els.pathWarning.textContent,/вкладке/);
 assert.equal(JSON.parse(file(q,'pathFile')).records[0].points[0].price,'101.0000');
 q.ctx.localStorage.setItem=set;
 await step(q,4);
 assert.equal(points(q)[0].T,T+3*M);
 assert.equal(q.els.pathWarning.textContent,'');
});
test('missing candle, interrupted session and untrusted storage are isolated from the ledger',async()=>{
 const p=tape(open());
 for(const n of [0,1,2])await step(p,n);
 await step(p,3,'error');
 assert.deepEqual(points(p),[null,null]);
 assert.match(detail(p),/нет записи/);
 const q=tape(reload(p,3));
 await step(q,4);await step(q,5);
 assert.equal(points(q)[0].T,T+4*M);
 const old=new Map(q.data);old.delete(pathKey);
 const legacy=open(5,old);
 assert.match(detail(legacy),/неизвестно/);
 assert.equal(legacy.els.pathFile.disabled,true);
 for(const mutate of [x=>x.entry++,x=>x.symbol='BUSDT',x=>x.side=-1,x=>x.now++,
   x=>x.points.reverse(),x=>x.points[0].price='0',x=>x.points[0].source='stream',
   x=>x.points[1].now++,x=>x.points[0].T=T+6*M,x=>x.points[1].at++,
   x=>x.points[1].extra=true,x=>x.points.pop()]){
   const db=read(q,pathKey);mutate(db.records[0]);
   const bad=JSON.stringify(db),v=open(5,new Map(q.data).set(pathKey,bad));
   assert.match(v.els.pathWarning.textContent,/сверить/);
   assert.match(detail(v),/неизвестно/);
   assert.equal(v.data.get(key),q.data.get(key));
   assert.equal(v.data.get(pathKey),bad);
 }
});
test('a competing write is retained and the session path can still be downloaded',async()=>{
 const p=tape(open());await step(p,0);await step(p,2);
 p.data.set(pathKey,'other');
 await step(p,5);
 assert.equal(p.data.get(pathKey),'other');
 assert.match(p.els.pathWarning.textContent,/другой вкладкой/);
 assert.equal(JSON.parse(file(p,'pathFile')).records[0].points[1].price,'100.5000');
});
test('128 paths, same-scan settlement and next plan retain distinct owners',async()=>{
 const p=page(null,T,new Map());
 for(let i=0;i<=130;i++)assert.equal((await p.scan({AUSDT:.4,BUSDT:.2},{},T+5*i*M)).status,'planned');
 const q=reload(p,650),db=read(q,pathKey);
 assert.equal(db.records.length,128);
 assert.equal(db.records[0].T,T+10*M);
 assert.equal(db.records.at(-1).T,T+645*M);
 assert.equal(read(q).log.at(-1).T,T+650*M);
 assert.equal((detail(q).match(/T\+3/g)||[]).length,5);
 assert.equal(q.els.pathWarning.textContent,'');
});

test('after restart a repeated scan and stream carry do not backdate an absent point',async()=>{
 const p=await run(1,true,[0,2,3]);
 const store=new Map(p.data);
 store.delete(pathKey);
 const q=tape(open(3,store));
 await step(q,3);
 assert.equal(store.has(pathKey),false);
 require('node:vm').runInContext("feed.read=(s,t,a)=>s==='AUSDT'?MinuteFeed.append(a,{t:t-60000,T:t-1,x:true,i:'1m',c:'100.5',q:'100'},t):null",q.ctx);
 await step(q,4);
 const back=reload(q,4),[a,b]=points(back);
 assert.equal(a.T,T+4*M);
 assert.equal(a.at,T+3*M);
 assert.equal(a.source,'carried');
 assert.equal(b.source,'stream');
 assert.match(detail(back),/перенос .*поздно/);
});
test('failed ledger commit blocks the path until the same tab retries',async()=>{
 const p=tape(open());
 await step(p,0);await step(p,2);
 const save=p.ctx.localStorage.setItem;
 p.ctx.localStorage.setItem=(k,v)=>{if(k===key)throw Error('quota');save(k,v)};
 await step(p,5);
 assert.equal(read(p).last,T+2*M);
 assert.equal(p.data.has(pathKey),false);
 assert.match(detail(p),/-2,427%/);
 assert.match(p.els.pathWarning.textContent,/вкладке/);
 p.ctx.localStorage.setItem=save;
 p.els.paperRetry.onclick();
 const back=reload(p,5);
 assert.equal(read(back).log[0].status,'closed');
 assert.equal(points(back)[0].T,T+5*M);
 assert.equal(detail(back),detail(p));
 assert.equal(back.els.pathWarning.textContent,'');
});
