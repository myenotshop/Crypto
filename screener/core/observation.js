'use strict';
// Only a view. It has no access to the journal, order placement, scoring or the instructor.
const Observation=(()=>{
 const versions='/* RESEARCH_ID */';
 async function windowAt({get,read,tf,parse,checked,signal,local=Date.now}){
  for(let i=0;i<2;i++){
   signal?.throwIfAborted();
   const [{serverTime},raw]=await Promise.all([get('time',signal),read()]);
   signal?.throwIfAborted();
   checked(serverTime,local());
   try{return {raw,data:parse(raw,tf,serverTime),serverTime}}
   catch(e){if(i||e.code!=='KLINE_AHEAD')throw e}
  }
 }
 function describe({symbol,tf,source,start,cut,asOf,lesson,last,stale=false}){
  if(!Number.isSafeInteger(start)||!Number.isSafeInteger(cut)||cut<=start||!['archive','live'].includes(source))throw Error('Неверный интервал');
  const unavailable=stale||source==='live'&&(!Number.isSafeInteger(asOf)||cut>asOf);
  const state=unavailable?'stale':!lesson?'off':![-1,1].includes(lesson.direction)||lesson.why?'unknown':lesson.direction===1?'up':'down';
  const simple=unavailable?[]:last.map(m=>m.tag);
  const description={stale:'срез требует обновления',off:'слой выключен',unknown:'ответа нет',up:'рост',down:'снижение'};
  const message='Л1 — '+description[state]+'. Простые точки пробного алгоритма на последнем закрытии — '+
   (unavailable?'нет свежего среза':simple.join(', ')||'нет')+'. Л1 не управляет сделками. Срез '+new Date(cut).toISOString().slice(0,16).replace('T',' ')+' UTC.';
  return Object.freeze({versions,symbol,tf,source,start,cut,asOf,state,simple:Object.freeze(simple),message,
   lessonAdmitted:false,execution:false,availabilityProven:false});
 }
 return {windowAt,describe};
})();
if(typeof module!=='undefined')module.exports=Observation;
