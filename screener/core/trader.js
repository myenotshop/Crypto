'use strict';
// Учебная реконструкция в браузере. Виртуальные решения с проверкой наблюдения ведёт служба.
(()=>{
const el=id=>document.getElementById('tr'+id),ENGINE='/* ENGINE_ID */:shadow-v1',KEY='enot-trial-'+ENGINE,FRAMES=['5m','15m','1h','4h'],EVERY=15000;
const {frames}=Market,{clock,stamp,money}=EnotChart,{size,BACK}=Source,{pull,since,rates}=Source.make(get);
let log=null,open=null,timer=0,job=null,writer=false,shift=0,bad='',view=null,checkedAt=0,sure=false;
const name=s=>s.slice(0,-4),num=(x,d=2)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(d).replace('.',',');
function read(){
 let raw=null;
 try{raw=localStorage.getItem(KEY)}catch{bad='Браузер не даёт сохранить журнал.';return}
 if(!raw)return log=null;
 try{
  const x=JSON.parse(raw);
  if(x.v!==1||!FRAMES.includes(x.tf)||Market.ticker(x.symbol)!==x.symbol||!Array.isArray(x.events)||!Number.isFinite(x.state?.equity)||!Number.isSafeInteger(x.state.cursor))throw 0;
  log=x;
  if(x.engine!==ENGINE||x.mode!=='shadow'||x.fundingVerified!==false)bad='Журнал другого режима. Доступна только выгрузка.';
  else if(!Virtual.agree(x.events,x.state))bad='Журнал не сходится со своим счётом, продолжать нельзя. Скачай его и начни новый.';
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
 gap:()=>'Свеча открылась уже за стопом.',short:()=>'Мало свечей для расчёта стопа.',money:()=>'Объём меньше допустимого.',late:()=>'Увидел решение поздно, задним числом не вхожу.',
 unverified:()=>'Свежесть цены или открытие нужной свечи не подтверждены. Вход пропущен.',
 pause:()=>'Пауза, новых входов нет.',manual:()=>'Управляет Стас, новых входов нет.',stas:()=>'Стас отменил план до открытия свечи.'};
const outs={stop:'Стоп',target:'Цель',gap:'Открытие за стопом',both:'В одной свече и стоп, и цель, считаю стоп',delisted:'Монету сняли с торгов, последняя цена',end:'Конец данных',stas:'Закрыл Стас'};
const way=d=>d>0?'Лонг':'Шорт';
async function step(){
 clearTimeout(timer);job?.abort();
 if(!log||!writer||bad)return paint();
 const ctrl=job=new AbortController(),{symbol,tf}=log;let wait=EVERY;
 try{
  const {cursor,pos}=log.state,from=Math.min(pos?.t??cursor,cursor);
  let d=await since(symbol,tf,cursor,cursor,ctrl.signal);shift=d.shift;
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
 if(s.plan&&open&&open[0]===s.plan.bar)return Trade.entry(s.equity,s.plan,open[1],{...Trade.base,risk:log.risk}).pos??null;
 return null;
}
// У браузерной реконструкции нет доказательства непрерывного наблюдения.
function shield(p,hit,dig){
 const box=el('Guard'),show=(state,text)=>{box.hidden=!text;box.dataset.state=state;box.textContent=text};
 if(!log)return show('','');
 const last=checkedAt?' Последняя сверка в '+clock(checkedAt)+'.':'';
 if(bad||!sure)return show('unknown','Сверки нет. Защита неизвестна.'+last);
 if(!p)return show('none',log.state.plan?'Есть план, допустимый вход пока не подтверждён.':'Расчётной позиции нет.');
 show(hit?'hit':'unknown',(hit?'Цена коснулась расчётного стопа ':'Расчётный стоп ')+money(p.stop,dig)+'. Защита неизвестна.'+last);
}
// Итоги и строки журнала. Ими же пользуется экран службы.
function stats(sum,skips,meanR,eligible=false){
 if(!eligible)return [['Закрыто сделок',sum.trades],['Отказов',skips],['Финансовый итог','неизвестен','bad']];
 const usd=x=>money(x,2)+' USDT',part=x=>' ('+(x*100).toFixed(1).replace('.',',')+'%)',sign=x=>x>0?'+':x<0?'−':'';
 return [['Внесено',usd(sum.deposited)],['Из них пополнений',sum.refills?sum.refills+' на '+usd(sum.deposited-sum.start):'0'],['Стало',usd(sum.equity)],['Заработано',usd(sum.earned)+part(sum.earnedShare)],['Потеряно',usd(sum.lost)+part(sum.lostShare)],['Итог',sign(sum.net)+usd(Math.abs(sum.net))+part(Math.abs(sum.netShare)).replace('(','('+sign(sum.net))],['Закрыто сделок',sum.trades],['В плюсе',sum.trades?sum.wins:'—'],['В среднем после расходов',sum.trades?num(meanR)+' R':'—'],['Отказов',skips]];
}
function rows(events,dig,eligible=false){
 return events.slice(-60).reverse().map(e=>{
  const tr=document.createElement('tr'),late=e.type!=='enter'&&!e.intime?' Досчитано позже по свечам.':'';
  const cells=e.type==='skip'?['Отказ','',words[e.why]?.(e)||'Причина неизвестна.']:e.type==='plan'?['План · '+way(e.d).toLowerCase(),'',(e.d>0?'HL после HH':'LH после LL')+', комиссия и проскальзывание по модели '+Math.round(e.share*100)+'% риска.']:
   e.type==='refill'?['Пополнение модели',eligible?money(e.amount,0)+' USDT':'','Не хватало на минимальный объём.']:
   e.type==='enter'?[way(e.d)+' · расчётный вход','',money(e.entry,dig)+', стоп '+money(e.stop,dig)+', цель '+money(e.target,dig)+(e.seen?' · увидели '+stamp(e.seen):'')]:
   [way(e.d)+' · выход',eligible?num(e.netR)+' R':'Неизвестен',outs[e.why]+', '+money(e.price,dig)+'.'+(eligible?' Чистыми '+num(e.net)+' USDT.':'')];
  [stamp(e.t),...cells.slice(0,2),cells[2]+late].forEach(x=>{const td=document.createElement('td');td.textContent=x;tr.append(td)});return tr;
 });
}
function paint(){
 const idle=!log,v=view,can=v&&v.live&&FRAMES.includes(v.tf);
 el('Start').hidden=el('RiskBox').hidden=!idle;el('Start').disabled=!can||!writer||!!bad;
 el('Start').textContent=can?'Включить на '+name(v.symbol)+' · '+frames[v.tf]:'Включить';
 el('File').hidden=idle&&!bad;el('Stop').hidden=idle&&!bad||!!log&&(log.engine!==ENGINE||log.mode!=='shadow'||log.fundingVerified!==false);
 el('Show').hidden=idle||v?.symbol===log.symbol&&v?.tf===log.tf&&v.live;
 el('Stats').hidden=el('Box').hidden=idle;
 el('Where').textContent=idle?'':name(log.symbol)+' · '+frames[log.tf]+' · риск '+Math.round((log.risk||Trade.base.risk)*100)+'% · с '+stamp(log.since);
 if(bad){el('Now').textContent=bad;shield();return draw()}
 if(idle){shield();
  el('Now').textContent=!writer?'Расчёт уже идёт в другой вкладке.':can?'Здесь воспроизводим решения по свечам. Для проверки свежести нужна служба.':'Включи живой рынок и интервал 5 м, 15 м, 1 ч или 4 ч.';
  return draw();
 }
 const p=holding(),dig=Math.max(2,Market.decimals([[0,...(p?[p.entry]:[1])]])),done=log.events.filter(e=>e.type==='exit'),last=log.events.at(-1);
 shield(p,p&&open&&(p.d>0?open[3]<=p.stop:open[2]>=p.stop),dig);
 if(p){
  const hit=open&&(p.d>0?open[3]<=p.stop:open[2]>=p.stop),goal=open&&(p.d>0?open[2]>=p.target:open[3]<=p.target);
  el('Now').textContent='По модели · '+way(p.d)+' от '+money(p.entry,dig)+' · стоп '+money(p.stop,dig)+' · цель '+money(p.target,dig)+(hit?' · стоп задет, запишу после закрытия свечи':goal?' · цель задета, запишу после закрытия свечи':'');
 }else el('Now').textContent=log.state.plan?'План · '+way(log.state.plan.d).toLowerCase()+' по открытию свечи.':!last?'Жду первую структурную точку. Пока не вхожу.':last.type==='skip'?'Не вхожу. '+(words[last.why]?.(last)||'Причина неизвестна.'):last.type==='exit'?outs[last.why]+'. Жду следующую точку.':'Жду следующую точку.';
 el('Stats').replaceChildren(...stats(Virtual.summary(log.events),log.events.filter(e=>e.type==='skip').length+(log.forgotten||0),done.reduce((s,e)=>s+e.netR,0)/done.length).map(([k,x])=>{const d=document.createElement('div'),a=document.createElement('small'),b=document.createElement('b');a.textContent=k+' ';b.textContent=x;d.append(a,b);return d}));
 el('Rows').replaceChildren(...rows(log.events,dig));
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
  if(e.type==='exit'&&times.has(e.bar))pins.push({time:e.bar/1000,position:e.d>0?'aboveBar':'belowBar',shape:'square',color:'#a2b0c7',text:'Выход модели'});
 }
 arrows.setMarkers(pins.sort((a,b)=>a.time-b.time));
 if(p)for(const [price,color,title] of [[p.entry,'#8db6ff','вход'],[p.stop,'#ff9988','стоп'],[p.target,'#65e2bf','цель']])
  lines.push(EnotChart.candles.createPriceLine({price,color,title,lineWidth:1,lineStyle:LightweightCharts.LineStyle.Dashed,axisLabelVisible:true}));
 document.getElementById('trial').dataset.pins=pins.length;
}
window.EnotTrial={way,num,stats,rows,hasJournal:()=>!!log||!!bad||el('Archives').childElementCount>0};
EnotChart.onDraw(v=>{view=v;paint()});
el('Start').onclick=async()=>{
 if(!view||!writer||log)return;
 const {symbol,tf}=view;el('Start').disabled=true;feed('wait','Проверяю свечи…');
 try{
  const d=await pull(symbol,tf,(Math.floor((Date.now()+shift)/size(tf))-BACK)*size(tf),new AbortController().signal);
  shift=d.shift;
  if(d.closed.length<100)throw Error('У этой пары мало истории.');
  // Решения только с этой минуты: прошлое в журнал не попадает.
  // initialCursor нужен сверке: если час сменился между запросами времени и свечей, по since его не восстановить.
  const initialCursor=d.closed.at(-1)[0];
  write({v:1,engine:ENGINE,mode:'shadow',fundingVerified:false,symbol,tf,risk:Number(el('Risk').value),since:d.now,initialCursor,state:Trade.create(1000,initialCursor),events:[]});EnotChart.trades(true);step();
 }catch(e){feed('lost',e instanceof TypeError?'Нет связи с Binance.':e.message);paint()}
};
el('Show').onclick=()=>EnotChart.open(log.symbol,log.tf);
function save(key=KEY){
 let raw='';try{raw=localStorage.getItem(key)||''}catch{}
 if(!raw)return;
 const url=URL.createObjectURL(new Blob([raw],{type:'application/json'})),a=document.createElement('a');
 a.href=url;a.download=key+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
el('File').onclick=()=>save();
// Прежние журналы остаются в своих ячейках. Завершение текущего опыта их не удаляет.
try{
 for(let i=0;i<localStorage.length;i++){
  const k=localStorage.key(i);
  if(k===KEY||!/^enot-trial-(v1|[a-f0-9]{12}:shadow-v1)$/.test(k))continue;
  const b=document.createElement('button');b.type='button';b.textContent='Скачать прежний журнал '+k.slice(11);b.onclick=()=>save(k);el('Archives').append(b);
 }
}catch{}
el('Stop').onclick=()=>{
 if(!confirm('Закончить наблюдение и начать с чистого счёта? Журнал сначала скачается файлом.'))return;
 save();clearTimeout(timer);job?.abort();job=null;
 try{localStorage.removeItem(KEY)}catch{}
 log=null;open=null;bad='';checkedAt=0;sure=false;feed('wait','');paint();
};
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&log&&writer&&!job)step()});
function begin(){
 writer=true;read();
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
const T=/* TRIALS */null,$=id=>document.getElementById(id),whole=x=>Math.round(x).toLocaleString('ru-RU'),part=x=>(x*100).toFixed(1).replace('.',',')+'%',sign=x=>x>0?'+':x<0?'−':'',sum=x=>sign(x)+whole(Math.abs(x));
const names={history:'30 месяцев подряд',fixed:'Постоянный риск, плечо 10',months:'Каждый месяц новый счёт',random:'Случайный рынок'};
const main=T.packs.filter(p=>p.pack==='history');
$('vaVerdict').textContent='Расчёт по известным расходам. Финансовый итог неизвестен.';
$('vaWhy').textContent=main.map(p=>'Риск '+p.risk*100+'% на сделку: внесли '+whole(p.deposited)+' USDT, стало '+whole(p.equity)+', итог '+sign(p.net)+whole(Math.abs(p.net))+' USDT, '+sign(p.net)+part(Math.abs(p.netShare))+'. До расходов '+sum(p.net+p.costs)+', расходы забрали '+whole(p.costs)+'.').join(' ');
for(const f of T.frames){const tr=document.createElement('tr');for(const c of [{'15m':'15 м','1h':'1 ч','4h':'4 ч'}[f.tf],f.risk*100+'%',whole(f.deposited),sum(f.net+f.costs),'−'+whole(f.costs),sum(f.net),whole(f.trades)]){const td=document.createElement('td');td.textContent=c;tr.append(td)}$('vaFrames').append(tr)}
for(const p of T.packs){
 const tr=document.createElement('tr');if(p.pack==='history')tr.dataset.main='';
 const cells=[names[p.pack]+' · риск '+p.risk*100+'%',p.pack==='random'?'Придумано':'История',whole(p.deposited),whole(p.equity),sum(p.net+p.costs),'−'+whole(p.costs),sum(p.net)+' · '+sign(p.net)+part(Math.abs(p.netShare)),p.refills+(p.refills?' на '+whole(p.deposited-p.start):''),'+'+whole(p.earned)+' · '+part(p.earnedShare),'−'+whole(p.lost)+' · '+part(p.lostShare),whole(p.trades),p.plus+' из '+p.runs,part(p.dropShare)];
 for(const c of cells){const td=document.createElement('td');td.textContent=c;tr.append(td)}
 tr.children[6].style.color=p.net>0?'var(--mint)':'var(--amber)';$('vaRows').append(tr);
}
})();
// Вкладка «Проверка»: числа из progress.json, без пересчёта.
(()=>{
const P=/* PROGRESS */null,$=id=>document.getElementById(id),V=P.versions,main=V.find(v=>v.main);
const names={'15m':'15 м','1h':'1 ч','4h':'4 ч'},f=(x,d=3)=>(x>0?'+':x<0?'−':'')+Math.abs(x).toFixed(d).replace('.',','),label=v=>names[v.tf]+' · точка ±'+v.width;
const day=t=>new Date(t).toLocaleDateString('ru-RU',{timeZone:'UTC',month:'2-digit',year:'numeric'});
$('pfScope').textContent=P.symbols.map(s=>s.slice(0,-4)).join(', ')+' · '+day(P.from)+' — '+day(P.to-1);
$('pfVerdict').textContent='Полнота списаний не проверена. Финансовый итог неизвестен.';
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
