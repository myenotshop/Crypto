'use strict';
const panel=typeof enotHost==='undefined'?null:enotHost;
const scope=panel?.shadowRoot||document;
const $=id=>scope.getElementById(id), R=Radar;
const fields={q:['1 мин · USDT',25000,1,1e10,1],m:['1 мин · ×',3,1,1000,.1],
 q5:['5 мин · USDT',100000,1,1e11,1],m5:['5 мин · ×',2,1,1000,.1],
 f:['|BTC 15 мин| <',.50,.01,1,.01],h:['|BTC 1 ч| <',.35,.01,1,.01],sp:['Спред ≤ %',.05,.001,2,.001]};
const names={wake:'Просыпается',active:'Активна',fade:'Всплеск стих',rest:'Без всплеска'};
const waves={first:'Первый',repeat:'Повтор',ongoing:'Продолжение',build:'Ранний рост',unknown:'Нет базы'};
const waveLabel=x=>x.wave?(waves[x.wave]+(x.wave==='build'?'':' · '+names[x.phase])):names[x.phase];
// Resolve the offset for the event, not for the current browser clock.
// Epoch milliseconds remain the only basis for ordering and elapsed time.
const kyivClock=new Intl.DateTimeFormat('en-GB',{
 timeZone:'Europe/Kyiv',year:'numeric',month:'2-digit',day:'2-digit',
 hourCycle:'h23',hour:'2-digit',minute:'2-digit',second:'2-digit',timeZoneName:'longOffset'
});
function kyivLabel(t,dated,precise=false){
 const parts={};
 for(const {type,value} of kyivClock.formatToParts(t))parts[type]=value;
 const date=dated?parts.day+'.'+parts.month+'.'+parts.year+' ':'';
 const ms=Math.trunc(t)%1000;
 const fraction=precise&&ms?','+String(ms).padStart(3,'0'):'';
 return date+parts.hour+':'+parts.minute+':'+parts.second+fraction+' '+parts.timeZoneName.replace(/^GMT/,'UTC');
}
const time=t=>kyivLabel(t,false);
const kyivStamp=t=>kyivLabel(t,true);
const kyivExact=t=>kyivLabel(t,true,true);
function elapsedLabel(ms){
 return (ms>=60000?Math.floor(ms/60000)+' мин ':'')+String(ms%60000/1000).replace('.',',')+' с';
}
const fmt=(x,d=2)=>x==null?'—':x.toFixed(d).replace('.',',');
function spreadLabel(value,limit=.05){
 if(value===null)return '—';
 const printed=fmt(value,3);
 const near=value!==limit&&printed===fmt(limit,3);
 return (near?(value>limit?'выше ':'ниже '):'')+printed+'%';
}
const turnover=x=>x>=1e6?fmt(x/1e6,2)+' млн':x>=1e3?fmt(x/1e3,1)+' тыс.':fmt(x,0);
const set=(id,value)=>$(id).textContent=value;
let snap=null, running=false, ctrl=null, timer, offset=0, lastStart=0, cooldown=0, data=[], busy=false;
const storeKey='enot-radar-watch-v1';
const valid=s=>typeof s==='string'&&/^[\p{L}0-9_]+USDT$/u.test(s)&&s!=='BTCUSDT';
let pins=new Set(['STRKUSDT']);
try{
 const saved=JSON.parse(localStorage.getItem(storeKey));
 if(Array.isArray(saved))pins=new Set(saved.filter(valid));
}catch{}
function persist(){
 try{localStorage.setItem(storeKey,JSON.stringify([...pins]));set('watchmsg','Список сохранён в этом браузере. Здесь видны все фазы.')}
 catch{set('watchmsg','Список сохранится только до закрытия страницы.')}
 draw();watch();
}
const marks=new Map(), price=v=>Number(v.toPrecision(11)).toString().replace('.',',');
function currentKey(){
 const x=$('ticker').value.trim().toUpperCase().replace(/\.P$/,'').replace('/','');
 return x.endsWith('USDT')?x:x+'USDT';
}
$('measure').onsubmit=e=>{
 e.preventDefault();const key=currentKey(),val=id=>Number($(id).value.trim().replace(',','.'));
 const a=val('start'),b=val('end'),m=R.impulse(a,b);
 if(!valid(key)||!m||snap&&!snap.universe.includes(key))return set('hint','Проверь тикер и две разные положительные цены.');
 marks.set(key,[a,b]);pins.add(key);persist();
 set('hint',key+' · 50% уровня импульса = '+price(m.mid)+' · замер сохраняется до закрытия страницы.');
};
$('clear').onclick=()=>{const id=currentKey();marks.delete(id);watch();set('hint','Замер убран. Для нового замера введи две цены.');};
function measured(symbol,x){
 const pair=marks.get(symbol);
 if(!pair)return '';
 const [a,b]=pair,m=R.impulse(a,b,x?.close);
 return '<small>'+price(a)+' → '+price(b)+'</small><div class="blue">50% · '+price(m.mid)+'</div>'+
 (m.depth===null?'':'<small>'+(m.depth<0?'Новый экстремум':m.depth>100?'За стартом импульса':'Откат '+fmt(m.depth,1)+'%')+'</small>');
}
function incomplete(x){
 return x.quiet||x.thin||![x.fast,x.hour,x.lag].every(Number.isFinite);
}
function btcReason(x,p){
 if(x.quiet)return 'BTC тихий';
 if(x.thin)return 'Редкие тики монеты';
 if(incomplete(x))return 'BTC · оценка недоступна';
 if(Math.abs(x.lag)>=.45)return 'Лаг 1 мин · '+fmt(x.lag);
 if(x.weak)return 'Слабая связь с BTC';
 const signs=[];
 if(Math.abs(x.fast)>=p.f)signs.push(Math.sign(x.fast));
 if(Math.abs(x.hour)>=p.h)signs.push(Math.sign(x.hour));
 if(signs.length===2&&signs[0]!==signs[1])return 'BTC · разные знаки';
 return signs[0]<0?'Обратная связь с BTC':'Прямая связь с BTC';
}
function btcNote(x,p){
 const warning=x.weakSensitive?'<br>Отбор зависит от последней минуты<br>Без неё · '+btcReason(x.withoutLast,p):'';
 return '<small class="btcNote'+(warning?' wake':'')+'">'+btcReason(x,p)+warning+'</small>';
}
// A manual shortcut only. No vendor script, account data or history is transmitted on load.
function tvTarget(symbol){
 if(!valid(symbol)||!/^[A-Z0-9]{1,32}USDT$/.test(symbol))return '';
 const minutes=$('tvPeriod').value;
 if(!['1','5','15','60','240'].includes(minutes))return '';
 const label='TradingView · Binance '+symbol+'.P · '+minutes+' мин · текущий рынок';
 return {label,href:'https://www.tradingview.com/chart/?symbol=BINANCE%3A'+symbol+'.P&interval='+minutes};
}
function tvChartLink(symbol){
 const t=tvTarget(symbol);
 return t?' <a data-tv="'+symbol+'" target="_blank" rel="noopener noreferrer" title="'+t.label+'" aria-label="'+t.label+'" href="'+t.href.replace('&','&amp;')+'">TV ↗</a>':'';
}
function refreshTV(){
 for(const a of scope.querySelectorAll('a[data-tv]')){
   const t=tvTarget(a.dataset.tv);
   if(!t){a.removeAttribute('href');a.hidden=true;continue}
   a.href=t.href;a.title=t.label;a.setAttribute('aria-label',t.label);a.hidden=false;
 }
}
function watch(){
 $('watch').innerHTML=[...pins].map(symbol=>{
   const x=data.find(a=>a.symbol===symbol);
   const label=!snap?'Ждёт сканирования':!snap.universe.includes(symbol)?'Нет пары в списке Binance':'Нет свежего ряда свечей';
   return '<div class="pin"><div class="line"><a target="_blank" rel="noopener noreferrer" href="https://digash.live/app/coins-view/BINANCE_FUTURES/'+encodeURIComponent(symbol)+'">'+symbol.slice(0,-4)+' ↗</a>'+tvChartLink(symbol)+'<button class="icon" aria-label="Убрать '+symbol+'" data-pin="'+symbol+'">×</button></div>'+
    measured(symbol,x)+(x?'<small>Закрытие М1 · '+price(x.close)+'</small><div class="'+x.phase+'">'+waveLabel(x)+' · '+(x.delta>0?'+':'')+fmt(x.delta)+'% за 5м</div><small>1м '+turnover(x.q)+' · '+fmt(x.r1,1)+'×</small><small>5м '+turnover(x.q5)+' · '+fmt(x.r5,1)+'×</small><small>BTC 15м / 1ч / лаг · '+fmt(x.fast)+' / '+fmt(x.hour)+' / '+fmt(x.lag)+'</small>'+btcNote(x,x.thresholds)+'<small>Спред '+spreadLabel(x.spread,x.tableSpreadLimit)+'</small>':'<small>'+label+'</small>')+'</div>';
 }).join('');
}
$('edit').onsubmit=e=>{
 e.preventDefault();
 const words=$('add').value.toUpperCase().split(/[\s,;]+/).filter(Boolean);
 let rejected=0;
 for(const raw of words){
  const s=raw.replace(/\.P$/,'').replace('/','');
  const key=s.endsWith('USDT')?s:s+'USDT';
  if(valid(key)&&(!snap||snap.universe.includes(key)))pins.add(key);else rejected++;
 }
 $('add').value='';persist();
 if(rejected)set('watchmsg','Пропущено '+rejected+' · проверь тикеры. BTC служит ориентиром.');
};
const focusM1=typeof installFocus==='function'?installFocus():null;
function togglePin(e){
 if(e.target.dataset.focus)return focusM1?.select(e.target.dataset.focus);
 const k=e.target.dataset.pin;
 if(!valid(k))return;
 if(pins.has(k))pins.delete(k);else pins.add(k);
 persist();
}
$('watch').onclick=togglePin;$('rows').onclick=togglePin;
function init(){
 $('tvPeriod').onchange=refreshTV;
 $('settings').innerHTML=Object.entries(fields).map(([id,[label,value,min,max,step]])=>
  '<label>'+label+'<input type="number" id="'+id+'" value="'+value+'" min="'+min+'" max="'+max+'" step="'+step+'"></label>').join('');
 for(const id of [...Object.keys(fields),'mode','sort','weak','liquid','find'])$(id).oninput=draw;
 draw();watch();
}
function bars(a){
 const top=Math.max(1,...a);
 return '<svg width="100" height="30" viewBox="0 0 100 30" aria-label="Оборот по минутам">'+a.map((v,i)=>{
 const h=30*v/top;
 return '<rect x="'+(5*i)+'" y="'+(30-h)+'" width="3.6" height="'+h+'" fill="'+(i<15?'#556780':'#65dec2')+'"/>';
 }).join('')+'</svg>';
}
function draw(capture=false){
 if(!snap)return;
 const p={};
 for(const id of Object.keys(fields)){
   if(!$(id).value || !$(id).checkValidity()){
     data=[];watch();set('empty','Проверь значение «'+fields[id][0]+'».');$('empty').hidden=false;$('rows').innerHTML='';$('save').disabled=true;
     for(const n of ['nw','na','ng','first','repeat','ongoing','build'])set(n,'—');return;
   }
   p[id]=+$(id).value;
 }
 const {res,btc,books,now,T,total,attempts}=snap;
 data=res.map(([symbol,a])=>{
  const spread=R.quote(books.get(symbol),now);
  const m=R.analyze(a,btc,p);
  return {...m,...R.movement(a),thresholds:p,tableSpreadLimit:p.sp,paperRule:Paper.selectionRule,symbol,spread,ok:spread!==null&&spread<=p.sp,live:['wake','active'].includes(m.phase)};
 });
 if(capture===true)historyUI.record(snap,data,p,!!$('weak').checked,!!$('liquid').checked);
 watch();
 const n=fn=>data.filter(fn).length;
 set('total',data.length+' / '+total);set('nw',n(x=>x.phase==='wake'));set('na',n(x=>x.phase==='active'));
 set('ng',n(x=>x.live&&x.weak&&x.ok));
 set('note','Без подходящих свечей или с ошибкой '+(attempts-data.length)+' · вне прохода '+(total-attempts)+
  ' · без свежей котировки '+n(x=>x.spread===null)+' · спред на '+time(now)+(data[0]?.quiet?' · BTC слишком тихий для оценки':''));
 const mode=$('mode').value, q=$('find').value.trim().toUpperCase();
 const pool=data.filter(x=>(!$('weak').checked||x.weak)&&
  (!$('liquid').checked||x.ok)&&x.symbol.includes(q));
 for(const k of ['first','repeat','ongoing','build']){
  set(k,pool.filter(x=>x.wave===k).length);
  $('go-'+k).classList.toggle('selected',mode===k);
 }
 const motion=['moving','up','down','swing'].includes(mode);
 const list=pool.filter(x=>motion ? x.moving&&(mode==='moving'||x.regime===mode)
   : mode==='all'||(mode==='now'?x.live:x.phase===mode||x.wave===mode));
 const score=x=>$('sort').value==='swingScore'?x.score:$('sort').value==='move'?Math.abs(x.delta):$('sort').value==='cash'?x.q5:Math.max(x.r1||0,x.r5||0);
 const rank=x=>$('sort').value==='new'?({first:0,repeat:1,ongoing:2,unknown:3,build:4}[x.wave]??5):0;
 list.sort((a,b)=>rank(a)-rank(b)||score(b)-score(a)||b.q5-a.q5);
 $('rows').innerHTML=list.map(x=>{
   const movement={up:'рост',down:'снижение',swing:'колебания'}[x.regime];
   const ratio=(v,r)=>'<td>'+(r===null?'—':fmt(r,1)+'×')+'<small>'+turnover(v)+'</small></td>';
   const cc=(r,limit)=>'<td class="'+(incomplete(x)||x.weakSensitive?'fade':Math.abs(r)<limit?'yes':'no')+'">'+fmt(r)+'</td>';
   return '<tr><td><button class="icon" aria-label="Избранное '+x.symbol+'" data-pin="'+x.symbol+'">'+(pins.has(x.symbol)?'★':'☆')+'</button><a target="_blank" rel="noopener noreferrer" href="https://digash.live/app/coins-view/BINANCE_FUTURES/'+encodeURIComponent(x.symbol)+'">'+x.symbol.slice(0,-4)+' ↗</a>'+tvChartLink(x.symbol)+'<button data-focus="'+x.symbol+'" aria-label="Поток М1 '+x.symbol+'">М1</button>'+btcNote(x,p)+'</td>'+
    '<td>'+fmt(x.band)+'% / '+fmt(x.recent)+'%<small>'+(x.moving?movement:'вне отбора')+'</small></td>'+
    '<td class="'+x.phase+'">'+waveLabel(x)+'</td>'+ratio(x.q,x.r1)+ratio(x.q5,x.r5)+
    '<td>'+bars(x.history)+'</td><td class="'+(x.delta>0?'yes':x.delta<0?'no':'fade')+'">'+(x.delta>0?'+':'')+fmt(x.delta)+'%</td>'+
    cc(x.fast,p.f)+cc(x.hour,p.h)+cc(x.lag,.45)+'<td class="'+(x.ok?'':'fade')+'">'+spreadLabel(x.spread,x.tableSpreadLimit)+'</td></tr>';
 }).join('');
 $('empty').hidden=!!list.length;
 set('empty',!attempts?'Ни одна пара не попала в проход.':
   !data.length?'Нет пригодных минутных рядов. Ошибок загрузки — '+snap.errors+'.':
   'Среди проверенных совпадений нет. Для просмотра остальных выбери «Все проверенные» и сними фильтры.');
 $('save').disabled=!data.length;
 set('count','Показано '+list.length+' · срез по закрытию в '+time(T)+' Киев · спред мог измениться · для сканирования оставь вкладку видимой.');
 age();
}
function age(){
 if(!snap)return;
 const stale=Date.now()-snap.local+snap.now-snap.T>90000;
 for(const id of ['watch','rows'])$(id).classList.toggle('dim',stale||!running);
 set('clock',(stale?'Устарело · ':running?'Срез · ':'Остановлено · ')+time(snap.T)+' Киев');
}
function download(){
 if(!data.length||!snap)return;
 const keys=['symbol','phase','wave','ago','close','q','r1','q5','r5','fast','hour','lag','weak','delta','spread','ok','quiet','thin','hourBand','band','recent','drift','busy','q15','regime','score','reason','burst','moving','weakSensitive','tableSpreadLimit','paperRule'];
 const lines=[['end_utc','book_check_utc',...keys],...data.map(x=>[new Date(snap.T).toISOString(),new Date(snap.now).toISOString(),...keys.map(k=>x[k])])];
 const url=URL.createObjectURL(new Blob([lines.map(row=>row.join(',')).join('\r\n')],{type:'text/csv'}));
 const a=document.createElement('a');a.href=url;a.download='enot-'+snap.T+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
}
// Independent deadlines prevent two tabs from overwriting a longer pause.
// Only read this namespace. Reclaim expired records on a new limit, never on load.
const requestPause=(()=>{
 const prefix='enot-radar-pause-v1:',minimum=120000;
 let warning='',lastNotice='',fallback=false;
 function caution(message){
   warning=message;
   set('pauseWarning',message);
 }
 function refresh(clean=false){
   const now=Date.now(),expired=[];
   try{
     const db=localStorage;
     for(let i=db.length-1;i>=0;i--){
       const key=db.key(i);
       if(!key?.startsWith(prefix))continue;
       const raw=db.getItem(key);
       if(raw===null)continue;
       let item;
       try{item=JSON.parse(raw)}catch{}
       const {at,until,http}=item||{};
       if(![418,429].includes(http)||!Number.isSafeInteger(at)||at<=0||
          !Number.isSafeInteger(until)||until<at+minimum||until>8640000000000000||
          key!==prefix+until){
         caution('Повреждена запись об ограничении. Проверь срок по последнему ответу.');
         if(!fallback){fallback=true;cooldown=Math.max(cooldown,now+minimum)}
         continue;
       }
       if(until<=now){if(clean)expired.push(key);continue}
       if(at>now+90000)caution('Проверь часы устройства. Время начала ограничения позже текущего.');
       cooldown=Math.max(cooldown,until);
     }
     for(const key of expired)db.removeItem(key);
   }catch{
     caution('Не удалось прочесть общую паузу. Сроки других вкладок могут быть недоступны.');
   }
   return now<cooldown;
 }
 function remember(response){
   const at=Date.now(),value=response.headers?.get('Retry-After')?.trim()||'';
   const target=/^\d+(?:\.\d+)?$/.test(value)?at+Math.ceil(Number(value)*1000):
     value.endsWith('GMT')?Date.parse(value):NaN;
   const until=Number.isSafeInteger(target)&&target<=8640000000000000?
     Math.max(at+minimum,target):at+minimum;
   refresh(true);
   if(until<=cooldown&&!warning)return;
   cooldown=Math.max(cooldown,until);
   try{
     const key=prefix+until,raw=JSON.stringify({at,until,http:response.status});
     localStorage.setItem(key,raw);
     if(localStorage.getItem(key)!==raw)throw Error();
   }catch{
     caution('Пауза не сохранена. До указанного срока не запускай радар заново в другой вкладке или после перезагрузки.');
   }
 }
 function notice(){
   lastNotice='Пауза до '+kyivExact(cooldown)+' по Киеву.';
   return lastNotice;
 }
 function show(){
   if(!refresh())return false;
   if(running)stop(notice(),'cooldown');
   else set('msg',notice());
   return true;
 }
 function expire(){
   if(lastNotice&&Date.now()>=cooldown&&$('msg').textContent===lastNotice&&!refresh()){
     set('msg','Пауза завершена. Радар можно запустить.');
     lastNotice='';
   }
 }
 if(typeof window!=='undefined')window.addEventListener('storage',e=>{
   if(e.key?.startsWith(prefix)&&e.newValue!==null)show();
 });
 return {refresh,remember,notice,show,expire};
})();
async function get(path,signal){
 signal.throwIfAborted();
 if(requestPause.refresh())throw Object.assign(Error(requestPause.notice()),{fatal:true,issue:'cooldown'});
 const req=new AbortController(), abort=()=>req.abort(), t=setTimeout(abort,7000);
 signal.addEventListener('abort',abort,{once:true});
 try{
   const r=await fetch('https://fapi.binance.com/fapi/v1/'+path,{cache:'no-store',credentials:'omit',signal:req.signal});
   if([418,429].includes(r.status)){
    requestPause.remember(r);
    throw Object.assign(Error(requestPause.notice()),{fatal:true,http:r.status});
   }
   if(!r.ok)throw Object.assign(Error('Binance · HTTP '+r.status),{fatal:[401,403,451].includes(r.status),http:r.status});
   return await r.json();
 }finally{clearTimeout(t);signal.removeEventListener('abort',abort)}
}
const sleep=ms=>new Promise(ok=>setTimeout(ok,ms));
const feed=MinuteFeed.make();
async function scan(signal,trace=null){
 set('msg','Сверяю часы и список контрактов…');
 const clock=async()=>{
   const {serverTime}=await get('time',signal),local=Date.now();
   if(!Number.isSafeInteger(serverTime)||Math.abs(serverTime-local)>90000)throw Error('Время Binance расходится с часами компьютера. Срез пропущен.');
   return ()=>serverTime+Date.now()-local;
 };
 const [info,now]=await Promise.all([get('exchangeInfo',signal),clock()]);
 signal.throwIfAborted();
 const universe=R.coins(info),total=universe.length,all=['BTCUSDT',...universe];
 if(!total)throw Error('Нет списка криптопар. Срез пропущен.');
 feed.start(all);
 const ts=now(),ageMs=ts%R.MIN;
 let T=ts-ageMs;
 if(ageMs>32000)T+=R.MIN;
 if(snap&&T<=snap.T)T=snap.T+R.MIN;
 if(T-now()>R.MIN)throw Error('Нарушен порядок времени биржи. Срез пропущен.');
 trace?.progress('wait',T);
 if(now()<T+1500){
   set('msg','Жду закрытия ближайшей минуты по часам Binance…');
   while(now()<T+1500){signal.throwIfAborted();await sleep(Math.min(300,T+1500-now()))}
 }
 signal.throwIfAborted();
 const start=Date.now();
 const prev=snap?.T===T-R.MIN?new Map(snap.res):new Map();
 if(prev.size)prev.set('BTCUSDT',snap.btc);
 const bar=$('bar');bar.max=total;bar.value=0;
 if(prev.size&&feed.connected){
   while(feed.connected&&feed.count(T)<Math.min(all.length,900)&&now()<T+3900){
     signal.throwIfAborted();
     const n=feed.count(T);
     bar.value=Math.min(total,n);set('msg','Закрытые свечи из потока · '+n+' / '+all.length+' с BTC');
     await sleep(60);
   }
 }
 signal.throwIfAborted();
 const fast=new Map();
 for(const s of all){
   const a=feed.read(s,T,prev.get(s));
   if(a)fast.set(s,a);
 }
 const series=async symbol=>R.series(await get('klines?symbol='+encodeURIComponent(symbol)+'&interval=1m&limit='+R.N+'&endTime='+(T-1),signal),T);
 trace?.progress('btc',T);
 const btc=fast.get('BTCUSDT')||await series('BTCUSDT');
 if(!btc)throw Object.assign(Error('Нет полных свечей BTC. Срез пропущен.'),{issue:'btc_short'});
 trace?.progress('alts',T);
 offset%=total;
 const rotation=universe.slice(offset).concat(universe.slice(0,offset));
 const priority=rotation.filter(s=>pins.has(s)).slice(0,25), first=new Set(priority);
 const order=priority.concat(rotation.filter(s=>!first.has(s)));
 const res=order.filter(s=>fast.has(s)).map(s=>[s,fast.get(s)]);
 const queue=order.filter(s=>!fast.has(s)),streamed=res.length;
 const leg=paperUI.dueLeg(T),target=leg?.symbol;
 const pos=leg?queue.indexOf(target):-1;
 // Move, never add. A streamed or absent contract consumes no REST slot.
 if(pos>0){queue.splice(pos,1);queue.unshift(target)}
 let failure=pos<0&&!fast.has(target)?'absent':null;
 let sent=0,next=0,done=streamed,errors=0,halt=false;
 const limit=info.rateLimits?.find(x=>x.rateLimitType==='REQUEST_WEIGHT'&&x.interval==='MINUTE'&&x.intervalNum===1)?.limit;
 const budget=limit===undefined?1200:Number.isFinite(limit)&&limit>0?limit:0;
 const cap=Math.min(queue.length,Math.max(0,Math.floor(budget*.65)-15));
 const gap=Math.max(22,Math.ceil(12000/Math.max(1,budget*.65-15)));
 bar.value=done;
 async function worker(){
  while(!halt&&!signal.aborted&&sent<cap&&Date.now()-start<49500){
    const delay=next-Date.now();
    if(delay>0){await sleep(Math.min(delay,100));continue}
    next=Date.now()+gap;
    const symbol=queue[sent++];
    try{
     const a=await series(symbol);
     if(symbol===target&&!a)failure='invalid';
     if(a)res.push([symbol,a]);
    }catch(e){
     if(e.fatal||signal.aborted){halt=true;throw e}
     if(symbol===target)failure=Number.isInteger(e.http)&&e.http>=400&&e.http<=599?e.http:'error';
     if(++errors>=12&&errors>sent/3){halt=true;throw Object.assign(Error('Много ошибок загрузки минутных свечей. Проход остановлен.'),{http:e.http})}
    }
    bar.value=++done;
    if(done%5===0||done===1)set('msg',(streamed?'Догружаю пропуски · ':'Загружаю историю · ')+done+' / '+total+' · '+time(T)+' Киев');
  }
 }
 await Promise.all(Array.from({length:Math.min(cap,14)},worker));
 signal.throwIfAborted();
 const attempts=sent+streamed;
 offset=sent>=queue.length?0:universe.indexOf(queue[sent]);
 set('msg','Проверяю спред · '+time(T)+' Киев');
 trace?.progress('quotes',T);
 const quotes=await get('ticker/bookTicker',signal);
 const books=R.bookIndex(quotes);
 signal.throwIfAborted();
 if(now()-T>90000)throw Object.assign(Error('Загрузка заняла слишком долго. Данные устарели.'),{issue:'expired'});
 snap={T,now:now(),local:Date.now(),res,btc,books,total,attempts,errors,universe,streamed,sent,
   streamSymbols:new Set(fast.keys()),btcStream:fast.has('BTCUSDT')};
 // Keep the original REST rank only when a due request competed for space.
 if(pos>=0&&sent>0&&attempts<total)snap.followRequest={symbol:target,rank:pos+1};
 if(pos>=0&&sent===0)failure=cap?'timeout':'budget';
 if(leg&&failure)snap.followFailure={...leg,failure};
 trace?.progress('paper',T);
 const accepted=paperUI.record(snap);
 if(accepted){
   const observation=failure?paperMissLabel(failure):fast.has(target)?'ряд из потока':'ряд по запросу';
   set('paperTracking',leg?'Срез '+kyivStamp(T)+' · '+target+' · '+(leg.entry?'вход':'выход')+
     ' на '+kyivStamp(leg.at)+' · '+observation:'');
 }
 trace?.finish(accepted?'accepted':'ignored');
 draw(true);
 snap.elapsed=now()-T;
 set('speed','До вывода · '+fmt(snap.elapsed/1000,1)+' с от закрытия М1 · поток '+streamed+' · запросы свечей '+sent+' · BTC '+(snap.btcStream?'из потока':'по запросу'));
 set('msg',(attempts<total?'Частичный проход. ':'')+(feed.connected?'Поток подключён. ':'Резервный опрос. ')+'Следующий проход после закрытия минуты.');
 return Math.max(1000,T+R.MIN+1650-now());
}
function stop(reason,cause='user',http=null){
 if(running)runHistory.stop(cause,http);
 focusM1?.stop();
 running=false;clearTimeout(timer);ctrl?.abort();feed.close();set('run','Запустить радар');$('run').classList.remove('stop');
 set('msg',reason);age();
}
async function cycle(){
 if(!running||busy||requestPause.show())return;
 if(document.hidden)return stop('Вкладка скрыта. Для обновления снова запусти радар.','hidden');
 busy=true;ctrl=new AbortController();lastStart=Date.now();
 try{
  runHistory.start();
  const delay=await scan(ctrl.signal,runHistory);
  if(running)timer=setTimeout(cycle,delay);
 }catch(e){
  if(running){
    const cause=[418,429].includes(e.http)?'limit':e.issue??'error';
    stop(requestPause.refresh()?requestPause.notice():e instanceof TypeError||e.name==='AbortError'?'Не удалось получить данные Binance. Проверь интернет и доступ к fapi.binance.com.':e.message,cause,e.http);
  }
 }finally{busy=false}
}
function toggle(){
 if(running)return stop('Сканирование остановлено. На экране последний полученный срез.');
 if(busy)return;
 if(requestPause.show())return;
 running=true;set('run','Остановить');$('run').classList.add('stop');
 const delay=Math.max(0,lastStart+55000-Date.now());
 if(delay)set('msg','Пауза между проходами · '+Math.ceil(delay/1000)+' с');
 timer=setTimeout(cycle,delay);
}
$('run').onclick=toggle;$('save').onclick=download;$('reset').onclick=init;
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running)stop('Вкладка скрыта. Для обновления снова запусти радар.','hidden')});
for(const k of ['first','repeat','ongoing','build']){
 $('go-'+k).onclick=()=>{$('mode').value=$('mode').value===k?'now':k;draw()};
}
if(panel){
 const fire=(type,symbol)=>panel.dispatchEvent(new CustomEvent(type,{detail:{symbol}}));
 $('back').hidden=false;
 $('back').onclick=()=>fire('enot-close');
 set('intro','Нажми на тикер для перехода на график М1 в Штабе. При выходе радар остановится.');
 scope.addEventListener('click',e=>{
   const link=e.target.closest('a');
   if(!link||link.dataset?.tv||e.ctrlKey||e.metaKey||e.shiftKey)return;
   e.preventDefault();
   const symbol=decodeURIComponent(link.href.split('/').pop());
   if(valid(symbol))fire('enot-chart',symbol);
 });

 panel.addEventListener('enot-pause',()=>{if(running)stop('Сканирование на паузе. Для обновления нажми «Запустить радар».','panel')});
}
setInterval(()=>{age();requestPause.expire()},1000);init();requestPause.show();
