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
  // Offline replay only. evaluate() is a notification, never a fill filter.
  // Delay is in complete M1 bars. The caller must choose it explicitly.
  function simulateLimit(p,rows,asOf,{entry,delay}){
    const observer=evaluate(p,rows,asOf);
    if(!Number.isFinite(entry)||entry<p.low||entry>p.high||
       !Number.isSafeInteger(delay)||delay<0||delay>360)throw Error('Проверь лимит и задержку.');
    const s=p.side,expiry=p.start+p.ttl*M,from=observer.confirmed;
    const active=from===null?null:from+delay*M;
    const events=[];
    const finish=(state,reason,extra={})=>({observer:observer.state,confirmed:from,
      eligibleAt:active,state,reason,events,net:null,...extra});
    if(from===null)return finish('none',observer.state);
    let filled=false,t=from;
    const reached=(x,y)=>s*(x-y)>=0;
    const netAt=x=>s*(x-entry)-(entry+x)*p.fee/200;
    function exit(reason,x){
      events.push({kind:reason,bar:t,price:x});
      return finish('closed',reason,{net:netAt(x)});
    }
    // Do not stop following an open position at the entry deadline.
    for(;t+M<=asOf;t+=M){
      if(!filled&&t>=expiry)return finish('none','expired');
      const row=rows[(t-p.start)/M];
      if(!Array.isArray(row)||row[0]!==t)return finish('unknown','gap');
      const [,o,h,l,c]=row;
      if(![o,h,l,c].every(x=>Number.isFinite(x)&&x>0)||l>Math.min(o,c)||h<Math.max(o,c))
        return finish('unknown','bad-bar');
      const bad=s===1?l:h,good=s===1?h:l;
      const hit=reached(entry,bad),stop=reached(p.stop,bad),target=reached(good,p.t1);
      if(t<active){
        // A late approval cannot claim a previous retest.
        if(hit||target)return finish('none','before-active');
        continue;
      }
      if(!filled){
        if(reached(o,p.t1))return finish('none','target-first');
        if(!hit){
          if(target)return finish('none','target-first');
          continue;
        }
        if(reached(p.stop,o))
          return finish('unknown','gap-through-stop',{possibleNet:netAt(o)});
        // If the open did not fill the order, the high/low order is not known.
        if(target&&!reached(entry,o))
          return finish('unknown','entry-order',{possibleNet:stop?netAt(p.stop):null});
        filled=true;
        events.push({kind:'entry',bar:t,price:entry});
      }else{
        if(reached(p.stop,o))return exit('stop-gap',o);
        if(reached(o,p.t1))return exit('target',p.t1);
      }
      if(stop&&target)return finish('unknown','exit-order',{possibleNet:netAt(p.stop)});
      if(stop)return exit('stop',p.stop);
      if(target)return exit('target',p.t1);
    }
    if(filled)return finish('open','end');
    return asOf>=expiry?finish('none','expired'):finish('waiting',asOf<active?'delay':'limit');
  }
  return {validate,evaluate,ratio,simulateLimit};
})();
if(typeof module!=='undefined'&&module.exports)module.exports=PlanEngine;
