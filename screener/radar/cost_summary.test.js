'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),vm=require('node:vm'),assert=require('node:assert/strict');
async function build(other=false){
 const prices=[10210,9790,10210,9770,10180,9790,10230,9815,10212,9792];
 if(other){prices[0]+=10;prices[2]-=10}
 let raw=null;
 async function pass(d,slope=0,closes={},late=0){
   const time=T+d*M,p=page(raw,time);
   const symbol='X'+(d<60?Math.floor(d/6):10)+'USDT';
   await p.scan({[symbol]:slope},{closes,late},time);
   raw=p.data.get(key);
 }
 for(const [i,x] of prices.entries()){
   const t=6*i,side=i%2?-1:1,closes={[t+2]:100+2*side,[t+5]:x/100};
   await pass(t,side*.25);
   await pass(t+2,0,closes);
   await pass(t+5,0,closes);
 }
 await pass(60,.25);await pass(157);
 await pass(158,.25);await pass(160);await pass(258);
 await pass(259,0,{},61000);await pass(261,.25);
 const db=JSON.parse(raw);
 return {db,p:page(raw,db.last)};
}
function verify(db){
 const rows=db.log.filter(r=>r.status==='closed');
 const out={gross:0,fees:0,slip:0,net:0,flips:0};
 for(const r of rows){
   const e=Math.round(r.entry*100),z=Math.round(r.exit*100);
   const move=r.side*(z-e),turn=e+z;
   const expected={gross:100*move/e,fees:turn/(20*e),slip:turn/(50*e),net:(10000*move-7*turn)/(100*e)};
   for(const [k,n] of Object.entries(expected)){
     assert.ok(Math.abs(r[k]-n)<1e-11);
     out[k]+=n/rows.length;
   }
   if(move>0&&10000*move<7*turn)out.flips++;
 }
 return out;
}

const total=p=>p.els.costTotal.textContent;
const scope=p=>p.els.costScope.textContent;
const grouped=p=>p.els.costGroups.innerHTML;
function check(db,p){
 const expected=verify(db);
 const all=vm.runInContext('paperCosts()',p.ctx);
 const groups=vm.runInContext('paperCohorts',p.ctx)(db.log,all);
 assert.equal(all.count,db.log.filter(x=>x.status==='closed').length);
 assert.equal(all.flips,expected.flips);
 for(const [name,mean] of Object.entries(expected)){
   if(name==='flips')continue;
   const sum=name==='net'?all.sum:all[name].sum;
   assert.ok(Math.abs(sum/all.count-mean)<1e-11,name);
 }
 assert.equal(groups.reduce((n,[,g])=>n+g.count,0),all.count);
 assert.equal(groups.reduce((n,[,g])=>n+g.flips,0),all.flips);
 assert.match(total(p),new RegExp('из плюса в минус '+all.flips+' из '+all.count));
}
test('equal means with different flips outside the last five cards',async()=>{
 const a=await build(),b=await build(true);
 assert.equal(a.p.els.paperRows.innerHTML,b.p.els.paperRows.innerHTML);
 assert.equal(a.p.els.paperTotals.textContent,b.p.els.paperTotals.textContent);
 for(const [sample,n] of [[a,6],[b,4]]){
   const {db,p}=sample;
   check(db,p);
   assert.equal(db.log.filter(x=>x.status==='gap').length,2);
   assert.equal(db.log.filter(x=>x.status==='skip').length,12);
   assert.equal(db.log.filter(x=>x.status==='stale').length,1);
   assert.equal(db.log.at(-1).status,'planned');
   assert.match(total(p),/n = 10.*до расходов \+0,085% · комиссия 0,100% · модельное проскальзывание 0,040% · после расходов -0,055%/);
   assert.ok(grouped(p).includes('из плюса в минус '+n+' из 10'));
   assert.match(p.els.paperRows.innerHTML,/Комиссия .*модельное проскальзывание/);
   assert.equal(p.data.get(key),JSON.stringify(db));
   assert.equal(total(page(p.data.get(key),db.last)),total(p));
 }
});
test('only present rows count and a warning is repeated for uncertain storage',async()=>{
 const {db,p}=await build();
 db.log.splice(0,6);
 const raw=JSON.stringify(db);
 const q=page(raw,db.last);
 check(db,q);
 assert.notEqual(scope(p),scope(q));
 assert.match(scope(q),/полнота истории не подтверждена/);
 assert.match(total(q),/n = 7.*после расходов -0,061%/);
 const data=new Map([[key,raw],['enot-paper-write-v1','2']]);
 const uncertain=page(null,db.last,data);
 assert.equal(total(q),total(uncertain));
 assert.match(scope(uncertain),/Возможны пропуски/);
});
test('separate entry qualities share the same arithmetic, including legacy v1',async()=>{
 const {db}=await build();
 delete db.costRule;
 delete db.log[0].entryAudit;
 delete db.log[2].entryAudit.review;
 const p=page(JSON.stringify(db),db.last);
 check(db,p);
 assert.match(grouped(p),/Вход совпал при закрытии.*n = 8/);
 assert.match(grouped(p),/Нет времени первого чтения.*n = 1/);
 assert.match(grouped(p),/Без повторной сверки при закрытии.*n = 1/);
 assert.equal((grouped(p).match(/из плюса в минус/g)||[]).length,3);
});
test('empty, open and invalid ledgers do not manufacture zero averages',async()=>{
 const p=page();
 assert.match(total(p),/нет закрытых/);
 await p.scan({XUSDT:.25});
 assert.doesNotMatch(total(p),/%/);
 assert.equal(p.els.costDetails.hidden,true);
 const {db}=await build();
 for(const change of [d=>delete d.log[0].fees,d=>d.log[0].slip=0,d=>d.log[0].fees=null,d=>d.costRule='other']){
   const bad=structuredClone(db);change(bad);
   const q=page(JSON.stringify(bad),db.last);
   assert.match(total(q),/недоступен/);assert.equal(grouped(q),'');
   assert.equal(q.els.costDetails.hidden,true);
 }
});
test('unwritten attempts are marked, and retry clears only the local warning',async()=>{
 const p=page(),write=p.ctx.localStorage.setItem;
 await p.scan({XUSDT:.25});
 p.ctx.localStorage.setItem=(k,v)=>{if(k===key)throw Error('quota');write(k,v)};
 p.configure({XUSDT:0},{closes:{2:102,5:102.1}},T+5*M);
 await vm.runInContext('scan(new AbortController().signal)',p.ctx);
 assert.match(scope(p),/только в этой вкладке/);
 assert.match(total(p),/из плюса в минус 1 из 1/);
 const before=total(p);
 p.ctx.localStorage.setItem=write;
 p.els.paperRetry.onclick();
 assert.doesNotMatch(scope(p),/только в этой вкладке/);
 assert.equal(total(page(p.data.get(key),T+5*M)),before);
});
test('rounding does not count exact break-even or small residuals as a loss',()=>{
 const {paperCosts,Paper}=vm.runInContext('({paperCosts,Paper})',page().ctx);
 for(const side of [1,-1]){
   const g=paperCosts();
   const price=10000-7*side,zero=10000+7*side;
   for(const offset of [0,1e-6,-1e-6])g.add(Paper.account(side,price,zero+offset));
   assert.equal(g.positive,3);
   assert.equal(g.flips,1);
 }
});
