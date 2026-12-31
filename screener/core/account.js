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
return {summary,total};
})();
if(typeof module!=='undefined')module.exports=Virtual;
