'use strict';
// Замечает ли Енот, что польза пропала. Правила в DRIFT.md. Только считает: сделок не открывает и лимитов не меняет.
const Drift=(()=>{
const TOP=3,FLOOR=-3,SIZES=[.005,.01,.02,.05,.1,.2],NEED=20,YEAR=365*864e5;
// Спорщик ставит в момент открытия, худший проигрыш откладывает сразу. side 1: польза ниже m. side -1: польза выше m.
// Если при каждом входе ожидаемый результат не на его стороне, его средний итог не больше 1 и need монет он наберёт не чаще чем в 1/need историй.
// Перекрытия и общие движения монет это не портят. Плохая полоса, о которой можно было знать при входе, портит.
function bettor(side,m){
 const worst=side>0?TOP-m:m-FLOOR,free=SIZES.map(()=>1/SIZES.length),open=new Map();
 if(!(worst>0))throw Error('Заявленная польза вне границ сделки.');
 return {
  open(ids){
   if(!ids.length)return;
   const a=SIZES.map((s,k)=>Math.min(s,1/(ids.length*worst))*free[k]);
   for(const id of ids)open.set(id,a);
   a.forEach((x,k)=>{free[k]=Math.max(0,free[k]-x*worst*ids.length)});
  },
  close(id,r){const a=open.get(id);if(a)a.forEach((x,k)=>{free[k]+=x*(worst+side*(m-r))})},
  // Открытые и неизвестные сделки стоят как худший проигрыш: он уже вычтен.
  worth:()=>free.reduce((s,x)=>s+x,0)
 };
}
// trades: {id,opened,closed,r}. Исход неизвестен: r null. now: всё, что закрылось позже, ещё не видно.
function events(trades,from,now){
 if(!Number.isSafeInteger(from)||typeof now!=='number'||Number.isNaN(now))throw Error('Непонятное время слежения.');
 const at=new Map(),ids=new Set(),slot=t=>at.get(t)||at.set(t,{open:[],close:[]}).get(t);
 for(const x of trades){
  if(typeof x.id!=='string'||ids.has(x.id))throw Error('Сделка записана дважды или без номера.');
  if(!Number.isSafeInteger(x.opened)||x.r!==null&&!(Number.isFinite(x.r)&&x.closed>x.opened))throw Error('Непонятная сделка: '+x.id);
  ids.add(x.id);
  if(x.opened<from||x.opened>now)continue;
  slot(x.opened).open.push(x);
  if(x.r!==null&&x.closed<=now)slot(x.closed).close.push(x);
 }
 for(const e of at.values())for(const list of [e.open,e.close])list.sort((a,b)=>a.id<b.id?-1:1);
 return [...at].sort((a,b)=>a[0]-b[0]);
}
// held: когда впервые можно было сказать «держится».
// Ответ none: польза не доказана или обещание непонятно.
// claim: mu — заявленная польза на сделку, low — её нижняя граница 95% на истории, from — с какого времени следим.
function watch(claim,trades,now=Infinity){
 const {mu,low,from}=claim;
 const list=events(trades,from,now),turns=[];
 if(!(low>0&&mu>=low&&mu<TOP))return {state:'none',seen:0,waiting:0,turns:[]};
 let need=NEED,against,back,hold,broken=false,over=false,seen=0,waiting=0,peak=1,held=null;
 const start=t=>{against=bettor(1,mu);back=null;hold=[{at:t,b:bettor(-1,mu/2)}];peak=1};
 // Каждый год новый обратный спорщик, помним двух последних: старые удачи не держат доверие вечно.
 const age=t=>{while(t>=hold.at(-1).at+YEAR)hold=[hold.at(-1),{at:hold.at(-1).at+YEAR,b:bettor(-1,mu/2)}]};
 start(from);
 for(const [t,e] of list){
  if(!back)age(t);
  // Решение в момент t не знает того, что закрылось в тот же момент.
  const ids=e.open.map(x=>x.id);
  waiting+=e.open.length;
  if(back)back.open(ids);else{against.open(ids);for(const h of hold)h.b.open(ids)}
  for(const x of e.close){
   seen++;waiting--;if(x.r<FLOOR||x.r>TOP)broken=true;if(x.r>TOP)over=true;
   if(back)back.close(x.id,x.r);else{against.close(x.id,x.r);for(const h of hold)h.b.close(x.id,x.r)}
  }
  if(!back&&held===null&&!broken&&hold[0].b.worth()>=NEED)held=t;
  if(!back){peak=Math.max(peak,against.worth());if(!over&&against.worth()>=need){turns.push({t,state:'lost',seen});back=bettor(-1,mu/2);peak=need}}
  // Результат за границами ломает счёт: доверие больше не возвращаем. Выше верхней — и тревоги не будет.
  else if(!broken&&back.worth()>=need){need*=2;turns.push({t,state:'back',seen});start(t)}
 }
 if(!back&&now<Infinity)age(now);
 const state=back?'lost':!broken&&hold[0].b.worth()>=NEED?'holds':'unknown';
 return {state,seen,waiting,turns,need,against:back||over?null:against.worth(),holds:broken?null:back?back.worth():hold[0].b.worth(),peak,broken,over,held};
}
return {watch,bettor,TOP,FLOOR,SIZES,NEED};
})();
if(typeof module!=='undefined')module.exports=Drift;
