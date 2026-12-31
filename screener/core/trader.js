'use strict';
// Живая пробная сделка. Считает trade.js, здесь только данные, запись и показ. Запросы идут через get радара.
(()=>{
const el=id=>document.getElementById('tr'+id),KEY='enot-trial-v1',ENGINE='/* ENGINE_ID */',FRAMES=['5m','15m','1h','4h'],BACK=250,EVERY=15000;
const {frames}=Market,{clock,stamp,money}=EnotChart,checked=EnotChart.fresh();
let log=null,open=null,timer=0,job=null,writer=false,shift=0,bad='',view=null,checkedAt=0,sure=false;
const size=tf=>Market.next(0,tf),name=s=>s.slice(0,-4),num=(x,d=2)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(d).replace('.',',');
function read(){
 let raw=null;
 try{raw=localStorage.getItem(KEY)}catch{bad='Браузер не даёт сохранить журнал.';return}
 if(!raw)return log=null;
 try{
  const x=JSON.parse(raw);
  if(x.v!==1||!FRAMES.includes(x.tf)||Market.ticker(x.symbol)!==x.symbol||!Array.isArray(x.events)||!Number.isFinite(x.state?.equity)||!Number.isSafeInteger(x.state.cursor))throw 0;
  log=x;
  if(x.engine===ENGINE&&!Virtual.agree(x.events,x.state))bad='Журнал не сходится со своим счётом, продолжать нельзя. Скачай его и начни новый.';
 }catch{bad='Журнал повреждён. Скачай его и начни новый.'}
}
function write(x){
 const raw=JSON.stringify(x);
 try{localStorage.setItem(KEY,raw);if(localStorage.getItem(KEY)!==raw)throw 0}
 catch{throw Object.assign(Error('Журнал не сохранился, наблюдение остановлено.'),{fatal:true})}
 log=x;
}
const words={
 trend:e=>e.d>0?'Есть HL, но последний максимум '+(e.other||'ещё не найден')+'. Тренда вверх нет.':'Есть LH, но последний минимум '+(e.other||'ещё не найден')+'. Тренда вниз нет.',
 cost:e=>'Стоп слишком близко: расходы заберут '+Math.round(e.share*100)+'% риска.',busy:()=>'Прежняя сделка ещё открыта.',
 gap:()=>'Свеча открылась уже за стопом.',short:()=>'Мало свечей для расчёта стопа.',money:()=>'Денег не хватает даже после пополнения.',late:()=>'Увидел решение поздно, задним числом не вхожу.'};
const outs={stop:'Стоп',target:'Цель',gap:'Открытие за стопом',both:'В одной свече и стоп, и цель, считаю стоп',delisted:'Монету сняли с торгов, последняя цена',end:'Конец данных'};
const way=d=>d>0?'Лонг':'Шорт';
const GAP='Binance прислал не все свечи. Ничего не записываю.',births=new Map();
// Самая первая свеча пары. Нужна, только если история началась позже запроса: монета новая или ответ обрезан.
// Запоминаем только совпавший ответ, чтобы одна ошибка биржи не мешала восстановлению.
async function born(symbol,tf,start,signal){
 const key=symbol+' '+tf;
 if(births.get(key)===start)return true;
 if((await get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&startTime=0&limit=1',signal))?.[0]?.[0]!==start)return false;
 births.set(key,start);return true;
}
// Все свечи с first до текущей. Каждая страница обязана начаться ровно там, где кончилась прежняя.
async function pull(symbol,tf,first,signal){
 const {serverTime}=await get('time',signal);checked(serverTime,Date.now());
 let raw=[],at=first;
 // Страница короче запрошенной не означает конец данных, поэтому идём до времени биржи.
 for(let left=Math.ceil((serverTime-first)/size(tf)/500)+2;at<=serverTime;left--){
  if(!left)throw Error(GAP);
  const part=await get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&startTime='+at+'&limit=1000',signal);
  if(!Array.isArray(part))throw Error(GAP);
  if(!part.length)break;
  const start=part[0]?.[0];
  if(start!==at&&(raw.length||!(start>at)||!await born(symbol,tf,start,signal)))throw Error(GAP);
  raw=raw.concat(part);at=Market.next(part.at(-1)?.[0],tf);
  if(!(at>start))throw Error(GAP);
 }
 shift=serverTime-Date.now();
 const d=Market.parse(raw,tf,serverTime);
 if(!d.closed.length)throw Error(GAP);
 return {now:serverTime,...d};
}
// Свечи для продолжения журнала: сама последняя записанная и всё до неё, что нужно расчёту.
async function since(symbol,tf,from,cursor,signal){
 const d=await pull(symbol,tf,from-BACK*size(tf),signal);
 if(d.closed[0][0]>from||d.closed.at(-1)[0]<cursor)throw Error(GAP);
 return d;
}
// Ставки финансирования от начала позиции до открытия последней закрытой свечи. Перерыв между списаниями не больше 8 часов.
async function rates(symbol,from,until,signal){
 const HOUR=3600000,GAP8=8*HOUR,out=[],fail=()=>{throw Error('Binance прислал не все ставки финансирования. Ничего не записываю.')};
 for(let at=from-GAP8-60000;;at=out.at(-1)[0]+1){
  const part=await get('fundingRate?symbol='+encodeURIComponent(symbol)+'&startTime='+at+'&limit=1000',signal);
  if(!Array.isArray(part))fail();
  for(const x of part){
   const t=Number(x?.fundingTime),r=x?.fundingRate===''||x?.fundingRate==null?NaN:Number(x.fundingRate);
   if(!Number.isSafeInteger(t)||!Number.isFinite(r)||t<at||out.length&&t<=out.at(-1)[0])fail();
   out.push([t,r]);
  }
  if(part.length<1000)break;
 }
 const slots=out.map(x=>Math.round(x[0]/HOUR)*HOUR);
 if(!slots.length||slots[0]>from||until-slots.at(-1)>=GAP8||slots.some((t,i)=>i&&t-slots[i-1]>GAP8))fail();
 return out;
}
async function step(){
 clearTimeout(timer);job?.abort();
 if(!log||!writer||bad)return paint();
 const ctrl=job=new AbortController(),{symbol,tf}=log;let wait=EVERY;
 try{
  const {cursor,pos}=log.state,from=Math.min(pos?.t??cursor,cursor);
  let d=await since(symbol,tf,cursor,cursor,ctrl.signal);
  if(job!==ctrl)return;
  if(d.closed.at(-1)[0]>cursor){
   // Старой позиции нужны свечи с её открытия: по ним считается цена каждого списания.
   if(from<d.closed[0][0])d=await since(symbol,tf,from,cursor,ctrl.signal);
   const paid=await rates(symbol,from,d.closed.at(-1)[0],ctrl.signal);
   if(job!==ctrl)return;
   const x=JSON.parse(JSON.stringify(log));
   for(const e of Trade.advance(x.state,d.closed,tf,{...Trade.base,risk:x.risk},{funding:paid,now:d.now})){
    // Решение записано вовремя, если следующая свеча тогда ещё не закрылась.
    x.events.push({...e,seen:d.now,intime:d.now-e.t<size(tf)});
   }
   const skips=x.events.filter(e=>e.type==='skip');
   if(skips.length>300){const old=new Set(skips.slice(0,skips.length-300));x.events=x.events.filter(e=>!old.has(e));x.forgotten=(x.forgotten||0)+old.size}
   write(x);
  }
  open=d.open;checkedAt=d.now;sure=true;feed('live','Обновлено в '+clock(d.now)+'. Следующее решение после '+clock(Market.next(d.open?d.open[0]:d.closed.at(-1)[0],tf))+'. Держи программу открытой.');
  const left=Market.next(d.open?d.open[0]:d.closed.at(-1)[0],tf)-d.now+1500;if(left>0)wait=Math.min(wait,left);
 }catch(e){
  if(job!==ctrl)return;
  open=null;sure=false;wait=e.fatal?300000:30000;
  if(!writer||/сохранился/.test(e.message)){bad=e.message}
  feed('lost',(e instanceof TypeError||e.name==='AbortError'?'Нет связи с Binance.':e.message)+(bad?'':' Повторю сам, пропущенные свечи досчитаю.'));
 }
 if(job===ctrl){job=null;if(!bad)timer=setTimeout(step,wait);paint()}
}
function feed(state,text){el('Feed').dataset.state=state;el('Feed').textContent=text}
// Позиция сейчас. План превращается в позицию по открытию текущей свечи, в журнал вход попадёт после её закрытия.
function holding(){
 const s=log?.state;if(!s)return null;
 if(s.pos)return s.pos;
 if(s.plan&&open&&open[0]===s.plan.bar){const risk=s.plan.d*(open[1]-s.plan.stop);return risk>0?{d:s.plan.d,t:open[0],entry:open[1],stop:s.plan.stop,risk,target:open[1]+s.plan.d*Trade.base.target*risk}:null}
 return null;
}
// Что известно о защите. Без свежей сверки уверенности нет, даже если в журнале стоит стоп.
function shield(p,hit,dig){
 const box=el('Guard'),show=(state,text)=>{box.hidden=!text;box.dataset.state=state;box.textContent=text};
 if(!log)return show('','');
 const last=checkedAt?' Последняя сверка в '+clock(checkedAt)+'.':'';
 if(bad||!sure)return show('unknown',(log.state.pos||log.state.plan?'Защита неизвестна.':'Сверки с биржей нет.')+last+' Новых входов нет.');
 if(!p)return show('none',log.state.plan?'Жду открытия свечи, стоп задан заранее: '+money(log.state.plan.stop,dig)+'.':'Позиции нет, защищать нечего.');
 show(hit?'hit':'ok',(hit?'Стоп задет: ':'Защита стоит: виртуальный стоп ')+money(p.stop,dig)+', сверено в '+clock(checkedAt)+'.');
}
function paint(){
 const idle=!log,v=view,can=v&&v.live&&FRAMES.includes(v.tf);
 el('Start').hidden=el('RiskBox').hidden=!idle;el('Start').disabled=!can||!writer||!!bad;
 el('Start').textContent=can?'Включить на '+name(v.symbol)+' · '+frames[v.tf]:'Включить';
 for(const id of ['Stop','File'])el(id).hidden=idle&&!bad;
 el('Show').hidden=idle||v?.symbol===log.symbol&&v?.tf===log.tf&&v.live;
 el('Stats').hidden=el('Box').hidden=idle;
 el('Where').textContent=idle?'':name(log.symbol)+' · '+frames[log.tf]+' · риск '+Math.round((log.risk||Trade.base.risk)*100)+'% · с '+stamp(log.since);
 if(bad){el('Now').textContent=bad;shield();return draw()}
 if(idle){shield();
  el('Now').textContent=!writer?'Енот уже наблюдает в другой вкладке.':can?'Енот будет сам решать на каждой закрытой свече, входить или нет, и записывать причину.':'Включи живой рынок и интервал 5 м, 15 м, 1 ч или 4 ч.';
  return draw();
 }
 const p=holding(),dig=Math.max(2,Market.decimals([[0,...(p?[p.entry]:[1])]])),done=log.events.filter(e=>e.type==='exit'),last=log.events.at(-1);
 shield(p,p&&open&&(p.d>0?open[3]<=p.stop:open[2]>=p.stop),dig);
 if(p){
  const c=open?.[4],r=c?p.d*(c-p.entry)/p.risk:null,hit=open&&(p.d>0?open[3]<=p.stop:open[2]>=p.stop),goal=open&&(p.d>0?open[2]>=p.target:open[3]<=p.target);
  el('Now').textContent=way(p.d)+' от '+money(p.entry,dig)+' · стоп '+money(p.stop,dig)+' · цель '+money(p.target,dig)+(hit?' · стоп задет, запишу после закрытия свечи':goal?' · цель задета, запишу после закрытия свечи':r===null?'':' · сейчас '+num(r)+' R до расходов');
 }else el('Now').textContent=log.state.plan?'План: '+way(log.state.plan.d).toLowerCase()+' по открытию свечи.':!last?'Жду первую структурную точку. Пока не вхожу.':last.type==='skip'?'Не вхожу. '+words[last.why](last):last.type==='exit'?outs[last.why]+' · '+num(last.netR)+' R после расходов. Жду следующую точку.':'Жду следующую точку.';
 const sum=Virtual.summary(log.events),usd=x=>money(x,2)+' USDT',part=x=>' ('+(x*100).toFixed(1).replace('.',',')+'%)',sign=x=>x>0?'+':x<0?'−':'';
 const stats=[['Внесено',usd(sum.deposited)],['Из них пополнений',sum.refills?sum.refills+' на '+usd(sum.deposited-sum.start):'0'],['Стало',usd(sum.equity)],['Заработано',usd(sum.earned)+part(sum.earnedShare)],['Потеряно',usd(sum.lost)+part(sum.lostShare)],['Итог',sign(sum.net)+usd(Math.abs(sum.net))+part(Math.abs(sum.netShare)).replace('(','('+sign(sum.net))],['Закрыто сделок',done.length],['В плюсе',done.length?done.filter(e=>e.net>0).length:'—'],['В среднем после расходов',done.length?num(done.reduce((s,e)=>s+e.netR,0)/done.length)+' R':'—'],['Отказов',log.events.filter(e=>e.type==='skip').length+(log.forgotten||0)]];
 el('Stats').replaceChildren(...stats.map(([k,x])=>{const d=document.createElement('div'),a=document.createElement('small'),b=document.createElement('b');a.textContent=k+' ';b.textContent=x;d.append(a,b);return d}));
 el('Rows').replaceChildren(...log.events.slice(-60).reverse().map(e=>{
  const tr=document.createElement('tr'),late=e.type!=='enter'&&!e.intime?' Досчитано позже по свечам.':'';
  const cells=e.type==='skip'?['Отказ','',words[e.why](e)]:e.type==='plan'?['План: '+way(e.d).toLowerCase(),'',(e.d>0?'HL после HH':'LH после LL')+', расходы '+Math.round(e.share*100)+'% риска.']:
   e.type==='refill'?['Пополнение',money(e.amount,0)+' USDT','Денег не хватало на заявку. Внесено всего '+money(e.deposited,0)+' USDT. Это не заработок.']:
   e.type==='enter'?[way(e.d)+' · вход','',money(e.entry,dig)+', стоп '+money(e.stop,dig)+', цель '+money(e.target,dig)]:[way(e.d)+' · выход',num(e.netR)+' R',outs[e.why]+', '+money(e.price,dig)+'. Чистыми '+num(e.net)+' USDT.'];
  [stamp(e.t),...cells.slice(0,2),cells[2]+late].forEach(x=>{const td=document.createElement('td');td.textContent=x;tr.append(td)});return tr;
 }));
 draw();
}
// Стрелки и уровни на графике. На архиве те же правила считаются по видимым свечам, будущее скрыто.
let lines=[];
const arrows=LightweightCharts.createSeriesMarkers(EnotChart.candles,[]);
function draw(){
 for(const l of lines)EnotChart.candles.removePriceLine(l);lines=[];
 let events=[],p=null;
 if(view&&view.source==='archive'&&view.trades&&['5m','15m','1h','4h','1d'].includes(view.tf)){
  const s=Trade.create();events=Trade.advance(s,view.rows,view.tf);p=s.pos;
 }else if(view&&view.source==='live'&&log&&view.symbol===log.symbol&&view.tf===log.tf){if(view.trades)events=log.events;if(view.live)p=holding()}
 const times=new Set(view?.rows.map(r=>r[0])),pins=[];
 for(const e of events){
  if(e.type==='enter'&&times.has(e.t))pins.push({time:e.t/1000,position:e.d>0?'belowBar':'aboveBar',shape:e.d>0?'arrowUp':'arrowDown',color:'#8db6ff',text:way(e.d)});
  if(e.type==='exit'&&times.has(e.bar))pins.push({time:e.bar/1000,position:e.d>0?'aboveBar':'belowBar',shape:'square',color:e.net>0?'#65e2bf':'#ff9988',text:num(e.netR,1)+' R'});
 }
 arrows.setMarkers(pins.sort((a,b)=>a.time-b.time));
 if(p)for(const [price,color,title] of [[p.entry,'#8db6ff','вход'],[p.stop,'#ff9988','стоп'],[p.target,'#65e2bf','цель']])
  lines.push(EnotChart.candles.createPriceLine({price,color,title,lineWidth:1,lineStyle:LightweightCharts.LineStyle.Dashed,axisLabelVisible:true}));
 document.getElementById('trial').dataset.pins=pins.length;
}
EnotChart.onDraw(v=>{view=v;paint()});
el('Start').onclick=async()=>{
 if(!view||!writer||log)return;
 const {symbol,tf}=view;el('Start').disabled=true;feed('wait','Проверяю свечи…');
 try{
  const d=await pull(symbol,tf,(Math.floor((Date.now()+shift)/size(tf))-BACK)*size(tf),new AbortController().signal);
  if(d.closed.length<100)throw Error('У этой пары мало истории.');
  // Решения только с этой минуты: прошлое в журнал не попадает.
  // initialCursor нужен сверке: если час сменился между запросами времени и свечей, по since его не восстановить.
  const initialCursor=d.closed.at(-1)[0];
  write({v:1,engine:ENGINE,symbol,tf,risk:Number(el('Risk').value),since:d.now,initialCursor,state:Trade.create(1000,initialCursor),events:[]});EnotChart.trades(true);step();
 }catch(e){feed('lost',e instanceof TypeError?'Нет связи с Binance.':e.message);paint()}
};
el('Show').onclick=()=>EnotChart.open(log.symbol,log.tf);
function save(){
 let raw='';try{raw=localStorage.getItem(KEY)||''}catch{}
 const url=URL.createObjectURL(new Blob([raw],{type:'application/json'})),a=document.createElement('a');
 a.href=url;a.download='enot-trial-'+(log?name(log.symbol)+'-'+log.tf:'broken')+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
el('File').onclick=save;
el('Stop').onclick=()=>{
 if(!confirm('Закончить наблюдение и начать с чистого счёта? Журнал сначала скачается файлом.'))return;
 save();clearTimeout(timer);job?.abort();job=null;
 try{localStorage.removeItem(KEY)}catch{}
 log=null;open=null;bad='';checkedAt=0;sure=false;feed('wait','');paint();
};
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&log&&writer&&!job)step()});
function begin(){
 writer=true;read();
 if(log&&log.engine!==ENGINE){bad='Правила Енота обновились. Скачай старый журнал и нажми «Закончить», чтобы начать новый.'}
 step();
}
// Пишет только одна вкладка, иначе журналы перетрут друг друга.
if(navigator.locks)navigator.locks.request('enot-trial',{ifAvailable:true},lock=>{
 if(lock){begin();return new Promise(()=>{})}
 read();log=null;paint();
});else begin();
})();
// Вкладка «Проверка», виртуальный счёт: числа из trials.json, без пересчёта.
(()=>{
const T=/* TRIALS */null,$=id=>document.getElementById(id),whole=x=>Math.round(x).toLocaleString('ru-RU'),part=x=>(x*100).toFixed(1).replace('.',',')+'%',sign=x=>x>0?'+':x<0?'−':'';
const names={history:'30 месяцев подряд',fixed:'Постоянный риск, плечо 10',months:'Каждый месяц новый счёт',random:'Случайный рынок'};
const main=T.packs.filter(p=>p.pack==='history');
$('vaVerdict').textContent=T.packs.some(p=>p.pack!=='random'&&p.net>0)?'Есть пачки с плюсом, нужна новая проверка':'Сейчас виртуальный счёт теряет деньги';
$('vaWhy').textContent=main.map(p=>'Риск '+p.risk*100+'% на сделку: внесли '+whole(p.deposited)+' USDT, стало '+whole(p.equity)+', итог '+sign(p.net)+whole(Math.abs(p.net))+' USDT, '+sign(p.net)+part(Math.abs(p.netShare))+'.').join(' ');
for(const p of T.packs){
 const tr=document.createElement('tr');if(p.pack==='history')tr.dataset.main='';
 const cells=[names[p.pack]+' · риск '+p.risk*100+'%',p.pack==='random'?'Придумано':'История',whole(p.deposited),p.refills+(p.refills?' на '+whole(p.deposited-p.start):''),whole(p.equity),'+'+whole(p.earned)+' · '+part(p.earnedShare),'−'+whole(p.lost)+' · '+part(p.lostShare),sign(p.net)+whole(Math.abs(p.net))+' · '+sign(p.net)+part(Math.abs(p.netShare)),whole(p.trades),p.plus+' из '+p.runs,part(p.dropShare)];
 for(const c of cells){const td=document.createElement('td');td.textContent=c;tr.append(td)}
 tr.children[7].style.color=p.net>0?'var(--mint)':'var(--amber)';$('vaRows').append(tr);
}
})();
// Вкладка «Проверка»: числа из progress.json, без пересчёта.
(()=>{
const P=/* PROGRESS */null,$=id=>document.getElementById(id),V=P.versions,main=V.find(v=>v.main);
const names={'15m':'15 м','1h':'1 ч','4h':'4 ч'},f=(x,d=3)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(d).replace('.',','),label=v=>names[v.tf]+' · точка ±'+v.width;
const good=V.filter(v=>v.interval[0]>0),day=t=>new Date(t).toLocaleDateString('ru-RU',{timeZone:'UTC',month:'2-digit',year:'numeric'});
$('pfScope').textContent=P.symbols.map(s=>s.slice(0,-4)).join(', ')+' · '+day(P.from)+' — '+day(P.to-1);
$('pfVerdict').textContent=good.length?'Есть версии с плюсом, нужна новая проверка':'Пока Енот не зарабатывает';
$('pfWhy').textContent='Основная версия, '+label(main)+': '+main.trades.toLocaleString('ru-RU')+' сделок. До расходов '+f(main.grossR)+' R на сделку, после расходов '+f(main.netR)+' R. '+
 (main.coin.beaten>=.95?'Структура угадывает направление лучше монетки, но ':'Структура не отличима от монетки, и ')+'комиссия с проскальзыванием забирают '+f(main.costR).slice(1)+' R.';
const all=V.flatMap(v=>[...v.interval,v.coin.low,v.coin.high]),lo=Math.min(...all,0)-.01,hi=Math.max(...all,0)+.01,L=122,H=34,bottom=V.length*H+8;
function plot(W){
const x=t=>L+(t-lo)/(hi-lo)*(W-L-24),gap=W<620?.1:.05;
let s='<svg viewBox="0 0 '+W+' '+(bottom+44)+'" role="img" aria-label="Результат версий после расходов, числа в таблице ниже" font-size="13">';
for(let t=Math.ceil(lo/gap)*gap;t<=hi+1e-9;t+=gap)s+='<path d="M'+x(t)+' 4V'+bottom+'" stroke="'+(Math.abs(t)<1e-9?'#a2b0c7':'#223044')+'"/><text x="'+x(t)+'" y="'+(bottom+18)+'" text-anchor="middle" fill="#a2b0c7">'+(Math.abs(t)<1e-9?'0':f(t,2))+'</text>';
V.forEach((v,i)=>{const y=i*H+H/2+6;s+='<g data-v="'+i+'" tabindex="0" style="cursor:pointer"><rect x="0" y="'+(y-H/2)+'" width="'+W+'" height="'+H+'" fill="transparent"/><text x="4" y="'+(y+4)+'" fill="#eef3fb"'+(v.main?' font-weight="700"':'')+'>'+label(v)+'</text>'+
 '<rect x="'+x(v.coin.low)+'" y="'+(y-7)+'" width="'+(x(v.coin.high)-x(v.coin.low))+'" height="14" rx="4" fill="#7d8aa0" opacity=".38"/>'+
 '<path d="M'+x(v.interval[0])+' '+y+'H'+x(v.interval[1])+'" stroke="#62e1bc" stroke-width="2"/><circle cx="'+x(v.netR)+'" cy="'+y+'" r="5" fill="#62e1bc" stroke="#111924" stroke-width="2"/></g>'});
$('pfPlot').innerHTML=s+'<text x="'+x(0)+'" y="'+(bottom+37)+'" text-anchor="middle" fill="#a2b0c7">результат на сделку, R</text></svg>';
}
new ResizeObserver(([e])=>{const w=Math.round(e.contentRect.width);if(w>0)plot(w)}).observe($('pfPlot'));
const tip=e=>{const g=e.target.closest?.('[data-v]');if(!g)return;const v=V[g.dataset.v];$('pfTip').textContent=label(v)+'. После расходов '+f(v.netR)+' R, диапазон от '+f(v.interval[0])+' до '+f(v.interval[1])+'. Монетка '+f(v.coin.mean)+'. Стопов '+((v.why.stop||0)+(v.why.gap||0)+(v.why.both||0)).toLocaleString('ru-RU')+', целей '+v.why.target.toLocaleString('ru-RU')+'.'};
for(const k of ['pointerover','click','focusin'])$('pfPlot').addEventListener(k,tip);
for(const v of V){const tr=document.createElement('tr');if(v.main)tr.dataset.main='';
 for(const c of [label(v)+(v.main?' · основная':''),v.trades.toLocaleString('ru-RU'),(v.wins*100).toFixed(1).replace('.',',')+'%',f(v.grossR),f(v.netR),f(v.interval[0])+' … '+f(v.interval[1]),f(v.coin.mean),Math.round(v.coin.beaten*100)+'%']){const td=document.createElement('td');td.textContent=c;tr.append(td)}
 $('pfRows').append(tr)}
})();
