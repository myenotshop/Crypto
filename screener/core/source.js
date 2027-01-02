'use strict';
// Свечи и ставки Binance для записи в журнал. Общее для экрана и службы: здесь только сверка ответов, запрос даёт get.
const Source=(()=>{
const M=typeof Market==='undefined'?require('./market.js'):Market;
const GAP='Binance прислал не все свечи. Ничего не записываю.',BACK=250;
const size=tf=>M.next(0,tf);
// Свежесть ответа. Свечи и время могут согласованно прийти из прошлого, поэтому сверяемся с часами компьютера
// и не принимаем время раньше уже принятого. Граница 90 с та же, что в журнале радара.
function fresh(){
 let last=0;
 return (server,local)=>{
  if(!Number.isSafeInteger(server)||Math.abs(server-local)>90000)throw Error('Часы компьютера и Binance расходятся больше чем на 90 секунд. Проверь время на компьютере.');
  if(server<last)throw Error('Пришёл устаревший ответ Binance.');
  last=server;
 };
}
function make(get,{checked=fresh(),local=Date.now,fixedAt,expectedFunding,requireFundingSchedule=false}={}){
 if(fixedAt!==undefined&&!Number.isSafeInteger(fixedAt))throw Error('Нет времени фиксированного среза.');
 const births=new Map();
 // Самая первая свеча пары. Нужна, только если история началась позже запроса: монета новая или ответ обрезан.
 // Запоминаем только совпавший ответ, чтобы одна ошибка биржи не мешала восстановлению.
 async function born(symbol,tf,start,signal){
  const key=symbol+' '+tf;
  if(births.get(key)===start)return true;
  if((await get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&startTime=0&limit=1',signal))?.[0]?.[0]!==start)return false;
  births.set(key,start);return true;
 }
 // Все свечи с first до текущей. Каждая страница обязана начаться ровно там, где кончилась прежняя.
 async function pages(symbol,tf,first,signal,serverTime){
  let raw=[],at=first;
  // Страница короче запрошенной не означает конец данных, поэтому идём до времени биржи.
  for(let left=Math.ceil((serverTime-first)/size(tf)/500)+2;at<=serverTime;left--){
   if(!left)throw Error(GAP);
   const part=await get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&startTime='+at+'&limit=1000',signal);
   if(!Array.isArray(part))throw Error(GAP);
   if(!part.length)break;
   const start=part[0]?.[0];
   if(start!==at&&(raw.length||!(start>at)||!await born(symbol,tf,start,signal)))throw Error(GAP);
   raw=raw.concat(part);at=M.next(part.at(-1)?.[0],tf);
   if(!(at>start))throw Error(GAP);
  }
  return raw;
 }
 // При переходе границы свечи в потоке заново читаем часы и все страницы один раз.
 // Для записи fixedAt часы источника должны совпадать со срезом. Двигать срез нельзя.
 async function pull(symbol,tf,first,signal){
  let previous;
  for(;;){
   signal?.throwIfAborted?.();
   const serverTime=(await get('time',signal))?.serverTime;
   if(fixedAt!==undefined&&serverTime!==fixedAt)throw Error('Время источника отличается от фиксированного среза.');
   if(previous!==undefined&&serverTime<previous)throw Error('Пришёл устаревший ответ Binance.');
   checked(serverTime,local());
   const raw=await pages(symbol,tf,first,signal,serverTime);
   signal?.throwIfAborted?.();
   const shift=serverTime-local();
   let d;
   try{d=M.parse(raw,tf,serverTime)}
   catch(e){
    if(previous!==undefined||fixedAt!==undefined||e.code!=='KLINE_AHEAD')throw e;
    previous=serverTime;
    continue;
   }
   // Без следующей свечи последняя закрыта только по часам: свечи могли отстать от времени биржи. Ждём подтверждения.
   if(!d.open)d.closed.pop();
   if(!d.closed.length)throw Error(GAP);
   return {now:serverTime,shift,...d};
  }
 }
 // Свечи для продолжения журнала: сама последняя записанная и всё до неё, что нужно расчёту.
 async function since(symbol,tf,from,cursor,signal){
  const d=await pull(symbol,tf,from-BACK*size(tf),signal);
  if(d.closed[0][0]>from||d.closed.at(-1)[0]<cursor)throw Error(GAP);
  return d;
 }
 // Ставки финансирования от начала позиции до открытия последней закрытой свечи. Перерыв между списаниями не больше 8 часов.
 async function rates(symbol,from,until,signal){
  const HOUR=3600000,GAP8=8*HOUR,out=[];
  const fail=(why='Binance прислал не все ставки финансирования.',cause)=>{
   throw Object.assign(Error(why+' Ничего не записываю.',{cause}),{code:'FUNDING_UNVERIFIED'});
  };
  if(fixedAt!==undefined&&until>fixedAt)fail('Ставки запрошены за пределами среза.');
  // Независимые моменты списаний в UTC мс на [from,until]. Пустой список и отсутствие сведений различаются.
  let expected;
  if(requireFundingSchedule||expectedFunding!==undefined){
   if(!Number.isSafeInteger(from)||!Number.isSafeInteger(until)||until<from)fail('Неверный период проверки ставок.');
   if(typeof expectedFunding!=='function')fail('Расписание ставок финансирования неизвестно.');
   let schedule;
   try{schedule=await expectedFunding(symbol,from,until,signal)}
   catch(e){
    if(e?.name==='AbortError')throw e;
    fail('Не получено расписание ставок финансирования.',e);
   }
   if(!Array.isArray(schedule))fail('Расписание ставок финансирования неизвестно.');
   expected=Array.from(schedule);
   if(expected.some((t,i)=>!Number.isSafeInteger(t)||t%HOUR!==0||t<from||t>until||i&&t<=expected[i-1]))fail('Ошибка в расписании ставок финансирования.');
  }
  for(let at=from-GAP8-60000;;at=out.at(-1)[0]+1){
   const part=await get('fundingRate?symbol='+encodeURIComponent(symbol)+'&startTime='+at+'&limit=1000',signal);
   if(!Array.isArray(part))fail();
   for(const x of part){
    if(expected&&[x?.fundingTime,x?.fundingRate].some(v=>typeof v!=='number'&&(typeof v!=='string'||!v.trim())))fail();
    const t=Number(x?.fundingTime),r=x?.fundingRate===''||x?.fundingRate==null?NaN:Number(x.fundingRate);
    if(!Number.isSafeInteger(t)||!Number.isFinite(r)||t<at||out.length&&t<=out.at(-1)[0])fail();
    out.push([t,r]);
   }
   if(part.length<1000)break;
  }
  if(fixedAt!==undefined&&out.at(-1)?.[0]>fixedAt)fail('Ставка получена за пределами среза.');
  const slots=out.map(x=>Math.round(x[0]/HOUR)*HOUR);
  if(!slots.length||slots[0]>from||until-slots.at(-1)>=GAP8||slots.some((t,i)=>i&&t-slots[i-1]>GAP8))fail();
  if(expected){
   // Сравниваем все списания ровно один раз. В trade.js границы списания учитывают 30 с.
   let n=0;
   for(const [i,t] of slots.entries()){
    const actual=out[i][0];
    if((t<from||t>until)&&(actual<from||actual>until+30000))continue;
    if(t!==expected[n++]||Math.abs(actual-t)>30000)fail('Ставки финансирования расходятся с расписанием.');
   }
   if(n!==expected.length)fail();
  }
  return out;
 }
 return {pull,since,rates};
}
return {make,fresh,size,BACK};
})();
if(typeof module!=='undefined')module.exports=Source;
