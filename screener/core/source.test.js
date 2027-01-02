'use strict';
// Только искусственные ответы. Доступа к бирже, журналу, тренировочным и контрольным данным нет.
const test=require('node:test'),A=require('node:assert/strict');
const Source=require('./source.js'),Market=require('./market.js');
const H=3600000,T=Date.UTC(2024,0,1),time=i=>T+Math.round(i*H);
const candle=(i,c=10)=>[time(i),10,12,9,c,2,time(i+1)-1,3,8];
const candles=(n,c)=>Array.from({length:n},(_,i)=>candle(i,c));
const future={code:'KLINE_AHEAD'},unknown={code:'FUNDING_UNVERIFIED'};
function feed(times,pages,options={}){
 const calls=[];let clock=0,page=0;
 const get=async(q,signal)=>{
  calls.push([q,signal]);
  if(q==='time')return {serverTime:times[clock++]};
  A.match(q,/^klines\?/);
  const part=pages[page++];
  return typeof part==='function'?part():part;
 };
 return {calls,...Source.make(get,{local:()=>times[clock-1],...options})};
}
test('01:30 не превращает начала 01 и 02 в закрытые свечи',async()=>{
 const now=time(1.5),bad=candles(4);
 A.throws(()=>Market.parse(bad,'1h',now),future);
 const s=feed([now,now],[bad,bad]);
 await A.rejects(s.pull('TEST','1h',T),future);A.equal(s.calls.length,4);
});
test('поток согласован, повтор не нужен, последнюю без подтверждения не записываем',async()=>{
 const now=time(2),s=feed([now,now],[candles(3),candles(2),[]]);
 const d=await s.pull('TEST','1h',T);
 A.deepEqual(d.closed.map(r=>r[0]),[T,time(1)]);A.equal(d.open[0],now);A.equal(s.calls.length,2);
 const q=await s.pull('TEST','1h',T);
 A.equal(q.open,null);A.equal(q.closed.length,1);A.equal(s.calls.length,5);
});
test('при гонке новый запрос времени и всех страниц, новая проверка часов и тот же сигнал',async()=>{
 const a=time(2)-1,b=time(2)+1,checked=[],signal=new AbortController().signal;
 const s=feed([a,b],[[candle(0)],candles(3).slice(1),candles(3,11)],{checked:(t,l)=>checked.push([t,l])});
 const d=await s.pull('TEST','1h',T,signal);
 A.deepEqual(checked,[[a,a],[b,b]]);A.equal(s.calls.length,5);
 A.ok(s.calls.every(c=>c[1]===signal));A.equal(s.calls[1][0],s.calls[4][0]);
 A.equal(d.now,b);A.equal(d.shift,0);A.deepEqual(d.closed.map(r=>r[4]),[11,11]);A.equal(d.open[4],11);
});
test('фиксированный источник не переходит на другой момент даже при расхождении в 1 мс',async()=>{
 const a=time(2)-1,b=time(2);
 const s=feed([a,b],[candles(3),candles(3)],{fixedAt:a});
 await A.rejects(s.pull('TEST','1h',T),future);A.equal(s.calls.length,2);
 const drift=feed([b],[candles(3)],{fixedAt:a});
 await A.rejects(drift.pull('TEST','1h',T),/срез/);A.equal(drift.calls.length,1);
 const good=feed([b],[candles(3)],{fixedAt:b});A.equal((await good.pull('TEST','1h',T)).now,b);
});
test('вторая метка времени отклоняется при откате и при рассогласовании часов',async()=>{
 const now=time(2)-1;
 for(const t of [now-1,now+90001]){
  const s=feed([now,t],[candles(3)],{local:()=>now});
  await A.rejects(s.pull('TEST','1h',T),/устаревший|расходятся/);A.equal(s.calls.length,3);
 }
});
test('отмена, отказ транспорта и повреждённая свеча не запускают повтор',async()=>{
 const ctrl=new AbortController();
 const now=time(1.5);
 const s=feed([now],[()=>{ctrl.abort();return candles(3)}]);
 await A.rejects(s.pull('TEST','1h',T,ctrl.signal),{name:'AbortError'});A.equal(s.calls.length,2);
 const bad=feed([now],[[candle(0),candle(2)]]);
 await A.rejects(bad.pull('TEST','1h',T),/Разрыв/);A.equal(bad.calls.length,2);
 const broken=feed([now],[()=>{throw Object.assign(Error('сеть'),future)}]);
 await A.rejects(broken.pull('TEST','1h',T),/сеть/);A.equal(broken.calls.length,2);
});
const rate=(i,offset=3)=>({fundingTime:time(i)+offset,fundingRate:'0.001'});
const rates=(hours,expected,until=12,from=0)=>Source.make(async()=>hours.map(i=>typeof i==='number'?rate(i):i),{
 expectedFunding:()=>expected.map(time)
}).rates('TEST',time(from),time(until));
test('один ответ 00, 08, 12 принимается при смене 8→4, отклоняется при постоянных 4 ч',async()=>{
 const received=[0,8,12];
 await A.rejects(rates(received,[0,4,8,12]),unknown);
 A.equal((await rates(received,[0,8,12])).length,3);
 A.equal((await rates([0,4,8,12],[0,4,8,12])).length,4);
 A.equal((await rates([0,8,16],[0,8,16],16)).length,3);
});
test('исчезновение с любого края, дубль, лишняя, перепутанная или смещённая ставка',async()=>{
 for(const got of [[-4,4,8,12],[0,4,8,16],[0,4,rate(4,4),8,12],[0,2,4,8,12],[0,8,4,12],[0,4,8,rate(12,30001)]]){
  await A.rejects(rates(got,[0,4,8,12]),unknown);
 }
 A.equal((await rates([-4,0,4,8,rate(12,30000),16],[0,4,8,12])).length,6);
});
test('расписание на нужный инструмент и даты, включая допустимое отсутствие списаний',async()=>{
 const signal=new AbortController().signal,seen=[];
 const s=Source.make(async()=>[rate(0),rate(4)],{requireFundingSchedule:true,
  expectedFunding:async(...args)=>{seen.push(args);return []}});
 A.equal((await s.rates('TEST',time(1),time(3),signal)).length,2);
 A.deepEqual(seen,[['TEST',time(1),time(3),signal]]);
});
test('без достоверного расписания строгий режим не возвращает сумму или список для расчёта',async()=>{
 for(const expectedFunding of [undefined,null,()=>null,()=>undefined,()=>[T,T,time(8)],()=>[T,NaN,time(8)],()=>[T,time(8),time(4)]]){
  const s=Source.make(async()=>[rate(0),rate(4),rate(8)],{requireFundingSchedule:true,expectedFunding});
  await A.rejects(s.rates('TEST',T,time(8)),unknown);
 }
 const s=Source.make(async()=>[rate(0)],{expectedFunding:()=>null});
 await A.rejects(s.rates('TEST',T,T),unknown);
});
test('без расписания прежнее ограничение 8 ч не доказывает полноту 4 ч',async()=>{
 const s=Source.make(async()=>[rate(0),rate(8),rate(12)]);
 A.equal((await s.rates('TEST',T,time(12))).length,3);
 const bad=Source.make(async()=>[rate(0),rate(16)]);
 await A.rejects(bad.rates('TEST',T,time(16)),/ставки финансирования/);
});
test('повтор не допускает отката даже с заменённой проверкой часов',async()=>{
 const now=time(2)-1;
 const s=feed([now,now-1],[candles(3),candles(2)],{checked(){}});
 await A.rejects(s.pull('TEST','1h',T),/устаревший/);A.equal(s.calls.length,3);
});
test('срез ставок не сдвигается на более позднее списание',async()=>{
 const s=Source.make(async()=>[rate(0),rate(4)],{fixedAt:time(4),expectedFunding:()=>[T,time(4)]});
 await A.rejects(s.rates('TEST',T,time(4)),unknown);
 await A.rejects(s.rates('TEST',T,time(8)),unknown);
});
test('сбой сведений о расписании, неверный диапазон, лишняя запись между часами и мнимый ноль',async()=>{
 const s=Source.make(async()=>[],{expectedFunding:async()=>{throw Error('нет данных')}});
 await A.rejects(s.rates('TEST',T,time(8)),e=>e.code===unknown.code&&e.cause?.message==='нет данных');
 await A.rejects(rates([0],[],1,2),unknown);
 await A.rejects(rates([0,rate(0,900000),4],[4],4,.1),unknown);
 await A.rejects(rates([0,rate(4,-50000)],[],4-1/60,1),unknown);
 for(const fundingRate of [' ',false,[],null])await A.rejects(rates([{...rate(0),fundingRate},4],[0,4],4),unknown);
});
test('на двух страницах ставок проверяется и пропуск на стыке',async()=>{
 const expected=Array.from({length:1002},(_,i)=>time(i*4));
 const run=async lost=>{
  let page=0;
  const src=Source.make(async q=>{
   if(!page++)return expected.slice(0,1000).map((_,i)=>rate(i*4));
   A.ok(q.includes('startTime='+(expected[999]+4)+'&'));
   return lost?[rate(1001*4)]:[rate(1000*4),rate(1001*4)];
  },{expectedFunding:()=>expected});
  return src.rates('TEST',T,expected.at(-1));
 };
 A.equal((await run(false)).length,1002);await A.rejects(run(true),unknown);
});
