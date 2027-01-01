'use strict';
// Экран графика. get и pins берутся из радара: запросы идут через его общую паузу при лимите Binance.
(()=>{
const {frames}=Market,L=LightweightCharts,$=id=>document.getElementById(id),el=id=>$('ch'+id);
const root=$('enotChart'),archive=/* HISTORY */{};
const POLL=3000,FULL=1000,TAIL=50,PAGES=20;

function screen(name){
 document.body.dataset.screen=name;
 for(const b of $('screens').children)b.setAttribute('aria-pressed',String(b.dataset.screen===name));
 scrollTo(0,0);
}
for(const b of $('screens').children)b.onclick=()=>screen(b.dataset.screen);

const KEY='enot-chart-v1',view={symbol:'BTCUSDT',tf:'15m',layer:false,trades:false,mode:'all',width:2,rule:'lesson',swings:false};
try{
 const s=JSON.parse(localStorage.getItem(KEY))||{};
 if(Market.ticker(s.symbol||'')===s.symbol)view.symbol=s.symbol;
 if(Object.hasOwn(frames,s.tf))view.tf=s.tf;
 if(['all','low','high'].includes(s.mode))view.mode=s.mode;
 if([1,2,3].includes(s.width))view.width=s.width;
 if(s.rule==='simple')view.rule='simple';
 view.layer=s.layer===true;view.swings=s.swings===true;view.trades=s.trades===true;
}catch{}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(view))}catch{}};

// Время биржи хранится в UTC, показываем Киев.
const kyiv=new Intl.DateTimeFormat('ru-RU',{timeZone:'Europe/Kyiv',day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
function parts(t){const p={};for(const x of kyiv.formatToParts(t))p[x.type]=x.value;return p}
const big=()=>['1d','1w','1M'].includes(shown?.tf||view.tf);
function stamp(t,tf,year){
 if(tf?['1d','1w','1M'].includes(tf):big()){const [y,m,d]=new Date(t).toISOString().slice(0,10).split('-');return d+'.'+m+'.'+y}
 const p=parts(t);return p.day+'.'+p.month+(year?'.'+p.year:'')+' '+p.hour+':'+p.minute;
}
// Свежесть ответа. Свечи и время могут согласованно прийти из прошлого, поэтому сверяемся с часами компьютера
// и не принимаем время раньше уже принятого. Граница 90 с та же, что в журнале радара.
function fresh(){
 let last=0;
 return (server,local)=>{
  if(!Number.isSafeInteger(server)||Math.abs(server-local)>90000)throw Error('Часы компьютера и Binance расходятся больше чем на 90 секунд. Проверь время на компьютере.');
  if(server<last)throw Error('Пришёл устаревший ответ Binance.');
  last=server;
 };
}
const clock=t=>{const p=parts(t);return p.hour+':'+p.minute+':'+p.second};
const money=(v,d)=>v.toLocaleString('ru-RU',{minimumFractionDigits:d,maximumFractionDigits:d});

// shown — то, что сейчас на экране: пара, интервал, закрытые свечи, текущая свеча, источник.
let shown=null,live=true,end=null,chosen=-1,current=[],digits=2;
let job=null,timer=0,failures=0,shift=0;const checked=fresh();

const chart=L.createChart(el('Plot'),{autoSize:true,
 layout:{background:{type:L.ColorType.Solid,color:'#0d1420'},textColor:'#a2b0c7',attributionLogo:true},
 grid:{vertLines:{color:'#1a2534'},horzLines:{color:'#1a2534'}},
 crosshair:{mode:L.CrosshairMode.Normal},
 localization:{locale:'ru-RU',timeFormatter:t=>stamp(t*1000)},
 rightPriceScale:{borderColor:'#263345',scaleMargins:{top:.1,bottom:.22}},
 timeScale:{borderColor:'#263345',timeVisible:true,barSpacing:9,rightOffset:6,minBarSpacing:1,tickMarkMaxCharacterLength:11,
  tickMarkFormatter:(t,type)=>{
   const s=stamp(t*1000);
   if(big())return type===L.TickMarkType.Year?s.slice(6):type===L.TickMarkType.Month?s.slice(3):s.slice(0,5);
   return type<=L.TickMarkType.DayOfMonth?s:s.slice(6);
  }}});
const candles=chart.addSeries(L.CandlestickSeries,{upColor:'#38ceb2',downColor:'#f37880',wickUpColor:'#38ceb2',wickDownColor:'#f37880',borderVisible:false});
const volume=chart.addSeries(L.HistogramSeries,{priceScaleId:'v',priceFormat:{type:'volume'},priceLineVisible:false,lastValueVisible:false});
volume.priceScale().applyOptions({scaleMargins:{top:.85,bottom:0}});
const link=chart.addSeries(L.LineSeries,{color:'#facc80',lineWidth:2,lineStyle:L.LineStyle.Dashed,priceLineVisible:false,lastValueVisible:false,crosshairMarkerVisible:false,autoscaleInfoProvider:()=>null});
// Линии, которых цена ещё не пробила. Масштаб графика не меняют.
const rail=(title,lineStyle)=>chart.addSeries(L.LineSeries,{color:'#e7edf7',lineWidth:1,lineStyle,title,priceLineVisible:false,lastValueVisible:true,crosshairMarkerVisible:false,autoscaleInfoProvider:()=>null});
const guard=rail('BOS?',L.LineStyle.Dashed),lead=rail('CONF?',L.LineStyle.Dashed),picture=Lesson1View.create(chart,candles,(n,seen)=>{const t=[n?'Подписей без места: '+n+'. Приблизь график, чтобы их увидеть.':'',seen?'':'На этом участке точек не видно. Отдали график или нажми «‹ метка».'].filter(Boolean).join(' ');if(el('Hidden').textContent!==t)el('Hidden').textContent=t});
const labels=L.createSeriesMarkers(candles,[]);
const colors={HL:'#65e2bf',HH:'#65e2bf',LL:'#ff9988',LH:'#ff9988'};
const names={L:'Первый минимум',H:'Первый максимум',HL:'Минимум выше предыдущего',LL:'Минимум ниже предыдущего',LH:'Максимум ниже предыдущего',HH:'Максимум выше предыдущего',EQL:'Равные минимумы',EQH:'Равные максимумы'};

const roles={HH:'Вершина роста',HL:'Точка отката в росте',LL:'Минимум снижения',LH:'Точка отката в снижении'};
// Ответ урока 1 зависит от того, с какой свечи начат счёт. Поэтому начало запоминается для каждой пары и периода,
// и после перезапуска свечи догружаются до него же. Первый раз берём PAGES страниц: почему столько, tools/hq19/l1_4/README.md.
const FROM='enot-from-v1',starts=()=>{try{const x=JSON.parse(localStorage.getItem(FROM));return x&&typeof x==='object'&&!Array.isArray(x)?x:{}}catch{return {}}};
function keepStart(name,t){
 const all=starts();if(all[name]===t)return;
 delete all[name];all[name]=t;
 try{localStorage.setItem(FROM,JSON.stringify(Object.fromEntries(Object.entries(all).slice(-200))))}catch{}
}
async function history(symbol,tf,signal,since){
 const read=more=>get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&limit='+FULL+more,signal),name=symbol+'|'+tf;
 const [{serverTime},raw]=await Promise.all([get('time',signal),read('')]);
 checked(serverTime,Date.now());
 let rows=Market.parse(raw,tf,serverTime).closed,why=raw.length<FULL?'это вся история монеты':'',short=false;
 if(!rows.length)return {rows,note:'',short};
 const saved=since??starts()[name],size=Market.next(0,tf),last=rows.at(-1)[0];
 // Прежнее начало слишком далеко: счёт начинается заново, и это сказано на экране.
 const lost=Number.isSafeInteger(saved)&&(last-saved)/size>=FULL*PAGES*2,want=Number.isSafeInteger(saved)&&!lost&&saved<=last?saved:last-size*(FULL*PAGES-2);
 while(!why&&rows[0][0]>want){
  const old=await read('&endTime='+(rows[0][0]-1));
  if(!Array.isArray(old))throw Error('Binance не прислал свечи.');
  if(old.length)try{rows=Market.validate(Market.parse(old,tf,old.at(-1)[6]+1).closed.concat(rows),tf)}catch{why='раньше в свечах Binance разрыв';short=rows.length<FULL*PAGES-2;break}
  if(old.length<FULL)why='это вся история монеты';
 }
 // Страница приносит и лишние свечи левее прежнего начала: с ними ответ мог бы стать другим.
 rows=rows.filter(r=>r[0]>=want);
 keepStart(name,rows[0][0]);
 return {rows,short,note:'Счёт начат со свечи '+stamp(rows[0][0],tf,true)+(why?', '+why:'')+(lost?'. Прежнее начало слишком далеко, структура могла измениться':'')};
}
// Истории не хватило: структура на экране остаётся, направление не называем.
const unsure=(s,short)=>short?{...s,direction:0,why:'мало истории, с более ранними свечами ответ может быть другим'}:s;
// Структура урока 1 на последней видимой свече. Свечи подаются по одной, правее видимой ничего не считается.
// Цены переводятся в целые шаги, чтобы сравнения были точными.
const readers={};
const places=rows=>{let n=0;for(const r of rows)for(let k=1;k<5;k++){const [m,e]=String(r[k]).split('e');n=Math.max(n,(m.split('.')[1]||'').length-(Number(e)||0))}return n};
function reader(name,rows){
 const old=readers[name],need=places(rows);
 const same=old&&need<=old.places&&old.rows.slice(0,rows.length).every((r,i)=>r.every((v,k)=>k>4||v===rows[i][k]));
 const memo=same?old:readers[name]={places:need,rows:[],states:[],enot:new Lesson1.Enot()};
 const unit=10**memo.places,line=x=>x&&{price:x.price/unit,k:x.k,bodies:x.bodies};
 for(let i=memo.rows.length;i<rows.length;i++){
  memo.enot.add([rows[i][0],...rows[i].slice(1,5).map(v=>Math.round(v*unit))]);memo.rows.push(rows[i]);
  const c=memo.enot.main;
  memo.states.push({...memo.enot.say(),lead:line(c.lead),guard:line(c.guard),n:c.log.length,f:c.fakes.length,move:c.move(),moved:memo.enot.moved(),pull:pullback(c),beyond:c.beyond()===null?null:c.beyond()/unit,up:c.side>0});
 }
 return memo;
}
function lesson(rows){
 const memo=reader('main',rows),unit=10**memo.places;
 const now=unsure(memo.states[rows.length-1],shown.short),all=memo.enot.main.log.slice(0,now.n),log=Lesson1.standing(all),gone=new Set(all.filter(e=>!log.includes(e)).map(e=>e.k)),path=[];
 for(const e of log){const p=e.base||e;if(p.k!=null&&path.at(-1)?.k!==p.k)path.push({k:p.k,price:p.price/unit})}
 return {...now,path,fakes:memo.enot.main.fakes.slice(0,now.f).filter(x=>x.name==='BOS'||!gone.has(x.from)).map(x=>({...x,line:x.line/unit})),
  events:log.filter(e=>e.line!=null).map(e=>{const bos=e.kind==='слом',up=(bos?-1:1)*e.side>0;return {name:bos?'BOS':'CONF',hit:e.hit,from:e.from,to:e.at,price:e.line/unit,up,color:bos?picture.BOS:up?picture.UP:picture.DOWN}}),
  marks:log.filter(Lesson1.role).map(e=>{const tag=Lesson1.role(e);return {low:tag[1]==='L',i:e.k,p:e.price/unit,tag,confirm:e.at,prev:null}}).sort((a,b)=>a.i-b.i)};
}
// Пары на экране нет: прежний вывод, метки и счётчик под новым названием не оставляем.
function blank(){
 shown=null;current=[];chosen=-1;
 for(const id of ['Price','Say','Wait','Count'])el(id).textContent='';
 el('Note').textContent='Свечей пока нет.';el('Ladder').hidden=el('LadderNote').hidden=true;
 for(const k of ['price','say','ladder','marks','events','fakes','swings','symbol','tf','source','closed','last','open'])root.dataset[k]='';
 tell();
}
// Текущий откат от последней вершины или минимума, доля хода.
function pullback(c){
 if(!c.tip||c.tip.k>=c.bars.length-1)return null;
 const far=c.pulled();
 return Math.max(0,(c.side*c.tip.price-far)/Math.abs(c.tip.price-c.base.price));
}
// Направление на пяти периодах, 02.2, №970–975, 984–1022 и 1952–1957 (день и неделя прежде всего): каждый считается сам по своим закрытым свечам до одного момента.
// Слом на младшем старший не меняет. Чужие периоды берутся с биржи, когда у них закрылась новая свеча.
const LADDER=['1w','1d','4h','1h','15m'];
let extra={symbol:'',rows:{},note:{},short:{},busy:null,wait:0};
function ladder(rows){
 const T=Market.next(rows.at(-1)[0],shown.tf);
 return LADDER.map(tf=>{
  const all=tf===shown.tf?rows:shown.source==='archive'?archive[tf]:extra.symbol===shown.symbol?extra.rows[tf]:null;
  const part=all?.filter(r=>Market.next(r[0],tf)<=T);
  // Свечи этого периода не доходят до нужного момента: направление было бы старым.
  if(!part?.length||T-Market.next(part.at(-1)[0],tf)>=Market.next(0,tf))return {tf,say:null};
  const memo=reader(tf,part);return {tf,say:unsure(memo.states[part.length-1],tf===shown.tf?shown.short:shown.source==='live'&&extra.short[tf]),note:tf===shown.tf?shown.note:shown.source==='live'?extra.note[tf]:''};
 });
}
async function others(){
 if(!live||end!==null||!view.layer||view.rule!=='lesson'||extra.busy||shown?.source!=='live')return;
 const symbol=shown.symbol,now=Date.now()+shift;
 if(extra.symbol!==symbol)extra={symbol,rows:{},note:{},short:{},busy:null,wait:0};
 const mine=extra,need=LADDER.filter(tf=>tf!==shown.tf&&(!mine.rows[tf]||now>=Market.next(Market.next(mine.rows[tf].at(-1)[0],tf),tf)+1500));
 if(!need.length||now<mine.wait)return;
 mine.busy=new AbortController();const {signal}=mine.busy;
 try{
  for(const tf of need){
   const have=mine.rows[tf];let all=null;
   if(have)all=Market.merge(have,Market.parse(await get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&limit='+TAIL,signal),tf,Date.now()+shift).closed,tf);
   if(!all){const h=await history(symbol,tf,signal,have?.[0][0]);all=h.rows;mine.note[tf]=h.note;mine.short[tf]=h.short}
   if(all.length)mine.rows[tf]=all;else mine.wait=Date.now()+shift+60000;   // первая свеча ещё не закрылась
  }
 }catch{if(!signal.aborted)mine.wait=Date.now()+shift+60000}
 finally{mine.busy=null;if(extra===mine&&shown?.symbol===symbol)mark()}
}
// Три свечи события: тело каждой к среднему телу 20 свечей до первой. Порога «слабая» лектор не дал, поэтому его здесь нет.
function strength(rows,e){
 const side=e.up?1:-1,hit=e.hit;if(!hit||hit[0]<20)return null;
 const body=k=>Math.abs(rows[k][4]-rows[k][1]);let usual=0;for(let k=hit[0]-20;k<hit[0];k++)usual+=body(k)/20;
 return usual?{size:hit.map(k=>body(k)/usual),back:side*(rows[hit[2]][4]-e.price)<=0}:null;
}
function facts(s,rows){
 const pct=v=>Math.round(v*100)+'%',m=s.move,e=s.events.at(-1),out=[],sure=s.moved?'':' (по основному расчёту, есть спорное место)';
 const line=(name,x)=>name+' '+(x?money(x.price,digits)+(x.bodies?' (уже '+x.bodies+' из 3 свечей за этой линией)':''):'пока нет');
 if(e)out.push('Последнее: '+e.name+(e.up?' вверх':' вниз')+' '+stamp(rows[e.to][0])+', линия '+money(e.price,digits));
 if(e){const q=strength(rows,e);if(q)out.push('Три тела этого события: '+q.size.map(v=>money(v,2)).join(' · ')+' от обычного, третья свеча закрылась '+(q.back?'обратно, по старую сторону линии':'за линией')+'. Это событие структуры, а не разрешение на вход')}
 out.push(line('BOS?',s.guard)+' · '+line('CONF?',s.lead));
 if(s.beyond!=null)out.push('Цена уже была '+(s.up?'выше последней HH: ':'ниже последней LL: ')+money(s.beyond,digits)+'. Точка перейдёт туда, если раньше CONF или BOS пройдут три встречные свечи, каждая дальше прежней');
 if(m.edges)out.push('Движение: боковик между линиями'+sure);
 else if(m.type)out.push('Движение: последний откат '+pct(m.part/100)+' · '+(m.type==='импульсное'?'импульсный тренд':m.type==='классическое'?'классический тренд':m.type==='без названия'?'между импульсным и классическим, лектор названия не дал':'глубже 75%, лектор названия не дал')+sure);
 if(s.pull!=null)out.push('После последней точки цена откатывалась самое большее на '+pct(s.pull)+' хода');
 if(shown.note)out.push(shown.note+(shown.source==='live'&&end!==null&&rows.length<FULL*PAGES/2&&!/вся история/.test(shown.note)?'. До этой свечи посчитано только '+rows.length+', с более ранними ответ может быть другим':''));
 return out.join('\n');
}
function saying(s){
 const word=d=>d>0?'рост':'снижение';
 if(s.direction)return (s.direction>0?'▲ Рост':'▼ Снижение');
 const more=s.doubt.filter(x=>!s.why.includes(x));
 return 'Жду · '+s.why+(more.length?'. Спорное место: '+more.join('; '):'')+(!s.doubt.length||!s.plain?'':s.agree?'. Направление при любом прочтении '+word(s.plain)+', не определено только место линии':'. Сданный счёт говорит «'+word(s.plain)+'», другой иначе');
}
const visible=()=>end===null?shown.rows:shown.rows.slice(0,end);
const watchers=[];
const tell=()=>{const v=shown&&{symbol:shown.symbol,tf:shown.tf,source:shown.source,rows:visible(),live:shown.source==='live'&&end===null,trades:view.trades};for(const f of watchers)f(v)};
function feedText(state,text){el('Feed').dataset.state=state;el('Feed').textContent=text}
function price(){
 const open=end===null&&live?shown?.open:null;
 el('Price').textContent=open?money(open[4],digits):'';
 el('Price').className=open?(open[4]>=open[1]?'yes':'no'):'';
 root.dataset.price=open?open[4]:'';
}
function draw(fresh=false){
 if(!shown)return;
 const rows=visible(),open=end===null?shown.open:null,bars=open?rows.concat([open]):rows;
 const scale=chart.timeScale(),range=scale.getVisibleLogicalRange(),behind=!fresh&&scale.scrollPosition()<0;
 // Знаки после запятой только по видимым свечам, но по всем: у старой точки их может быть больше, чем у последних.
 digits=Math.min(10,places(bars));
 candles.applyOptions({priceFormat:{type:'price',precision:digits,minMove:10**-digits}});
 // Метки и линии прошлого момента длиннее нового ряда: библиотека падает, поэтому снимаем их до свечей. mark() поставит свои.
 labels.setMarkers([]);picture.set(null);link.setData([]);guard.setData([]);lead.setData([]);
 candles.setData(bars.map(([t,open,high,low,close],i)=>({time:t/1000,open,high,low,close,
  // Незакрытая свеча бледнее: в разметке она не участвует.
  ...(i===rows.length?{color:close>=open?'#38ceb270':'#f3788070'}:{})})));
 volume.setData(bars.map(r=>({time:r[0]/1000,value:r[5],color:r[4]>=r[1]?'#38ceb255':'#f3788055'})));
 if(fresh){chart.priceScale('right').applyOptions({autoScale:true});scale.resetTimeScale()}
 else if(behind&&range)scale.setVisibleLogicalRange(range);
 el('Empty').hidden=true;
 el('Name').textContent=shown.symbol.slice(0,-4)+' / USDT · '+frames[shown.tf];
 el('Range').min=Math.min(5,shown.rows.length);el('Range').max=shown.rows.length;el('Range').value=rows.length;
 el('Count').textContent=stamp(rows.at(-1)[0])+' · '+rows.length+' из '+shown.rows.length;
 el('Tv').href='https://www.tradingview.com/chart/?symbol=BINANCE%3A'+encodeURIComponent(shown.symbol)+'.P&interval='+{'1m':'1','3m':'3','5m':'5','15m':'15','1h':'60','4h':'240','1d':'1D','1w':'1W','1M':'1M'}[shown.tf];
 price();mark();
 Object.assign(root.dataset,{symbol:shown.symbol,tf:shown.tf,source:shown.source,closed:rows.length,last:rows.at(-1)[0],open:open?open[0]:''});
}
function mark(){
 if(!shown)return;
 const rows=visible(),on=view.layer,wanted=low=>view.mode==='all'||low===(view.mode==='low');
 el('Layer').setAttribute('aria-pressed',String(on));
 for(const id of ['Rule','Swings','Mode','Width','Back','Forward'])el(id).disabled=!on;
 const taught=view.rule==='lesson',s=on&&taught?lesson(rows):null;
 el('WidthBox').hidden=taught;el('Swings').hidden=!taught;el('Swings').setAttribute('aria-pressed',String(view.swings));el('Say').textContent=s?saying(s):'';root.dataset.say=s?String(s.direction):'';
 for(const [series,x] of [[guard,s?.guard],[lead,s?.lead]])series.setData(!x?[]:[...new Set([x.k,rows.length-1])].map(i=>({time:rows[i][0]/1000,value:x.price})));
 const keep=current[chosen];
 current=on?(s?s.marks:Market.marks(rows,view.width)).filter(m=>wanted(m.low)):[];
 chosen=keep?current.findIndex(m=>rows[m.i][0]===keep.t&&m.low===keep.low):-1;
 for(const m of current)m.t=rows[m.i][0];
 const wait=on&&!taught?[true,false].filter(wanted).map(low=>Market.waiting(rows,view.width,low)).filter(Boolean):[];
 const q=current[chosen],put=(i,low,color,text,extra)=>({time:rows[i][0]/1000,position:low?'belowBar':'aboveBar',color,shape:'circle',size:.5,text,...extra});
 const list=s?[]:current.map((m,k)=>put(m.i,m.low,k===chosen?'#ffffff':colors[m.tag]||'#e7c679',m.tag));
 for(const w of wait)list.push(put(w.i,w.low,'#ffc36c','?'));

 // Структуру рисует marks.js: подписи сами ищут свободное место.
 const sw=s&&view.swings?Lesson1.swings(rows).filter(x=>wanted(!x.high)):[];
 picture.set(s&&{rows,points:current.map(m=>({...m,color:m.tag==='HH'||m.tag==='HL'?picture.UP:picture.DOWN})),lines:s.events,fakes:s.fakes,path:s.path,swings:sw,chosen:q});
 const steps=s?ladder(rows):[],show1=x=>!x.say?'нет данных':x.say.direction>0?'▲ рост':x.say.direction<0?'▼ снижение':'жду';
 el('Ladder').replaceChildren(...steps.map(x=>{const b=document.createElement('span');b.textContent=({'1w':'Неделя','1d':'День','4h':'4 ч','1h':'1 ч','15m':'15 м'})[x.tf]+': '+show1(x);b.title=[x.say?.why,x.note].filter(Boolean).join('. ');if(x.tf===shown.tf)b.className='now';return b}));
 el('Ladder').hidden=el('LadderNote').hidden=!s;
 root.dataset.ladder=steps.map(x=>x.tf+':'+(x.say?x.say.direction:'?')).join(' ');
 if(s)others();
 root.dataset.events=(s?.events||[]).map(e=>e.name+':'+rows[e.from][0]+':'+rows[e.to][0]).join(' ');
 root.dataset.fakes=(s?.fakes||[]).map(f=>f.name+':'+rows[f.k][0]).join(' ');
 root.dataset.swings=sw.map(x=>(x.high?'H':'L')+':'+rows[x.k][0]).join(' ');
 if(q&&!s)list.push(put(q.confirm,!q.low,'#8db6ff','✓',{shape:'square'}));
 labels.setMarkers(list.sort((a,b)=>a.time-b.time));
 link.setData(q?.prev?[q.prev,q].map(m=>({time:rows[m.i][0]/1000,value:m.p})):[]);
 el('Wait').textContent=s?facts(s,rows):wait.map(w=>'? '+(w.low?'Минимум ':'Максимум ')+money(w.p,digits)+' · справа закрыто '+w.have+' из '+w.need).join('\n');
 el('Note').textContent=!on?'Включи разметку, и Енот отметит минимумы и максимумы.':!current.length?'На этом участке подтверждённых точек нет.':
  !q?'Меток на графике '+current.length+(s?'. Нажми на любую, чтобы увидеть цену и когда она подтверждена.':'. Нажми на любую, чтобы увидеть, с чем Енот её сравнил.'):
  q.tag+' · '+(s?roles:names)[q.tag]+' · '+(q.prev?money(q.prev.p,digits)+' ('+stamp(rows[q.prev.i][0])+') → ':'')+money(q.p,digits)+' ('+stamp(q.t)+') · подтверждено ✓ закрытием в '+stamp(Market.next(rows[q.confirm][0],shown.tf));
 root.dataset.marks=current.map(m=>m.tag+':'+m.t).join(' ');
 tell();
}
function show(symbol,tf,rows,open,source,{note='',short=false}={}){
 const same=shown&&shown.symbol===symbol&&shown.tf===tf&&shown.source===source;
 if(!same){chosen=-1;current=[]}
 shown={symbol,tf,rows,open,source,note,short,trades:0};
 draw(!same);
}
function controls(){
 for(const b of el('Periods').children)b.setAttribute('aria-pressed',String(b.dataset.tf===view.tf));
 el('Live').setAttribute('aria-pressed',String(live&&end===null));
 el('Archive').setAttribute('aria-pressed',String(!live));
 if(document.activeElement!==el('Symbol'))el('Symbol').value=view.symbol.slice(0,-4);
}
function halt(){clearTimeout(timer);timer=0;job?.abort();job=null}
// Длинную загрузку соседних периодов бросаем, когда она больше не нужна: другая монета, повтор, архив, скрытая вкладка.
const leave=()=>extra.busy?.abort();

async function poll(){
 halt();
 if(!live||end!==null||document.hidden)return;
 const ctrl=job=new AbortController(),{symbol,tf}=view,signal=ctrl.signal;
 const base=shown?.symbol===symbol&&shown.tf===tf&&shown.source==='live'?shown:null;
 const read=n=>get('klines?symbol='+encodeURIComponent(symbol)+'&interval='+tf+'&limit='+n,signal);
 try{
  const few=rows=>{if(rows.length<5)throw Object.assign(Error('У этой пары слишком мало закрытых свечей. Выбери интервал меньше.'),{fatal:true})};
  let known=base,rows=null,data,serverTime;
  // Сначала история, потом свежий хвост. Не сошлись: историю берём заново, но не короче прежней.
  for(let n=0;!rows;n++){
   if(n===2)throw Error('Свечи Binance не сходятся.');
   if(!known||n){known=await history(symbol,tf,signal,base?.rows[0][0]);if(job!==ctrl)return;few(known.rows)}
   const started=performance.now(),got=await Promise.all([get('time',signal),read(TAIL)]);
   if(job!==ctrl)return;
   serverTime=got[0].serverTime;checked(serverTime,Date.now());
   data=Market.parse(got[1],tf,serverTime);rows=Market.merge(known.rows,data.closed,tf);
   if(performance.now()-started>10000)throw Error('Ответ шёл слишком долго.');
  }
  // Та же свеча с меньшим числом сделок — ответ с отставшего сервера.
  if(base?.open&&data.open?.[0]===base.open[0]&&data.trades<base.trades)data={open:base.open,trades:base.trades};
  shift=serverTime-Date.now();failures=0;
  show(symbol,tf,rows,data.open,'live',known);shown.trades=data.trades;
  feedText('live','● Живой рынок · Binance Futures · обновлено в '+clock(serverTime));
  timer=setTimeout(poll,POLL);
 }catch(e){
  if(job!==ctrl)return;
  lost(e,symbol,tf);
 }finally{if(job===ctrl)job=null}
}
function lost(e,symbol,tf){
 const here=shown?.symbol===symbol&&shown.tf===tf&&shown.source==='live';
 if(here&&shown.open){shown.open=null;draw()}
 price();
 if(!here)blank();
 const why=e.http===400?'Binance не знает пару '+symbol+'.':e.http===451||e.http===403?'Binance закрыл доступ из этой сети.':
  e instanceof TypeError||e.name==='AbortError'?'Нет связи с Binance. Проверь интернет и доступ к fapi.binance.com.':e.message;
 const stop=e.fatal||e.http===400,wait=Math.min(60,5*2**failures++);
 const text=why+(stop?' Обновление остановлено.':' Повтор через '+wait+' с.');
 feedText('lost','○ '+text+(here?' На экране закрытые свечи до '+stamp(Market.next(shown.rows.at(-1)[0],tf))+'.':''));
 if(!here){el('Empty').hidden=false;el('Empty').textContent=text;el('Name').textContent=symbol.slice(0,-4)+' / USDT · '+frames[tf]}
 if(!stop)timer=setTimeout(poll,wait*1000);
}
function open(symbol,tf){
 const same=symbol===view.symbol&&tf===view.tf;
 if(symbol!==view.symbol||!live)leave();
 view.symbol=symbol;view.tf=tf;save();end=null;failures=0;
 if(symbol!=='BTCUSDT')live=true;
 if(!live){halt();past()}
 else{
  // Чужие свечи под новым названием не оставляем.
  if(!same||shown?.source!=='live'){blank();el('Empty').hidden=false;el('Empty').textContent='Загружаю '+symbol.slice(0,-4)+' · '+frames[tf]+'…'}
  el('Name').textContent=symbol.slice(0,-4)+' / USDT · '+frames[tf];
  feedText('wait','Загружаю свечи Binance…');poll();
 }
 controls();
}
function past(){
 show('BTCUSDT',view.tf,archive[view.tf],null,'archive',{note:'Учебный архив, счёт с его первой свечи'});
 feedText('past','Учебный архив Binance · до '+stamp(Market.next(shown.rows.at(-1)[0],view.tf))+' · рынок выключен');
}
function replay(n){
 if(!shown)return;
 halt();leave();
 const top=shown.rows.length;
 end=Math.min(top,Math.max(Math.min(5,top),n));
 // Правее выбранной свечи ничего не рисуем и не считаем.
 draw();chart.timeScale().scrollToPosition(6,false);
 feedText('past','Повтор истории · всё, что правее, скрыто · '+(shown.source==='live'?'рынок на паузе':'архив'));
 controls();
}
function step(d){
 if(!current.length)return;
 chosen=chosen<0?(d<0?current.length-1:0):Math.min(current.length-1,Math.max(0,chosen+d));
 mark();
 const scale=chart.timeScale(),r=scale.getVisibleLogicalRange(),i=current[chosen].i;
 if(r&&(i<r.from+2||i>r.to-2)){const half=(r.to-r.from)/2;scale.setVisibleLogicalRange({from:i-half,to:i+half})}
}

for(const [id,label] of Object.entries(frames)){
 const b=document.createElement('button');b.type='button';b.textContent=label;b.dataset.tf=id;b.onclick=()=>open(view.symbol,id);el('Periods').append(b);
}
el('Pick').onsubmit=e=>{
 e.preventDefault();const s=Market.ticker(el('Symbol').value);
 el('Symbol').blur();
 if(s)open(s,view.tf);else feedText('lost','Проверь тикер. Например BTC или SOL.');
};
el('Symbol').onfocus=()=>{
 el('Pins').replaceChildren(...new Set(['BTC','ETH','SOL',...[...pins].map(s=>s.slice(0,-4))]).values().map(s=>new Option(s)));
 el('Symbol').select();
};
el('Live').onclick=()=>{live=true;open(view.symbol,view.tf)};
el('Archive').onclick=()=>{live=false;open('BTCUSDT',view.tf)};
el('Layer').onclick=()=>{view.layer=!view.layer;chosen=-1;save();mark()};
function trades(on){view.trades=on;el('Trades').setAttribute('aria-pressed',String(on));save();tell()}
el('Trades').onclick=()=>trades(!view.trades);el('Trades').setAttribute('aria-pressed',String(view.trades));
el('Swings').onclick=()=>{view.swings=!view.swings;save();mark()};
el('Mode').value=view.mode;el('Width').value=view.width;el('Rule').value=view.rule;
el('Rule').onchange=()=>{view.rule=el('Rule').value;chosen=-1;save();mark()};
el('Mode').onchange=()=>{view.mode=el('Mode').value;save();mark()};
el('Width').onchange=()=>{view.width=Number(el('Width').value);chosen=-1;save();mark()};
el('Back').onclick=()=>step(-1);el('Forward').onclick=()=>step(1);
el('Range').oninput=e=>replay(Number(e.target.value));
el('Prev').onclick=()=>replay((end??shown?.rows.length)-1);el('Next').onclick=()=>replay((end??shown?.rows.length)+1);
chart.subscribeCrosshairMove(e=>{
 const b=e.seriesData?.get(candles),v=e.seriesData?.get(volume);
 el('Hover').textContent=b?stamp(b.time*1000)+'   О '+money(b.open,digits)+'  В '+money(b.high,digits)+'  Н '+money(b.low,digits)+'  З '+money(b.close,digits)+(v?'  Оборот '+turnover(v.value):''):'';
});
chart.subscribeClick(e=>{
 if(!e.point||!current.length)return;
 const rows=visible(),x=t=>chart.timeScale().timeToCoordinate(t/1000);
 let best=-1,near=16;
 current.forEach((m,k)=>{
  const px=x(m.t);if(px===null)return;
  // Лой и хай на одной свече различаем по тому, куда нажали.
  const mid=candles.priceToCoordinate((rows[m.i][2]+rows[m.i][3])/2),side=(e.point.y>mid)===m.low?0:3;
  const d=Math.abs(px-e.point.x)+side;if(d<near){near=d;best=k}
 });
 if(best!==chosen){chosen=best;mark()}
});
// Монета из радара открывается здесь. С Ctrl или средней кнопкой ссылка работает как раньше.
document.addEventListener('click',e=>{
 const a=e.target.closest?.('a[href^="https://digash.live/app/coins-view/BINANCE_FUTURES/"]');
 if(!a||e.ctrlKey||e.metaKey||e.shiftKey||e.button)return;
 const s=Market.ticker(decodeURIComponent(a.href.split('/').pop()));
 if(!s)return;
 e.preventDefault();live=true;screen('chart');open(s,'1m');
});
document.addEventListener('visibilitychange',()=>{
 if(!live||end!==null)return;
 if(!document.hidden)return void poll();
 halt();leave();if(shown?.open){shown.open=null;draw()}
 feedText('wait','Вкладка была скрыта. Обновляю…');
});
addEventListener('online',()=>{if(live&&end===null&&!job)poll()});
setInterval(()=>{
 const o=end===null&&shown?.open;
 const s=o?Math.max(0,Math.ceil((Market.next(o[0],shown.tf)-Date.now()-shift)/1000)):0;
 el('Left').textContent=o?'до закрытия '+(s>=86400?Math.floor(s/86400)+' д ':'')+(s>=3600?String(Math.floor(s%86400/3600)).padStart(2,'0')+':':'')+String(Math.floor(s%3600/60)).padStart(2,'0')+':'+String(s%60).padStart(2,'0'):'';
},500);
// Для пробной сделки: свечи на экране, рисование и общий формат чисел.
window.EnotChart={picture:()=>picture.last(),candles,fresh,trades,clock,stamp:t=>{const p=parts(t);return p.day+'.'+p.month+' '+p.hour+':'+p.minute},money,
 onDraw(f){watchers.push(f);tell()},open(symbol,tf){live=true;screen('chart');open(symbol,tf)}};
screen('chart');open(view.symbol,view.tf);
})();
