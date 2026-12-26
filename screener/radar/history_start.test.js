'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const assert=require('node:assert/strict'),{test}=require('node:test'),vm=require('node:vm');
const keys=['selection','alternative','alt-review','quotes','exclusions','tracking'].map(k=>'enot-paper-'+k+'-v1');
const runs='enot-paper-runs-v1',read=(data,k=key)=>JSON.parse(data.get(k));
const flat={XUSDT:0,YUSDT:0},pick=i=>({XUSDT:i%2?-.35:.35,YUSDT:.18});
async function series(first=0,count=8,rolling=false){
 const p=page(null,T,new Map());
 async function pass(d,pairs){
   p.configure(pairs,{},T+d*M);
   await vm.runInContext('runHistory.start();scan(new AbortController().signal,runHistory)',p.ctx);
 }
 if(rolling){
   for(let i=0;i<first;i++)vm.runInContext("runHistory.stop('user')",p.ctx);
   for(let i=first;i<count;i++)await pass(i*5,(i+1)%10?pick(i):flat);
 }else for(let i=Math.floor(first/2);i<count;i++){
   if(i*2>=first){
     await pass(i*6,pick(i));
     if(i===0||i===5)await pass(i*6+2,{...flat,XUSDT:'error'});
     await pass(i*6+3,flat);
   }
   await pass(i*6+5,flat);
 }
 return p.data;
}
function tail(data,n){
 const out=new Map(data),db=read(out);db.log.splice(0,n);
 out.set(key,JSON.stringify(db));return out;
}
function open(data){
 const before=new Map(data),p=page(null,read(data).last,data);
 assert.deepEqual(data,before);
 return p;
}
const notice=data=>open(data).els.historyStart.textContent;
const subset=(s,...names)=>new Map([key,...names].map(k=>[k,s.get(k)]));
const sample=series();
test('all 15 prefix cuts differ from genuine late starts only outside the ledger',async()=>{
 const data=await sample;
 assert.equal(notice(data),'');
 for(let n=1;n<16;n++){
   const cut=tail(data,n),late=await series(n);
   assert.equal(cut.get(key),late.get(key));
   assert.equal(notice(late),'');
   assert.equal(notice(subset(cut)),'');
   assert.match(notice(cut),/Начало журнала не совпадает/);
   assert.equal(open(cut).els.costTotal.textContent,open(late).els.costTotal.textContent);
 }
});
test('each source needs its own matching decision; no inference across sources',async()=>{
 const s=tail(await sample,6);
 const labels=['состав','второй кандидат','сверка второго','котировки','исключения','сопровождение'];
 for(const [i,k] of keys.entries()){
   const d=subset(s,k),x=read(s,k);
   const early=x.records.filter(r=>r.T<read(s).log[0].T);
   const msg=notice(d);
   assert.match(msg,/не совпадает/);
   assert.ok(msg.includes(labels[i]+' ('+early.length+')'),msg);
   d.set(k,JSON.stringify({...x,records:early}));
   const other=keys[(i+1)%keys.length],y=read(s,other);
   y.records=y.records.filter(r=>r.T>=read(s).log[0].T);
   d.set(other,JSON.stringify(y));
   assert.match(notice(d),/другой сессии/);
 }
});
test('accepted traces are possible gaps only; pause and counter alone are silent',async()=>{
 const s=tail(await sample,6),d=subset(s,runs);
 assert.match(notice(d),/Возможен пропуск.*проходов — 10/);
 const trace=read(d,runs);
 for(const e of trace.events)if(e.T<read(s).log[0].T)
   Object.assign(e,{stage:'idle',outcome:'user',T:null,ended:e.started,http:null});
 d.set(runs,JSON.stringify(trace));
 assert.equal(notice(d),'');
 assert.equal(open(d).els.runWarning.textContent,'');
 d.set(runs,'{');
 assert.equal(notice(d),'');
 d.set(keys[3],s.get(keys[3]));
 assert.match(notice(d),/котировки/);
});
test('invalid envelope, repeated minute, bad winner or unreadable primary do not prove a cut',async()=>{
 const data=await sample,s=tail(data,6),k=keys[0],d=subset(s,k);
 for(const edit of [x=>x.training_eligible=true,x=>x.rule='unknown',
    x=>x.records.splice(1,0,x.records[0]),x=>x.records[3].top[0].score+=1,
    x=>x.records[0].now=x.records[0].T+M,x=>x.records[0].top=[]]){
   const x=read(s,k);edit(x);d.set(k,JSON.stringify(x));
   assert.equal(notice(d),'');
 }
 d.set(key,'{');d.set(k,data.get(k));
 const p=page(null,T+48*M,d);
 assert.ok(!p.els.historyStart?.textContent);
 assert.equal(d.get(key),'{');
});

if(process.env.QA_HISTORY_LONG==='1')test('400 decisions: eviction hides exactly 115 cuts on this tape',async()=>{
 const d=await series(0,400,true),late=await series(30,400,true);
 assert.equal(read(d).log.length,400);
 assert.deepEqual(tail(d,30),late);
 assert.equal(notice(late),'');
 for(let i=1;i<400;i++){
   const msg=notice(tail(d,i));
   if(i<116)assert.equal(msg,'');
   else assert.match(msg,/не совпадает/);
 }
});
