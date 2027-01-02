'use strict';
// Память похожих сделок. Правила в MEMORY.md. Только советует: сделок не открывает и лимитов не меняет.
const Memory=(()=>{
const T=typeof Trade==='undefined'?require('./trade.js'):Trade,D=typeof Drift==='undefined'?require('./drift.js'):Drift;
const DAY=864e5,NEAR=7*DAY,OLD=365*DAY,LIMIT=1,LEAST=30,WEEKS=10,SPEAK=20,STOP=5,HISTORY=168;
// Четыре числа, известные на закрытии свечи i. d — сторона, stop — цена стопа. null: истории мало.
function features(rows,i,d,stop){
 if(i<HISTORY)return null;
 const c=rows[i][4],a=T.atr(rows,i,14),gap=Math.abs(c-stop);
 let day=0,past=0;
 for(let k=i-HISTORY+1;k<=i;k++)if(k>i-24)day+=rows[k][5];else past+=rows[k][5];
 if(!(a>0&&gap>0&&day>0&&past>0))return null;
 return [Math.log(gap/a),d*(c-rows[i-24][4])/(a*Math.sqrt(24)),d*(c-rows[i-HISTORY][4])/(a*Math.sqrt(HISTORY)),Math.log(day*6/past)];
}
const week=t=>Math.floor((t-4*DAY)/(7*DAY)),key=x=>x.map(v=>+v.toFixed(9)+0).join();
const order=(a,b)=>a.opened-b.opened||(a.id<b.id?-1:a.id>b.id?1:0);
const vector=x=>Array.isArray(x)&&x.length===4&&[0,1,2,3].every(k=>Number.isFinite(x[k]));
// cases: {id,opened,closed,r,x}. Исход неизвестен: r null. Порядок не важен, он задаётся здесь.
function store(cases){
 const ids=new Set();
 for(const c of cases){
  if(typeof c.id!=='string'||!c.id||ids.has(c.id))throw Error('Случай записан дважды или без номера.');
  if(!Number.isSafeInteger(c.opened)||c.r!==null&&!(Number.isFinite(c.r)&&Number.isSafeInteger(c.closed)&&c.closed>c.opened))throw Error('Непонятный случай: '+c.id);
  if(c.x!==null&&!vector(c.x))throw Error('Непонятные признаки: '+c.id);
  ids.add(c.id);
 }
 return [...cases].sort(order).map(c=>({...c,key:c.x&&key(c.x)}));
}
// Подготовка один раз для всей серии запросов. Код ключа нужен только для сравнения на равенство.
function prepare(list){
 let valid=0;
 const n=list.length,keys=new Map(),code=new Uint32Array(n),opened=new Float64Array(n),closed=new Float64Array(n);
 const x=Array.from({length:4},()=>new Float64Array(n)),r=new Float64Array(n),weeks=new Int32Array(n);
 for(let i=0;i<n;i++){
  const c=list[i];
  opened[i]=c.opened;closed[i]=c.r===null?Infinity:c.closed;r[i]=c.r??0;weeks[i]=week(c.opened);
  if(!c.x)continue;
  valid++;
  if(!keys.has(c.key))keys.set(c.key,keys.size+1);
  code[i]=keys.get(c.key);
  for(let k=0;k<4;k++)x[k][i]=c.x[k];
 }
 return {twins:keys.size<valid,list,keys,code,opened,closed,x,r,weeks,fit:new Uint32Array(n),seen:new Uint32Array(n+1),stamp:0};
}
// Разброс в два прохода относительно первой точки. Константа даёт ровно ноль.
// Пересчёт в другой единице измерения нужен при переполнении или потере очень малых квадратов.
function spread(column,fit,n,sum){
 if(Number.isFinite(sum)&&sum/n>=2**-1022)return [Math.sqrt(sum/n),1];
 const a=column[fit[0]];
 let unit=Math.abs(a),constant=true;
 for(let i=1;i<n;i++){
  const x=column[fit[i]];
  if(x!==a)constant=false;
  unit=Math.max(unit,Math.abs(x));
 }
 if(constant)return [0,1];
 const origin=a/unit;
 let mean=0;
 for(let i=0;i<n;i++)mean+=column[fit[i]]/unit-origin;
 mean/=n;
 let squares=0;
 for(let i=0;i<n;i++)squares+=(column[fit[i]]/unit-origin-mean)**2;
 return [Math.sqrt(squares/n),unit];
}
function square(x,y,sd,unit){
 return sd>0?((unit===1?x-y:x/unit-y/unit)/sd)**2:x===y?0:Infinity;
}
// Сложение с компенсацией не даёт ошибке суммы превратить пороговое среднее в перевес.
function add(s,x){
 const next=s.total+x;
 s.error+=Math.abs(s.total)>=Math.abs(x)?s.total-next+x:x-next+s.total;
 s.total=next;
 s.n++;
}
const average=s=>(s.total+s.error)/s.n;
// Единый расчёт для одного вопроса и серии. Без подробностей пропускаем заведомо непригодные даты.
function decide(bank,q,lo,hi,details,log){
 const {list,keys,code,opened,closed,x,r,weeks,fit,seen}=bank;
 const out={answer:'unknown',value:null};
 if(details)Object.assign(out,{why:'blank',weeks:0,chosen:[],left:{self:0,open:0,near:0,old:0,blank:0,copy:0,far:0},...(log?{fate:{}}:{})});
 if(q.x===null)return out;
 const mark=(i,why)=>{
  if(why!=='chosen')out.left[why]++;
  if(log)Object.defineProperty(out.fate,list[i].id,{value:why,enumerable:true,writable:true,configurable:true});
 };
 const now=q.opened,stamp=++bank.stamp,checkCopies=details||bank.twins;
 const [a,b,c,d]=x,[qa,qb,qc,qd]=q.x;
 let a0=0,b0=0,c0=0,d0=0,ma=0,mb=0,mc=0,md=0;
 seen[keys.get(q.key)??0]=stamp;
 let n=0;
 for(let j=lo;j<hi;j++){
  if(details&&list[j].id===q.id){mark(j,'self');continue}
  if(details&&closed[j]>=now){mark(j,'open');continue}
  if(details&&opened[j]<now-OLD){mark(j,'old');continue}
  if(closed[j]>now-NEAR){if(details)mark(j,'near');continue}
  if(!code[j]){if(details)mark(j,'blank');continue}
  if(checkCopies){
   if(seen[code[j]]===stamp){if(details)mark(j,'copy');continue}
   seen[code[j]]=stamp;
  }
  if(!n){a0=a[j];b0=b[j];c0=c[j];d0=d[j]}
  fit[n++]=j;
  ma+=a[j]-a0;mb+=b[j]-b0;mc+=c[j]-c0;md+=d[j]-d0;
 }
 if(details)out.why='few';
 if(n<LEAST){
  if(details)for(let i=0;i<n;i++)mark(fit[i],'far');
  return out;
 }
 ma/=n;mb/=n;mc/=n;md/=n;
 let va=0,vb=0,vc=0,vd=0;
 for(let i=0;i<n;i++){
  const j=fit[i];
  va+=(a[j]-a0-ma)**2;vb+=(b[j]-b0-mb)**2;vc+=(c[j]-c0-mc)**2;vd+=(d[j]-d0-md)**2;
 }
 const [sa,ua]=spread(a,fit,n,va),[sb,ub]=spread(b,fit,n,vb),[sc,uc]=spread(c,fit,n,vc),[sd,ud]=spread(d,fit,n,vd);
 const limit=LIMIT*LIMIT,ordinary=ua===1&&ub===1&&uc===1&&ud===1&&sa>0&&sb>0&&sc>0&&sd>0;
 const sums={total:0,error:0,n:0},votes={total:0,error:0,n:0};
 let w;
 for(let i=0;i<n;i++){
  const j=fit[i];
  // У обычного разброса все слагаемые неотрицательны. Сравниваем один раз, складываем в прежнем порядке.
  let far;
  if(ordinary)far=((a[j]-qa)/sa)**2+((b[j]-qb)/sb)**2+((c[j]-qc)/sc)**2+((d[j]-qd)/sd)**2;
  else{
   far=square(a[j],qa,sa,ua);
   if(far<=limit)far+=square(b[j],qb,sb,ub);
   if(far<=limit)far+=square(c[j],qc,sc,uc);
   if(far<=limit)far+=square(d[j],qd,sd,ud);
  }
  if(!(far<=limit)){if(details)mark(j,'far');continue}
  // Список упорядочен по входу, поэтому голоса одной недели всегда идут подряд.
  if(w!==weeks[j]){
   if(sums.n)add(votes,average(sums));
   w=weeks[j];sums.total=sums.error=sums.n=0;
  }
  add(sums,r[j]);
  if(details){out.chosen.push({id:list[j].id,far:Math.sqrt(far),week:w});mark(j,'chosen')}
 }
 if(sums.n)add(votes,average(sums));
 if(details){
  out.weeks=votes.n;
  out.chosen.sort((a,b)=>a.far-b.far||(a.id<b.id?-1:1));
 }
 if(votes.n<WEEKS)return out;
 out.value=average(votes);
 if(!Number.isFinite(out.value))throw Error('Переполнение при подсчёте результата памяти.');
 out.answer=out.value>1e-9?'yes':'no';
 if(details)out.why='voices';
 return out;
}
// list — из store. log: записать судьбу каждого случая.
function recall(list,q,log=false){
 if(!Number.isSafeInteger(q.opened)||q.x!==null&&!vector(q.x))throw Error('Непонятный вопрос памяти.');
 return decide(prepare(list),{...q,key:q.x&&key(q.x)},0,list.length,true,log);
}
// Ответы идут в порядке исходного массива. Подробный режим — только для сверки на малых наборах.
function shadows(cases,log=false){
 const list=store(cases),bank=prepare(list),out=new Map();
 let lo=0,hi=0;
 for(const q of list){
  while(lo<list.length&&bank.opened[lo]<q.opened-OLD)lo++;
  while(hi<list.length&&bank.opened[hi]<q.opened-NEAR)hi++;
  out.set(q.id,decide(bank,q,log?0:lo,log?list.length:hi,log,log));
 }
 return cases.map(c=>out.get(c.id));
}
// Формат 2 хранит время в миллисекундах и числа без округления.
// Сокращаем только заведомо устаревшую часть. Даже при долгой паузе оставляем весь год до примера.
const FORMAT=2,firstQuery=(until,last)=>Math.min(until-30*DAY-9e5,last.opened);
function symbolsIndex(symbols){
 if(!Array.isArray(symbols)||!symbols.length||symbols.some(s=>typeof s!=='string'||!s.trim())||new Set(symbols).size!==symbols.length)throw Error('Неверные обозначения инструментов памяти.');
 return new Map(symbols.map((s,i)=>[s,i]));
}
function example(a){
 return {answer:a.answer,why:a.why,weeks:a.weeks,value:a.value,chosen:a.chosen.length,...a.left};
}
function pack(cases,symbols,until){
 const list=store(cases),index=symbolsIndex(symbols),last=list.at(-1);
 if(!last||!Number.isSafeInteger(until))throw Error('Нет примера или времени расчёта памяти.');
 const from=firstQuery(until,last),rows=[];
 for(const c of list){
  if(!index.has(c.symbol)||c.id!==c.symbol+' '+c.opened||![1,-1].includes(c.d)||c.opened>until||c.r!==null&&c.closed>until)throw Error('Случай не соответствует банку памяти: '+c.id);
  if(c.opened<from-OLD&&c.r!==null&&c.closed<from)continue;
  rows.push([index.get(c.symbol),c.d,c.opened,c.r===null?null:c.closed,c.r,...(c.x||[])]);
 }
 return {format:FORMAT,symbols:[...symbols],until,from,trades:list.length,example:example(recall(list,last)),cases:rows};
}
function screen(bank,q){
 if(q.opened<bank.from)throw Error('Вопрос раньше сохранённого окна памяти.');
 const a=recall(bank.list,q);
 if(q.x!==null)a.left.old+=bank.omitted;
 return a;
}
function unpack(data){
 if(data?.format!==FORMAT)throw Error('Несовместимый формат памяти. Требуется новый расчёт из исходных данных.');
 const {symbols,cases,until,from,trades}=data;
 symbolsIndex(symbols);
 if(!Array.isArray(cases)||!cases.length||!Number.isSafeInteger(until)||!Number.isSafeInteger(from)||!Number.isSafeInteger(trades)||trades<cases.length)throw Error('Неполный банк памяти.');
 const list=store(cases.map(row=>{
  if(!Array.isArray(row)||![5,9].includes(row.length))throw Error('Неверная длина записи памяти.');
  const [i,d,opened,closed,r,...x]=row;
  if(!Number.isInteger(i)||i<0||i>=symbols.length||![1,-1].includes(d)||opened>until||(r===null?closed!==null:closed>until||opened<from-OLD&&closed<from))throw Error('Неверная запись памяти.');
  return {id:symbols[i]+' '+opened,symbol:symbols[i],d,opened,closed,r,x:x.length?x:null};
 }));
 const last=list.at(-1),bank={list,from,omitted:trades-list.length};
 if(from!==firstQuery(until,last))throw Error('Неверная граница банка памяти.');
 const check=example(screen(bank,last));
 if(Object.keys(check).some(k=>check[k]!==data.example?.[k]))throw Error('Пример не совпал с расчётом памяти.');
 return bank;
}
// Право говорить вслух. list: {id,opened,closed,r,answer}. Доказать надо оба: сделки с «да» прибыльны и они лучше сделок с «нет».
// i-му спорщику нужно 20·i·(i+1) монет, поэтому ложных разрешений по каждому из двух вместе не больше 5% за всё время.
function gate(list,from,now=Infinity){
 if(!Number.isSafeInteger(from)||typeof now!=='number'||!(now>=from))throw Error('Непонятное время.');
 store(list.map(x=>({...x,x:null})));
 if(list.some(x=>!['yes','no','unknown'].includes(x.answer)))throw Error('Непонятный ответ памяти.');
 const at=new Map(),slot=t=>at.get(t)||at.set(t,{open:[],close:[]}).get(t),spoken=new Set(),turns=[],byId=(a,b)=>a.id<b.id?-1:1;
 for(const x of list)if(x.opened>=from&&x.opened<=now){slot(x.opened).open.push(x);if(x.r!==null&&x.closed<=now)slot(x.closed).close.push(x)}
 // Счёт одного спорщика: сколько сделок видел и что они принесли.
 const count=b=>({b,sum:0,n:0,mine:new Set(),open(ids){b.open(ids);for(const id of ids)this.mine.add(id)},close(id,r){b.close(id,r);if(this.mine.has(id)){this.sum+=r;this.n++}}});
 let tries=0,proof=[],doubt=null,claim=0,edge=0,broken=false,wait=null,pairs=0;const mate=new Map();
 const begin=t=>{proof=[...proof.slice(-1),{at:t,need:SPEAK*++tries*(tries+1),gain:count(D.bettor(-1,0)),pair:count(D.bettor(-1,0)),rest:count({open(){},close(){}}),won:[false,false]}]};
 const guard=t=>{doubt=[...(doubt||[]).slice(-1),{at:t,gain:count(D.bettor(1,claim)),pair:count(D.bettor(1,edge))}]};
 begin(from);
 const age=t=>{if(doubt)while(t>=doubt.at(-1).at+OLD)guard(doubt.at(-1).at+OLD);else while(t>=proof.at(-1).at+OLD)begin(proof.at(-1).at+OLD)};
 for(const [t,e] of [...at].sort((a,b)=>a[0]-b[0])){
  age(t);e.open.sort(byId);e.close.sort(byId);
  // Решение в момент t не знает того, что закрылось в тот же момент.
  if(doubt)for(const x of e.open)if(x.answer!=='unknown')spoken.add(x.id);
  // Пара: сделка и ближайшая следующая с другим ответом. Ждёт только одна, ставка делается при открытии первой.
  const fresh=[];
  for(const x of e.open){
   if(x.answer==='unknown'||wait?.answer===x.answer)continue;
   if(wait){wait.two[x.answer]=null;mate.set(x.id,wait);wait=null}
   else{wait={id:'пара '+ ++pairs,answer:x.answer,two:{[x.answer]:null}};mate.set(x.id,wait);fresh.push(wait.id)}
  }
  const all=doubt||proof;
  for(const p of all){p.gain.open(e.open.filter(x=>x.answer==='yes').map(x=>x.id));p.pair.open(fresh);p.rest?.open(e.open.filter(x=>x.answer==='no').map(x=>x.id))}
  for(const x of e.close){
   const yes=x.answer==='yes',m=mate.get(x.id);
   // За границей ±3 R счёт неверен. Кроме удачи «да»: её засчитываем как +3.
   if(yes?x.r<D.FLOOR:m&&x.r>D.TOP)broken=true;
   const r=Math.max(D.FLOOR,Math.min(D.TOP,x.r));
   if(yes)for(const p of all)p.gain.close(x.id,r);
   else for(const p of all)p.rest?.close(x.id,r);
   if(m){m.two[x.answer]=r;if(m.two.yes!=null&&m.two.no!=null)for(const p of all)p.pair.close(m.id,(m.two.yes-m.two.no)/2)}
  }
  if(broken){turns.push({t,state:'broken'});doubt=null;break}
  if(doubt){if(doubt.some(p=>p.gain.b.worth()>=STOP||p.pair.b.worth()>=STOP)){turns.push({t,state:'stopped'});doubt=null;proof=[];wait=null;begin(t)}}
  else for(const p of proof){
   p.won=[p.won[0]||p.gain.b.worth()>=p.need,p.won[1]||p.pair.b.worth()>=p.need];
   if(!p.won[0]||!p.won[1])continue;
   claim=p.gain.sum/p.gain.n/2;edge=p.pair.sum/p.pair.n/2;
   // Пары берут не все сделки, поэтому и простое среднее всех «да» должно быть выше среднего всех «нет».
   if(claim>0&&edge>0&&p.gain.sum/p.gain.n>p.rest.sum/p.rest.n){turns.push({t,state:'speaks',claim,edge});wait=null;guard(t);break}
  }
 }
 if(now<Infinity&&!broken)age(now);
 return {state:broken?'broken':doubt?'speaks':turns.length?'stopped':'silent',turns,spoken,tries};
}
return {features,store,recall,shadows,pack,unpack,screen,FORMAT,gate,week,NEAR,OLD,LIMIT,LEAST,WEEKS,SPEAK,STOP,HISTORY};
})();
if(typeof module!=='undefined')module.exports=Memory;
