'use strict';
// Пробная сделка по уроку 1. Один движок для живого наблюдения, повтора и бэктеста. Правила в PROTOCOL.md.
// Решение принимается на закрытии свечи, исполнение начинается со следующей. Настоящих заявок нет.
const Trade=(()=>{
const M=typeof Market==='undefined'?require('./market.js'):Market;
const base={width:1,target:2,buffer:.1,atr:14,fee:.0005,slip:.0002,maxCost:.25,risk:.01,leverage:1,refill:true,least:5,late:120000};
// stake: если задан, риск считается от него, а не от текущего счёта.
// late: решение, увиденное позже чем через столько мс после закрытия свечи, в сделку не превращается. Нужен opt.now, правила в GUARD.md.
// refill: когда денег не хватает на заявку в least USDT, счёт пополняется на начальную сумму start. Правила в VIRTUAL.md.
const create=(equity=1000,cursor=-1,start=equity)=>({cursor,start,equity,deposited:equity,refills:0,pos:null,plan:null});
// Все структурные решения заранее по индексу подтверждающей свечи. Метка известна только с этой свечи.
function decisions(rows,width){
 const at=new Map(),tag={};
 const points=M.marks(rows,width).sort((a,b)=>a.confirm-b.confirm||a.i-b.i);
 for(let k=0;k<points.length;){
  const i=points[k].confirm,now=[];
  while(points[k]?.confirm===i){now.push(points[k]);tag[points[k].low]=points[k].tag;k++}
  for(const m of now){
   const d=m.low?1:-1;
   if(m.tag!==(m.low?'HL':'LH'))continue;
   at.set(i,(at.get(i)||[]).concat({d,p:m.p,t:rows[m.i][0],tag:m.tag,other:tag[!m.low]||null,trend:tag[!m.low]===(m.low?'HH':'LL')}));
  }
 }
 return at;
}
function atr(rows,i,n){
 if(i<n)return null;
 let s=0;
 for(let k=i-n+1;k<=i;k++)s+=Math.max(rows[k][2],rows[k-1][4])-Math.min(rows[k][3],rows[k-1][4]);
 return s/n;
}
const side=c=>c.fee+c.slip;
// Позиция открыта после from, списание в момент t учитывается, если она ещё открыта.
function funding(list,d,qty,rows,a,b,from){
 if(!list)return null;
 let lo=0,hi=list.length;
 while(lo<hi){const m=lo+hi>>1;if(list[m][0]>from+30000)hi=m;else lo=m+1}
 let sum=0;
 for(let k=lo,i=a;k<list.length&&list[k][0]<=rows[b][0]+30000;k++){
  while(i<b&&rows[i+1][0]<=list[k][0]+30000)i++;
  sum+=d*qty*rows[i][1]*list[k][1];
 }
 return sum;
}
function close(state,rows,i,tf,cfg,opt,price,why){
 const p=state.pos,gross=p.d*(price-p.entry)*p.qty,costs=side(cfg)*(p.entry+price)*p.qty;
 let a=i;while(a>0&&rows[a][0]>p.t)a--;
 const paid=funding(opt.funding,p.d,p.qty,rows,a,i,p.t);
 const net=gross-costs-(paid||0),money=p.risk*p.qty;
 state.equity+=net;state.pos=null;
 return {type:'exit',t:M.next(rows[i][0],tf),bar:rows[i][0],d:p.d,opened:p.t,entry:p.entry,stop:p.stop,target:p.target,price,why,qty:p.qty,gross,costs,funding:paid,net,r:gross/money,netR:net/money,equity:state.equity};
}
const amount=(equity,price,stop,cfg)=>Math.min((cfg.stake||equity)*cfg.risk/(Math.abs(price-stop)+side(cfg)*(price+stop)),equity*cfg.leverage/price);
const enough=(equity,price,stop,cfg)=>amount(equity,price,stop,cfg)*price>=cfg.least*(1-1e-9)&&equity>=(cfg.stake||0)*cfg.risk*(1-1e-9);
// Одна проверка открытия для предварительного показа, восстановления и наблюдения.
function entry(equity,{d,stop,bar:t},price,cfg){
 const risk=d*(price-stop);
 if(!(risk>0))return {why:'gap'};
 if(!enough(equity,price,stop,cfg))return {why:'money'};
 return {pos:{d,t,entry:price,stop,target:price+d*cfg.target*risk,risk,qty:amount(equity,price,stop,cfg)}};
}
// Конец данных. why 'delisted': монету сняли с торгов. bad: худшая цена последних суток или стоп, что хуже.
function finish(state,rows,tf,cfg=base,opt={},why='delisted',bad=false){
 state.plan=null;
 const p=state.pos;let i=rows.length-1;
 if(!p)return [];
 // После снятия архив ещё пишет пустые свечи, цены в них нет.
 while(rows[i][5]===0&&rows[i][0]>p.t)i--;
 let price=rows[i][4];
 if(bad){
  const day=rows.slice(0,i+1).filter(r=>r[0]>=M.next(rows[i][0],tf)-864e5);
  price=p.d>0?Math.min(p.stop,...day.map(r=>r[3])):Math.max(p.stop,...day.map(r=>r[2]));
 }
 return [close(state,rows,i,tf,cfg,opt,price,why)];
}
// Обработать закрытые свечи после state.cursor. Состояние обычный JSON, его можно сохранить и продолжить.
function advance(state,rows,tf,cfg=base,opt={}){
 // admission передаёт только наблюдатель. Реконструкция оставляет план до следующей свечи.
 const strict=Object.hasOwn(opt,'admission'),proof=opt.admission;
 if(strict&&state.plan)throw Error('Нельзя переносить непроверенный план в режим наблюдения.');
 const at=opt.at||decisions(rows,cfg.width),out=[];
 let i=rows.findIndex(r=>r[0]>state.cursor);
 if(i<0)return out;
 for(;i<rows.length;i++){
  const [t,o,h,l,c]=rows[i];
  if(state.plan){
   const p=state.plan;
   if(t!==p.bar)throw Error('Пропущена свеча входа.');
   const result=entry(state.equity,p,o,cfg);
   state.plan=null;
   if(result.why)out.push({type:'skip',t,d:p.d,why:result.why});
   else{state.pos=result.pos;out.push({type:'enter',...state.pos})}
  }
  const p=state.pos;
  if(p){
   const opened=p.t===t,hit=p.d>0?l<=p.stop:h>=p.stop,goal=p.d>0?h>=p.target:l<=p.target;
   // Открытие новой свечи известно раньше её теней.
   if(!opened&&p.d*(o-p.stop)<=0)out.push(close(state,rows,i,tf,cfg,opt,o,'gap'));
   else if(!opened&&p.d*(o-p.target)>=0)out.push(close(state,rows,i,tf,cfg,opt,p.target,'target'));
   else if(hit)out.push(close(state,rows,i,tf,cfg,opt,p.stop,goal?'both':'stop'));
   else if(goal)out.push(close(state,rows,i,tf,cfg,opt,p.target,'target'));
  }
  for(let s of at.get(i)||[]){
   const known=M.next(t,tf),range=atr(rows,i,cfg.atr);
   const skip=(why,more)=>out.push({type:'skip',t:known,d:s.d,tag:s.tag,other:s.other,why,...more});
   if(!s.trend){skip('trend');continue}
   if(range===null){skip('short');continue}
   if(state.pos||state.plan){skip('busy');continue}
   let d=s.d,stop=s.p-d*cfg.buffer*range;
   if(opt.flip?.()){const far=Math.abs(c-stop);d=-d;stop=c-d*far}
   const share=side(cfg)*2*c/Math.abs(c-stop);
   if(!(share<=cfg.maxCost)){skip('cost',{share});continue}
   if(opt.now-known>cfg.late){skip('late');continue}
   // При догоняющем расчёте нельзя принять прошлое открытие за текущее.
   if(strict&&(proof?.fresh!==true||proof.open?.[0]!==known||!Number.isSafeInteger(opt.now)||
    opt.now<known||opt.now>=M.next(known,tf)||!(Number.isFinite(proof.open[1])&&proof.open[1]>0))){
    skip('unverified');continue;
   }
   // Вносим столько раз, сколько нужно на заявку. Если не помогут и десять, не вносим ничего.
   let times=0;
   while(times<=10&&!enough(state.equity+times*state.start,c,stop,cfg))times++;
   if(times>(cfg.refill?10:0)){skip('money');continue}
   const plan={d,stop,bar:known};
   let admitted;
   if(strict){
    let equity=state.equity;
    for(let j=0;j<times;j++)equity+=state.start;
    admitted=entry(equity,plan,proof.open[1],cfg);
    if(admitted.why){skip(admitted.why);continue}
   }
   for(;times;times--){
    state.equity+=state.start;state.deposited+=state.start;state.refills++;
    out.push({type:'refill',t:known,amount:state.start,equity:state.equity,deposited:state.deposited,count:state.refills});
   }
   out.push({type:'plan',t:known,d,stop,tag:s.tag,other:s.other,point:s.t,price:c,share});
   // Увидели открытие. В той же записи учитываем виртуальный вход, без чтения теней новой свечи.
   if(strict){state.pos=admitted.pos;out.push({type:'enter',...state.pos})}
   else state.plan=plan;
  }
  state.cursor=t;
 }
 return out;
}
return {base,create,decisions,advance,finish,atr,entry,enough};
})();
if(typeof module!=='undefined')module.exports=Trade;
