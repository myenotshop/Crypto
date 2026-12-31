'use strict';
// Отказ и восстановление защиты на имитации биржи. Правила в GUARD.md. Настоящих заявок нет.
// Числа целые: лоты, шаги цены, доли USDT. Журнал пишется раньше отправки, вслепую ничего не повторяется.
const Guard=(()=>{
const WINDOW=5000,AHEAD=1000,TRIES=2;
const final=o=>o.status!=='sent'&&o.status!=='live',left=o=>o.qty-o.done;
// Контрольная сумма записи включает сумму прошлой: вырезать или переставить записи незаметно нельзя.
function sum(text){let h=2166136261;for(let i=0;i<text.length;i++)h=Math.imul(h^text.charCodeAt(i),16777619);return (h>>>0).toString(36)}
const line=(prev,rec)=>{const body=JSON.stringify(rec);return sum(prev+body)+' '+body};
function read(text){
 const records=[],rows=text.split('\n'),tail=rows.pop();let prev='',good=0;
 for(const row of rows){
  const at=row.indexOf(' '),body=row.slice(at+1);
  if(at<1||row.slice(0,at)!==sum(prev+body))return {records,prev,good,broken:true};
  const rec=JSON.parse(body);
  if(rec.n!==records.length+1)return {records,prev,good,broken:true};
  records.push(rec);prev=row.slice(0,at);good+=row.length+1;
 }
 // Запись без конца строки не дописана. Команду по ней ещё не отправляли.
 return {records,prev,good,torn:tail!==''};
}
const map=()=>Object.create(null);
const fresh=()=>({n:0,name:'',mode:'auto',modeVersion:1,version:1,at:0,qty:0,cash:0,seq:0,fills:map(),orders:map(),ideas:map(),stop:0,closing:'',hold:'',conflict:'',foreign:false,mixed:false,others:map(),idle:0,stopFails:0,exitFails:0,crossed:false,oddStop:false,oddExit:false});
// Состояние целиком получается из журнала. Здесь нет ни часов, ни биржи.
function apply(s,r){
 s.n=r.n;s.at=Math.max(s.at,r.t||0);
 if(r.k==='open')s.name=r.name;
 if(r.k==='intent'){s.orders[r.order.id]={...r.order,done:0,status:'sent',reason:''};if(r.order.kind==='entry'){s.ideas[r.order.idea]=r.order.id;s.stop=r.order.stop}}
 if(r.k==='drop')s.orders[r.id].dropping=true;
 if(r.k==='order'){
  const o=s.orders[r.id];o.status=r.status;o.reason=r.reason||'';
  // Снятая нами заявка не считается неудачей. «Нечего уменьшать» — тоже, пока исполнение, которое это объясняет, может быть в пути.
  const empty=o.reason==='reduce';if(empty&&o.status==='rejected')s.idle++;
  if(final(o)&&left(o)>0&&!o.dropping&&o.kind!=='entry'&&(!empty||o.status==='rejected'&&s.idle>TRIES)){
   const odd=!['system','late','crossed','absent','reduce'].includes(o.reason);
   if(o.kind==='stop'){s.stopFails++;s.oddStop||=odd;s.crossed||=o.reason==='crossed'}else{s.exitFails++;s.oddExit||=odd}
  }
 }
 if(r.k==='fill'){
  const f=r.fill,o=s.orders[f.order];
  s.fills[f.id]=f;s.seq=f.n;s.qty+=f.side*f.qty;s.cash-=f.side*f.qty*f.price+f.fee;s.version++;s.idle=0;s.mixed||=!o;
  if(o){o.done+=f.qty;if(!left(o))o.status='done'}
 }
 if(r.k==='foreign'){s.foreign=true;for(const id of r.ids)s.others[id]=true}
 if(r.k==='hold')s.hold=r.why;
 if(r.k==='conflict')s.conflict=r.why;
 if(r.k==='giveup')s.closing='';
 if(r.k==='flat'){s.closing='';s.stopFails=s.exitFails=0;s.crossed=s.oddStop=s.oddExit=false}
 if(r.k==='command'){
  // Новое нажатие Стаса — новая операция: прежние неудачные выходы её не запрещают.
  if(r.action==='close'){s.closing=r.role;if(r.role==='stas'){s.exitFails=0;s.oddExit=false}}
  else{s.mode={pause:'pause',manual:'manual',resume:'auto'}[r.action];s.modeVersion++;if(r.action==='manual'&&s.closing==='enot')s.closing='';if(r.action==='resume'){s.hold='';s.foreign=s.mixed=false}}
 }
 return s;
}
const same=(a,b)=>['n','order','side','qty','price','fee'].every(k=>a[k]===b[k]);
class Halt extends Error{}
// io: read, append, cut — журнал. send, look — биржа. now — часы. Ошибка с full: не записалось, с lost: ответа нет.
function start(io){
 const s=fresh(),j=read(io.read());
 let prev=j.prev,sync=false,dead=j.broken?'Журнал повреждён.':'',checkedAt=null,since=io.now(),wait='Сверка ещё не проводилась.',strange=0;
 for(const r of j.records)apply(s,r);
 // Время последнего снимка из журнала: после перезапуска более старый снимок не годится.
 let seen=s.at;const early=new Map();
 if(j.torn&&!dead)try{io.cut(j.good)}catch(e){if(!e.full)throw e;dead='Журнал не пишется.'}
 // Остаток входа из прошлой жизни не ждём, а отменяем.
 const old=new Set(Object.keys(s.orders));
 const open=()=>Object.values(s.orders).filter(o=>!final(o));
 function put(rec){
  if(dead)throw new Halt(dead);
  const row=line(prev,{n:s.n+1,...rec,t:seen});
  try{io.append(row+'\n')}catch(e){if(!e.full)throw e;dead='Журнал не пишется.';sync=false;throw new Halt(dead)}
  prev=row.slice(0,row.indexOf(' '));apply(s,JSON.parse(row.slice(prev.length+1)));
 }
 const safe=(fn,other)=>(...a)=>{try{return fn(...a)}catch(e){if(e instanceof Halt)return other;throw e}};
 // После любой отправки состояние не сверено, даже если ответ хороший.
 function send(cmd){sync=false;wait='Жду сверки после команды.';try{return io.send(cmd)}catch(e){if(!e.lost)throw e;wait='Ответ биржи потерян.';return null}}
 function place(kind,x){
  if(!s.name)put({k:'open',name:'e'+io.now().toString(36)});
  const order={id:s.name+'-'+(s.n+1),kind,at:io.now(),...x};
  put({k:'intent',order});
  const a=send({type:'place',...order});
  if(a?.status==='rejected')put({k:'order',id:order.id,status:'rejected',reason:a.reason});
  return a;
 }
 function drop(o){if(!o.dropping)put({k:'drop',id:o.id});send({type:'cancel',target:o.id,at:io.now()})}
 const clash=why=>{sync=false;wait=why;if(!s.conflict)put({k:'conflict',why});return false};
 function look(){
  sync=false;
  if(s.conflict){wait=s.conflict;return false}
  const asked=io.now();let x;try{x=io.look()}catch(e){if(!e.lost)throw e;wait='Нет связи с биржей.';return false}
  if(!x.complete||x.seq<s.seq||x.at<=seen||x.at<asked-AHEAD||x.at>io.now()+AHEAD){wait='Снимок неполный или старый.';return false}
  seen=x.at;
  const fills=[...x.fills].sort((a,b)=>a.n-b.n);
  if(fills.length!==x.seq||fills.some((f,i)=>f.n!==i+1))return clash('В полном снимке не хватает исполнений.');
  if(new Set(fills.map(f=>f.id)).size!==fills.length)return clash('Два исполнения под одним номером.');
  if(fills.some(f=>early.has(f.id)&&!same(early.get(f.id),f)))return clash('Два исполнения под одним номером.');
  for(const f of fills)if(f.n<=s.seq&&!(s.fills[f.id]&&same(s.fills[f.id],f)))return clash('Исполнение изменилось задним числом.');
  const alien=x.orders.filter(o=>!s.orders[o.id]);strange=alien.filter(o=>o.status==='live').length;
  // Изменённая человеком наша заявка — тоже вмешательство. Как и исполнение по заявке, которой мы не ставили.
  const altered=x.orders.filter(y=>{const o=s.orders[y.id];return o&&!final(y)&&['kind','side','qty','price','reduce'].some(k=>y[k]!==o[k])});
  const news=[...new Set([...alien,...altered].map(o=>o.id).concat(fills.map(f=>f.order).filter(id=>!s.orders[id])))].filter(id=>!s.others[id]);
  if(news.length)put({k:'foreign',ids:news});
  for(const f of fills)if(f.n>s.seq)put({k:'fill',fill:f});
  if(s.qty!==x.qty)return clash('Остаток не равен сумме исполнений.');
  let pending='';
  for(const o of Object.values(s.orders)){
   const y=x.orders.find(z=>z.id===o.id);
   if(final(o)){if(y&&!final(y))return clash('Закрытая заявка снова активна.');continue}
   if(!y){if(o.status==='live')pending='Живая заявка пропала из снимка.';else if(x.at-o.at>WINDOW)put({k:'order',id:o.id,status:'absent',reason:'absent'});else pending||='Жду, дойдёт ли отправленная заявка.'}
   else if(y.status!==o.status)put({k:'order',id:o.id,status:y.status,reason:y.reason});
  }
  if(pending){wait=pending;return false}
  early.clear();checkedAt=x.at;since=io.now();wait='';return sync=true;
 }
 // Стоп считается, только если он закрывает эту позицию и его никто не менял.
 const covered=()=>open().filter(o=>o.kind==='stop'&&o.status==='live'&&o.side*s.qty<0&&!s.others[o.id]).reduce((a,o)=>a+left(o),0);
 const rules=()=>s.mode!=='manual'&&!s.foreign&&!s.conflict;
 const hold=(why,force)=>{if(force?s.hold!==why:!s.hold)put({k:'hold',why})},giveup=why=>{hold(why,true);if(s.closing)put({k:'giveup'});return false};
 // Отмена, которая не проходит, не должна мешать защите: защита и выход идут раньше повторной отмены.
 const drops=new Map();
 function undo(o){const n=(drops.get(o.id)||0)+1;drops.set(o.id,n);if(n>3)hold('Заявка не отменяется.');drop(o);return true}
 function leave(gap,side,need,can){
  if(open().some(o=>o.kind==='exit'))return false;
  const rescue=gap>0&&can&&!s.oddStop;
  if(!rescue&&!(s.closing&&!s.mixed&&!strange&&(can||s.closing==='stas')))return false;
  if(s.oddExit)return giveup('Выход снят, причина неизвестна.');
  // После «Беру управление» сам не повторяем даже команду Стаса.
  if(s.exitFails>=(s.mode==='manual'?1:TRIES))return giveup('Выход не прошёл.');
  if(rescue)hold('Стоп не встал, аварийный выход.');
  if(s.exitFails){const q=s.qty,n=s.seq;if(!look()||s.qty!==q||s.seq!==n)return true}
  place('exit',{side,qty:need,price:0,reduce:true});return true;
 }
 // Одно действие за раз, потом снова сверка.
 function act(){
  const can=rules(),live=open(),need=Math.abs(s.qty),side=-Math.sign(s.qty),gap=need-covered();
  const spare=can?live.filter(o=>o.kind==='entry'?s.closing||s.hold||s.mode!=='auto'||old.has(o.id)||io.now()-o.at>WINDOW:o.kind==='stop'&&!s.qty).sort((a,b)=>(drops.get(a.id)||0)-(drops.get(b.id)||0))[0]:null;
  if(gap>0&&can&&s.oddStop)hold('Стоп снят, причина неизвестна.');
  if(gap>0&&can&&!s.oddStop&&!s.crossed&&s.stopFails<TRIES){place('stop',{side,qty:gap,price:s.stop,reduce:true});return true}
  if(spare&&!drops.has(spare.id))return undo(spare);
  if(need&&leave(gap,side,need,can))return true;
  if(spare)return undo(spare);
  if(!need&&!live.length&&(s.closing||s.stopFails||s.exitFails)){put({k:'flat'});return true}
  return false;
 }
 function why(idea){
  if(dead)return dead;
  if(s.conflict)return 'Противоречие: '+s.conflict;
  if(s.mode==='manual')return 'Управляет Стас.';
  if(s.mode==='pause')return 'Пауза.';
  if(s.foreign)return 'На бирже чужая или изменённая заявка.';
  if(s.hold)return s.hold;
  if(!sync)return wait;
  if(s.qty)return 'Позиция ещё открыта.';
  if(open().length)return 'Есть незавершённая заявка.';
  if(s.closing||s.stopFails||s.exitFails)return 'Завершаю прошлую сделку.';
  if(idea!==undefined&&s.ideas[idea])return 'По этой идее уже входили.';
  return '';
 }
 function enter(idea,x={}){
  if(typeof idea!=='string'||!idea||!x||![1,-1].includes(x.side)||![x.qty,x.stop].every(v=>Number.isSafeInteger(v)&&v>0))return {ok:false,why:'Неполный план.'};
  if(!dead&&!s.conflict)look();
  const no=why(idea);if(no)return {ok:false,why:no};
  const a=place('entry',{side:x.side,qty:x.qty,price:0,stop:x.stop,idea,reduce:false});
  return a?.status==='rejected'?{ok:false,why:'Биржа отклонила вход: '+a.reason+'.'}:{ok:true,why:''};
 }
 function command(role,action,{version}={}){
  const no=why=>({ok:false,why}),yes=why=>({ok:true,why});
  if(dead)return no(dead);
  if(role==='stas'&&(action==='pause'||action==='manual')){
   // Запрет только усиливается: запоздалая пауза не отменяет «Беру управление».
   if(s.mode==='manual'||s.mode===action)return yes('Уже действует.');
   put({k:'command',role,action});return yes('');
  }
  if(role==='stas'&&action==='resume'){
   if(s.mode==='manual')return no('После «Беру управление» обратного пути пока нет.');
   if(version!==s.modeVersion)return no('Устаревшая версия режима.');
   if(!look())return no(wait);
   if((s.hold||s.foreign)&&(s.qty||strange||open().some(o=>o.kind!=='stop')))return no('Сначала закрыть позицию и заявки.');
   put({k:'command',role,action});return yes('');
  }
  if(action==='close'&&(role==='stas'||role==='enot'&&s.mode!=='manual')){
   if(s.conflict||s.mixed||strange)return no('Остаток спорный.');
   if(s.closing&&(s.closing==='stas'||role==='enot'))return yes('Уже закрывается.');
   if(version!==s.version)return no('Устаревшая версия позиции.');
   if(!s.qty&&!open().some(o=>o.kind==='entry'))return no('Позиции нет.');
   put({k:'command',role,action});return yes('');
  }
  return no('Нет права.');
 }
 // Исполнение пришло само: возможны повторы, опоздания и чужой порядок.
 function receive(f){
  if(dead||s.conflict||!f)return;
  const known=s.fills[f.id];
  if(known){if(!same(known,f))clash('Два исполнения под одним номером.');return}
  if(early.has(f.id)&&!same(early.get(f.id),f))return void clash('Два исполнения под одним номером.');
  if(f.n<=s.seq)return void clash('Исполнение изменилось задним числом.');
  sync=false;wait='Пришло исполнение, нужна сверка.';
  if(f.n===s.seq+1&&s.orders[f.order])put({k:'fill',fill:f});else early.set(f.id,{...f});
 }
 function view(){
  const need=Math.abs(s.qty),have=covered(),unsure=!sync||!!dead||!!s.conflict;
  const protection=unsure?'unknown':!need?'none':have>=need?'ok':have?'partial':'lost';
  const blocked=why(),alarm=dead||s.conflict||s.hold||(s.foreign?'На бирже чужая или изменённая заявка.':'')||(protection==='lost'||protection==='partial'?'Позиция без полной защиты.':'')||(unsure&&(need||open().length)&&io.now()-since>2*WINDOW?'Защита не подтверждена больше 10 секунд.':'');
  return {mode:s.mode,modeVersion:s.modeVersion,version:s.version,qty:s.qty,cash:s.cash,covered:have,sync:!unsure,protection,canEnter:!blocked,why:blocked,alarm,closing:s.closing,foreign:s.foreign,checkedAt,open:open().length};
 }
 return {tick:safe(()=>{if(dead)return false;const n=s.n;return look()?act()||s.n!==n:s.n!==n},false),enter:safe(enter,{ok:false,why:'Журнал не пишется.'}),command:safe(command,{ok:false,why:'Журнал не пишется.'}),receive:safe(receive),view};
}
// Имитация биржи. Она знает правду. refuse, share, after — заранее заданные неприятности.
function venue(price=1000){
 const v={now:1000000,price,orders:[],fills:[],qty:0,cash:0,share:{},refuse:{},after:{},stuck:0};
 function fill(o,q,p){
  if(o.reduce)q=Math.min(q,v.qty*o.side<0?Math.abs(v.qty):0);
  if(!q)return;
  const n=v.fills.length+1,fee=Math.ceil(q*p/2000);
  v.fills.push({n,id:'f'+n,order:o.id,side:o.side,qty:q,price:p,fee});
  v.qty+=o.side*q;v.cash-=o.side*q*p+fee;o.done+=q;if(!left(o))o.status='done';
 }
 const no=reason=>({status:'rejected',reason}),stop=(o,reason)=>{if(o.status==='live'){o.status='cancelled';o.reason=reason}};
 v.take=c=>{
  if(v.now-c.at>WINDOW||c.at-v.now>AHEAD)return no('late');
  if(c.type==='cancel'){if(v.stuck>0){v.stuck--;return no('busy')}const o=v.orders.find(x=>x.id===c.target&&x.status==='live');if(!o)return no('missing');stop(o,'ours');return {status:'cancelled'}}
  // Как на настоящей бирже: номер занят, только пока заявка жива.
  if(v.orders.some(o=>o.id===c.id&&o.status==='live'))return no('duplicate');
  if(c.reduce&&v.qty*c.side>=0)return no('reduce');
  if(c.kind==='stop'&&(c.side<0?v.price<=c.price:v.price>=c.price))return no('crossed');
  const bad=v.refuse[c.kind]?.shift();if(bad)return no(bad);
  const o={id:c.id,kind:c.kind,side:c.side,qty:c.qty,price:c.price,reduce:c.reduce,idea:c.idea,at:v.now,done:0,status:'live',reason:''};v.orders.push(o);
  if(o.kind!=='stop'){
   fill(o,Math.floor(o.qty*(v.share[o.kind]?.shift()??1)),v.price);
   // Рыночный выход не лежит в заявках: остаток снимает биржа.
   if(o.kind==='exit')stop(o,!v.qty?'reduce':v.after.exit?.shift()||'system');
  }
  return {status:o.status};
 };
 v.move=p=>{v.price=p;for(const o of v.orders)if(o.kind==='stop'&&o.status==='live'&&(o.side<0?p<=o.price:p>=o.price)){fill(o,left(o),p);stop(o,'reduce')}};
 v.more=(kind,q)=>{const o=v.orders.find(x=>x.kind===kind&&x.status==='live');if(o)fill(o,Math.min(q,left(o)),v.price)};
 v.cancel=(kind,reason)=>{for(const o of v.orders)if(o.kind===kind)stop(o,reason)};
 v.alien=(side,qty)=>{const o={id:'чужая-'+v.orders.length,kind:'alien',side,qty,price:0,reduce:false,at:v.now,done:0,status:'live',reason:''};v.orders.push(o);fill(o,qty,v.price)};
 v.covered=()=>v.orders.filter(o=>o.kind==='stop'&&o.status==='live').reduce((a,o)=>a+left(o),0);
 v.look=()=>JSON.parse(JSON.stringify({at:v.now,complete:true,seq:v.fills.length,fills:v.fills,orders:v.orders,qty:v.qty}));
 return v;
}
return {WINDOW,start,venue,read,line};
})();
if(typeof module!=='undefined')module.exports=Guard;
