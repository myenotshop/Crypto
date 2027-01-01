'use strict';
// Возраст цены под «Защита стоит»: отставший и замерший источник, сбитые часы, сон. Условия в SERVICE.md.
const {test}=require('node:test'),A=require('node:assert/strict'),{H,own,world,has}=require('./keeper.world.cjs');
// Отставание источника. Правду знает тест: сколько на самом деле лет цене в каждый миг.
test('источник ровно отстаёт часами, после перезапуска и после трёх суток без связи: «стоит» не возвращается',async()=>{
 for(const lag of [12000,25000,60000,85000]){
  const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.m.fail='stale';w.m.stale=lag;const at=w.m.now;
  while(w.m.now-at<3*H){w.m.now+=15000;await w.k.look();if(w.m.now-at>45000)A.equal(w.k.view().protection,'unknown',lag+' '+(w.m.now-at))}
  A.match(w.k.view().trouble,/отстаёт/);w.open();let v=await w.go(10*60000);A.equal(v.protection,'unknown');A.match(v.trouble,/отстаёт от часов компьютера на/);
  w.m.fail='';v=await w.go(60000);A.equal(v.alive,true,v.trouble);
 }
 const w=world(11);await w.until(has);w.m.fail='offline';for(let i=0;i<72;i++){w.m.now+=H;await w.k.look()}w.m.fail='stale';w.m.stale=50000;
 for(let i=0;i<60;i++){w.m.now+=15000;await w.k.look();A.equal(w.k.view().alive,false)}
});
test('отставание до 10 секунд прибавлено к возрасту цены, ползучее накапливается',async()=>{
 const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.m.fail='stale';w.m.stale=9000;await w.go(2*60000);A.equal(w.k.view().protection,'ok');
 w.m.fail='offline';w.m.now+=35000;A.equal(w.k.view().protection,'ok');w.m.now+=2000;A.equal(w.k.view().protection,'unknown');
 // Сон сразу после опроса: счётчик стоит, а цена стареет, и отставание к ней прибавлено.
 const s=world(11);await s.until(v=>has(v)&&v.protection==='ok');s.m.fail='stale';s.m.stale=9000;await s.go(2*60000);s.m.now+=35000;s.slept+=35000;A.equal(s.k.view().protection,'ok');s.m.now+=2000;s.slept+=2000;A.equal(s.k.view().protection,'unknown');
 // Часы сбиты вперёд уже во время работы и ничего не подтверждают: остаётся только счётчик.
 const c=world(11);await c.until(has);c.skew=H;await c.go(60000);c.m.fail='stale';c.m.stale=0;
 for(let h=0;h<12;h++){c.m.stale+=4000;await c.go(1.1*H,30000);if(c.m.stale>10000)A.equal(c.k.view().alive,false,String(c.m.stale))}
});
test('часы сбиты с первого запуска или поправлены неверно во сне: просим проверить время, потом идём дальше',async()=>{
 const w=world(11);w.skew=80000;w.open();await w.go(5*60000);A.equal(w.k.view().open,false);A.match(w.k.view().trouble,/Проверь время/);A.equal(w.f.text,'');w.skew=0;A.equal((await w.go(60000)).alive,true);
 for(const nap of [60000,5*H]){const c=world(11);await c.until(has);c.m.now+=nap;c.slept+=nap;c.skew=60000;let v=await c.go(5*60000);A.equal(v.alive,false);A.match(v.trouble,/Проверь время/);c.skew=0;v=await c.go(60000);A.equal(v.alive,true,v.trouble)}
});
test('после сна с верными часами хватает двух опросов, после одного свежесть цены неизвестна',async()=>{
 const w=world(11);await w.until(has);w.m.now+=20*60000;w.slept+=20*60000;A.equal((await w.k.look()).ok,true);A.equal(w.k.view().alive,false);A.match(w.k.view().trouble,/не подтверждена/);w.m.now+=10000;await w.k.look();A.equal(w.k.view().alive,true,w.k.view().trouble);
});
test('свечи замерли, а новых страниц нет: граница свечи не оживляет',async()=>{
 const w=world(11),get=w.m.get;let cut=0;w.open({get:async r=>{const now=w.m.now;if(!r.startsWith('klines')||!cut)return get(r);w.m.now=cut;try{return await get(r)}finally{w.m.now=now}}});
 await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H>56*60000);cut=w.m.now;
 for(let i=0;i<60;i++){w.m.now+=5000;await w.k.look();if(w.m.now-cut>45000)A.equal(w.k.view().alive,false,String(w.m.now-cut))}
});
test('часы и счётчик с дробью: команды проходят',async()=>{
 const w=world(11);w.open({local:()=>w.m.now+.37,mono:()=>w.m.now*1.0000001});await w.until(has);w.m.now+=7333;const v=w.k.view();A.ok(Number.isSafeInteger(v.now));A.ok(w.send(own,'pause').ok);
 w.open({local:()=>w.m.now+.37});A.ok(Number.isSafeInteger(w.k.view().now));
});
test('случайные отставания, сны, прыжки часов и перезапуски: под «стоит» опрос не старше 45 секунд, замершая цена не старше 90',async()=>{
 const {rng}=require('./lesson.cjs');let shown=0,lagged=0;
 for(let seed=1;seed<=24;seed++){
  const r=rng(seed*31+5),w=world(seed),get=w.m.get;let lag=0,froze=0,born;
  w.make=()=>w.open({get:async q=>{const now=w.m.now;w.m.now=now-lag;if(q.startsWith('klines')&&froze)w.m.now=Math.min(w.m.now,froze);try{return await get(q)}finally{w.m.now=now}}});
  w.make();await w.go(H);born=w.m.now;
  for(let i=0;i<400;i++){
   const x=r();
   if(x<.03)lag=r()<.4?0:Math.floor(r()*90000);else if(x<.04){const nap=100000+Math.floor(r()*H);w.m.now+=nap;w.slept+=nap}
   else if(x<.05)w.skew=r()<.6?0:Math.floor(r()*2*H);else if(x<.06)w.make();else if(x<.07)froze=froze?0:w.m.now-lag;else if(x<.09)w.m.fail=w.m.fail?'':'offline';
   w.m.now+=Math.floor(r()*20000);const a=await w.k.look();if(a.ok)born=Math.min(w.m.now-lag,froze||Infinity);
   for(const wait of [0,Math.floor(r()*40000)]){w.m.now+=wait;if(w.k.view().alive){shown++;lagged+=lag>5000;A.ok(w.m.now-born<=(froze?90000:45000),[seed,i,w.m.now-born,lag,w.skew].join(' '))}}
  }
  lag=froze=w.skew=0;w.m.fail='';const v=await w.go(3*60000);A.equal(v.alive,true,seed+' '+v.trouble);
 }
 A.ok(shown>1000&&lagged>20,shown+' '+lagged);
});
test('источник ушёл вперёд на десять минут: не верим и в будущее не пишем',async()=>{
 const w=world(11),get=w.m.get;let jump=0;w.open({get:async r=>{const now=w.m.now;w.m.now+=jump;try{return await get(r)}finally{w.m.now=now}}});await w.until(v=>has(v)&&v.protection==='ok');
 jump=10*60000;for(let i=0;i<20;i++){w.m.now+=15000;await w.k.look();if(i>3)A.equal(w.k.view().alive,false);A.ok(w.k.view().seen<=w.m.now)}
 jump=0;const v=await w.go(60000);A.equal(v.alive,true,v.trouble);
});
test('источник прыгнул вперёд, вернулся и свечи замерли: цена не молодеет',async()=>{
 const w=world(11),get=w.m.get;let jump=0,cut=0;w.open({get:async r=>{const now=w.m.now;w.m.now=r==='time'?now+jump:cut||now;try{return await get(r)}finally{w.m.now=now}}});await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H<20*60000);
 jump=40000;await w.go(90000);jump=0;cut=w.m.now;for(let i=0;i<40;i++){w.m.now+=5000;await w.k.look();if(w.m.now-cut>45000)A.equal(w.k.view().alive,false,String(w.m.now-cut))}
});
test('короткий сон не списывает запаздывание, неточный счётчик за двадцать часов пропуска не даёт',async()=>{
 const w=world(11);await w.until(has);w.skew=30000;await w.go(60000);w.m.fail='stale';w.m.stale=9000;await w.go(2*60000);A.equal(w.k.view().behind,9000);
 for(let i=0;i<3;i++){w.m.now+=4000;w.slept+=4000;await w.go(15000)}A.ok(w.k.view().behind>=9000,String(w.k.view().behind));
 for(const ms of [3,-3]){const c=world(11);await c.until(has);for(let i=0;i<20*120;i++){c.slept+=ms;c.skew-=ms;c.m.now+=30000;await c.k.look()}A.equal(c.k.view().steady,true,String(ms));A.equal(c.k.view().alive,true,String(ms))}
});
