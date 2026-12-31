'use strict';
// Итоговая проверка: протокол замораживается до новых данных, ответ читается один раз. Правила в EXAM.md. Настоящую проверку этот файл не открывает.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const Market=require('./market.js'),Trade=require('./trade.js'),Drift=require('./drift.js'),B=require('./backtest.js');
const DAY=864e5,YEAR=365*DAY,M15=9e5,PAY=8*36e5,FIRST=Date.UTC(2027,0,1),SIZES=[.4,.2,.1,.05],AGAINST=20,COINS=200;
const FILES=['market.js','trade.js','drift.js','backtest.js','exam.js'];
const canon=x=>Array.isArray(x)?(x.every(y=>typeof y==='number')?JSON.stringify(x):'['+x.map(canon).join()+']'):x&&typeof x==='object'?'{'+Object.keys(x).sort().map(k=>JSON.stringify(k)+':'+canon(x[k])).join()+'}':JSON.stringify(x);
const sha=x=>crypto.createHash('sha256').update(typeof x==='string'?x:canon(x)).digest('hex');
const code=()=>Object.fromEntries(FILES.map(f=>[f,sha(fs.readFileSync(path.join(__dirname,f),'utf8'))]));
const CODE=code();
const need=i=>20*i*(i+1),sum=a=>a.reduce((s,x)=>s+x,0),mean=a=>a.length?sum(a)/a.length:null;
// Кого есть смысл проверять: весь диапазон после расходов выше нуля и лучше 95% монеток.
const able=v=>v.interval[0]>0&&v.coin.beaten>=.95;
const claim=v=>SIZES.find(m=>m<=v.interval[0])??null;
// Журнал только дополняется. Запись держит отпечаток прошлой.
function check(log){
 let prev='',t=-Infinity;
 log.forEach((e,n)=>{
  const {id,...rest}=e;
  if(e.n!==n||e.prev!==prev||id!==sha(rest)||!Number.isSafeInteger(e.t)||e.t<t)throw Error('Журнал проверок изменён, запись '+n+'.');
  prev=id;t=e.t;
 });
 return log;
}
function add(log,type,t,body){
 check(log);
 if(!Number.isSafeInteger(t)||log.length&&t<log.at(-1).t)throw Error('Непонятное время записи.');
 const e={n:log.length,prev:log.at(-1)?.id??'',t,type,body};
 return [...log,{...e,id:sha(e)}];
}
const protocols=log=>log.filter(e=>e.type==='protocol');
const KNOWN=new Set(B.versions.map(v=>v.tf+v.width)),TEST=/^TEST[A-Z0-9]*USDT$/,PAIR=/^[A-Z0-9]{2,}USDT$/,cfgOf=width=>({...Trade.base,width});
// Отчёт истории целиком: монеты, конец просмотренного, движок и все испробованные версии.
function past(h){
 const n=x=>Number.isFinite(x),seen=new Set();
 if(!h||!Number.isSafeInteger(h.to)||!Array.isArray(h.symbols)||!h.symbols.length||!h.symbols.every(s=>typeof s==='string'&&PAIR.test(s))||new Set(h.symbols).size!==h.symbols.length||!Array.isArray(h.versions))throw Error('Непонятный отчёт истории.');
 if(h.engine!==CODE['trade.js'].slice(0,12)||h.marks!==CODE['market.js'].slice(0,12))throw Error('История посчитана другим движком.');
 for(const v of h.versions){
  const key=v.tf+v.width;
  if(!KNOWN.has(key)||seen.has(key)||!(v.trades>0)||v.interval?.length!==2||!v.interval.every(n)||!(v.interval[0]<=v.netR&&v.netR<=v.interval[1])||!(v.coin?.beaten>=0&&v.coin.beaten<=1))throw Error('Непонятная версия в истории.');
  seen.add(key);
 }
 if(seen.size!==KNOWN.size)throw Error('В истории не все испробованные версии.');
 return h;
}
// Свободны только версия из допущенных и день начала. Монеты берутся из истории, польза и срок — по правилу.
// terms: из репетиции, для каждой пользы сроки первой, второй и третьей попытки.
function freeze(log,{kind,history,pick,terms,start,coins=COINS},now){
 if(kind!=='real'&&kind!=='rehearsal')throw Error('Непонятный вид проверки.');
 const {versions,symbols,to}=past(history),good=versions.filter(able);
 if(!good.length)throw Error('Проверять нечего: ни у одной версии польза после расходов не доказана.');
 const v=good.find(x=>x.tf===pick.tf&&x.width===pick.width);
 if(!v)throw Error('Эта версия к проверке не допущена.');
 // Репетиция на настоящих монетах запрещена, и наоборот.
 if(symbols.some(s=>TEST.test(s)!==(kind==='rehearsal')))throw Error('Монеты не подходят к виду проверки.');
 if(protocols(check(log)).some(e=>e.body.kind!==kind))throw Error('Репетиции и настоящие проверки ведутся в разных журналах.');
 const mu=claim(v),attempt=protocols(log).length+1;
 if(mu===null)throw Error('Польза слишком мала: за десять лет её не проверить.');
 if(!Array.isArray(terms))throw Error('Нет сроков из репетиции.');
 const list=terms.find(x=>x.mu===mu)?.years??[],years=list[attempt-1];
 if(list.length&&attempt>list.length)throw Error('Срок для попытки '+attempt+' в репетиции не посчитан.');
 if(!(typeof years==='number'&&years>=.25&&years<=10))throw Error('За десять лет такую пользу не заметить.');
 if(!Number.isSafeInteger(start)||start%DAY||!(start>now)||!(start>=to)||kind==='real'&&start<FIRST)throw Error('Начало должно быть позже записи и всех просмотренных данных.');
 if(!(Number.isSafeInteger(coins)&&coins>0)||kind==='real'&&coins!==COINS)throw Error('Монеток должно быть '+COINS+'.');
 return add(log,'protocol',now,{kind,attempt,need:need(attempt),against:AGAINST,coins,mu,tf:v.tf,width:v.width,cfg:cfgOf(v.width),symbols:[...symbols].sort(),start,end:start+Math.round(years*365)*DAY,
  tried:versions.length,history:{netR:v.netR,interval:v.interval,beaten:v.coin.beaten,trades:v.trades,to,report:sha(history)},terms,code:CODE});
}
// Полные данные ровно за срок либо отказ: пропуск не превращается в ноль.
function whole(p,sets){
 if(canon(sets.map(s=>s.symbol).sort())!==canon(p.symbols))throw Error('Набор монет не тот, что в протоколе.');
 for(const s of sets){
  if(!Array.isArray(s.rows)||!s.rows.length)throw Error('Свечи не за весь срок: '+s.symbol);
  Market.validate(s.rows,'15m');
  if(!s.rows.every(r=>Number.isFinite(r[5])&&r[5]>=0)||!s.rows.some(r=>r[5]>0))throw Error('Непонятный оборот: '+s.symbol);
  const last=s.rows.at(-1)[0]+M15,ended=s.ended??null;
  if(s.rows[0][0]!==p.start||!(ended===null?last===p.end:last<=p.end&&ended>last-M15&&ended<=last))throw Error('Свечи не за весь срок: '+s.symbol);
  if(!Array.isArray(s.funding))throw Error('Нет ставок финансирования: '+s.symbol);
  // Первая ставка приходит в полночь начала, дальше не реже чем раз в восемь часов до конца.
  let t=p.start-PAY;
  for(const [at,rate] of s.funding){if(!(Math.abs(rate)<=.05)||!Number.isFinite(rate)||!(at>=p.start&&at<last&&at>t)||at-t>PAY+60000)throw Error('Пропуск в ставках финансирования: '+s.symbol);t=at}
  if(last-t>PAY+60000)throw Error('Пропуск в ставках финансирования: '+s.symbol);
 }
 if(new Set(sets.map(s=>JSON.stringify(s.rows.slice(0,200).map(r=>r.slice(1,5))))).size!==sets.length)throw Error('У двух монет одни и те же свечи.');
 return sets.map(s=>({symbol:s.symbol,rows:s.rows,funding:s.funding,ended:s.ended??null})).sort((a,b)=>a.symbol<b.symbol?-1:1);
}
// Результат за границами ±3 R спорщику засчитывается как граница: лишнего выигрыша она не даёт.
const clip=r=>Math.min(Drift.TOP,Math.max(Drift.FLOOR,r));
// Чем закончил спорщик. side −1 ставит на пользу выше m, +1 на пользу ниже m. Открытая сделка осталась худшим проигрышем.
function worth(trades,side,m){
 const at=new Map(),b=Drift.bettor(side,m),slot=t=>at.get(t)||at.set(t,[[],[]]).get(t);
 for(const x of trades){slot(x.opened)[0].push(x.id);if(x.r!==null)slot(x.closed)[1].push(x)}
 for(const [,[open,close]] of [...at].sort((a,b)=>a[0]-b[0])){b.open(open.sort());close.sort((a,b)=>a.id<b.id?-1:1).forEach(x=>b.close(x.id,clip(x.r)))}
 return b.worth();
}
function verdict(trades,mu,bar){
 if(new Set(trades.map(x=>x.id)).size!==trades.length||trades.some(x=>x.r!==null&&!Number.isFinite(x.r)))throw Error('Сделка записана дважды или без результата.');
 const done=trades.filter(x=>x.r!==null),r=done.map(x=>x.r),low=r.some(x=>x<Drift.FLOOR),high=r.some(x=>x>Drift.TOP),total=sum(r.map(x=>Math.min(x,Drift.TOP)))+(trades.length-done.length)*Drift.FLOOR;
 const up=worth(trades,-1,0),below=worth(trades,1,mu),loss=worth(trades,1,0);
 // Спорщик делит ставку между одновременными сделками, поэтому при пачках он может выиграть и на убыточной сумме. Сумма проверяется отдельно.
 const yes=up>=bar&&total>0,no=below>=AGAINST&&sum(r)<mu*r.length,bad=loss>=AGAINST&&sum(r)<0;
 const answer=yes?(low?'unknown':no?'less':'yes'):high?'unknown':bad?'loss':no?'no':'unknown';
 const why=answer!=='unknown'?null:yes?'floor':high?'top':up>=bar||below>=AGAINST?'sum':'few';
 return {answer,why,up,below,loss,low,high,total};
}
function run(p,sets,flip){
 return sets.map(s=>{
  const rows=Market.validate(B.group(s.rows,p.tf,s.ended!==null),p.tf),state=Trade.create(),opt={at:s.at??=Trade.decisions(rows,p.width),funding:s.funding,flip};
  const events=Trade.advance(state,rows,p.tf,p.cfg,opt);
  return {symbol:s.symbol,state,events,ended:s.ended};
 });
}
// Без журнала считается только репетиция.
const judge=(p,given)=>{if(p.kind!=='rehearsal'||!p.symbols.every(s=>TEST.test(s)))throw Error('Настоящую проверку открывает только Стас, EVAL04 на паузе.');const sets=whole(p,given);return report(p,sets,sha(sets))};
function report(p,sets,data){
 const got=run(p,sets,null),trades=[],refused={};
 for(const {symbol,state,events,ended} of got){
  for(const e of events){
   if(e.type==='skip')refused[e.why]=(refused[e.why]||0)+1;
   if(e.type!=='exit')continue;
   const money=Math.abs(e.entry-e.stop)*e.qty;
   trades.push({id:symbol+e.opened,opened:e.opened,closed:e.t,r:e.netR,gross:e.r,costs:e.costs/money,funding:e.funding/money,why:e.why});
  }
  // Не закрыта к концу или монету сняли с торгов: настоящей цены выхода нет, стоит худший проигрыш.
  if(state.pos)trades.push({id:symbol+state.pos.t,opened:state.pos.t,closed:null,r:null,why:ended===null?'end':'delisted'});
 }
 trades.sort((a,b)=>a.opened-b.opened||(a.id<b.id?-1:1));
 const done=trades.filter(x=>x.r!==null),v=verdict(trades,p.mu,p.need);
 // Двойное проскальзывание: те же сделки, расходы пропорционально выше.
 const more=(p.cfg.fee+2*p.cfg.slip)/(p.cfg.fee+p.cfg.slip)-1,hard=trades.map(x=>x.r===null?x:{...x,r:x.r-x.costs*more});
 const seed=parseInt(sha(p).slice(0,8),16),coin=[];
 for(let k=0;k<p.coins;k++){const rnd=B.random(seed+k);coin.push(mean(run(p,sets,()=>rnd()<.5).flatMap(x=>x.events.filter(e=>e.type==='exit').map(e=>e.netR))))}
 const weeks=Math.floor((p.end-1-p.start)/(7*DAY))+1,net=mean(done.map(x=>x.r));
 return {protocol:sha(p),kind:p.kind,start:p.start,end:p.end,data,...v,upClosed:worth(done,-1,0),mu:p.mu,need:p.need,attempt:p.attempt,tried:p.tried,worst:trades.length?sum(trades.map(x=>x.r??Drift.FLOOR))/trades.length:null,trades:done.length,open:trades.length-done.length,delisted:trades.filter(x=>x.why==='delisted').length,
  net,gross:mean(done.map(x=>x.gross)),costs:mean(done.map(x=>x.costs)),funding:mean(done.map(x=>x.funding)),interval:done.length?B.interval(done.map(x=>({opened:x.opened,netR:x.r})),p.start,weeks,seed):null,
  hard:{net:mean(hard.filter(x=>x.r!==null).map(x=>x.r)),answer:verdict(hard,p.mu,p.need).answer},
  coin:{mean:mean(coin.filter(x=>x!==null)),beaten:net===null?null:coin.filter(x=>x!==null&&x<net).length/p.coins},money:{put:sum(got.map(x=>x.state.deposited)),left:sum(got.map(x=>x.state.equity))},ended:Object.fromEntries(got.filter(x=>x.ended!==null).map(x=>[x.symbol,x.ended])),refused,list:trades};
}
// Протокол мог попасть в журнал мимо freeze: всё проверяется до первой записи об открытии.
function proper(e,place){
 const p=e.body,h=p.history,days=(p.end-p.start)/DAY;
 return p.kind==='rehearsal'&&p.attempt===place&&p.need===need(place)&&p.against===AGAINST&&KNOWN.has(p.tf+p.width)&&canon(p.cfg)===canon(cfgOf(p.width))&&Number.isSafeInteger(p.coins)&&p.coins>0
  &&Array.isArray(p.symbols)&&p.symbols.length>0&&new Set(p.symbols).size===p.symbols.length&&p.symbols.every(s=>TEST.test(s))
  &&able({interval:h?.interval??[],coin:{beaten:h?.beaten}})&&claim(h)===p.mu&&p.start>=h.to&&p.start%DAY===0&&p.start>e.t&&Number.isSafeInteger(days)&&days>=91&&days<=3650;
}
// Журнал в файле. Запись заменяет файл целиком, обрыв оставляет прежний.
const book=file=>({
 read:()=>fs.existsSync(file)?JSON.parse(fs.readFileSync(file,'utf8')):[],
 write(log){const fd=fs.openSync(file+'.new','w');try{fs.writeSync(fd,JSON.stringify(log));fs.fsyncSync(fd)}finally{fs.closeSync(fd)}fs.renameSync(file+'.new',file)}
});
// Открыть один раз. Запись об открытии появляется раньше ответа и перечитывается: обрыв досчитывается только на тех же данных.
function open({read,write},id,sets,now){
 let log=check(read());
 const keep=next=>{write(next);if(canon(read())!==canon(next))throw Error('Журнал не сохранился.');log=next};
 const e=log.find(x=>x.id===id&&x.type==='protocol'),p=e?.body;
 if(!p)throw Error('Такого протокола в журнале нет.');
 if(p.kind==='real')throw Error('Настоящую проверку открывает только Стас, EVAL04 на паузе.');
 if(!proper(e,protocols(log).findIndex(x=>x.id===id)+1))throw Error('Протокол записан не по правилам.');
 if(!Number.isSafeInteger(now)||now<p.end)throw Error('Срок ещё не кончился.');
 if(canon(p.code)!==canon(CODE)||canon(CODE)!==canon(code()))throw Error('Расчёт изменился после записи протокола.');
 const full=whole(p,sets),data=sha(full),was=log.find(x=>x.type==='open'&&x.body.protocol===id);
 if(was&&was.body.data!==data)throw Error('Проверка уже открыта на других данных.');
 if(!was)keep(add(log,'open',now,{protocol:id,data}));
 const answer=report(p,full,data),old=log.find(x=>x.type==='result'&&x.body.protocol===id),mark=sha(answer);
 if(old&&old.body.report!==mark)throw Error('Повторный расчёт дал другой ответ.');
 if(!old)keep(add(log,'result',now,{protocol:id,report:mark,answer:answer.answer}));
 return answer;
}
module.exports={clip,book,able,claim,need,freeze,check,add,open,judge,verdict,worth,whole,sha,canon,code,protocols,DAY,YEAR,M15,FIRST,SIZES,COINS};
