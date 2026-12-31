'use strict';
// Служба без сети и диска: журнал, наблюдение, команды, копии. Условия в SERVICE.md.
const {test}=require('node:test'),A=require('node:assert/strict'),Keeper=require('./keeper.js'),{market}=require('./lesson.cjs'),Virtual=require('./account.js');
const H=36e5,T0=Date.UTC(2026,0,5),START=T0+300*H,own={id:'d1',role:'owner'},two={id:'d2',role:'owner'},eye={id:'d3',role:'view'};
function world(seed=7,{at=START+20*60000,source='учёба',engine='e1',tf='1h'}={}){
 const m=market(seed,T0,900*60);m.now=at;
 const f={text:'',full:0,noread:false,read(){if(f.noread)throw Error('EIO');return f.text},size:()=>Buffer.byteLength(f.text),
  cut(n){if(f.full)throw Error('ENOSPC');f.text=Buffer.from(f.text).subarray(0,n).toString()},
  append(t){if(f.full){if(f.full===2)f.text+=t.slice(0,20);throw Error('ENOSPC')}f.text+=t}};
 const w={m,f,k:null,ids:0,skew:0,slept:0,open(more={}){return w.k=Keeper.open({io:f,get:m.get,local:()=>m.now+w.skew,mono:()=>m.now+.25-w.slept,engine,source,plan:{symbol:'BTCUSDT',tf,risk:.01},...more})},
  async go(ms,step=15000){for(const end=m.now+ms;m.now<end;){m.now=Math.min(end,m.now+step);await w.k.look()}return w.k.view()},
  // До появления сделки: plan или pos.
  async until(ok,max=300*H){for(const end=m.now+max;m.now<end;){m.now+=30000;await w.k.look();if(ok(w.k.view()))return w.k.view()}throw Error('Не дождались.')},
  send(who,action,more={}){const v=w.k.view();return w.k.command(who,{id:'command-'+ ++w.ids,account:v.account,action,at:v.now,...(action==='close'?{deal:v.deal,version:v.version}:action==='resume'?{version:v.modeVersion}:{}),...more})},
  log:()=>f.text.split('\n').slice(0,-1).map(x=>JSON.parse(x.slice(17)))};
 w.open();return w;
}
const has=v=>!!v.holding&&v.deal!==null;
test('сделка идёт без экрана: вход и выход вовремя, пропусков нет, счёт сходится',async()=>{
 const w=world();const v=await w.go(120*H,30000);
 A.ok(v.summary.trades>2);A.equal(v.steady,true);A.equal(v.late,0);A.equal(v.screens,0);A.equal(v.share,1);
 const log=w.log();A.ok(log.filter(r=>r.k==='step').every(r=>r.events.every(e=>e.intime)));
 A.equal(log.filter(r=>r.k==='step').length,120);A.equal(log[0].k,'open');
 const j=Keeper.read(w.f.text);A.equal(j.broken,'');A.ok(Virtual.agree(j.s.events,j.s.trade));A.equal(j.s.trade.equity,v.summary.equity);
});
test('журнал: оборванный хвост отрезан, середина и чужое только для просмотра',async()=>{
 const w=world();await w.go(30*H,30000);const whole=w.f.text,n=w.log().length;
 w.f.text=whole+'0123456789abcdef {"n":';w.open();A.equal(w.k.view().dead,'');A.equal(w.log().length,n+1);
 const rows=whole.split('\n');
 for(const [text,why] of [[rows.toSpliced(5,1).join('\n'),/повреждён/],[whole.replace('"bars":1','"bars":2'),/повреждён/],[whole.slice(0,-1)+'x\n',/повреждён/],
  [Keeper.line('',{n:1,k:'open',v:2}).text+'хвост',/формата/],[whole+Keeper.line(Keeper.read(whole).s.hash,{n:n+1,k:'новое'}).text+'хвост',/формата/]]){
  w.f.text=text;w.open();A.match(w.k.view().dead,why);await w.go(2*H,60000);A.equal(w.f.text,text);A.equal(w.k.command(own,{id:'xxxxxxxx',account:'',action:'pause',at:w.m.now}).ok,false);A.equal(w.f.text,text);
 }
 w.f.text=whole+'хвост';w.open({engine:'e2'});A.match(w.k.view().dead,/Правила/);await w.go(H,60000);A.equal(w.f.text,whole+'хвост');
 w.open({source:'binance'});A.match(w.k.view().dead,/источнику/);A.equal(w.f.text,whole+'хвост');
 // Прежняя версия программы продолжает с того же места.
 w.f.text=whole;w.open();await w.go(2*H,30000);A.equal(w.k.view().dead,'');A.ok(w.log().length>n);
});
test('счёт, не сходящийся с событиями, не продолжается, даже если суммы строк верны',async()=>{
 const w=world();await w.go(100*H,30000);const log=w.log(),i=log.findIndex(r=>r.k==='step'&&r.events.some(e=>e.type==='exit'));A.ok(i>0);
 const last=log.findLastIndex(r=>r.state);log[last].state.equity+=5;let prev='',text='';
 for(const r of log){const x=Keeper.line(prev,r);prev=x.hash;text+=x.text}
 w.f.text=text;w.open();A.match(w.k.view().dead,/не сходится/);await w.go(H,60000);A.equal(w.f.text,text);
});
test('диск полон: решений нет, потом продолжает сам, пропуск виден',async()=>{
 for(const full of [1,2]){
  const w=world(11);await w.until(has);const n=w.log().length;w.f.full=full;const v=await w.go(5*H,60000);
  A.match(v.dead,/не пишется/);A.equal(v.protection,'unknown');A.equal(v.steady,false);A.ok(!w.send(own,'pause').ok);
  A.equal(w.f.text.split('\n').length-1,n);
  w.f.full=0;const z=await w.go(5*60000);A.equal(z.dead,'');A.equal(z.gapCount,1);A.deepEqual(z.gaps[0].why,['disk']);A.equal(z.gaps[0].trade,true);A.ok(z.late>=4);
  A.equal(Keeper.read(w.f.text).broken,'');
 }
});
test('журнал изменила другая программа: стоп, чужую запись не затираем',async()=>{
 const w=world();await w.go(3*H,30000);w.f.text+='чужое\n';const text=w.f.text;const v=await w.go(3*H,30000);
 A.match(v.dead,/другая программа/);A.equal(w.f.text,text);
});
test('закрытый экран не пропуск, потеря источника пропуск, штатная остановка тоже',async()=>{
 const w=world(11);await w.until(has);w.k.screens(1);w.k.screens(0);
 let v=await w.go(3*H/60);A.equal(v.steady,true);
 w.m.fail='offline';v=await w.go(30000);A.equal(v.steady,true);A.equal(v.protection,'ok');
 v=await w.go(10*60000);A.equal(v.steady,false);A.equal(v.protection,'unknown');A.equal(v.price,null);A.equal(v.gaps[0].to,null);A.match(v.trouble,/Нет связи/);
 w.m.fail='';v=await w.go(60000);A.deepEqual(v.gaps[0].why,['source']);A.equal(v.gaps[0].trade,true);A.equal(v.gapCount,1);A.equal(v.crashes,0);A.equal(v.stops,0);
 A.ok(v.gaps[0].to-v.gaps[0].from>10*60000);
 A.ok(w.k.stop());w.m.now+=3*60000;w.open();v=await w.go(60000);A.equal(v.stops,1);A.equal(v.crashes,0);A.deepEqual(v.gaps[1].why,['stopped']);
 // Перезапуск за 20 секунд пропуском не считается, но остановка видна.
 w.k.stop();w.m.now+=20000;w.open();v=await w.go(60000);A.equal(v.gapCount,2);A.equal(v.stops,2);
 // Обрыв: без записи об остановке.
 w.m.now+=5*60000;w.open();v=await w.go(60000);A.equal(v.crashes,1);A.deepEqual(v.gaps[2].why,['crashed']);
 // Компьютер спал.
 w.m.now+=2*H;v=await w.go(60000);A.deepEqual(v.gaps[3].why,['asleep']);A.equal(w.k.view().gapCount,4);
});
test('постоянные поломки источника: не падает, не врёт, журнал не растёт, потом догоняет',async()=>{
 for(const fail of ['offline','nolines','norates','cutrates','error','forbidden','limit','garbage','hole','short','hang','stale']){
  const w=world(11);await w.until(has);w.m.stale=30*60000;
  const good=w.k.view(),size=w.log().length;w.m.fail=fail;const v=await w.go(12*H,40000);
  // Пока не закрылась свеча, ставки не нужны, поэтому опрос ещё удачен.
  A.equal(v.protection,'unknown',fail);A.equal(v.steady,false,fail);A.ok(v.trouble,fail);A.ok(w.log().length<size+70,fail+' '+(w.log().length-size));A.equal(v.deal,good.deal,fail);
  w.m.fail='';const z=await w.go(3*60000);A.equal(z.alive,true,fail);A.equal(z.gapCount,1,fail);A.ok(z.gaps[0].trade,fail);A.ok(z.late>9,fail);A.equal(z.trouble,'');
  A.equal(Keeper.read(w.f.text).s.trade.cursor,Math.floor(w.m.now/H)*H-H,fail);
 }
});
test('сбой через раз: пока промежуток не больше 45 секунд, пропуска нет',async()=>{
 const w=world(11);await w.until(has);w.m.fail='half';const v=await w.go(6*H);
 const good=w.log().filter(r=>r.k==='watch');A.ok(good.length>10);
 // Любой настоящий промежуток длиннее 45 секунд обязан быть в списке.
 for(let i=1;i<good.length;i++)if(good[i].from-good[i-1].to>45000)A.ok(v.gaps.some(g=>g.from===good[i-1].to&&g.to===good[i].from)||v.gapCount>20);
});
test('права: чужой счёт, просмотр, лишнее поле, старый экран, другая сделка и версия',async()=>{
 const w=world(11);await w.until(has);const before=JSON.stringify(Keeper.read(w.f.text).s.trade);
 const no=(who,action,more,why)=>{const a=w.send(who,action,more);A.equal(a.ok,false);A.match(a.why,why)};
 no(own,'close',{account:'другой'},/счёт/);no(own,'pause',{account:'другой'},/счёт/);no(eye,'close',{},/права/);no(eye,'pause',{},/права/);
 no(own,'close',{actor:'stas'},/Неверная/);no(own,'продать',{},/Неверная/);no(own,'close',{id:'1'},/Неверная/);no(own,'close',{at:'x'},/Неверная/);
 no(own,'close',{at:w.m.now-61000},/устарел/);no(own,'close',{at:w.m.now+6000},/устарел/);no(own,'close',{deal:1},/другая/);no(own,'close',{version:'x'},/изменилась/);no(own,'resume',{version:'x'},/изменился/);
 for(const x of [null,[],'close',5])A.equal(w.k.command(own,x).ok,false);
 A.equal(JSON.stringify(Keeper.read(w.f.text).s.trade),before);A.equal(w.k.view().closing,false);A.equal(w.k.view().mode,'auto');
});
test('«Закрыть»: один выход по цене после команды, повтор и второе устройство эффекта не дают',async()=>{
 const w=world(11);await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H>10*60000);const v=w.k.view();
 const c={id:'close-0001',account:v.account,action:'close',deal:v.deal,version:v.version,at:v.now};
 A.ok(w.k.command(own,c).ok);A.equal(w.k.command(own,c).repeat,true);A.match(w.k.command(two,c).why,/занят/);A.match(w.k.command(own,{...c,version:'y'}).why,/занят/);
 const b=w.send(two,'close');A.equal(b.ok,true);A.match(b.why,/Уже/);
 w.m.now+=60000;await w.k.look();const z=w.k.view(),outs=z.events.filter(e=>e.type==='exit'&&e.opened===v.deal);
 A.equal(outs.length,1);A.equal(outs[0].why,'stas');A.equal(outs[0].t,w.m.now);A.equal(outs[0].price,w.m.at(w.m.now));A.equal(z.deal,null);A.equal(z.closing,false);
 w.open();A.equal(w.k.command(own,c).repeat,true);A.match(w.send(own,'close',{deal:v.deal,version:v.version}).why,/Сделки нет|другая/);
 const end=await w.go(40*H,60000);A.equal(end.events.filter(e=>e.type==='exit'&&e.opened===v.deal).length,1);A.ok(end.summary.trades>1);
});
test('«Закрыть» без связи ждёт, переживает перезапуск и закрывает один раз; стоп раньше — считается стоп',async()=>{
 const reasons=new Set();
 for(let seed=1;seed<16;seed++){
  const w=world(seed);await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H>10*60000&&w.m.now%H<20*60000);const v=w.k.view();
  w.m.fail='offline';A.ok(w.send(own,'close').ok);await w.go(60000);A.equal(w.k.view().closing,true);w.open();A.equal(w.k.view().closing,true);await w.go(6*H,60000);A.equal(w.k.view().closing,true);
  w.m.fail='';await w.go(60000);const z=w.k.view(),outs=z.events.filter(e=>e.type==='exit'&&e.opened===v.deal);
  // Если стоп или цель задеты в текущей свече, запись ждёт её закрытия.
  if(!outs.length){A.equal(z.protection==='hit'||z.closing,true);await w.go(H,60000)}
  const all=w.k.view().events.filter(e=>e.type==='exit'&&e.opened===v.deal);A.equal(all.length,1);A.equal(w.k.view().closing,false);reasons.add(all[0].why);
 }
 A.ok(reasons.has('stas')&&(reasons.has('stop')||reasons.has('target')),[...reasons].join());
});
test('план до своей свечи отменяется сразу и без связи; после открытия свечи это сделка',async()=>{
 for(const action of ['close','pause','manual']){
  const w=world(11);await w.until(has);
  // Решение и вход идут подряд, поэтому план перед своей свечой собираем из журнала.
  const log=w.log(),i=log.findIndex(r=>r.state?.plan);let prev='',text='';for(const r of log.slice(0,i+1)){const x=Keeper.line(prev,r);prev=x.hash;text+=x.text}
  w.f.text=text;w.m.now=log[i].state.plan.bar-1000;w.open();w.m.fail='offline';
  const a=w.send(own,action);A.ok(a.ok);const v=w.k.view();A.equal(v.plan,null);A.equal(v.deal,null);A.equal(v.events.at(-1).why,action==='close'?'stas':action);
  w.open();A.equal(w.k.view().deal,null);w.m.fail='';await w.go(H,60000);A.equal(w.k.view().events.some(e=>e.type==='enter'&&e.t===log[i].state.plan.bar),false);
 }
 const w=world(11);await w.until(has);const bar=w.k.view().deal;A.equal(w.log().at(-1).state?.pos??null,null);w.m.fail='offline';
 A.ok(w.send(own,'pause').ok);w.m.fail='';await w.go(60000);A.equal(w.k.view().deal,bar);
});
test('пауза закрывает входы, «Беру управление» навсегда, разрешить можно только со свежими данными',async()=>{
 const w=world(11);await w.go(H);A.ok(w.send(own,'pause',{at:0}).ok);const t=w.m.now;let v=await w.go(60*H,60000);
 A.equal(v.events.some(e=>e.type==='plan'&&e.seen>t),false);A.ok(v.events.some(e=>e.why==='pause'));A.match(w.send(two,'pause').why,/Уже/);
 w.m.fail='offline';await w.go(60000);A.match(w.send(own,'resume').why,/свежих/);w.m.fail='';await w.go(60000);A.ok(w.send(own,'resume').ok);
 v=await w.go(60*H,60000);A.ok(v.events.some(e=>e.type==='plan'));
 A.ok(w.send(own,'manual').ok);const t2=w.m.now;w.open();A.match(w.send(own,'resume').why,/обратного/);A.match(w.send(own,'pause').why,/Уже/);A.equal(w.k.view().mode,'manual');
 v=await w.go(60*H,60000);A.equal(v.events.some(e=>e.type==='plan'&&e.seen>t2),false);
});
test('ждущее «Закрыть» не переходит на следующую сделку',async()=>{
 const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');const v=w.k.view();A.ok(w.send(own,'close').ok);w.m.fail='offline';await w.go(30*H,120000);
 w.m.fail='';await w.go(60000);const z=await w.until(x=>x.deal!==null&&x.deal!==v.deal);A.equal(z.closing,false);await w.go(120000);A.equal(w.k.view().events.some(e=>e.why==='stas'&&e.opened===z.deal),false);
});
test('копия: восстановление ставит паузу, прежние версии не годятся, экран узнаёт другую историю',async()=>{
 const w=world(11);await w.until(has);const old=w.f.text,seen=w.k.view();await w.go(5*H,30000);const newer=w.k.view();
 A.throws(()=>Keeper.restore(old.replace('"bars":1','"bars":3'),w.m.now),/повреждён/);A.throws(()=>Keeper.restore('',w.m.now),/пустая/);
 w.f.text=Keeper.restore(old+'обрыв',w.m.now);w.open();const v=w.k.view({...newer.mark,account:newer.account});
 A.equal(v.same,false);A.equal(w.k.view({...seen.mark,account:seen.account}).same,true);A.equal(v.mode,'pause');A.equal(v.restored.seen>0,true);A.equal(v.deal,seen.deal);
 A.match(w.send(own,'close',{version:seen.version}).why,/изменилась/);A.match(w.send(own,'resume',{version:seen.modeVersion}).why,/изменился/);
 const z=await w.go(60000);A.ok(z.gaps[0].why.includes('restored'));A.equal(z.gapCount,1);
});
test('отозванное устройство остаётся отозванным после перезапуска',async()=>{
 const w=world();await w.go(60000);A.equal(w.k.revoked('d2'),false);A.ok(w.k.revoke('d2'));A.ok(w.k.revoked('d2'));w.open();A.ok(w.k.revoked('d2'));A.equal(w.k.revoked('d1'),false);
});
// Журнал заново из первых n записей: суммы верны.
const part=(log,n,more=[])=>{let prev='',text='';for(const r of [...log.slice(0,n),...more]){const x=Keeper.line(prev,r);prev=x.hash;text+=x.text}return text};
test('пропущенный номер записи и ответ старше уже виденного не проходят и после перезапуска',async()=>{
 const w=world();await w.go(3*H,30000);const log=w.log();w.f.text=part(log,5,[{...log[5],n:9}]);w.open();A.match(w.k.view().dead,/повреждён/);
 w.f.text=part(log,log.length);w.m.now+=5000;w.open();w.m.fail='stale';w.m.stale=80000;const a=await w.k.look();A.equal(a.ok,false);A.match(a.why,/устаревший/);A.equal(w.k.view().protection==='ok',false);
});
test('ждущее «Закрыть» не трогает план, появившийся в той же записи, что и выход',async()=>{
 let seen=0;
 for(let seed=1;seed<60&&seen<2;seed++){
  const w=world(seed,{at:START+30000});await w.go(100*H,H/2);const log=w.log(),i=log.findIndex(r=>r.k==='step'&&r.bars===1&&r.events.some(e=>e.type==='exit')&&r.events.some(e=>e.type==='plan'));if(i<0)continue;
  const step=log[i],old=log.slice(0,i).findLast(r=>r.state).state,plan=step.events.find(e=>e.type==='plan');if(!old.pos)continue;seen++;
  w.f.text=part(log,i);w.m.now=step.now-60000;w.open();w.m.fail='offline';A.ok(w.send(own,'close').ok);w.m.now=step.now;w.m.fail='';await w.k.look();
  let v=w.k.view();A.equal(v.deal,plan.t);A.equal(v.closing,false);await w.go(120000);v=w.k.view();A.equal(v.deal,plan.t);A.equal(v.events.filter(e=>e.why==='stas').length,0);
 }
 A.ok(seen);
});
test('часы компьютера прыгнули: наблюдение идёт, а без источника защита неизвестна через 45 секунд',async()=>{
 for(const skew of [-120000,-H,-24*H,-80000,80000,H,24*H]){
  const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.skew=skew;let v=await w.go(10*60000);A.equal(v.alive,true,String(skew));A.equal(v.steady,true);A.equal(v.now,w.m.now);
  w.m.fail='offline';v=await w.go(60000);A.equal(v.protection,'unknown',String(skew));A.equal(v.steady,false);
  w.m.fail='';v=await w.go(30000);A.equal(v.alive,true);A.equal(v.gapCount,1);
 }
});
test('источник замер целиком: «стоит» не возвращается, потом догоняет; отставший не принимается',async()=>{
 for(const fail of ['frozen','lag']){
  const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');const at=w.m.now;
  if(fail==='frozen'){w.m.fail='stale';for(let i=0;i<240;i++){w.m.now+=15000;w.m.stale=w.m.now-at;await w.k.look();if(w.m.now-at>45000)A.equal(w.k.view().protection,'unknown',String(i))}}
  else{w.m.fail='stale';w.m.stale=60000;const v=await w.go(4*60000);A.equal(v.protection,'unknown')}
  A.equal(w.k.view().gapCount,1);w.m.fail='';const v=await w.go(60000);A.equal(v.alive,true);A.equal(v.gapCount,1);A.deepEqual(v.gaps[0].why,['source']);
 }
});
test('время живое, а свечи отстали: незакрытую свечу за закрытую не принимаем',async()=>{
 for(const late of [20000,20*60000]){
  const w=world(7),get=w.m.get;w.open({get:async r=>{if(!r.startsWith('klines')||!w.lag)return get(r);const now=w.m.now;w.m.now-=late;try{return await get(r)}finally{w.m.now=now}}});
  await w.go(H);w.lag=true;await w.go(50*H,20000);w.lag=false;await w.go(2*H);
  const c=world(7);await c.go(53*H,20000);const plain=k=>k.view().events.filter(e=>e.type==='exit').map(e=>[e.t,e.why,e.price]);const a=plain(w.k),b=plain(c.k);for(const x of a)if(b.some(y=>y[0]===x[0]))A.ok(b.some(y=>JSON.stringify(y)===JSON.stringify(x)));
  // Свечи опаздывают больше двух минут: вход был бы задним числом, поэтому сделок нет совсем.
  if(late>H/4)A.ok(b.length&&!a.length);
  if(late===20000){A.ok(a.length);A.deepEqual(a,b)}
 }
});
test('журнал пропал или укорочен: нового счёта нет, вернулся — продолжаем',async()=>{
 for(const [bad,fullFirst] of [['',0],['',1],['cut',0],['cut',1]]){
  const w=world(11);await w.until(has);const deal=w.k.view().deal;if(fullFirst){w.f.full=1;await w.go(3*60000)}
  const text=w.f.text,short=bad&&text.split('\n').slice(0,-4).join('\n')+'\n';w.f.text=short;w.f.full=0;const v=await w.go(5*60000);
  A.match(v.dead,/пропал/);A.equal(v.deal,deal);A.equal(w.f.text,short);A.equal(v.protection,'unknown');w.f.text=text;const z=await w.go(60000);A.equal(z.dead,'');A.equal(z.alive,true);A.equal(z.deal,deal);A.equal(z.gapCount,1);
 }
});
test('строка дошла, а диск ответил ошибкой: отказа нет, ответ «неизвестно», потом прежний ответ',async()=>{
 const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');const v=w.k.view(),c={id:'close-0002',account:v.account,action:'close',deal:v.deal,version:v.version,at:v.now},{append,cut}=w.f;
 w.f.append=t=>{append(t);throw Error('EIO')};w.f.cut=()=>{throw Error('EIO')};const a=w.k.command(own,c);A.equal(a.unsure,true);A.match(a.why,/неизвестно/);
 w.f.append=append;w.f.cut=cut;await w.go(60000);const b=w.k.command(own,c);A.equal(b.ok,true);A.equal(b.repeat,true);
 // Если строку удалось убрать, это честный отказ.
 const x=world(11);await x.until(has);const ap=x.f.append;x.f.append=t=>{ap(t);throw Error('EIO')};const n=x.log().length;A.ok(!x.send(own,'close').unsure);x.f.append=ap;A.equal(x.log().length,n);await x.go(60000);A.equal(x.k.view().events.some(e=>e.why==='stas'),false);
});
test('запуск при полном диске: обрыв после него остаётся обрывом',async()=>{
 const w=world();await w.go(H);w.k.stop();w.f.full=1;w.open();await w.go(60000);w.f.full=0;await w.go(5*60000);w.m.now+=60000;w.open();const v=await w.go(60000);A.equal(v.stops,1);A.equal(v.crashes,1);
});
test('чужой файл без перевода строки не тронут, обрывок своей первой строки не мешает',async()=>{
 for(const t of ['{"мой":"чужой файл"}','хвост','0123456789abcdefg'])for(const plan of [undefined,{symbol:'BTCUSDT',tf:'1h',risk:.01}]){const w=world();w.f.text=t;w.open(plan?{}:{plan});await w.go(H);A.equal(w.f.text,t);A.match(w.k.view().dead,/формата/)}
 const w=world();await w.go(60000);for(const n of [1,10,16,17,18,60]){const t=w.f.text.slice(0,n);w.f.text=t;w.open();await w.go(60000);A.equal(w.k.view().alive,true,String(n))}
});
test('источник отказал дважды подряд: причина пропуска источник, а не сон',async()=>{
 const w=world(11);await w.go(H);w.m.fail='offline';w.m.now+=22000;await w.k.look();w.m.now+=22000;await w.k.look();w.m.fail='';w.m.now+=15000;await w.k.look();A.deepEqual(w.k.view().gaps[0].why,['source']);
});
test('перезапуск без связи внутри свечи входа: это уже сделка, а не план',async()=>{
 const w=world(11);await w.until(has);w.m.now+=60000;w.m.fail='offline';w.open();await w.go(60000);const v=w.k.view();A.equal(v.plan.started,true);A.equal(v.protection,'unknown');
});
test('скачок времени источника вперёд и обратно не оставляет службу «неизвестной»',async()=>{
 for(const jump of [4000,10000,31000,60000,89000,150000])for(const cold of [false,true]){
  const w=world(11),get=w.m.get;let on=false;w.open({get:async r=>{const x=await get(r);return on&&r==='time'?{serverTime:x.serverTime+jump}:x}});await w.until(v=>has(v)&&v.protection==='ok');
  if(cold){w.f.text+='';w.k.stop();on=true;w.open({get:async r=>{const x=await get(r);return on&&r==='time'?{serverTime:x.serverTime+jump}:x}})}
  on=true;await w.go(15000);on=false;const v=await w.go(5*60000);A.equal(v.alive,true,jump+' '+cold+' '+v.trouble);
 }
});
test('сон компьютера: верные часы, сбитые и поправленные во сне',async()=>{
 for(const [before,after] of [[0,0],[-120000,0],[H,0],[-H,0],[0,60000]])for(const nap of [60000,10*60000,5*H]){
  const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.skew=before;await w.go(5*60000);w.m.now+=nap;w.slept+=nap;w.skew=after;
  // Часы прошли, счётчик стоял: до первого опроса уверенности нет.
  if(before===after)A.equal(w.k.view().protection,'unknown');
  const v=await w.go(3*60000);A.equal(v.alive,true,[before,after,nap,v.trouble].join(' '));A.ok(v.gapCount>=1);
 }
});
test('источник отстаёт понемногу или замер перед самым закрытием свечи: «стоит» не держится',async()=>{
 for(const [step,each] of [[15000,4900],[60000,20000],[1000,1000],[3000,3000]]){
  const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.m.fail='stale';w.m.stale=0;let last='';
  for(let i=0;i<120;i++){w.m.now+=step;w.m.stale+=each;await w.k.look();last=w.k.view().protection;if(w.m.stale>60000)A.equal(last,'unknown',step+' '+i)}
  w.m.fail='';const v=await w.go(2*60000);A.equal(v.alive,true,v.trouble);
 }
});
test('прыжок часов при нажатии «Закрыть» не задерживает выход; дрожание сети тоже',async()=>{
 for(const skew of [H,24*H,-H]){const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.skew=skew;const v=w.k.view();A.ok(w.send(own,'close').ok);w.skew=0;w.m.now+=1000;await w.k.look();const z=w.k.view();A.equal(z.closing,false,String(skew));A.equal(z.events.at(-1).why,'stas');A.equal(z.events.at(-1).opened,v.deal)}
 const w=world(11);await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H>10*60000);w.m.fail='stale';w.m.stale=150;A.ok(w.send(own,'close').ok);w.m.now+=100;await w.k.look();A.equal(w.k.view().closing,false);
});
test('время живое, свечи стоят больше минуты: защита неизвестна, по старой цене не закрываем',async()=>{
 const w=world(11),get=w.m.get;let cache=null;w.open({get:async r=>{const x=await get(r);if(!r.startsWith('klines'))return x;return cache==='on'?(cache=x):cache||x}});await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H<20*60000);
 cache='on';const v=await w.go(3*60000);A.equal(v.protection,'unknown');A.ok(w.send(own,'close').ok);await w.go(60000);A.equal(w.k.view().closing,true);cache=null;await w.go(15000);const z=w.k.view();A.equal(z.closing,false);A.equal(z.events.at(-1).price,w.m.at(w.m.now));
});
test('журнал появился после запуска: прочитан и продолжен',async()=>{
 const a=world(11);await a.until(has);const text=a.f.text,deal=a.k.view().deal;
 for(const plan of [undefined,{symbol:'BTCUSDT',tf:'1h',risk:.01}]){const w=world(11);w.m.now=a.m.now;w.m.fail='offline';w.f.text='';w.open({plan});await w.go(60000);w.f.text=text;w.m.fail='';const v=await w.go(60000);A.equal(v.deal,deal);A.equal(v.alive,true)}
});
test('часы компьютера спешат, источник прыгнул и вернулся: оживает за шесть минут',async()=>{
 for(const [skew,jump] of [[10000,15000],[5000,8000],[20000,31000],[80000,31000],[-10000,15000],[80000,80000]]){
  const w=world(11),get=w.m.get;let on=false;w.skew=skew;w.open({get:async r=>{const x=await get(r);return on&&r==='time'?{serverTime:x.serverTime+jump}:x}});await w.until(v=>has(v)&&v.protection==='ok');
  on=true;await w.go(2*60000);on=false;const v=await w.go(6.5*60000);A.equal(v.alive,true,skew+' '+jump+' '+v.trouble);
 }
});
test('кварц ушёл за сутки и четверо без связи: оживает сразу',async()=>{
 for(const ppm of [100,-100])for(const days of [1,4]){
  const w=world(11);await w.until(v=>has(v)&&v.protection==='ok');w.m.fail='offline';const gone=days*24*H,off=Math.round(gone*ppm/1e6);
  for(let i=0;i<days*24;i++){w.m.now+=H;await w.k.look()}w.skew+=off;w.slept-=off;w.m.fail='';const v=await w.go(60000);A.equal(v.alive,true,ppm+' '+days+' '+v.trouble);
 }
});
test('свечи замерли до конца часа и дальше: «живым» не становится ни разу',async()=>{
 const w=world(11),get=w.m.get;let cache=null;w.open({get:async r=>{const x=await get(r);if(!r.startsWith('klines'))return x;if(cache==='on')cache=x;return cache||x}});await w.until(v=>has(v)&&v.protection==='ok'&&w.m.now%H>5*60000&&w.m.now%H<10*60000);
 cache='on';const at=w.m.now;for(let i=0;i<300;i++){w.m.now+=15000;await w.k.look();if(w.m.now-at>105000)A.equal(w.k.view().alive,false,String((w.m.now-at)/1000))}
 cache=null;const v=await w.go(60000);A.equal(v.alive,true);
});
