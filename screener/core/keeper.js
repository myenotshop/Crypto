'use strict';
// Сделка без экрана: журнал, наблюдение, команды устройств. Правила в SERVICE.md. Файл, часы и источник приходят снаружи.
const crypto=require('node:crypto'),Trade=require('./trade.js'),Virtual=require('./account.js'),Source=require('./source.js'),{next}=require('./market.js');
const FORMAT=1,HOLE=45000,BEAT=60000,LATE=Trade.base.late,OLD=60000,AHEAD=5000,LAG=10000,STILL=45000,KINDS=['open','start','stop','watch','lost','step','command','device','screens','restore'];
const clone=x=>JSON.parse(JSON.stringify(x)),sha=t=>crypto.createHash('sha256').update(t).digest('hex').slice(0,16);
const line=(prev,rec)=>{const body=JSON.stringify(rec),hash=sha(prev+body);return {hash,text:hash+' '+body+'\n'}};
// Номер сделки — время свечи входа. У плана и у выросшей из него позиции он один.
const deal=t=>t?.pos?.t??t?.plan?.bar??null;
const fresh=()=>({n:0,hash:'',open:null,trade:null,events:[],mode:'auto',modeVersion:'',version:'',closing:null,commands:new Map(),revoked:new Set(),marks:new Map(),mark:null,seen:null,shift:0,notes:new Set(),clean:null,gaps:[],ends:[],late:0,screens:0,restored:null});
// Состояние целиком получается из журнала.
function apply(s,r,hash){
 s.n=r.n;s.hash=hash;
 const act=x=>{if(!x.state)return;const old=JSON.stringify([s.trade?.pos,s.trade?.plan]);s.trade=x.state;s.events.push(...x.events);if(JSON.stringify([s.trade.pos,s.trade.plan])!==old)s.version=hash};
 if(r.k==='open'){s.open=r;s.trade=r.state;s.version=s.modeVersion=hash;s.seen=r.t;s.shift=r.shift}
 if(r.k==='start'){if(s.clean!==null){s.ends.push({t:r.t,seen:s.seen,clean:s.clean});s.notes.add(s.clean?'stopped':'crashed')}s.clean=false}
 if(r.k==='stop')s.clean=true;
 if(r.k==='watch'){
  if(r.from-s.seen>HOLE)s.gaps.push({from:s.seen,to:r.from,why:s.notes.size?[...s.notes]:['asleep'],trade:deal(s.trade)!==null});
  s.seen=Math.max(s.seen,r.to);s.shift=r.shift;s.notes.clear();
 }
 if(r.k==='lost')s.notes.add(r.why);
 if(r.k==='step'){act(r);s.late+=r.late}
 if(r.k==='command'){
  s.commands.set(r.id,{key:r.key,ok:r.ok,why:r.why});
  if(r.ok&&r.effect){
   act(r);
   if(r.action==='close'){if(!r.state)s.closing={id:r.id,deal:r.deal,t:r.t}}
   else{s.mode={pause:'pause',manual:'manual',resume:'auto'}[r.action];s.modeVersion=hash}
  }
 }
 if(r.k==='device'&&r.act==='revoke')s.revoked.add(r.id);
 if(r.k==='screens')s.screens=r.count;
 // Что было после копии, неизвестно: могла быть и пауза. Поэтому входы закрыты, старые версии не годятся.
 if(r.k==='restore'){s.restored={t:r.t,seen:s.seen,n:r.n-1};s.notes.add('restored');if(s.mode==='auto')s.mode='pause';s.version=s.modeVersion=hash;s.clean=null}
 if(s.closing&&deal(s.trade)!==s.closing.deal)s.closing=null;
 if(['open','step','command','restore'].includes(r.k)){s.mark={n:r.n,hash};s.marks.set(r.n,hash)}
}
// text — весь файл. good — сколько байт цело. torn — последняя строка не дописана, broken — повреждение раньше конца.
function read(text){
 const s=fresh();let good=0,broken='';
 const rows=text.split('\n'),tail=rows.pop();
 for(const row of rows){
  const at=row.indexOf(' '),body=row.slice(at+1),hash=row.slice(0,at);let rec=null;
  if(at!==16||hash!==sha(s.hash+body)){broken='Журнал повреждён.';break}
  try{rec=JSON.parse(body)}catch{}
  if(!rec||rec.n!==s.n+1){broken='Журнал повреждён.';break}
  if((s.n===0)!==(rec.k==='open')||!KINDS.includes(rec.k)||rec.k==='open'&&rec.v!==FORMAT){broken='Журнал другого формата.';break}
  if((s.open||rec).requireVerified&&rec.state?.plan){broken='В журнале наблюдения остался неподтверждённый план.';break}
  apply(s,rec,hash);good+=Buffer.byteLength(row)+1;
 }
 // Пустой журнал с хвостом: обрывок нашей первой строки или чужой файл.
 if(!broken&&!s.n&&tail&&!/^([0-9a-f]{0,16}|[0-9a-f]{16} (\{.*)?)$/.test(tail))broken='Журнал другого формата.';
 if(!broken&&s.open&&!Virtual.agree(s.events,s.trade))broken='Журнал не сходится со своим счётом.';
 return {s,good,broken,torn:!broken&&tail!==''};
}
// Новая строка для журнала, поднятого из копии.
function restore(text,t){
 const j=read(text);
 if(j.broken||!j.s.open)throw Error(j.broken||'Копия пустая.');
 return Buffer.from(text).subarray(0,j.good).toString()+line(j.s.hash,{n:j.s.n+1,k:'restore',t}).text;
}
const GONE='Журнал пропал или стал короче. Жду его возвращения.',lost=why=>Object.assign(Error(why),{halt:true});
// io: read, append, cut, size. get — запрос к источнику. local — часы компьютера.
// plan: {symbol,tf,risk,refill} нужен только новому журналу. refill:false — без автопополнения, это записано в журнал навсегда.
// requireVerified относится ко всему журналу. Прежний режим предназначен для реконструкции.
function open({io,get,local=Date.now,mono=()=>performance.now(),engine,source,plan,requireVerified=false,account=()=>crypto.randomBytes(6).toString('hex')}){
 if(typeof requireVerified!=='boolean')throw Error('Не задан режим проверки наблюдения.');
 if(requireVerified)engine+=':verified-v2';
 let s,dead='',stuck=false,size=0,seg=null,trouble='',price=null,busy=null,last=null,begun=false,failed=false,anchor=null,answer=null;
 // Время биржи считаем от последнего удачного ответа. Часы компьютера могут прыгнуть, а внутренний счётчик стоит, пока компьютер спит. Верим большему.
 const age=()=>Math.max(mono()-anchor.m,local()-anchor.l),clock=()=>Math.round(anchor?anchor.t+age():local()+(s.shift||0));
 // Время биржи обязано идти вровень с внутренним счётчиком. ref — точка отсчёта, run — начало ровного хода после расхождения.
 // behind — на сколько источник, возможно, отстаёт. Число хранится вместе с точкой и со временем само не прощается: снять его могут только верные часы компьютера.
 let ref=null,run=null,behind=0;
 function checked(server){
  const m=mono(),l=local(),was=answer,drift=x=>(server-x.t)-(m-x.m),far=Math.max(0,l-server);
  if(!Number.isSafeInteger(server))throw Error('Нет времени биржи.');
  answer={t:server,m};
  const trust=lag=>{
   if(Math.abs(server-l)<=AHEAD)lag=Math.min(lag,far);
   if(lag>LAG)throw Error('Источник отстаёт от часов компьютера на '+Math.round(lag/1000)+' с. Проверь время на компьютере.');
   return lag;
  },rebase=lag=>{behind=trust(lag);ref={t:server,m,l,lag:behind};run=null};
  if(!ref){if(Math.abs(server-l)>90000)throw Error('Часы компьютера и Binance расходятся. Проверь время на компьютере.');return rebase(far)}
  // outrun — насколько часы компьютера обогнали счётчик: он спал или часы перевели.
  const off=drift(ref),outrun=Math.max(0,(l-ref.l)-(m-ref.m));
  if(Math.abs(off)<=AHEAD){
   // Источник догнал счётчик сам — запаздывание меньше. Если это объясняет короткий сон, не меньше.
   const lag=Math.max(0,ref.lag-off+Math.min(outrun,Math.max(0,off)));
   if(m-ref.m>36e5||Math.abs((l-ref.l)-(m-ref.m))>AHEAD)return rebase(lag);
   behind=trust(lag);run=null;return;
  }
  // Компьютер спал: счётчик стоял, а часы прошли столько же, сколько биржа.
  const slept=anchor?(l-anchor.l)-(server-anchor.t):NaN;
  if(off>0&&Math.abs(slept)<=AHEAD)return rebase(Math.max(0,behind+slept));
  // Полминуты ровного хода рядом с часами компьютера, и точка новая, но возможное запаздывание остаётся при ней.
  if(!run||!was||Math.abs(drift(was))>3000||Math.abs(drift(run))>3000)run={t:server,m};
  else if(m-run.m>=30000&&Math.abs(server-l)<=90000)return rebase(Math.max(0,ref.lag-off+outrun));
  throw Error(off<0?'Источник отстаёт или замер.':'Часы компьютера и Binance расходятся. Проверь время на компьютере.');
 }
 // Время живое, а свечи могут стоять. 45 секунд без единой сделки — цену считаем неизвестной.
 // from — опрос, на котором свеча изменилась, если прошлый был недавно. После разрыва или запуска первая увиденная свеча могла замереть давно: её свежесть не доказана.
 let still=null,looked=null;
 function moving(d){
  const key=d.open?[...d.open,d.trades].join():'',m=mono();
  // Между свечами текущей нет: счёт неподвижности не сбрасываем.
  const from=looked&&Math.max(m-looked.m,d.now-looked.t)<=HOLE?{m,t:d.now}:null;if(key)looked={m,t:d.now};
  if(!still||key&&still.key!==key){still={key,m,from};return}
  if(m-still.m>STILL)throw Error('Свечи не меняются: нет сделок или источник замер.');
 }
 const src=Source.make(get,{local,checked});
 function put(rec){
  if(dead)throw lost(dead);
  const x=line(s.hash,{n:s.n+1,...rec});let now;
  try{now=io.size()}catch{dead='Журнал не читается.';throw lost(dead)}
  if(now<size){dead=GONE;throw lost(dead)}
  if(now>size){dead='Журнал изменила другая программа.';stuck=true;throw lost(dead)}
  try{io.append(x.text)}catch(e){
   if(e.crash)throw e;
   // Строка могла дойти до файла целиком. Не убралась — исход неизвестен.
   dead='Журнал не пишется.';let sure=true;try{io.cut(size)}catch(c){if(c.crash)throw c;sure=false}
   throw Object.assign(lost(dead),{unsure:!sure});
  }
  size+=Buffer.byteLength(x.text);apply(s,JSON.parse(x.text.slice(17)),x.hash);
 }
 function load(){
  let text;dead='';seg=null;last=null;still=null;looked=null;price=null;
  try{text=io.read()}catch(e){if(e.crash)throw e;s||=fresh();dead='Журнал не читается.';return}
  // Уже виденная история обязана быть на месте: пустой файл вместо неё не новый журнал.
  if(size){const b=Buffer.from(text).subarray(0,size),row=b.subarray(b.lastIndexOf(10,size-2)+1).toString();if(b.length<size||row.slice(0,16)!==s.hash){dead=GONE;return}}
  const j=read(text);s=j.s;size=j.good;
  if(j.broken){dead=j.broken;stuck=true}
  else if(s.open&&(s.open.requireVerified??false)!==requireVerified){dead='Другой режим проверки наблюдения, этот журнал только для просмотра.';stuck=true}
  else if(s.open&&s.open.engine!==engine){dead='Правила Енота обновились, этот журнал только для просмотра.';stuck=true}
  else if(s.open&&s.open.source!==source){dead='Журнал вёлся по другому источнику.';stuck=true}
  if(dead)return;
  if(j.torn)try{io.cut(j.good)}catch(e){if(e.crash)throw e;dead='Журнал не пишется.';return}
  // Запуск, который не удалось записать сразу, записываем первым делом потом.
  if(s.open)try{if(!begun){put({k:'start',t:clock()});begun=true}else put({k:'lost',t:clock(),why:'disk'})}catch(e){if(!e.halt)throw e}
 }
 load();
 const appeared=()=>{try{return io.size()>0}catch{return false}};
 function flush(){if(seg?.n)put({k:'watch',from:seg.from,to:seg.to,looks:seg.n,shift:seg.shift});if(seg)seg={...seg,from:seg.to,n:0}}
 // Удачный опрос. Пропуск записывается раньше решений, которые досчитаны после него.
 function saw(now,shift){
  if(seg&&now-seg.to<=HOLE){seg.to=now;seg.n++;seg.shift=shift}
  else{flush();seg={from:now,to:now,n:1,shift};if(now-s.seen>HOLE)flush();else seg.from=s.seen}
  if(seg.to-seg.from>=BEAT)flush();
 }
 const seenAt=()=>Math.max(seg?.to??0,s.seen??0),alive=()=>!dead&&last!==null&&!!seg&&clock()-seenAt()<=HOLE&&!!still?.from&&Math.max(mono()-still.from.m,clock()-still.from.t)+behind<=STILL;
 const rules=()=>({...Trade.base,risk:s.open.risk,refill:s.open.refill!==false,late:s.mode==='auto'?LATE:-Infinity});
 async function first(signal){
  const {symbol,tf,risk}=plan,step=Source.size(tf),d=await src.pull(symbol,tf,(Math.floor(clock()/step)-Source.BACK)*step,signal);
  if(d.closed.length<100)throw Error('У этой пары мало истории.');
  // Решения только с этой минуты: прошлое в журнал не попадает.
  put({k:'open',v:FORMAT,engine,source,...(requireVerified?{requireVerified:true}:{}),account:account(),symbol,tf,risk,...(plan.refill===false?{refill:false}:{}),t:d.now,shift:d.shift,state:Trade.create(1000,d.closed.at(-1)[0])});
  put({k:'start',t:d.now});begun=true;return d;
 }
 async function round(signal){
  const m=mono(),l=local(),meet=d=>{anchor={t:d.now,m,l};d.shift=d.now-l;failed=false};
  if(!s.open){
   if(!plan)throw Error('Журнала ещё нет, укажи пару.');
   const d=await first(signal);moving(d);meet(d);seg={from:d.now,to:d.now,n:1,shift:d.shift};last=d.now;price=d.open;return;
  }
  const base=s.trade,want=s.closing,{symbol,tf}=s.open,{cursor}=base,from=Math.min(deal(base)??cursor,cursor);
  let d=await src.since(symbol,tf,cursor,cursor,signal);
  // Серверы биржи расходятся на доли секунды. Больше секунды назад — старый ответ.
  if(d.now<seenAt()-1000)throw Error('Пришёл устаревший ответ Binance.');
  d.now=Math.max(d.now,seenAt());
  const end=d.closed.at(-1)[0],news=end>cursor,settle=want&&d.open&&deal(base)<=d.open[0];
  let funding=null;
  if(news||settle){
   if(from<d.closed[0][0]){const again=await src.since(symbol,tf,from,cursor,signal);if(again.closed.at(-1)[0]!==end)throw Error('Свеча закрылась во время запроса.');d=again}
   funding=await src.rates(symbol,from,settle?d.open[0]:end,signal);
  }
  // Пока ждали ответ, команда могла отменить план.
  if(s.trade!==base)throw Object.assign(Error('Состояние изменилось во время запроса.'),{again:true});
  if(failed&&d.now-seenAt()>HOLE&&!s.notes.has('source')){flush();put({k:'lost',t:d.now,why:'source',text:trouble})}
  // Опрос с ошибкой ставок или со сменой состояния не подтверждает движение цены.
  moving(d);meet(d);saw(d.now,d.shift);
  const decisionAt=requireVerified?clock():d.now;
  let x=clone(base),events=[];
  if(news){
   const opt={funding,now:decisionAt};
   if(requireVerified)opt.admission={fresh:alive()&&Number.isSafeInteger(d.trades)&&d.trades>0,open:d.open};
   events=Trade.advance(x,d.closed,tf,rules(),opt);
   if(s.mode!=='auto')for(const e of events)if(e.why==='late')e.why=s.mode;
  }
  if(settle&&s.closing===want&&deal(x)===want.deal&&d.open){
   const rows=[...d.closed,d.open],y=clone(x),seen=Trade.advance(y,rows,tf,rules(),{at:new Map(),funding});
   // Стоп или цель в этой же свече уже задеты: запишет её закрытие.
   if(y.pos){
    const out=Trade.finish(y,rows,tf,rules(),{funding},'stas');out[0].t=d.now;
    y.cursor=x.cursor;x=y;events.push(...seen,...out);
   }
  }
  if(news||events.length){
   if(!Virtual.agree([...s.events,...events],x)){dead='Расчёт не сошёлся с журналом.';stuck=true;throw lost(dead)}
   const bars=d.closed.filter(r=>r[0]>cursor),late=bars.filter(r=>decisionAt-next(r[0],tf)>LATE).length;
   put({k:'step',now:decisionAt,bars:bars.length,late,events:events.map(e=>({...e,seen:decisionAt,intime:decisionAt-(!requireVerified&&(e.type==='enter'||['gap','money'].includes(e.why))?next(e.t,tf):e.t)<=LATE})),state:x});
  }
  last=d.now;price=d.open;
 }
 function look(signal){
  if(busy)return busy;
  // Освобождаем только после присваивания: тело может закончиться, ни разу не подождав.
  return busy=(async()=>{
   try{
    // Журнал мог появиться уже после запуска.
    if(dead?!stuck:!s.open&&appeared())load();
    if(dead)return {ok:false,why:dead};
    for(let n=0;;n++)try{await round(signal);break}catch(e){if(!e.again||n>2)throw e}
    trouble='';return {ok:true,why:''};
   }catch(e){
    if(e.crash)throw e;
    if(!e.halt)failed=true,trouble=e instanceof TypeError||['AbortError','TimeoutError'].includes(e.name)?'Нет связи с источником.':e.message;
    // Потерю источника пишем один раз на пропуск, иначе журнал рос бы от каждой неудачи.
    if(!dead&&s.open&&clock()-seenAt()>HOLE&&!s.notes.has('source'))try{flush();put({k:'lost',t:clock(),why:'source',text:trouble})}catch(x){if(!x.halt)throw x}
    return {ok:false,why:dead||trouble};
   }
  })().finally(()=>{busy=null});
 }
 const NAMES=['id','account','action','deal','version','at'];
 // who: {id, role} уже проверенного устройства.
 function command(who,c){
  const no=why=>({ok:false,why});
  if(!c||typeof c!=='object'||Array.isArray(c)||Object.keys(c).some(k=>!NAMES.includes(k))||typeof c.id!=='string'||!/^[\w-]{8,64}$/.test(c.id)||
   !['pause','manual','resume','close'].includes(c.action)||!Number.isSafeInteger(c.at))return no('Неверная команда.');
  const key=sha(JSON.stringify([who.id,...NAMES.map(k=>c[k]??null)])),known=s.commands.get(c.id);
  if(known)return known.key===key?{ok:known.ok,why:known.why,repeat:true}:no('Этот номер уже занят другой командой.');
  if(dead)return no(dead);
  if(!s.open)return no('Наблюдение ещё не началось.');
  const now=clock(),plan=s.trade.plan;let ok=false,why='',effect=false,more={};
  const cancel=reason=>{const state={...clone(s.trade),plan:null};more={events:[{type:'skip',t:plan.bar,d:plan.d,why:reason,seen:now,intime:true}],state}};
  if(c.account!==s.open.account)why='Чужой счёт.';
  else if(who.role!=='owner')why='Нет права.';
  else if(c.action==='pause'||c.action==='manual'){
   ok=true;
   if(s.mode==='manual'||s.mode===c.action)why='Уже действует.';
   else{effect=true;if(plan&&now<plan.bar)cancel(c.action)}
  }
  else if(now-c.at>OLD||c.at-now>5000)why='Экран устарел, обнови его.';
  else if(c.action==='resume'){
   if(s.mode==='manual')why='После «Беру управление» обратного пути пока нет.';
   else if(c.version!==s.modeVersion)why='Режим уже изменился.';
   else if(s.mode==='auto'){ok=true;why='Уже действует.'}
   else if(!alive())why='Нет свежих данных с биржи.';
   else ok=effect=true;
  }
  else if(deal(s.trade)===null)why='Сделки нет.';
  else if(c.deal!==deal(s.trade))why='Это другая сделка.';
  else if(s.closing){ok=true;why='Уже закрывается.'}
  else if(c.version!==s.version)why='Сделка уже изменилась.';
  else{ok=effect=true;more.deal=c.deal;if(plan&&now<plan.bar){cancel('stas');why='План отменён.'}else why='Закрываю по первой цене.'}
  try{put({k:'command',t:now,id:c.id,key,device:who.id,action:c.action,ok,why,effect,...more})}catch(e){if(!e.halt)throw e;return e.unsure?{ok:false,why:'Диск отказал во время записи. Дошла ли команда, пока неизвестно.',unsure:true}:no(dead)}
  return {ok,why};
 }
 const note=rec=>{try{put({...rec,t:clock()});return true}catch(e){if(!e.halt)throw e;return false}};
 // В режиме реконструкции предварительный показ до закрытия свечи проверяет те же условия входа.
 function now(){
  const {pos,plan}=s.trade;if(pos)return pos;
  if(!plan||price?.[0]!==plan.bar)return null;
  return Trade.entry(s.trade.equity,plan,price[1],rules()).pos??null;
 }
 function view(known){
  if(!s.open)return {open:false,dead,trouble,now:clock()};
  const t=clock(),p=now(),up=alive(),open=price&&p&&price[0]>=p.t?price:null,hit=open&&(p.d>0?open[3]<=p.stop:open[2]>=p.stop);
  const hole=t-seenAt()>HOLE?{from:seenAt(),to:null,why:[...(s.notes.size?s.notes:[dead?'disk':'source'])],trade:deal(s.trade)!==null}:null,gaps=[...s.gaps,...(hole?[hole]:[])];
  const away=gaps.reduce((a,g)=>a+(g.to??t)-g.from,0),skips=s.events.filter(e=>e.type==='skip'),done=s.events.filter(e=>e.type==='exit');
  return {open:true,account:s.open.account,source:s.open.source,symbol:s.open.symbol,tf:s.open.tf,risk:s.open.risk,refill:s.open.refill!==false,since:s.open.t,now:t,n:s.n,mark:s.mark,
   requireVerified:s.open.requireVerified===true,unverified:skips.filter(e=>e.why==='unverified').length,fundingVerified:false,
   // Экран присылает последнюю виденную запись. Если её здесь нет, он видел другую, более новую историю.
   same:stuck||!known||known.account!==s.open.account||s.marks.get(known.n)===known.hash,
   mode:s.mode,modeVersion:s.modeVersion,deal:deal(s.trade),version:s.version,closing:!!s.closing,holding:p,plan:p?null:s.trade.plan&&{...s.trade.plan,started:t>=s.trade.plan.bar},price:up?price?.[4]??null:null,
   alive:up,seen:seenAt(),dead,stuck,trouble:trouble||(up||dead||last===null?'':'Свежесть цены не подтверждена.'),behind,protection:!up?'unknown':!p?'none':hit?'hit':'ok',
   summary:Virtual.summary(s.events),meanR:done.reduce((a,e)=>a+e.netR,0)/done.length,skips:skips.length,events:s.events.slice(-60),
   steady:!gaps.length,gaps:gaps.slice(-20),gapCount:gaps.length,gapTrade:gaps.filter(g=>g.trade).length,away,share:t>s.open.t?1-away/(t-s.open.t):1,
   ends:s.ends.slice(-20),crashes:s.ends.filter(e=>!e.clean).length,stops:s.ends.filter(e=>e.clean).length,late:s.late,missed:skips.filter(e=>e.why==='late').length,screens:s.screens,restored:s.restored};
 }
 return {look,command,view,
  revoke:id=>note({k:'device',act:'revoke',id}),pair:(id,name,role)=>note({k:'device',act:'pair',id,name,role}),revoked:id=>s.revoked.has(id),
  screens:count=>!s.open||s.screens===count||note({k:'screens',count}),
  stop(){try{flush()}catch(e){if(!e.halt)throw e;return false}return !s.open||note({k:'stop'})},
  ready:()=>!!s.open&&!dead,next:()=>price?next(price[0],s.open.tf)-clock():null};
}
module.exports={open,read,restore,line,HOLE,BEAT,OLD};
