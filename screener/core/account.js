'use strict';
// Итог виртуального счёта по журналу. Пополнение не считается заработком. Правила в VIRTUAL.md.
const Virtual=(()=>{
function summary(events,start=1000){
 const s={start,deposited:start,refills:0,equity:start,earned:0,lost:0,trades:0,wins:0,costs:0,drop:0,dropShare:0};
 let peak=start;
 for(const e of events){
  if(e.type==='refill'){s.deposited+=e.amount;s.refills++;s.equity+=e.amount;peak+=e.amount}
  if(e.type!=='exit')continue;
  s.trades++;s.equity+=e.net;s.costs+=e.costs+(e.funding||0);
  if(e.net>0){s.earned+=e.net;s.wins++}else s.lost-=e.net;
  peak=Math.max(peak,s.equity);
  s.drop=Math.max(s.drop,peak-s.equity);s.dropShare=Math.max(s.dropShare,(peak-s.equity)/peak);
 }
 return finish(s);
}
// Проценты всегда от всех внесённых денег.
function finish(s){
 s.net=s.equity-s.deposited;
 for(const k of ['net','earned','lost'])s[k+'Share']=s.deposited?s[k]/s.deposited:0;
 return s;
}
// Общий итог по многим прогонам. Просадка берётся наибольшая, остальное складывается.
function total(list){
 const s={runs:list.length,broke:0,drop:0,dropShare:0};
 for(const k of ['start','deposited','refills','equity','earned','lost','trades','wins','costs'])s[k]=list.reduce((a,x)=>a+x[k],0);
 for(const x of list){s.broke+=x.refills>0;s.drop=Math.max(s.drop,x.drop);s.dropShare=Math.max(s.dropShare,x.dropShare)}
 return finish(s);
}
// Журнал обязан сам объяснять свой счёт, внесённое, позицию и план. Иначе продолжать его нельзя.
function agree(events,state){
 const s=summary(events,state.start),near=(a,b)=>Math.abs(a-b)<=1e-6*Math.max(1,Math.abs(a));let pos=null,plan=null;
 for(const e of events){
  if(e.type==='plan')plan=e;
  if(e.type==='enter'){if(pos||!plan||plan.t!==e.t||plan.d!==e.d||plan.stop!==e.stop)return false;pos=e;plan=null}
  if(e.type==='exit'){if(!pos||pos.t!==e.opened||pos.qty!==e.qty||pos.entry!==e.entry)return false;pos=null}
  if(e.type==='skip'&&plan&&e.t===plan.t)plan=null;
 }
 const p=state.pos,q=state.plan;
 return near(s.equity,state.equity)&&s.deposited===state.deposited&&s.refills===state.refills&&!!p===!!pos&&!!q===!!plan&&
  (!p||['t','d','qty','entry','stop','target'].every(k=>p[k]===pos[k]))&&(!q||q.d===plan.d&&q.stop===plan.stop&&q.bar===plan.t);
}
return {summary,total,agree};
})();
if(typeof module!=='undefined')module.exports=Virtual;
