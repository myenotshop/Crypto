'use strict';
const {page,T,M,key}=require('./scan_fixture.js');
const {test}=require('node:test'),assert=require('node:assert/strict'),vm=require('node:vm');
async function sample(side=1,end=5){
 const p=page();
 await p.scan({AAAUSDT:.14*side});
 await p.scan({AAAUSDT:0},{closes:{2:102}},T+2*M);
 await p.scan({AAAUSDT:0},{closes:{2:102,5:102+side*.5},noQuote:'AAAUSDT'},T+end*M);
 return p;
}
const first=p=>JSON.parse(p.data.get(key)).log[0];
const net=(side,v)=>side*100*(v-102)/102-.07*(1+v/102);
async function revisit(p,d,v,pairs={AAAUSDT:0},options={}){
 const at=T+(5+d)*M;
 const q=page(p.data.get(key),at);
 await q.scan(pairs,{closes:{2:102,5:v},noQuote:'AAAUSDT',...options},at);
 const restored=page(q.data.get(key),at);
 assert.equal(restored.els.paperFile.disabled,false);
 assert.equal(restored.els.paperRows.innerHTML,q.els.paperRows.innerHTML);
 return restored;
}

test('REST checks the same close through +94, preserving original returns on both sides',async()=>{
 for(const side of [1,-1]){
   const p=await sample(side),x=first(p);
   assert.deepEqual(x.exitAudit,{source:'rest'});
   assert.ok(Math.abs(net(side,x.exit)-x.net)<1e-10);
   for(const d of [1,94,95]){
     const v=102+side*.1;
     const good=await revisit(p,d,x.exit),bad=await revisit(p,d,v);
     assert.equal(first(bad).net,x.net);
     assert.equal(first(bad).exit,x.exit);
     assert.equal(good.els.paperTotals.textContent,bad.els.paperTotals.textContent);
     assert.ok(net(side,v)<0&&x.net>0);
     if(d===95){
       assert.equal(good.data.get(key),bad.data.get(key));
       assert.match(bad.els.paperRows.innerHTML,/окно истекло/);
       assert.equal(first(bad).exitAudit.review,undefined);
     }else{
       assert.equal(first(good).exitAudit.review.price,x.exit);
       assert.match(good.els.exitCounts.textContent,/совпало 1/);
       const t=x.exitAt+d*M;
       assert.deepEqual(first(bad).exitAudit.review,{T:t,now:t+2600,price:v});
       assert.match(bad.els.paperWarn.textContent,/Расхождений цены выхода — 1/);
       assert.match(bad.els.exitList.innerHTML,/пересчёт после расходов -0,042% · знак изменился/);
       assert.equal(bad.els.exitDetails.hidden,false);
     }
   }
 }
});
test('late settlement is not a review, first conflict survives return to the original price',async()=>{
 let p=await sample(1,45);
 assert.equal(first(p).exitAudit.review,undefined);
 p=await revisit(p,41,102.5);
 assert.equal(first(p).exitAudit.review.price,102.5);
 p=await revisit(p,42,102.1);
 const saved=first(p);
 for(const [d,v] of [[43,101],[44,102.5],[95,102.5]]){
   p=await revisit(p,d,v);
   assert.deepEqual(first(p),saved);
 }
});
test('absent, short, failed and foreign rows cannot confirm the exit',async()=>{
 const p=await sample();
 for(const pairs of [{BBBUSDT:0},{AAAUSDT:'short',BBBUSDT:0},{AAAUSDT:'error',BBBUSDT:0}]){
   const q=await revisit(p,1,102.1,pairs);
   assert.deepEqual(first(q),first(p));
   assert.match(q.els.exitCounts.textContent,/без сверки 1/);
 }
});
test('stream extension never confirms copied prices, independent REST after reload does',async()=>{
 const p=page();
 await p.scan({AAAUSDT:.14});
 vm.runInContext(`feed.read=(s,t,prev)=>s==='AAAUSDT'?MinuteFeed.append(prev,
  {t:t-60000,T:t-1,x:true,i:'1m',c:'102',q:'30000'},t):null`,p.ctx);
 for(let d=1;d<=6;d++){
   await p.scan({AAAUSDT:0},{noQuote:'AAAUSDT'},T+d*M);
   assert.deepEqual(p.requested,[]);
 }
 assert.deepEqual(first(p).exitAudit,{source:'stream'});
 const q=await revisit(p,2,101.9);
 assert.equal(first(q).exitAudit.source,'stream');
 assert.equal(first(q).exitAudit.review.price,101.9);
});
test('an old journal can acquire evidence without inventing first source',async()=>{
 const old=JSON.parse((await sample()).data.get(key));delete old.log[0].exitAudit;
 const p=page(JSON.stringify(old),T+5*M);
 assert.match(p.els.paperRows.innerHTML,/источник неизвестен/);
 const q=await revisit(p,1,102.1);
 assert.equal(first(q).exitAudit.source,null);
 assert.equal(first(q).exitAudit.review.price,102.1);
});
test('one scan can review multiple closed attempts while another plan is open',async()=>{
 const p=await sample();
 await p.scan({AAAUSDT:.14},{closes:{5:102.5}},T+6*M);
 await p.scan({AAAUSDT:0},{closes:{5:102.5,8:102}},T+8*M);
 await p.scan({AAAUSDT:0},{closes:{5:102.5,8:102,11:102.5},noQuote:'AAAUSDT'},T+11*M);
 await p.scan({BBBUSDT:.14},{},T+12*M);
 await p.scan({AAAUSDT:0},{closes:{5:102.1,11:101.9}},T+13*M);
 const raw=p.data.get(key),db=JSON.parse(raw);
 assert.equal(db.log.at(-1).status,'planned');
 const rows=db.log.filter(x=>x.status==='closed');
 assert.deepEqual(rows.map(x=>x.exitAudit.review.price),[102.1,101.9]);
 const q=page(raw,db.last);
 assert.match(q.els.exitCounts.textContent,/расхождений 2/);
 assert.equal(q.els.exitList.innerHTML.match(/<li>/g).length,2);
});
test('bad exit evidence blocks totals and keeps the original bytes',async()=>{
 const raw=(await revisit(await sample(),1,102.1)).data.get(key);
 for(const change of [
   a=>a.source='stream',a=>a.source='carried',a=>a.source='untrusted',
   a=>a.review.T-=M,a=>a.review.T+=M,a=>a.review.now++,a=>a.review.now-=M,
   a=>a.review.price=0,a=>a.review.price='101',a=>a.review.price=Infinity,
   a=>a.review.extra=true,a=>a.review=null,a=>a.net=1,
   a=>{delete a.review;a.source=null}
 ]){
   const db=JSON.parse(raw);
   change(db.log[0].exitAudit);
   const bad=JSON.stringify(db),p=page(bad,db.last);
   assert.equal(p.data.get(key),bad);
   assert.match(p.els.paperTotals.textContent,/недоступны/,String(change));
   assert.equal(p.els.exitList.innerHTML,'');
 }
});

test('finite exit observation with overflowing return is not recorded or accepted',async()=>{
 const p=page();
 await p.scan({AAAUSDT:.14});
 await p.scan({AAAUSDT:0},{closes:{2:1}},T+2*M);
 await p.scan({AAAUSDT:0},{closes:{2:1,5:1},noQuote:'AAAUSDT'},T+5*M);
 const q=await revisit(p,1,Number.MAX_VALUE);
 assert.deepEqual(first(q).exitAudit,{source:'rest'});
 const db=JSON.parse(q.data.get(key));
 db.log[0].exitAudit.review={price:Number.MAX_VALUE,T:db.last,now:db.log.at(-1).now};
 assert.match(page(JSON.stringify(db),db.last).els.paperTotals.textContent,/недоступны/);
});
