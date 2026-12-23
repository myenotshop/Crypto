'use strict';
// Pure prefix evaluator. Inputs are closed one-minute bars [open time, O,H,L,C,quote volume].
const PlanEngine=(()=>{
  const M=60000;
  function validate(p){
    const {side:s,start,ttl,fee,low,high,trigger,stop,t1,t2}=p;
    if(![1,-1].includes(s)||!Number.isSafeInteger(start)||start<0||start%M)throw Error('Проверь направление и время старта.');
    if(!Number.isInteger(ttl)||ttl<1||ttl>360)throw Error('Срок ожидания от 1 до 360 целых минут.');
    if(!Number.isFinite(fee)||fee<0||fee>5)throw Error('Расходы за круг от 0 до 5%.');
    if(![low,high,trigger,stop,t1,t2].every(v=>Number.isFinite(v)&&v>0&&v<=1e9))throw Error('Заполни все цены положительными числами.');
    if(low>high)throw Error('Низ зоны должен быть не выше верха.');
    if(s===1?!(stop<low&&high<=trigger&&trigger<t1&&t1<t2):!(stop>high&&low>=trigger&&trigger>t1&&t1>t2))
      throw Error(s===1?'Лонг требует порядка отмена < зона ≤ пробой < цель 1 < цель 2.':'Шорт требует порядка отмена > зона ≥ пробой > цель 1 > цель 2.');
    return p;
  }
  function ratio(p,entry,target){
    validate(p);
    if(![p.t1,p.t2].includes(target)||!(entry>=p.low&&entry<=p.high))throw Error('Проверь цену расчёта.');
    const cost=entry*p.fee/100;
    return (p.side*(target-entry)-cost)/(Math.abs(entry-p.stop)+cost);
  }
  function evaluate(p,rows,asOf){
    validate(p);
    if(!Number.isSafeInteger(asOf)||asOf<p.start)throw Error('Проверь время наблюдения.');
    const s=p.side,deadline=p.start+p.ttl*M;
    let confirmed=null,events=[],last=p.start;
    function finish(state,time,price=null){
      const record={state,time,price};
      return {...record,confirmed,events:[...events,record]};
    }
    for(const row of rows){
      if(!Array.isArray(row)||row.length<5||!Number.isSafeInteger(row[0]))return finish('gap',last);
      const [t,o,h,l,c]=row;
      if(t+M>asOf)break;
      if(t>=deadline)break;
      if(t!==last||![o,h,l,c].every(x=>x>0&&Number.isFinite(x))||l>Math.min(o,c)||h<Math.max(o,c))return finish('gap',last);
      last=t+M;
      const invalid=s===1?l<p.stop:h>p.stop, target=s===1?h>=p.t1:l<=p.t1;
      const touch=l<=p.high&&h>=p.low;
      if(s*(o-p.stop)<0)return finish('cancel',t,o);
      if(s*(o-p.t1)>=0)return finish('miss',t,o);
      // No simulated fill. Ambiguous minutes never create a trade or a return.
      if(invalid&&target)return finish('unclear',t);
      if(invalid)return finish('cancel',t,s===1?l:h);
      if(confirmed!==null){
        if(touch&&target)return finish('unclear',t);
        if(target)return finish('miss',t,p.t1);
        if(s===1?o<p.low:o>p.high)return finish('jump',t,o);
        if(touch)return finish('touch',t);
      } else {
        if(target)return finish('miss',t,p.t1);
        if(last%300000===0&&last-300000>=p.start){
          if(s*(c-p.trigger)>0&&last<deadline){
            confirmed=last;events.push({state:'confirmed',time:last,price:c});
          }else events.push({state:'close',time:last,price:c});
        }
      }
    }
    if(last+M<=Math.min(asOf,deadline))return finish('gap',last);
    if(asOf>=deadline)return finish('expired',deadline);
    return {state:confirmed===null?'wait':'return',confirmed,time:last,events,price:null};
  }
  return {validate,evaluate,ratio};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=PlanEngine;
