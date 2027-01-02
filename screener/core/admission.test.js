'use strict';
// Только вымышленные цены keeper.world, часы и файл в памяти.
const {test}=require('node:test'),A=require('node:assert/strict');
const Keeper=require('./keeper.js'),Trade=require('./trade.js'),{world,own,START,H}=require('./keeper.world.cjs');
const strict={requireVerified:true},bar=START+9*H;
async function poll(w,ms=0){
 w.m.now+=ms;
 const r=await w.k.look();A.ok(r.ok,r.why);
 return w.k.view();
}
async function before(lag=30000,options=strict){
 const w=world(1,{at:bar+5000-lag});
 w.open(options);await poll(w);w.m.now+=lag;return w;
}
const events=(v,type)=>v.events.filter(e=>e.type===type);
test('в пределах 45 с план и вход одной строкой, старше — один отказ, без заднего числа',async()=>{
 for(const lag of [15000,45000,45001,90000]){
  const w=await before(lag),v=await poll(w),yes=lag<=45000;
  A.equal(v.requireVerified,true);A.equal(v.fundingVerified,false);
  A.equal(v.alive,yes);A.equal(!!v.holding,yes);A.equal(v.plan,null);
  A.equal(v.unverified,yes?0:1);
  const step=w.log().find(e=>e.k==='step');
  A.deepEqual(step.events.map(e=>e.why||e.type),yes?['plan','enter']:['unverified']);
  A.equal(step.state.plan,null);A.equal(!!step.state.pos,yes);
  if(yes){A.equal(step.state.pos.entry,w.m.at(bar));A.equal(step.events[1].seen,bar+5000)}
  A.ok((await poll(w,15000)).alive);
  const after=await poll(w,H);A.equal(events(after,'enter').length,+yes);
  A.equal(after.unverified,+!yes);A.equal(Keeper.read(w.f.text).broken,'');
 }
});
test('рестарт до решения, ошибка ставок, ожидание ставок и отсутствие сделок не подтверждают вход',async()=>{
 for(const why of ['restart','rates','wait','late','empty','fraction','infinite','boolean','array','hex']){
  const w=world(1,{at:bar-25000}),get=w.m.get;
  w.open({...strict,get:async q=>{
   const a=await get(q);
   if(why==='wait'&&q.startsWith('fundingRate'))w.m.now+=45001;
   if(why==='late'&&q.startsWith('fundingRate'))w.m.now+=115001;
   const count={empty:0,fraction:0.5,infinite:'Infinity',boolean:true,array:[3],hex:'0x10'}[why];
   if(count!==undefined&&q.startsWith('klines'))a.at(-1)[8]=count;
   return a;
  }});
  await poll(w);w.m.now=bar+5000;
  if(why==='restart')w.open(strict);
  if(why==='rates'){
   w.m.fail='norates';A.equal((await w.k.look()).ok,false);
   w.m.fail='';w.m.now+=20000;
  }
  const v=await poll(w);
  if(why==='late'){
   A.equal(v.late,1);A.equal(v.missed,1);A.equal(v.events.at(-1).intime,false);
  }else A.equal(v.unverified,1,why);
  A.equal(v.holding,null);A.equal(v.deal,null);
 }
});
test('обрыв до, внутри и после строки решения. Перезапуск не создаёт второй вход',async()=>{
 for(const point of ['before','inside','after']){
  const w=await before(),write=w.f.append;
  w.f.append=t=>{
   if(JSON.parse(t.slice(17)).k!=='step')return write(t);
   if(point!=='before')write(point==='inside'?t.slice(0,-1):t);
   throw Object.assign(Error('обрыв'),{crash:true});
  };
  await A.rejects(w.k.look(),/обрыв/);
  const saved=Keeper.read(w.f.text);A.equal(saved.broken,'');A.equal(saved.torn,point==='inside');
  w.f.append=write;w.open(strict);
  const yes=point==='after',v=w.k.view();
  A.equal(!!v.holding,yes);A.equal(v.protection,'unknown');A.equal(v.requireVerified,true);
  await poll(w);await poll(w,15000);w.open(strict);
  const z=await poll(w,H);
  A.equal(events(z,'plan').length,+yes);A.equal(events(z,'enter').length,+yes);
  A.equal(z.unverified,+!yes);A.equal(Keeper.read(w.f.text).broken,'');
 }
});
test('другой режим только читает журнал, восстановление сохраняет запрет и позицию',async()=>{
 for(const options of [strict,{requireVerified:false}]){
  const w=await before(30000,options),v=await poll(w),text=w.f.text;
  A.equal(v.requireVerified,options.requireVerified);
  w.open({requireVerified:!options.requireVerified});
  A.match(w.k.view().dead,/режим/);A.equal((await w.k.look()).ok,false);
  A.equal(w.send(own,'manual').ok,false);A.equal(w.f.text,text);
  w.f.text=Keeper.restore(text,w.m.now);w.open(options);
  const z=w.k.view();A.equal(z.mode,'pause');A.equal(z.requireVerified,options.requireVerified);
  A.equal(z.deal,bar);A.ok(!w.send(own,'resume').ok);
  if(options.requireVerified)A.deepEqual(z.holding,v.holding);
  A.throws(()=>w.open({requireVerified:'false'}),/режим/);
 }
});
test('стоп после перезапуска и пропуска полностью совпадает с реконструкцией',async()=>{
 const exits=[];
 for(const options of [{},strict]){
  const w=await before(30000,options);await poll(w);w.open(options);
  A.ok(w.send(own,'manual').ok);
  const z=await poll(w,8*H);
  A.equal(z.protection,'unknown');A.equal(z.deal,null);A.equal(z.mode,'manual');
  A.equal(events(z,'enter').length,1);A.equal(events(z,'exit').length,1);
  const e=events(z,'exit')[0];A.equal(e.why,'stop');A.equal(e.opened,bar);
  exits.push(e);
 }
 A.deepEqual(...exits);
});
test('ожидающее закрытие переживает сбой, исполняется один раз, повтор команды узнаётся',async()=>{
 const w=await before(),v=await poll(w);
 const close={id:'close-001',account:v.account,action:'close',deal:v.deal,version:v.version,at:v.now};
 A.ok(w.k.command(own,close).ok);w.m.fail='offline';w.m.now+=60000;
 A.equal((await w.k.look()).ok,false);w.open(strict);A.ok(w.k.view().closing);
 w.m.fail='';const z=await poll(w);
 A.equal(z.deal,null);A.equal(events(z,'exit')[0].why,'stas');
 A.equal(events(z,'exit')[0].price,w.m.at(w.m.now));A.equal(z.closing,false);
 A.equal(w.k.command(own,close).repeat,true);
 A.equal(events(await poll(w,H),'exit').length,1);
});
test('пауза или ручное управление во время опроса блокируют новое обязательство',async()=>{
 for(const action of ['pause','manual']){
  const w=world(1,{at:bar-25000}),get=w.m.get;
  w.open({...strict,get:async q=>{
   if(q.startsWith('fundingRate'))A.ok(w.send(own,action).ok);
   return get(q);
  }});
  await poll(w);const v=await poll(w,30000);
  A.ok(v.alive);A.equal(v.mode,action);A.equal(v.deal,null);A.equal(v.events.at(-1).why,action);
 }
});
test('нет доказательства открытия, зазор за стоп, недостаточный объём и опоздание. Пополнения только с входом',()=>{
 const known=2*H,rows=[[0,100,101,99,100],[H,100,101,99,100]],at=new Map([[1,[{d:1,p:99,trend:true}]]]);
 const cfg={...Trade.base,atr:1,buffer:0};
 for(const [fresh,open,now,why] of [
  [false,[known,100],known,'unverified'],[true,null,known,'unverified'],
  [true,[known+H,100],known,'unverified'],[true,[known,100],known-1,'unverified'],
  [true,[known,99],known,'gap'],[true,[known,101.5],known,'money'],
  [true,[known,100],known+120001,'late'],[true,[known,100],known+120000,'']
 ]){
  const state=Trade.create(1,-1,10);
  const e=Trade.advance(state,rows,'1h',cfg,{at,now,admission:{fresh,open}});
  A.deepEqual(e.map(x=>x.why||x.type),why?[why]:['refill','plan','enter']);
  A.equal(state.plan,null);A.equal(!!state.pos,!why);
  A.equal(state.equity,why?1:11);A.equal(state.refills,+!why);
 }
});
test('предварительный показ реконструкции проверяет минимальную сумму на цене открытия',async()=>{
 for(const price of [100,101.5]){
  const w=world(1,{at:bar+5000}),get=w.m.get;
  await poll(w);
  const records=w.log(),state=records[0].state;
  state.start=state.deposited=state.equity=10;
  records.push({k:'step',n:3,late:0,state:{...state,plan:{d:1,bar,stop:99}},events:[{type:'plan',t:bar,d:1,stop:99}]});
  let prev='';w.f.text='';
  for(const r of records){const line=Keeper.line(prev,r);w.f.text+=line.text;prev=line.hash}
  w.open({get:async q=>{
   const a=await get(q);
   if(q.startsWith('klines'))a.at(-1).fill(price,1,5);
   return a;
  }});
  const v=await poll(w);A.equal(!!v.holding,price===100);
  A.equal(!!v.holding,Trade.enough(10,price,99,Trade.base));
 }
});
